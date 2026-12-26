"""An in-memory text draft anchored in displayed PDF points.

The editor lives on the viewer's viewport. A focus change (e.g. opening the
font chooser) never accepts the draft. Only an explicit command or a click
elsewhere on the paper does, as a single undoable change.
"""

from __future__ import annotations

import csv
from io import StringIO
from math import ceil

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, QSignalBlocker, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QContextMenuEvent,
    QFontMetricsF,
    QImage,
    QKeyEvent,
    QKeySequence,
    QMouseEvent,
    QTextBlockFormat,
    QTextCursor,
    QTextFormat,
    QTextOption,
    QTextTableCell,
    QWheelEvent,
)
from PySide6.QtWidgets import QApplication, QFrame, QTextEdit

from priveopdf.domain.edits import (
    ART_MAX_SIDE,
    MAX_REPLACEMENT,
    PAPER,
    TEXT_FONTS,
    TEXT_KINDS,
    Artwork,
    Mark,
    Point,
    check_marks,
    mark_text,
)
from priveopdf.domain.text_metrics import line_width
from priveopdf.text_layout import (
    Style,
    anchor_caret,
    mark_added_items,
    paragraph,
    restore,
    snapshot,
    table_format,
)
from priveopdf.ui.components.edit_tool import EditTool, page_font
from priveopdf.ui.components.flow_preview import FlowPreview
from priveopdf.ui.components.isolated_pdf_view import IsolatedPdfView

# Editor-only root property so adjusting width participates in Qt undo.
# The PDF and drafts keep using the block's existing pair of corner points.
_FIT_PAGE = QTextFormat.Property.UserProperty.value + 2


def _cell_text(cell: QTextTableCell) -> QTextCursor:
    cursor = cell.firstCursorPosition()
    cursor.setPosition(cell.lastPosition(), QTextCursor.MoveMode.KeepAnchor)
    return cursor


class _PageEdit(QTextEdit):
    imagePasted = Signal(object)
    cellsPasted = Signal(str)
    flow: FlowPreview | None = None

    def paintEvent(self, event):
        # Keep the real QTextEdit as a single accessible text input. For a
        # paginated block its pixels come from the PDF layout overlay.
        if not self.flow or not self.flow.parts:
            super().paintEvent(event)

    def keyPressEvent(self, event):
        # On a selection, Qt first formats it, then replaces it: make Enter one change.
        cursor = self.textCursor()
        if not (
            cursor.hasSelection()
            and event.matches(QKeySequence.StandardKey.InsertParagraphSeparator)
        ):
            super().keyPressEvent(event)
            return
        cursor.beginEditBlock()
        anchor_caret(self.document(), cursor.position())
        super().keyPressEvent(event)
        cursor.endEditBlock()

    def cursorRect(self, cursor=None):
        if self.flow and self.flow.parts and cursor is None:
            box = self.flow.caret(self.flow.page_at_cursor())
            zoom = self.flow.view.zoomFactor()
            return QRectF(box.x() * zoom, box.y() * zoom, 1, box.height() * zoom).toAlignedRect()
        return super().cursorRect(cursor) if cursor is not None else super().cursorRect()

    def inputMethodEvent(self, event):
        super().inputMethodEvent(event)
        if self.flow is not None:
            self.flow.preedit = event.preeditString()
            self.flow.changed.emit()

    def inputMethodQuery(self, query):
        if query == Qt.InputMethodQuery.ImCursorRectangle and self.flow and self.flow.parts:
            return self.cursorRect()
        return super().inputMethodQuery(query)

    def insertFromMimeData(self, source):
        # Spreadsheet apps may offer a bitmap and HTML in addition to text.
        # Keep editable values, never import HTML or follow embedded links.
        text = source.text() if source.hasText() else ""
        if "\t" in text:
            self.cellsPasted.emit(text)
        elif source.hasImage():
            self.imagePasted.emit(source.imageData())
        elif text:
            self.insertPlainText(text)

    def canInsertFromMimeData(self, source):
        return source.hasText() or source.hasImage()

    def loadResource(self, type, name):
        return None


class InlineText(QObject):
    changed = Signal()
    styleChanged = Signal(object)
    tableMenuRequested = Signal(object)

    def __init__(self, view: IsolatedPdfView, tool: EditTool) -> None:
        super().__init__(view)
        self._view, self._tool = view, tool
        # During Qt teardown the viewport outlives its native scroll area.
        self._viewport = view.viewport()
        self.index = self._page = -1
        self._original: Mark | None = None
        self._kind = "text"
        self._anchor = (0.0, 0.0)
        self._minimum = (0.0, 0.0)
        self.editor = edit = _PageEdit(view.viewport())
        self.flow = edit.flow = FlowPreview(view, edit)
        view.add_overlay(self.flow)
        tool.edited.connect(self._update_sheets)
        edit.cursorPositionChanged.connect(self._moved)
        edit.selectionChanged.connect(self.flow.changed)
        edit.document().setUseDesignMetrics(True)
        self._base = Style("Helvetica", 18, "black", False)
        self._device = QImage(1, 1, QImage.Format.Format_RGB32)
        self._laying_out = False
        edit.setAcceptRichText(False)
        edit.setFrameShape(QFrame.Shape.NoFrame)
        edit.imagePasted.connect(self.paste_image)
        edit.cellsPasted.connect(self.paste_cells)
        edit.currentCharFormatChanged.connect(self._format_changed)
        edit.hide()
        edit.setObjectName("InlineText")
        edit.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        edit.setTabChangesFocus(True)
        edit.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        edit.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        edit.document().documentLayout().setPaintDevice(self._device)
        edit.document().setDocumentMargin(0)
        edit.textChanged.connect(self._typed)
        for widget in (view, view.viewport(), edit, edit.viewport()):
            widget.installEventFilter(self)
        view.zoomFactorChanged.connect(self._layout)
        view.horizontalScrollBar().valueChanged.connect(self._scrolled)
        view.verticalScrollBar().valueChanged.connect(self._scrolled)
        tool.inline = True
        tool.cleared.connect(self.cancel)

    def active(self) -> bool:
        return self._page >= 0

    def start(self, page: int, start: Point, end: Point) -> None:
        if not self.finish() or self._tool.mode not in TEXT_KINDS:
            return
        self._kind = self._tool.mode
        self._tool.select(-1)
        dx, dy = abs(start[0] - end[0]), abs(start[1] - end[1])
        if min(dx, dy) >= 3:
            self._anchor = min(start[0], end[0]), min(start[1], end[1])
            self._minimum = dx, dy
        else:
            # Keep the insertion caret centred under the pointer.
            size = self._tool.size
            self._anchor = start[0] - 0.18 * size, start[1] - 0.86 * size
            self._minimum = 0.0, 0.0
        self._begin(page, -1, None)

    def _reopen(self, position: QPointF) -> bool:
        page = self._view.page_at(position)
        if page is None or self._tool.mode not in ("select", *TEXT_KINDS):
            return False
        index = self._tool.hit(page, self._view.to_page(page, position))
        if index < 0 or self._tool.marks[index].kind not in TEXT_KINDS:
            return False
        local = self._view.to_page(page, position)
        self.resume(index)
        if self.flow.parts:
            self.flow.select_on(page, local, word=True, extend=False)
            return True
        point = self.editor.viewport().mapFrom(self._view.viewport(), position.toPoint())
        cursor = self.editor.cursorForPosition(point)
        cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        self.editor.setTextCursor(cursor)
        return True

    def resume(self, index: int, caret: int = 0) -> None:
        """Resume editing a validated text mark without re-creating it on the page."""
        mark = self._tool.marks[index]
        tool = self._tool
        tool.deactivated()
        tool.mode = "select"
        tool.font, tool.ink, tool.size, tool.underline = (
            mark.font,
            mark.ink,
            mark.size,
            mark.underline,
        )
        tool.select(index)
        x, y, right, bottom = mark.bounds
        self._anchor, self._minimum = (x, y), (right - x, bottom - y)
        self._kind = mark.kind
        self._begin(mark.page, index, mark)
        cursor = self.editor.textCursor()
        cursor.setPosition(min(caret, self.editor.document().characterCount() - 1))
        self.editor.setTextCursor(cursor)

    def _begin(self, page: int, index: int, mark: Mark | None) -> None:
        self._page, self.index, self._original = page, index, mark
        self._tool.inline_index = index
        with QSignalBlocker(self.editor):
            self._base = self._style()
            self.editor.clear()
            if mark:
                restore(self.editor.document(), mark)
            else:
                self.editor.setCurrentCharFormat(self._base.format())
            if not mark or not mark.typeset:
                self._leading(self.editor.textCursor())
            self.editor.document().clearUndoRedoStacks()
        self.editor.ensurePolished()
        # The PDF paper (or an image underneath) supplies the background,
        # independently of the app theme. Keep native selection, IME and caret.
        for widget in (self.editor, self.editor.viewport()):
            widget.setAutoFillBackground(False)
            widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
            widget.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
            widget.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)
        self._layout()
        self.editor.show()
        self.editor.raise_()
        self.editor.setFocus()
        self._tool.changed.emit()
        self.changed.emit()

    def _style(self) -> Style:
        t = self._tool
        return Style(t.font, t.size, t.ink, t.underline)

    def _format_changed(self, fmt) -> None:
        if self.active() and not self._laying_out:
            self.styleChanged.emit(self._base.resolve(fmt))

    def _fit_page(self) -> bool:
        root = self.editor.document().rootFrame()
        return root.frameFormat().boolProperty(_FIT_PAGE) and bool(root.childFrames())

    def has_table(self) -> bool:
        return self.active() and bool(self.editor.document().rootFrame().childFrames())

    def table_overflow(self) -> bool:
        return self.flow.invalid and self.has_table()

    def _width(self) -> float:
        page = self._tool._size(self._page)
        if self._fit_page():
            return page.width() - 2 * min(36.0, page.width() / 12)
        room = page.width() - max(0.0, self._anchor[0])
        if room > page.width() / 2:
            room -= min(page.width() / 12, max(0.0, self._anchor[0]))
        width = max(self._base.size * 2, room)
        if self._minimum[0]:
            width = self._minimum[0]
        return max(2.0, min(page.width(), width))

    def _points(self, text: str, rich: bool = False) -> tuple[Point, Point]:
        page = self._tool._size(self._page)
        size = self._base.size
        if rich:
            width = self._width()
            height = max(
                self._minimum[1],
                self.editor.document().size().height() / self._view.zoomFactor() + 3,
                size * 1.4,
            )
        else:
            rows = text.split("\n")
            width = max(
                (line_width(s, self._base.font, size) for s in rows if s.strip()), default=0.0
            )
            width = max(self._minimum[0], width + 0.5 * size, 1.8 * size)
            height = max(self._minimum[1], size * (1.3 * len(rows) + 0.5))
        width = min(width, page.width())
        x = max(0.0, min(self._anchor[0], page.width() - width))
        if rich and self._fit_page():
            x = (page.width() - width) / 2
        y = max(0.0, min(self._anchor[1], page.height() - size * 1.6))
        return ((x, y), (x + width, min(y + height, page.height())))

    def blank(self) -> bool:
        return not self.has_table() and not self.editor.toPlainText().strip()

    def candidate(self) -> Mark | None:
        """The text as it stands, or None when nothing is written: it will be removed."""
        if not self.active():
            return None
        doc = self.editor.document()
        old = self._original
        if self.blank():
            return None
        if doc.characterCount() > 160001:
            raise ValueError("oversized content")
        text, rich = snapshot(doc, self._base)
        if old is not None:
            if self.index >= len(self._tool.marks) or self._tool.marks[self.index] != old:
                raise ValueError("stale annotation")
            if (
                text == old.text
                and rich == old.rich
                and not self._fit_page()
                and self._base == Style(old.font, old.size, old.ink, old.underline)
            ):
                return old
        base = self._base
        flow = bool(rich or base.font not in TEXT_FONTS or len(text) > 120)
        if not flow:
            try:
                (x, y), (r, b) = self._points(text)
                flow = r - x > self._width() + 0.01 or b - y < base.size * (
                    1.3 * (text.count("\n") + 1) + 0.49
                )
                if not flow:
                    flow = any(
                        line_width(line, base.font, base.size) + 0.48 * base.size > r - x + 0.01
                        for line in text.split("\n")
                        if line
                    )
            except ValueError:
                flow = True
        return Mark(
            self._page,
            self._kind,
            self._points(text, flow),
            base.ink,
            base.size,
            text,
            origin=old.origin if old else None,
            font=base.font,
            underline=base.underline,
            rich=rich or ("[[],[],[]]" if flow else ""),
        )

    def paste_image(self, image: object) -> None:
        if hasattr(image, "toImage"):
            image = image.toImage()
        if not isinstance(image, QImage) or image.isNull():
            self._tool.invalid.emit("edit.choose")
            return
        if self.active():
            number = self.flow.page_at_cursor() if self.flow.parts else self._page
            pos = self.editor.viewport().mapTo(
                self._viewport, self.editor.cursorRect().bottomLeft()
            )
            point = self._view.to_page(number, QPointF(pos))
        else:
            if self._view.document() is None or not self._view.document().pageCount():
                return
            number = self._view.pageNavigator().currentPage()
            rect = self._view.page_rect(number).intersected(QRectF(self._viewport.rect()))
            point = self._view.to_page(number, rect.center())
        if not self.finish():
            return
        if max(image.width(), image.height()) > ART_MAX_SIDE:
            image = image.scaled(
                ART_MAX_SIDE,
                ART_MAX_SIDE,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        image = image.convertToFormat(QImage.Format.Format_RGBA8888)
        if image.isNull():
            self._tool.invalid.emit("edit.choose")
            return
        # Clipboard bitmaps may include alignment bytes at the end of every row.
        if image.bytesPerLine() != image.width() * 4:
            image = image.copy()
        art = Artwork(image.width(), image.height(), bytes(image.constBits()))
        dim = self._tool._size(number)
        # Keep the initial footprint independent of the retained pixel density.
        scale = min(
            0.75,
            4 * 72 / max(art.width, art.height),
            dim.width() / art.width,
            dim.height() / art.height,
        )
        w, h = max(2.0, art.width * scale), max(2.0, art.height * scale)
        x = min(max(0.0, point.x()), dim.width() - w)
        y = min(max(0.0, point.y()), dim.height() - h)
        mark = Mark(number, "image", ((x, y), (x + w, y + h)), artwork=art)
        self._tool.mode = "select"
        self._tool._commit((*self._tool.marks, mark), len(self._tool.marks))
        self._view.setFocus()

    def format_paragraph(self, action: str) -> None:
        if self.active():
            paragraph(self.editor.textCursor(), action)
            self.editor.setFocus()

    def paste_cells(self, text: str) -> None:
        try:
            if not text or len(text) > MAX_REPLACEMENT or "\ufdd0" in text or "\ufdd1" in text:
                raise ValueError
            grid = []
            for row in csv.reader(StringIO(text, newline=None), delimiter="\t", strict=True):
                if not row:
                    row = [""]
                if len(grid) == 100 or len(row) > 100 or (grid and len(row) != len(grid[0])):
                    raise ValueError
                grid.append(row)
            # A nonblank prefix allows clearing cells while still rejecting controls.
            mark_text("x" + "\n".join(cell for row in grid for cell in row))
        except (csv.Error, ValueError):
            self._tool.invalid.emit("edit.table_invalid")
            return
        if not self.active():
            self._write_visible()
        if self.active():
            self._fill_cells(len(grid), len(grid[0]), grid)

    def _fill_cells(self, rows: int, columns: int, grid: list[list[str]] | None = None) -> None:
        cursor = self.editor.textCursor()
        table = cursor.currentTable()
        top = left = 0
        if table is not None:
            if cursor.hasComplexSelection():
                top, _, left, _ = cursor.selectedTableCells()
            else:
                start = table.cellAt(cursor)
                top, left = start.row(), start.column()
            width = max(table.columns(), left + columns)
            height = max(table.rows(), top + rows)
            if width > 100 or height * width > 10_000:
                self._tool.invalid.emit("edit.table_invalid")
                return
        if grid is not None:
            # Qt counts UTF-16 code units, cell boundaries and a table terminator.
            size = self.editor.document().characterCount() - 1
            size += sum(len(value.encode("utf-16-le")) // 2 for row in grid for value in row)
            if table is None:
                size += rows * columns + 1 - (cursor.selectionEnd() - cursor.selectionStart())
            else:
                size += height * width - table.rows() * table.columns()
                for row in range(top, min(top + rows, table.rows())):
                    for col in range(left, min(left + columns, table.columns())):
                        cell = table.cellAt(row, col)
                        size -= cell.lastPosition() - cell.firstPosition()
            if size > MAX_REPLACEMENT:
                self._tool.invalid.emit("edit.table_invalid")
                return
        # Group structural edits and values together for one layout and one Undo.
        cursor.beginEditBlock()
        if table is None:
            if grid is not None:
                cursor.removeSelectedText()
            table = cursor.insertTable(rows, columns, table_format())
        else:
            if top + rows > table.rows():
                table.appendRows(top + rows - table.rows())
            if left + columns > table.columns():
                table.appendColumns(left + columns - table.columns())
        base = self._base.format()
        for row in range(rows):
            for col in range(columns):
                pos = _cell_text(table.cellAt(top + row, left + col))
                # Reuse local cell formatting, never styles from the clipboard.
                fmt = base
                if pos.hasSelection():
                    fmt = pos.charFormat()
                    pos.removeSelectedText()
                pos.setBlockCharFormat(fmt)
                if grid is not None:
                    pos.insertText(grid[row][col], fmt)
        cursor.endEditBlock()
        self.editor.setTextCursor(table.cellAt(top, left).firstCursorPosition())
        self.editor.setFocus()
        self._follow()

    def table(self, action: str, rows: int = 2, columns: int = 2) -> None:
        if not self.active() and (action != "insert" or not self._write_visible()):
            return
        cursor = self.editor.textCursor()
        table = cursor.currentTable()
        if action == "insert" and table is None:
            self._fill_cells(rows, columns)
        elif action == "fit" and self.has_table() and not self._fit_page():
            root = self.editor.document().rootFrame()
            fmt = root.frameFormat()
            fmt.setProperty(_FIT_PAGE, True)
            root.setFrameFormat(fmt)
        elif table is not None:
            cell = table.cellAt(cursor)
            if action in ("select_row", "select_col"):
                if action == "select_row":
                    first = table.cellAt(cell.row(), 0)
                    last = table.cellAt(cell.row(), table.columns() - 1)
                else:
                    first = table.cellAt(0, cell.column())
                    last = table.cellAt(table.rows() - 1, cell.column())
                cursor = first.firstCursorPosition()
                cursor.setPosition(last.lastPosition(), QTextCursor.MoveMode.KeepAnchor)
                self.editor.setTextCursor(cursor)
            elif action == "add_row":
                if (table.rows() + 1) * table.columns() > 10_000:
                    self._tool.invalid.emit("edit.table_invalid")
                    return
                table.insertRows(cell.row() + 1, 1)
            elif action == "add_col":
                if table.columns() == 100 or table.rows() * (table.columns() + 1) > 10_000:
                    self._tool.invalid.emit("edit.table_invalid")
                    return
                table.insertColumns(cell.column() + 1, 1)
            elif action == "remove_row":
                table.removeRows(cell.row(), 1)
            elif action == "remove_col":
                table.removeColumns(cell.column(), 1)
            elif action == "remove_table":
                table.removeRows(0, table.rows())
        self.editor.setFocus()

    def finish(self) -> bool:
        if not self.active():
            return True
        if self.table_overflow():
            self._tool.invalid.emit("edit.table_overflow")
            self.editor.setFocus()
            return False
        problem = "edit.write_limit"
        try:
            mark = self.candidate()
            if mark is None:
                index = self.index
                self.cancel()
                if index >= 0:
                    self._tool.select(index)
                    self._tool.erase_selected()
                return True
            current = self._tool.marks
            index = len(current) if self.index < 0 else self.index
            problem = "edit.limit"
            result = check_marks((*current[:index], mark, *current[index + 1 :]))
        except ValueError:
            self._tool.invalid.emit(problem)
            self.editor.setFocus()
            return False
        self._close()
        self._tool._commit(result, index)
        self.changed.emit()
        return True

    def _close(self) -> None:
        self._page = self.index = self._tool.inline_index = -1
        self._original = None
        self.flow.set_mark(None)
        self.flow.preedit = ""
        self.editor.hide()
        with QSignalBlocker(self.editor):
            self.editor.clear()
        self._tool.changed.emit()

    def cancel(self) -> None:
        if self.active():
            self._close()
            self._update_sheets()
            self.changed.emit()

    def _leading(self, cursor: QTextCursor) -> None:
        fmt = QTextBlockFormat()
        fmt.setLineHeight(
            1.3 * self._base.size * self.editor.logicalDpiY() / 72,
            QTextBlockFormat.LineHeightTypes.FixedHeight.value,
        )
        cursor.mergeBlockFormat(fmt)

    def refresh_style(self, only: str = "") -> None:
        if not self.active():
            return
        style = self._style()
        cursor = self.editor.textCursor()
        cursor.beginEditBlock()
        if not cursor.hasSelection():
            self._base = style
            cursor.select(QTextCursor.SelectionType.Document)
            if (
                only in ("size", "")
                and cursor.blockFormat().lineHeightType()
                == QTextBlockFormat.LineHeightTypes.FixedHeight.value
            ):
                self._leading(cursor)
        if cursor.hasSelection():
            cursor.mergeCharFormat(style.format(only))
        else:
            self.editor.mergeCurrentCharFormat(style.format(only))
        cursor.endEditBlock()
        self._layout()
        self.editor.setFocus()
        self.changed.emit()

    def _typed(self) -> None:
        if not self.active() or self._laying_out:
            return
        mark_added_items(self.editor.document(), self.editor.textCursor().position())
        self._layout()
        self._follow()
        self.changed.emit()

    def _update_sheets(self) -> None:
        doc = self._view.document()
        if doc is None or not doc.pageCount():
            return
        last = doc.pageCount() - 1
        for i, mark in enumerate(self._tool.marks):
            if i == self.index:
                continue
            last = max(last, mark.page, max(self._tool.flows.get(mark, {}), default=-1))
            if type(mark.link) is int:
                last = max(last, mark.link)
        if self.active():
            last = max(last, self._page, max(self.flow.parts, default=-1))
        self._view.set_continuation_pages(last + 1 - doc.pageCount())

    def _moved(self) -> None:
        if self.active() and self.flow.parts and not self._laying_out:
            self._position_fragment()
            self._follow()
            self.flow.changed.emit()

    def _position_fragment(self) -> None:
        page = self.flow.page_at_cursor()
        box = self.flow.paper_box(page)
        pos = self._view.to_view(page, box.topLeft())
        zoom = self._view.zoomFactor()
        self.editor.setGeometry(
            round(pos.x()), round(pos.y()), ceil(box.width() * zoom), ceil(box.height() * zoom)
        )

    def _follow(self) -> None:
        # Follow new lines and horizontal input only while typing. The user
        # can still scroll away from an active draft to consult another page.
        edit = self.editor
        if self.flow.parts:
            page = self.flow.page_at_cursor()
            if page != self._view.pageNavigator().currentPage():
                self._view.pageNavigator().jump(page)
        else:
            edit.ensureCursorVisible()
        caret = edit.cursorRect().translated(
            edit.viewport().mapTo(self._viewport, QPointF()).toPoint()
        )
        for bar, delta in (
            (
                self._view.horizontalScrollBar(),
                min(0, caret.left()) + max(0, caret.right() + 1 - self._viewport.width()),
            ),
            (
                self._view.verticalScrollBar(),
                min(0, caret.top()) + max(0, caret.bottom() + 1 - self._viewport.height()),
            ),
        ):
            if delta:
                bar.setValue(bar.value() + delta)

    def _scrolled(self) -> None:
        if self.flow.parts and not self._laying_out:
            self._position_fragment()
        else:
            self._layout()

    def _layout(self) -> None:
        if self._laying_out or not self.active() or self._view.document() is None:
            return
        self._laying_out = True
        try:
            self._resize_editor()
        finally:
            self._laying_out = False

    def _resize_editor(self) -> None:
        view, edit = self._view, self.editor
        zoom = view.zoomFactor()
        doc = edit.document()
        dpm = round(72 * zoom / 0.0254)
        if self._device.dotsPerMeterX() != dpm:
            self._device.setDotsPerMeterX(dpm)
            self._device.setDotsPerMeterY(dpm)
            doc.documentLayout().setPaintDevice(self._device)
            doc.markContentsDirty(0, doc.characterCount())
        font = page_font(self._base.font)
        font.setPixelSize(max(1, round(self._base.size * zoom)))
        font.setUnderline(self._base.underline)
        if doc.defaultFont() != font:
            doc.setDefaultFont(font)
        try:
            mark = self.candidate()
        except ValueError:
            mark = None
        self.flow.set_mark(mark if mark and mark.typeset else None)
        self._update_sheets()
        if self.flow.parts:
            edit.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self._position_fragment()
            return
        if mark is not None and not mark.typeset:
            x, y, r, b = mark.bounds
            _, left, base = mark.fit_text()
            x += left
            y += base - QFontMetricsF(font, self._device).ascent() / zoom
            w = max(r - x + 2, doc.idealWidth() / zoom + 3)
            first = QTextCursor(doc)
            y -= (edit.cursorRect(first).top() + edit.verticalScrollBar().value()) / zoom
        else:
            (x, y), (r, b) = self._points("", True)
            w = r - x
            if doc.isEmpty():
                w = min(r - x, self._base.size * 1.7)
                x += self._base.size * 0.18
                y += self._base.size * 0.28
        if self._kind == "note":
            ink = QTextEdit.ExtraSelection()
            ink.cursor = edit.textCursor()
            ink.cursor.select(QTextCursor.SelectionType.Document)
            ink.format.setBackground(QColor(*PAPER))
            edit.setExtraSelections([ink])
        else:
            edit.setExtraSelections([])
        pos = view.to_view(self._page, QPointF(x, y))
        width = max(2, ceil(min(w, self._width()) * zoom))
        page = self._tool._size(self._page)
        max_h = max(2, round((page.height() - y) * zoom))
        edit.resize(width, max(1, edit.height()))
        h = min(max_h, ceil(max((b - y) * zoom, doc.size().height() + 2)))
        edit.setGeometry(round(pos.x()), round(pos.y()), width, h)
        edit.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
            if doc.size().height() > h
            else Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

    def _write_visible(self) -> bool:
        if not self._view.document() or not self._view.document().pageCount():
            return False
        page = self._view.pageNavigator().currentPage()
        visible = self._view.page_rect(page).intersected(QRectF(self._viewport.rect()))
        if not visible.isEmpty():
            margin = min(visible.width() / 9, visible.height() / 6)
            point = self._view.to_page(page, visible.topLeft() + QPointF(margin, margin))
            pos = (point.x(), point.y())
            self.start(page, pos, pos)
        return self.active()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if self.flow.parts and kind in (QEvent.Type.FocusIn, QEvent.Type.FocusOut):
            self.flow.changed.emit()
        if (
            self.active()
            and kind == QEvent.Type.ContextMenu
            and isinstance(event, QContextMenuEvent)
            and watched is self.editor.viewport()
            and not self.editor.textCursor().hasSelection()
        ):
            if event.reason() == QContextMenuEvent.Reason.Mouse:
                if self.flow.parts:
                    point = self.editor.viewport().mapTo(self._viewport, event.pos())
                    if not self.flow.select_at(QPointF(point), word=False, extend=False):
                        return False
                else:
                    cursor = self.editor.cursorForPosition(event.pos())
                    if cursor.currentTable() is None:
                        return False
                    self.editor.setTextCursor(cursor)
            if self.editor.textCursor().currentTable() is not None:
                self.tableMenuRequested.emit(event.globalPos())
                return True
        if watched is self._view:
            if (
                kind == QEvent.Type.KeyPress
                and isinstance(event, QKeyEvent)
                and event.matches(QKeySequence.StandardKey.Paste)
                and not self.active()
                and self._view.active_tool() is self._tool
            ):
                mime = QApplication.clipboard().mimeData()
                if mime and self._tool.mode in TEXT_KINDS and mime.hasText():
                    if "\t" in mime.text() or mime.hasImage() or self._write_visible():
                        self.editor.insertFromMimeData(mime)
                    return True
                if mime and mime.hasImage():
                    self.paste_image(mime.imageData())
                    return True
            if (
                not self.active()
                and self._tool.mode in TEXT_KINDS
                and kind == QEvent.Type.KeyPress
                and isinstance(event, QKeyEvent)
                and event.text()
                and event.text().isprintable()
                and event.text().strip()
                and not (
                    event.modifiers()
                    & (
                        Qt.KeyboardModifier.ControlModifier
                        | Qt.KeyboardModifier.AltModifier
                        | Qt.KeyboardModifier.MetaModifier
                    )
                )
                and self._view.active_tool() is self._tool
                and self._write_visible()
            ):
                self.editor.insertPlainText(event.text())
                return True
            return False
        if (
            self.flow.parts
            and isinstance(event, QMouseEvent)
            and watched in (self._viewport, self.editor.viewport())
        ):
            flow = self.flow
            if kind == QEvent.Type.MouseButtonRelease and flow.dragging:
                flow.dragging = False
                return True
            drag = (
                kind == QEvent.Type.MouseMove
                and flow.dragging
                and bool(event.buttons() & Qt.MouseButton.LeftButton)
            )
            if drag or (
                kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonDblClick)
                and event.button() == Qt.MouseButton.LeftButton
            ):
                point = event.position()
                if watched is not self._viewport:
                    point = self.editor.viewport().mapTo(self._viewport, point)
                if flow.select_at(
                    point,
                    word=kind == QEvent.Type.MouseButtonDblClick,
                    extend=drag or bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier),
                ):
                    flow.dragging = kind != QEvent.Type.MouseButtonDblClick
                    return True
        if watched is self._viewport:
            if kind == QEvent.Type.Resize and self.active():
                QTimer.singleShot(0, self, self._layout)
            if (
                isinstance(event, QMouseEvent)
                and kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonDblClick)
                and self._view.active_tool() is self._tool
            ):
                if not self.finish():
                    return True
                if (
                    kind == QEvent.Type.MouseButtonDblClick
                    and event.button() == Qt.MouseButton.LeftButton
                ):
                    return self._reopen(event.position())
        elif self.active() and isinstance(event, QKeyEvent):
            if kind == QEvent.Type.KeyPress and event.key() in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab):
                cursor = self.editor.textCursor()
                table = cursor.currentTable()
                if table is not None:
                    previous = event.key() == Qt.Key.Key_Backtab or bool(
                        event.modifiers() & Qt.KeyboardModifier.ShiftModifier
                    )
                    step = (
                        QTextCursor.MoveOperation.PreviousCell
                        if previous
                        else QTextCursor.MoveOperation.NextCell
                    )
                    if cursor.movePosition(step):
                        self.editor.setTextCursor(_cell_text(table.cellAt(cursor)))
                        return True
            cancel = event.key() == Qt.Key.Key_Escape
            accept = event.key() in (Qt.Key.Key_Enter, Qt.Key.Key_Return) and bool(
                event.modifiers() & Qt.KeyboardModifier.ControlModifier
            )
            if (
                kind == QEvent.Type.KeyPress
                and event.key() in (Qt.Key.Key_Enter, Qt.Key.Key_Return)
                and event.modifiers() == Qt.KeyboardModifier.NoModifier
                and not self.editor.textCursor().currentList()
            ):
                cursor = self.editor.textCursor()
                cursor.insertBlock(cursor.blockFormat(), cursor.charFormat())
                self.editor.setTextCursor(cursor)
                return True
            if cancel or accept:
                event.accept()
                if kind == QEvent.Type.KeyPress:
                    if cancel:
                        self.cancel()
                    elif not self.finish():
                        return True
                    self._view.setFocus()
                return True
        elif self.active() and isinstance(event, QWheelEvent):
            pos = self._view.viewport().mapFromGlobal(event.globalPosition())
            self._view.wheelEvent(
                QWheelEvent(
                    pos,
                    event.globalPosition(),
                    event.pixelDelta(),
                    event.angleDelta(),
                    event.buttons(),
                    event.modifiers(),
                    event.phase(),
                    event.inverted(),
                )
            )
            return True
        return False
