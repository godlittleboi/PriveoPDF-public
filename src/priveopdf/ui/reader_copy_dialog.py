"""Local copy of the PDF currently loaded by the reader."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout, QWidget

from priveopdf.app.settings import AppSettings
from priveopdf.domain.jobs import CopyPdfOptions, JobRequest, JobResult, OperationType
from priveopdf.ui.components import ElidedLabel, GhostButton, OutputTargetField, ToolActionBar
from priveopdf.ui.components.tool_flow import (
    job_result_message,
    open_output_folder_if_requested,
    output_suffix,
    proposed_output_directory,
)
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.theme.tokens import UPDATE_DIALOG_LAYOUT
from priveopdf.workers.job_runner import QtJobRunner


def reader_source_identity(source: Path) -> tuple[int, ...]:
    try:
        info = source.stat()
    except OSError:
        return ()
    identity = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    return identity if all(0 <= value < 2**64 for value in identity) else ()


class ReaderCopyDialog(QDialog):
    open_pdf_requested = Signal(object)
    continue_requested = Signal(object, str)

    def __init__(
        self,
        parent: QWidget,
        locale: Locale,
        settings: AppSettings,
        source: Path,
        identity: tuple[int, ...],
        pages: int,
        tools: list[tuple[str, str]],
        bookmarks: tuple[int, ...] = (),
    ) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self._bookmarks = bookmarks
        action_key = "reader.bookmark_save" if bookmarks else "document.copy"
        self.setWindowTitle(tr(action_key, locale))
        self._locale: Locale = locale
        self._settings = settings
        self._source = source
        self._identity = identity
        self._pages = pages
        self._runner = QtJobRunner(self)
        self._runner.finished.connect(self._finished)
        filename = ElidedLabel(str(source))
        filename.setTextFormat(Qt.TextFormat.PlainText)
        filename.setObjectName("SectionTitle")
        note = QLabel(
            tr("reader.bookmark_help", locale, count=len(bookmarks))
            if bookmarks
            else tr("document.copy_help", locale)
        )
        note.setWordWrap(True)
        note.setObjectName("HelpText")
        self._output = OutputTargetField(
            "file", locale, neutral_names=settings.neutral_output_names()
        )
        self._output.propose(
            proposed_output_directory(source, settings),
            source.stem,
            output_suffix("copy_pdf", locale),
            source=source,
        )
        bar = self._action_bar = ToolActionBar(locale)
        bar.set_action_text_key(action_key)
        bar.set_continue_tools(tools)
        bar.action_requested.connect(self._start)
        bar.cancel_requested.connect(self._runner.cancel)
        bar.open_pdf_requested.connect(self._open_copy)
        bar.continue_requested.connect(self._continue_copy)
        self._runner.progress.connect(bar.set_progress)
        self._output.changed.connect(self._destination_changed)
        self._close = GhostButton(tr("options.close", locale))
        self._close.clicked.connect(self.reject)
        tokens = UPDATE_DIALOG_LAYOUT
        self.setMinimumWidth(tokens.minimum_width)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(*(tokens.margin_horizontal, tokens.margin_vertical) * 2)
        layout.setSpacing(tokens.spacing)
        for widget in (filename, note, self._output, bar):
            layout.addWidget(widget)
        layout.addWidget(self._close, 0, Qt.AlignmentFlag.AlignRight)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)
        for key in ("Ctrl+Return", "Ctrl+Enter"):
            QShortcut(QKeySequence(key), self, bar.request_action)
        self._destination_changed()

    def _destination_changed(self) -> None:
        self._action_bar.clear_result()
        changed = not self._identity or self._identity != reader_source_identity(self._source)
        self._action_bar.set_blocker(
            tr("copy_pdf.error.input_path_error", self._locale) if changed else ""
        )

    def _start(self) -> None:
        target = self._output.path()
        if self._runner.is_running() or target is None:
            return
        self._destination_changed()
        if not self._action_bar.action_button().isEnabled():
            return
        job = JobRequest(
            OperationType.COPY_PDF,
            (self._source,),
            target.parent,
            CopyPdfOptions(target, self._identity, self._bookmarks),
        )
        self._output.setEnabled(False)
        self._close.setEnabled(False)
        self._action_bar.set_running(expected_pages=self._pages)
        self._runner.start(job)

    def _finished(self, result: JobResult) -> None:
        self._output.setEnabled(True)
        self._close.setEnabled(True)
        self._output.refresh()
        self._action_bar.finish(result, job_result_message(result, self._locale, "copy_pdf"))
        if result.success:
            self._settings.record_operation(OperationType.COPY_PDF)
            open_output_folder_if_requested(self._settings, result)

    def _open_copy(self, path: Path) -> None:
        self.accept()
        self.open_pdf_requested.emit(path)

    def _continue_copy(self, path: Path, key: str) -> None:
        self.accept()
        self.continue_requested.emit(path, key)

    def reject(self) -> None:
        # Escape and the window close button must not destroy a running QThread.
        if self._runner.is_running():
            self._runner.cancel()
            return
        super().reject()
