"""Reader exports. Both passes run in the isolated PDF worker."""

from __future__ import annotations

import os
import stat
import time
from collections.abc import Callable
from typing import BinaryIO

import pikepdf

from priveopdf.domain.errors import (
    EncryptedPdfError,
    InputPathError,
    InvalidPdfError,
    OutputWriteError,
    PdfModError,
)
from priveopdf.domain.jobs import CopyPdfOptions, JobRequest, JobResult
from priveopdf.engine.pdf_compression import (
    _reject_signatures,
    pdf_syntax_warnings,
    reject_decompression_bombs,
    unreadable_pdf,
)
from priveopdf.utils.secure_paths import atomic_write_no_replace
from priveopdf.utils.validation import validate_pdf_inputs

_BLOCK = 1024 * 1024


class _BookmarkError(PdfModError):
    technical_code = "copy_bookmarks_failed"


def _outline_copy(original: BinaryIO, output: BinaryIO, pages: tuple[int, ...]) -> None:
    """Retain the existing outline and verify every added destination before publishing."""
    try:
        with pikepdf.open(original, attempt_recovery=False) as pdf:
            count = len(pdf.pages)
            if pdf.is_encrypted or pages[-1] > count:
                raise _BookmarkError()
            _reject_signatures(pdf)
            reject_decompression_bombs(pdf)
            with pdf.open_outline(max_depth=32, strict=True) as outline:
                prior = len(outline.root)
                pending = [(item, 0) for item in outline.root]
                budget = 1000 - len(pages)
                while pending:
                    item, level = pending.pop()
                    budget -= 1
                    if budget < 0 or level >= 32:
                        raise _BookmarkError()
                    pending.extend((child, level + 1) for child in item.children)
                for number in pages:
                    outline.root.append(pikepdf.OutlineItem(str(number), number - 1))
            pdf.save(output)
        output.seek(0)
        with pikepdf.open(output, attempt_recovery=False) as checked:
            if len(checked.pages) != count or pdf_syntax_warnings(checked):
                raise _BookmarkError()
            items = checked.open_outline(max_depth=32, strict=True).root
            if len(items) != prior + len(pages):
                raise _BookmarkError()
            for item, number in zip(items[prior:], pages, strict=True):
                if (
                    item.title != str(number)
                    or not isinstance(item.destination, pikepdf.Array)
                    or item.destination[0].objgen != checked.pages[number - 1].obj.objgen
                ):
                    raise _BookmarkError()
    except (
        PdfModError,
        pikepdf.PdfError,
        pikepdf.OutlineStructureError,
        ValueError,
        TypeError,
        IndexError,
    ):
        raise _BookmarkError() from None


def run_copy_job(
    job: JobRequest, started: float, progress: Callable[[int, int], None] = lambda *_: None
) -> JobResult:
    (source,) = job.input_files
    validate_pdf_inputs(job.input_files)
    options = job.require_options(CopyPdfOptions)
    expected = options.source_identity

    def require_same(info: os.stat_result) -> None:
        if (
            not stat.S_ISREG(info.st_mode)
            or (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
            != expected
        ):
            raise InputPathError()

    try:
        fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise InputPathError() from None
    with os.fdopen(fd, "rb") as original:
        require_same(os.fstat(fd))
        try:
            with pikepdf.open(original, attempt_recovery=False, suppress_warnings=True) as pdf:
                if not len(pdf.pages):
                    raise InvalidPdfError()
        except pikepdf.PasswordError:
            raise EncryptedPdfError() from None
        except pikepdf.PdfError as exc:
            raise unreadable_pdf(exc) from None

        def write_and_verify(output: BinaryIO) -> None:
            if options.bookmark_pages:
                original.seek(0)
                _outline_copy(original, output, options.bookmark_pages)
                require_same(os.fstat(fd))
                require_same(source.stat(follow_symlinks=False))
                return
            size = expected[2]
            blocks = (size + _BLOCK - 1) // _BLOCK
            # The progress protocol accepts at most 1,000 steps, whatever the size.
            steps = blocks * 2
            stride = (steps + 999) // 1000
            for verify in (False, True):
                original.seek(0)
                output.seek(0)
                for index in range(blocks):
                    length = min(_BLOCK, size - index * _BLOCK)
                    data = original.read(length)
                    if len(data) != length:
                        raise InputPathError()
                    if verify:
                        if data != output.read(length):
                            raise OutputWriteError()
                    elif output.write(data) != length:
                        raise OutputWriteError()
                    done = (blocks if verify else 0) + index + 1
                    if done % stride == 0 or done == steps:
                        progress((done + stride - 1) // stride, (steps + stride - 1) // stride)
                if original.read(1):
                    raise InputPathError()
            if output.read(1):
                raise OutputWriteError()
            require_same(os.fstat(fd))
            require_same(source.stat(follow_symlinks=False))

        target = atomic_write_no_replace(
            options.output_path,
            write_and_verify,
            job.input_files,
            allowed_dir=job.output_dir,
            required_suffix=".pdf",
        )
    return JobResult(
        True, (target,), (), "Copie vérifiée.", duration_ms=int((time.monotonic() - started) * 1000)
    )
