"""Local text layout shared by the on-page editor and the isolated PDF writer.

Only insertText is used. Imported text is never interpreted as HTML, resource
names or PDF syntax. Positions are in Qt's native UTF-16 units per paragraph.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, replace

from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QImage,
    QTextBlockFormat,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
    QTextFormat,
    QTextLength,
    QTextListFormat,
    QTextTableFormat,
)

from priveopdf.domain.edits import INKS, Mark, TextSpan, face_parts, rich_parts, text_face

ALIASES = {
    "Helvetica": "Liberation Sans",
    "Times": "Liberation Serif",
    "Courier": "Liberation Mono",
}
ALIGN = {
    "left": Qt.AlignmentFlag.AlignLeft,
    "right": Qt.AlignmentFlag.AlignRight,
    "center": Qt.AlignmentFlag.AlignHCenter,
    "justify": Qt.AlignmentFlag.AlignJustify,
}
_FAMILY = QTextFormat.Property.UserProperty.value + 1
_NO_MARKER = QTextListFormat.Style.ListStyleUndefined


def page_font(face: str) -> QFont:
    name, bold, italic = face_parts(face)
    font = QFont(ALIASES.get(name, name))
    font.setBold(bold)
    font.setItalic(italic)
    font.setKerning(name not in ALIASES)
    return font


@dataclass(frozen=True)
class Style:
    font: str
    size: int
    ink: str
    underline: bool

    def format(self, only: str = "") -> QTextCharFormat:
        name, bold, italic = face_parts(self.font)
        fmt = QTextCharFormat()
        if only in ("", "family"):
            fmt.setProperty(_FAMILY, name)
            fmt.setFontFamilies([ALIASES.get(name, name)])
        if only in ("", "size"):
            fmt.setFontPointSize(self.size)
        if only in ("", "bold"):
            fmt.setFontWeight(QFont.Weight.Bold if bold else QFont.Weight.Normal)
        if only in ("", "italic"):
            fmt.setFontItalic(italic)
        if only in ("", "underline"):
            fmt.setFontUnderline(self.underline)
        if only in ("", "ink"):
            fmt.setForeground(QColor(*INKS[self.ink]))
        return fmt

    def resolve(self, fmt: QTextCharFormat) -> Style:
        name, bold, italic = face_parts(self.font)
        props = QTextFormat.Property
        if fmt.hasProperty(_FAMILY):
            name = str(fmt.property(_FAMILY))
        if fmt.hasProperty(props.FontWeight):
            bold = fmt.fontWeight() >= QFont.Weight.Bold
        if fmt.hasProperty(props.FontItalic):
            italic = fmt.fontItalic()
        underline = (
            fmt.fontUnderline() if fmt.hasProperty(props.TextUnderlineStyle) else self.underline
        )
        color = fmt.foreground().color()
        rgb = (color.red(), color.green(), color.blue())
        ink = (
            next((k for k, v in INKS.items() if v == rgb), self.ink)
            if fmt.hasProperty(props.ForegroundBrush)
            else self.ink
        )
        return Style(
            text_face(name, bold, italic), round(fmt.fontPointSize()) or self.size, ink, underline
        )


def span_format(span: TextSpan) -> QTextCharFormat:
    """Only the properties set by the user override the source font and colour."""
    fmt = QTextCharFormat()
    if span.font:
        fmt = Style(span.font, 1, "black", False).format("family")
    if span.bold:
        fmt.setFontWeight(QFont.Weight.Bold)
    if span.italic:
        fmt.setFontItalic(True)
    if span.underline:
        fmt.setFontUnderline(True)
    if span.ink:
        fmt.setForeground(QColor(*INKS[span.ink]))
    if span.size:
        fmt.setFontPointSize(span.size)
    return fmt


def reset_selection_style(cursor: QTextCursor, key: str) -> None:
    """Revert one override while preserving the other properties in each fragment."""
    props = QTextFormat.Property
    unset = {
        "family": (_FAMILY, props.FontFamilies),
        "size": (props.FontPointSize,),
        "ink": (props.ForegroundBrush,),
    }[key]
    start, end = cursor.selectionStart(), cursor.selectionEnd()
    doc = cursor.document()
    block = doc.findBlock(start)
    fragments = []
    while block.isValid() and block.position() < end:
        it = block.begin()
        while not it.atEnd():
            frag = it.fragment()
            left = max(frag.position(), start)
            right = min(frag.position() + frag.length(), end)
            if left < right:
                fmt = frag.charFormat()
                for prop in unset:
                    fmt.clearProperty(prop)
                fragments.append((left, right, fmt))
            it += 1
        block = block.next()
    edit = QTextCursor(doc)
    edit.beginEditBlock()
    for left, right, fmt in fragments:
        edit.setPosition(left)
        edit.setPosition(right, QTextCursor.MoveMode.KeepAnchor)
        edit.setCharFormat(fmt)
    edit.endEditBlock()


def correction_style(fmt: QTextCharFormat) -> Style:
    return Style("Helvetica", 0, "", False).resolve(fmt)


def correction_spans(doc: QTextDocument) -> tuple[TextSpan, ...]:
    spans = []
    block = doc.begin()
    while block.isValid():
        it = block.begin()
        while not it.atEnd():
            frag = it.fragment()
            fmt = frag.charFormat()
            style = correction_style(fmt)
            family, bold, italic = face_parts(style.font)
            font = text_face(family, False, False) if fmt.hasProperty(_FAMILY) else ""
            if font or style.size or style.ink or bold or italic or style.underline:
                spans.append(
                    TextSpan(
                        frag.position(),
                        frag.position() + frag.length(),
                        font,
                        style.size,
                        style.ink,
                        bold,
                        italic,
                        style.underline,
                    )
                )
                if len(spans) > 2048:
                    raise ValueError("too many styles")
            it += 1
        block = block.next()
    return tuple(spans)


def apply_spans(doc: QTextDocument, spans: tuple[TextSpan, ...], offset: int = 0) -> None:
    cursor = QTextCursor(doc)
    for span in spans:
        cursor.setPosition(offset + span.start)
        cursor.setPosition(offset + span.end, QTextCursor.MoveMode.KeepAnchor)
        cursor.mergeCharFormat(span_format(span))


def shown_families(doc: QTextDocument) -> set[str]:
    """Families of the visible letters, without a base font that every span overrides."""
    names = set()
    block = doc.begin()
    while block.isValid():
        it = block.begin()
        while not it.atEnd():
            fmt = it.fragment().charFormat()
            if fmt.hasProperty(_FAMILY):
                names.add(str(fmt.property(_FAMILY)))
            it += 1
        block = block.next()
    return names


def snapshot(doc: QTextDocument, base: Style) -> tuple[str, str]:
    lines: list[str] = []
    runs = []
    paras = []
    tables = []
    block = doc.begin()
    table_end = -1
    while block.isValid():
        i = len(lines)
        lines.append(block.text())
        fmt = block.blockFormat()
        align = next((k for k, v in ALIGN.items() if v & fmt.alignment()), "left")
        spacing = (
            round(fmt.lineHeight())
            if fmt.lineHeightType() == QTextBlockFormat.LineHeightTypes.ProportionalHeight.value
            else 100
        )
        items = block.textList()
        bullet: bool | str = items is not None
        # An item added after the continued one is a new item, with its marker.
        if i == 0 and items is not None and items.format().style() == _NO_MARKER:
            bullet = "continued"
        if align != "left" or spacing != 100 or bullet:
            paras.append([i, align, spacing, bullet])
        if i >= table_end:
            table = QTextCursor(block).currentTable()
            if table is not None:
                cells = []
                for row in range(table.rows()):
                    for col in range(table.columns()):
                        cell = table.cellAt(row, col)
                        cells.append(
                            cell.lastCursorPosition().blockNumber()
                            - cell.firstCursorPosition().blockNumber()
                            + 1
                        )
                table_end = i + sum(cells)
                tables.append([i, table.columns(), cells])
        it = block.begin()
        while not it.atEnd():
            frag = it.fragment()
            style = base.resolve(frag.charFormat())
            if style != base:
                runs.append(
                    [
                        i,
                        frag.position() - block.position(),
                        frag.length(),
                        style.font,
                        style.size,
                        style.ink,
                        style.underline,
                    ]
                )
            it += 1
        block = block.next()
    rich = (
        json.dumps([runs, paras, tables], separators=(",", ":"), ensure_ascii=False)
        if runs or paras or tables
        else ""
    )
    return "\n".join(lines), rich


def anchor_caret(doc: QTextDocument, caret: int) -> None:
    """Undo and redo leave the caret at the last text they changed: make it `caret`."""
    cursor = QTextCursor(doc)
    cursor.setPosition(caret)
    cursor.insertText(" ")
    cursor.deletePreviousChar()


def mark_added_items(doc: QTextDocument, caret: int) -> None:
    """Show the marker that `snapshot` gives to the items added after a continued one."""
    items = doc.firstBlock().textList()
    if items is None or items.format().style() != _NO_MARKER or items.count() < 2:
        return
    cursor = QTextCursor(items.item(1))
    cursor.setPosition(items.item(items.count() - 1).position(), QTextCursor.MoveMode.KeepAnchor)
    cursor.joinPreviousEditBlock()  # A single undo removes the item and its marker.
    cursor.createList(QTextListFormat.Style.ListDisc)
    anchor_caret(doc, caret)
    cursor.endEditBlock()


def table_format() -> QTextTableFormat:
    fmt = QTextTableFormat()
    fmt.setBorder(1)
    fmt.setBorderCollapse(True)
    fmt.setCellPadding(4)
    fmt.setCellSpacing(0)
    fmt.setWidth(QTextLength(QTextLength.Type.PercentageLength, 100))
    return fmt


def paragraph(cursor: QTextCursor, action: str) -> None:
    if action == "bullet":
        has_list = cursor.currentList() is not None
        if has_list:
            block = cursor.document().findBlock(cursor.selectionStart())
            end = max(cursor.selectionStart(), cursor.selectionEnd() - 1)
            cursor.beginEditBlock()
            while block.isValid() and block.position() <= end:
                target = QTextCursor(block)
                fmt = target.blockFormat()
                fmt.setObjectIndex(-1)
                fmt.setIndent(0)
                target.setBlockFormat(fmt)
                block = block.next()
            cursor.endEditBlock()
        else:
            cursor.createList(QTextListFormat.Style.ListDisc)
        return
    fmt = QTextBlockFormat()
    if action in ALIGN:
        fmt.setAlignment(ALIGN[action])
    else:
        fmt.setLineHeight(int(action), QTextBlockFormat.LineHeightTypes.ProportionalHeight.value)
    cursor.mergeBlockFormat(fmt)


def restore(doc: QTextDocument, mark: Mark) -> None:
    base = Style(mark.font, mark.size, mark.ink, mark.underline)
    runs, paras, tables = rich_parts(mark.rich, mark.text)
    doc.clear()
    doc.setDocumentMargin(0)
    font = page_font(mark.font)
    font.setPointSize(mark.size)
    doc.setDefaultFont(font)
    cursor = QTextCursor(doc)
    default = base.format()
    at = {i: (cols, counts) for i, cols, counts in tables}
    lines = mark.text.split("\n")
    cursor.beginEditBlock()
    i = 0
    while i < len(lines):
        if i in at:
            cols, counts = at[i]
            table = cursor.insertTable(len(counts) // cols, cols, table_format())
            for k, count in enumerate(counts):
                cell = table.cellAt(k // cols, k % cols).firstCursorPosition()
                for line in range(count):
                    if line:
                        cell.insertBlock()
                    cell.insertText(lines[i], default)
                    i += 1
            cursor.movePosition(QTextCursor.MoveOperation.End)
        elif i:
            cursor.insertBlock()
        cursor.insertText(lines[i], default)
        i += 1
    cursor.endEditBlock()
    if doc.blockCount() != len(lines):
        raise ValueError("layout mismatch")
    for i, align, spacing, bullet in paras:
        cursor = QTextCursor(doc.findBlockByNumber(i))
        paragraph(cursor, align)
        paragraph(cursor, str(spacing))
        if bullet:
            paragraph(cursor, "bullet")
        if bullet == "continued":
            items = cursor.currentList()
            fmt = items.format()
            fmt.setStyle(_NO_MARKER)
            items.setFormat(fmt)
    for i, start, count, face, size, ink, underline in runs:
        cursor = QTextCursor(doc.findBlockByNumber(i))
        begin = cursor.position() + start
        cursor.setPosition(begin)
        cursor.setPosition(begin + count, QTextCursor.MoveMode.KeepAnchor)
        cursor.mergeCharFormat(Style(face, size, ink, underline).format())
    doc.clearUndoRedoStacks()


class _PaperDocument(QTextDocument):
    _layout_device: QImage


def layout_document(mark: Mark) -> QTextDocument:
    """One display point per device pixel, independent of desktop DPI."""
    doc = _PaperDocument()
    device = QImage(1, 1, QImage.Format.Format_RGB32)
    device.setDotsPerMeterX(round(72 / 0.0254))
    device.setDotsPerMeterY(round(72 / 0.0254))
    # Qt holds a non-owning pointer for metrics. Keep its tiny device with the document.
    doc._layout_device = device
    doc.documentLayout().setPaintDevice(device)
    doc.setUseDesignMetrics(True)
    restore(doc, mark)
    doc.setTextWidth(mark.bounds[2] - mark.bounds[0])
    return doc


def _breaks(doc: QTextDocument):
    """Valid page breaks are line ends or complete table rows, in document coordinates."""
    block = doc.begin()
    while block.isValid():
        table = QTextCursor(block).currentTable()
        if table is not None:
            for row in range(table.rows()):
                cells = [
                    table.cellAt(row, i).lastCursorPosition().block()
                    for i in range(table.columns())
                ]
                bottom = max(
                    doc.documentLayout().blockBoundingRect(cell).bottom() for cell in cells
                )
                yield bottom + 8, cells[-1].blockNumber() + 1, 0
            block = table.lastCursorPosition().block().next()
            continue
        layout = block.layout()
        top = doc.documentLayout().blockBoundingRect(block).top()
        for n in range(layout.lineCount()):
            line = layout.lineAt(n)
            if n + 1 == layout.lineCount():
                yield top + line.y() + line.height(), block.blockNumber() + 1, 0
            else:
                yield (
                    top + line.y() + line.height(),
                    block.blockNumber(),
                    layout.lineAt(n + 1).textStart(),
                )
        block = block.next()


def _fragment(mark: Mark, start: tuple[int, int], stop: tuple[int, int]) -> Mark | None:
    """Keep formatting, UTF-16 offsets and table boundaries local to the exported page."""
    a, offset = start
    b, end = stop
    lines = mark.text.split("\n")
    last = b + int(end != 0)
    text = lines[a:last]
    if end:
        text[-1] = text[-1].encode("utf-16-le")[: 2 * end].decode("utf-16-le")
    if offset:
        text[0] = text[0].encode("utf-16-le")[2 * offset :].decode("utf-16-le")
    # Mark rejects blank text. A page of blank lines or indentation still
    # occupies space in the flow, but needs no annotation of its own.
    if not any(line.strip() for line in text):
        return None
    runs, paragraphs, tables = rich_parts(mark.rich, mark.text)
    before = 0
    fragments = []
    for first, cols, counts in tables:
        high = first + sum(counts)
        if high <= a or first >= last:
            continue
        if first <= a:
            before = 1
            text.insert(0, "")
        if high >= last:
            text.append("")
        pos = first
        subset = []
        for count in counts:
            if a <= pos < last:
                subset.append(count)
            pos += count
        fragments.append([max(first - a, 0) + before, cols, subset])
    para = [[i - a + before, *style] for i, *style in paragraphs if a <= i < last]
    if offset and para and para[0][0] == before and para[0][3]:
        para[0][3] = "continued"
    spans = []
    for i, left, count, *style in runs:
        if not a <= i < last:
            continue
        right = left + count
        shift = offset if i == a else 0
        if i == b:
            right = min(end, right)
        left = max(left, shift)
        if left < right:
            spans.append([i - a + before, left - shift, right - left, *style])
    rich = json.dumps([spans, para, fragments], separators=(",", ":"), ensure_ascii=False)
    return replace(mark, text="\n".join(text), rich=rich)


def flow_pages(
    mark: Mark,
    page_size: Callable[[int], tuple[float, float]],
    *,
    offsets: dict[int, int] | None = None,
) -> list[Mark]:
    """Paginate once at 72 dpi without rasterizing text or duplicating hidden lines."""

    def checked_layout(piece: Mark) -> QTextDocument:
        doc = layout_document(piece)
        # Qt can expand a table past its frame at minimum column width.
        # Use the PDF writer's tolerance, including on narrower continuation pages.
        if doc.rootFrame().childFrames() and doc.size().width() > doc.textWidth() + 1:
            raise ValueError("table exceeds block width")
        return doc

    x, y, right, bottom = mark.bounds
    width = right - x
    page = mark.page
    if right > page_size(page)[0] + 0.05 or bottom > page_size(page)[1] + 0.05:
        raise ValueError("outside page")
    doc = checked_layout(mark)
    if doc.size().height() <= page_size(page)[1] - y:
        return [replace(mark, points=((x, y), (right, max(bottom, y + doc.size().height()))))]
    # Qt counts UTF-16 units and one separator per block, including table cells.
    # A fragment beginning inside a table has an extra empty leading block.
    base = 0
    first_page = page

    def fragment_origin(where: tuple[int, int]) -> int:
        block = doc.findBlockByNumber(where[0])
        return (
            base + block.position() + where[1] - int(QTextCursor(block).currentTable() is not None)
        )

    boundaries = list(_breaks(doc))
    result = []
    cursor = 0
    position = (0, 0)
    while cursor < len(boundaries):
        if page >= 10000 or page - first_page >= 1000:
            raise ValueError("text exceeds document budget")
        w, h = page_size(page)
        margin = min(x, 36.0, h / 12)
        if page > first_page:
            y = margin
        if width > w + 0.05:
            # Reflow only the remaining text. Keep this column width if later pages widen.
            width = w - 2 * min(margin, w / 12)
            if offsets is not None:
                base = fragment_origin(position)
            remaining = _fragment(mark, position, boundaries[-1][1:])
            if remaining is None:
                break
            mark = replace(remaining, points=((0.0, 0.0), (width, h)))
            doc = checked_layout(mark)
            doc.size()
            boundaries = list(_breaks(doc))
            position = (0, 0)
            cursor = 0
        left = max(0.0, min(x, w - width))
        origin = boundaries[cursor - 1][0] if cursor else 0.0
        # A paragraph should not run against the page edge. Keep the first
        # complete line or table row even if it consumes the available margin.
        if page > first_page and boundaries[cursor][0] - origin > h - y:
            y = 0
        target = max(min(origin + h - y, boundaries[cursor][0]), origin + h - y - margin)
        end = cursor
        while end < len(boundaries) and boundaries[end][0] <= target:
            end += 1
        if end == cursor:
            raise ValueError("line too tall")
        while True:
            stop = boundaries[end - 1][1:]
            part = _fragment(mark, position, stop)
            if part is None:
                break
            needed = max(2.0, checked_layout(part).size().height())
            if needed <= h - y + 0.01:
                if offsets is not None:
                    offsets[page] = fragment_origin(position)
                result.append(
                    replace(
                        part,
                        page=page,
                        origin=mark.origin if page == first_page else None,
                        points=((left, y), (left + width, y + needed)),
                    )
                )
                break
            end -= 1
            if end <= cursor:
                raise ValueError("insufficient space")
        cursor = end
        position = stop
        page += 1
    if not result:
        raise ValueError("empty flow")
    return result
