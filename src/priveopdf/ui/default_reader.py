"""Non-blocking, DEV-only PDF association control for Linux settings."""

from __future__ import annotations

import time
import uuid
from contextlib import suppress
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout, QWidget

from priveopdf.app.pdf_association import SPOOL
from priveopdf.ui.components.buttons import SecondaryButton
from priveopdf.ui.components.feedback import announce
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.theme.tokens import UPDATE_DIALOG_LAYOUT
from priveopdf.workers.network_isolation import document_namespace_verified

_RESULTS = (
    "set",
    "restore",
    "active",
    "selected",
    "restored",
    "changed",
    "cancel",
    "busy",
    "failed",
    "missing",
    "rollback",
)


class DefaultReader(QWidget):
    def __init__(self, dialog: QDialog, locale: Locale):
        super().__init__(dialog)
        self._locale: Locale = locale
        self._request: Path | None = None
        self._operation = "query"
        self._timeout = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(200)
        self._timer.timeout.connect(self._poll)
        self._status = QLabel()
        self._status.setWordWrap(True)
        self._status.setObjectName("HelpText")
        self._status.setTextFormat(Qt.TextFormat.PlainText)
        self._action = SecondaryButton()
        self._action.setAutoDefault(False)
        self._action.clicked.connect(self._start)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(UPDATE_DIALOG_LAYOUT.spacing)
        layout.addWidget(self._status)
        layout.addWidget(self._action, 0, Qt.AlignmentFlag.AlignLeft)
        dialog.finished.connect(self._clear)
        self._show("query", "query")
        self._start()

    def _show(self, code: str, action: str) -> None:
        self._operation = action
        text = tr("association." + code, self._locale)
        self._status.setText(text)
        self._action.setAccessibleDescription(text)
        self._action.setText(
            tr("association." + ("refresh" if action == "query" else action), self._locale)
        )
        self._action.setEnabled(self._request is None)
        announce(self, text)

    def _start(self) -> None:
        if self._request is not None:
            return
        if not document_namespace_verified() or not SPOOL.is_dir() or SPOOL.is_symlink():
            self._show("failed", "query")
            self._action.setEnabled(False)
            return
        self._nonce = uuid.uuid4().hex
        request = SPOOL / f"{self._nonce}_{self._locale}_{self._operation}"
        try:
            request.touch(mode=0o600, exist_ok=False)
        except OSError:
            self._show("failed", "query")
            return
        self._request = request
        checking = self._operation == "query"
        self._timeout = time.monotonic() + (10 if checking else 95)
        self._show("query" if checking else "waiting", self._operation)
        self._timer.start()

    def _clear(self) -> None:
        self._timer.stop()
        if self._request is not None:
            with suppress(OSError):
                self._request.unlink(missing_ok=True)
            self._request = None

    def _poll(self) -> None:
        for result in _RESULTS:
            path = SPOOL / (self._nonce + "." + result)
            if not path.is_file() or path.is_symlink():
                continue
            with suppress(OSError):
                path.unlink()
            self._clear()
            if result in {"restore", "selected"}:
                self._show("selected", "restore")
            elif result in {"set", "restored"}:
                self._show("help" if result == "set" else result, "set")
            elif result == "cancel":
                self._show(result, self._operation)
            else:
                self._show(result, "query")
            return
        if time.monotonic() > self._timeout:
            self._clear()
            self._show("failed", "query")
