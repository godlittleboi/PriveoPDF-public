"""Add only freshly typeset selectable text under the opaque archive image."""

from __future__ import annotations

import io
from collections import Counter
from pathlib import Path
from unicodedata import normalize

import pikepdf
from PySide6.QtCore import QBuffer, QIODevice, QMarginsF, QPointF
from PySide6.QtGui import QFont, QFontMetricsF, QPageLayout, QPageSize, QPainter, QPdfWriter
from PySide6.QtPdf import QPdfDocument

from priveopdf.domain.errors import PdfModError
from priveopdf.domain.jobs import CONVERSION_MAX_TEXT_BYTES
from priveopdf.engine.pdf_photocopy import open_renderer
from priveopdf.engine.text_layout import TextRows, layout_text, page_text


class TextLayerError(PdfModError):
    user_message = "Impossible de verifier la couche de texte."
    technical_code = "conversion_text_mismatch"


def _draw(painter: QPainter, rows: TextRows) -> None:
    font = QFont()
    font.setPixelSize(24)
    painter.setFont(font)
    metrics = QFontMetricsF(font, painter.device())
    for row in rows:
        for box in row:
            width = metrics.horizontalAdvance(box.text)
            if width <= 0 or metrics.capHeight() <= 0:
                raise TextLayerError()
            painter.save()
            painter.translate(box.x, box.y + box.height)
            painter.scale(box.width / width, box.height / metrics.capHeight())
            painter.drawText(QPointF(), box.text)
            painter.restore()


def add_archive_text(pdf: pikepdf.Pdf, renderer: QPdfDocument, numbers: tuple[int, ...]) -> bool:
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    writer = QPdfWriter(buffer)
    writer.setResolution(72)
    writer.setPdfVersion(QPdfWriter.PdfVersion.PdfVersion_A1b)
    painter = QPainter()
    total = 0
    has_text = False
    try:
        for index, number in enumerate(numbers):
            size = renderer.pagePointSize(number - 1)
            dims = QPageSize(
                size, QPageSize.Unit.Point, "PDF", QPageSize.SizeMatchPolicy.ExactMatch
            )
            if not writer.setPageSize(dims) or not writer.setPageMargins(
                QMarginsF(), QPageLayout.Unit.Point
            ):
                raise TextLayerError()
            if not (writer.newPage() if index else painter.begin(writer)):
                raise TextLayerError()
            text = renderer.getAllText(number - 1).text()
            total += len(text.encode("utf-8"))
            if total > CONVERSION_MAX_TEXT_BYTES or buffer.size() > CONVERSION_MAX_TEXT_BYTES:
                raise TextLayerError()
            if text.strip():
                rows = layout_text(renderer, number - 1, text)
                if not rows:
                    raise TextLayerError()
                _draw(painter, rows)
                has_text = True
    finally:
        if painter.isActive():
            painter.end()
        buffer.close()
    if not has_text:
        return False
    if buffer.size() > CONVERSION_MAX_TEXT_BYTES:
        raise TextLayerError()
    with pikepdf.open(io.BytesIO(buffer.data().data()), attempt_recovery=False) as layer:
        if len(layer.pages) != len(numbers) or layer.check_pdf_syntax():
            raise TextLayerError()
        for page, text_page in zip(pdf.pages, layer.pages, strict=True):
            page.add_underlay(text_page, pikepdf.Rectangle(page.mediabox))
    return True


def check_archive_text(path: Path, renderer: QPdfDocument, numbers: tuple[int, ...]) -> None:
    # Compare the multiset per page, as columns may change reading order in PDFium.
    copy = open_renderer(path)
    try:
        if copy.pageCount() != len(numbers):
            raise TextLayerError()
        for index, number in enumerate(numbers):
            source = normalize("NFC", page_text(renderer.getAllText(number - 1).text()))
            exported = normalize("NFC", copy.getAllText(index).text())
            if Counter(source.split()) != Counter(exported.split()):
                raise TextLayerError()
    finally:
        copy.close()
