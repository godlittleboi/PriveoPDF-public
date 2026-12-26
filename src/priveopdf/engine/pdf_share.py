"""B3 transformations: verified private candidates, published by ProcessSupervisor."""

from __future__ import annotations

import os
import stat
import tempfile
import time
import zlib
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO

import pikepdf

from priveopdf.domain.errors import EncryptedPdfError, InputPathError, InvalidPdfError, PdfModError
from priveopdf.domain.jobs import (
    EditOptions,
    FormOptions,
    JobRequest,
    JobResult,
    PhotocopyOptions,
    RedactOptions,
    RemoveMetadataOptions,
    WatermarkOptions,
)
from priveopdf.domain.share_inspection import EDITABLE_INFO
from priveopdf.engine.pdf_cleanup import (
    CleanupRefused,
    clean_structure,
    content_fingerprints,
    verify_clean_structure,
)
from priveopdf.engine.pdf_compression import (
    CompressionIntegrityError,
    SignedPdfError,
    _geometry,
    _reject_signatures,
    has_digital_signature,
    pdf_syntax_warnings,
    reject_decompression_bombs,
    strip_signatures,
    unreadable_pdf,
)
from priveopdf.engine.share_inspection import MAX_PROPERTIES, _bounded_xmp
from priveopdf.utils.validation import prepare_pdf_output_path, validate_pdf_inputs


class ShareIntegrityError(PdfModError):
    user_message = "Le resultat n'a pas pu etre verifie. Aucun fichier cree."
    technical_code = "share_integrity"


class ShareSignedError(PdfModError):
    user_message = "Ce PDF porte une signature. La transformation est refusee."
    technical_code = "share_signed"


def _verify_unsigned(candidate: Path) -> None:
    """The copy announced as unsigned carries no digital signature."""

    with pikepdf.open(candidate, attempt_recovery=False, suppress_warnings=True) as result:
        if has_digital_signature(result):
            raise ShareIntegrityError()


def _xmp_data(pdf: pikepdf.Pdf) -> bytes | None:
    if "/Metadata" not in pdf.Root:
        return None
    try:
        return _bounded_xmp(pdf.Root.Metadata)
    except (OverflowError, ValueError, TypeError, zlib.error):
        raise ShareIntegrityError() from None


def _edited_info(pdf: pikepdf.Pdf, values: tuple[str | None, ...]) -> pikepdf.Dictionary:
    original = pdf.trailer.get("/Info", pikepdf.Dictionary())
    if (
        not isinstance(original, pikepdf.Dictionary)
        or len(original) > MAX_PROPERTIES
        or any(
            not isinstance(value, (pikepdf.String, pikepdf.Name, int, bool))
            for _, value in original.items()
        )
    ):
        raise ShareIntegrityError()
    # Do not modify an object that could also be referenced elsewhere in the PDF.
    edited = pikepdf.Dictionary(dict(original.items()))
    for field, value in zip(EDITABLE_INFO, values, strict=True):
        key = "/" + field
        if value is None:
            continue
        if value:
            edited[key] = pikepdf.String(value)
        elif key in edited:
            del edited[key]
    if len(edited) > MAX_PROPERTIES:
        raise ShareIntegrityError()
    return edited


def _save_raw_streams(source: pikepdf.Pdf, output: BinaryIO) -> None:
    """Retain the exact raw page bytes checked by content_fingerprints."""
    source.save(
        output,
        fix_metadata_version=False,
        compress_streams=False,
        stream_decode_level=pikepdf.StreamDecodeLevel.none,
        object_stream_mode=pikepdf.ObjectStreamMode.disable,
    )


@contextmanager
def without_restrictions(pdf: pikepdf.Pdf, folder: Path) -> Iterator[pikepdf.Pdf]:
    """The PDF itself or, if it opens without a password but is encrypted, a decrypted copy.

    Its raw streams can then be compared. The copy in the private `folder` has no name.
    """
    if not pdf.is_encrypted:
        yield pdf
        return
    with tempfile.TemporaryFile(dir=folder) as plain:
        _save_raw_streams(pdf, plain)
        with pikepdf.open(plain, attempt_recovery=False, suppress_warnings=True) as copy:
            yield copy


def run_share_job(
    job: JobRequest, started: float, progress: Callable[[int, int], None] = lambda *_: None
) -> JobResult:
    options = job.options
    if not isinstance(
        options,
        (
            RemoveMetadataOptions,
            PhotocopyOptions,
            EditOptions,
            FormOptions,
            RedactOptions,
            WatermarkOptions,
        ),
    ):
        raise ValueError("invalid sharing options")
    if isinstance(options, EditOptions) and len(job.input_files) != 1:
        raise InvalidPdfError()
    source_path = job.input_files[0]
    validate_pdf_inputs((source_path,), minimum_count=1)
    candidate = prepare_pdf_output_path(
        options.output_path, job.input_files, allowed_dir=job.output_dir
    )
    try:
        fd = os.open(source_path, os.O_RDONLY | os.O_NOFOLLOW)
    except OSError:
        raise InputPathError() from None
    renderer = None
    created = False
    warnings: tuple[str, ...] = ()
    try:
        before = os.fstat(fd)
        if (
            isinstance(
                options,
                (
                    RemoveMetadataOptions,
                    PhotocopyOptions,
                    EditOptions,
                    FormOptions,
                    RedactOptions,
                    WatermarkOptions,
                ),
            )
            and options.source_identity
            and options.source_identity
            != (
                before.st_dev,
                before.st_ino,
                before.st_size,
                before.st_mtime_ns,
                before.st_ctime_ns,
            )
        ):
            raise ShareIntegrityError()
        if not stat.S_ISREG(before.st_mode):
            raise InputPathError()
        with (
            os.fdopen(fd, "rb", closefd=False) as stream,
            pikepdf.open(stream, attempt_recovery=False, suppress_warnings=True) as source,
        ):
            reject_decompression_bombs(source)
            if pdf_syntax_warnings(source):
                raise InvalidPdfError()
            unsigned_copy = False
            try:
                _reject_signatures(source)
            except SignedPdfError:
                # Redact and Watermark may produce a copy without the signatures
                # they would invalidate, on the user's explicit choice (E4).
                if not (
                    isinstance(options, (RedactOptions, WatermarkOptions))
                    and options.allow_unsigned_copy
                ):
                    raise ShareSignedError() from None
                unsigned_copy = True
            except CompressionIntegrityError:
                raise ShareIntegrityError() from None
            if isinstance(options, RemoveMetadataOptions) and options.deep_clean:
                with without_restrictions(source, candidate.parent) as plain:
                    # The last geometry component is the annotation count, deliberately reset.
                    geometry = tuple((*page[:-1], 0) for page in _geometry(plain))
                    fingerprints = content_fingerprints(plain)
                    clean_structure(
                        plain, before.st_size, remove_attachments=options.remove_attachments
                    )
                    output_fd = os.open(candidate, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                    created = True
                    with os.fdopen(output_fd, "wb") as output:
                        _save_raw_streams(plain, output)
                progress(1, 2)
                with pikepdf.open(
                    candidate, attempt_recovery=False, suppress_warnings=True
                ) as result:
                    if (
                        pdf_syntax_warnings(result)
                        or result.is_encrypted
                        or _geometry(result) != geometry
                        or content_fingerprints(result) != fingerprints
                    ):
                        raise CleanupRefused()
                    verify_clean_structure(result)
                progress(2, 2)
            elif isinstance(options, RemoveMetadataOptions):
                geometry = _geometry(source)
                keys = set(source.Root.keys())
                expected_info = None
                expected_xmp = None
                if options.metadata_edits is not None:
                    expected_info = _edited_info(source, options.metadata_edits)
                    if expected_info == source.trailer.get("/Info", pikepdf.Dictionary()):
                        return JobResult(False, (), (), "Aucun changement.", "metadata_unchanged")
                    expected_xmp = _xmp_data(source)
                    source.trailer.Info = source.make_indirect(expected_info)
                else:
                    if "/Info" not in source.trailer and "/Metadata" not in source.Root:
                        return JobResult(
                            False, (), (), "Aucune propriete globale a retirer.", "metadata_absent"
                        )
                    if "/Info" in source.trailer:
                        del source.trailer["/Info"]
                    if "/Metadata" in source.Root:
                        del source.Root["/Metadata"]
                        keys.remove("/Metadata")
                output_fd = os.open(candidate, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                created = True
                with os.fdopen(output_fd, "wb") as output:
                    source.save(output, fix_metadata_version=False)
                progress(1, 2)
                with pikepdf.open(
                    candidate, attempt_recovery=False, suppress_warnings=True
                ) as result:
                    if (
                        pdf_syntax_warnings(result)
                        or (expected_info is None and "/Info" in result.trailer)
                        or result.trailer.get("/Info") != expected_info
                        or _xmp_data(result) != expected_xmp
                        or _geometry(result) != geometry
                        or set(result.Root.keys()) != keys
                    ):
                        raise ShareIntegrityError()
                progress(2, 2)
            elif isinstance(options, EditOptions):
                from priveopdf.engine.pdf_edits import (
                    apply_marks,
                    marked_fingerprints,
                    verify_marks,
                )

                # Resolve passages before any added text or continuation page can match them.
                expected_text = None
                expected_marks = None
                if options.text_change is not None:
                    from priveopdf.engine.pdf_text_edit import apply_text_change

                    geometry = _geometry(source)
                    expected_text = apply_text_change(source, options.text_change)
                if options.marks is not None:
                    expected_marks = apply_marks(
                        source,
                        options.marks,
                        flatten=options.flatten,
                        continuation_pages=options.continuation_pages or 0,
                    )
                    geometry = _geometry(source)  # includes new pages and annotation counts
                    if expected_text is not None:
                        expected_text = marked_fingerprints(
                            expected_text, expected_marks, len(geometry)
                        )
                elif expected_text is None:
                    raise InvalidPdfError()
                progress(1, 2)
                output_fd = os.open(candidate, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                created = True
                with os.fdopen(output_fd, "wb") as output:
                    if expected_text is not None:
                        _save_raw_streams(source, output)
                    else:
                        source.save(output, fix_metadata_version=False)
                with pikepdf.open(
                    candidate, attempt_recovery=False, suppress_warnings=True
                ) as check:
                    if (
                        _geometry(check) != geometry
                        or pdf_syntax_warnings(check)
                        or (
                            expected_text is not None
                            and content_fingerprints(check) != expected_text
                        )
                        or (expected_marks is not None and not verify_marks(check, expected_marks))
                    ):
                        raise ShareIntegrityError()
                progress(2, 2)
            elif isinstance(options, FormOptions):
                from priveopdf.engine.pdf_forms import apply_forms, verify_forms

                expected = apply_forms(source, options)
                output_fd = os.open(candidate, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                created = True
                with os.fdopen(output_fd, "wb") as output:
                    source.save(output, fix_metadata_version=False)
                progress(1, 2)
                verify_forms(candidate, options, expected)
                progress(2, 2)
            elif isinstance(options, WatermarkOptions):
                from priveopdf.engine.pdf_watermark import (
                    WatermarkSpec,
                    apply_watermark,
                    verify_watermark,
                )

                spec = WatermarkSpec(
                    options.text,
                    options.layout,
                    options.strength,
                    options.position,
                    options.first_number,
                    options.show_total,
                )
                annotations = tuple(len(page.obj.get("/Annots", [])) for page in source.pages)
                if unsigned_copy:
                    strip_signatures(source)
                marked = apply_watermark(source, spec)
                output_fd = os.open(candidate, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                created = True
                with os.fdopen(output_fd, "wb") as output:
                    source.save(output, fix_metadata_version=False)
                progress(marked, 2 * marked)
                report = verify_watermark(
                    Path(f"/proc/self/fd/{fd}"),
                    annotations,
                    candidate,
                    spec,
                    progress=lambda done, count: progress(count + done, count * 2),
                )
                if report.pages != marked:
                    raise ShareIntegrityError()
                warnings = (f"watermark_pages_{report.pages}",)
            elif isinstance(options, RedactOptions):
                from priveopdf.engine.pdf_redaction import (
                    RedactionArea,
                    redact_to_candidate,
                    verify_redaction,
                )

                areas = tuple(RedactionArea(*area) for area in options.areas)
                expected, units = redact_to_candidate(
                    Path(f"/proc/self/fd/{fd}"), source, areas, candidate, progress
                )
                created = True
                report = verify_redaction(
                    candidate,
                    expected,
                    areas,
                    units,
                    progress=lambda done, count: progress(count + done, count * 2),
                )
                warnings = (
                    f"redaction_areas_{report.areas}",
                    f"redaction_pages_{report.redacted_pages}",
                )
            else:
                from priveopdf.engine.pdf_photocopy import (
                    build_image_pdf,
                    open_renderer,
                    refuse_filled_fields,
                    render_pixels,
                    source_geometry,
                    verify_image_pdf,
                )

                refuse_filled_fields(source)
                # Both libraries read the same held inode, even if the pathname is changed.
                renderer = open_renderer(Path(f"/proc/self/fd/{fd}"))
                document = renderer
                geometry = source_geometry(source, document)
                total = 2 * len(geometry)

                def pages():
                    for index, dimensions in enumerate(geometry):
                        yield render_pixels(document, index, dimensions)
                        progress(index + 1, total)

                expected = build_image_pdf(pages(), candidate)
                created = True
                renderer.close()
                renderer = None
                verify_image_pdf(
                    candidate,
                    expected,
                    progress=lambda done, count: progress(count + done, count * 2),
                )
            if unsigned_copy:
                _verify_unsigned(candidate)
        after = os.fstat(fd)
        current = source_path.stat(follow_symlinks=False)

        def identity(value):
            return (
                value.st_dev,
                value.st_ino,
                value.st_size,
                value.st_mtime_ns,
                value.st_ctime_ns,
            )

        if identity(before) != identity(after) or identity(before) != identity(current):
            raise ShareIntegrityError()
        return JobResult(
            True,
            (candidate,),
            warnings,
            "PDF verifie.",
            duration_ms=int((time.monotonic() - started) * 1000),
        )
    except pikepdf.PasswordError:
        if created:
            candidate.unlink(missing_ok=True)
        raise EncryptedPdfError() from None
    except pikepdf.PdfError as exc:
        if created:
            candidate.unlink(missing_ok=True)
        raise unreadable_pdf(exc) from None
    except BaseException:
        if created:
            candidate.unlink(missing_ok=True)
        raise
    finally:
        if renderer is not None:
            renderer.close()
        os.close(fd)
