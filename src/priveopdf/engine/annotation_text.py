"""Shape text locally with Qt and embed its printable pages as PDF forms."""

from __future__ import annotations

import io
import math
import os

import pikepdf
from PySide6.QtCore import QBuffer, QIODevice, QMarginsF, QSizeF
from PySide6.QtGui import (
    QFontDatabase,
    QGuiApplication,
    QPageLayout,
    QPageSize,
    QPainter,
    QPdfWriter,
    QTextDocument,
)

from priveopdf.domain.edits import FAMILIES, Mark
from priveopdf.domain.errors import InvalidPdfError, PdfModError
from priveopdf.text_layout import flow_pages, layout_document, shown_families
from priveopdf.utils import keep_c_numeric_locale

_APP: QGuiApplication | None = None


class FontUnavailable(PdfModError):
    user_message = "Police inaccessible."
    technical_code = "font_unavailable"


def render_form(
    pdf: pikepdf.Pdf,
    mark: Mark,
    *,
    inherit_ink: bool = False,
    document: QTextDocument | None = None,
) -> pikepdf.Object:
    """Draw exactly one fragment. Cropping a whole story leaks text into adjacent pages."""
    x, y, r, b = mark.bounds
    width, height = r - x, b - y
    doc = document if document is not None else layout_document(mark)
    # Qt replaces in silence a font that this confined worker cannot read, such
    # as one installed in the home folder only. It lists the foundry with the name
    # only when a family has several, but finds the family either way.
    known = {*FAMILIES, *QFontDatabase.families()}
    if not all(QFontDatabase.hasFamily(name) for name in shown_families(doc) - known):
        raise FontUnavailable()
    doc.setTextWidth(width)
    if doc.size().width() > width + 1 or doc.size().height() > height + 1:
        raise InvalidPdfError()
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    writer = QPdfWriter(buffer)
    writer.setResolution(72)
    sheet = QSizeF(math.ceil(width), math.ceil(height))
    if not writer.setPageSize(
        QPageSize(sheet, QPageSize.Unit.Point, "Text", QPageSize.SizeMatchPolicy.ExactMatch)
    ):
        raise InvalidPdfError()
    writer.setPageMargins(QMarginsF(), QPageLayout.Unit.Point)
    painter = QPainter(writer)
    try:
        if not painter.isActive():
            raise InvalidPdfError()
        doc.drawContents(painter)
    finally:
        painter.end()
    buffer.close()
    with pikepdf.open(io.BytesIO(buffer.data().data()), attempt_recovery=False) as generated:
        if len(generated.pages) != 1 or generated.pages[0].obj.get("/Annots"):
            raise InvalidPdfError()
        form = generated.pages[0].as_form_xobject()
        if inherit_ink:
            # Only for the single plain replacement generated here. Keep the caller's
            # native PDF fill colour (including CMYK) instead of forcing Qt's default.
            commands = pikepdf.parse_content_stream(form)
            form.write(
                pikepdf.unparse_content_stream(
                    [
                        item
                        for item in commands
                        if str(item.operator) not in {"cs", "sc", "scn", "g", "rg", "k"}
                    ]
                )
            )
        return pdf.copy_foreign(form)


def ensure_gui() -> None:
    global _APP
    if QGuiApplication.instance() is None:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        _APP = QGuiApplication([])
        keep_c_numeric_locale()


def rendered_pages(pdf: pikepdf.Pdf, mark: Mark) -> list[tuple[Mark, pikepdf.Object]]:
    ensure_gui()
    from priveopdf.engine.pdf_edits import _display_size

    size = _display_size(pdf.pages[-1])

    def page_size(number: int) -> tuple[float, float]:
        return _display_size(pdf.pages[number]) if number < len(pdf.pages) else size

    return [(piece, render_form(pdf, piece)) for piece in flow_pages(mark, page_size)]
