"""A memory-only queue. Each action retains its own source checks and supervisor."""

from __future__ import annotations

import hashlib
import os
import re
import threading
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Literal

from priveopdf.domain.composition import MAX_SOURCES, Step
from priveopdf.domain.jobs import (
    LONG_JOB_BUDGETS,
    MAX_OPTION_SEQUENCE_ITEMS,
    ConversionOptions,
    CopyPdfOptions,
    InsertBlankPageOptions,
    JobRequest,
    JobResult,
    OperationType,
    RotateOptions,
    SplitOptions,
    conversion_page_limit,
)
from priveopdf.domain.page_plans import MAX_SPLIT_FILES, every_n_pages_groups
from priveopdf.utils.secure_paths import portable_filename_stem
from priveopdf.workers.composition import Composition
from priveopdf.workers.local_tasks import LocalError, fingerprint
from priveopdf.workers.office_conversion import (
    OfficeConversion,
    OfficeError,
    OfficeRequest,
    SheetInventory,
    valid_sheet_name,
)
from priveopdf.workers.process_supervisor import ProcessSupervisor, ResourceLimits

LIMIT = 50


@dataclass(frozen=True)
class Workflow:
    steps: tuple[Step, ...]
    name: str = field(default="", repr=False)


@dataclass(frozen=True)
class Entry:
    tool: str
    sources: tuple[Path, ...]
    target: Path | None
    request: (
        JobRequest
        | OfficeRequest
        | Workflow
        | Literal["copy", "text", "compare", "inspect", "verify"]
    ) = field(repr=False)
    stamps: tuple[tuple[int, ...], ...] = field(init=False, repr=False)
    all_pages: bool = False
    expected_fingerprint: str = field(default="", repr=False)
    # A workbook's indexes never apply to another workbook. Keep the exact
    # names only in the in-memory queue when a subset has been selected.
    sheet_names: tuple[str, ...] = field(default=(), repr=False)

    # Retain the user's intent, not just the first PDF's resolved page numbers.
    split_size: int = 0
    at_end: bool = False

    def __post_init__(self) -> None:
        if self.expected_fingerprint and (
            self.request != "verify" or not re.fullmatch(r"[0-9a-f]{64}", self.expected_fingerprint)
        ):
            raise ValueError("invalid expected fingerprint")
        if not self.sources or any(not p.is_absolute() for p in self.sources):
            raise ValueError("source")
        # Never raises, unlike Path.exists: the job answers for a folder out of reach.
        if self.target is not None and os.path.lexists(self.target):
            raise LocalError("collision")
        object.__setattr__(self, "stamps", tuple(fingerprint(p) for p in self.sources))
        if isinstance(self.request, Workflow):
            merges = sum(step.kind == "merge" for step in self.request.steps)
            if len(self.sources) > MAX_SOURCES or merges != int(len(self.sources) > 1):
                raise ValueError("invalid workflow inputs")
            if len(set(self.stamps)) != len(self.stamps):
                raise LocalError("batch_duplicate")
        if isinstance(self.request, OfficeRequest):
            if (
                self.sources != (self.request.source,)
                or self.target is None
                or self.target != self.request.output
            ):
                raise ValueError("office source or destination")
            if self.sheet_names and (
                self.request.kind != "excel"
                or self.all_pages
                or len(self.sheet_names) > 256
                or len(set(self.sheet_names)) != len(self.sheet_names)
                or not all(map(valid_sheet_name, self.sheet_names))
            ):
                raise ValueError("sheet names")
        if isinstance(self.request, JobRequest):
            if self.request.input_files != self.sources or self.request.options.get(
                "replace_input"
            ):
                raise ValueError("replacement")
            if self.request.options.get("output_path") != self.target:
                raise ValueError("output")

    @property
    def series_base(self) -> Path | None:
        if (
            self.target is None
            and isinstance(self.request, JobRequest)
            and isinstance(self.request.options, (ConversionOptions, SplitOptions))
        ):
            base = self.request.options.base_name or portable_filename_stem(self.sources[0].stem)
            return self.request.output_dir / base
        return None

    @property
    def secret(self) -> bool:
        return isinstance(self.request, JobRequest) and (
            self.request.password is not None or self.request.owner_password is not None
        )

    def verify(self) -> None:
        if tuple(fingerprint(p) for p in self.sources) != self.stamps:
            raise LocalError("changed")
        if self.target is not None and os.path.lexists(self.target):
            raise LocalError("collision")

    @property
    def reusable(self) -> bool:
        if self.request == "compare":
            return len(self.sources) == 2
        if isinstance(self.request, Workflow):
            return True
        if len(self.sources) != 1:
            return (
                isinstance(self.request, JobRequest)
                and not self.secret
                and (self.tool, self.request.operation)
                in {
                    ("merge", OperationType.MERGE_PDFS),
                    ("insert", OperationType.INSERT_PDF_PAGES),
                }
            )
        if isinstance(self.request, OfficeRequest):
            return self.request.kind != "excel" or self.all_pages or bool(self.sheet_names)
        if not isinstance(self.request, JobRequest):
            return True
        options = self.request.options
        if (
            options.get("replace_input")
            or options.get("allow_unsigned_copy")
            or options.get("keep_text")
        ):
            return False
        if self.tool == "share_check":
            return self.request.operation == OperationType.REMOVE_METADATA and not options.get(
                "deep_clean"
            )
        if self.tool == "rotate" and options.get("crop_margins"):
            return False
        return self.tool in {
            "compress",
            "convert_pdf",
            "html_to_pdf",
            "create_pdf",
            "extract",
            "remove",
            "split",
            "reorder",
            "blank_page",
            "rotate",
            "ocr_pdf",
            "watermark",
            "protect",
            "unlock_pdf",
        }

    def repeat(self, source: Path, output: Path, base_name: str) -> Entry:
        if not self.reusable:
            raise ValueError("interactive")
        request = self.request
        target: Path | None = output
        if source in self.sources[1:]:
            raise LocalError("source")
        sources = (source, *self.sources[1:])
        if request == "compare":
            return Entry(self.tool, (self.sources[0], source), None, "compare")
        if request in ("verify", "inspect"):
            return Entry(
                self.tool, (source,), None, request, expected_fingerprint=self.expected_fingerprint
            )
        if isinstance(request, JobRequest):
            options = request.options.as_dict()
            if self.target:
                options["output_path"] = output
            else:
                target = None
            if request.operation in {OperationType.SPLIT_BY_RANGES, OperationType.CONVERT_PDF}:
                options["base_name"] = base_name
            if options.get("source_identity"):
                options["source_identity"] = fingerprint(source)
            request = JobRequest(
                request.operation,
                sources,
                output.parent,
                options,
                password=request.password,
                owner_password=request.owner_password,
            )
        elif isinstance(request, OfficeRequest):
            request = OfficeRequest(request.kind, source, output, fit_width=request.fit_width)
        repeated = replace(self, sources=sources, target=target, request=request)
        if repeated.stamps[1:] != self.stamps[1:]:
            raise LocalError("changed")
        if repeated.stamps[0] in self.stamps[1:]:
            raise LocalError("source")
        return repeated


class Executor:
    def __init__(self):
        self._stop = threading.Event()
        self._engine: ProcessSupervisor | OfficeConversion | None = None

    @property
    def stopped(self) -> bool:
        return self._stop.is_set()

    def cancel(self) -> None:
        self._stop.set()
        engine = self._engine
        if isinstance(engine, ProcessSupervisor):
            engine.request_cancel()
        elif engine:
            engine.cancel()

    def _check(self):
        if self.stopped:
            raise LocalError("cancel")

    def _count(self, engine: ProcessSupervisor, path: Path) -> int:
        self._check()
        checked = engine.get_page_count(path)
        if not checked.success or not checked.page_count or checked.signed:
            raise LocalError("source")
        return checked.page_count

    def _compare(self, entry: Entry, engine: ProcessSupervisor) -> str:
        digests = []
        for path in entry.sources:
            self._check()
            if not engine.get_page_count(path).success:
                raise LocalError("source")
            with path.open("rb") as f:
                digests.append(hashlib.file_digest(f, "sha256").digest())
        entry.verify()
        return "identical" if digests[0] == digests[1] else "different"

    def _office(self, entry: Entry, job: OfficeRequest) -> JobResult:
        self._engine = office = OfficeConversion()
        self._check()
        if job.kind == "excel" and not job.digest:
            if job.sheets or not (entry.all_pages or entry.sheet_names):
                raise LocalError("source")
            inventory = office.run(OfficeRequest("excel", job.source))
            self._check()
            entry.verify()
            if not isinstance(inventory, SheetInventory):
                raise LocalError("failed")
            names = inventory.names
            if any(name not in names for name in entry.sheet_names):
                raise LocalError("batch_missing_sheet")
            selected = tuple(
                i for i, name in enumerate(names) if entry.all_pages or name in entry.sheet_names
            )
            # The exporter hashes the fresh staged copy and compares it against
            # this inventory before allowing the sheet indexes through.
            job = replace(job, digest=inventory.digest, sheets=selected)
        self._check()
        outcome = office.run(job)
        if not isinstance(outcome, JobResult):
            raise LocalError("failed")
        return outcome

    def run(self, entry: Entry) -> JobResult | str:
        self._check()
        entry.verify()
        job = entry.request
        if isinstance(job, OfficeRequest):
            try:
                return self._office(entry, job)
            except OfficeError as exc:
                if str(exc) in {"changed", "cancelled"}:
                    raise LocalError("changed" if str(exc) == "changed" else "cancel") from None
                raise LocalError("failed") from None
        operation = job.operation if isinstance(job, JobRequest) else None
        if job == "text":
            operation = OperationType.CONVERT_PDF
        if operation and operation in LONG_JOB_BUDGETS:
            delay, cpu_seconds = LONG_JOB_BUDGETS[operation]
            engine = ProcessSupervisor(
                timeout_seconds=delay, limits=ResourceLimits(cpu_seconds=cpu_seconds)
            )
        else:
            engine = ProcessSupervisor()
        self._engine = engine
        self._check()
        src = entry.sources[0]
        out = entry.target
        if isinstance(job, Workflow):
            if not out:
                raise ValueError("output")
            counts = tuple(self._count(engine, path) for path in entry.sources)
            entry.verify()
            composition = Composition(entry.sources, counts, job.steps, out)
            try:
                while True:
                    self._check()
                    result = composition.advance(engine.run_job(composition.next_job()))
                    if result is not None:
                        return result
            finally:
                composition.close()
        if isinstance(job, str):
            if job == "compare":
                return self._compare(entry, engine)
            if job == "inspect":
                count = engine.get_page_count(src)
                if not count.success or not count.page_count:
                    raise LocalError("source")
                return str(count.page_count)
            if job == "verify":
                report = engine.verify_signature(src)
                entry.verify()
                if report.status != "intact":
                    return "unverified"
                if entry.expected_fingerprint:
                    return (
                        "match" if report.fingerprint == entry.expected_fingerprint else "mismatch"
                    )
                return "intact"
            if not out:
                raise ValueError("output")
            if job == "text":
                pages = tuple(range(1, self._count(engine, src) + 1))
                job = JobRequest(
                    OperationType.CONVERT_PDF,
                    (src,),
                    out.parent,
                    ConversionOptions("txt", pages, output_path=out),
                )
            else:
                job = JobRequest(
                    OperationType.COPY_PDF, (src,), out.parent, CopyPdfOptions(out, entry.stamps[0])
                )
        elif entry.all_pages and isinstance(job.options, (ConversionOptions, RotateOptions)):
            count = self._count(engine, src)
            limit = (
                conversion_page_limit(job.options.output_format)
                if isinstance(job.options, ConversionOptions)
                else MAX_OPTION_SEQUENCE_ITEMS
            )
            if count > limit:
                raise LocalError("limit")
            job = replace(
                job, options=replace(job.options, page_numbers=tuple(range(1, count + 1)))
            )
        elif entry.at_end and isinstance(job.options, InsertBlankPageOptions):
            count = self._count(engine, src)
            job = replace(job, options=replace(job.options, insert_after_page=count))
        elif entry.split_size and isinstance(job.options, SplitOptions):
            count = self._count(engine, src)
            if count <= entry.split_size:
                raise LocalError("batch_short")
            if count > MAX_OPTION_SEQUENCE_ITEMS:
                raise LocalError("limit")
            groups = every_n_pages_groups(count, entry.split_size)
            if len(groups) > MAX_SPLIT_FILES:
                raise LocalError("limit")
            job = replace(job, options=replace(job.options, page_groups=groups))
        self._check()
        entry.verify()
        return engine.run_job(job)
