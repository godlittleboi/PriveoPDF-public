"""Side-by-side comparison. Only the displayed page is requested from each worker."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QRect, QSignalBlocker, Qt, Signal
from PySide6.QtGui import QColor, QImage, QKeySequence, QPainter, QShortcut, QTextCursor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMenu,
    QPlainTextEdit,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from priveopdf.app.settings import AppSettings
from priveopdf.domain.comparison import TextDifference, text_differences
from priveopdf.domain.document_context import ToolLaunchContext
from priveopdf.domain.share_inspection import CATEGORIES, ShareInspection
from priveopdf.ui.components import GhostButton, PdfInputPanel, SecondaryButton, SurfacePanel
from priveopdf.ui.components.cards import ElidedLabel
from priveopdf.ui.components.tool_flow import bind_tool_menu
from priveopdf.ui.components.tool_preview import PreviewImage as _Preview
from priveopdf.ui.components.tool_preview import on_paper as _on_paper
from priveopdf.ui.i18n import Locale, tr
from priveopdf.ui.theme.tokens import SPACING
from priveopdf.workers.document_inspection_runner import (
    DocumentInspectionResult,
    QtDocumentInspectionRunner,
)
from priveopdf.workers.render_client import RemotePdfDocument


def _difference(left: QImage, right: QImage) -> QImage:
    delta = left.copy()
    with QPainter(delta) as painter:
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Difference)
        painter.drawImage(0, 0, right)
    delta.invertPixels()
    return delta


def _changed_bands(delta: QImage) -> tuple[int, list[QRect]]:
    """Count exact changed pixels. Group nearby rows for synchronized zoom."""
    mask = delta.createMaskFromColor(QColor(Qt.GlobalColor.white).rgba(), Qt.MaskMode.MaskOutColor)
    mask = mask.convertToFormat(QImage.Format.Format_MonoLSB)
    data = mask.constBits()
    stride = mask.bytesPerLine()
    # Ignore padding bits at the end of every raster line, including partial bytes.
    valid = (1 << mask.width()) - 1
    total = 0
    bands: list[QRect] = []
    for y in range(mask.height()):
        bits = int.from_bytes(data[y * stride : (y + 1) * stride], "little") & valid
        if not bits:
            continue
        total += bits.bit_count()
        x = (bits & -bits).bit_length() - 1
        row = QRect(x, y, bits.bit_length() - x, 1)
        if bands and y - bands[-1].bottom() <= 5:
            bands[-1] = bands[-1].united(row)
        else:
            bands.append(row)
    return total, bands


class _CompareInput(PdfInputPanel):
    def set_locale(self, locale: Locale) -> None:
        super().set_locale(locale)
        self._compact_button.setText(tr("pdf_input.change_pdf", locale))
        self._dropzone.set_text(tr("compare.drop", locale), "")


class _Side(SurfacePanel):
    pair_selected = Signal(list)
    changed = Signal()
    ready = Signal()

    def __init__(self, name: str, locale: Locale, settings: AppSettings) -> None:
        super().__init__()
        self.name = name
        self.path: Path | None = None
        self.stamp: tuple[int, ...] = ()
        self.document = RemotePdfDocument(self)
        self.document.loaded.connect(self._loaded)
        self.document.resultReady.connect(self._received)
        self.pending: set[int] = set()
        self.preview = _Preview()
        self.heading = ElidedLabel()
        self.heading.setTextFormat(Qt.TextFormat.PlainText)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setMinimumSize(0, 0)
        self.input = _CompareInput(multiple=True, locale=locale, settings=settings)
        self.input.paths_selected.connect(self._select)
        self.problem = QLabel()
        self.problem.setWordWrap(True)
        self.problem_key = ""
        self.text_mode = False
        layout = QVBoxLayout(self)
        layout.setSpacing(SPACING["sm"])
        layout.addWidget(self.heading)
        layout.addWidget(self.input)
        layout.addWidget(self.problem)
        layout.addWidget(self.preview, 1)
        layout.addWidget(self.text, 1)
        self.set_locale(locale)

    def set_locale(self, locale: Locale) -> None:
        self._locale: Locale = locale
        self.input.set_locale(locale)
        self.refresh()

    def refresh(self) -> None:
        title = tr(self.name, self._locale)
        if self.path is not None:
            title += f"   ·   {self.path.name}"
            if self.document.pageCount():
                title += "   ·   " + tr(
                    "compare.pages", self._locale, count=self.document.pageCount()
                )
        self.heading.setText(title)
        self.preview.setAccessibleName(title)
        self.text.setAccessibleName(title)
        self.input.set_loaded(self.path is not None)
        self.problem.setText(tr(self.problem_key, self._locale) if self.problem_key else "")
        self.problem.setVisible(bool(self.problem_key))
        self.preview.setVisible(not self.text_mode)
        self.text.setVisible(self.text_mode and self.path is not None and not self.problem_key)

    def _select(self, paths: list[Path]) -> None:
        if len(paths) > 1:
            self.pair_selected.emit(paths[:2])
        elif paths:
            self.open(paths[0])

    def open(self, path: Path | None) -> None:
        self.document.close()
        self.path = path
        self.stamp = _stamp(path)
        if path is not None:
            self.document.load(str(path))
        self.changed.emit()

    def _loaded(self, _error: object) -> None:
        self.changed.emit()

    def request_page(self, page: int) -> None:
        doc = self.document
        for request in self.pending:
            doc.cancel_request(request)
        self.pending.clear()
        self.preview.display(QImage())
        self.text.clear()
        self.problem_key = ""
        if self.path and self.stamp != _stamp(self.path):
            self.problem_key = "compare.reload"
        elif doc.status() == doc.Status.Error:
            self.problem_key = "compare.failed"
        elif doc.status() == doc.Status.Loading:
            self.problem_key = "compare.loading"
        elif doc.status() == doc.Status.Ready:
            if page >= doc.pageCount():
                self.problem_key = "compare.missing"
            else:
                size = doc.pagePointSize(page)
                scale = 1000 / max(size.width(), size.height())
                pixels = [max(1, round(v * scale)) for v in (size.width(), size.height())]
                self.pending.add(doc.request("render", page=page, size=pixels, annotations=True))
                self.pending.add(doc.request("page_text", page=page))
        self.refresh()

    def _received(self, request: int, action: str, result: object) -> None:
        if request not in self.pending:
            return
        self.pending.remove(request)
        if self.stamp != _stamp(self.path):
            self.problem_key = "compare.reload"
            self.preview.display(QImage())
            self.text.clear()
        elif action == "render" and isinstance(result, QImage):
            self.preview.display(_on_paper(result))
        elif action == "page_text" and isinstance(result, dict) and "text" in result:
            self.text.setPlainText(result["text"])
        else:
            self.problem_key = "compare.failed"
        self.refresh()
        self.ready.emit()


def _stamp(path: Path | None) -> tuple[int, ...]:
    if path is None:
        return ()
    try:
        stat = path.stat()
        return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns
    except OSError:
        return ()


class ComparePdfPage(QWidget):
    back_requested = Signal()

    def __init__(self, locale: Locale, settings: AppSettings) -> None:
        super().__init__()
        self._sides = tuple(_Side(key, locale, settings) for key in ("compare.a", "compare.b"))
        self._back = GhostButton()
        self._back.clicked.connect(self.back_requested.emit)
        self._prev = SecondaryButton()
        self._next = SecondaryButton()
        self._number = QSpinBox()
        self._number.setRange(1, 1)
        self._number.setKeyboardTracking(False)
        self._prev.clicked.connect(self._number.stepDown)
        self._next.clicked.connect(self._number.stepUp)
        self._number.valueChanged.connect(self._request)
        self._mode = QCheckBox()
        self._mode.toggled.connect(self._switch)
        self._diff = QCheckBox()
        self._diff.toggled.connect(self._show_difference)
        self._original = QImage()
        self._changes: list[TextDifference] | None = None
        self._bands: list[QRect] = []
        self._pixels = 0
        self._position = 0
        self._nav = QWidget()
        nav = QHBoxLayout(self._nav)
        nav.setContentsMargins(0, 0, 0, 0)
        self._earlier = SecondaryButton()
        self._later = SecondaryButton()
        self._change_label = QLabel()
        self._change_label.setWordWrap(True)
        self._earlier.clicked.connect(lambda: self._step_change(-1))
        self._later.clicked.connect(lambda: self._step_change(1))
        nav.addWidget(self._earlier)
        nav.addWidget(self._change_label, 1)
        nav.addWidget(self._later)
        self._structure = QCheckBox()
        self._structure.toggled.connect(self._toggle_structure)
        self._inspections = [QtDocumentInspectionRunner(self, deep=True) for _ in range(2)]
        self._reports: dict[int, ShareInspection] = {}
        self._stamps: tuple[tuple[int, ...], ...] = ()
        self._inspections[0].finished.connect(lambda r: self._inspected(0, r))
        self._inspections[1].finished.connect(lambda r: self._inspected(1, r))
        self._table = QTableWidget(0, 3)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._table.verticalHeader().hide()
        self._table.hide()
        self._status = QLabel()
        self._status.setWordWrap(True)
        self._status.setObjectName("HelpText")
        layout = QVBoxLayout(self)
        toolbar = QFrame()
        toolbar.setObjectName("ToolNavigation")
        row = QHBoxLayout(toolbar)
        row.setContentsMargins(SPACING["sm"], SPACING["xs"], SPACING["sm"], SPACING["xs"])
        self._commands = GhostButton()
        self._menu = QMenu(self._commands)
        self._commands.setMenu(self._menu)
        self._menu.aboutToShow.connect(self._populate_menu)
        bind_tool_menu(self, self._commands, self._menu)
        browse = QShortcut(QKeySequence("Ctrl+O"), self)
        browse.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        browse.setAutoRepeat(False)
        browse.activated.connect(self._browse)
        row.addWidget(self._back)
        row.addWidget(self._commands)
        row.addStretch(1)
        for control in (self._prev, self._number, self._next):
            row.addWidget(control)
        layout.addWidget(toolbar)
        options = QHBoxLayout()
        for option in (self._mode, self._diff, self._structure):
            options.addWidget(option)
        options.addStretch(1)
        layout.addLayout(options)
        self._columns = QWidget()
        columns = QHBoxLayout(self._columns)
        columns.setContentsMargins(0, 0, 0, 0)
        for side in self._sides:
            columns.addWidget(side, 1)
            side.pair_selected.connect(self.accept_paths)
            side.changed.connect(self._request)
            side.ready.connect(self._summary)
        layout.addWidget(self._columns, 1)
        layout.addWidget(self._table, 1)
        layout.addWidget(self._nav)
        layout.addWidget(self._status)
        self.set_locale(locale)
        self._request()

    def _browse(self) -> None:
        if self._columns.isVisible():
            left, right = self._sides
            (right if left.path and not right.path else left).input.browse()

    def _populate_menu(self) -> None:
        menu = self._menu
        menu.clear()
        for side in self._sides:
            command = menu.addAction(
                tr("extra.open_input", self._locale) + " · " + tr(side.name, self._locale)
            )
            command.setEnabled(self._columns.isVisible())
            command.triggered.connect(side.input.browse)
        menu.addSeparator()
        for button in (self._prev, self._next, self._mode, self._diff, self._structure):
            action = menu.addAction(button.text())
            action.setEnabled(button.isEnabled() and button.isVisible())
            action.setCheckable(button.isCheckable())
            action.setChecked(button.isChecked())
            action.triggered.connect(button.click)
        menu.addSeparator()
        menu.addAction(self._back.text() + "\tEsc", self._back.click)

    def set_tool_launch_context(self, context: ToolLaunchContext | None) -> None:
        paths = context.input_files[:2] if context else ()
        if context and context.active_document:
            active = context.active_document.source_path
            paths = (active, *(p for p in paths if p != active))
        self._number.setValue(1)
        self._mode.setChecked(False)
        for i, side in enumerate(self._sides):
            side.open(paths[i] if i < len(paths) else None)

    def accept_paths(self, paths: list[Path]) -> None:
        a, b = self._sides
        if len(paths) > 1:
            a.open(paths[0])
            b.open(paths[1])
        elif paths:
            (a if a.path is None else b).open(paths[0])

    def hideEvent(self, event) -> None:  # noqa: N802
        if not event.spontaneous():
            # Clearing the first side must not start a new render of the
            # other document while both workers are being cancelled.
            for side in self._sides:
                with QSignalBlocker(side):
                    side.open(None)
            self._request()
        super().hideEvent(event)

    def _toggle_structure(self, checked: bool) -> None:
        self._table.setVisible(checked)
        self._table.clear()
        self._table.setRowCount(0)
        self._reports.clear()
        self._columns.setVisible(not checked)
        for control in (self._mode, self._diff, self._prev, self._number, self._next):
            control.setVisible(not checked)
        if checked:
            self._stamps = tuple(side.stamp for side in self._sides)
            for side, runner in zip(self._sides, self._inspections, strict=True):
                if side.path is not None:
                    runner.start(side.path)
        else:
            self._stamps = ()
            for runner in self._inspections:
                runner.cancel()
        self._summary()

    def _inspected(self, index: int, result: DocumentInspectionResult) -> None:
        if (
            self._structure.isChecked()
            and isinstance(result.inspection, ShareInspection)
            and result.pdf_path == self._sides[index].path
        ):
            self._reports[index] = replace(result.inspection, properties=())
        self._summary()

    def _structure_summary(self) -> None:
        self._table.setAccessibleName(tr("compare.structure", self._locale))
        self._table.setHorizontalHeaderLabels(
            [
                tr("compare.item", self._locale),
                *(s.path.name if s.path else "" for s in self._sides),
            ]
        )
        if len(self._reports) != 2:
            self._status.setText(tr("compare.loading", self._locale))
            return
        if not all(self._stamps) or self._stamps != tuple(
            _stamp(side.path) for side in self._sides
        ):
            self._table.setRowCount(0)
            self._status.setText(tr("compare.reload", self._locale))
            return
        a, b = self._reports[0], self._reports[1]
        if not (a.complete and b.complete):
            self._table.setRowCount(0)
            self._status.setText(tr("compare.incomplete", self._locale))
            return
        rows = [
            (tr("compare.count", self._locale), str(a.page_count), str(b.page_count)),
            (
                "Info",
                tr("share.state." + a.info_state, self._locale),
                tr("share.state." + b.info_state, self._locale),
            ),
            (
                "XMP",
                tr("share.state." + a.xmp_state, self._locale),
                tr("share.state." + b.xmp_state, self._locale),
            ),
        ]
        rows.extend(
            (tr("share.category." + key, self._locale), str(a.count(key)), str(b.count(key)))
            for key in CATEGORIES
        )
        rows.sort(key=lambda r: r[1] == r[2])
        self._table.setRowCount(len(rows))
        for row, (label, left, right) in enumerate(rows):
            for col, value in enumerate((label, left, right)):
                item = QTableWidgetItem(value)
                if left != right:
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                    if col == 0:
                        item.setText("≠  " + label)
                self._table.setItem(row, col, item)
        self._table.resizeRowsToContents()
        self._status.setText(
            tr("compare.scope", self._locale, count=sum(1 for _, x, y in rows if x != y))
        )

    def _show_difference(self, checked: bool) -> None:
        a, b = self._sides
        self._position = 0
        if checked:
            self._original = b.preview.image
            delta = _difference(a.preview.image, self._original)
            self._pixels, self._bands = _changed_bands(delta)
            b.preview.display(delta)
        else:
            a.preview.focus_area(QRect())
            b.preview.display(self._original)
            self._bands.clear()
            self._original = QImage()
        self._summary()

    def _switch(self, checked: bool) -> None:
        self._position = 0
        if checked:
            self._diff.setChecked(False)
        for side in self._sides:
            side.text_mode = checked
            side.refresh()
        self._summary()

    def _request(self) -> None:
        self._structure.setChecked(False)
        self._diff.setChecked(False)
        self._changes = None
        self._position = 0
        maximum = max(1, *(side.document.pageCount() for side in self._sides))
        self._number.blockSignals(True)
        self._number.setMaximum(maximum)
        self._number.setSuffix(f" / {maximum}")
        self._number.blockSignals(False)
        number = self._number.value()
        self._prev.setEnabled(number > 1)
        self._next.setEnabled(number < maximum)
        for side in self._sides:
            side.request_page(number - 1)
        self._summary()

    def _step_change(self, step: int) -> None:
        self._position += step
        self._summary()

    def _update_navigation(self, label: str, last: int) -> None:
        self._earlier.setEnabled(self._position > 0)
        self._later.setEnabled(self._position < last)
        self._change_label.setText(label)
        self._nav.show()

    def _pixel_navigation(self) -> None:
        rect = self._bands[self._position - 1] if self._position else QRect()
        for side in self._sides:
            side.preview.focus_area(rect)
        label = tr("compare.pixel_count", self._locale, count=self._pixels)
        if self._position:
            label += tr(
                "compare.zone",
                self._locale,
                current=self._position,
                total=len(self._bands),
                x=rect.x() + 1,
                y=rect.y() + 1,
                width=rect.width(),
                height=rect.height(),
            )
        self._update_navigation(label, len(self._bands))

    def _text_navigation(self, left: str, right: str) -> str:
        if self._changes is None:
            self._changes = text_differences(left, right)
        if not self._changes:
            return ""
        change = self._changes[self._position]
        for side, content, (start, end) in zip(
            self._sides, (left, right), (change.left, change.right), strict=True
        ):
            cursor = side.text.textCursor()
            cursor.setPosition(len(content[:start].encode("utf-16-le")) // 2)
            cursor.setPosition(
                len(content[:end].encode("utf-16-le")) // 2, QTextCursor.MoveMode.KeepAnchor
            )
            side.text.setTextCursor(cursor)
            side.text.centerCursor()
        kind = (
            "added"
            if change.left[0] == change.left[1]
            else ("removed" if change.right[0] == change.right[1] else "replaced")
        )
        label = tr(
            "compare.change",
            self._locale,
            current=self._position + 1,
            total=len(self._changes),
            kind=tr("compare." + kind, self._locale),
        )
        self._update_navigation(label, len(self._changes) - 1)
        return tr(
            "compare.lines",
            self._locale,
            a=left.count("\n", 0, change.left[0]) + 1,
            b=right.count("\n", 0, change.right[0]) + 1,
        )

    def _summary(self) -> None:
        if self._structure.isChecked():
            self._nav.hide()
            self._structure_summary()
            return
        self._structure.setEnabled(
            all(side.document.pageCount() > 0 for side in self._sides)
            and not any(runner.is_running() for runner in self._inspections)
        )
        a, b = self._sides
        self._diff.setEnabled(False)
        if a.path is None or b.path is None:
            key = "compare.intro"
        elif a.pending or b.pending or "compare.loading" in (a.problem_key, b.problem_key):
            key = "compare.loading"
        elif a.problem_key or b.problem_key:
            key = a.problem_key or b.problem_key
        else:
            self._page_summary(a, b)
            return
        self._nav.hide()
        self._status.setText(tr(key, self._locale))

    def _page_summary(self, a: _Side, b: _Side) -> None:
        page = self._number.value() - 1
        same_size = a.document.pagePointSize(page) == b.document.pagePointSize(page)
        original = self._original if self._diff.isChecked() else b.preview.image
        same = same_size and a.preview.image == original
        self._diff.setEnabled(
            not self._mode.isChecked() and not same and a.preview.image.size() == original.size()
        )
        left, right = a.text.toPlainText(), b.text.toPlainText()
        key = "compare.equal" if same else "compare.different"
        detail = "compare.same_text" if left == right else "compare.changed_text"
        if not left.strip() and not right.strip():
            detail = "compare.empty"
        message = tr(detail, self._locale)
        if self._diff.isChecked():
            key = "compare.diff_help"
            self._pixel_navigation()
        if left != right and detail != "compare.empty":
            if self._mode.isChecked():
                message += self._text_navigation(left, right)
            else:
                if self._changes is None:
                    self._changes = text_differences(left, right)
                line = left.count("\n", 0, self._changes[0].left[0]) + 1
                message += tr("compare.line", self._locale, line=line)
        if not self._diff.isChecked() and not (
            self._mode.isChecked() and detail == "compare.changed_text"
        ):
            self._nav.hide()
        self._status.setText(tr(key, self._locale) + "   ·   " + message)

    def set_locale(self, locale: Locale) -> None:
        self._locale: Locale = locale
        for button, key in (
            (self._back, "button.back"),
            (self._earlier, "compare.earlier"),
            (self._later, "compare.later"),
            (self._prev, "compare.prev"),
            (self._next, "compare.next"),
            (self._mode, "compare.text"),
            (self._diff, "compare.diff"),
            (self._structure, "compare.structure"),
        ):
            button.setText(tr(key, locale))
        self._number.setAccessibleName(tr("compare.page", locale))
        self._commands.setText(tr("extra.tool_actions", locale))
        self._commands.setToolTip(self._commands.text() + " (Alt+M)")
        self._commands.setAccessibleName(self._commands.toolTip())
        for side in self._sides:
            side.set_locale(locale)
        self._summary()
