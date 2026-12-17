"""Print from the reader through a fresh, verified visual copy and a local queue."""

from __future__ import annotations

import time
import uuid
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QLabel,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from priveopdf.app.print_service import SPOOL
from priveopdf.domain.jobs import JobRequest, JobResult, OperationType, PhotocopyOptions
from priveopdf.ui.components import ElidedLabel, GhostButton, PrimaryButton
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.reader_copy_dialog import reader_source_identity
from priveopdf.ui.theme.tokens import UPDATE_DIALOG_LAYOUT
from priveopdf.workers.job_runner import QtJobRunner
from priveopdf.workers.network_isolation import document_namespace_verified


class ReaderPrintDialog(QDialog):
    def __init__(
        self, parent: QWidget, locale: Locale, source: Path, identity: tuple[int, ...], pages: int
    ):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self._source = source
        self._identity = identity
        self._locale: Locale = locale
        self._runner = QtJobRunner(self)
        self._runner.finished.connect(self._prepared)
        self._timer = QTimer(self)
        self._timer.setInterval(250)
        self._timer.timeout.connect(self._check)
        self._deadline = time.monotonic() + 6
        self._nonce = ""
        self.setWindowTitle(tr("print.title", locale))
        layout = QVBoxLayout(self)
        tokens = UPDATE_DIALOG_LAYOUT
        self.setMinimumWidth(tokens.minimum_width)
        layout.setContentsMargins(*(tokens.margin_horizontal, tokens.margin_vertical) * 2)
        layout.setSpacing(tokens.spacing)
        name = ElidedLabel(source.name)
        name.setTextFormat(Qt.TextFormat.PlainText)
        name.setObjectName("SectionTitle")
        layout.addWidget(name)
        note = QLabel(tr("print.help", locale))
        note.setObjectName("HelpText")
        note.setWordWrap(True)
        layout.addWidget(note)
        self._queue = QComboBox()
        self._first = QSpinBox()
        self._last = QSpinBox()
        self._copies = QSpinBox()
        self._first.setRange(1, pages)
        self._last.setRange(1, pages)
        self._last.setValue(pages)
        self._first.valueChanged.connect(self._last.setMinimum)
        self._last.valueChanged.connect(self._first.setMaximum)
        self._copies.setRange(1, 10)
        form = QFormLayout()
        for key, field in (
            ("queue", self._queue),
            ("first", self._first),
            ("last", self._last),
            ("count", self._copies),
        ):
            text = tr(f"print.{key}", locale)
            field.setAccessibleName(text)
            form.addRow(text, field)
        layout.addLayout(form)
        self._status = QLabel()
        self._status.setWordWrap(True)
        self._status.setObjectName("HelpText")
        layout.addWidget(self._status)
        self._action = PrimaryButton(tr("print.title", locale).upper())
        self._action.setEnabled(False)
        self._action.clicked.connect(self._start)
        layout.addWidget(self._action)
        self._close = GhostButton(tr("options.close", locale))
        self._close.clicked.connect(self.reject)
        layout.addWidget(self._close, 0, Qt.AlignmentFlag.AlignRight)
        self._say("empty")
        if pages > 500 or not identity:
            self._say("source")
        elif document_namespace_verified() and SPOOL.is_dir() and not SPOOL.is_symlink():
            try:
                (SPOOL / "queues").unlink(missing_ok=True)
                (SPOOL / "refresh").touch()
                self._say("queue")
                self._timer.start()
            except OSError:
                self._say("empty")

    def _say(self, key: str) -> None:
        self._status.setText(tr("print." + key, self._locale))

    def _check(self) -> None:
        if time.monotonic() >= self._deadline:
            self._finish("unknown" if self._nonce else "empty")
            return
        if not self._nonce:
            try:
                queues = SPOOL / "queues"
                if not queues.is_file() or queues.stat().st_size > 12800:
                    return
                self._queue.addItems(queues.read_text(encoding="ascii").splitlines())
            except (OSError, UnicodeError):
                return
            self._timer.stop()
            self._action.setEnabled(bool(self._queue.count()))
            if self._queue.count():
                self._status.clear()
            else:
                self._say("empty")
            return
        for status in ("ok", "fail", "cancel", "unknown"):
            marker = SPOOL / (self._nonce + "." + status)
            if marker.is_file():
                self._finish(status)
                return

    def _start(self) -> None:
        if self._runner.is_running() or not self._action.isEnabled():
            return
        if self._identity != reader_source_identity(self._source):
            self._say("stale")
            return
        self._nonce = uuid.uuid4().hex
        for field in (self._first, self._last, self._copies, self._queue, self._action):
            field.setEnabled(False)
        self._say("prepare")
        self._close.setText(tr("button.cancel", self._locale))
        target = SPOOL / (self._nonce + ".pdf")
        self._runner.start(
            JobRequest(
                OperationType.PHOTOCOPY_PDF,
                (self._source,),
                SPOOL,
                PhotocopyOptions(target, source_identity=self._identity),
            )
        )

    def _prepared(self, result: JobResult) -> None:
        if not result.success or result.output_files != (SPOOL / (self._nonce + ".pdf"),):
            self._finish("cancel" if result.technical_detail == "user_cancelled" else "source")
            return
        job = (
            f"{self._nonce}_{self._locale}_{self._first.value()}_{self._last.value()}_"
            f"{self._copies.value()}_{self._queue.currentText()}.job"
        )
        if Path(job).name != job:
            self._finish("fail")
            return
        try:
            (SPOOL / job).touch(exist_ok=False)
        except OSError:
            self._finish("fail")
            return
        self._close.setEnabled(False)
        self._say("wait")
        self._deadline = time.monotonic() + 135
        self._timer.start()

    def _finish(self, status: str) -> None:
        self._timer.stop()
        self._close.setEnabled(True)
        self._close.setText(tr("options.close", self._locale))
        self._say(status)
        if self._nonce:
            try:
                (SPOOL / (self._nonce + ".pdf")).unlink(missing_ok=True)
                (SPOOL / (self._nonce + "." + status)).unlink(missing_ok=True)
            except OSError:
                pass
        self._nonce = ""

    def reject(self) -> None:
        if self._runner.is_running():
            self._runner.cancel()
        elif self._close.isEnabled():
            super().reject()
