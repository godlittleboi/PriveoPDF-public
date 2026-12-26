"""Review drawing edits across pages and save only the verified preview."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from PySide6.QtCore import (
    QEvent,
    QObject,
    QPoint,
    QPointF,
    QRectF,
    QSignalBlocker,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QContextMenuEvent, QKeyEvent, QMouseEvent, QPainter, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from priveopdf.app.settings import AppSettings
from priveopdf.domain.jobs import CopyPdfOptions, JobRequest, JobResult, OperationType
from priveopdf.ui.components import (
    ElidedLabel,
    GhostButton,
    OutputTargetField,
    PdfInputPanel,
    SecondaryButton,
    SurfacePanel,
    ToolActionBar,
)
from priveopdf.ui.components.cards import _current_tokens
from priveopdf.ui.components.isolated_pdf_view import IsolatedPdfView
from priveopdf.ui.components.pdf_input import open_dialog_directory
from priveopdf.ui.components.tool_flow import (
    install_page_tool_layout,
    job_result_message,
    proposed_output_directory,
)
from priveopdf.ui.components.viewer_tools import PageOverlay, ViewerTool
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.local_dialog import LocalThread
from priveopdf.ui.theme.tokens import SPACING
from priveopdf.ui.tool_pages.viewer_tool_page import VIEW_MIN_HEIGHT
from priveopdf.workers.job_runner import QtJobRunner
from priveopdf.workers.local_tasks import LocalError, Task, fingerprint, refusal
from priveopdf.workers.object_check import (
    ObjectChange,
    change_order,
    object_paths,
    validate_changes,
)
from priveopdf.workers.render_client import RemotePdfDocument


class _Outline(PageOverlay):
    def __init__(self) -> None:
        super().__init__()
        self.number = -1
        self.boxes: list[QRectF] = []
        self.selected = -1
        self.target = QRectF()
        self.handle = QRectF()
        self.resizable = False
        self.proportional = True

    def paint(self, painter: QPainter, page: int, rect: QRectF, zoom: float) -> None:
        if page != self.number or not 0 <= self.selected < len(self.boxes):
            return
        painter.save()
        painter.translate(rect.topLeft())
        painter.scale(zoom, zoom)
        color = QColor(_current_tokens().color_focus_primary)
        painter.setPen(QPen(color, 2 / zoom, Qt.PenStyle.DashLine))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        original = self.boxes[self.selected]
        painter.drawRect(original.adjusted(-1, -1, 1, 1))
        if self.target != original:
            painter.setPen(QPen(color, 2 / zoom))
            tint = QColor(color)
            tint.setAlpha(36)
            painter.setBrush(tint)
            painter.drawRect(self.target)
        if self.resizable:
            corner = self.target.bottomRight()
            d = 5 / zoom
            self.handle = QRectF(corner.x() - d, corner.y() - d, d * 2, d * 2)
            painter.fillRect(self.handle, color)
        painter.restore()


class _Pick(ViewerTool):
    picked = Signal(int)
    dragged = Signal(int, int)
    resized = Signal(int, int)

    def __init__(self, outline: _Outline) -> None:
        super().__init__()
        self.outline = outline
        self.start: QPointF | None = None
        self._initial = QRectF()
        self._sizing = False

    def cursor(self, page: int | None, point: QPointF) -> Qt.CursorShape | None:
        if page != self.outline.number:
            return None
        if self.outline.resizable and self.outline.handle.contains(point):
            return Qt.CursorShape.SizeFDiagCursor
        if self._on_target(point) or any(box.contains(point) for box in self.outline.boxes):
            return Qt.CursorShape.SizeAllCursor
        return None

    def _on_target(self, point: QPointF) -> bool:
        index = self.outline.selected
        return (
            0 <= index < len(self.outline.boxes)
            and self.outline.target != self.outline.boxes[index]
            and self.outline.target.contains(point)
        )

    def select_at(self, point: QPointF) -> bool:
        if self._on_target(point):
            return True
        for i in reversed(range(len(self.outline.boxes))):
            if self.outline.boxes[i].adjusted(-2, -2, 2, 2).contains(point):
                self.picked.emit(i)
                return True
        return False

    def press(self, page: int | None, point: QPointF, event: QMouseEvent) -> bool:
        self.start = None
        if event.button() != Qt.MouseButton.LeftButton or page != self.outline.number:
            return False
        self._sizing = self.outline.resizable and self.outline.handle.contains(point)
        if not self._sizing and not self.select_at(point):
            return False
        self.start = point
        self._initial = QRectF(self.outline.target)
        return True

    def move(self, page: int | None, point: QPointF, event: QMouseEvent) -> bool:
        if self.start is None or page != self.outline.number or self.outline.selected < 0:
            return False
        delta = point - self.start
        if self._sizing:
            box = self.outline.boxes[self.outline.selected]
            w = self._initial.width() + delta.x()
            h = self._initial.height() + delta.y()
            sx = min(10.0, max(0.05, w / box.width())) if box.width() else 1
            sy = min(10.0, max(0.05, h / box.height())) if box.height() else 1
            if self.outline.proportional:
                sx = sy = sx if abs(delta.x()) >= abs(delta.y()) else sy
            self.outline.target = QRectF(self._initial)
            self.outline.target.setWidth(box.width() * sx)
            self.outline.target.setHeight(box.height() * sy)
        else:
            self.outline.target = self._initial.translated(delta)
        self.outline.changed.emit()
        return True

    def release(self, page: int | None, point: QPointF, event: QMouseEvent) -> bool:
        if self.start is None:
            return False
        if not self.move(page, point, event) or (point - self.start).manhattanLength() <= 2:
            self.outline.target = self._initial
            self.outline.changed.emit()
        else:
            obj = self.outline.boxes[self.outline.selected]
            target = self.outline.target
            if self._sizing:
                x = target.width() / obj.width() if obj.width() else 1
                y = target.height() / obj.height() if obj.height() else 1
                self.resized.emit(round(100 * x), round(100 * y))
            else:
                self.dragged.emit(round(target.x() - obj.x()), round(target.y() - obj.y()))
        self.start = None
        return True


class ObjectDialog(QDialog):
    open_pdf_requested = Signal(object)
    continue_requested = Signal(object, str)

    def __init__(
        self,
        parent: QWidget,
        locale: Locale,
        settings: AppSettings,
        source: Path | None,
        tools: list[tuple[str, str]],
        page: int = 1,
    ) -> None:
        super().__init__(parent)
        self._locale: Locale = locale
        self._settings = settings
        self.setWindowTitle(self._label("title"))
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self._source: Path | None = None
        self._image: Path | None = None
        self._image_id: tuple[int, ...] = ()
        self._paths: list[tuple[int, ...]] = []
        self._pending: dict[tuple[int, ...], ObjectChange] = {}
        self._resume_path: tuple[int, ...] = ()
        self._thread: LocalThread | None = None
        self._inspection: Task | None = None
        self._preview_task: Task | None = None
        self._checking: ObjectChange | None = None
        self._preview_id: tuple[int, ...] = ()
        self._temp: tempfile.TemporaryDirectory[str] | None = None
        self._runner = runner = QtJobRunner(self)
        self.destroyed.connect(lambda: runner.shutdown())
        self._runner.finished.connect(self._saved)
        self._input = PdfInputPanel(locale=locale, settings=settings)
        self._input.paths_selected.connect(self._selected)
        self._name = ElidedLabel()
        self._name.setTextFormat(Qt.TextFormat.PlainText)
        self._name.setObjectName("SectionTitle")
        self._name.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self._stack = QStackedWidget()
        self._document = RemotePdfDocument(self)
        self._proof = RemotePdfDocument(self)
        self._view = self._reader(self._document)
        self._after = self._reader(self._proof)
        self._scroll = QTimer(self)
        self._scroll.setSingleShot(True)
        self._scroll.setInterval(160)
        self._scroll.timeout.connect(self._follow_view)
        self._view.verticalScrollBar().valueChanged.connect(self._scroll_changed)
        self._document.loaded.connect(self._loaded)
        self._proof.loaded.connect(self._preview_loaded)
        self._outline = _Outline()
        self._pick = _Pick(self._outline)
        self._view.add_overlay(self._outline)
        self._view.set_active_tool(self._pick)
        self._panel = SurfacePanel(role="primary")
        flow = QVBoxLayout(self._panel)
        flow.setSpacing(SPACING["sm"])
        self._page = QSpinBox()
        self._page.setRange(1, 500)
        self._page.setKeyboardTracking(False)
        self._page.setPrefix(tr("viewer.page_number.prefix", locale))
        self._page.setAccessibleName(tr("viewer.page_number.accessible", locale))
        self._page.valueChanged.connect(self._inspect)
        self._nested = QCheckBox(self._label("nested"))
        self._nested.setToolTip(self._label("nested_help"))
        self._nested.toggled.connect(self._inspect)
        self._objects = QComboBox()
        self._objects.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self._objects.setAccessibleName(self._label("pick"))
        self._objects.setPlaceholderText(self._label("pick"))
        self._objects.currentIndexChanged.connect(self._select)
        self._pick.picked.connect(self._objects.setCurrentIndex)
        self._pick.dragged.connect(self._drag)
        self._pick.resized.connect(self._resized)
        self._mode = QComboBox()
        self._mode.setAccessibleName(tr("edit.mode", locale))
        for key in ("move", "remove", "replace", "resize"):
            self._mode.addItem(self._label(key), key)
        self._mode.currentIndexChanged.connect(self._invalidate)
        for control in (self._objects, self._mode):
            flow.addWidget(control)
        row = QHBoxLayout()
        self._dx = QSpinBox()
        self._dy = QSpinBox()
        for spin, axis in ((self._dx, "x"), (self._dy, "y")):
            spin.setRange(-14400, 14400)
            spin.setPrefix(axis.upper() + " ")
            spin.setSuffix(tr("edit.units", locale))
            spin.setAccessibleName(self._label(axis))
            spin.setToolTip(self._label(axis))
            spin.valueChanged.connect(self._invalidate)
            row.addWidget(spin)
        flow.addLayout(row)
        self._dimensions = QWidget()
        shape = QHBoxLayout(self._dimensions)
        shape.setContentsMargins(0, 0, 0, 0)
        self._sx = QSpinBox()
        self._sy = QSpinBox()
        for field, key in ((self._sx, "width"), (self._sy, "height")):
            column = QVBoxLayout()
            label = QLabel(self._label(key))
            label.setBuddy(field)
            field.setAccessibleName(label.text())
            field.setRange(5, 1000)
            field.setValue(100)
            field.setSuffix(" %")
            field.setKeyboardTracking(False)
            field.valueChanged.connect(self._scaled)
            column.addWidget(label)
            column.addWidget(field)
            shape.addLayout(column)
        self._linked = QCheckBox(self._label("linked"))
        self._linked.setChecked(True)
        self._linked.toggled.connect(self._scaled)
        flow.addWidget(self._dimensions)
        flow.addWidget(self._linked)
        self._load_image = SecondaryButton(tr("edit.choose", locale))
        self._load_image.clicked.connect(self._choose_image)
        self._asset = ElidedLabel()
        self._asset.setTextFormat(Qt.TextFormat.PlainText)
        self._help = QLabel()
        self._help.setObjectName("HelpText")
        self._help.setWordWrap(True)
        self._preview = SecondaryButton()
        self._preview.clicked.connect(self._check)
        self._keep = SecondaryButton()
        self._keep.clicked.connect(self._keep_change)
        for control in (self._load_image, self._asset, self._help, self._keep):
            flow.addWidget(control)
        self._changes = QComboBox()
        self._changes.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self._changes.activated.connect(self._resume_change)
        self._discard = SecondaryButton(self._label("discard"))
        self._discard.clicked.connect(self._discard_change)
        for control in (self._changes, self._discard, self._preview):
            flow.addWidget(control)
        dest = SurfacePanel(role="primary")
        out = QVBoxLayout(dest)
        self._output = OutputTargetField(
            "file", locale, neutral_names=settings.neutral_output_names()
        )
        self._bar = ToolActionBar(locale)
        self._bar.set_continue_tools(tools)
        self._bar.set_action_text_key("forms.action")
        self._bar.open_pdf_requested.connect(self._open)
        self._bar.continue_requested.connect(self._continue)
        self._bar.action_requested.connect(self._save)
        self._bar.cancel_requested.connect(self._cancel)
        self._output.changed.connect(self._destination)
        out.addWidget(self._output)
        out.addWidget(self._bar)
        close = GhostButton(tr("options.close", locale))
        close.clicked.connect(self.reject)
        install_page_tool_layout(
            self,
            back=close,
            header=(self._input, self._name, self._page, self._nested),
            pages=self._stack,
            side_panels=(self._panel, dest),
        )
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)
        self._view.setAccessibleName(self._label("pick"))
        self._view.setAccessibleDescription(self._label("keys"))
        self._view.installEventFilter(self)
        self._view.viewport().installEventFilter(self)
        self.resize(980, 680)
        self._invalidate()
        if source:
            self._selected([source], page)

    def _label(self, key: str, **values: object) -> str:
        return tr("objects." + key, self._locale, **values)

    def _reader(self, doc: RemotePdfDocument) -> IsolatedPdfView:
        view = IsolatedPdfView()
        view.set_locale(self._locale)
        view.setDocument(doc)
        view.setMinimumHeight(VIEW_MIN_HEIGHT)
        view.setZoomMode(IsolatedPdfView.ZoomMode.FitInView)
        view.zoom_requested.connect(
            lambda factor, anchor: view.setZoomFactor(view.zoomFactor() * factor, anchor)
        )
        self._stack.addWidget(view)
        return view

    def _selected(self, paths: list[Path], page: int = 1) -> None:
        if not paths or self._bar.is_running():
            return
        self._document.close()
        self._source = paths[0]
        self._name.setText(self._source.name)
        self._output.clear()
        self._input.set_loaded(True)
        self._pending.clear()
        self._resume_path = ()
        self._changes.clear()
        self._inspection = None
        with QSignalBlocker(self._page):
            self._page.setRange(1, 500)
            self._page.setValue(page)
        self._output.propose(
            proposed_output_directory(self._source, self._settings),
            self._source.stem,
            self._label("suffix"),
        )
        self._inspect()

    def _visible_page(self) -> int:
        centre = QPointF(self._view.viewport().rect().center())
        visible = self._view.page_at(centre)
        return (self._view.pageNavigator().currentPage() if visible is None else visible) + 1

    def _scroll_changed(self) -> None:
        if self._bar.is_running() or self._stack.currentIndex() or not self._document.pageCount():
            return
        # Never offer an edit for the previous page while the user scrolls.
        # Wait for the wheel to settle before asking for a new inspection.
        if self._visible_page() != self._page.value():
            self._scroll.start()
            self._preview.setEnabled(False)
            self._keep.setEnabled(False)
        elif self._scroll.isActive():
            self._scroll.stop()
            self._state()

    def _follow_view(self) -> None:
        if self._bar.is_running() or self._stack.currentIndex() or not self._document.pageCount():
            return
        self._page.setValue(self._visible_page())
        if not self._bar.is_running():
            self._state()

    def _inspect(self) -> None:
        if self._source is None or self._bar.is_running():
            return
        self._scroll.stop()
        self._paths.clear()
        self._objects.clear()
        self._outline.boxes = []
        self._outline.number = -1
        self._invalidate()
        try:
            if self._inspection:
                self._inspection.verify()
            task = Task(
                "objects", self._source, first=self._page.value(), nested=self._nested.isChecked()
            )
            if self._inspection and self._inspection.identities != task.identities:
                raise LocalError("changed")
            self._submit(task)
        except (OSError, LocalError, ValueError) as exc:
            self._error(refusal(exc))

    def _submit(self, task: Task) -> None:
        self._busy(True)
        self._thread = LocalThread(self, task)
        self._thread.finished.connect(self._finished)
        self._checking = None
        self._thread.progress.connect(self._progress)
        self._thread.start()

    def _progress(self, done: int, total: int) -> None:
        if self._thread:
            changes = change_order(self._thread.task)
            self._checking = changes[done] if done < len(changes) else None
            self._bar.set_progress(done, total)

    def _busy(self, running: bool) -> None:
        for widget in (
            self._input,
            self._panel,
            self._stack,
            self._output,
            self._page,
            self._nested,
        ):
            widget.setEnabled(not running)
        if running:
            self._bar.set_running()
        else:
            self._bar.finish_inspection("", success=False)

    def _error(self, code: str, change: ObjectChange | None = None) -> None:
        self._resume_path = ()
        self._busy(False)
        self._invalidate()
        if code in ("limit", "pages"):
            message = self._label("limit")
        elif code in ("group_conflict", "object_limit"):
            message = self._label(code)
        elif code == "image":
            message = self._label("invalid_image")
        elif code in ("cancel", "changed", "isolation", "too_large"):
            message = tr("extra." + code, self._locale)
        else:
            message = self._label(
                code if code in ("outside", "signed", "unchanged_object", "image") else "layout"
            )
        if change is not None and code != "cancel":
            message = self._label(
                "change", page=change.path[0], n=change.occurrence + 1, action=message
            )
        self._bar.show_error(message)

    def _finished(self) -> None:
        thread = self._thread
        if thread is None:
            return
        self._thread = None
        thread.deleteLater()
        if thread.error or thread.stop.is_set():
            self._error(thread.error or "cancel", self._checking)
            return
        task = thread.task
        try:
            task.verify()
            if task.op == "objects":
                self._inspection = task
                with QSignalBlocker(self._page):
                    self._page.setMaximum(thread.data["pages"])
                self._outline.number = task.first - 1
                self._paths = object_paths(task.first, thread.data["depths"])
                with QSignalBlocker(self._objects):
                    for i, (kind, x, y, r, b) in enumerate(thread.data["items"], 1):
                        self._outline.boxes.append(QRectF(x, y, r - x, b - y))
                        depth = thread.data["depths"][i - 1]
                        label = self._label(
                            "item", n=i, kind=self._label(kind), w=round(r - x), h=round(b - y)
                        )
                        if depth:
                            label = self._label("inside", depth=depth, item=label)
                        self._objects.addItem(label, kind)
                        self._objects.setItemData(i - 1, label, Qt.ItemDataRole.ToolTipRole)
                if not self._document.pageCount():
                    self._document.load(str(task.source))
                else:
                    self._loaded(RemotePdfDocument.Error.None_)
            elif task.output:
                self._preview_task = task
                self._preview_id = fingerprint(task.output)
                self._proof.load(str(task.output))
        except (LocalError, OSError, ValueError):
            self._error("changed")

    def _loaded(self, error: object) -> None:
        if (
            error != self._document.Error.None_
            or self._document.pageCount() != self._page.maximum()
        ):
            self._objects.clear()
            self._error("layout")
            return
        if self._visible_page() != self._page.value():
            self._view.pageNavigator().jump(self._page.value() - 1)
        self._busy(False)
        if not self._pending and self._objects.count():
            with QSignalBlocker(self._objects):
                self._objects.setCurrentIndex(0)
        if self._resume_path:
            path, self._resume_path = self._resume_path, ()
            if path not in self._paths:
                self._error("changed")
                return
            with QSignalBlocker(self._objects):
                self._objects.setCurrentIndex(self._paths.index(path))
        self._select(self._objects.currentIndex())

    def _preview_loaded(self, error: object) -> None:
        if (
            error != self._proof.Error.None_
            or self._proof.pageCount() != self._document.pageCount()
        ):
            self._error("layout")
            return
        self._stack.setCurrentIndex(1)
        preview = self._preview_task
        page = self._page.value()
        if preview and preview.changes:
            self._show_list(preview.changes)
            if all(edit.path[0] != page for edit in preview.changes):
                page = preview.changes[0].path[0]
        elif preview:
            page = preview.first
        self._after.pageNavigator().jump(page - 1)
        self._busy(False)
        self._state()

    def select_removal(self) -> None:
        self._mode.setCurrentIndex(self._mode.findData("remove"))

    def _path(self) -> tuple[int, ...]:
        index = self._objects.currentIndex()
        return self._paths[index] if 0 <= index < len(self._paths) else ()

    def _select(self, index: int) -> None:
        self._outline.selected = index
        self._objects.setToolTip(self._objects.currentText())
        path = self._path()
        change = self._pending.get(path)
        self._image = change.image if change else None
        self._image_id = change.image_id if change else ()
        self._asset.setText(self._image.name if self._image else "")
        with QSignalBlocker(self._sx), QSignalBlocker(self._sy):
            self._sx.setValue(change.scale_x if change else 100)
            self._sy.setValue(change.scale_y if change else 100)
        if change and change.action == "resize":
            with QSignalBlocker(self._linked):
                self._linked.setChecked(change.scale_x == change.scale_y)
        with QSignalBlocker(self._dx), QSignalBlocker(self._dy):
            self._dx.setValue(change.dx if change else 0)
            self._dy.setValue(change.dy if change else 0)
        with QSignalBlocker(self._mode):
            if change:
                self._mode.setCurrentIndex(self._mode.findData(change.action))
            elif self._pending or (
                self._mode.currentData() == "replace" and self._objects.currentData() != "image"
            ):
                self._mode.setCurrentIndex(0)
        self._changes.setCurrentIndex(list(self._pending).index(path) + 1 if change else 0)
        self._invalidate()

    def _change(self) -> ObjectChange:
        mode = self._mode.currentData()
        return ObjectChange(
            path=self._path(),
            occurrence=self._objects.currentIndex(),
            nested=self._nested.isChecked(),
            action=mode,
            dx=self._dx.value() if mode in ("move", "resize") else 0,
            dy=self._dy.value() if mode in ("move", "resize") else 0,
            scale_x=self._sx.value() if mode == "resize" else 100,
            scale_y=self._sy.value() if mode == "resize" else 100,
            image=self._image if mode == "replace" else None,
            image_id=self._image_id if mode == "replace" else (),
        )

    def _show_list(self, changes: tuple[ObjectChange, ...]) -> None:
        self._changes.clear()
        label = self._label("list", count=len(changes))
        self._changes.setAccessibleName(label)
        self._changes.addItem(label)
        for change in changes:
            item = self._label(
                "change",
                page=change.path[0],
                n=change.occurrence + 1,
                action=self._label(change.action),
            )
            self._changes.addItem(item)
            self._changes.setItemData(self._changes.count() - 1, item, Qt.ItemDataRole.ToolTipRole)

    def _refresh_changes(self) -> None:
        self._show_list(tuple(self._pending.values()))
        with QSignalBlocker(self._mode), QSignalBlocker(self._objects):
            self._mode.setCurrentIndex(0)
            self._objects.setCurrentIndex(-1)
        self._select(-1)
        self._view.setFocus()

    def _keep_change(self) -> None:
        if not self._keep.isEnabled() or self._bar.is_running() or not self._path():
            return
        change = self._change()
        try:
            validate_changes(tuple((self._pending | {change.path: change}).values()))
        except LocalError as exc:
            self._error(str(exc))
            return
        self._pending[change.path] = change
        self._refresh_changes()

    def _discard_change(self) -> None:
        if self._path() in self._pending and not self._bar.is_running():
            del self._pending[self._path()]
            self._refresh_changes()

    def _resume_change(self, index: int) -> None:
        if self._bar.is_running():
            return
        if self._preview_task:
            edits = self._preview_task.changes
            if 1 <= index <= len(edits):
                self._after.pageNavigator().jump(edits[index - 1].path[0] - 1)
            return
        if index == 0:
            self._objects.setCurrentIndex(-1)
            return
        if not 1 <= index <= len(self._pending):
            return
        change = list(self._pending.values())[index - 1]
        if self._nested.isChecked() == change.nested and change.path in self._paths:
            with QSignalBlocker(self._objects):
                self._objects.setCurrentIndex(self._paths.index(change.path))
            self._select(self._objects.currentIndex())
        else:
            self._resume_path = change.path
            with QSignalBlocker(self._page), QSignalBlocker(self._nested):
                self._page.setValue(change.path[0])
                self._nested.setChecked(change.nested)
            self._inspect()

    def _object_menu(self, pos: QPoint | None) -> None:
        view = self._view
        page = self._outline.number
        if pos is not None:
            if view.page_at(pos) != page or not self._pick.select_at(view.to_page(page, pos)):
                return
        elif self._path():
            pos = view.to_view(page, self._outline.target.center()).toPoint()
        else:
            return
        view.setFocus()
        menu = QMenu(self)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        for action in ("move", "resize", "replace", "remove"):
            if action == "replace" and self._objects.currentData() != "image":
                continue
            item = menu.addAction(self._label(action))
            item.triggered.connect(
                lambda checked=False, key=action: self._mode.setCurrentIndex(
                    self._mode.findData(key)
                )
            )
        menu.popup(view.viewport().mapToGlobal(pos))

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if (
            not self._view.isVisible()
            or not self._view.isEnabled()
            or self._outline.number < 0
            or self._scroll.isActive()
        ):
            return False
        if obj is self._view.viewport() and isinstance(event, QContextMenuEvent):
            self._object_menu(
                None if event.reason() == QContextMenuEvent.Reason.Keyboard else event.pos()
            )
            return True
        if (
            obj is not self._view
            or event.type() != QEvent.Type.KeyPress
            or not isinstance(event, QKeyEvent)
            or not self._path()
        ):
            return False
        key = event.key()
        modifiers = event.modifiers()
        if key == Qt.Key.Key_Menu or (
            key == Qt.Key.Key_F10 and modifiers == Qt.KeyboardModifier.ShiftModifier
        ):
            self._object_menu(None)
            return True
        if key == Qt.Key.Key_Delete and not modifiers:
            self.select_removal()
            return True
        if modifiers not in (Qt.KeyboardModifier.NoModifier, Qt.KeyboardModifier.ShiftModifier):
            return False
        arrows = {
            Qt.Key.Key_Left: (-1, 0),
            Qt.Key.Key_Right: (1, 0),
            Qt.Key.Key_Up: (0, -1),
            Qt.Key.Key_Down: (0, 1),
        }
        if key not in arrows:
            return False
        dx, dy = arrows[key]
        step = 10 if modifiers else 1
        self._drag(self._dx.value() + dx * step, self._dy.value() + dy * step)
        return True

    def _drag(self, x: int, y: int) -> None:
        if self._mode.currentData() != "resize":
            self._mode.setCurrentIndex(0)
        self._dx.setValue(x)
        self._dy.setValue(y)
        self._state()

    def _resized(self, x: int, y: int) -> None:
        self._mode.setCurrentIndex(self._mode.findData("resize"))
        self._sx.setValue(x)
        self._sy.setValue(y)
        self._state()

    def _scaled(self) -> None:
        if self._linked.isChecked():
            value = self._sy.value() if self.sender() is self._sy else self._sx.value()
            with QSignalBlocker(self._sx), QSignalBlocker(self._sy):
                self._sx.setValue(value)
                self._sy.setValue(value)
        self._invalidate()

    def _choose_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("edit.choose", self._locale),
            open_dialog_directory(self._settings),
            tr("edit.filter", self._locale),
        )
        if path:
            try:
                self._image_id = fingerprint(Path(path))
            except (OSError, LocalError):
                self._error("image")
                return
            self._image = Path(path)
            self._asset.setText(self._image.name)
            self._invalidate()

    def _invalidate(self) -> None:
        if self._preview_task and self._preview_task.changes:
            self._show_list(tuple(self._pending.values()))
            if self._path() in self._pending:
                self._changes.setCurrentIndex(list(self._pending).index(self._path()) + 1)
        self._preview_task = None
        self._preview_id = ()
        self._stack.setCurrentIndex(0)
        self._proof.close()
        if self._temp is not None:
            self._temp.cleanup()
            self._temp = None
        self._destination()

    def _destination(self) -> None:
        self._bar.clear_result()
        self._state()

    def _state(self) -> None:
        action = self._mode.currentData()
        ready = self._preview_task is not None and self._stack.currentIndex() == 1
        move = action in ("move", "resize")
        resizing = action == "resize"
        image = action == "replace"
        active = self._objects.currentIndex() >= 0
        self._name.setVisible(bool(self._source))
        self._page.setVisible(bool(self._source) and not ready)
        self._nested.setVisible(bool(self._source) and not ready)
        self._objects.setVisible(not ready)
        self._mode.setVisible(not ready and active)
        self._objects.setEnabled(bool(self._objects.count()))
        self._mode.setEnabled(active)
        self._dimensions.setVisible(resizing and not ready)
        self._linked.setVisible(resizing and not ready)
        self._outline.resizable = active and move
        self._outline.proportional = self._linked.isChecked()
        self._outline.handle = QRectF()
        if active:
            target = QRectF(self._outline.boxes[self._objects.currentIndex()])
            if move:
                target.translate(self._dx.value(), self._dy.value())
            if resizing:
                target.setWidth(target.width() * self._sx.value() / 100)
                target.setHeight(target.height() * self._sy.value() / 100)
            self._outline.target = target
        self._outline.changed.emit()
        self._dx.setVisible(move and active and not ready)
        self._dy.setVisible(move and active and not ready)
        self._load_image.setVisible(image and not ready)
        self._asset.setVisible(image and self._image is not None and not ready)
        self._preview.setText(self._label("back" if ready else "preview"))
        problem = ""
        if not self._source:
            problem = tr("tool.required.source", self._locale)
        elif not active:
            problem = self._label("empty")
        elif resizing and (
            not self._outline.resizable or self._sx.value() == self._sy.value() == 100
        ):
            problem = self._label("change_size")
        elif action == "move" and not (self._dx.value() or self._dy.value()):
            problem = self._label("shift")
        elif image and self._objects.currentData() != "image":
            problem = self._label("pick_image")
        elif image and self._image is None:
            problem = tr("edit.choose", self._locale)
        stored = self._pending.get(self._path())
        self._changes.setVisible(
            bool(self._preview_task.changes)
            if ready and self._preview_task
            else bool(self._pending)
        )
        self._discard.setVisible(stored is not None and not ready)
        self._keep.setText(self._label("update" if stored else "keep"))
        self._keep.setEnabled(
            not problem and not self._scroll.isActive() and self._change() != stored
        )
        self._keep.setVisible(active and (not ready or self._keep.isEnabled()))
        if self._pending and (
            not active
            or (action == "move" and not stored and not (self._dx.value() or self._dy.value()))
        ):
            problem = ""
        self._preview.setEnabled(not problem and not self._scroll.isActive())
        hint = action + "_help"
        if ready:
            hint = "review" if self._preview_task and self._preview_task.changes else "ready"
        elif not active and self._pending:
            hint = "continue"
        self._help.setText(self._label(hint))
        blocker = "" if ready else problem or self._label("required")
        if ready and not self._output.path():
            blocker = tr("tool.required.output", self._locale)
        self._bar.set_blocker(blocker)

    def _check(self) -> None:
        if self._bar.is_running() or not self._source or not self._inspection:
            return
        if self._preview_task:
            self._invalidate()
            return
        if not self._preview.isEnabled():
            return
        try:
            self._inspection.verify()
            self._temp = tempfile.TemporaryDirectory(prefix="priveopdf-object-")
            changes = self._pending.copy()
            if self._path():
                change = self._change()
                if change.action != "move" or change.dx or change.dy:
                    changes[change.path] = change
            target = Path(self._temp.name) / "preview.pdf"
            if len(changes) == 1:
                task = next(iter(changes.values())).task(self._source, target)
            else:
                task = Task(
                    "object_edits", self._source, output=target, changes=tuple(changes.values())
                )
            if (
                task.identities[:1] != self._inspection.identities
                or self._page.value() != self._inspection.first
                or self._nested.isChecked() != self._inspection.nested
            ):
                raise LocalError("changed")
            task.verify()
            self._submit(task)
        except LocalError as exc:
            self._error("changed" if str(exc) == "source" else str(exc))
        except (OSError, ValueError):
            self._error("changed")

    def _save(self) -> None:
        task = self._preview_task
        dest = self._output.path()
        if self._bar.is_running() or not task or not task.output or not dest:
            return
        try:
            task.verify()
            # Path.exists raises in a folder out of reach: the job itself answers for it.
            if fingerprint(task.output) != self._preview_id or os.path.lexists(dest):
                raise LocalError("changed")
            job = JobRequest(
                OperationType.COPY_PDF,
                (task.output,),
                dest.parent,
                CopyPdfOptions(dest, self._preview_id),
            )
            self._busy(True)
            self._runner.start(job)
        except (OSError, LocalError, ValueError):
            self._error("changed")

    def _saved(self, result: JobResult) -> None:
        self._busy(False)
        self._output.refresh()
        self._bar.finish(
            result,
            job_result_message(result, self._locale, "copy_pdf"),
            page_count=self._document.pageCount(),
        )

    def _open(self, path: Path) -> None:
        self.accept()
        self.open_pdf_requested.emit(path)

    def _continue(self, path: Path, key: str) -> None:
        self.accept()
        self.continue_requested.emit(path, key)

    def _cancel(self) -> None:
        if self._thread:
            self._thread.stop.set()
        elif self._runner.is_running():
            self._runner.cancel()
        elif self._bar.is_running():
            if self._stack.currentIndex() == 0 and not self._preview_task:
                self._document.close()
                self._objects.clear()
            self._error("cancel")

    def done(self, result: int) -> None:
        if self._bar.is_running():
            self._cancel()
            return
        self._scroll.stop()
        self._document.close()
        self._invalidate()
        super().done(result)
