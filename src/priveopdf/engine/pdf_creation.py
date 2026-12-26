"""Create a fresh PDF in the document worker from decoded pixels or plain text."""

from __future__ import annotations

import io
import os
import stat
import time
import unicodedata
import warnings
import zlib
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from pathlib import Path
from typing import BinaryIO

import pikepdf
from PIL import Image, ImageCms, ImageOps

from priveopdf.domain.errors import InputPathError, OutputWriteError, PdfModError
from priveopdf.domain.jobs import (
    CREATE_DOCUMENT_SUFFIXES,
    CREATE_SHEET_SUFFIXES,
    CREATE_SLIDE_SUFFIXES,
    CreatePdfOptions,
    JobRequest,
    JobResult,
)
from priveopdf.domain.paper_sizes import PAPER_SIZES_MM, POINTS_PER_MM, orient_page_dimensions
from priveopdf.engine.pdf_photocopy import MAX_PAGE_PIXELS, MAX_PAGES, MAX_TOTAL_BYTES
from priveopdf.utils.secure_paths import atomic_write_no_replace

MAX_IMAGE_BYTES = 64 * 1024 * 1024
MAX_TEXT_BYTES = 1024 * 1024
MAX_OFFICE_BYTES = 16 * 1024 * 1024


class _Limit(PdfModError):
    technical_code = "create_limit"
    user_message = "La source depasse les limites de creation."


class _InvalidImage(PdfModError):
    technical_code = "create_invalid_image"
    user_message = "Choisissez des images JPEG ou PNG fixes et lisibles."


class _InvalidText(PdfModError):
    technical_code = "create_invalid_text"
    user_message = "Choisissez un texte UTF-8 non vide en caracteres occidentaux."


def _read_source(path: Path, limit: int) -> bytes:
    """Snapshot a bounded regular file, even if it changes after selection."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode):
                raise InputPathError()
            if before.st_size > limit:
                raise _Limit()
            data = stream.read(before.st_size + 1)
            if len(data) != before.st_size or os.fstat(fd).st_ctime_ns != before.st_ctime_ns:
                raise InputPathError()
            return data
    except OSError:
        raise InputPathError() from None


def _page_size(options: CreatePdfOptions, *, wide: bool = False) -> tuple[float, float]:
    width, height = orient_page_dimensions(
        *PAPER_SIZES_MM[options.paper_size.lower()],
        landscape=options.orientation == "landscape" or (options.orientation == "auto" and wide),
    )
    return width * POINTS_PER_MM, height * POINTS_PER_MM


@contextmanager
def still_image(data: bytes, formats: tuple[str, ...]) -> Iterator[Image.Image]:
    """Open one picture of a selected format. Only its pixels have to be sound."""
    try:
        with warnings.catch_warnings():
            # Cameras and editors often leave imperfect metadata: only an excessive size stops.
            warnings.simplefilter("ignore")
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data), formats=formats) as header:
                if header.width * header.height > MAX_PAGE_PIXELS:
                    raise _Limit()
                # A camera may store previews after the photo: Pillow then names the JPEG "MPO"
                # and counts them as frames. The photo itself always comes first.
                if header.format != "MPO" and getattr(header, "n_frames", 1) != 1:
                    raise _InvalidImage()
                header.verify()
            with Image.open(io.BytesIO(data), formats=formats) as image:
                yield image
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise _Limit() from None
    except (OSError, SyntaxError, ValueError, TypeError):
        raise _InvalidImage() from None


def turn_upright(image: Image.Image) -> None:
    """Apply the orientation recorded by the camera, in place."""
    # Pillow writes the metadata of a turned picture again, which fails on damaged ones.
    image.getexif()
    for key in ("exif", "Raw profile type exif"):
        image.info.pop(key, None)
    ImageOps.exif_transpose(image, in_place=True)


def screen_colors(image: Image.Image) -> Image.Image:
    """The pixels in sRGB with eight bits per colour, as pages and previews show them."""
    if image.mode == "I;16":
        # A plain conversion would clip every value above 255 to white.
        if image.has_transparency_data:
            raise _InvalidImage()
        return image.point(lambda n: n * (1 / 257)).convert("L")
    profile = image.info.get("icc_profile")
    if profile and image.mode in ("RGB", "RGBA", "P"):
        # Phones and cameras often record wider colours. A CMYK or grey picture keeps its own.
        mode = "RGBA" if image.has_transparency_data else "RGB"
        image = image if image.mode == mode else image.convert(mode)
        image.load()
        with suppress(ImageCms.PyCMSError, OSError):  # An unusable profile changes nothing.
            ImageCms.profileToProfile(
                image,
                ImageCms.ImageCmsProfile(io.BytesIO(profile)),
                ImageCms.createProfile("sRGB"),
                inPlace=True,
            )
    return image


def _rgb_pixels(data: bytes, fmt: str, budget: int) -> tuple[int, int, bytes]:
    """Decode only the selected format. Never embed a source file or its metadata."""
    with still_image(data, (fmt,)) as source:
        if source.width * source.height * 3 > budget:
            raise _Limit()
        turn_upright(source)
        image = screen_colors(source)
        if image.has_transparency_data:
            rgba = image.convert("RGBA")
            rgb = Image.new("RGB", image.size, "white")
            rgb.paste(rgba, mask=rgba.getchannel("A"))
        else:
            rgb = image.convert("RGB")
        return rgb.width, rgb.height, rgb.tobytes()


def _place_image(
    pdf: pikepdf.Pdf,
    images: pikepdf.Dictionary,
    decoded: tuple[int, int, bytes],
    box: tuple[float, float, float, float],
) -> str:
    w, h, pixels = decoded
    x, y, width, height = box
    scale = min(width / w, height / h)
    dx, dy = x + (width - w * scale) / 2, y + (height - h * scale) / 2
    name = f"/Im{len(images.keys())}"
    images[name] = pikepdf.Stream(
        pdf,
        zlib.compress(pixels),
        Type=pikepdf.Name.XObject,
        Subtype=pikepdf.Name.Image,
        Width=w,
        Height=h,
        ColorSpace=pikepdf.Name.DeviceRGB,
        BitsPerComponent=8,
        Filter=pikepdf.Name.FlateDecode,
    )
    return f"q {w * scale:.8f} 0 0 {h * scale:.8f} {dx:.8f} {dy:.8f} cm {name} Do Q\n"


def _image_pages(
    pdf: pikepdf.Pdf,
    paths: tuple[Path, ...],
    options: CreatePdfOptions,
    progress: Callable[[int, int], None],
) -> None:
    remaining = MAX_TOTAL_BYTES
    margin = options.margin_mm * POINTS_PER_MM
    for index, path in enumerate(paths, 1):
        fmt = "PNG" if path.suffix.lower() == ".png" else "JPEG"
        w, h, pixels = _rgb_pixels(_read_source(path, MAX_IMAGE_BYTES), fmt, remaining)
        remaining -= len(pixels)
        width, height = _page_size(options, wide=w > h)
        page = pdf.add_blank_page(page_size=(width, height))
        images = pikepdf.Dictionary()
        box = margin, margin, width - 2 * margin, height - 2 * margin
        commands = _place_image(pdf, images, (w, h, pixels), box)
        del pixels
        page.Resources = pikepdf.Dictionary(XObject=images)
        page.Contents = pdf.make_stream(commands.encode("ascii"))
        progress(index, len(paths))


def _wrap(text: bytes, columns: int) -> Iterator[bytes]:
    """Keep indentation, prefer spaces and hard-wrap long words in linear time."""
    for line in text.splitlines() or [b""]:
        line = line.expandtabs(4)
        start = 0
        while start + columns < len(line):
            end = line.rfind(b" ", start, start + columns) + 1
            if end <= start:
                end = start + columns
            yield line[start:end]
            start = end
        yield line[start:]


def _courier(pdf: pikepdf.Pdf) -> pikepdf.Object:
    return pdf.make_indirect(
        pikepdf.Dictionary(
            Type=pikepdf.Name.Font,
            Subtype=pikepdf.Name.Type1,
            BaseFont=pikepdf.Name.Courier,
            Encoding=pikepdf.Name.WinAnsiEncoding,
        )
    )


def _western(text: str) -> bytes:
    try:
        data = unicodedata.normalize("NFC", text).encode("cp1252")
    except UnicodeError:
        raise _InvalidText() from None
    if any((b < 32 and b not in b"\t\r\n\f") or b == 127 for b in data):
        raise _InvalidText()
    return data


def _label(text: bytes, x: float, y: float, size: int) -> str:
    return f"BT /F1 {size} Tf {x:.3f} {y:.3f} Td <{text.hex()}> Tj ET"


def _column_name(column: int) -> bytes:
    prefix, rest = divmod(column - 1, 26)
    return (chr(64 + prefix) if prefix else "").encode() + bytes([65 + rest])


def _sheet_pages(pdf: pikepdf.Pdf, path: Path, options: CreatePdfOptions) -> None:
    from priveopdf.engine.creation_office import sheets
    from priveopdf.engine.creation_text import _InvalidDocument

    font = _courier(pdf)
    margin = options.margin_mm * POINTS_PER_MM
    for sheet in sheets(_read_source(path, MAX_OFFICE_BYTES), path.suffix.lower()):
        if not sheet.rows:
            continue
        width, height = _page_size(options, wide=sheet.columns >= 5)
        # A wide table continues in bands with the original row and column labels.
        inner = width - 2 * margin
        gutter = 44
        capacity = max(1, int((inner - gutter) / 90))
        title = _western(sheet.name)
        if len(title) * 6 > inner:
            raise _Limit()
        for first in range(1, sheet.columns + 1, capacity):
            columns = range(first, min(first + capacity, sheet.columns + 1))
            cell_width = (inner - gutter) / len(columns)
            chars = int((cell_width - 8) / 4.8)
            page = None
            commands: list[str] = []
            y = 0.0
            for number, cells in sheet.rows:
                lines = [list(_wrap(_western(cells.get(col, "")), chars)) for col in columns]
                total = max(map(len, lines))
                index = 0
                while index < total:
                    if y - margin < 16:
                        if page is not None:
                            page.Contents = pdf.make_stream("\n".join(commands).encode("ascii"))
                        if len(pdf.pages) >= MAX_PAGES:
                            raise _Limit()
                        page = pdf.add_blank_page(page_size=(width, height))
                        page.Resources = pikepdf.Dictionary(Font=pikepdf.Dictionary(F1=font))
                        y = height - margin - 35
                        commands = [
                            _label(title, margin, y + 24, 10),
                            f"0.88 g {margin:.3f} {y:.3f} {inner:.3f} 17 re f 0 g",
                        ]
                        for i, col in enumerate(columns):
                            commands.append(
                                _label(
                                    _column_name(col),
                                    margin + gutter + i * cell_width + 4,
                                    y + 5,
                                    9,
                                )
                            )
                    count = min(total - index, int((y - margin - 6) / 10))
                    row_height = count * 10 + 6
                    if number % 2 == 0:
                        commands.append(
                            f"0.96 g {margin:.3f} {y - row_height:.3f} "
                            f"{inner:.3f} {row_height} re f 0 g"
                        )
                    commands.append(_label(str(number).encode(), margin + 3, y - 11, 8))
                    for i, values in enumerate(lines):
                        x = margin + gutter + i * cell_width
                        commands.append(
                            f"0.8 G 0.4 w {x:.3f} {y:.3f} m {x:.3f} {y - row_height:.3f} l S"
                        )
                        for j, value in enumerate(values[index : index + count]):
                            if value:
                                commands.append(_label(value, x + 4, y - 11 - j * 10, 8))
                    index += count
                    y -= row_height
            if page is not None:
                page.Contents = pdf.make_stream("\n".join(commands).encode("ascii"))
    if not len(pdf.pages):
        raise _InvalidDocument()


def _slide_text(
    paragraphs: list[str], x: float, y: float, width: float, height: float
) -> list[str]:
    if sum(map(len, paragraphs)) > 12_000:
        raise _Limit()
    text = [_western(p) for p in paragraphs if p.strip()]
    if not text:
        return []
    # Keep each slide on one page. Fail rather than silently clipping text.
    for size in range(18, 8, -1):
        title_size = size + 5
        title = list(_wrap(text[0], max(1, int((width - 2) / (title_size * 0.6)))))
        lines = (
            list(_wrap(b"\n".join(text[1:]), max(1, int((width - 2) / (size * 0.6)))))
            if text[1:]
            else []
        )
        if len(title) * (title_size + 4) + len(lines) * (size + 4) + 10 <= height:
            break
    else:
        raise _Limit()
    commands = []
    top = y + height
    for line in title:
        top -= title_size + 4
        commands.append(_label(line, x + 1, top + 4, title_size))
    top -= 10
    for line in lines:
        top -= size + 4
        commands.append(_label(line, x + 1, top + 4, size))
    return commands


def _slide_pages(pdf: pikepdf.Pdf, path: Path, options: CreatePdfOptions) -> None:
    from priveopdf.engine.creation_office import slides
    from priveopdf.engine.creation_text import _InvalidDocument, office_package, read_member

    odp = path.suffix.lower() == ".odp"
    data = _read_source(path, MAX_OFFICE_BYTES)
    font = _courier(pdf)
    remaining = MAX_TOTAL_BYTES
    margin = options.margin_mm * POINTS_PER_MM
    width, height = _page_size(options, wide=True)
    inner_w, inner_h = width - 2 * margin, height - 2 * margin
    with office_package(data, "presentation" if odp else "") as package:
        for slide in slides(package, odp):
            if len(pdf.pages) >= 100:
                raise _Limit()
            images = pikepdf.Dictionary()
            text_width = inner_w if not slide.pictures else inner_w / 2 - 6
            commands = _slide_text(slide.paragraphs, margin, margin, text_width, inner_h)
            count = len(slide.pictures)
            if not commands and not count:
                raise _InvalidDocument()
            left = margin + text_width + 12 if commands else margin
            cols = 2 if count > 2 else 1
            rows = 2 if count > 1 else 1
            cell_w, cell_h = (width - margin - left) / cols, inner_h / rows
            for index, name in enumerate(slide.pictures):
                fmt = "PNG" if name.lower().endswith(".png") else "JPEG"
                image = _rgb_pixels(read_member(package, name, MAX_OFFICE_BYTES), fmt, remaining)
                remaining -= len(image[2])
                box = (
                    left + index % cols * cell_w,
                    margin + (rows - 1 - index // cols) * cell_h,
                    cell_w,
                    cell_h,
                )
                commands.append(_place_image(pdf, images, image, box))
                del image
            page = pdf.add_blank_page(page_size=(width, height))
            page.Resources = pikepdf.Dictionary(Font=pikepdf.Dictionary(F1=font), XObject=images)
            page.Contents = pdf.make_stream("\n".join(commands).encode("ascii"))
    if not len(pdf.pages):
        raise _InvalidDocument()


def _word_pages(pdf: pikepdf.Pdf, path: Path, options: CreatePdfOptions) -> None:
    from priveopdf.engine.creation_office import InlinePicture, Paragraph, word_blocks
    from priveopdf.engine.creation_text import _InvalidDocument

    font = _courier(pdf)
    width, height = _page_size(options)
    margin = options.margin_mm * POINTS_PER_MM
    inner = width - 2 * margin
    y = height - margin
    commands: list[str] = []
    has_content = False
    remaining = MAX_TOTAL_BYTES
    images = pikepdf.Dictionary()

    def flush() -> None:
        nonlocal y, images
        if len(pdf.pages) >= MAX_PAGES:
            raise _Limit()
        page = pdf.add_blank_page(page_size=(width, height))
        page.Resources = pikepdf.Dictionary(Font=pikepdf.Dictionary(F1=font), XObject=images)
        page.Contents = pdf.make_stream("\n".join(commands).encode("ascii"))
        images = pikepdf.Dictionary()
        commands.clear()
        y = height - margin

    for block in word_blocks(_read_source(path, MAX_OFFICE_BYTES), path.suffix.lower() == ".odt"):
        if isinstance(block, InlinePicture):
            decoded = _rgb_pixels(block.data, block.fmt, remaining)
            remaining -= len(decoded[2])
            w, h = decoded[:2]
            scale = min(inner / w, (height - 2 * margin - 6) / h, block.width / w, block.height / h)
            picture_height = h * scale
            if y - margin < picture_height + 6:
                if commands:
                    flush()
                else:
                    y = height - margin
            y -= picture_height
            commands.append(_place_image(pdf, images, decoded, (margin, y, inner, picture_height)))
            del decoded
            y -= 6
            has_content = True
            continue
        if isinstance(block, Paragraph):
            if block.new_page and commands:
                flush()
            has_content |= bool(block.text.strip())
            size = 15 if block.heading else 10
            columns = int((inner - 2) / (size * 0.6))
            for index, section in enumerate(block.text.split("\f")):
                if index:
                    flush()
                if not section and block.text:
                    continue
                for line in _wrap(_western(section), columns):
                    if y - margin < size + 4:
                        flush()
                    y -= size + 4
                    if line:
                        commands.append(_label(line, margin + 1, y + 4, size))
            continue

        has_content |= any(cell.strip() for cell in block)
        cell_width = inner / len(block)
        columns = int((cell_width - 6) / 4.8)
        if columns < 1:
            raise _Limit()
        cells = [list(_wrap(_western(cell), columns)) for cell in block]
        total = max(map(len, cells))
        start = 0
        while start < total:
            if y - margin < 16:
                flush()
            count = min(total - start, int((y - margin - 6) / 10))
            row_height = count * 10 + 6
            for index, lines in enumerate(cells):
                x = margin + index * cell_width
                commands.append(
                    f"0.7 G 0.5 w {x:.3f} {y - row_height:.3f} {cell_width:.3f} {row_height} re S"
                )
                for j, line in enumerate(lines[start : start + count]):
                    if line:
                        commands.append(_label(line, x + 3, y - 11 - j * 10, 8))
            start += count
            y -= row_height
    if not has_content:
        raise _InvalidDocument()
    if commands:
        flush()


def _text_pages(pdf: pikepdf.Pdf, path: Path, options: CreatePdfOptions) -> None:
    from itertools import batched

    try:
        if path.suffix.lower() != ".txt":
            from priveopdf.engine.creation_html import add_html_pages

            add_html_pages(
                pdf,
                _read_source(path, MAX_TEXT_BYTES),
                _page_size(options),
                options.margin_mm * POINTS_PER_MM,
            )
            return
        text = _read_source(path, MAX_TEXT_BYTES).decode("utf-8-sig")
        data = _western(text)
    except UnicodeError:
        raise _InvalidText() from None
    except OverflowError:
        raise _Limit() from None
    if not text.strip():
        raise _InvalidText()
    # Standard Courier has a fixed advance of 600/1000 em, i.e. 6 pt at 10 pt.
    width, height = _page_size(options)
    margin = options.margin_mm * POINTS_PER_MM
    columns = int((width - 2 * margin - 2) / 6)
    rows = int((height - 2 * margin) / 14)
    font = _courier(pdf)
    for section in data.split(b"\f"):
        for lines in batched(_wrap(section, columns), rows):
            if len(pdf.pages) >= MAX_PAGES:
                raise _Limit()
            page = pdf.add_blank_page(page_size=(width, height))
            page.Resources = pikepdf.Dictionary(Font=pikepdf.Dictionary(F1=font))
            # PDF hex strings keep parentheses, backslashes and operators literal.
            commands = [f"BT /F1 10 Tf 14 TL {margin + 1:.6f} {height - margin - 10:.6f} Td"]
            commands.extend(f"<{line.hex()}> Tj T*" for line in lines)
            page.Contents = pdf.make_stream(("\n".join(commands) + "\nET\n").encode("ascii"))


def run_creation_job(
    job: JobRequest, started: float, progress: Callable[[int, int], None] = lambda *_: None
) -> JobResult:
    options = job.require_options(CreatePdfOptions)

    def write(stream: BinaryIO) -> None:
        with pikepdf.Pdf.new() as pdf:
            path = job.input_files[0]
            suffix = path.suffix.lower()
            if suffix in CREATE_DOCUMENT_SUFFIXES:
                try:
                    if suffix in CREATE_SHEET_SUFFIXES:
                        _sheet_pages(pdf, path, options)
                    elif suffix in CREATE_SLIDE_SUFFIXES:
                        _slide_pages(pdf, path, options)
                    elif suffix in {".odt", ".docx"}:
                        _word_pages(pdf, path, options)
                    else:
                        _text_pages(pdf, path, options)
                except OverflowError:
                    raise _Limit() from None
                progress(1, 1)
            else:
                _image_pages(pdf, job.input_files, options, progress)
            count = len(pdf.pages)
            pdf.save(stream)
        stream.seek(0)
        with pikepdf.open(stream, attempt_recovery=False) as check:
            if not count or len(check.pages) != count or check.check_pdf_syntax():
                raise OutputWriteError()

    target = atomic_write_no_replace(
        options.output_path,
        write,
        job.input_files,
        allowed_dir=job.output_dir,
        required_suffix=".pdf",
    )
    return JobResult(
        True,
        (target,),
        (),
        "PDF cree.",
        duration_ms=int((time.monotonic() - started) * 1000),
    )
