"""Bounded PDF exports, executed only inside the existing document worker."""

from __future__ import annotations

import hashlib
import io
import os
import re
import stat
import tempfile
import time
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import BinaryIO
from xml.sax.saxutils import escape

import pikepdf
from PIL import Image, ImageCms
from PySide6.QtPdf import QPdfDocument

from priveopdf.domain.errors import (
    EncryptedPdfError,
    InputPathError,
    InvalidPageSelectionError,
    InvalidPdfError,
    PdfModError,
)
from priveopdf.domain.jobs import (
    CONVERSION_MAX_BYTES,
    CONVERSION_MAX_TEXT_BYTES,
    TEXT_FORMATS,
    ConversionOptions,
    JobRequest,
    JobResult,
    conversion_page_limit,
)
from priveopdf.engine.archive_text import TextLayerError, add_archive_text, check_archive_text
from priveopdf.engine.office_package import (
    OfficePackage,
    sheet_layout,
    spreadsheet_rows,
    word_paragraphs,
)
from priveopdf.engine.pdf_compression import (
    SignedPdfError,
    _reject_signatures,
    pdf_syntax_warnings,
    reject_decompression_bombs,
    unreadable_pdf,
)
from priveopdf.engine.pdf_photocopy import (
    PhotocopyLimitError,
    PhotocopyUnsupportedError,
    PixelPage,
    build_image_pdf,
    open_renderer,
    refuse_filled_fields,
    render_pixels,
    source_geometry,
)
from priveopdf.engine.text_layout import (
    RuledTable,
    TextRows,
    office_layout,
    page_text,
    read_page,
    table_rows,
)
from priveopdf.utils.secure_paths import (
    PublishedOutput,
    atomic_write_no_replace_tracked,
    prepare_new_output_path,
)
from priveopdf.utils.validation import validate_pdf_inputs

MAX_TEXT_BYTES = CONVERSION_MAX_TEXT_BYTES
MAX_PAGE_TEXT_CHARS = 1_000_000
TEXT_PAGE_SEPARATOR = "\n\f\n"


class ConversionError(PdfModError):
    user_message = "La conversion du PDF a echoue. Aucun fichier cree."
    technical_code = "conversion_failed"


class ConversionLimitError(ConversionError):
    user_message = "Ce PDF depasse les limites de la conversion."
    technical_code = "conversion_limit"


class ConversionNoText(ConversionError):
    user_message = "Aucun texte selectionnable. Utilisez la reconnaissance de texte."
    technical_code = "conversion_no_text"


class ConversionSignedError(ConversionError):
    user_message = "Ce PDF porte une signature. La conversion est refusee."
    technical_code = "conversion_signed_pdf"


class ConversionUnsupportedError(ConversionError):
    user_message = "Un contenu interactif de ce PDF ne peut pas etre converti fidelement."
    technical_code = "conversion_unsupported"


class ConversionTextError(ConversionError):
    user_message = (
        "Le texte de ce PDF contient des caracteres que ce format ne peut pas enregistrer."
    )
    technical_code = "conversion_text_unsupported"


def run_conversion_job(
    job: JobRequest, started: float, progress: Callable[[int, int], None] = lambda *_: None
) -> JobResult:
    options = job.require_options(ConversionOptions)
    validate_pdf_inputs(job.input_files)
    suffix = options.output_suffix
    requested = (
        (options.output_path,)
        if options.output_path is not None
        else tuple(job.output_dir / name for name in options.output_names)
    )
    targets = tuple(
        prepare_new_output_path(
            path, job.input_files, allowed_dir=job.output_dir, required_suffix=suffix
        )
        for path in requested
    )
    try:
        fd = os.open(job.input_files[0], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise InputPathError() from None
    published: list[PublishedOutput] = []
    completed = False
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):
            raise InputPathError()
        _convert_open_input(fd, job, targets, published, progress)
        after = os.fstat(fd)
        if any(
            getattr(before, attribute) != getattr(after, attribute)
            for attribute in ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")
        ):
            raise ConversionError()
        completed = True
        return JobResult(
            True,
            tuple(output.path for output in published),
            (),
            "Conversion terminee.",
            duration_ms=int((time.monotonic() - started) * 1000),
        )
    except PhotocopyLimitError:
        raise ConversionLimitError() from None
    except PhotocopyUnsupportedError:
        raise ConversionUnsupportedError() from None
    finally:
        os.close(fd)
        for output in reversed(published):
            if not completed and output.matches_current_entry():
                output.path.unlink(missing_ok=True)
            output.close()


def _convert_open_input(
    fd: int,
    job: JobRequest,
    targets: tuple[Path, ...],
    published: list[PublishedOutput],
    progress: Callable[[int, int], None],
) -> None:
    options = job.require_options(ConversionOptions)
    with os.fdopen(fd, "rb", closefd=False) as stream:
        try:
            pdf = pikepdf.open(stream, attempt_recovery=False, suppress_warnings=True)
        except pikepdf.PasswordError:
            raise EncryptedPdfError() from None
        except pikepdf.PdfError as exc:
            raise unreadable_pdf(exc) from None
        with pdf:
            _validate_source(pdf, options)
            renderer = open_renderer(Path(f"/proc/self/fd/{fd}"))
            try:
                if renderer.pageCount() != len(pdf.pages):
                    raise ConversionError()
                if options.output_format in _ODF_TYPES or options.output_format in _OOXML:
                    _export_office(pdf, renderer, options, targets[0], job, published, progress)
                elif options.output_format == "pdfa":
                    _archive(pdf, renderer, options, targets[0], job, published, progress)
                elif options.output_format == "txt":
                    _export_text(renderer, options, targets[0], job, published, progress)
                else:
                    geometry = source_geometry(
                        pdf,
                        renderer,
                        max_total_bytes=None,
                        dpi=options.dpi,
                        page_numbers=options.page_numbers,
                    )
                    _export_images(renderer, geometry, options, targets, job, published, progress)
            finally:
                renderer.close()


def _archive(
    pdf: pikepdf.Pdf,
    renderer: QPdfDocument,
    options: ConversionOptions,
    target: Path,
    job: JobRequest,
    published: list[PublishedOutput],
    progress: Callable[[int, int], None],
) -> None:
    """Build the candidate. The supervisor gates publication on veraPDF."""
    if "/AcroForm" in pdf.Root and pdf.Root.AcroForm.get("/Fields"):
        raise ConversionUnsupportedError()
    # One page of pixels at a time: only the written images add up, here and in _export_office.
    geometry = source_geometry(
        pdf, renderer, max_total_bytes=None, dpi=options.dpi, page_numbers=options.page_numbers
    )
    pages = (
        render_pixels(renderer, number - 1, size, options.dpi)
        for number, size in zip(options.page_numbers, geometry, strict=True)
    )
    with tempfile.TemporaryDirectory() as private:
        normalized = Path(private) / "pages.pdf"
        expected = build_image_pdf(pages, normalized, count_written=True)
        with pikepdf.open(normalized, attempt_recovery=False) as archive:
            if options.keep_text and not add_archive_text(archive, renderer, options.page_numbers):
                raise ConversionNoText()
            icc = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
            profile = archive.make_stream(icc)
            profile.N = 3
            archive.Root.OutputIntents = [
                archive.make_indirect(
                    pikepdf.Dictionary(
                        Type=pikepdf.Name.OutputIntent,
                        S=pikepdf.Name.GTS_PDFA1,
                        OutputConditionIdentifier="sRGB",
                        DestOutputProfile=profile,
                    )
                )
            ]
            with archive.open_metadata(set_pikepdf_as_editor=False, update_docinfo=False) as xmp:
                xmp["pdfaid:part"] = "2"
                xmp["pdfaid:conformance"] = "B"

            def write(stream: BinaryIO) -> None:
                archive.save(stream, force_version="1.7", deterministic_id=True)
                # At fractional scales a second PDFium render may resample image edges.
                # Check the actual RGB bytes embedded in the final archive, before publication.
                stream.flush()
                if stream.tell() > CONVERSION_MAX_BYTES:
                    raise ConversionLimitError()
                if options.keep_text:
                    check_archive_text(
                        Path(f"/proc/self/fd/{stream.fileno()}"), renderer, options.page_numbers
                    )
                stream.seek(0)
                with pikepdf.open(stream, attempt_recovery=False) as check:
                    if (
                        len(check.pages) != len(expected)
                        or check.check_pdf_syntax()
                        or check.open_metadata().pdfa_status != "2B"
                    ):
                        raise ConversionError()
                    for i, (page, want) in enumerate(zip(check.pages, expected, strict=True)):
                        image = page.Resources.XObject.Im0
                        if (
                            image.Width != want.width
                            or image.Height != want.height
                            or hashlib.sha256(image.read_bytes()).digest() != want.digest
                            or abs(float(page.mediabox[2]) - want.width_points) > 0.00001
                            or abs(float(page.mediabox[3]) - want.height_points) > 0.00001
                        ):
                            raise ConversionError()
                        progress(i + 1, len(expected))

            published.append(
                atomic_write_no_replace_tracked(
                    target, write, job.input_files, required_suffix=".pdf"
                )
            )


def _validate_source(pdf: pikepdf.Pdf, options: ConversionOptions) -> None:
    if not 1 <= len(pdf.pages) <= conversion_page_limit(options.output_format):
        raise ConversionLimitError()
    if any(page > len(pdf.pages) for page in options.page_numbers):
        raise InvalidPageSelectionError()
    reject_decompression_bombs(pdf)
    if pdf_syntax_warnings(pdf):
        raise InvalidPdfError()
    try:
        _reject_signatures(pdf)
    except SignedPdfError:
        raise ConversionSignedError() from None
    refuse_filled_fields(pdf, options.page_numbers)


def _export_text(
    renderer: QPdfDocument,
    options: ConversionOptions,
    target: Path,
    job: JobRequest,
    published: list[PublishedOutput],
    progress: Callable[[int, int], None],
) -> None:
    def write(stream: BinaryIO) -> None:
        total = 0
        has_text = False
        # The progress protocol accepts at most 1,000 steps. Keep the IPC bound
        # even for long TXT exports, including an odd final page.
        count = len(options.page_numbers)
        stride = (count + 999) // 1000
        for index, page in enumerate(options.page_numbers):
            text = page_text(read_page(renderer, page - 1)).replace("\uffff", "\ufffd")
            if len(text) > MAX_PAGE_TEXT_CHARS:
                raise ConversionLimitError()
            data = ((TEXT_PAGE_SEPARATOR if index else "") + text).encode("utf-8")
            total += len(data)
            if total > MAX_TEXT_BYTES:
                raise ConversionLimitError()
            has_text = has_text or bool(text.strip())
            stream.write(data)
            if (index + 1) % stride == 0 or index + 1 == count:
                progress(index // stride + 1, (count + stride - 1) // stride)
        if not has_text:
            raise ConversionNoText()

    published.append(
        atomic_write_no_replace_tracked(target, write, job.input_files, required_suffix=".txt")
    )


def _export_images(
    renderer: QPdfDocument,
    geometry: tuple[tuple[float, float], ...],
    options: ConversionOptions,
    targets: tuple[Path, ...],
    job: JobRequest,
    published: list[PublishedOutput],
    progress: Callable[[int, int], None],
) -> None:
    total_bytes = 0
    image_format = "JPEG" if options.output_format == "jpg" else "PNG"
    for index, (page, size, target) in enumerate(
        zip(options.page_numbers, geometry, targets, strict=True)
    ):
        pixels = render_pixels(renderer, page - 1, size, options.dpi)

        def write(stream: BinaryIO, pixels: PixelPage = pixels) -> None:
            with Image.frombytes("RGB", (pixels.width, pixels.height), pixels.pixels) as image:
                image.save(stream, format=image_format, quality=90)

        output = atomic_write_no_replace_tracked(
            target, write, job.input_files, required_suffix=f".{options.output_format}"
        )
        published.append(output)
        total_bytes += output.path.stat().st_size
        if total_bytes > CONVERSION_MAX_BYTES:
            raise ConversionLimitError()
        with Image.open(output.path) as check:
            check.load()
            if check.format != image_format or check.size != (pixels.width, pixels.height):
                raise ConversionError()
        progress(index + 1, len(options.page_numbers))


_OOXML = frozenset({"docx", "xlsx", "pptx"})
_ODF_TYPES = {"odt": "text", "ods": "spreadsheet", "odp": "presentation"}
_ODF_NAMESPACES = (
    " ".join(
        f'xmlns:{prefix}="urn:oasis:names:tc:opendocument:xmlns:{name}:1.0"'
        for prefix, name in (
            ("office", "office"),
            ("text", "text"),
            ("table", "table"),
            ("style", "style"),
            ("draw", "drawing"),
            ("fo", "xsl-fo-compatible"),
            ("svg", "svg-compatible"),
        )
    )
    + ' xmlns:xlink="http://www.w3.org/1999/xlink" office:version="1.2"'
)
_SLIDE_LAYOUT = (
    '<style:page-layout style:name="Wide"><style:page-layout-properties '
    'fo:page-width="28cm" fo:page-height="15.75cm" style:print-orientation="landscape"/>'
    "</style:page-layout>"
)


def _odf_line(line: str) -> str:
    # All document text remains literal, including formula-looking spreadsheet cells.
    if re.search(r"[\x00-\x08\x0b-\x1f\ufffe\uffff]", line):
        raise ConversionTextError()
    return re.sub(
        r" {2,}|^ | $", lambda match: f'<text:s text:c="{len(match[0])}"/>', escape(line)
    ).replace("\t", "<text:tab/>")


def _lines(text: str, *, sheet: bool) -> list[str]:
    if (
        len(text) > MAX_PAGE_TEXT_CHARS
        or text.count("\n") + text.count("\r") + text.count("\t") > 50_000
        or text.count("  ") > 100_000
    ):
        raise ConversionLimitError()
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", text):
        raise ConversionTextError()
    if sheet:
        for line in lines:
            if line.count("\t") > 1023 or any(
                len(field.encode("utf-16-le")) > 65534 for field in line.split("\t")
            ):
                raise ConversionLimitError()
    return lines


def _office_text(text: str, page: int, *, sheet: bool, first: bool) -> str:
    lines = _lines(text, sheet=sheet)
    parts = []
    if sheet:
        parts.append(
            f'<table:table table:name="Page {page}"><table:table-column table:style-name="Wide"/>'
        )
    for i, line in enumerate(lines):
        if sheet:
            parts.append("<table:table-row>")
            parts.extend(
                '<table:table-cell office:value-type="string"><text:p>'
                + _odf_line(field)
                + "</text:p></table:table-cell>"
                for field in line.split("\t")
            )
            parts.append("</table:table-row>")
        else:
            style = ' text:style-name="NewPage"' if i == 0 and not first else ""
            parts.append(f"<text:p{style}>{_odf_line(line)}</text:p>")
    if sheet:
        parts.append("</table:table>")
    return "".join(parts)


def _png(pixels: PixelPage) -> bytes:
    with Image.frombytes("RGB", (pixels.width, pixels.height), pixels.pixels) as image:
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()


def _office_layout(
    renderer: QPdfDocument, page: int, fmt: str
) -> tuple[bool, list[str], TextRows, tuple[RuledTable, ...]]:
    text = read_page(renderer, page)
    lines = _lines(page_text(text), sheet=fmt == "xlsx")
    rows, tables = office_layout(renderer, page, text) if "\t" not in text else ([], [])
    if rows:
        reconstructed = "\n".join("\t".join(fields) for fields in table_rows(rows, tables))
        lines = _lines(reconstructed, sheet=fmt == "xlsx")
    return bool(text.strip()), lines, rows, tuple(tables)


def _export_office(
    pdf: pikepdf.Pdf,
    renderer: QPdfDocument,
    options: ConversionOptions,
    target: Path,
    job: JobRequest,
    published: list[PublishedOutput],
    progress: Callable[[int, int], None],
) -> None:
    fmt = options.output_format
    kind = _ODF_TYPES.get(fmt, "")
    mime = f"application/vnd.oasis.opendocument.{kind}"
    pages = options.page_numbers
    sizes = (
        source_geometry(pdf, renderer, max_total_bytes=None, dpi=options.dpi, page_numbers=pages)
        if fmt in {"odp", "pptx"} and not options.keep_text
        else ()
    )

    def write_open_xml(archive: zipfile.ZipFile, stream: BinaryIO) -> None:
        package = OfficePackage(archive)
        xml_bytes = 0
        has_text = False
        for index, page in enumerate(pages):
            if fmt == "pptx" and not options.keep_text:
                pixels = render_pixels(renderer, page - 1, sizes[index], options.dpi)
                xml_bytes += package.slide(page, pixels.width, pixels.height, _png(pixels), [])
            else:
                present, lines, rows, tables = _office_layout(renderer, page - 1, fmt)
                has_text = has_text or present
                if fmt == "pptx":
                    size = renderer.pagePointSize(page - 1)
                    if not size.isValid() or size.isEmpty() or (present and not rows):
                        raise TextLayerError()
                    xml_bytes += package.slide(
                        page, size.width(), size.height(), None, rows, tables
                    )
                elif fmt == "docx":
                    if index == 0:
                        paper = renderer.pagePointSize(page - 1)
                        package.word_size(paper.width(), paper.height())
                    fragment = word_paragraphs(lines, first=index == 0, rows=rows, tables=tables)
                    package.items.append(fragment)
                    xml_bytes += len(fragment.encode("utf-8"))
                else:
                    lines, merges, heights, unbordered = sheet_layout(lines, tables)
                    if tables and (
                        sum(line.count("\t") for line in lines) > 50_000
                        or any(
                            len(field.encode("utf-16-le")) > 65534
                            for line in lines
                            for field in line.split("\t")
                        )
                    ):
                        raise ConversionLimitError()
                    fragment = spreadsheet_rows(lines, heights, unbordered)
                    package.sheet(page, fragment, lines, merges, tables)
                    xml_bytes += len(fragment.encode("utf-8")) + len(merges)
            if xml_bytes > MAX_TEXT_BYTES or stream.tell() > CONVERSION_MAX_BYTES:
                raise ConversionLimitError()
            progress(index + 1, len(pages))
        if (fmt in TEXT_FORMATS or options.keep_text) and not has_text:
            raise ConversionNoText()
        package.finish(fmt)

    def write_odf(archive: zipfile.ZipFile, stream: BinaryIO) -> None:
        archive.writestr("mimetype", mime, compress_type=zipfile.ZIP_STORED)
        files = {"/": mime, "content.xml": "text/xml", "styles.xml": "text/xml"}
        layout = _SLIDE_LAYOUT if sizes else ""
        master = (
            '<style:master-page style:name="Default" style:page-layout-name="Wide"/>'
            if sizes
            else ""
        )
        archive.writestr(
            "styles.xml",
            f"<office:document-styles {_ODF_NAMESPACES}><office:styles/>"
            f"<office:automatic-styles>{layout}</office:automatic-styles>"
            f"<office:master-styles>{master}</office:master-styles></office:document-styles>",
        )
        style = {
            "odt": '<style:style style:name="NewPage" style:family="paragraph">'
            '<style:paragraph-properties fo:break-before="page"/></style:style>',
            "ods": '<style:style style:name="Wide" style:family="table-column">'
            '<style:table-column-properties style:column-width="18cm"/></style:style>',
            "odp": "",
        }[fmt]
        content = [
            f"<office:document-content {_ODF_NAMESPACES}>"
            f"<office:automatic-styles>{style}</office:automatic-styles>"
            f"<office:body><office:{kind}>"
        ]
        xml_bytes = 0
        has_text = False
        for index, page in enumerate(pages):
            if fmt in TEXT_FORMATS:
                text = page_text(read_page(renderer, page - 1))
                has_text = has_text or bool(text.strip())
                fragment = _office_text(text, page, sheet=fmt == "ods", first=index == 0)
            else:
                pixels = render_pixels(renderer, page - 1, sizes[index], options.dpi)
                path = f"Pictures/{index + 1}.png"
                files[path] = "image/png"
                archive.writestr(path, _png(pixels), compress_type=zipfile.ZIP_STORED)
                scale = min(28 / pixels.width, 15.75 / pixels.height)
                w, h = scale * pixels.width, scale * pixels.height
                fragment = (
                    f'<draw:page draw:name="Page {page}" '
                    f'draw:master-page-name="Default"><draw:frame '
                    f'svg:x="{(28 - w) / 2:.6f}cm" svg:y="{(15.75 - h) / 2:.6f}cm" '
                    f'svg:width="{w:.6f}cm" svg:height="{h:.6f}cm">'
                    f'<draw:image xlink:href="{path}" xlink:type="simple" '
                    f'xlink:show="embed" xlink:actuate="onLoad"/>'
                    "</draw:frame></draw:page>"
                )
            xml_bytes += len(fragment.encode("utf-8"))
            if xml_bytes > MAX_TEXT_BYTES or stream.tell() > CONVERSION_MAX_BYTES:
                raise ConversionLimitError()
            content.append(fragment)
            progress(index + 1, len(pages))
        if fmt in TEXT_FORMATS and not has_text:
            raise ConversionNoText()
        content.append(f"</office:{kind}></office:body></office:document-content>")
        archive.writestr("content.xml", "".join(content))
        entries = "".join(
            f'<manifest:file-entry manifest:full-path="{name}" manifest:media-type="{media}"/>'
            for name, media in files.items()
        )
        archive.writestr(
            "META-INF/manifest.xml",
            "<manifest:manifest "
            'xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0"'
            ' manifest:version="1.2">' + entries + "</manifest:manifest>",
        )

    def write(stream: BinaryIO) -> None:
        with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            if fmt in _OOXML:
                write_open_xml(archive, stream)
            else:
                write_odf(archive, stream)
        if stream.tell() > CONVERSION_MAX_BYTES:
            raise ConversionLimitError()
        stream.seek(0)
        with zipfile.ZipFile(stream) as check:
            if check.testzip() is not None or (
                fmt in _ODF_TYPES and check.read("mimetype") != mime.encode()
            ):
                raise ConversionError()

    published.append(
        atomic_write_no_replace_tracked(target, write, job.input_files, required_suffix=f".{fmt}")
    )
