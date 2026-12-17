"""Adjust visible page boundaries. Cropping never redacts page content."""

from __future__ import annotations

import math
import os
import stat
from pathlib import Path
from typing import BinaryIO

import pikepdf

from priveopdf.domain.errors import (
    EncryptedPdfError,
    InputPathError,
    InvalidPageSelectionError,
    InvalidPdfError,
    OutputWriteError,
    PdfModError,
)
from priveopdf.domain.jobs import CropMargins, RotateOptions
from priveopdf.domain.page_ranges import validate_page_numbers
from priveopdf.engine.pdf_compression import (
    CompressionIntegrityError,
    SignedPdfError,
    _geometry,
    _reject_signatures,
    pdf_syntax_warnings,
    reject_decompression_bombs,
)
from priveopdf.utils.secure_paths import atomic_write_no_replace_tracked
from priveopdf.utils.validation import validate_pdf_inputs


class CropSignedError(PdfModError):
    technical_code = "crop_signed"
    user_message = "Le recadrage refuse les PDF signes numeriquement."


def _crop_box(page: pikepdf.Page, margins: CropMargins) -> list[float]:
    # /Rotate rotates the page clockwise. A left margin in PDF coordinates
    # therefore corresponds to the top of a page displayed at 90 degrees.
    rotation = page.obj.get("/Rotate", 0)
    if type(rotation) is not int or rotation % 90:
        raise InvalidPdfError()
    turns = (rotation // 90) % 4
    left, top, right, bottom = margins[turns:] + margins[:turns]
    media, crop = tuple(map(float, page.mediabox)), tuple(map(float, page.cropbox))
    if len(media) != 4 or len(crop) != 4 or not all(math.isfinite(v) for v in media + crop):
        raise InvalidPdfError()
    x0, y0 = max(media[0], crop[0]), max(media[1], crop[1])
    x1, y1 = min(media[2], crop[2]), min(media[3], crop[3])
    width, height = x1 - x0, y1 - y0
    if not (1 < width <= 14400 and 1 < height <= 14400):
        raise InvalidPdfError()
    box = [
        x0 + width * left / 100,
        y0 + height * bottom / 100,
        x1 - width * right / 100,
        y1 - height * top / 100,
    ]
    if box[2] - box[0] <= 1 or box[3] - box[1] <= 1:
        raise InvalidPdfError()
    return box


def _identity(s: os.stat_result) -> tuple[int, ...]:
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def crop_pages(path: Path, output: Path, options: RotateOptions) -> None:
    """Verify every page's geometry in the private file before publication."""
    margins = options.crop_margins
    if margins is None:
        raise InvalidPageSelectionError()
    validate_pdf_inputs((path,), minimum_count=1)
    try:
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as stream:
            before = os.fstat(stream.fileno())
            identity = _identity(before)
            if not stat.S_ISREG(before.st_mode) or (
                options.source_identity is not None and options.source_identity != identity
            ):
                raise InputPathError()
            with pikepdf.open(stream, attempt_recovery=False, suppress_warnings=True) as pdf:
                reject_decompression_bombs(pdf)
                if pdf_syntax_warnings(pdf):
                    raise InvalidPdfError()
                _reject_signatures(pdf)
                try:
                    validate_page_numbers(options.page_numbers, len(pdf.pages))
                except ValueError:
                    raise InvalidPageSelectionError() from None
                # Derive the expected geometry from the untouched source. This also
                # checks that unrelated pages and their boxes have not moved.
                expected = list(_geometry(pdf))
                for number in set(options.page_numbers):
                    page = pdf.pages[number - 1]
                    box = pikepdf.Array(_crop_box(page, margins))
                    media, _, *rest = expected[number - 1]
                    expected[number - 1] = (media, tuple(box), *rest)
                    page.cropbox = box

                def write_verified(target: BinaryIO) -> None:
                    pdf.save(target)
                    target.seek(0)
                    with pikepdf.open(target, attempt_recovery=False) as result:
                        if _geometry(result) != tuple(expected) or pdf_syntax_warnings(result):
                            raise OutputWriteError()
                    if (
                        _identity(os.fstat(stream.fileno())) != identity
                        or _identity(path.stat(follow_symlinks=False)) != identity
                    ):
                        raise InputPathError()

                atomic_write_no_replace_tracked(
                    output, write_verified, (path,), required_suffix=".pdf"
                ).close()
    except SignedPdfError:
        raise CropSignedError() from None
    except pikepdf.PasswordError:
        raise EncryptedPdfError() from None
    except (pikepdf.PdfError, CompressionIntegrityError, TypeError, ValueError):
        raise InvalidPdfError() from None
    except OSError:
        raise InputPathError() from None
