"""Pick an original line via the isolated reader and edit it on the page."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QFont,
    QFontMetricsF,
    QKeyEvent,
    QMouseEvent,
    QTextCursor,
    QTextLayout,
    QTextOption,
)
from PySide6.QtWidgets import QPlainTextEdit, QVBoxLayout

from priveopdf.text_layout import page_font
from priveopdf.ui.components.inline_text import InlineText
from priveopdf.ui.components.isolated_pdf_view import IsolatedPdfView
from priveopdf.ui.components.text_selection import TextLayout
from priveopdf.ui.theme.tokens import SPACING


class OriginalLine(QObject):
    """The same plain text field is used in the panel and at the selected line."""

    picked = Signal(int, str, QRectF, float, object)
    preview = Signal()
    escape = Signal()

    def __init__(
        self, view: IsolatedPdfView, inline: InlineText, layout: QVBoxLayout, field: QPlainTextEdit
    ) -> None:
        super().__init__(view)
        self.view, self.inline, self.layout, self.field = view, inline, layout, field
        self._request: int | None = None
        self._page = -1
        self._paragraph = False
        self._column = 0.0
        self._line_height = 0.0
        self._room = 0.0
        self._boxes: list[QRectF] = []
        self._wrap_mode = field.lineWrapMode()
        self._box = QRectF()
        self._click = QPointF()
        self._index = -1
        self._height = field.maximumHeight()
        self._horizontal = field.horizontalScrollBarPolicy()
        self._vertical = field.verticalScrollBarPolicy()
        self._margin = field.document().documentMargin()
        for widget in (view.viewport(), inline.editor.viewport(), field):
            widget.installEventFilter(self)
        view.document().resultReady.connect(self._result)
        view.document().pageCountChanged.connect(self.reset)
        view.zoomFactorChanged.connect(self._position)
        view.horizontalScrollBar().valueChanged.connect(self._position)
        view.verticalScrollBar().valueChanged.connect(self._position)
        field.textChanged.connect(self._position)

    def active(self) -> bool:
        return self._index >= 0

    def reset(self) -> None:
        self._boxes.clear()
        if self._request is not None:
            self.view.document().cancel_request(self._request)
            self._request = None
        if self.active():
            self._index, index = -1, self._index
            self.field.setLineWrapMode(self._wrap_mode)
            self.field.setFont(QFont())
            self.field.setMaximumHeight(self._height)
            self.field.document().setDocumentMargin(self._margin)
            self.field.setHorizontalScrollBarPolicy(self._horizontal)
            self.field.setVerticalScrollBarPolicy(self._vertical)
            self.layout.insertWidget(index, self.field)
            self.field.show()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if watched is self.field:
            if isinstance(event, QKeyEvent) and kind in (
                QEvent.Type.ShortcutOverride,
                QEvent.Type.KeyPress,
            ):
                escape = self.active() and event.key() == Qt.Key.Key_Escape
                if escape or (
                    event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
                    and event.modifiers() == Qt.KeyboardModifier.ControlModifier
                ):
                    event.accept()
                    if kind == QEvent.Type.KeyPress:
                        (self.escape if escape else self.preview).emit()
                    return True
            return False
        if kind == QEvent.Type.Resize and self.active():
            QTimer.singleShot(0, self, self._position)
        if not isinstance(event, QMouseEvent):
            return False
        if kind == QEvent.Type.MouseButtonPress and self._request is not None:
            self.reset()
        if kind != QEvent.Type.MouseButtonDblClick or event.button() != Qt.MouseButton.LeftButton:
            return False
        # A real first click can already have opened a blank addition over the line.
        if self.active() or (self.inline.active() and not self.inline.editor.document().isEmpty()):
            return False
        pos = event.position()
        if watched is self.inline.editor.viewport():
            pos = self.inline.editor.viewport().mapTo(self.view.viewport(), pos)
        page = self.view.page_at(pos)
        tool = self.view.active_tool()
        if (
            page is None
            or page >= self.view.document().pageCount()
            or (tool and tool.mode not in ("select", "text"))
        ):
            return False
        point = self.view.to_page(page, pos)
        if tool and tool.hit(page, point) >= 0:
            return False
        self.reset()
        self._click, self._page = point, page
        self._paragraph = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        self._request = self.view.document().request("text_lines", page=page)
        return True

    def _result(self, request: int, action: str, result: object) -> None:
        if self._request != request:
            return
        self._request = None
        if not self.view.isVisible() or not isinstance(result, dict) or "error" in result:
            return
        point = self._click
        if action == "text_lines":
            layout = TextLayout([tuple(r) for r in result["rects"]])
            self._boxes = [QRectF(*r) for r in result["rects"]]
            select = layout.paragraph_at if self._paragraph else layout.line_at
            span = select(point.x(), point.y())
            if span is not None:
                self._request = self.view.document().request(
                    "selection", page=self._page, points=list(span), identify_line=True
                )
        elif action == "selection":
            raw = result.get("text", "")
            text = raw.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")
            if (
                not text.strip()
                or ("\n" in text and not self._paragraph)
                or any(not line.strip() for line in text.split("\n"))
                or len(raw) >= 100_000
            ):
                return
            box = QRectF()
            for bounds in result.get("bounds", []):
                box = box.united(QRectF(*bounds))
            if not box.isEmpty() and box.adjusted(-2, -2, 2, 2).contains(point):
                self._line_height = max(r[3] for r in result["bounds"])
                width = self.view.sheet_size(self._page).width()
                right = width - min(24, box.left())
                for other in self._boxes:
                    if (
                        other.left() > box.right()
                        and other.top() < box.bottom()
                        and other.bottom() > box.top()
                    ):
                        right = min(right, other.left() - 4)
                self._column = (
                    box.width() if self._paragraph else max(box.width(), right - box.left())
                )
                bottom = self.view.sheet_size(self._page).height()
                for other in self._boxes:
                    if (
                        other.top() >= box.bottom() - 0.5
                        and other.right() > box.left()
                        and other.left() < box.left() + self._column
                    ):
                        bottom = min(bottom, other.top())
                self._room = max(0.0, bottom - box.bottom())
                self._boxes.clear()
                self.picked.emit(
                    self._page,
                    text,
                    box,
                    (point.x() - box.left()) / box.width(),
                    tuple(result.get("target", ())),
                )

    def begin(self, page: int, box: QRectF, fraction: float) -> None:
        self._page, self._box = page, box
        field = self.field
        field.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self._index = self.layout.indexOf(field)
        self.layout.removeWidget(field)
        field.setParent(self.view.viewport())
        field.document().setDocumentMargin(0)
        field.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._position()
        field.show()
        field.raise_()
        field.setFocus()
        if self._paragraph:
            field.selectAll()
            return
        cursor = field.textCursor()
        width = field.fontMetrics().horizontalAdvance(field.toPlainText())
        pos = field.cursorRect(cursor).center()
        pos.setX(field.cursorRect(cursor).left() + round(width * fraction))
        cursor = field.cursorForPosition(pos)
        cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        field.setTextCursor(cursor)

    def measurements(self) -> tuple[float, ...]:
        return (self._column, self._box.width(), self._line_height, self._room)

    def wrap(
        self, original: str, text: str, face: str, size: int, metrics: tuple[float, ...] = ()
    ) -> str | None:
        """Reflow a direct replacement at page scale. Preserve explicit paragraph breaks."""
        if not metrics and self.active():
            metrics = self.measurements()
        if not text or not metrics or (text == original and not face and not size):
            return text
        column, original_width, line_height, room = metrics
        # Calibrate Helvetica to the actual advance of the original line, independently
        # of zoom and desktop DPI. The worker still verifies the final PDF at full size.
        source = page_font("Helvetica")
        source.setPixelSize(100)
        font_metrics = QFontMetricsF(source)
        longest = max(font_metrics.horizontalAdvance(line) for line in original.split("\n"))
        if longest <= 0:
            return text
        font = page_font(face) if face else source
        font.setPixelSize(100)
        width = column * (100 / size if size else longest / original_width)
        if width < 1:
            return text
        options = QTextOption()
        options.setUseDesignMetrics(True)
        options.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        lines = []
        for paragraph in text.split("\n"):
            data = paragraph.encode("utf-16-le")
            layout = QTextLayout(paragraph, font)
            layout.setTextOption(options)
            layout.beginLayout()
            try:
                while (line := layout.createLine()).isValid():
                    line.setLineWidth(width)
                    offset = 2 * line.textStart()
                    end = offset + 2 * line.textLength()
                    piece = data[offset:end].decode("utf-16-le")
                    # The visual line break replaces a single interword space.
                    lines.append(piece.removesuffix(" ") if end < len(data) else piece)
            finally:
                layout.endLayout()
        # A PDF has fixed baselines. Keep the user's input intact when an extra
        # line could reach the next visible text or the bottom of this page.
        extra = len(lines) - 1 - original.count("\n")
        em = size or max(line_height, 100 * original_width / longest)
        if max(0, extra) * em * 1.5 + max(0, size - line_height) > room:
            return None
        return "\n".join(lines)

    def _position(self) -> None:
        if not self.active():
            return
        view, edit = self.view, self.field
        where = view.to_view(self._page, self._box.topLeft())
        zoom = view.zoomFactor()
        font = page_font("Helvetica")
        font.setPixelSize(max(12, min(96, round(zoom * self._line_height))))
        if edit.font().pixelSize() != font.pixelSize():
            edit.setFont(font)
        border = edit.frameWidth()
        x = round(where.x()) - border
        h = edit.fontMetrics().height()
        y = round(where.y() + (zoom * self._line_height - h) / 2) - border
        width = max(6 * h, round(self._column * zoom) + SPACING["md"])
        edit.resize(min(width, max(6 * h, view.viewport().width() - x)), edit.height())
        count = max(edit.blockCount(), edit.document().lineCount())
        height = h * min(6, count) + 2 * border
        edit.setVerticalScrollBarPolicy(
            self._vertical if count > 6 else Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        edit.setMaximumHeight(height)
        edit.setGeometry(x, y, edit.width(), height)
