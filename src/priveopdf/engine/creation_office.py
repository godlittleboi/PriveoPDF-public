"""Read saved Office values only. No external files, automation or formula evaluation."""

from __future__ import annotations

import re
import unicodedata
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass, field
from xml.etree.ElementTree import Element, TreeBuilder
from xml.parsers import expat

from priveopdf.engine.creation_text import (
    UNREADABLE,
    _InvalidDocument,
    _UnreadText,
    office_package,
    read_member,
)

_OD = "urn:oasis:names:tc:opendocument:xmlns:"
_OFFICE = _OD + "office:1.0|"
_TABLE = _OD + "table:1.0|"
_TEXT = _OD + "text:1.0|"
_STYLE = _OD + "style:1.0|"
_DRAW = _OD + "drawing:1.0|"
_OOO_DRAW = "http://openoffice.org/2010/draw|"
_PRESENTATION = _OD + "presentation:1.0|"
_SCHEMA = "http://schemas.openxmlformats.org/"
_REL = _SCHEMA + "officeDocument/2006/relationships"
_PKG = _SCHEMA + "package/2006/relationships|"
_X = _SCHEMA + "spreadsheetml/2006/main|"
_MAX_COLUMNS = 52


def _xml(package: zipfile.ZipFile, name: str) -> Element:
    """Build a small tree with explicit Doctype, entity, node and nesting guards."""
    tree = TreeBuilder()
    depth = 0
    nodes = 0
    spaces = 0

    def start(tag: str, attrs: dict[str, str]) -> None:
        nonlocal depth, nodes, spaces
        if tag == _TEXT + "s":
            spaces += _positive(attrs.get(_TEXT + "c", "1"))
            if spaces > 1_000_000:
                raise OverflowError
        depth += 1
        nodes += 1
        if depth > 64 or nodes > 100_000 or len(tag) > 512 or len(attrs) > 256:
            raise OverflowError
        tree.start(tag, attrs)

    def end(tag: str) -> None:
        nonlocal depth
        tree.end(tag)
        depth -= 1

    def reject(*_args):
        raise _InvalidDocument()

    parser = expat.ParserCreate(namespace_separator="|")
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = tree.data
    parser.StartDoctypeDeclHandler = reject
    parser.EntityDeclHandler = reject
    parser.ExternalEntityRefHandler = reject
    parser.Parse(read_member(package, name), True)
    return tree.close()


def _child(parent: Element, tag: str) -> Element | None:
    # Namespace URIs contain slashes. Match a direct tag, never an XPath.
    return next((item for item in parent if item.tag == tag), None)


def _text(parent: Element, tag: str) -> str:
    child = _child(parent, tag)
    return (child.text or "") if child is not None else ""


def _relationships(package: zipfile.ZipFile, path: str, kind: str) -> dict[str, str]:
    links = {}
    for item in _xml(package, path):
        if item.tag != _PKG + "Relationship" or item.get("Type") != f"{_REL}/{kind}":
            continue
        key = item.attrib["Id"]
        if item.get("TargetMode", "Internal") != "Internal" or key in links:
            raise _InvalidDocument()
        links[key] = item.attrib["Target"]
    return links


def _positive(value: str) -> int:
    if (
        len(value) > 7
        or not value.isascii()
        or not value.isdecimal()
        or not 0 < int(value) <= 1_048_576
    ):
        raise _InvalidDocument()
    return int(value)


@dataclass
class Sheet:
    name: str
    rows: list[tuple[int, dict[int, str]]] = field(default_factory=list)
    columns: int = 0
    _chars: int = 0

    def add(self, number: int, cells: dict[int, str], copies: int = 1) -> None:
        if not cells:
            return
        self.columns = max(self.columns, max(cells))
        self._chars += copies * sum(len(text) for text in cells.values())
        if (
            self.columns > _MAX_COLUMNS
            or self._chars > 1_000_000
            or (len(self.rows) + copies) * self.columns > 100_000
            or len(self.rows) + copies > 10_000
        ):
            raise OverflowError
        self.rows.extend((n, cells) for n in range(number, number + copies))


def _unescaped(text: str) -> str:
    """Excel and PowerPoint write a carriage return as _x000D_, these letters as _x005F_x000D_."""

    def character(match: re.Match[str]) -> str:
        value = chr(int(match[1], 16))
        # Another control character has no shape and would refuse the document.
        control = unicodedata.category(value) in {"Cc", "Cn"} and value not in "\t\r\n"
        return " " if control else value

    text = re.sub("_x([0-9A-Fa-f]{4})_", character, text)
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _excel_text(parent: Element) -> str:
    return "".join(
        _unescaped((child.text or "") if child.tag == _X + "t" else _text(child, _X + "t"))
        for child in parent
        if child.tag in {_X + "r", _X + "t"}
    )


def _excel_sheet(root: Element, name: str, shared: list[str]) -> Sheet:
    sheet = Sheet(name)
    columns = _child(root, _X + "cols")
    hidden: set[int] = set()
    if columns is not None:
        for col in columns:
            if col.get("hidden") in {"1", "true"}:
                hidden.update(
                    range(
                        _positive(col.attrib["min"]),
                        min(_MAX_COLUMNS, _positive(col.attrib["max"])) + 1,
                    )
                )
    data = _child(root, _X + "sheetData")
    if data is None:
        raise _InvalidDocument()
    number = 0
    for row in data:
        if row.tag != _X + "row":
            continue
        number = _positive(row.get("r", str(number + 1)))
        if row.get("hidden") in {"1", "true"}:
            continue
        cells: dict[int, str] = {}
        column = 0
        for cell in row:
            if cell.tag != _X + "c":
                continue
            if ref := cell.get("r"):
                match = re.fullmatch("([A-Z]{1,3})([0-9]+)", ref)
                if not match or int(match[2]) != number:
                    raise _InvalidDocument()
                column = 0
                for char in match[1]:
                    column = column * 26 + ord(char) - 64
            else:
                column += 1
            if column in hidden:
                continue
            kind = cell.get("t", "n")
            value = _text(cell, _X + "v")
            if kind == "inlineStr":
                inline = _child(cell, _X + "is")
                if inline is None:
                    raise _InvalidDocument()
                value = _excel_text(inline)
            elif kind == "s":
                if not value.isdecimal():
                    raise _InvalidDocument()
                value = shared[int(value)]
            elif kind == "str":
                value = _unescaped(value)
            elif kind == "b" and value in {"1", "0"}:
                value = "TRUE" if value == "1" else "FALSE"
            if not value and _child(cell, _X + "f") is not None:
                raise _InvalidDocument()
            if value:
                if column in cells:
                    raise _InvalidDocument()
                cells[column] = value
        sheet.add(number, cells)
    return sheet


def _excel(package: zipfile.ZipFile) -> Iterator[Sheet]:
    book = _xml(package, "xl/workbook.xml")
    links = _relationships(package, "xl/_rels/workbook.xml.rels", "worksheet")
    charts = _relationships(package, "xl/_rels/workbook.xml.rels", "chartsheet")
    shared = []
    if "xl/sharedStrings.xml" in package.namelist():
        shared = [
            _excel_text(si) for si in _xml(package, "xl/sharedStrings.xml") if si.tag == _X + "si"
        ]
    seen = set()
    for item in book.iter(_X + "sheet"):
        if item.get("state", "visible") != "visible" or item.get(_REL + "|id") in charts:
            continue
        target = links[item.attrib[_REL + "|id"]].removeprefix("/xl/")
        if not re.fullmatch(r"worksheets/[A-Za-z0-9_-]+\.xml", target) or target in seen:
            raise _InvalidDocument()
        seen.add(target)
        if len(seen) > 100:
            raise OverflowError
        yield _excel_sheet(_xml(package, "xl/" + target), item.attrib["name"], shared)


# Inline text that is not displayed at that place, or is announced as left out (notes).
_ODF_UNSEEN = {
    _TEXT + name
    for name in (
        "note",
        "ruby-text",
        "script",
        "hidden-text",
        "hidden-paragraph",
        "tracked-changes",
        "table-of-content-source",
    )
}
# LibreOffice content controls (loext).
_CONTROL = "urn:org:documentfoundation:names:experimental:office:xmlns:loext:1.0|content-control"


# Displayed text kept elsewhere: a SmartArt, a formula, an inserted document, the choice
# of a form field.
_LINKED_TEXT = {
    _SCHEMA + "drawingml/2006/diagram|relIds",
    *(
        _SCHEMA + "wordprocessingml/2006/main|" + name
        for name in ("altChunk", "object", "ddList", "checkBox")
    ),
    _SCHEMA + "presentationml/2006/main|oleObj",
    _DRAW + "object",
    _DRAW + "object-ole",
    _DRAW + "control",
    "urn:openoffice:names:experimental:ooo-ms-interop:xmlns:field:1.0|fieldmark",
}
# "<number>", in single angle quotes for PowerPoint: the file keeps no value for this field.
_FIELD_NAME = re.compile(r"\s*[<\u2039].*[>\u203a]\s*")


def _refuse_unread(node: Element, shown: set[str], unseen: set[str]) -> None:
    """An element this reader skips must not take displayed text away in silence."""
    if (
        node.tag in unseen
        # The same content again, for older programs.
        or node.tag == _SCHEMA + "markup-compatibility/2006|Fallback"
        # A drawing made invisible.
        or any(
            child.tag.endswith("|docPr") and child.get("hidden") in {"1", "true"} for child in node
        )
    ):
        return
    if (
        node.tag in _LINKED_TEXT
        or (node.tag in shown and "".join(node.itertext()).strip())
        # WordArt of older Word files.
        or (node.tag == "urn:schemas-microsoft-com:vml|textpath" and node.get("string"))
    ):
        raise _UnreadText()
    for child in node:
        _refuse_unread(child, shown, unseen)


def _odf_unread(node: Element) -> None:
    if not _odf_hidden(node):
        _refuse_unread(
            node,
            {_TEXT + "p", _TEXT + "h"},
            {*_ODF_UNSEEN, _OFFICE + "annotation", _OFFICE + "forms", _PRESENTATION + "notes"},
        )


def _odf_hidden(node: Element) -> bool:
    # LibreOffice writes the display of a shape in its own namespace: "printer" is a
    # shape made invisible. A section or a paragraph can be hidden by a condition.
    return (
        node.get(_OOO_DRAW + "display") == "printer"
        or node.get(_TEXT + "is-hidden") == "true"
        or any(
            node.get(name) == "none"
            for name in (_DRAW + "display", _TEXT + "display", _OOO_DRAW + "display")
        )
        or _hidden_paragraph(node)
    )


def _hidden_paragraph(node: Element) -> bool:
    # The field sits in a span when it carries a style.
    return any(
        (child.tag == _TEXT + "hidden-paragraph" and child.get(_TEXT + "is-hidden") == "true")
        or (child.tag in {_TEXT + "span", _TEXT + "a"} and _hidden_paragraph(child))
        for child in node
    )


def _odf_paragraph(node: Element, *, page_breaks: bool = False) -> str:
    parts = [node.text or ""]
    for child in node:
        if page_breaks and child.tag == _TEXT + "soft-page-break":
            parts.append("\f")
        elif child.tag == _TEXT + "s":
            count = _positive(child.get(_TEXT + "c", "1"))
            if count > 1024:
                raise OverflowError
            parts.append(" " * count)
        elif child.tag in {_TEXT + "tab", _TEXT + "line-break"}:
            parts.append("\n" if child.tag == _TEXT + "line-break" else "\t")
        elif child.tag == _TEXT + "page-number" and _FIELD_NAME.fullmatch(child.text or ""):
            pass
        elif child.tag == _CONTROL or (
            child.tag.startswith(_TEXT)
            and child.tag not in _ODF_UNSEEN
            and child.get(_TEXT + "display") != "none"
        ):
            # Spans, links and every field: a date, a page number, a reference…
            parts.append(_odf_paragraph(child, page_breaks=page_breaks))
        else:
            _odf_unread(child)
        parts.append(child.tail or "")
    return "".join(parts)


def _calc_sheet(table: Element) -> Sheet:
    sheet = Sheet(table.attrib[_TABLE + "name"])
    row_number = 1
    for row in table.iter(_TABLE + "table-row"):
        copies = _positive(row.get(_TABLE + "number-rows-repeated", "1"))
        if row.get(_TABLE + "visibility", "visible") == "visible":
            column = 1
            cells: dict[int, str] = {}
            for cell in row:
                if cell.tag not in {_TABLE + "table-cell", _TABLE + "covered-table-cell"}:
                    continue
                count = _positive(cell.get(_TABLE + "number-columns-repeated", "1"))
                value = "\n".join(_odf_paragraph(p) for p in cell if p.tag == _TEXT + "p")
                if not value:
                    for key in (
                        "string-value",
                        "date-value",
                        "time-value",
                        "boolean-value",
                        "value",
                    ):
                        if value := cell.get(_OFFICE + key, ""):
                            break
                if not value and cell.get(_TABLE + "formula"):
                    raise _InvalidDocument()
                if value:
                    if column + count - 1 > _MAX_COLUMNS:
                        raise OverflowError
                    for index in range(column, column + count):
                        cells[index] = value
                column += count
            sheet.add(row_number, cells, copies)
        row_number += copies
    return sheet


def sheets(data: bytes, suffix: str) -> Iterator[Sheet]:
    calc = suffix == ".ods"
    with office_package(data, "spreadsheet" if calc else "") as package:
        if not calc:
            yield from _excel(package)
            return
        root = _xml(package, "content.xml")
        hidden = {
            style.get(_STYLE + "name")
            for style in root.iter(_STYLE + "style")
            if any(child.get(_TABLE + "display") == "false" for child in style)
        }
        body = _child(root, _OFFICE + "body")
        book = _child(body, _OFFICE + "spreadsheet") if body is not None else None
        if book is None:
            raise _InvalidDocument()
        for table in book:
            if table.tag != _TABLE + "table" or table.get(_TABLE + "style-name", "") in hidden:
                continue
            if any(
                c.get(_TABLE + "visibility", "visible") != "visible"
                for c in table.iter(_TABLE + "table-column")
            ):
                raise _InvalidDocument()
            yield _calc_sheet(table)


_P = _SCHEMA + "presentationml/2006/main|"
_MATH = _SCHEMA + "officeDocument/2006/math|"
_A = _SCHEMA + "drawingml/2006/main|"
_HREF = "http://www.w3.org/1999/xlink|href"
_CLIP = _OD + "xsl-fo-compatible:1.0|clip"


def _picture_part(name: str, folder: str) -> bool:
    return re.fullmatch(folder + r"/[^/\\:]+\.(?:png|jpe?g)", name, re.IGNORECASE) is not None


def _reject_odf_crop(package: zipfile.ZipFile, root: Element) -> None:
    def check(tree: Element) -> None:
        # Writer saves an explicit zero rectangle even on uncropped pictures.
        zero = r"0(?:\.0+)?(?:mm|cm|in|pt|px)?"
        for node in tree.iter():
            clip = node.get(_CLIP, "auto")
            if clip != "auto" and not re.fullmatch(
                rf"rect\({zero},\s*{zero},\s*{zero},\s*{zero}\)", clip
            ):
                raise _InvalidDocument()

    check(root)
    if "styles.xml" in package.namelist():
        check(_xml(package, "styles.xml"))


@dataclass
class Slide:
    paragraphs: list[str] = field(default_factory=list)
    pictures: list[str] = field(default_factory=list)

    def add_picture(self, name: str, folder: str) -> None:
        if not _picture_part(name, folder):
            raise _InvalidDocument()
        if len(self.pictures) >= 4:
            raise OverflowError
        self.pictures.append(name)


def _powerpoint(package: zipfile.ZipFile) -> Iterator[Slide]:
    # Follow the presentation's explicit ordering rather than the ZIP member order.
    doc = _xml(package, "ppt/presentation.xml")
    links = _relationships(package, "ppt/_rels/presentation.xml.rels", "slide")
    order = _child(doc, _P + "sldIdLst")
    if order is None:
        raise _InvalidDocument()
    if len(order) > 100:
        raise OverflowError
    seen = set()
    for entry in order:
        target = links[entry.attrib[_REL + "|id"]].removeprefix("/ppt/")
        if not re.fullmatch(r"slides/[A-Za-z0-9_-]+\.xml", target) or target in seen:
            raise _InvalidDocument()
        seen.add(target)
        root = _xml(package, "ppt/" + target)
        if root.get("show", "true") in {"false", "0"}:
            continue
        slide = Slide()
        footers: list[str] = []
        images = None
        tree = next(root.iter(_P + "spTree"), None)
        if tree is None:
            raise _InvalidDocument()
        for shape in _powerpoint_shapes(tree):
            place = next(shape.iter(_P + "ph"), None)
            footer = place is not None and place.get("type") in {"sldNum", "dt", "ftr"}
            lines = footers if footer else slide.paragraphs
            for text in (item for item in shape.iter() if item.tag in {_P + "txBody", _A + "tr"}):
                lines += (
                    _powerpoint_row(text)
                    if text.tag == _A + "tr"
                    else [_powerpoint_line(line) for line in text if line.tag == _A + "p"]
                )
            if shape.tag == _P + "pic":
                # A cropped picture can contain private pixels outside its visible area.
                if any(
                    any(v != "0" for v in rect.attrib.values())
                    for rect in shape.iter(_A + "srcRect")
                ):
                    raise _InvalidDocument()
                if images is None:
                    images = _relationships(
                        package, "ppt/slides/_rels/" + target.split("/")[1] + ".rels", "image"
                    )
                blip = next(shape.iter(_A + "blip"), None)
                if blip is None or blip.get(_REL + "|link"):
                    raise _InvalidDocument()
                name = images[blip.attrib[_REL + "|embed"]]
                if name.startswith("../media/"):
                    name = "ppt/" + name[3:]
                slide.add_picture(name.removeprefix("/"), "ppt/media")
        slide.paragraphs = [line for line in slide.paragraphs if line.strip()]
        if slide.paragraphs or slide.pictures:  # A number alone is not the slide.
            slide.paragraphs += [line for line in footers if line.strip()]
        yield slide


def _powerpoint_shapes(tree: Element) -> Iterator[Element]:
    """Shapes, pictures and tables in order, groups included."""
    for shape in tree:
        own = next((item for item in shape if item.tag.startswith(_P + "nv")), None)
        if own is not None and any(
            prop.get("hidden") in {"1", "true"} for prop in own.iter(_P + "cNvPr")
        ):
            continue
        if shape.tag == _P + "grpSp":
            yield from _powerpoint_shapes(shape)
        elif shape.tag in {_P + "sp", _P + "pic", _P + "graphicFrame"}:
            if shape.tag == _P + "graphicFrame":
                _refuse_unread(shape, set(), set())
            yield shape
        else:
            _refuse_unread(shape, {_A + "t", _MATH + "t"}, set())


def _powerpoint_line(paragraph: Element) -> str:
    parts = []
    for part in paragraph:
        if part.tag == _A + "br":
            parts.append("\n")
        elif part.tag in {_A + "r", _A + "fld"}:
            text = _unescaped(_text(part, _A + "t"))
            if part.tag == _A + "r" or not _FIELD_NAME.fullmatch(text):
                parts.append(text)
        else:
            _refuse_unread(part, {_A + "t", _MATH + "t"}, set())
    return "".join(parts)


def _powerpoint_row(row: Element) -> list[str]:
    cells = []
    for cell in row:
        body = _child(cell, _A + "txBody")
        if body is not None:
            cells.append(" ".join(_powerpoint_line(line) for line in body if line.tag == _A + "p"))
    return ["\t".join(cells)]


def slides(package: zipfile.ZipFile, odp: bool) -> Iterator[Slide]:
    if not odp:
        yield from _powerpoint(package)
        return
    root = _xml(package, "content.xml")
    body = _child(root, _OFFICE + "body")
    deck = _child(body, _OFFICE + "presentation") if body is not None else None
    if deck is None:
        raise _InvalidDocument()
    _reject_odf_crop(package, root)
    # LibreOffice hides a slide through its page style.
    hidden = {
        style.get(_STYLE + "name")
        for style in root.iter(_STYLE + "style")
        if any(child.get(_PRESENTATION + "visibility") == "hidden" for child in style)
    }
    for page in deck:
        if (
            page.tag != _DRAW + "page"
            or page.get(_PRESENTATION + "visibility") == "hidden"
            or page.get(_DRAW + "style-name", "") in hidden
        ):
            continue
        slide = Slide()
        _odp_shapes(page, slide)
        yield slide


def _odp_shapes(parent: Element, slide: Slide) -> None:
    # Never traverse presentation:notes, annotations, or embedded objects.
    for frame in parent:
        if frame.get(_PRESENTATION + "placeholder") == "true" or _odf_hidden(frame):
            continue
        if frame.tag in {_DRAW + "g", _DRAW + "a"}:
            _odp_shapes(frame, slide)
            continue
        if not frame.tag.startswith(_DRAW):
            continue
        table = _child(frame, _TABLE + "table")
        if table is not None:
            # The picture beside it is only a preview of the same table.
            slide.paragraphs += ["\t".join(row) for row in _table_rows(table, True)]
            continue
        # A form control, a chart or an inserted sheet, before its preview picture.
        _refuse_unread(frame, set(), set())
        for child in frame:
            if child.tag == _DRAW + "image":
                slide.add_picture(child.attrib[_HREF].removeprefix("./"), "Pictures")
            elif child.tag == _DRAW + "text-box":
                _text_box(child, slide.paragraphs)
        _text_box(frame, slide.paragraphs, skipped={_DRAW + "image", _DRAW + "text-box"})


# Containers whose content is displayed in place.
_ODF_BLOCKS = {
    _TEXT + name
    for name in (
        "list",
        "list-item",
        "list-header",
        "section",
        "index-body",
        "index-title",
        "table-of-content",
        "illustration-index",
        "table-index",
        "object-index",
        "user-index",
        "alphabetical-index",
        "bibliography",
    )
}


def _text_box(node: Element, paragraphs: list[str], *, skipped: set[str] | None = None) -> None:
    for item in node:
        if item.tag in _ODF_BLOCKS and not _odf_hidden(item):
            _text_box(item, paragraphs)
        elif item.tag in {_TEXT + "p", _TEXT + "h"}:
            if not _odf_hidden(item):
                paragraphs.append(_odf_paragraph(item))
        elif item.tag not in (skipped or ()):
            _odf_unread(item)


_WORD = _SCHEMA + "wordprocessingml/2006/main|"
_BREAK_BEFORE = _OD + "xsl-fo-compatible:1.0|break-before"


@dataclass(frozen=True)
class Paragraph:
    text: str
    heading: bool = False
    new_page: bool = False


# Wrappers whose content Word displays in place: accepted text still marked as inserted
# or moved here, content controls, simple fields, links.
_WORD_WRAPPERS = {
    _WORD + name
    for name in (
        "hyperlink",
        "ins",
        "moveTo",
        "sdt",
        "sdtContent",
        "fldSimple",
        "smartTag",
        "customXml",
    )
}


def _word_children(node: Element) -> Iterator[Element]:
    for child in node:
        if child.tag in _WORD_WRAPPERS:
            yield from _word_children(child)
        else:
            yield child


def _word_unread(node: Element) -> None:
    """Deleted and moved-away text stays out; field codes are not `w:t`."""
    _refuse_unread(node, {_WORD + "t", _A + "t", _MATH + "t"}, {_WORD + "del", _WORD + "moveFrom"})


def _word_text(node: Element) -> str:
    parts = []
    for run in _word_children(node):
        if run.tag != _WORD + "r":
            _word_unread(run)
            continue
        for item in run:
            if item.tag == _WORD + "t":
                parts.append(item.text or "")
            elif item.tag in {_WORD + "tab", _WORD + "ptab"}:
                parts.append("\t")
            elif item.tag == _WORD + "noBreakHyphen":
                parts.append("-")
            elif item.tag in {_WORD + "br", _WORD + "cr"}:
                parts.append("\f" if item.get(_WORD + "type") == "page" else "\n")
            elif item.tag == _WORD + "sym":
                # A character of a symbol font, such as a ticked box.
                raise _UnreadText()
            else:
                _word_unread(item)
    return "".join(parts)


_WORD_HEADINGS = frozenset({"title", "heading1", "heading2", "heading3"})


def _style_key(node: Element, attribute: str) -> str:
    return node.get(_WORD + attribute, "").lower().replace(" ", "")


def _word_headings(package: zipfile.ZipFile) -> set[str]:
    """Word translates the identifier of a style ("Titre1") and keeps its name ("heading 1")."""
    found = set(_WORD_HEADINGS)
    try:
        for style in _xml(package, "word/styles.xml"):
            name = _child(style, _WORD + "name")
            if name is not None and _style_key(name, "val") in _WORD_HEADINGS:
                found.add(_style_key(style, "styleId"))
    except (*UNREADABLE, OverflowError, _InvalidDocument):
        pass  # Only the size of the headings depends on this part.
    return found


def _word_paragraph(node: Element, headings: set[str]) -> Paragraph:
    props = _child(node, _WORD + "pPr")
    heading = before = False
    if props is not None:
        style = _child(props, _WORD + "pStyle")
        if style is not None:
            heading = _style_key(style, "val") in headings
        page = _child(props, _WORD + "pageBreakBefore")
        before = page is not None and page.get(_WORD + "val") not in {"0", "false", "off"}
    return Paragraph(_word_text(node), heading, before)


def _table_rows(table: Element, odt: bool) -> Iterator[list[str]]:
    """Keep visible simple rows in order. Refuse ambiguous layouts or repeated data."""
    for row in table if odt else _word_children(table):
        if odt and row.get(_TABLE + "visibility", "visible") != "visible":
            raise _InvalidDocument()
        if odt and row.tag in {_TABLE + "table-header-rows", _TABLE + "table-rows"}:
            yield from _table_rows(row, odt)
            continue
        if row.tag != (_TABLE + "table-row" if odt else _WORD + "tr"):
            continue
        if odt and row.get(_TABLE + "number-rows-repeated", "1") != "1":
            raise _InvalidDocument()
        properties = _child(row, _WORD + "trPr")
        if properties is not None and any(
            prop.tag in {_WORD + "del", _WORD + "hidden"} for prop in properties
        ):
            continue
        cells = []
        for cell in row if odt else _word_children(row):
            if odt:
                if cell.tag not in {_TABLE + "table-cell", _TABLE + "covered-table-cell"}:
                    continue
                if cell.get(_TABLE + "number-columns-repeated", "1") != "1":
                    raise _InvalidDocument()
                parts: list[str] = []
                if cell.tag == _TABLE + "table-cell":
                    _text_box(cell, parts)
            else:
                if cell.tag != _WORD + "tc":
                    continue
                properties = _child(cell, _WORD + "tcPr")
                if properties is not None and _child(properties, _WORD + "cellDel") is not None:
                    raise _InvalidDocument()
                parts = []
                for item in _word_children(cell):
                    if item.tag == _WORD + "p":
                        parts.append(_word_text(item))
                    else:
                        # A nested table, whose text has no place in a single cell.
                        _word_unread(item)
            cells.append("\n".join(parts).replace("\f", "\n"))
            if len(cells) > 12:
                raise OverflowError
        if cells:
            yield cells


_WP = _SCHEMA + "drawingml/2006/wordprocessingDrawing|"
_PIC = _SCHEMA + "drawingml/2006/picture|"
_SVG = _OD + "svg-compatible:1.0|"


@dataclass(frozen=True)
class InlinePicture:
    data: bytes
    fmt: str
    width: float
    height: float


def _odf_length(value: str) -> float:
    match = re.fullmatch(r"([0-9]{1,5}(?:\.[0-9]{1,10})?)(mm|cm|in|pt|px)", value)
    if not match:
        raise _InvalidDocument()
    return (
        float(match[1])
        * {"mm": 72 / 25.4, "cm": 72 / 2.54, "in": 72, "pt": 1, "px": 0.75}[match[2]]
    )


def _inline_picture(
    package: zipfile.ZipFile, node: Element, links: dict[str, str]
) -> InlinePicture:
    if node.tag == _DRAW + "frame":
        pictures = [image for image in node if image.tag == _DRAW + "image"]
        if len(pictures) != 1 or node.get(_DRAW + "transform"):
            raise _InvalidDocument()
        name = pictures[0].attrib[_HREF].removeprefix("./")
        folder = "Pictures"
        width, height = (_odf_length(node.attrib[_SVG + key]) for key in ("width", "height"))
    else:
        blips = list(node.iter(_A + "blip"))
        extent = _child(node, _WP + "extent")
        if (
            len(blips) != 1
            or extent is None
            or blips[0].get(_REL + "|link")
            or any(
                any(v != "0" for v in rect.attrib.values()) for rect in node.iter(_A + "srcRect")
            )
            or any(shape.get("prst") != "rect" for shape in node.iter(_A + "prstGeom"))
            or next(node.iter(_A + "custGeom"), None) is not None
            or any(prop.get("hidden") in {"true", "1"} for prop in node.iter())
        ):
            raise _InvalidDocument()
        name = links[blips[0].attrib[_REL + "|embed"]].removeprefix("/word/")
        folder = "media"
        if not all(re.fullmatch("[0-9]{1,10}", extent.attrib[key]) for key in ("cx", "cy")):
            raise _InvalidDocument()
        width, height = (int(extent.attrib[key]) / 12700 for key in ("cx", "cy"))
    if not _picture_part(name, folder) or min(width, height) < 1:
        raise _InvalidDocument()
    fmt = "PNG" if name.lower().endswith(".png") else "JPEG"
    raw = read_member(package, ("word/" if folder == "media" else "") + name, 16 * 1024 * 1024)
    return InlinePicture(raw, fmt, width, height)


def _inline_frames(node: Element, odt: bool) -> Iterator[Element]:
    # Never select pictures from notes, deleted runs or floating text boxes.
    for child in node if odt else _word_children(node):
        if odt and child.tag in {_TEXT + "span", _TEXT + "a", _DRAW + "a", _CONTROL}:
            yield from _inline_frames(child, odt)
        elif odt and child.tag == _DRAW + "frame":
            if (
                child.get(_TEXT + "anchor-type") == "as-char"
                and child.get(_DRAW + "display") != "none"
                and _child(child, _DRAW + "image") is not None
            ):
                yield child
        elif not odt and child.tag == _WORD + "r":
            for item in child:
                if item.tag != _WORD + "drawing":
                    continue
                frame = _child(item, _WP + "inline")
                if frame is not None and next(frame.iter(_PIC + "pic"), None) is not None:
                    yield frame


def _body_blocks(
    body: Element, odt: bool, breaks: set[str], headings: set[str]
) -> Iterator[Paragraph | list[str] | Element]:
    for item in body if odt else _word_children(body):
        if item.tag == (_TABLE + "table" if odt else _WORD + "tbl"):
            yield from _table_rows(item, odt)
        elif odt and item.tag in _ODF_BLOCKS and not _odf_hidden(item):
            yield from _body_blocks(item, odt, breaks, headings)
        elif odt and item.tag in {_TEXT + "p", _TEXT + "h"} and not _odf_hidden(item):
            yield Paragraph(
                _odf_paragraph(item, page_breaks=True),
                heading=item.tag == _TEXT + "h",
                new_page=item.get(_TEXT + "style-name", "") in breaks,
            )
            yield from _inline_frames(item, odt)
        elif not odt and item.tag == _WORD + "p":
            yield _word_paragraph(item, headings)
            yield from _inline_frames(item, odt)
        elif odt:
            _odf_unread(item)
        else:
            _word_unread(item)


def word_blocks(data: bytes, odt: bool) -> Iterator[Paragraph | list[str] | InlinePicture]:
    """Only traverse the body. Headers, notes, text boxes and comments stay out."""
    with office_package(data, "text" if odt else "") as package:
        root = _xml(package, "content.xml" if odt else "word/document.xml")
        if root.tag != (_OFFICE + "document-content" if odt else _WORD + "document"):
            raise _InvalidDocument()
        # `w:webHidden` hides nothing on paper: Word writes it in every table of contents.
        if any(
            node.tag == _TEXT + "hidden-text"
            or (node.tag == _STYLE + "text-properties" and node.get(_TEXT + "display") == "none")
            or (
                node.tag == _WORD + "vanish"
                and node.get(_WORD + "val") not in {"0", "false", "off"}
            )
            for node in root.iter()
        ):
            raise _InvalidDocument()
        body = _child(root, (_OFFICE if odt else _WORD) + "body")
        breaks: set[str] = set()
        if odt and body is not None:
            body = _child(body, _OFFICE + "text")
            for style in root.iter(_STYLE + "style"):
                prop = _child(style, _STYLE + "paragraph-properties")
                if prop is not None and prop.get(_BREAK_BEFORE) == "page":
                    breaks.add(style.attrib[_STYLE + "name"])
        if body is None:
            raise _InvalidDocument()
        links: dict[str, str] = {}
        pictures = 0
        headings = set() if odt else _word_headings(package)
        for block in _body_blocks(body, odt, breaks, headings):
            if isinstance(block, Element):
                if not pictures:
                    if odt:
                        _reject_odf_crop(package, root)
                    else:
                        links = _relationships(package, "word/_rels/document.xml.rels", "image")
                pictures += 1
                if pictures > 100:
                    raise OverflowError
                yield _inline_picture(package, block, links)
            else:
                yield block
