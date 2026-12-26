"""Interactive PDF marks. History is scoped to one loaded source, in memory."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

from PySide6.QtCore import QPointF, QRectF, QSizeF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFontMetricsF,
    QImage,
    QMouseEvent,
    QPainter,
    QPen,
    QPolygonF,
)

from priveopdf.domain.edits import (
    ART_MAX_BYTES,
    FREEHAND,
    IMAGE_KINDS,
    INKS,
    MAX_STROKE,
    PAPER,
    REMOVE_ONLY,
    TEXT_KINDS,
    Artwork,
    Mark,
    Point,
    check_marks,
    mark_text,
    rich_parts,
)
from priveopdf.domain.text_metrics import line_width
from priveopdf.text_layout import flow_pages, layout_document, page_font
from priveopdf.ui.components.cards import _current_tokens
from priveopdf.ui.components.viewer_tools import PageOverlay, ViewerTool

type State = tuple[tuple[Mark, ...], int]


def _rect(mark: Mark) -> QRectF:
    x, y, r, b = mark.bounds
    return QRectF(x, y, r - x, b - y)


def _misfit(mark: Mark) -> str:
    table = mark.rich and rich_parts(mark.rich, mark.text)[2]
    return "edit.table_overflow" if table else "edit.too_small"


class EditTool(ViewerTool):
    cleared = Signal()
    edited = Signal()
    picked = Signal()
    write_requested = Signal(int, object, object)
    invalid = Signal(str)

    def __init__(self, page_size: Callable[[int], QSizeF]) -> None:
        super().__init__()
        self._size = page_size
        self.mode = "text"
        self.inline = False
        self.inline_index = -1
        self.artwork: Artwork | None = None
        self.ink = "blue"
        self.size = 18
        self.font = "Helvetica"
        self.underline = False
        self.text = ""
        self.link: str | int | None = None
        self.marks: tuple[Mark, ...] = ()
        self.flows: dict[Mark, dict[int, Mark]] = {}
        self.index = -1
        self.probe: Mark | None = None
        self.undo_stack: list[State] = []
        self.redo_stack: list[State] = []
        self._start: tuple[int, Point] | None = None
        self._stroke: list[Point] = []
        self._resize = False
        self.preview: Mark | None = None

    def clear(self) -> None:
        self.cleared.emit()
        self.deactivated()
        self.artwork = None
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.font = "Helvetica"
        self.underline = False
        self.text = ""
        self.link = None
        self._restore(((), -1))

    def deactivated(self) -> None:
        self._stroke.clear()
        self._start = None
        self.preview = None
        self.changed.emit()

    def select(self, index: int) -> None:
        self.probe = None
        self.index = index if 0 <= index < len(self.marks) else -1
        self.picked.emit()
        self.changed.emit()

    def selected(self) -> Mark | None:
        return self.marks[self.index] if self.index >= 0 else self.probe

    def selected_table(self) -> bool:
        mark = self.selected()
        return bool(
            self.index >= 0
            and mark
            and not mark.removed
            and mark.rich
            and rich_parts(mark.rich, mark.text)[2]
        )

    def layout_problem(self) -> str:
        """Message key of the first text that cannot be laid out in the copy, or ""."""
        # The live draft replaces its stored version until editing ends.
        for i, mark in enumerate(self.marks):
            if i != self.inline_index and mark in self.flows and not self.flows[mark]:
                return _misfit(mark)
        return ""

    def _flow(self, mark: Mark) -> dict[int, Mark]:
        def size(number: int) -> tuple[float, float]:
            dim = self._size(number)
            if dim.isEmpty():
                dim = self._size(mark.page)
            return dim.width(), dim.height()

        try:
            return {piece.page: piece for piece in flow_pages(mark, size)}
        except (IndexError, ValueError):
            # Retain a selectable block for correction, without an exportable layout.
            self.invalid.emit(_misfit(mark))
            return {}

    def _restore(self, state: State) -> None:
        self.marks, index = state
        self.flows = {
            m: self.flows.get(m) or self._flow(m) for m in self.marks if m.typeset and not m.removed
        }
        self.select(index)
        self.edited.emit()

    def undo(self) -> None:
        if self.undo_stack:
            self.deactivated()
            self.redo_stack.append((self.marks, self.index))
            self._restore(self.undo_stack.pop())

    def redo(self) -> None:
        if self.redo_stack:
            self.deactivated()
            self.undo_stack.append((self.marks, self.index))
            self._restore(self.redo_stack.pop())

    def _commit(self, marks: tuple[Mark, ...], index: int) -> None:
        if self.marks == marks:
            return
        try:
            if marks:
                check_marks(marks)
        except ValueError:
            self.invalid.emit("edit.limit")
            return
        self.undo_stack.append((self.marks, self.index))
        del self.undo_stack[:-64]
        self.redo_stack.clear()
        if any(m.artwork for m in marks):
            # Moves share pixels. Bound retained image data even after repeated
            # insert/delete cycles, without charging for each move of a picture.
            seen = {id(m.artwork.rgba) for m in marks if m.artwork}
            budget = ART_MAX_BYTES
            for i in range(len(self.undo_stack) - 1, -1, -1):
                for old in self.undo_stack[i][0]:
                    if old.artwork and id(old.artwork.rgba) not in seen:
                        seen.add(id(old.artwork.rgba))
                        budget -= len(old.artwork.rgba)
                if budget < 0:
                    del self.undo_stack[: i + 1]
                    break
        self._restore((marks, index))

    def import_mark(self, mark: Mark) -> None:
        if mark.origin is None:
            raise ValueError("missing original annotation")
        self.deactivated()
        self.mode = "select"
        for index, current in enumerate(self.marks):
            if current.page == mark.page and current.origin == mark.origin:
                self.select(index)
                return
        if mark.kind in REMOVE_ONLY:
            # Show the real appearance until the user explicitly removes it.
            self.probe = mark
            self.index = -1
            self.picked.emit()
            self.changed.emit()
            return
        self._commit((*self.marks, mark), len(self.marks))

    def erase_selected(self) -> None:
        mark = self.selected()
        if mark is None or mark.removed:
            return
        if mark.origin is None:
            self.remove()
            return
        self.deactivated()
        removal = replace(mark, removed=True)
        if self.probe is not None:
            self._commit((*self.marks, removal), len(self.marks))
        else:
            self.change(removal)

    def remove(self) -> None:
        i = self.index
        if i >= 0:
            self._commit(self.marks[:i] + self.marks[i + 1 :], -1)

    def change(self, mark: Mark) -> None:
        i = self.index
        if i >= 0:
            self._commit((*self.marks[:i], mark, *self.marks[i + 1 :]), i)

    def shift(self, dx: float, dy: float) -> None:
        mark = self.selected()
        if mark and not mark.removed and not self.probe:
            dim = self._size(mark.page)
            self.change(mark.move(dx, dy, dim.width(), dim.height()))

    def _resize_mark(self, mark: Mark, dx: float, dy: float) -> Mark:
        dim = self._size(mark.page)
        x, y, r, b = mark.bounds
        sx = max(2, min(dim.width() - x, r - x + dx)) / (r - x) if r > x else 1.0
        sy = max(2, min(dim.height() - y, b - y + dy)) / (b - y) if b > y else 1.0
        return replace(
            mark, points=tuple((x + (u - x) * sx, y + (v - y) * sy) for u, v in mark.points)
        )

    def resize_selected(self, dx: float, dy: float) -> None:
        mark = self.selected()
        if mark and not mark.removed and not self.probe:
            try:
                self.change(self._resize_mark(mark, dx, dy))
            except ValueError:
                self.invalid.emit("edit.drag")

    def place(self, page: int) -> None:
        if self.mode in ("select", *FREEHAND):
            return
        if self.mode in IMAGE_KINDS and self.artwork is None:
            self.invalid.emit("edit.choose")
            return
        dim = self._size(page)
        cx, cy = dim.width() / 2, dim.height() / 2
        w, h = min(90.0, cx * 0.75), min(33.0, cy * 0.75)
        if self.inline and self.mode in TEXT_KINDS:
            self.write_requested.emit(page, (cx - w, cy), (cx - w, cy))
            return
        if self.mode == "highlight":
            h = min(9.0, h)
        elif self.mode in TEXT_KINDS:
            h = min(self.size * (1 + 0.65 * min(12, self.text.count("\n"))), cy)
            try:
                width = max(
                    line_width(line, self.font, self.size)
                    for line in mark_text(self.text).split("\n")
                    if line
                )
                w = min(cx, max(w, (width + self.size) / 2))
            except ValueError:
                self.invalid.emit("edit.text_needed")
                return
        try:
            mark = self._make(page, (cx - w, cy - h), (cx + w, cy + h))
        except ValueError:
            self.invalid.emit("edit.text_needed" if self.mode in TEXT_KINDS else "edit.drag")
            return
        self._commit((*self.marks, mark), len(self.marks))

    def write_at(self, page: int, start: Point, end: Point) -> None:
        if self.mode not in TEXT_KINDS:
            return
        try:
            mark = self._make(page, start, end)
        except ValueError:
            self.invalid.emit("edit.write_limit")
            return
        self._commit((*self.marks, mark), len(self.marks))

    def _make(self, page: int, start: Point, end: Point) -> Mark:
        kind = self.mode
        text = mark_text(self.text) if kind in TEXT_KINDS else ""
        pairs = (start, end)
        if kind in FREEHAND:
            pairs = (*self._stroke, end)
        elif kind in TEXT_KINDS and (abs(start[0] - end[0]) < 3 or abs(start[1] - end[1]) < 3):
            dim = self._size(page)
            lines = text.split("\n")
            w = min(
                dim.width(), max(line_width(s, self.font, self.size) for s in lines) + self.size
            )
            h = min(dim.height(), self.size * (2 + 1.3 * (len(lines) - 1)))
            x = min(start[0], dim.width() - w)
            y = min(start[1], dim.height() - h)
            pairs = ((x, y), (x + w, y + h))
        return Mark(
            page,
            kind,
            pairs,
            self.ink,
            self.size,
            text,
            self.artwork if kind in IMAGE_KINDS else None,
            font=self.font if kind in TEXT_KINDS else "Helvetica-Bold",
            underline=self.underline and kind in TEXT_KINDS,
            link=self.link if kind == "link" else None,
        )

    def _drag(self, point: QPointF, *, finish: bool = False) -> Mark | None:
        if self._start is None:
            return None
        page, start = self._start
        end = (max(0.0, round(point.x(), 3)), max(0.0, round(point.y(), 3)))
        dx, dy = end[0] - start[0], end[1] - start[1]
        dim = self._size(page)
        try:
            if self.mode == "select":
                mark = self.selected()
                if mark is None or mark.removed or self.probe is not None:
                    return None
                if self._resize:
                    return self._resize_mark(mark, dx, dy)
                return mark.move(dx, dy, dim.width(), dim.height())
            if self.mode in FREEHAND and not finish:
                if len(self._stroke) >= MAX_STROKE - 1:
                    self._stroke = self._stroke[::2]
                if (point - QPointF(*self._stroke[-1])).manhattanLength() >= 1:
                    self._stroke.append(end)
            return self._make(page, start, end)
        except ValueError:
            if finish:
                self.invalid.emit("edit.text_needed" if self.mode in TEXT_KINDS else "edit.drag")
            return None

    def hit(self, page: int, point: QPointF) -> int:
        for i in reversed(range(len(self.marks))):
            mark = self.marks[i]
            if mark.typeset:
                mark = self.flows.get(mark, {}).get(page, mark)
            if (
                mark.page == page
                and not mark.removed
                and _rect(mark).adjusted(-4, -4, 4, 4).contains(point)
            ):
                return i
        return -1

    def press(self, page: int | None, point: QPointF, event: QMouseEvent) -> bool:
        if page is None or event.button() != Qt.MouseButton.LeftButton:
            return False
        if self.mode in IMAGE_KINDS and self.artwork is None:
            self.invalid.emit("edit.choose")
            return True
        if self.mode == "link" and self.link is None:
            self.invalid.emit("edit.link_invalid")
            return True
        if self.inline and self.mode in TEXT_KINDS:
            hit = self.hit(page, point)
            if hit >= 0 and self.marks[hit].kind in TEXT_KINDS:
                self.mode = "select"
                self.select(hit)
        if self.mode == "select":
            selected = self.selected()
            self._resize = bool(
                selected
                and not selected.removed
                and self.probe is None
                and page == selected.page
                and (point - _rect(selected).bottomRight()).manhattanLength() < 10
            )
            if not self._resize:
                hit = self.hit(page, point)
                # A blank click after editing starts the next text block.
                if (
                    self.inline
                    and hit < 0
                    and selected is not None
                    and not selected.removed
                    and selected.kind in TEXT_KINDS
                ):
                    self.mode = "text"
                self.select(hit)
                if hit >= 0 and self.marks[hit].page != page:
                    # This fragment is part of the original block, never an independent drag.
                    return True
                if hit < 0 and self.mode == "select":
                    return True
        start = (max(0.0, round(point.x(), 3)), max(0.0, round(point.y(), 3)))
        self._start = page, start
        self._stroke = [start]
        self.changed.emit()
        return True

    def move(self, page: int | None, point: QPointF, event: QMouseEvent) -> bool:
        if self._start is None:
            return False
        if self.inline and self.mode in TEXT_KINDS:
            return True
        self.preview = self._drag(point)
        self.changed.emit()
        return True

    def release(self, page: int | None, point: QPointF, event: QMouseEvent) -> bool:
        if self._start is None:
            return False
        if self.mode in TEXT_KINDS and (self.inline or not self.text.strip()):
            number, start = self._start
            end = (max(0.0, point.x()), max(0.0, point.y()))
            self.deactivated()
            self.write_requested.emit(number, start, end)
            return True
        mark = self._drag(point, finish=True)
        self.deactivated()
        if mark is not None:
            if self.mode == "select":
                self.change(mark)
            else:
                self._commit((*self.marks, mark), len(self.marks))
        return True

    def logo(self, mark: Mark, page: int) -> Mark | None:
        a, b = self._size(mark.page), self._size(page)
        try:
            return mark.on_page(page, (a.width(), a.height()), (b.width(), b.height()))
        except ValueError:
            return None

    def cursor(self, page: int | None, point: QPointF) -> Qt.CursorShape | None:
        if page is None:
            return None
        if self.inline and (self.mode in TEXT_KINDS or self.mode == "select"):
            hit = self.hit(page, point)
            if hit >= 0 and self.marks[hit].kind in TEXT_KINDS:
                return Qt.CursorShape.SizeAllCursor
            current = self.selected()
            if self.mode in TEXT_KINDS or (current and current.kind in TEXT_KINDS and hit < 0):
                return Qt.CursorShape.IBeamCursor
        return Qt.CursorShape.SizeAllCursor if self.mode == "select" else Qt.CursorShape.CrossCursor


class EditOverlay(PageOverlay):
    def __init__(self, tool: EditTool) -> None:
        super().__init__()
        self._tool = tool
        tool.changed.connect(self.changed)

    def paint(self, painter: QPainter, page: int, rect: QRectF, zoom: float) -> None:
        painter.save()
        painter.translate(rect.topLeft())
        painter.scale(zoom, zoom)
        tool = self._tool
        if tool.probe is not None and tool.probe.page == page:
            painter.setPen(
                QPen(QColor(_current_tokens().color_focus_primary), 2 / zoom, Qt.PenStyle.DashLine)
            )
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(_rect(tool.probe))
        for i, mark in enumerate(tool.marks):
            if mark.removed or i == tool.inline_index:
                continue
            if mark.typeset:
                part = tool.flows.get(mark, {}).get(page)
                if part is not None and page != mark.page:
                    self._paint(painter, part)
                    continue
                if part is not None:
                    mark = part
            if mark.page != page:
                if mark.kind == "logo":
                    repeated = tool.logo(mark, page)
                    if repeated is not None:
                        self._paint(painter, repeated)
                continue
            selected = tool.mode == "select" and i == tool.index
            draw = tool.preview if selected and tool.preview else mark
            self._paint(painter, draw)
            if selected:
                color = QColor(_current_tokens().color_focus_primary)
                painter.setPen(QPen(color, 1 / zoom, Qt.PenStyle.DashLine))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRect(_rect(draw).adjusted(-1, -1, 1, 1))
                painter.setBrush(color)
                painter.drawEllipse(_rect(draw).bottomRight(), 4 / zoom, 4 / zoom)
        if tool.mode != "select" and tool.preview and tool.preview.page == page:
            self._paint(painter, tool.preview)
        painter.restore()

    @staticmethod
    def _paint(p: QPainter, mark: Mark) -> None:
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = QColor(*INKS[mark.ink])
        pen = QPen(color, mark.size)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        box = _rect(mark)
        if mark.kind == "link":
            # A guide for the editor only. The saved link has a transparent border.
            guide = QColor(*INKS["blue"])
            p.setPen(QPen(guide, 1, Qt.PenStyle.DashLine))
            guide.setAlphaF(0.12)
            p.setBrush(guide)
            p.drawRect(box)
        elif mark.typeset:
            if mark.kind == "note":
                p.fillRect(box, QColor(*PAPER))
            if mark.kind == "stamp":
                p.setPen(QPen(color, 1))
                p.drawRect(box)
            p.translate(box.topLeft())
            doc = layout_document(mark)
            doc.drawContents(p, QRectF(0, 0, box.width(), box.height()))
        elif mark.kind in TEXT_KINDS:
            size = mark.fit_text()[0]
            if mark.kind == "note":
                p.fillRect(box, QColor(*PAPER))
            if mark.kind == "stamp":
                p.setPen(QPen(color, min(2.0, size / 8)))
                p.drawRect(box)
            p.setPen(QPen(color, size * 0.055))
            font = page_font(mark.font)
            font.setPixelSize(100)
            p.setFont(font)
            metrics = QFontMetricsF(font)
            p.setClipRect(box, Qt.ClipOperation.IntersectClip)
            for line, left, base, width in mark.text_rows():
                p.save()
                p.translate(box.left() + left, box.top() + base)
                if mark.underline:
                    y = 0.12 * size
                    p.drawLine(QPointF(0, y), QPointF(width, y))
                p.scale(width / max(1.0, metrics.horizontalAdvance(line)), size / 100)
                p.drawText(QPointF(), line)
                p.restore()
        elif mark.artwork:
            a = mark.artwork
            qimage = QImage(a.rgba, a.width, a.height, a.width * 4, QImage.Format.Format_RGBA8888)
            target = QRectF(*mark.artwork_box())
            # Bilinear drawing skips fine lines on large reductions. Average
            # over the source pixels first, using the actual display density.
            size = p.deviceTransform().mapRect(target).size().toSize()
            if size.width() * 2 < a.width and size.height() * 2 < a.height:
                qimage = qimage.scaled(
                    max(1, size.width()),
                    max(1, size.height()),
                    Qt.AspectRatioMode.IgnoreAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            if mark.kind == "logo":
                p.setOpacity(0.35)
            p.drawImage(target, qimage)
        elif mark.kind == "cover":
            p.fillRect(box, Qt.GlobalColor.white)
        elif mark.kind == "highlight":
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Multiply)
            color.setAlphaF(0.42)
            p.fillRect(box, color)
        elif mark.kind == "box":
            p.drawRect(box)
        elif mark.kind == "oval":
            p.drawEllipse(box)
        else:
            p.drawPolyline(QPolygonF([QPointF(*pair) for pair in mark.path()]))
        p.restore()
