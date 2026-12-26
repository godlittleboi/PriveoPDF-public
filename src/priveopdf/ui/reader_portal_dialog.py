"""A cancellable handoff. No desktop IPC or untrusted native parser in this process."""

from __future__ import annotations

import time
import uuid
from contextlib import suppress
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QDialog, QLabel, QPlainTextEdit, QVBoxLayout, QWidget

from priveopdf.app.reader_portal import MAX_BYTES, SPOOL, valid_https
from priveopdf.domain.jobs import CopyPdfOptions, JobRequest, JobResult, OperationType
from priveopdf.domain.links import plain_line
from priveopdf.ui.components import GhostButton, PrimaryButton
from priveopdf.ui.components.feedback import announce
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.reader_copy_dialog import reader_source_identity
from priveopdf.ui.theme.tokens import UPDATE_DIALOG_LAYOUT
from priveopdf.workers.job_runner import QtJobRunner
from priveopdf.workers.network_isolation import document_namespace_verified


class ReaderPortalDialog(QDialog):
    def __init__(
        self,
        parent: QWidget,
        locale: Locale,
        source: Path,
        identity: tuple[int, ...],
        url: str | None = None,
    ):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self._locale: Locale = locale
        self._source = source
        self._identity = identity
        self._kind = "web" if url is not None else "mail"
        self._detail = url if url is not None else source.name
        self._nonce = uuid.uuid4().hex
        self._request = SPOOL / f"{self._nonce}_{locale}.{self._kind}"
        self._candidate = SPOOL / f"{self._nonce}.pdf"
        self._runner = QtJobRunner(self)
        self._runner.finished.connect(self._prepared)
        self._timer = QTimer(self)
        self._timer.setInterval(250)
        self._timer.timeout.connect(self._check)
        self._deadline = 0.0
        self._cancelled = False
        self._started = False
        self.setWindowTitle(tr("reader." + self._kind, locale))
        detail = QPlainTextEdit()
        detail.setReadOnly(True)
        detail.setTabChangesFocus(True)
        detail.setAccessibleName(self.windowTitle())
        detail.setPlainText(self._detail)
        note = QLabel(tr("reader." + self._kind + "_warning", locale))
        note.setWordWrap(True)
        self._status = QLabel()
        self._status.setWordWrap(True)
        self._status.setObjectName("HelpText")
        self._action = PrimaryButton(tr("reader.prepare", locale))
        self._action.setAutoDefault(False)
        self._action.clicked.connect(self._start)
        self._close = GhostButton(tr("options.close", locale))
        self._close.clicked.connect(self.reject)
        tokens = UPDATE_DIALOG_LAYOUT
        self.setMinimumWidth(tokens.minimum_width)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(*(tokens.margin_horizontal, tokens.margin_vertical) * 2)
        layout.setSpacing(tokens.spacing)
        for widget in (detail, note, self._action, self._status, self._close):
            layout.addWidget(widget)
        if not document_namespace_verified() or SPOOL.is_symlink() or not SPOOL.is_dir():
            self._finish("unsupported")
        elif url is not None and not valid_https(url):
            self._finish("failed")
        elif not self._fresh():
            self._finish("stale")
        elif url is None and (identity[2] > MAX_BYTES or not plain_line(source.name)):
            self._finish("limit")

    def _fresh(self) -> bool:
        return bool(self._identity) and reader_source_identity(self._source) == self._identity

    def _say(self, code: str) -> None:
        self._status.setText(tr("reader." + code, self._locale))
        announce(self, self._status.text())

    def _start(self) -> None:
        if not self._action.isEnabled():
            return
        self._started = True
        self._action.setEnabled(False)
        self._close.setText(tr("button.cancel", self._locale))
        if not self._fresh():
            self._finish("stale")
        elif self._kind == "web":
            self._submit()
        else:
            self._say("preparing")
            self._runner.start(
                JobRequest(
                    OperationType.COPY_PDF,
                    (self._source,),
                    SPOOL,
                    CopyPdfOptions(self._candidate, self._identity),
                )
            )

    def _prepared(self, result: JobResult) -> None:
        if self._cancelled:
            self._finish("cancel")
            super().reject()
        elif not result.success or result.output_files != (self._candidate,) or not self._fresh():
            self._finish("stale")
        else:
            self._submit()

    def _submit(self) -> None:
        pending = self._request.with_suffix(".part")
        try:
            with pending.open("xb") as stream:
                stream.write(self._detail.encode("utf-8"))
            pending.replace(self._request)
        except (OSError, UnicodeError):
            self._finish("failed")
            return
        self._say("waiting")
        self._deadline = time.monotonic() + 200
        self._timer.start()

    def _check(self) -> None:
        for result in ("ok", "failed", "unknown", "cancel"):
            if (SPOOL / (self._nonce + "." + result)).is_file():
                # Accepted is all PriveoPDF knows: the app may have left the copy out.
                accepted_mail = result == "ok" and self._kind == "mail"
                self._finish("mail_ok" if accepted_mail else result)
                return
        if time.monotonic() > self._deadline:
            self._finish("unknown")

    def _finish(self, code: str) -> None:
        self._timer.stop()
        if self._started:
            self._clear_files()
        self._action.setEnabled(False)
        self._close.setText(tr("options.close", self._locale))
        self._say(code)

    def _clear_files(self) -> None:
        for path in (
            self._request,
            self._candidate,
            self._request.with_suffix(".part"),
            *(
                SPOOL / (self._nonce + "." + suffix)
                for suffix in ("ok", "failed", "unknown", "cancel")
            ),
        ):
            with suppress(OSError):
                path.unlink(missing_ok=True)

    def reject(self) -> None:
        if self._runner.is_running():
            self._cancelled = True
            self._runner.cancel()
            return
        if self._timer.isActive():
            self._finish("cancel")
        super().reject()
