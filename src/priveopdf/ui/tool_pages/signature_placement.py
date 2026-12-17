"""Optional signature placement. The preview never needs the signing key."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRectF, QSignalBlocker, Qt, Signal
from PySide6.QtGui import QImage, QPainter, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from priveopdf.domain.jobs import NUMBER_POSITIONS
from priveopdf.domain.signature_layout import signature_rect
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.theme.tokens import SPACING
from priveopdf.workers.render_client import (
    RemotePageRenderer,
    RemotePdfDocument,
    RemoteRenderOptions,
)

_PREVIEW = 236


class SignaturePlacement(QWidget):
    changed = Signal()

    def __init__(self, locale: Locale):
        super().__init__()
        self._locale = locale
        self._source: Path | None = None
        self._problem = ""
        self._image = QImage()
        self._document = RemotePdfDocument(self)
        self._document.loaded.connect(self._loaded)
        self._renderer = RemotePageRenderer(self)
        self._renderer.setDocument(self._document)
        self._renderer.pageRendered.connect(self._rendered)
        self.enabled_box = QCheckBox()
        self.page = QSpinBox()
        self.page.setRange(1, 1)
        self.page.setKeyboardTracking(False)
        self.position = QComboBox()
        for position in NUMBER_POSITIONS:
            self.position.addItem("", position)
        self.position.setCurrentIndex(NUMBER_POSITIONS.index("bottom_right"))
        self._preview = QLabel()
        self._preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview.setWordWrap(True)
        self._preview.setMinimumSize(_PREVIEW, _PREVIEW)
        self._help = QLabel()
        self._help.setWordWrap(True)
        self._help.setObjectName("HelpText")
        self._details = QWidget()
        row = QHBoxLayout(self._details)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(SPACING["lg"])
        column = QVBoxLayout()
        column.setSpacing(SPACING["sm"])
        column.addWidget(self.page)
        column.addWidget(self.position)
        column.addWidget(self._help)
        column.addStretch(1)
        row.addLayout(column, 1)
        row.addWidget(self._preview)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING["sm"])
        layout.addWidget(self.enabled_box)
        layout.addWidget(self._details)
        self._details.hide()
        self.enabled_box.toggled.connect(self._toggle)
        self.position.currentIndexChanged.connect(self._redraw)
        self.page.valueChanged.connect(self._request)
        self.set_locale(locale)

    def set_locale(self, locale: Locale) -> None:
        self._locale = locale
        self.enabled_box.setText(tr("cert.visible", locale))
        self._help.setText(tr("cert.visible_help", locale))
        self._preview.setAccessibleName(tr("cert.visible_preview", locale))
        self.page.setPrefix(tr("viewer.page_number.prefix", locale))
        self.page.setAccessibleName(tr("viewer.page_number.accessible", locale))
        self.position.setAccessibleName(tr("watermark.position.label", locale))
        for i, position in enumerate(NUMBER_POSITIONS):
            self.position.setItemText(i, tr("watermark.position." + position, locale))
        if self._problem:
            self._preview.setText(self.blocker())

    def reset(self, source: Path | None) -> None:
        self.enabled_box.setChecked(False)
        self._source = source
        self.enabled_box.setEnabled(source is not None)
        self.position.setCurrentIndex(NUMBER_POSITIONS.index("bottom_right"))
        with QSignalBlocker(self.page):
            self.page.setRange(1, 1)
            self.page.setSuffix("")

    def select(self, number: int) -> None:
        if self._source:
            self.reset(self._source)
            self.page.setMaximum(max(1, number))
            self.page.setValue(number)
            self.enabled_box.setChecked(True)

    def selection(self) -> tuple[int, str]:
        if self.blocker():
            raise ValueError("unavailable signature preview")
        if self.enabled_box.isChecked():
            return self.page.value(), self.position.currentData()
        return 0, "bottom_right"

    def blocker(self) -> str:
        return tr(self._problem, self._locale) if self._problem else ""

    def _status(self, key: str) -> None:
        self._problem = key
        self._image = QImage()
        self._preview.clear()
        if key:
            self._preview.setText(self.blocker())
        self.changed.emit()

    def _toggle(self, checked: bool) -> None:
        self._renderer.cancel_pending()
        self._document.close()
        self._details.setVisible(checked)
        self.page.setEnabled(False)
        self.position.setEnabled(False)
        if checked and self._source:
            self._status("rotation.preview_loading")
            self._document.load(self._source)
        else:
            self._status("")

    def _loaded(self, error) -> None:
        count = self._document.pageCount()
        if error or not count:
            self._status("cert.error.signature_placement")
            return
        with QSignalBlocker(self.page):
            self.page.setRange(1, count)
            self.page.setSuffix(f" / {count}")
        self.page.setEnabled(True)
        self.position.setEnabled(True)
        self._request()

    def _request(self) -> None:
        if not self.enabled_box.isChecked() or not self._document.pageCount():
            return
        self._renderer.cancel_pending()
        page = self.page.value() - 1
        size = self._document.pagePointSize(page)
        try:
            signature_rect(size.width(), size.height(), self.position.currentData())
        except ValueError:
            self._status("cert.error.signature_placement")
            return
        self._status("rotation.preview_loading")
        options = RemoteRenderOptions()
        options.setAnnotations(True)
        scaled = size.scaled(_PREVIEW, _PREVIEW, Qt.AspectRatioMode.KeepAspectRatio)
        self._renderer.requestPage(page, scaled.toSize(), options)

    def _rendered(self, index, size, image, options, request) -> None:
        if index != self.page.value() - 1 or not self.enabled_box.isChecked():
            return
        if image.isNull():
            self._status("cert.error.signature_placement")
            return
        self._image = image
        self._redraw()

    def _redraw(self) -> None:
        if self._image.isNull():
            return
        size = self._document.pagePointSize(self.page.value() - 1)
        x, y, w, h = signature_rect(size.width(), size.height(), self.position.currentData())
        pixmap = QPixmap(self._image.size())
        pixmap.fill(Qt.GlobalColor.white)
        with QPainter(pixmap) as pen:
            pen.drawImage(0, 0, self._image)
            sx, sy = pixmap.width() / size.width(), pixmap.height() / size.height()
            pen.setPen(Qt.GlobalColor.black)
            pen.setBrush(Qt.GlobalColor.white)
            pen.drawRect(QRectF(x * sx, y * sy, w * sx, h * sy))
            for i in range(1, 4):
                pen.drawLine(
                    round((x + 8) * sx),
                    round((y + h * i / 4) * sy),
                    round((x + w * (0.9 if i == 2 else 0.65)) * sx),
                    round((y + h * i / 4) * sy),
                )
        self._preview.setPixmap(pixmap)
        self._problem = ""
        self.changed.emit()
