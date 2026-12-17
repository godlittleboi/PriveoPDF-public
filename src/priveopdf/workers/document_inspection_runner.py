from __future__ import annotations

import threading
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from PySide6.QtCore import QObject, QThread, Signal, Slot

from priveopdf.domain.document_inspection import DocumentInspection, unavailable_inspection
from priveopdf.domain.edits import Artwork
from priveopdf.domain.forms import FormReport
from priveopdf.domain.jobs import SignatureCheck
from priveopdf.domain.share_inspection import ShareInspection
from priveopdf.workers.document_metadata_cache import (
    SHARED_DOCUMENT_METADATA_CACHE,
    DocumentMetadataCache,
)
from priveopdf.workers.process_supervisor import (
    DEFAULT_TIMEOUT_SECONDS,
    ProcessSupervisor,
    ProcessSupervisorError,
)
from priveopdf.workers.thread_shutdown import shutdown_runner_thread


@dataclass(frozen=True)
class DocumentInspectionResult:
    pdf_path: Path
    inspection: DocumentInspection | ShareInspection = field(repr=False)
    from_cache: bool = False


@dataclass(frozen=True)
class InitialDocumentClassificationResult:
    valid_paths: tuple[Path, ...]
    invalid_count: int
    cancelled: bool = False


def inspect_document_cached(
    pdf_path: Path,
    supervisor: ProcessSupervisor,
    metadata_cache: DocumentMetadataCache = SHARED_DOCUMENT_METADATA_CACHE,
) -> tuple[DocumentInspection, bool]:
    """Inspect a file once per ephemeral file version, without caching its path."""

    fingerprint = metadata_cache.fingerprint(pdf_path)
    if fingerprint is not None:
        cached = metadata_cache.lookup(fingerprint)
        if cached is not None and cached.inspection is not None:
            return cached.inspection, True

    inspection = supervisor.inspect_document(pdf_path)
    if fingerprint is not None and metadata_cache.fingerprint(pdf_path) == fingerprint:
        metadata_cache.store_inspection(fingerprint, inspection)
    return inspection, False


class DocumentInspectionWorker(QObject):
    finished = Signal(object)

    def __init__(
        self,
        pdf_path: Path,
        supervisor: ProcessSupervisor | None = None,
        metadata_cache: DocumentMetadataCache | None = None,
        deep: bool = False,
        detect_language: bool = False,
        forms: bool = False,
        artwork: bool | Literal["thumbnail"] = False,
        signature: bool = False,
    ) -> None:
        super().__init__()
        self._pdf_path = pdf_path
        self._forms = forms
        self._artwork: bool | Literal["thumbnail"] = artwork
        self._signature = signature
        self._deep = deep
        self._detect_language = detect_language
        self._supervisor = supervisor or ProcessSupervisor()
        self._metadata_cache = (
            SHARED_DOCUMENT_METADATA_CACHE if metadata_cache is None else metadata_cache
        )

    @Slot()
    def run(self) -> None:
        if self._signature:
            try:
                result = self._supervisor.verify_signature(self._pdf_path)
            except Exception:  # noqa: BLE001 - release the worker on failure without exposing data
                result = SignatureCheck("unavailable")
            self.finished.emit(result)
            return
        if self._artwork:
            try:
                pixels = self._supervisor.inspect_artwork(
                    self._pdf_path, thumbnail=self._artwork == "thumbnail"
                )
            except Exception:
                pixels = ""
            self.finished.emit(pixels)
            return
        if self._forms:
            try:
                report = self._supervisor.inspect_forms(self._pdf_path)
            except Exception:  # noqa: BLE001 - never leave a running inspection thread behind
                report = FormReport(error="unavailable")
            self.finished.emit(report)
            return
        if self._detect_language:
            # Optional, uncached hint. An unavailable renderer must not block OCR.
            try:
                language = self._supervisor.detect_ocr_language(self._pdf_path)
            except Exception:  # noqa: BLE001 - always release the inspection thread
                language = ""
            self.finished.emit(language)
            return
        from_cache = False
        try:
            if self._deep:
                inspection = self._supervisor.inspect_share(self._pdf_path)
            else:
                inspection, from_cache = inspect_document_cached(
                    self._pdf_path,
                    self._supervisor,
                    self._metadata_cache,
                )
        except ProcessSupervisorError as exc:
            inspection = (
                ShareInspection(warnings=(exc.code,))
                if self._deep
                else unavailable_inspection(_size_bytes(self._pdf_path), exc.code)
            )
        self.finished.emit(DocumentInspectionResult(self._pdf_path, inspection, from_cache))


class InitialDocumentClassificationWorker(QObject):
    """Classify startup files away from the GUI thread."""

    finished = Signal(object)
    progress = Signal(int, int)

    def __init__(
        self,
        paths: Sequence[Path],
        supervisor: ProcessSupervisor | None = None,
        metadata_cache: DocumentMetadataCache | None = None,
    ) -> None:
        super().__init__()
        self._paths = tuple(Path(path) for path in paths)
        self._supervisor = supervisor or ProcessSupervisor()
        self._metadata_cache = (
            SHARED_DOCUMENT_METADATA_CACHE if metadata_cache is None else metadata_cache
        )
        self._cancel_requested = threading.Event()

    def request_cancel(self) -> None:
        self._cancel_requested.set()

    @Slot()
    def run(self) -> None:
        valid_paths: list[Path] = []
        invalid_count = 0
        total = len(self._paths)
        for index, candidate in enumerate(self._paths, start=1):
            if self._cancel_requested.is_set():
                break
            if (
                candidate.suffix.lower() != ".pdf"
                or not candidate.exists()
                or not candidate.is_file()
            ):
                invalid_count += 1
                self.progress.emit(index, total)
                continue
            try:
                inspection, _from_cache = inspect_document_cached(
                    candidate,
                    self._supervisor,
                    self._metadata_cache,
                )
            except ProcessSupervisorError as exc:
                if exc.code == "user_cancelled":
                    self._cancel_requested.set()
                    break
                invalid_count += 1
            else:
                if inspection.can_open:
                    valid_paths.append(candidate)
                else:
                    invalid_count += 1
            self.progress.emit(index, total)

        self.finished.emit(
            InitialDocumentClassificationResult(
                valid_paths=tuple(valid_paths),
                invalid_count=invalid_count,
                cancelled=self._cancel_requested.is_set(),
            )
        )


class QtDocumentInspectionRunner(QObject):
    finished = Signal(object)

    def __init__(
        self,
        parent: QObject | None = None,
        *,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        metadata_cache: DocumentMetadataCache | None = None,
        deep: bool = False,
        detect_language: bool = False,
        forms: bool = False,
        artwork: bool | Literal["thumbnail"] = False,
        signature: bool = False,
    ) -> None:
        super().__init__(parent)
        self._thread: QThread | None = None
        self._worker: DocumentInspectionWorker | None = None
        self._supervisor: ProcessSupervisor | None = None
        self._timeout_seconds = timeout_seconds
        self._metadata_cache = (
            SHARED_DOCUMENT_METADATA_CACHE if metadata_cache is None else metadata_cache
        )
        self._forms = forms
        self._artwork: bool | Literal["thumbnail"] = artwork
        self._signature = signature
        self._deep = deep
        self._detect_language = detect_language
        self._running = False
        self._pending_result: (
            DocumentInspectionResult | FormReport | SignatureCheck | Artwork | str | None
        ) = None

    def is_running(self) -> bool:
        return self._running

    def start(self, pdf_path: Path) -> None:
        if self.is_running():
            raise RuntimeError("a document inspection job is already running")

        self._running = True
        self._pending_result = None
        self._thread = QThread(self)
        self._supervisor = ProcessSupervisor(timeout_seconds=self._timeout_seconds)
        self._worker = DocumentInspectionWorker(
            pdf_path,
            self._supervisor,
            self._metadata_cache,
            forms=self._forms,
            signature=self._signature,
            artwork=self._artwork,
            deep=self._deep,
            detect_language=self._detect_language,
        )
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._handle_finished)
        self._worker.finished.connect(self._thread.quit)
        self._thread.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.destroyed.connect(self._cleanup)
        self._thread.start()

    def cancel(self) -> bool:
        if not self._running or self._supervisor is None:
            return False
        if self._detect_language or self._forms or self._artwork or self._signature:
            self._supervisor.request_cancel()
            return True
        return self._supervisor.cancel()

    def shutdown(self) -> bool:
        """Window closing: cancel and wait for the thread (B22)."""

        return shutdown_runner_thread(self._thread, self.cancel)

    @Slot(object)
    def _handle_finished(
        self, result: DocumentInspectionResult | FormReport | SignatureCheck | Artwork | str
    ) -> None:
        self._pending_result = result

    @Slot()
    def _cleanup(self) -> None:
        result = self._pending_result
        self._thread = None
        self._worker = None
        self._supervisor = None
        self._pending_result = None
        self._running = False
        if result is not None:
            self.finished.emit(result)


class QtInitialDocumentClassificationRunner(QObject):
    """Asynchronous startup classification API for the application coordinator."""

    finished = Signal(object)
    progress = Signal(int, int)

    def __init__(
        self,
        parent: QObject | None = None,
        *,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        metadata_cache: DocumentMetadataCache | None = None,
    ) -> None:
        super().__init__(parent)
        self._thread: QThread | None = None
        self._worker: InitialDocumentClassificationWorker | None = None
        self._supervisor: ProcessSupervisor | None = None
        self._timeout_seconds = timeout_seconds
        self._metadata_cache = (
            SHARED_DOCUMENT_METADATA_CACHE if metadata_cache is None else metadata_cache
        )
        self._running = False
        self._pending_result: InitialDocumentClassificationResult | None = None

    def is_running(self) -> bool:
        return self._running

    def start(self, paths: Sequence[Path]) -> None:
        if self.is_running():
            raise RuntimeError("an initial document classification is already running")

        self._running = True
        self._pending_result = None
        self._thread = QThread(self)
        self._supervisor = ProcessSupervisor(timeout_seconds=self._timeout_seconds)
        self._worker = InitialDocumentClassificationWorker(
            paths,
            self._supervisor,
            self._metadata_cache,
        )
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self.progress.emit)
        self._worker.finished.connect(self._handle_finished)
        self._worker.finished.connect(self._thread.quit)
        self._thread.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.destroyed.connect(self._cleanup)
        self._thread.start()

    def cancel(self) -> bool:
        if not self._running or self._worker is None or self._supervisor is None:
            return False
        self._worker.request_cancel()
        self._supervisor.cancel()
        return True

    def shutdown(self) -> bool:
        """Window closing: cancel and wait for the thread (B22)."""

        return shutdown_runner_thread(self._thread, self.cancel)

    @Slot(object)
    def _handle_finished(self, result: InitialDocumentClassificationResult) -> None:
        self._pending_result = result

    @Slot()
    def _cleanup(self) -> None:
        result = self._pending_result
        self._thread = None
        self._worker = None
        self._supervisor = None
        self._pending_result = None
        self._running = False
        if result is not None:
            self.finished.emit(result)


def _size_bytes(path: Path) -> int:
    try:
        return path.stat().st_size
    except OSError:
        return 0
