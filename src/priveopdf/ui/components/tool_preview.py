"""A read-only, one-page-at-a-time view of source PDFs and completed outputs."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QRect, QSignalBlocker, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QImage, QKeySequence, QPainter, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from priveopdf.ui.components.buttons import IconButton, SecondaryButton
from priveopdf.ui.components.cards import ElidedLabel
from priveopdf.ui.components.feedback import announce
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.theme.tokens import SIZES, SPACING
from priveopdf.utils.secure_paths import preview_stamp
from priveopdf.workers.render_client import RemotePdfDocument, bounded_render_size


def on_paper(image: QImage) -> QImage:
    """Give transparent pages the same paper background for viewing and comparison."""
    if image.isNull() or not image.hasAlphaChannel():
        return image
    paper = QImage(image.size(), QImage.Format.Format_RGB32)
    paper.fill(Qt.GlobalColor.white)
    with QPainter(paper) as painter:
        painter.drawImage(0, 0, image)
    return paper


class PreviewImage(QLabel):
    def __init__(self) -> None:
        super().__init__()
        self.image = QImage()
        self._area = QRect()
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def display(self, image: QImage) -> None:
        self.image = image
        self.focus_area(QRect())

    def focus_area(self, rect: QRect) -> None:
        self._area = rect
        image = self.image
        if not rect.isEmpty():
            image = image.copy(rect.adjusted(-24, -24, 24, 24).intersected(image.rect()))
        if not image.isNull() and not self.size().isEmpty():
            self.setPixmap(
                QPixmap.fromImage(image).scaled(
                    bounded_render_size(self.size()),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        else:
            self.clear()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self.focus_area(self._area)


Stamp = tuple[int, ...]


class _Pane(QWidget):
    """One page, no text extraction or interactive links, no file writes."""

    page_changed = Signal(int)

    def __init__(
        self,
        label: str,
        files: tuple[Path, ...],
        locale: Locale,
        stamps: dict[Path, Stamp],
        stale: Callable[[Path], bool] | None,
    ) -> None:
        super().__init__()
        self._locale: Locale = locale
        self._stale = stale
        self._files = files
        self._stamps = stamps
        self._heading = tr(label, locale)
        self._scale = 1.0
        self._pending = -1
        self._document = RemotePdfDocument(self)
        self._document.loaded.connect(self._loaded)
        self._document.resultReady.connect(self._received)
        self._file = QSpinBox()
        self._file.setRange(1, len(files))
        self._file.setSuffix(f" / {len(files)}")
        self._file.setAccessibleName(self._heading)
        self._file.setKeyboardTracking(False)
        self._file.setVisible(len(files) > 1)
        self._file.valueChanged.connect(self._select_file)
        self._previous = IconButton("←", tr("extra.preview_previous_file", locale))
        self._next = IconButton("→", tr("extra.preview_next_file", locale))
        for button, callback in (
            (self._previous, self._file.stepDown),
            (self._next, self._file.stepUp),
        ):
            button.setAutoDefault(False)
            button.setAccessibleName(button.toolTip())
            button.clicked.connect(callback)
            button.setVisible(len(files) > 1)
        self._name = ElidedLabel()
        self._name.setTextFormat(Qt.TextFormat.PlainText)
        self._page = QSpinBox()
        self._page.setRange(1, 1)
        self._page.setPrefix(tr("viewer.page_number.prefix", locale))
        self._page.setKeyboardTracking(False)
        self._page.setAccessibleName(
            self._heading + " · " + tr("viewer.page_number.accessible", locale)
        )
        self._page.valueChanged.connect(self._request)
        self._page.valueChanged.connect(self.page_changed.emit)
        self._status = QLabel()
        self._status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status.setWordWrap(True)
        self._status.setObjectName("HelpText")
        self._image = PreviewImage()
        self._area = QScrollArea()
        self._area.setObjectName("WritingDesk")
        self._area.setFrameShape(QScrollArea.Shape.NoFrame)
        self._area.setWidget(self._image)
        self._area.setWidgetResizable(True)
        self._area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._area.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        row = QHBoxLayout()
        title = QLabel(self._heading)
        title.setObjectName("SectionTitle")
        title.setMinimumHeight(SIZES["button"])
        self._name.setMinimumHeight(SIZES["button"])
        row.addWidget(title)
        row.addStretch(1)
        row.addWidget(self._page)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING["sm"])
        layout.addLayout(row)
        names = QHBoxLayout()
        names.addWidget(self._previous)
        names.addWidget(self._file)
        names.addWidget(self._next)
        names.addWidget(self._name, 1)
        layout.addLayout(names)
        layout.addWidget(self._area, 1)
        layout.addWidget(self._status, 1)
        self._open(1)

    def _message(self, key: str) -> None:
        self._image.display(QImage())
        message = tr(key, self._locale)
        self._status.setText(message)
        self._status.show()
        self._area.hide()
        if key != "rotation.preview_loading":
            announce(self, message)

    def _select_file(self, index: int) -> None:
        self._open(index)
        self.page_changed.emit(1)

    def _open(self, index: int, number: int = 1) -> None:
        self.shutdown()
        self._wanted = number
        self._previous.setEnabled(index > 1)
        self._next.setEnabled(index < len(self._files))
        self._path = self._files[index - 1]
        self._is_image = self._path.suffix.lower() in {".png", ".jpg"}
        self._page.setVisible(not self._is_image)
        self._name.setText(self._path.name)
        self._page.setEnabled(False)
        self._page.setSuffix("")
        with QSignalBlocker(self._page):
            self._page.setRange(1, 1)
        current = preview_stamp(self._path)
        if (
            not current
            or (self._stale and self._stale(self._path))
            or self._stamps.setdefault(self._path, current) != current
        ):
            self._message("extra.preview_changed")
            return
        self._message("rotation.preview_loading")
        if self._is_image:
            self._request(number)
        else:
            self._document.load(str(self._path))

    def _loaded(self, error: object) -> None:
        if not self._document.pageCount():
            key = (
                "source.protected"
                if error == self._document.Error.IncorrectPassword
                else "compare.failed"
            )
            self._message(key)
            return
        self._page.setMaximum(self._document.pageCount())
        self._page.setSuffix(f" / {self._document.pageCount()}")
        self.follow(self._wanted)

    def _request(self, number: int) -> None:
        if self._pending >= 0:
            self._document.cancel_request(self._pending)
            self._pending = -1
        self._wanted = number
        if number < 1 or number > (1 if self._is_image else self._document.pageCount()):
            self._page.setEnabled(False)
            self._message("compare.missing")
            return
        self._page.setEnabled(True)
        if not self._still_current():
            self._message("extra.preview_changed")
            return
        self._message("rotation.preview_loading")
        if self._is_image:
            self._pending = self._document.preview_image(self._path, self._stamps[self._path])
            return
        size = self._document.pagePointSize(number - 1)
        scale = 1600 / max(1, size.width(), size.height())
        pixels = [max(1, round(v * scale)) for v in (size.width(), size.height())]
        self._pending = self._document.request(
            "render", page=number - 1, size=pixels, annotations=True
        )

    def _still_current(self) -> bool:
        current = preview_stamp(self._path)
        return bool(current and current == self._stamps.get(self._path))

    def check_visible(self) -> None:
        if not self._image.image.isNull() and not self._still_current():
            self._message("extra.preview_changed")

    def _received(self, request: int, action: str, image: object) -> None:
        if request != self._pending or action != ("preview_image" if self._is_image else "render"):
            return
        self._pending = -1
        if not self._still_current():
            self._message("extra.preview_changed")
            return
        if not isinstance(image, QImage) or image.isNull():
            self._message("compare.failed")
            return
        self._status.hide()
        self._area.show()
        self._image.display(on_paper(image))
        self._area.setAccessibleName(
            self._heading
            + " · "
            + self._path.name
            + " · "
            + (self._file.text() if self._is_image else self._page.text())
        )
        self.set_scale(self._scale)
        for scroll in (self._area.horizontalScrollBar(), self._area.verticalScrollBar()):
            scroll.setValue(0)

    def current_page(self) -> int:
        # Before metadata arrives the spin box is still a one-page placeholder.
        if self._document.status() == self._document.Status.Loading and self._wanted > 0:
            return self._wanted
        return self._page.value()

    def follow(self, number: int, index: int | None = None) -> None:
        if index is not None and index != self._file.value():
            with QSignalBlocker(self._file):
                self._file.setValue(index)
            self._open(index, number)
            return
        self._wanted = number
        if not self._is_image and not self._document.pageCount():
            return
        if self._page.isEnabled() and number == self._page.value():
            return
        if 1 <= number <= self._page.maximum():
            with QSignalBlocker(self._page):
                self._page.setValue(number)
        self._request(number)

    def set_scale(self, scale: float) -> None:
        self._scale = scale
        size = QSize(0, 0)
        if scale > 1 and not self._image.image.isNull():
            size = self._image.image.size().scaled(
                self._area.maximumViewportSize() * scale, Qt.AspectRatioMode.KeepAspectRatio
            )
        self._image.setMinimumSize(bounded_render_size(size) if scale > 1 else size)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.set_scale(self._scale)

    def shutdown(self) -> None:
        self._pending = -1
        self._document.close()
        self._image.display(QImage())


class ToolPreview(QDialog):
    """Only opened by an explicit user action. Closing cancels both workers."""

    def __init__(
        self,
        parent: QWidget,
        locale: Locale,
        sources: tuple[Path, ...],
        outputs: tuple[Path, ...],
        stamps: dict[Path, Stamp],
        stale: Callable[[Path], bool] | None = None,
        source_pages: tuple[tuple[int, ...], ...] = (),
    ) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setWindowTitle(
            tr("extra.preview_both" if sources and outputs else "extra.preview", locale)
        )
        self._panes = []
        layout = QVBoxLayout(self)
        columns = QHBoxLayout()
        columns.setSpacing(SPACING["md"])
        for label, files in (("extra.preview_source", sources), ("extra.preview_result", outputs)):
            if files:
                pane = _Pane(
                    label, files, locale, stamps, stale if label == "extra.preview_source" else None
                )
                columns.addWidget(pane, 1)
                self._panes.append(pane)
        layout.addLayout(columns, 1)
        tools = QHBoxLayout()
        self._sync = QCheckBox(tr("extra.preview_sync", locale))
        self._sync.setChecked(True)
        self._sync.setVisible(len(self._panes) == 2)
        self._groups = (
            source_pages if len(sources) == 1 and len(outputs) == len(source_pages) else ()
        )
        if len(self._panes) == 2:
            before, after = self._panes
            before.page_changed.connect(self._from_source)
            after.page_changed.connect(self._from_result)
            self._sync.toggled.connect(self._link)
            self._from_result(1)
        target = self._panes[-1] if len(outputs) > 1 else self._panes[0]
        for button, key in ((target._previous, "Ctrl+PgUp"), (target._next, "Ctrl+PgDown")):
            button.setToolTip(f"{button.toolTip()} ({key})")
            button.setAccessibleDescription(key)
            QShortcut(QKeySequence(key), self, button.click)
        self._watch = QTimer(self)
        for side in self._panes:
            self._watch.timeout.connect(side.check_visible)
        self._watch.start(1000)
        tools.addWidget(self._sync)
        tools.addStretch(1)
        zoom = QComboBox()
        zoom.setAccessibleName(tr("viewer.zoom_value.accessible", locale))
        zoom.addItem(tr("viewer.fit_menu", locale), 1.0)
        for percent in (150, 200, 300):
            zoom.addItem(f"{percent} %", percent / 100)

        def zoom_changed() -> None:
            for pane in self._panes:
                pane.set_scale(zoom.currentData())

        zoom.currentIndexChanged.connect(zoom_changed)
        tools.addWidget(zoom)
        close = SecondaryButton(tr("options.close", locale))
        close.setAutoDefault(False)
        close.clicked.connect(self.reject)
        tools.addWidget(close)
        layout.addLayout(tools)
        self.resize(
            parent.window().size().boundedTo(self.screen().availableGeometry().size()) * 0.9
        )

    def _from_result(self, page: int) -> None:
        if not self._sync.isChecked():
            return
        before, after = self._panes
        if self._groups:
            pages = self._groups[after._file.value() - 1]
            page = pages[page - 1] if page <= len(pages) else 0
        before.follow(page)

    def _from_source(self, page: int) -> None:
        if not self._sync.isChecked():
            return
        after = self._panes[1]
        if not self._groups:
            after.follow(page)
            return
        # Prefer the current file for overlaps and repeated extractions.
        current = after._file.value()
        pages = self._groups[current - 1]
        if page in pages:
            after.follow(pages.index(page) + 1)
            return
        for index, pages in enumerate(self._groups, start=1):
            if page in pages:
                after.follow(pages.index(page) + 1, index)
                return
        after.follow(0)

    def _link(self, on: bool) -> None:
        if on:
            self._from_source(self._panes[0].current_page())
        else:
            for side in self._panes:
                side.follow(side.current_page())

    def done(self, result: int) -> None:
        self._watch.stop()
        for pane in self._panes:
            pane.shutdown()
        super().done(result)
