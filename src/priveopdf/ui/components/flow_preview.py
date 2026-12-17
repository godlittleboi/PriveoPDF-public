"""Draw a single editable Qt document on the same page fragments as the PDF writer."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QAbstractTextDocumentLayout, QColor, QPainter, QTextCursor, QTextDocument
from PySide6.QtWidgets import QTextEdit

from priveopdf.domain.edits import PAPER, Mark
from priveopdf.text_layout import flow_pages, layout_document
from priveopdf.ui.components.isolated_pdf_view import IsolatedPdfView
from priveopdf.ui.components.viewer_tools import PageOverlay


class FlowPreview(PageOverlay):
    """One cursor, selection, undo stack and clipboard for the entire text block."""

    def __init__(self, view: IsolatedPdfView, edit: QTextEdit) -> None:
        super().__init__(view)
        self.view = view
        self.edit = edit
        self.mark: Mark | None = None
        self.parts: dict[int, Mark] = {}
        self.starts: dict[int, int] = {}
        self._docs: dict[int, QTextDocument] = {}
        self.preedit = ""
        self.dragging = False
        self.invalid = False

    def set_mark(self, mark: Mark | None) -> None:
        if mark == self.mark:
            return
        self.mark = mark
        self.parts.clear()
        self.starts.clear()
        self._docs.clear()
        self.invalid = False
        if mark is not None:

            def size(page: int) -> tuple[float, float]:
                dim = self.view.sheet_size(page)
                return dim.width(), dim.height()

            try:
                pieces = flow_pages(mark, size, offsets=self.starts)
            except (ValueError, IndexError):
                self.invalid = True
                self.starts.clear()
            else:
                if pieces[-1].page > mark.page:
                    self.parts = {piece.page: piece for piece in pieces}
                else:
                    self.starts.clear()
        if not self.parts:
            self.dragging = False
        self.changed.emit()

    def _doc(self, page: int) -> QTextDocument:
        if page not in self._docs:
            if len(self._docs) >= 12:
                self._docs.pop(next(iter(self._docs)))
            self._docs[page] = layout_document(self.parts[page])
        return self._docs[page]

    def page_at_cursor(self) -> int:
        pos = self.edit.textCursor().position()
        return next(
            (page for page in reversed(self.starts) if self.starts[page] <= pos),
            next(iter(self.parts)),
        )

    def paper_box(self, page: int) -> QRectF:
        x, y, r, b = self.parts[page].bounds
        return QRectF(x, y, r - x, b - y)

    def caret(self, page: int) -> QRectF:
        doc = self._doc(page)
        position = max(
            0, min(self.edit.textCursor().position() - self.starts[page], doc.characterCount() - 1)
        )
        block = doc.findBlock(position)
        rect = doc.documentLayout().blockBoundingRect(block)
        offset = position - block.position()
        line = block.layout().lineForTextPosition(offset)
        if not line.isValid():
            return QRectF(rect.x(), rect.y(), 1, rect.height())
        x, _ = line.cursorToX(offset)
        return QRectF(rect.left() + x, rect.top() + line.y(), 1, line.height())

    def select_at(self, point: QPointF, *, word: bool, extend: bool) -> bool:
        page = self.view.page_at(point)
        if page not in self.parts:
            return False
        return self.select_on(page, self.view.to_page(page, point), word=word, extend=extend)

    def select_on(self, page: int, pos: QPointF, *, word: bool, extend: bool) -> bool:
        if page not in self.parts:
            return False
        box = self.paper_box(page)
        if not self.dragging and not box.adjusted(-3, -3, 3, 3).contains(pos):
            return False
        hit = (
            self._doc(page)
            .documentLayout()
            .hitTest(pos - box.topLeft(), Qt.HitTestAccuracy.FuzzyHit)
        )
        if hit < 0:
            return False
        cursor = self.edit.textCursor()
        offset = max(0, min(hit + self.starts[page], self.edit.document().characterCount() - 1))
        cursor.setPosition(
            offset, QTextCursor.MoveMode.KeepAnchor if extend else QTextCursor.MoveMode.MoveAnchor
        )
        if word:
            cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        self.edit.setTextCursor(cursor)
        self.edit.setFocus()
        self.changed.emit()
        return True

    def paint(self, painter: QPainter, page: int, rect: QRectF, zoom: float) -> None:
        if page not in self.parts:
            return
        painter.save()
        try:
            painter.translate(rect.topLeft())
            painter.scale(zoom, zoom)
            box = self.paper_box(page)
            if self.parts[page].kind == "note":
                painter.fillRect(box, QColor(*PAPER))
            painter.translate(box.topLeft())
            doc = self._doc(page)
            current = self.edit.hasFocus() and page == self.page_at_cursor()
            if current and self.preedit:
                # Input methods compose uncommitted characters outside the draft.
                # Show them on a disposable fragment only, never in the saved text.
                doc = layout_document(self.parts[page])
                composing = QTextCursor(doc)
                offset = self.edit.textCursor().position() - self.starts[page]
                composing.setPosition(max(0, min(offset, doc.characterCount() - 1)))
                fmt = composing.charFormat()
                fmt.setFontUnderline(True)
                composing.insertText(self.preedit, fmt)
            ctx = QAbstractTextDocumentLayout.PaintContext()
            cursor = self.edit.textCursor()
            start = max(0, cursor.selectionStart() - self.starts[page])
            end = min(cursor.selectionEnd() - self.starts[page], doc.characterCount() - 1)
            if end > start:
                sel = QAbstractTextDocumentLayout.Selection()
                local = QTextCursor(doc)
                local.setPosition(start)
                local.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
                sel.cursor = local
                fmt = sel.format
                fmt.setBackground(self.edit.palette().highlight())
                fmt.setForeground(self.edit.palette().highlightedText())
                sel.format = fmt
                ctx.selections = [sel]
            doc.documentLayout().draw(painter, ctx)
            if current and not cursor.hasSelection() and not self.preedit:
                painter.fillRect(self.caret(page), Qt.GlobalColor.black)
        finally:
            painter.restore()
