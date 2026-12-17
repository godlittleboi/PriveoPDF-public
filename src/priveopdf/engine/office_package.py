"""Small, self-contained Office Open XML packages. All extracted values are literal."""

from __future__ import annotations

import re
import zipfile
from itertools import pairwise
from xml.sax.saxutils import escape

from priveopdf.engine.text_layout import RuledTable, TextBox, TextRows

_SCHEMA = "http://schemas.openxmlformats.org"
_R = f"{_SCHEMA}/officeDocument/2006/relationships"
_P = f"{_SCHEMA}/presentationml/2006/main"
_W = f"{_SCHEMA}/wordprocessingml/2006/main"
_X = f"{_SCHEMA}/spreadsheetml/2006/main"
_A = f"{_SCHEMA}/drawingml/2006/main"
_NAMES = f'xmlns:p="{_P}" xmlns:a="{_A}" xmlns:r="{_R}"'
_GROUP = (
    '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
    '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
    '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
)


def _literal(value: str) -> str:
    # Escape Office's own encoded-unicode syntax, as well as XML markup.
    return escape(re.sub(r"_(?=[xX][0-9a-fA-F]{4}_)", "_x005F_", value))


def _paragraph(text: str, properties: str, size: int) -> str:
    content = '</w:t><w:tab/><w:t xml:space="preserve">'.join(
        escape(field) for field in text.split("\t")
    )
    return (
        f'<w:p><w:pPr>{properties}</w:pPr><w:r><w:rPr><w:sz w:val="{size}"/></w:rPr>'
        f'<w:t xml:space="preserve">{content}</w:t></w:r></w:p>'
    )


def _word_widths(lines: list[str], rows: TextRows) -> list[int]:
    """Estimate Word grid columns in twips, matching non-empty fields by order."""
    count = 1 + lines[0].count("\t")
    starts = [float("inf")] * count
    widths = [24.0] * count
    if not rows:
        return []
    for line, row in zip(lines, rows, strict=True):
        indices = [i for i, text in enumerate(line.split("\t")) if text]
        if len(indices) != len(row):
            return []
        for index, box in zip(indices, row, strict=True):
            starts[index] = min(starts[index], box.x)
            widths[index] = max(widths[index], box.width + 12)
    if float("inf") in starts:
        return []
    for index in range(count - 1):
        widths[index] = max(widths[index], starts[index + 1] - starts[index])
    return [round(w * 20) for w in widths]


def _word_table(lines: list[str], rows: TextRows, table: RuledTable | None = None) -> str:
    columns = lines[0].count("\t") + 1
    border = "".join(
        f'<w:{side} w:val="single" w:sz="4" w:color="auto"/>'
        for side in ("top", "left", "bottom", "right", "insideH", "insideV")
    )
    widths = [20 * (b - a) for a, b in pairwise(table.x)] if table else _word_widths(lines, rows)
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths) or "<w:gridCol/>" * columns
    result = [
        '<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/>'
        f"<w:tblBorders>{border}</w:tblBorders></w:tblPr><w:tblGrid>{grid}</w:tblGrid>"
    ]
    total = sum(widths)
    for i, line in enumerate(lines):
        row_height = ""
        if table:
            twips = min(8000, 20 * (table.y[i + 1] - table.y[i]))
            row_height = f'<w:trHeight w:val="{twips}" w:hRule="atLeast"/>'
            size = min(72, max(14, round(2 * table.font_size)))
        else:
            size = min(72, max(14, round(2.4 * max(b.height for b in rows[i])))) if rows else 20
        result.append(f"<w:tr><w:trPr><w:cantSplit/>{row_height}</w:trPr>")
        for col, cell in enumerate(line.split("\t")):
            span = 1
            merge = ""
            if table:
                r, c = table.origins[i][col]
                if c != col:
                    continue
                height, span = table.spans[r, c]
                if span > 1:
                    merge += f'<w:gridSpan w:val="{span}"/>'
                if height > 1:
                    merge += '<w:vMerge w:val="restart"/>' if r == i else "<w:vMerge/>"
            props = ""
            if widths:
                pct = round(5000 * sum(widths[col : col + span]) / total)
                props = f'<w:tcPr><w:tcW w:w="{pct}" w:type="pct"/>{merge}</w:tcPr>'
            paragraphs = "".join(
                _paragraph(part, '<w:spacing w:after="0"/>', size) for part in cell.split("\n")
            )
            result.append("<w:tc>" + props + paragraphs + "</w:tc>")
        result.append("</w:tr>")
    return "".join(result) + "</w:tbl>"


def _table_groups(tables: tuple[RuledTable, ...]) -> list[list[RuledTable]]:
    """Only align neighbours with a common top edge and no intervening prose."""
    groups: list[list[RuledTable]] = []
    for table in tables:
        if (
            groups
            and groups[-1][-1].stop == table.start
            and abs(groups[-1][0].y[0] - table.y[0]) <= 2
            and table.x[0] > groups[-1][-1].x[-1]
        ):
            groups[-1].append(table)
        else:
            groups.append([table])
    return groups


def _word_grids(group: list[RuledTable]) -> str:
    grids = [_word_table(["\t".join(cells) for cells in t.cells], [], t) for t in group]
    if len(grids) == 1:
        return grids[0]
    # One borderless layout row keeps the native tables independently editable.
    widths = [20 * (t.x[-1] - t.x[0]) for t in group]
    total = sum(widths)
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    cells = "".join(
        f'<w:tc><w:tcPr><w:tcW w:w="{round(5000 * w / total)}" w:type="pct"/></w:tcPr>'
        f"{content}<w:p/></w:tc>"
        for w, content in zip(widths, grids, strict=True)
    )
    return (
        '<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblLayout w:type="fixed"/>'
        f"</w:tblPr><w:tblGrid>{grid}</w:tblGrid><w:tr>{cells}</w:tr></w:tbl>"
    )


def word_paragraphs(
    lines: list[str], first: bool, rows: TextRows, tables: tuple[RuledTable, ...] = ()
) -> str:
    grids = {group[0].start: group for group in _table_groups(tables)}
    result = []
    index = 0
    left = min((row[0].x for row in rows), default=0)
    previous_bottom = 0.0
    while index < len(lines):
        br = "<w:pageBreakBefore/>" if not first and index == 0 else ""
        if group := grids.get(index):
            if br:
                result.append(_paragraph("", br, 2))
            result.append(_word_grids(group))
            previous_bottom = max(previous_bottom, *(t.y[-1] for t in group))
            index = group[-1].stop
            continue
        line = lines[index]
        tabs = line.count("\t")
        end = index + 1
        while tabs and end < len(lines) and end not in grids and lines[end].count("\t") == tabs:
            end += 1
        if end > index + 1:
            if br:
                result.append(_paragraph("", br, 2))
            result.append(_word_table(lines[index:end], rows[index:end]))
        else:
            size = 22
            if rows:
                box = rows[index][0]
                size = min(96, max(14, round(2.4 * box.height)))
                indent = min(6000, round(20 * (box.x - left)))
                gap = min(1440, max(0, round((box.y - previous_bottom - 4) * 20))) if index else 0
                br += f'<w:spacing w:before="{gap}" w:after="0"/><w:ind w:left="{indent}"/>'
            result.append(_paragraph(line, br, size))
        if rows:
            # A margin note can share the table's vertical extent. Do not
            # repeat that space when flowing the next paragraph below it.
            previous_bottom = max(previous_bottom, *(b.y + b.height for b in rows[end - 1]))
        index = end
    return "".join(result)


def _column_name(index: int) -> str:
    name = ""
    while index:
        index, letter = divmod(index - 1, 26)
        name = chr(65 + letter) + name
    return name


def sheet_layout(
    lines: list[str], tables: tuple[RuledTable, ...]
) -> tuple[list[str], str, dict[int, int], set[tuple[int, int]]]:
    result = []
    heights = {}
    start = 0
    merges = []
    unbordered: set[tuple[int, int]] = set()
    for group in _table_groups(tables):
        result.extend(lines[start : group[0].start])
        rows: list[list[str]] = [[] for _ in range(max(len(t.cells) for t in group))]
        for table in group:
            offset = len(rows[0]) + (1 if rows[0] else 0)
            for (r, c), (height, width) in table.spans.items():
                if height == width == 1:
                    continue
                row = len(result) + r
                a = f"{_column_name(offset + c + 1)}{row + 1}"
                b = f"{_column_name(offset + c + width)}{row + height}"
                merges.append(f'<mergeCell ref="{a}:{b}"/>')
            for i, cells in enumerate(rows):
                row = len(result) + i
                if offset:
                    unbordered.add((row, offset - 1))
                    cells.append("")
                if i < len(table.cells):
                    heights[row] = max(heights.get(row, 0), table.y[i + 1] - table.y[i])
                    cells.extend(table.cells[i])
                else:
                    # Leave a gap below the shorter grid, not invented cells.
                    unbordered.update((row, offset + c) for c in range(len(table.x) - 1))
                    cells.extend([""] * (len(table.x) - 1))
        result.extend("\t".join(cells) for cells in rows)
        start = group[-1].stop
    result.extend(lines[start:])
    xml = f'<mergeCells count="{len(merges)}">{"".join(merges)}</mergeCells>' if merges else ""
    return result, xml, heights, unbordered


def _sheet_columns(lines: list[str], tables: tuple[RuledTable, ...]) -> str:
    # Excel shares column widths across the entire sheet, in character units.
    widths: dict[int, int] = {}
    for group in _table_groups(tables):
        offset = 1
        for table in group:
            for column, (left, right) in enumerate(pairwise(table.x), offset):
                widths[column] = max(widths.get(column, 10), min(90, round((right - left) / 5.5)))
            offset += len(table.x)  # one blank column between tables
    for line in lines:
        for column, field in enumerate(line.split("\t"), 1):
            widths[column] = max(
                widths.get(column, 10), min(90, max(map(len, field.split("\n"))) + 3)
            )
    return "".join(
        f'<col min="{column}" max="{column}" width="{width}" customWidth="1"/>'
        for column, width in sorted(widths.items())
    )


def spreadsheet_rows(
    lines: list[str],
    heights: dict[int, int] | None = None,
    unbordered: set[tuple[int, int]] | None = None,
) -> str:
    result = []
    for i, line in enumerate(lines):
        fields = line.split("\t")
        # Preserve literal values, including formula-like strings and leading
        # zeros. Only formatting depends on whether this is a row of cells.
        style = ' s="1"' if len(fields) > 1 else ""
        height = max(
            sum(max(1, (len(part) + 84) // 85) for part in field.split("\n")) for field in fields
        )
        points = max(heights.get(i, 0) if heights else 0, height * 16)
        extent = f' ht="{min(405, points)}" customHeight="1"' if style and points > 16 else ""
        result.append(f"<row{extent}>")
        for j, field in enumerate(fields):
            cell_style = "" if unbordered and (i, j) in unbordered else style
            result.append(
                f'<c t="inlineStr"{cell_style}><is><t xml:space="preserve">'
                + _literal(field)
                + "</t></is></c>"
            )
        result.append("</row>")
    return "".join(result)


def _sheet_styles() -> str:
    edges = "".join(
        f'<{edge} style="thin"><color rgb="FF75899B"/></{edge}>'
        for edge in ("left", "right", "top", "bottom")
    )
    basic = '<xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>'
    return (
        f'<styleSheet xmlns="{_X}"><fonts count="1"><font><sz val="11"/>'
        '<name val="Arial"/></font></fonts><fills count="2">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill></fills>'
        f'<borders count="2"><border/><border>{edges}</border></borders>'
        f'<cellStyleXfs count="1">{basic}</cellStyleXfs><cellXfs count="2">{basic}'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" '
        'applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>'
        '</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/>'
        "</cellStyles></styleSheet>"
    )


def _slide_blocks(rows: TextRows) -> TextRows:
    """Keep columns independent, group aligned lines of the same paragraph."""
    blocks: TextRows = []
    standalone = False
    for row in rows:
        if standalone and len(row) == 1:
            previous, box = blocks[-1][-1], row[0]
            if (
                abs(box.x - previous.x) < 2
                and 0.8 * previous.height <= box.height <= 1.25 * previous.height
                and 0.8 * previous.height <= box.y - previous.y <= 2.25 * previous.height
                and len(blocks[-1]) < 32
            ):
                blocks[-1].append(box)
                continue
        blocks.extend([box] for box in row)
        standalone = len(row) == 1
    return blocks


def _slide_line(box: TextBox, scale: float, spacing: float) -> str:
    size = max(100, min(40000, round(box.height * scale / 127 * 1.22)))
    advance = max(100, min(40000, round(spacing * scale / 127)))
    return (
        f'<a:p><a:pPr><a:lnSpc><a:spcPts val="{advance}"/></a:lnSpc></a:pPr>'
        f'<a:r><a:rPr sz="{size}"><a:latin typeface="Arial"/></a:rPr>'
        f"<a:t>{_literal(box.text)}</a:t></a:r></a:p>"
    )


def _slide_table(table: RuledTable, scale: float, left: int, top: int, shape: int) -> str:
    x, y = round(left + table.x[0] * scale), round(top + table.y[0] * scale)
    w, h = round((table.x[-1] - table.x[0]) * scale), round((table.y[-1] - table.y[0]) * scale)
    grid = "".join(f'<a:gridCol w="{round((b - a) * scale)}"/>' for a, b in pairwise(table.x))
    border = "".join(
        f'<a:ln{side} w="6350"><a:solidFill><a:srgbClr val="888888"/></a:solidFill></a:ln{side}>'
        for side in "LRTB"
    )
    result = [
        f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{shape}" name="Table {shape - 1}"/>'
        f'<p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr><p:xfrm><a:off x="{x}" y="{y}"/>'
        f'<a:ext cx="{w}" cy="{h}"/></p:xfrm><a:graphic>'
        f'<a:graphicData uri="{_SCHEMA}/drawingml/2006/table">'
        f"<a:tbl><a:tblPr/><a:tblGrid>{grid}</a:tblGrid>"
    ]
    size = max(100, min(40000, round(table.font_size * scale / 127)))
    for i, row in enumerate(table.cells):
        result.append(f'<a:tr h="{round((table.y[i + 1] - table.y[i]) * scale)}">')
        for j, value in enumerate(row):
            r, c = table.origins[i][j]
            height, width = table.spans[r, c]
            props = ""
            if height > 1:
                props += f' rowSpan="{height}"' if i == r else ' vMerge="1"'
            if width > 1:
                props += f' gridSpan="{width}"' if j == c else ' hMerge="1"'
            body = "".join(
                f'<a:p><a:r><a:rPr sz="{size}"/><a:t>{_literal(line)}</a:t></a:r></a:p>'
                for line in value.split("\n")
            )
            result.append(
                f"<a:tc{props}><a:txBody><a:bodyPr/><a:lstStyle/>{body}</a:txBody><a:tcPr>{border}</a:tcPr></a:tc>"
            )
        result.append("</a:tr>")
    return "".join(result) + "</a:tbl></a:graphicData></a:graphic></p:graphicFrame>"


def _slide_text(
    rows: TextRows, scale: float, left: int, top: int, tables: tuple[RuledTable, ...]
) -> str:
    shapes = []
    blocks: list[list[TextBox] | RuledTable] = []
    start = 0
    for table in tables:
        blocks.extend(_slide_blocks(rows[start : table.start]))
        blocks.append(table)
        start = table.stop
    blocks.extend(_slide_blocks(rows[start:]))
    for i, block in enumerate(blocks, 2):
        if isinstance(block, RuledTable):
            shapes.append(_slide_table(block, scale, left, top, i))
            continue
        box = block[0]
        x, y = round(left + box.x * scale), round(top + box.y * scale)
        w = max(1, round(max(b.x + b.width - box.x for b in block) * scale))
        h = max(1, round((block[-1].y - box.y + block[-1].height * 1.55) * scale))
        paragraphs = "".join(
            _slide_line(b, scale, b.y - block[j - 1].y if j else b.height * 1.3)
            for j, b in enumerate(block)
        )
        shapes.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="Text {i - 1}"/>'
            '<p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
            '<p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0">'
            f"<a:normAutofit/></a:bodyPr><a:lstStyle/>{paragraphs}</p:txBody></p:sp>"
        )
    return "".join(shapes)


class OfficePackage:
    def __init__(self, archive: zipfile.ZipFile) -> None:
        self.archive = archive
        self.types: list[str] = []
        self.links: list[tuple[str, str]] = []
        self.items: list[str] = []
        self.slide_size = (12192000, 6858000)
        self._section = ""

    def word_size(self, width: float, height: float) -> None:
        """Match the first page when it falls within ordinary Word paper sizes."""
        if min(width, height) >= 144 and max(width, height) <= 1584:
            orientation = "landscape" if width > height else "portrait"
            margin = round(20 * min(36, min(width, height) * 0.08))
            self._section = (
                f'<w:sectPr><w:pgSz w:w="{round(width * 20)}" w:h="{round(height * 20)}" '
                f'w:orient="{orientation}"/><w:pgMar w:top="{margin}" w:right="{margin}" '
                f'w:bottom="{margin}" w:left="{margin}" w:header="0" w:footer="0" '
                'w:gutter="0"/></w:sectPr>'
            )

    def _part(self, name: str, kind: str, data: str) -> None:
        self.types.append(
            f'<Override PartName="/{name}" '
            f'ContentType="application/vnd.openxmlformats-officedocument.{kind}+xml"/>'
        )
        self.archive.writestr(name, data)

    def _rels(self, path: str, links: list[tuple[str, str]]) -> None:
        entries = "".join(
            f'<Relationship Id="rId{i}" Type="{_R}/{kind}" Target="{target}"/>'
            for i, (kind, target) in enumerate(links, start=1)
        )
        self.archive.writestr(
            path,
            f'<Relationships xmlns="{_SCHEMA}/package/2006/relationships">'
            f"{entries}</Relationships>",
        )

    def sheet(
        self,
        page: int,
        data: str,
        lines: list[str],
        merges: str = "",
        tables: tuple[RuledTable, ...] = (),
    ) -> None:
        index = len(self.links) + 1
        name = f"worksheets/sheet{index}.xml"
        self.links.append(("worksheet", name))
        self.items.append(f'<sheet name="Page {page}" sheetId="{index}" r:id="rId{index}"/>')
        self._part(
            "xl/" + name,
            "spreadsheetml.worksheet",
            f'<worksheet xmlns="{_X}"><cols>{_sheet_columns(lines, tables)}</cols>'
            f"<sheetData>{data}</sheetData>{merges}</worksheet>",
        )

    def slide(
        self,
        page: int,
        width: float,
        height: float,
        image: bytes | None,
        rows: TextRows,
        tables: tuple[RuledTable, ...] = (),
    ) -> int:
        index = len(self.links) + 1
        name = f"slides/slide{index}.xml"
        media = f"media/page{index}.png"
        self.links.append(("slide", name))
        self.items.append(f'<p:sldId id="{255 + index}" r:id="rId{index}"/>')
        links = [("slideLayout", "../slideLayouts/blank.xml")]
        if image is not None:
            self.archive.writestr("ppt/" + media, image, compress_type=zipfile.ZIP_STORED)
            links.append(("image", "../" + media))
        self._rels(f"ppt/slides/_rels/slide{index}.xml.rels", links)
        if index == 1:
            scale = 12192000 / max(width, height)
            self.slide_size = max(914400, round(width * scale)), max(914400, round(height * scale))
        cx, cy = self.slide_size
        scale = min(cx / width, cy / height)
        w, h = round(width * scale), round(height * scale)
        content = (
            f'<p:pic><p:nvPicPr><p:cNvPr id="2" name="Page {page}"/>'
            '<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
            '<p:blipFill><a:blip r:embed="rId2"/><a:stretch><a:fillRect/></a:stretch>'
            "</p:blipFill><p:spPr><a:xfrm>"
            f'<a:off x="{(cx - w) // 2}" y="{(cy - h) // 2}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
            if image is not None
            else _slide_text(rows, scale, (cx - w) // 2, (cy - h) // 2, tables)
        )
        self._part(
            "ppt/" + name,
            "presentationml.slide",
            f'<p:sld {_NAMES}><p:cSld name="Page {page}"><p:spTree>{_GROUP}'
            f"{content}</p:spTree></p:cSld></p:sld>",
        )
        return len(content.encode("utf-8"))

    def _slide_master(self) -> None:
        self.links.append(("slideMaster", "slideMasters/master.xml"))
        self._rels(
            "ppt/slideMasters/_rels/master.xml.rels",
            [("slideLayout", "../slideLayouts/blank.xml"), ("theme", "../theme/theme.xml")],
        )
        self._rels(
            "ppt/slideLayouts/_rels/blank.xml.rels", [("slideMaster", "../slideMasters/master.xml")]
        )
        self._part(
            "ppt/slideLayouts/blank.xml",
            "presentationml.slideLayout",
            f'<p:sldLayout {_NAMES} type="blank"><p:cSld><p:spTree>{_GROUP}'
            "</p:spTree></p:cSld></p:sldLayout>",
        )
        self._part(
            "ppt/slideMasters/master.xml",
            "presentationml.slideMaster",
            f"<p:sldMaster {_NAMES}><p:cSld><p:spTree>{_GROUP}</p:spTree></p:cSld>"
            '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" '
            'accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" '
            'accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
            '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/>'
            "</p:sldLayoutIdLst></p:sldMaster>",
        )
        colors = (
            "dk1",
            "lt1",
            "dk2",
            "lt2",
            "accent1",
            "accent2",
            "accent3",
            "accent4",
            "accent5",
            "accent6",
            "hlink",
            "folHlink",
        )
        palette = "".join(
            f'<a:{name}><a:srgbClr val="{value}"/></a:{name}>'
            for name, value in zip(
                colors,
                (
                    "000000",
                    "FFFFFF",
                    "202124",
                    "F9F9F9",
                    "234B8A",
                    "126654",
                    "702063",
                    "CDA45D",
                    "04709A",
                    "35ACBA",
                    "0645AD",
                    "551A8B",
                ),
                strict=True,
            )
        )
        fonts = "".join(
            f'<a:{v}Font><a:latin typeface="Arial"/><a:ea typeface=""/>'
            f'<a:cs typeface=""/></a:{v}Font>'
            for v in ("major", "minor")
        )
        fill = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        lines = ('<a:ln w="12700">' + fill + "</a:ln>") * 3
        effects = "<a:effectStyle><a:effectLst/></a:effectStyle>" * 3
        self._part(
            "ppt/theme/theme.xml",
            "theme",
            f'<a:theme xmlns:a="{_A}" name="Default"><a:themeElements>'
            f'<a:clrScheme name="Default">{palette}</a:clrScheme>'
            f'<a:fontScheme name="Default">{fonts}</a:fontScheme>'
            f'<a:fmtScheme name="Default"><a:fillStyleLst>{fill * 3}</a:fillStyleLst>'
            f"<a:lnStyleLst>{lines}</a:lnStyleLst>"
            f"<a:effectStyleLst>{effects}</a:effectStyleLst>"
            f"<a:bgFillStyleLst>{fill * 3}</a:bgFillStyleLst></a:fmtScheme>"
            "</a:themeElements></a:theme>",
        )

    def finish(self, fmt: str) -> None:
        body = "".join(self.items)
        if fmt == "docx":
            main = "word/document.xml"
            self._part(
                main,
                "wordprocessingml.document.main",
                f'<w:document xmlns:w="{_W}"><w:body>{body}{self._section}</w:body></w:document>',
            )
        elif fmt == "xlsx":
            main = "xl/workbook.xml"
            self._part("xl/styles.xml", "spreadsheetml.styles", _sheet_styles())
            self.links.append(("styles", "styles.xml"))
            self._part(
                main,
                "spreadsheetml.sheet.main",
                f'<workbook xmlns="{_X}" xmlns:r="{_R}"><sheets>{body}</sheets></workbook>',
            )
            self._rels("xl/_rels/workbook.xml.rels", self.links)
        else:
            main = "ppt/presentation.xml"
            self._slide_master()
            self._part(
                main,
                "presentationml.presentation.main",
                f"<p:presentation {_NAMES}><p:sldMasterIdLst>"
                f'<p:sldMasterId id="2147483648" r:id="rId{len(self.links)}"/>'
                f"</p:sldMasterIdLst><p:sldIdLst>{body}</p:sldIdLst>"
                f'<p:sldSz cx="{self.slide_size[0]}" cy="{self.slide_size[1]}" type="custom"/>'
                '<p:notesSz cx="6858000" cy="9144000"/></p:presentation>',
            )
            self._rels("ppt/_rels/presentation.xml.rels", self.links)
        self._rels("_rels/.rels", [("officeDocument", main)])
        self.archive.writestr(
            "[Content_Types].xml",
            f'<Types xmlns="{_SCHEMA}/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.'
            'relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
            '<Default Extension="png" ContentType="image/png"/>' + "".join(self.types) + "</Types>",
        )
