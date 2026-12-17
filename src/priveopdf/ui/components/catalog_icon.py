"""Original geometric tool illustrations for the dashboard, in a 32-unit square."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from priveopdf.ui.branding import current_tokens
from priveopdf.ui.theme.tokens import CATALOG_INKS

_COLORS = {
    "merge": "orange",
    "split": "orange",
    "remove": "red",
    "extract": "turquoise",
    "reorder": "violet",
    "insert": "green",
    "rotate": "turquoise",
    "scan_to_pdf": "turquoise",
    "create_from_pages": "violet",
    "compress": "green",
    "ocr_pdf": "turquoise",
    "create_pdf": "red",
    "powerpoint_to_pdf": "orange",
    "excel_to_pdf": "green",
    "html_to_pdf": "pink",
    "convert_pdf": "red",
    "edit_pdf": "violet",
    "pdf_forms": "violet",
    "unlock_pdf": "orange",
    "protect": "green",
    "sign_pdf": "violet",
    "redact_pdf": "red",
    "watermark": "turquoise",
    "compare_pdf": "pink",
    "share_check": "green",
}


class CatalogIcon(QWidget):
    """A decorative companion to an accessible action or input."""

    def __init__(self, key: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._key = key
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, event) -> None:  # noqa: ANN001, N802
        with QPainter(self) as painter:
            side = min(self.width(), self.height())
            painter.translate((self.width() - side) / 2, (self.height() - side) / 2)
            painter.scale(side / 32, side / 32)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            _paint(painter, self._key)


def _paint(p: QPainter, key: str) -> None:
    tokens = current_tokens()
    white = QColor(Qt.GlobalColor.white)
    ink = QColor(CATALOG_INKS[_COLORS.get(key, "blue")])
    if tokens.brightness == "dark":
        ink = ink.lighter(112)
    pale = QColor(white)
    pale.setAlpha(148)
    shadow = ink.darker(145)

    def stroke(*xy: float, width: float = 2.3, color: QColor = white) -> None:
        pen = QPen(color, width)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in zip(xy[::2], xy[1::2], strict=True)]))

    def box(x: float, y: float, w: float, h: float, fill: QColor = ink, r: float = 2) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(fill)
        p.drawRoundedRect(QRectF(x, y, w, h), r, r)

    def page(x: int = 5, y: int = 2, w: int = 22, h: int = 28, fill: QColor = ink) -> None:
        right, bottom = x + w, y + h
        fold = min(7, w // 3)
        tip = right - fold
        sheet = QPainterPath(QPointF(x + 2, y))
        sheet.lineTo(tip, y)
        sheet.lineTo(right, y + fold)
        sheet.lineTo(right, bottom - 2)
        sheet.quadTo(right, bottom, right - 2, bottom)
        sheet.lineTo(x + 2, bottom)
        sheet.quadTo(x, bottom, x, bottom - 2)
        sheet.lineTo(x, y + 2)
        sheet.quadTo(x, y, x + 2, y)
        p.fillPath(sheet, fill)
        corner = QPainterPath(QPointF(tip, y))
        corner.lineTo(right, y + fold)
        corner.lineTo(tip + 2, y + fold)
        corner.quadTo(tip, y + fold, tip, y + fold - 2)
        p.fillPath(corner, pale)

    if key == "search":
        stroke(20, 20, 28, 28, width=3, color=QColor(tokens.color_text_secondary))
        p.drawEllipse(QRectF(4, 4, 18, 18))
    elif key == "open":
        stroke(7, 12, 7, 3, 19, 3, 26, 10, 26, 29, 7, 29, 7, 24)
        stroke(18, 4, 18, 11, 25, 11)
        stroke(2, 18, 17, 18)
        stroke(12, 13, 17, 18, 12, 23)
    elif key == "merge":
        page(2, 2, 18, 23, shadow)
        page(11, 7, 19, 23)
        stroke(5, 9, 5, 16, 19, 16, 19, 24)
        stroke(15, 20, 19, 24, 23, 20)
    elif key == "split":
        page(3, 2, 26, 28)
        for y in (4, 10, 16, 22, 28):
            stroke(16, y - 1, 16, y + 1, width=1.7)
        for d in (1, -1):
            stroke(16 + 4 * d, 16, 16 + 10 * d, 16)
            stroke(16 + 7 * d, 13, 16 + 10 * d, 16, 16 + 7 * d, 19)
    elif key == "extract":
        page(3, 7, 18, 23, shadow)
        page(11, 2, 18, 23)
        stroke(15, 17, 23, 9, 23, 15)
        stroke(17, 9, 23, 9)
    elif key == "reorder":
        for x, y in ((3, 3), (17, 3), (3, 17)):
            box(x, y, 12, 12, shadow if x == y else ink)
        stroke(28, 18, 28, 26, 18, 26, 22, 22, color=ink)
        stroke(18, 26, 22, 30, color=ink)
    elif key == "insert":
        page(1, 3, 14, 18, ink.lighter(137))
        page(17, 3, 14, 18)
        stroke(16, 30, 16, 23, color=ink)
        stroke(11, 27, 16, 22, 21, 27, color=ink)
    elif key == "scan_to_pdf":
        page(7, 2, 18, 21)
        stroke(11, 10, 17, 10, width=1.7)
        stroke(11, 14, 21, 14, width=1.7)
        box(1, 18, 30, 11, shadow)
        stroke(6, 22, 26, 22)
        stroke(23, 26, 26, 26, color=pale, width=1.6)
    elif key == "create_from_pages":
        for i in range(3):
            page(2 + i * 6, 2 + i * 4, 16, 20, ink.darker(172 - 36 * i))
        stroke(18, 21, 26, 21)
        stroke(22, 17, 22, 25)
    elif key in {"protect", "unlock_pdf"}:
        shift = 0 if key == "protect" else 6
        shackle = ink.lighter(137) if tokens.brightness == "dark" else shadow
        stroke(9 + shift, 16, 9 + shift, 10, width=3.5, color=shackle)
        p.drawArc(QRectF(9 + shift, 3, 14, 14), 0, 180 * 16)
        if not shift:
            stroke(23, 10, 23, 16, width=3.5, color=shackle)
        box(4, 13, 24, 17, ink, 3)
        box(13.5, 17, 5, 5, white, 2.5)
        stroke(16, 21, 16, 25)
    elif key == "compare_pdf":
        page(1, 5, 13, 22)
        page(18, 5, 13, 22, shadow)
        for y in (14, 19):
            stroke(4, y, 10, y, width=1.8)
            stroke(21, y, 27 if y == 14 else 24, y, width=1.8)
        stroke(16, 2, 16, 30, width=1.5, color=ink)
    else:
        page()
        match key:
            case "view":
                eye = QPainterPath(QPointF(7, 17))
                eye.quadTo(16, 5, 25, 17)
                eye.quadTo(16, 29, 7, 17)
                p.fillPath(eye, white)
                box(12.5, 13.5, 7, 7, shadow, 3.5)
            case "remove":
                stroke(11, 12, 21, 22, width=3)
                stroke(21, 12, 11, 22, width=3)
            case "blank_page":
                stroke(10, 17, 22, 17)
                stroke(16, 11, 16, 23)
            case "rotate":
                stroke(16, 13, 21.5, 13, 21.5, 8)
                p.drawArc(QRectF(9, 11, 14, 14), 45 * 16, 305 * 16)
            case "compress":
                stroke(11, 8, 16, 13, 21, 8)
                stroke(11, 25, 16, 20, 21, 25)
                stroke(10, 16.5, 22, 16.5)
            case "ocr_pdf":
                for x, dx in ((8, 3), (24, -3)):
                    for y, dy in ((10, 3), (25, -3)):
                        stroke(x, y + dy, x, y, x + dx, y, width=1.6)
                stroke(12, 22, 16, 13, 20, 22, width=1.8)
                stroke(14, 19, 18, 19, width=1.8)
            case "create_pdf":
                box(2, 12, 23, 16, shadow)
                box(5, 15, 4, 4, white)
                stroke(5, 24, 10, 20, 13, 23, 18, 17, 22, 22, width=2)
            case "word_to_pdf":
                stroke(9, 12, 12, 23, 16, 15, 20, 23, 23, 12, width=2.6)
            case "excel_to_pdf":
                stroke(11, 12, 21, 23, width=3)
                stroke(21, 12, 11, 23, width=3)
            case "powerpoint_to_pdf":
                stroke(13, 24, 13, 11, 17, 11, width=2.9)
                p.drawArc(QRectF(13, 11, 8, 8), 90 * 16, -180 * 16)
                stroke(17, 19, 13, 19, width=2.9)
            case "html_to_pdf":
                stroke(12, 13, 8, 17, 12, 21, width=2)
                stroke(20, 13, 24, 17, 20, 21, width=2)
                stroke(18, 11, 14, 23, width=2)
            case "convert_pdf":
                stroke(10, 14, 22, 14, 18, 10)
                stroke(22, 20, 10, 20, 14, 24)
            case "edit_pdf":
                stroke(10, 11, 16, 11)
                stroke(10, 16, 19, 16)
                stroke(10, 21, 13, 21)
                stroke(17, 26, 29, 14, width=5, color=shadow)
                stroke(17, 26, 29, 14, width=2)
            case "pdf_forms":
                for y in (12, 21):
                    box(9, y, 5, 5, white, 1)
                    stroke(17, y + 2, 23, y + 2, width=2)
                stroke(10, 14, 11, 15, 14, 12, width=1.3, color=shadow)
            case "sign_pdf":
                curve = QPainterPath(QPointF(8, 22))
                curve.cubicTo(12, 20, 18, 6, 14, 11)
                curve.cubicTo(8, 17, 11, 25, 16, 18)
                curve.cubicTo(21, 11, 15, 25, 24, 17)
                stroke(10, 25, 22, 25, width=1.8)
                p.drawPath(curve)
            case "redact_pdf":
                stroke(10, 10, 16, 10, width=1.8)
                stroke(10, 23, 22, 23, width=1.8)
                box(2, 14, 28, 6, QColor(Qt.GlobalColor.black), 1)
            case "watermark":
                box(12, 10, 8, 8, white, 4)
                stroke(16, 17, 16, 20, width=4)
                box(9, 19, 14, 3, white, 1)
                stroke(9, 25, 23, 25, width=1.7, color=pale)
            case "share_check":
                badge = QPainterPath(QPointF(11, 13))
                badge.lineTo(21, 10)
                badge.lineTo(31, 13)
                badge.quadTo(31, 26, 21, 31)
                badge.quadTo(11, 26, 11, 13)
                p.fillPath(badge, shadow)
                stroke(16, 20, 20, 24, 26, 17)
