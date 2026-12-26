"""Bounded OCR operation inside the existing isolated PDF worker."""

from __future__ import annotations

import hashlib
import math
import os
import stat
import time
from collections.abc import Callable
from pathlib import Path

import pikepdf
from PySide6.QtCore import QSize
from PySide6.QtGui import QImage, QTransform
from PySide6.QtPdf import QPdfDocument, QPdfDocumentRenderOptions

from priveopdf.domain.errors import (
    EncryptedPdfError,
    InputPathError,
    InvalidPageSelectionError,
    InvalidPdfError,
    OutputWriteError,
    PdfModError,
)
from priveopdf.domain.jobs import (
    OCR_LOW_CONFIDENCE,
    OCR_MAX_DOCUMENT_PAGES,
    OCR_MAX_SCANNED_PAGES,
    OCR_MAX_SCANNED_PIXELS,
    JobRequest,
    JobResult,
    OcrOptions,
)
from priveopdf.domain.ocr_languages import OCR_SUGGESTION_GROUPS, OCR_SUGGESTION_LANGUAGES
from priveopdf.engine.ocr_native import (
    SYSTEM_TESSDATA,
    OcrModelMissing,
    detect_turn,
    suggest_language,
    text_layer,
)
from priveopdf.engine.pdf_compression import (
    CompressionIntegrityError,
    SignedPdfError,
    _geometry,
    _reject_signatures,
    has_digital_signature,
    page_boxes,
    pdf_syntax_warnings,
    reject_decompression_bombs,
    strip_signatures,
    unreadable_pdf,
)
from priveopdf.engine.pdf_photocopy import (
    DPI,
    PhotocopyError,
    PhotocopyLimitError,
    PhotocopyRendererUnavailable,
    PhotocopyUnsupportedError,
    open_renderer,
    render_pixels,
    source_geometry,
)
from priveopdf.engine.pdf_watermark import balance_content
from priveopdf.utils.validation import prepare_pdf_output_path, validate_pdf_inputs


class OcrIntegrityError(PdfModError):
    user_message = "La copie OCR n'a pas pu etre verifiee. Aucun fichier cree."
    technical_code = "ocr_integrity"


class OcrUnsupportedError(PdfModError):
    user_message = "Cette geometrie ou ce formulaire PDF n'est pas encore pris en charge par l'OCR."
    technical_code = "ocr_unsupported"


class OcrLimitError(PdfModError):
    user_message = "Ce PDF depasse les limites de l'OCR local."
    technical_code = "ocr_limit"


class OcrRendererUnavailable(PdfModError):
    user_message = "Le rendu OCR est incompatible avec le budget memoire du worker."
    technical_code = "ocr_renderer_unavailable"


class OcrAlreadySearchable(PdfModError):
    user_message = "Toutes les pages contiennent deja du texte. Aucun fichier cree."
    technical_code = "ocr_already_searchable"


class OcrNoEligiblePages(PdfModError):
    user_message = "Aucun texte n'a ete reconnu sur les pages scannees."
    technical_code = "ocr_no_eligible_pages"


class OcrSignedError(PdfModError):
    user_message = "Ce PDF porte une signature. L'OCR est refuse."
    technical_code = "ocr_signed"


def _identity(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


# One point per pixel, at most four megapixels: a page with a small /UserUnit
# can declare 14400 x 14400 points without being large on paper.
_DIGEST_MAX_PIXELS = 4_000_000


def _small_render_digest(document: QPdfDocument, index: int) -> bytes:
    """Independent, bounded visual check for every page, including untouched pages."""
    size = document.pagePointSize(index)
    if not 0 < size.width() <= 14400 or not 0 < size.height() <= 14400:
        raise OcrUnsupportedError()
    scale = min(1.0, math.sqrt(_DIGEST_MAX_PIXELS / (size.width() * size.height())))
    options = QPdfDocumentRenderOptions()
    options.setRenderFlags(QPdfDocumentRenderOptions.RenderFlag.Annotations)
    image = document.render(
        index,
        QSize(math.ceil(size.width() * scale), math.ceil(size.height() * scale)),
        options,
    ).convertToFormat(QImage.Format.Format_RGBA8888)
    if image.isNull():
        raise OcrIntegrityError()
    return hashlib.sha256(bytes(image.constBits())).digest()


def _check_scanned_geometry(page: pikepdf.Page, dimensions: tuple[float, float]) -> None:
    """Refuse what would misplace the text layer; a quarter-turn /Rotate is supported.

    pikepdf places the overlay in the page's displayed orientation, the same one
    QtPdf renders for Tesseract (checked by test_ocr_layer_follows_page_rotation).
    qpdf ignores a real-number /Rotate that PDFium applies, and an extra `Q` in
    the page content would pop the graphics state that isolates the overlay.
    """
    box, crop = page_boxes(page)
    declared = page.obj.get("/Rotate", 0)
    if not isinstance(declared, int) or isinstance(declared, bool):
        raise OcrUnsupportedError()
    rotation = declared % 360
    if rotation not in {0, 90, 180, 270} or not _balanced_states(page):
        raise OcrUnsupportedError()
    shown = (box[2], box[3]) if rotation in {0, 180} else (box[3], box[2])
    if (
        box[:2] != (0.0, 0.0)
        or crop != box
        or float(page.obj.get("/UserUnit", 1)) != 1
        or any(annot is not None for annot in page.obj.get("/Annots", ()))  # Null: deleted.
        or not math.isclose(shown[0], dimensions[0], abs_tol=0.02)
        or not math.isclose(shown[1], dimensions[1], abs_tol=0.02)
    ):
        raise OcrUnsupportedError()


def _balanced_states(page: pikepdf.Page) -> bool:
    depth = 0
    for _operands, operator in pikepdf.parse_content_stream(page, "q Q"):
        depth += 1 if str(operator) == "q" else -1
        if depth < 0:
            return False
    return True


def detect_ocr_language(path: Path) -> str:
    """Sample one scan near the start. No extracted text, file or layer leaves this call."""
    installed = tuple(
        code
        for code in OCR_SUGGESTION_LANGUAGES
        if (SYSTEM_TESSDATA / f"{code}.traineddata").is_file()
    )
    if not installed:
        return ""
    validate_pdf_inputs((path,), minimum_count=1)
    dpi = 120
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            return ""
        with pikepdf.open(stream, attempt_recovery=False, suppress_warnings=True) as source:
            if source.is_encrypted or not 1 <= len(source.pages) <= OCR_MAX_DOCUMENT_PAGES:
                return ""
            reject_decompression_bombs(source)
            renderer = open_renderer(Path(f"/proc/self/fd/{stream.fileno()}"))
            try:
                for index in range(min(3, len(source.pages))):
                    if renderer.getAllText(index).text().strip():
                        continue
                    (geometry,) = source_geometry(
                        source,
                        renderer,
                        dpi=dpi,
                        max_total_bytes=3 * 3_000_000,
                        page_numbers=(index + 1,),
                    )
                    _check_scanned_geometry(source.pages[index], geometry)
                    page = render_pixels(renderer, index, geometry, dpi=dpi)
                    size = page.width, page.height
                    turn, certainty = detect_turn(page.pixels, size)
                    # There is time for only one sample. Ignore weak orientation
                    # votes and keep the normal word and script checks.
                    pixels, size = _turned(
                        page.pixels, size, turn if certainty >= _SAMPLE_TURN_CONFIDENCE else 0
                    )
                    straight = _deskew(pixels, size, dpi=dpi)
                    return suggest_language(
                        straight[0] if straight else pixels, size, installed, dpi
                    )
                return ""
            finally:
                renderer.close()


def _scanned_pixels(dimensions: tuple[float, float]) -> int:
    return math.ceil(dimensions[0] * DPI / 72) * math.ceil(dimensions[1] * DPI / 72)


# Above this orientation confidence the detected turn is trusted alone: the
# default of OCRmyPDF's --rotate-pages-threshold. Below it, both readings run
# and the one with the higher mean word confidence wins.
TRUSTED_TURN_CONFIDENCE = 14.0
# Language detection operates on a smaller sample and can decline a suggestion.
_SAMPLE_TURN_CONFIDENCE = 5.0
# Leave a clear first reading alone. This is independent of the UI warning at 70.
_CLEAR_TEXT_CONFIDENCE = 90


def _turned(pixels: bytes, size: tuple[int, int], turn: int) -> tuple[bytes, tuple[int, int]]:
    """The RGB page turned counter-clockwise by a quarter-turn multiple."""
    if turn == 0:
        return pixels, size
    width, height = size
    image = QImage(pixels, width, height, width * 3, QImage.Format.Format_RGB888)
    # In image coordinates (y down) a negative angle turns counter-clockwise.
    image = image.transformed(QTransform().rotate(-turn))
    if image.isNull():
        raise OcrIntegrityError()
    width, height = image.width(), image.height()
    data, stride = image.constBits(), image.bytesPerLine()
    rows = (bytes(data[y * stride : y * stride + width * 3]) for y in range(height))
    return b"".join(rows), (width, height)


def _restore_contrast(pixels: bytes, size: tuple[int, int]) -> bytes | None:
    """Stretch faint ink on an OCR-only copy without moving any pixel."""
    from PIL import Image, ImageChops, ImageFilter, ImageOps

    gray = Image.frombytes("RGB", size, pixels).convert("L")
    low, high = gray.getextrema()
    if isinstance(low, tuple) or isinstance(high, tuple):
        return None
    if high - low < 8:
        return None
    dark = sum(gray.histogram()[:112]) > size[0] * size[1] // 2
    if dark:
        gray = ImageOps.invert(gray)
    # A global stretch alone would amplify the strokes less than fourfold.
    if high - low >= 64:
        # A binding or a shadow can span the whole tonal range despite faint ink.
        # At 200 dpi, estimate the paper locally over ~5 mm, then discard small
        # deviations caused by JPEG noise before stretching the remaining strokes.
        background = gray.filter(ImageFilter.BoxBlur(20))
        ink = ImageChops.subtract(background, gray)
        boosted = ink.point([255 - min(255, max(0, d - 3) * 16) for d in range(256)])
    else:
        boosted = ImageOps.autocontrast(gray)
    return boosted.convert("RGB").tobytes()


def _ink_mask(pixels: bytes, size: tuple[int, int], threshold: int):
    """Retain strokes against their local paper colour on a small thumbnail."""
    from PIL import Image, ImageChops, ImageFilter

    sample = Image.frombytes("RGB", size, pixels).convert("L")
    sample.thumbnail((640, 640), Image.Resampling.BOX)
    ink = ImageChops.subtract(sample.filter(ImageFilter.BoxBlur(4)), sample)
    return ink.point([0] * threshold + [255] * (256 - threshold))


def _short_line_turns(pixels: bytes, size: tuple[int, int]) -> tuple[int, ...]:
    """If OSD has too few letters, try both directions of one narrow Latin text line."""
    mask = _ink_mask(pixels, size, 64)
    box = mask.getbbox()
    if box:
        x, y = mask.getprojection()
        width, height = box[2] - box[0], box[3] - box[1]
        projection = x if width > height else y
        # Require multiple separated strokes, not a dark binding or a border.
        if (
            max(width, height) >= 8 * min(width, height)
            and bytes(projection).count(b"\x00\x01") >= 5
        ):
            return (0, 180) if width > height else (90, 270)
    return (0,)


def _deskew(
    pixels: bytes, size: tuple[int, int], *, dpi: int = DPI
) -> tuple[bytes, pikepdf.Matrix] | None:
    """Straighten clear lines in a bounded OCR sample, with the inverse PDF transform."""
    from PIL import Image

    width, height = size
    if min(size) < 100 or max(size) > 3 * min(size):
        return None
    mask = _ink_mask(pixels, size, 7)
    if mask.histogram()[255] < 50:
        return None

    def score(angle: float) -> int:
        # Rows of text project onto narrow bands when horizontal. Compensate
        # for the different widths of the expanded thumbnail at each angle.
        upright = mask.rotate(angle, expand=True)
        rows = upright.resize((1, upright.height), Image.Resampling.BOX).tobytes()
        return sum(row * row for row in rows) * upright.width**2

    # Only try a second OCR pass for a strong peak within the correction
    # range. Sampling beyond 15° avoids treating a steeper tilt as 15°.
    coarse = max(range(-16, 17, 2), key=score)
    if coarse == 0:
        return None
    angle = max((coarse + step / 4 for step in range(-4, 5)), key=score)
    if not 2 <= abs(angle) <= 15 or score(angle) < 1.45 * score(0):
        return None

    # Keep the same pixel count and fit all four corners, including marginal
    # text. Pillow maps output pixels to input pixels, with y pointing down.
    theta = math.radians(angle)
    scale = math.cos(theta) + abs(math.sin(theta)) * max(size) / min(size)
    a, b = scale * math.cos(theta), scale * math.sin(theta)
    dx, dy = width * (1 - a), height * (1 - a)
    affine = (a, -b, (dx + height * b) / 2, b, a, (dy - width * b) / 2)
    gray = Image.frombytes("RGB", size, pixels).convert("L")
    corrected = gray.transform(
        size, Image.Transform.AFFINE, affine, Image.Resampling.BILINEAR, fillcolor=255
    )
    # The same mapping in bottom-up PDF points places each invisible glyph
    # over the original, slanted pixels without changing the displayed page.
    inverse = pikepdf.Matrix(a, -b, b, a, (dx - height * b) * 36 / dpi, (dy + width * b) * 36 / dpi)
    return corrected.convert("RGB").tobytes(), inverse


def _recognize(
    pixels: bytes, size: tuple[int, int], base: Path, languages: tuple[str, ...]
) -> tuple[Path, bool, int, int, pikepdf.Matrix | None]:
    """Return the best layer and the transforms needed to position it.

    A second reading either tests another orientation or improves a weak
    scan. All temporary layers except the winner are discarded.
    """
    turn, certainty = detect_turn(pixels, size)
    if not turn and not certainty and all(code in OCR_SUGGESTION_GROUPS[0] for code in languages):
        attempts = _short_line_turns(pixels, size)
    else:
        attempts = (turn,) if turn == 0 or certainty >= TRUSTED_TURN_CONFIDENCE else (turn, 0)
    best: tuple[bool, int, int, Path, pikepdf.Matrix | None] | None = None
    try:
        for attempt in attempts:
            turned, turned_size = _turned(pixels, size, attempt)
            transform = None
            if len(attempts) == 2 and attempt and attempt == turn:
                # Preserve one unmodified reading if the orientation is uncertain.
                straight = _deskew(turned, turned_size)
                if straight:
                    turned, transform = straight
            layer, found, confidence = text_layer(
                turned, turned_size, base.with_name(f"{base.name}-{attempt}"), languages=languages
            )
            if best is None or (found, confidence) > best[:2]:
                if best is not None:
                    best[3].unlink(missing_ok=True)
                best = (found, confidence, attempt, layer, transform)
            else:
                layer.unlink(missing_ok=True)
            if not attempt and found and confidence >= _CLEAR_TEXT_CONFIDENCE:
                break
        # Keep the previous two-pass bound. A page which already needed two
        # orientation attempts does not get a third recognition.
        if (
            len(attempts) == 1
            and best is not None
            and (not best[0] or best[1] < _CLEAR_TEXT_CONFIDENCE)
        ):
            adjusted = None
            transform = None
            if not best[0] or best[1] < OCR_LOW_CONFIDENCE:
                adjusted = _restore_contrast(turned, turned_size)
            straight = _deskew(adjusted or turned, turned_size)
            if straight:
                adjusted, transform = straight
            if adjusted is not None:
                layer, found, confidence = text_layer(
                    adjusted,
                    turned_size,
                    base.with_name(f"{base.name}-retry"),
                    languages=languages,
                )
                if found and confidence > best[1] and (best[0] or confidence >= OCR_LOW_CONFIDENCE):
                    best[3].unlink(missing_ok=True)
                    best = (found, confidence, turn, layer, transform)
                else:
                    layer.unlink(missing_ok=True)
    except BaseException:
        if best is not None:
            best[3].unlink(missing_ok=True)
        raise
    if best is None:
        raise OcrIntegrityError()
    found, confidence, turn, layer, correction = best
    return layer, found, turn, confidence, correction


def _place_layer(
    pdf: pikepdf.Pdf,
    page: pikepdf.Page,
    layer: pikepdf.Page,
    turn: int,
    correction: pikepdf.Matrix | None,
) -> None:
    """Lay the text over the glyphs without changing how the page is displayed.

    pikepdf draws an overlay upright on the page as displayed. For a text read
    after a counter-clockwise turn, the page is shown turned the same way while
    the overlay is placed, then its own /Rotate is restored.
    """
    if correction is not None:
        layer.contents_add(correction.encode() + b" cm\n", prepend=True)
    balance_content(pdf, page)
    original = page.obj.get("/Rotate")
    if turn:
        page.Rotate = (int(original or 0) - turn) % 360
    try:
        # The MediaBox, not the TrimBox pikepdf would choose by default.
        page.add_overlay(layer, rect=pikepdf.Rectangle(*page_boxes(page)[0]))
    finally:
        if original is None:
            if "/Rotate" in page.obj:
                del page.obj["/Rotate"]
        else:
            page.obj["/Rotate"] = original


def run_ocr_job(
    job: JobRequest, started: float, progress: Callable[[int, int], None] = lambda *_: None
) -> JobResult:
    """Create and verify a private candidate; ProcessSupervisor publishes it.

    Every page without extractable text is recognized; pages that already carry
    text (native or mixed) are left exactly as they were. With ``page_numbers``
    (OCR10), only the chosen pages are considered; the others stay intact and
    the page limits apply to the chosen scanned pages alone.
    """
    options = job.require_options(OcrOptions)
    source_path = job.input_files[0]
    validate_pdf_inputs((source_path,), minimum_count=1)
    candidate = prepare_pdf_output_path(
        options.output_path, job.input_files, allowed_dir=job.output_dir
    )
    if any(not (SYSTEM_TESSDATA / f"{code}.traineddata").is_file() for code in options.languages):
        raise OcrModelMissing()
    try:
        fd = os.open(source_path, os.O_RDONLY | os.O_NOFOLLOW)
    except OSError:
        raise InputPathError() from None
    original_renderer = None
    output_created = False
    completed = False
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):
            raise InputPathError()
        with os.fdopen(fd, "rb", closefd=False) as stream:
            try:
                source = pikepdf.open(stream, attempt_recovery=False, suppress_warnings=True)
            except pikepdf.PasswordError:
                raise EncryptedPdfError() from None
            except pikepdf.PdfError as exc:
                raise unreadable_pdf(exc) from None
            with source:
                reject_decompression_bombs(source)
                if pdf_syntax_warnings(source):
                    raise InvalidPdfError()
                unsigned_copy = False
                try:
                    _reject_signatures(source)
                except SignedPdfError:
                    # The copy may drop the signatures OCR would invalidate, on
                    # the user's explicit choice (E4).
                    if not options.allow_unsigned_copy:
                        raise OcrSignedError() from None
                    unsigned_copy = True
                except CompressionIntegrityError:
                    raise OcrIntegrityError() from None
                original_renderer = open_renderer(Path(f"/proc/self/fd/{fd}"))
                geometry = source_geometry(source, original_renderer, max_total_bytes=None)
                count = len(geometry)
                if count > OCR_MAX_DOCUMENT_PAGES:
                    raise OcrLimitError()
                original_geometry = _geometry(source)
                original_text = tuple(
                    original_renderer.getAllText(index).text() for index in range(count)
                )
                chosen = _chosen_page_indexes(options.page_numbers, count)
                scanned = tuple(
                    index
                    for index in range(count)
                    if index in chosen and not original_text[index].strip()
                )
                if not scanned:
                    raise OcrAlreadySearchable()
                if (
                    len(scanned) > OCR_MAX_SCANNED_PAGES
                    or sum(_scanned_pixels(geometry[index]) for index in scanned)
                    > OCR_MAX_SCANNED_PIXELS
                ):
                    raise OcrLimitError()
                for index in scanned:
                    _check_scanned_geometry(source.pages[index], geometry[index])
                original_renders = tuple(
                    _small_render_digest(original_renderer, index) for index in range(count)
                )
                # One step per recognized page, then one per verified page.
                total_steps = len(scanned) + count
                recognized: set[int] = set()
                scores: list[int] = []
                for step, index in enumerate(scanned, start=1):
                    rendered = render_pixels(original_renderer, index, geometry[index])
                    layer, found, turn, confidence, correction = _recognize(
                        rendered.pixels,
                        (rendered.width, rendered.height),
                        job.output_dir / f"ocr-layer-{index + 1}",
                        options.languages,
                    )
                    del rendered
                    try:
                        if found:
                            with pikepdf.open(
                                layer, attempt_recovery=False, suppress_warnings=True
                            ) as overlay:
                                if len(overlay.pages) != 1 or pdf_syntax_warnings(overlay):
                                    raise OcrIntegrityError()
                                _place_layer(
                                    source, source.pages[index], overlay.pages[0], turn, correction
                                )
                            recognized.add(index)
                            scores.append(confidence)
                    finally:
                        layer.unlink(missing_ok=True)
                    progress(step, total_steps)
                if not recognized:
                    raise OcrNoEligiblePages()
                if unsigned_copy:
                    strip_signatures(source)
                output_fd = os.open(candidate, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                output_created = True
                with os.fdopen(output_fd, "wb") as output:
                    source.save(output, fix_metadata_version=False)
                original_renderer.close()
                original_renderer = None
                _verify_candidate(
                    candidate,
                    original_geometry,
                    original_text,
                    original_renders,
                    recognized,
                    lambda done: progress(len(scanned) + done, total_steps),
                )
                if unsigned_copy:
                    with pikepdf.open(
                        candidate, attempt_recovery=False, suppress_warnings=True
                    ) as result:
                        if has_digital_signature(result):
                            raise OcrIntegrityError()
        if _identity(before) != _identity(os.fstat(fd)) or _identity(before) != _identity(
            source_path.stat(follow_symlinks=False)
        ):
            raise OcrIntegrityError()
        states = (
            f"ocr_pages_recognized_{len(recognized)}",
            f"ocr_pages_text_present_{count - len(scanned)}",
            f"ocr_pages_no_text_{len(scanned) - len(recognized)}",
        )
        if options.report_quality:
            weak = sum(score < OCR_LOW_CONFIDENCE for score in scores)
            states = (*states, f"ocr_quality_{sum(scores)}_{weak}")
        result = JobResult(
            True,
            (candidate,),
            states,
            "Copie OCR verifiee.",
            duration_ms=int((time.monotonic() - started) * 1000),
        )
        completed = True
        return result
    except PhotocopyRendererUnavailable:
        raise OcrRendererUnavailable() from None
    except PhotocopyLimitError:
        raise OcrLimitError() from None
    except PhotocopyUnsupportedError:
        raise OcrUnsupportedError() from None
    except PhotocopyError:
        raise OcrIntegrityError() from None
    except OSError:
        raise OutputWriteError() from None
    except (pikepdf.PdfError, ValueError, TypeError, AttributeError):
        raise OcrIntegrityError() from None
    finally:
        if output_created and not completed:
            candidate.unlink(missing_ok=True)
        if original_renderer is not None:
            original_renderer.close()
        os.close(fd)


def _chosen_page_indexes(page_numbers: tuple[int, ...], count: int) -> frozenset[int]:
    """0-based indexes of the pages to consider: all of them without a choice (OCR10)."""

    if not page_numbers:
        return frozenset(range(count))
    if any(number > count for number in page_numbers):
        raise InvalidPageSelectionError()
    return frozenset(number - 1 for number in page_numbers)


def _verify_candidate(
    candidate: Path,
    geometry: tuple[tuple[object, ...], ...],
    native_text: tuple[str, ...],
    renders: tuple[bytes, ...],
    recognized: set[int],
    progress: Callable[[int], None],
) -> None:
    verifier = open_renderer(candidate)
    try:
        with pikepdf.open(candidate, attempt_recovery=False, suppress_warnings=True) as result:
            if (
                result.is_encrypted
                or pdf_syntax_warnings(result)
                or _geometry(result) != geometry
                or len(result.pages) != len(native_text)
                or verifier.pageCount() != len(native_text)
            ):
                raise OcrIntegrityError()
            for index, old_text in enumerate(native_text):
                new_text = verifier.getAllText(index).text()
                if (
                    (index in recognized and (not new_text.strip() or new_text == old_text))
                    or (index not in recognized and new_text != old_text)
                    or _small_render_digest(verifier, index) != renders[index]
                ):
                    raise OcrIntegrityError()
                progress(index + 1)
    finally:
        verifier.close()
