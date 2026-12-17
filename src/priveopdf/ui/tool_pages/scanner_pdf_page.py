"""Collect private, per-session SANE pages and delegate PDF creation to Create PDF."""

from __future__ import annotations

import os
import stat
import time
import uuid
from contextlib import suppress
from pathlib import Path

from PySide6.QtCore import QSize, QStandardPaths, Qt, QTimer
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QListWidgetItem,
    QSizePolicy,
    QStyle,
    QVBoxLayout,
)

from priveopdf.app.scanner_service import (
    MAX_LIST_BYTES,
    MAX_SCAN_BYTES,
    MAX_SCANS,
    MAX_SESSION_BYTES,
    MODES,
    RESOLUTIONS,
    SOURCES,
    SPOOL,
    decode_devices,
)
from priveopdf.app.settings import AppSettings
from priveopdf.domain.document_context import ToolLaunchContext
from priveopdf.domain.edits import Artwork
from priveopdf.domain.jobs import JobResult
from priveopdf.ui.components import GhostButton, SecondaryButton, SurfacePanel
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.scanner_i18n import scan_text
from priveopdf.ui.theme.tokens import SPACING
from priveopdf.ui.tool_pages.create_pdf_page import CreatePdfPage
from priveopdf.workers.document_inspection_runner import QtDocumentInspectionRunner
from priveopdf.workers.network_isolation import document_namespace_verified


def _delete(paths: set[Path]) -> None:
    for path in tuple(paths):
        with suppress(OSError):
            path.unlink(missing_ok=True)
            paths.discard(path)


def _regular_size(path: Path) -> int:
    info = path.stat(follow_symlinks=False)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid():
        raise ValueError("unsafe scan response")
    return info.st_size


class ScannerPdfPage(CreatePdfPage):
    def __init__(self, locale: Locale = "en", settings: AppSettings | None = None) -> None:
        self._request: Path | None = None
        self._deadline = 0.0
        self._status_key = ""
        self._private: set[Path] = set()
        super().__init__(locale, settings)
        private = self._private
        self.destroyed.connect(lambda: _delete(private))
        self._pending: Path | None = None
        self._thumbnail = thumbnail = QtDocumentInspectionRunner(
            self, artwork="thumbnail", timeout_seconds=15
        )
        thumbnail.finished.connect(self._thumbnail_ready)
        self.destroyed.connect(lambda: thumbnail.shutdown())
        side = self._files.style().pixelMetric(QStyle.PixelMetric.PM_IconViewIconSize)
        self._files.setIconSize(QSize(side, side))
        self._timer = QTimer(self)
        self._timer.setInterval(200)
        self._timer.timeout.connect(self._poll)
        self._scanner = SurfacePanel(role="primary")
        self._scanner.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        layout = QVBoxLayout(self._scanner)
        layout.setContentsMargins(*(SPACING["md"],) * 4)
        layout.setSpacing(SPACING["sm"])
        self._find = SecondaryButton()
        self._find.clicked.connect(lambda: self._begin(True))
        layout.addWidget(self._find)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self._device = QComboBox()
        self._device.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self._source = QComboBox()
        self._mode = QComboBox()
        self._dpi = QComboBox()
        self._scan_labels = []
        for key, widget, values in (
            ("device", self._device, ()),
            ("source", self._source, tuple(SOURCES)),
            ("mode", self._mode, tuple(MODES)),
            ("dpi", self._dpi, RESOLUTIONS),
        ):
            label = QLabel()
            label.setBuddy(widget)
            self._scan_labels.append((key, label, widget))
            for value in values:
                widget.addItem("", value)
            form.addRow(label, widget)
        layout.addLayout(form)
        self._scan_status = QLabel()
        self._scan_status.setObjectName("HelpText")
        self._scan_status.setWordWrap(True)
        self._scan_status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self._scan_status)
        buttons = QHBoxLayout()
        self._add = SecondaryButton()
        self._add.clicked.connect(lambda: self._begin(False))
        self._cancel_scan = GhostButton()
        self._cancel_scan.clicked.connect(self._abort)
        buttons.addWidget(self._add)
        buttons.addWidget(self._cancel_scan)
        layout.addLayout(buttons)
        left = self._sources.layout()
        if isinstance(left, QVBoxLayout):
            left.insertWidget(0, self._scanner)
        self.set_locale(locale)

    def set_tool_launch_context(self, context: ToolLaunchContext | None) -> None:
        # Input documents in the workspace never become pages in a scan.
        return

    def add_files(self, paths: list[Path]) -> None:
        # The only accepted inputs are complete replies to this page's own requests.
        return

    def _propose(self) -> None:
        if self._first is None:
            return
        directory = self._settings.default_output_dir()
        if directory is None:
            documents = QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.DocumentsLocation
            )
            directory = Path(documents) if documents and Path(documents).is_dir() else Path.home()
        self._output.propose(directory, "scan", "")

    def _blocker(self) -> str:
        if self._request:
            return scan_text("search" if self._request.suffix == ".list" else "wait", self._locale)
        if not self._first:
            return scan_text("required", self._locale)
        return super()._blocker()

    def _available(self) -> bool:
        return document_namespace_verified() and SPOOL.is_dir() and not SPOOL.is_symlink()

    def _begin(self, listing: bool) -> None:
        if (
            self._request
            or self._thumbnail.is_running()
            or self._job_runner.is_running()
            or not self._available()
        ):
            return
        token = uuid.uuid4().hex
        if listing:
            self._device.clear()
            path = SPOOL / (token + ".list")
        else:
            if not self._device.currentData() or self._files.count() >= MAX_SCANS:
                return
            name = "_".join(
                (
                    token,
                    self._locale,
                    str(self._device.currentData()),
                    str(self._source.currentData()),
                    str(self._mode.currentData()),
                    str(self._dpi.currentData()),
                )
            )
            path = SPOOL / (name + ".scan")
        try:
            path.touch(mode=0o600, exist_ok=False)
        except OSError:
            self._finish_scan("unavailable")
            return
        self._request = path
        self._private.add(path)
        self._deadline = time.monotonic() + (25 if listing else 225)
        self._status_key = "search" if listing else "wait"
        self._timer.start()
        self._changed()

    def _poll(self) -> None:
        request = self._request
        if request is None:
            return
        if time.monotonic() >= self._deadline:
            self._finish_scan("timeout")
            return
        token = request.name[:32]
        for key in (
            "cancel",
            "failed",
            "changed",
            "timeout",
            "limit",
            "devices" if request.suffix == ".list" else "png",
        ):
            response = SPOOL / f"{token}.{key}"
            if not response.exists():
                continue
            self._private.add(response)
            try:
                status = self._receive(key, response)
            except (OSError, ValueError):
                status = "failed"
            if status == "loading":
                return
            self._discard(response)
            self._finish_scan(status)
            return

    def _receive(self, key: str, response: Path) -> str:
        if key == "devices":
            if _regular_size(response) > MAX_LIST_BYTES:
                return "failed"
            with response.open("rb") as stream:
                devices = decode_devices(stream.read(MAX_LIST_BYTES + 1))
            for token, label in devices:
                self._device.addItem(label, token)
            return "ready" if devices else "empty"
        if key != "png":
            if key == "changed":
                self._device.clear()
            return key
        size = _regular_size(response)
        if (
            not 0 < size <= MAX_SCAN_BYTES
            or size + sum(_regular_size(p) for p in self._paths()) > MAX_SESSION_BYTES
        ):
            return "limit"
        # Decode untrusted device output in an isolated image worker only.
        self._timer.stop()
        self._pending = response
        self._thumbnail.start(response)
        self._status_key = "loading"
        self._update_state()
        return "loading"

    def _thumbnail_ready(self, result: str) -> None:
        response, self._pending = self._pending, None
        if response is None:
            self._update_state()
            return
        try:
            art = Artwork.decode(result)
        except ValueError:
            self._discard(response)
            self._finish_scan("failed")
            return
        data = QImage(art.rgba, art.width, art.height, art.width * 4, QImage.Format.Format_RGBA8888)
        item = QListWidgetItem(QIcon(QPixmap.fromImage(data)), "")
        item.setData(Qt.ItemDataRole.UserRole, str(response))
        self._files.addItem(item)
        self._files.setCurrentRow(self._files.count() - 1)
        self._sources_changed()
        self._finish_scan("added")

    def _discard(self, path: Path) -> None:
        with suppress(OSError):
            path.unlink(missing_ok=True)
            self._private.discard(path)

    def _finish_scan(self, status: str) -> None:
        self._timer.stop()
        if self._request:
            self._discard(self._request)
        self._request = None
        self._status_key = status
        self._update_state()

    def _abort(self) -> None:
        if self._request:
            token = self._request.name[:32]
            if self._pending is not None:
                self._pending = None
                self._thumbnail.cancel()
            self._finish_scan("cancel")
            for suffix in ("devices", "png", "cancel", "failed", "changed", "timeout", "limit"):
                self._discard(SPOOL / f"{token}.{suffix}")

    def _remove_current(self) -> None:
        if self._job_runner.is_running() or self._files.currentRow() < 0:
            return
        path = self._paths()[self._files.currentRow()]
        self._status_key = ""
        super()._remove_current()
        self._discard(path)

    def _clear_files(self) -> None:
        if self._job_runner.is_running():
            return
        for path in self._paths():
            self._discard(path)
        self._status_key = ""
        super()._clear_files()

    def _finished(self, result: JobResult) -> None:
        if result.success:
            self._clear_files()
        super()._finished(result)

    def _update_state(self, *_args: object) -> None:
        super()._update_state()
        self._input.hide()
        self._description.setText(scan_text("help", self._locale))
        if not hasattr(self, "_scanner"):
            return
        available = self._available()
        idle = (
            not self._request
            and not self._thumbnail.is_running()
            and not self._job_runner.is_running()
        )
        full = self._files.count() >= MAX_SCANS
        self._find.setEnabled(available and idle)
        self._add.setEnabled(available and idle and bool(self._device.currentData()) and not full)
        self._cancel_scan.setVisible(self._request is not None)
        for _, _, widget in self._scan_labels:
            widget.setEnabled(available and idle)
        status = self._status_key if available else "unavailable"
        if full and idle:
            status = "limit"
        self._scan_status.setVisible(bool(status))
        self._scan_status.setText(scan_text(status, self._locale) if status else "")
        for index in range(self._files.count()):
            self._files.item(index).setText(scan_text("page", self._locale, number=index + 1))

    def set_locale(self, locale: Locale) -> None:
        super().set_locale(locale)
        if not hasattr(self, "_scanner"):
            return
        self._find.setText(scan_text("find", locale))
        self._add.setText(scan_text("add", locale))
        self._cancel_scan.setText(tr("button.cancel", locale))
        for key, label, widget in self._scan_labels:
            label.setText(scan_text(key, locale))
            widget.setAccessibleName(label.text())
        for widget in (self._source, self._mode, self._dpi):
            for index in range(widget.count()):
                value = widget.itemData(index)
                text = (
                    scan_text("resolution", locale, dpi=value)
                    if widget is self._dpi
                    else scan_text(value, locale)
                )
                widget.setItemText(index, text)
        self._update_state()

    def hideEvent(self, event) -> None:
        self._abort()
        super().hideEvent(event)
