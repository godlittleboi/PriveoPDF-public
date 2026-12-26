"""A short, explicit queue of independent single-document OCR requests."""

from __future__ import annotations

import os
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path

from priveopdf.app.settings import AppSettings
from priveopdf.domain.jobs import JobRequest, JobResult, OcrOptions, OperationType, ocr_quality
from priveopdf.ui.components import (
    job_result_message,
    output_suffix,
    proposed_output_directory,
    suggest_output_path,
)
from priveopdf.ui.i18n import Locale, tr
from priveopdf.workers.document_metadata_cache import LocalFileFingerprint, local_file_fingerprint

MAX_BATCH = 50


def quality_message(result: JobResult, locale: Locale) -> str:
    if result.success and len(result.warnings) == 4:
        count = result.warnings[0].removeprefix("ocr_pages_recognized_")
        if count.isdecimal() and len(count) <= 2:
            quality = ocr_quality(result.warnings[-1], int(count))
            if quality:
                return tr("ocr.quality", locale, score=quality[0], weak=quality[1])
    return ""


@dataclass(frozen=True)
class BatchItem:
    source: Path
    fingerprint: LocalFileFingerprint
    output: Path

    def issue(self) -> str:
        # A source out of reach has no fingerprint; Path would raise for it.
        if local_file_fingerprint(self.source) != self.fingerprint or self.source.is_symlink():
            return "input_path_error"
        with suppress(OSError):  # Raised by a destination out of reach.
            if not os.path.lexists(self.output) and self.output.parent.is_dir():
                return ""
        return "dangerous_output"

    def request(self, languages: tuple[str, ...]) -> JobRequest:
        return JobRequest(
            OperationType.OCR_PDF,
            (self.source,),
            self.output.parent,
            OcrOptions(self.output, languages, allow_unsigned_copy=False, report_quality=True),
        )


def plan_batch(
    sources: tuple[Path, ...], directory: Path | None, settings: AppSettings, locale: Locale
) -> tuple[tuple[BatchItem, ...], str]:
    """Freeze collision-free names before the user starts the batch."""
    if not 2 <= len(sources) <= MAX_BATCH:
        return (), "ocr.batch.count"
    folder = directory or proposed_output_directory(sources[0], settings)
    reserved: set[str] = set()
    identities: set[tuple[int, int]] = set()
    items: list[BatchItem] = []

    def taken(path: Path) -> bool:
        return path.name.casefold() in reserved or os.path.lexists(path)

    for source in sources:
        fingerprint = local_file_fingerprint(source)
        if fingerprint is None or source.is_symlink() or source.suffix.lower() != ".pdf":
            return (), "ocr.batch.source"
        key = (fingerprint.device, fingerprint.inode)
        if key in identities:
            return (), "ocr.batch.duplicate"
        identities.add(key)
        output = suggest_output_path(
            folder,
            source.stem,
            output_suffix("ocr_pdf", locale),
            exists=taken,
            neutral_names=settings.neutral_output_names(),
        )
        if taken(output):
            return (), "ocr.batch.collision"
        reserved.add(output.name.casefold())
        items.append(BatchItem(source, fingerprint, output))
    return tuple(items), ""


@dataclass
class BatchRun:
    items: tuple[BatchItem, ...]
    languages: tuple[str, ...]
    results: list[JobResult] = field(default_factory=list)
    cancelled: bool = False

    def progress(self, locale: Locale) -> str:
        return tr("ocr.batch.progress", locale, index=len(self.results) + 1, total=len(self.items))

    def summary(self, locale: Locale) -> str:
        kept = sum(result.success for result in self.results)
        cancelled = self.cancelled and kept < len(self.items)
        lines = [
            tr(
                "ocr.batch.cancelled" if cancelled else "ocr.batch.finished",
                locale,
                count=kept,
                total=len(self.items),
            )
        ]
        # The numbered source list above the action uses plain text. Keep paths
        # and source names out of the summary and diagnostics.
        for index in range(len(self.items)):
            if index >= len(self.results):
                text = tr("ocr.batch.skipped", locale)
            else:
                result = self.results[index]
                if result.technical_detail == "dangerous_output":
                    text = tr("ocr.batch.collision", locale)
                elif result.technical_detail == "input_path_error":
                    text = tr("ocr.batch.source", locale)
                else:
                    text = job_result_message(result, locale, "ocr")
                    if quality := quality_message(result, locale):
                        text += " " + quality
            lines.append(f"{index + 1}. {text}")
        return "\n".join(lines)

    def result(self, locale: Locale) -> JobResult:
        outputs = tuple(
            path for result in self.results if result.success for path in result.output_files
        )
        complete = len(outputs) == len(self.items)
        # A failed JobResult cannot claim output files. Per-file outcomes
        # remain visible, including copies already published by the supervisor.
        return JobResult(
            complete,
            outputs if complete else (),
            (),
            self.summary(locale),
            "" if complete else ("user_cancelled" if self.cancelled else "ocr_batch_incomplete"),
            duration_ms=sum(result.duration_ms for result in self.results),
        )
