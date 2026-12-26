"""Convert an allow-listed fragment to paginated, selectable text without a browser."""

from __future__ import annotations

import base64
import io
import os
import re
from collections.abc import Iterator
from html import escape
from html.parser import HTMLParser

import pikepdf
from PySide6.QtCore import QBuffer, QIODevice, QMarginsF, QRectF, QSizeF, QUrl
from PySide6.QtGui import (
    QGuiApplication,
    QImage,
    QPageLayout,
    QPageSize,
    QPainter,
    QPdfWriter,
    QTextDocument,
)

from priveopdf.engine.creation_text import _InvalidDocument
from priveopdf.engine.pdf_creation import _rgb_pixels
from priveopdf.engine.pdf_photocopy import MAX_PAGES
from priveopdf.utils import keep_c_numeric_locale

_APP = None
_BLOCKS = {"article", "section", "main", "footer", "header", "aside", "nav", "figure", "figcaption"}
_TAGS = {
    "p",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "div",
    "blockquote",
    "pre",
    "code",
    "small",
    "li",
    "ol",
    "ul",
    "table",
    "tr",
    "th",
    "td",
    "b",
    "i",
    "u",
    "s",
    "em",
    "strong",
    "sub",
    "sup",
    "span",
    "center",
    "address",
    "dl",
    "dt",
    "dd",
}
_SKIP = {"html", "head", "title", "thead", "tbody", "tfoot", "style"}
_VOID = {"br", "hr", "meta", "img"}
_ALIAS = {"body": "div", **dict.fromkeys(_BLOCKS, "div"), "a": "span", "mark": "span", "del": "s"}
_SPACE = r"(?:0|(?:[0-9]|[1-4][0-9])(?:px|pt))"
_COLOR = r"(?:#(?:[a-f0-9]{3}|[a-f0-9]{6})|[a-z]{3,20})"
_DIMENSION = r"(?:[1-9][0-9]{0,3}(?:px|pt)?|(?:100|[1-9][0-9]?)%)"
_SELECTOR = r"(?:[a-z][a-z0-9-]{0,24})?(?:[.#][a-zA-Z][a-zA-Z0-9_-]{0,48})?"
_MAX_IMAGES = 32
_MAX_PIXELS = 10_000_000
_MAX_COLUMNS = 12
_MIN_CELL_WIDTH = 8.0
# These are inputs to our own layout, never copied as CSS into Qt.
_FLOW = {
    "display",
    "grid-template-columns",
    "column-gap",
    "row-gap",
    "align-items",
    "align-self",
    "justify-content",
    "flex-wrap",
    "flex-grow",
    "flex-basis",
    "flex-direction",
    "width",
    "height",
    "max-width",
    "max-height",
}

_PROPERTIES = {
    "display": "grid|flex|inline-grid|inline-flex|block|inline|inline-block",
    "grid-template-columns": r"[a-z0-9.,() %\s-]{1,256}",
    "gap": rf"{_SPACE}(?:\s+{_SPACE})?",
    "column-gap": _SPACE,
    "row-gap": _SPACE,
    "justify-content": (
        "center|start|end|flex-start|flex-end|space-between|space-around|space-evenly"
    ),
    "flex-wrap": "wrap|nowrap",
    "flex-flow": r"(?:row\s+)?(?:wrap|nowrap)|(?:wrap|nowrap)\s+row",
    "flex-grow": r"[0-9]{1,2}",
    "flex-basis": rf"(?:{_DIMENSION}|0|0%|auto)",
    "align-items": "center|start|end|flex-start|flex-end|stretch",
    "align-self": "center|start|end|flex-start|flex-end|stretch|auto",
    "flex": rf"[0-9]{{1,2}}(?:\s+[01]\s+(?:{_DIMENSION}|0|0%|auto))?",
    "flex-direction": "row|column",
    "text-align": "left|right|center|justify",
    "font-weight": "bold|normal|[1-9]00",
    "font-size": r"(?:[6-9]|[1-5][0-9]|6[0-4])(?:pt|px)",
    "font-style": "italic|normal|oblique",
    "text-decoration": "underline|line-through|none",
    "color": _COLOR,
    "background-color": _COLOR,
    "font-family": "serif|sans-serif|monospace|helvetica|arial|courier|times new roman",
    "white-space": "normal|pre|pre-wrap|nowrap",
    "border-collapse": "collapse|separate",
    "border": rf"(?:[1-8](?:px|pt) (?:solid|dashed|dotted|double) {_COLOR}|none)",
    "text-indent": _SPACE,
    "line-height": r"(?:1[0-9][0-9]|200)%",
    "list-style-type": (
        "square|circle|disc|decimal|lower-alpha|upper-alpha|lower-roman|upper-roman"
    ),
    "page-break-before": "always|auto",
    "page-break-after": "always|auto",
    "vertical-align": "middle|top|bottom|super|sub",
    **dict.fromkeys(("margin", "padding"), rf"{_SPACE}(?: {_SPACE}){{0,3}}"),
    **{
        f"{name}-{side}": _SPACE
        for name in ("margin", "padding")
        for side in ("left", "right", "top", "bottom")
    },
    **dict.fromkeys(("width", "height", "max-width", "max-height"), _DIMENSION),
}


def _without_comments(text: str) -> str:
    # An unfinished comment consumes the rest of this declaration or sheet.
    return re.sub(r"/\*.*?(?:\*/|\Z)", "", text, flags=re.DOTALL)


def _styles(text: str) -> dict[str, str]:
    values = {}
    for declaration in text.lower().split(";"):
        key, _, value = declaration.partition(":")
        key, value = key.strip(), value.strip()
        if key in {"opacity", "visibility", "content-visibility"}:
            raise _InvalidDocument()
        if key == "display" and not re.fullmatch(_PROPERTIES[key], value):
            # Never turn hidden content into visible, selectable text.
            raise _InvalidDocument()
        if key in {"break-before", "break-after"} and value in {"page", "always", "auto"}:
            key = "page-" + key
            value = "auto" if value == "auto" else "always"
        if key in {"color", "background-color"}:
            rgb = re.fullmatch(r"rgb[(] *(\d{1,3}) *, *(\d{1,3}) *, *(\d{1,3}) *[)]", value)
            if rgb and all(int(channel) < 256 for channel in rgb.groups()):
                value = "#" + "".join(f"{int(channel):02x}" for channel in rgb.groups())
        if key in _PROPERTIES and re.fullmatch(_PROPERTIES[key], value):
            # Expand before combining rules so later longhands win in source order.
            if key == "gap":
                fields = value.split()
                values["row-gap"], values["column-gap"] = fields[0], fields[-1]
            elif key == "flex-flow":
                values["flex-direction"] = "row"
                values["flex-wrap"] = "wrap" if "wrap" in value.split() else "nowrap"
            elif key == "flex":
                fields = value.split()
                values["flex-grow"] = fields[0]
                values["flex-basis"] = fields[2] if len(fields) == 3 else "0"
            else:
                values[key] = value
    return values


def _length(value: str, extent: float) -> float:
    if not re.fullmatch(_DIMENSION, value):
        raise _InvalidDocument()
    if value.endswith("%"):
        return int(value[:-1]) * extent / 100
    if value.endswith("pt"):
        return float(value[:-2])
    return float(value.removesuffix("px")) * 0.75


def _image_size(
    w: int, h: int, area: QSizeF, fields: dict[str, str], styles: dict[str, str]
) -> tuple[int, int]:
    requested = []
    limits = [area.width() / w, (area.height() - 4) / h]
    for key, extent, pixels in (("width", area.width(), w), ("height", area.height(), h)):
        value = styles.get(key, fields.get(key, ""))
        if value and value != "auto":
            requested.append(_length(value, extent) / pixels)
        maximum = styles.get("max-" + key)
        if maximum:
            limits.append(_length(maximum, extent) / pixels)
    scale = min(*limits, min(requested, default=0.75))
    # Qt interprets HTML image sizes as CSS pixels (96 dpi), not PDF points.
    return max(1, int(w * scale / 0.75)), max(1, int(h * scale / 0.75))


def _number(value: str, default: int) -> int:
    match = re.match(r"\s*([+-]?[0-9]{1,9})(?![0-9])", value, re.ASCII)
    return int(match[1]) if match else default


def _inline(styles: dict[str, str]) -> str:
    return ";".join(f"{k}:{v}" for k, v in styles.items() if k not in _FLOW)


def _space(value: str) -> float:
    return 0.0 if value in {"0", "0px", "0pt"} else _length(value, 0)


def _image_box(width: float, height: float, cell: dict[str, str]) -> QSizeF:
    # CSS shorthand orders sides clockwise. A side rule overrides the shorthand.
    padding = cell.get("padding", "0").split()
    sides = [padding[i % len(padding)] for i in range(4)]
    if len(padding) == 3:
        sides[3] = sides[1]
    border = cell.get("border", "none").split()[0]
    edge = _space(border) if border != "none" else 0
    top, right, bottom, left = [
        _space(cell.get("padding-" + side, default)) + edge
        for side, default in zip(("top", "right", "bottom", "left"), sides, strict=True)
    ]
    # Qt rounds cell widths and image sizes separately.
    box = QSizeF(width - right - left - 2, height - top - bottom)
    if box.width() < 1 or box.height() < 5:
        raise _InvalidDocument()
    return box


def _grid_tracks(template: str, width: float, gap: float, items: int) -> list[str]:
    responsive = re.fullmatch(
        rf"repeat\(\s*(auto-fill|auto-fit)\s*,\s*minmax\(\s*({_DIMENSION})\s*,\s*1fr\s*\)\s*\)",
        template,
    )
    if responsive:
        minimum = _length(responsive[2], width)
        count = max(1, int((width - gap) / (minimum + gap)))
        if responsive[1] == "auto-fit":
            count = min(count, items)
        return ["1fr"] * min(count, _MAX_COLUMNS)

    # A zero minimum lets the content wrap in the cell, as in a plain fr track.
    template = re.sub(r"minmax\(\s*0\s*,\s*([1-9][0-9]?fr)\s*\)", r"\1", template)
    repeated = re.fullmatch(r"repeat\(\s*(\d{1,2})\s*,\s*([^()]+)\)", template)
    tracks = repeated[2].split() * int(repeated[1]) if repeated else template.split()
    if not 1 <= len(tracks) <= _MAX_COLUMNS:
        raise _InvalidDocument()
    return tracks


def _widths(tracks: list[str], available: float) -> list[float]:
    fixed = []
    weights = []
    for track in tracks:
        fractional = re.fullmatch(r"([1-9][0-9]?)fr", track)
        fixed.append(0 if fractional else _length(track, available))
        weights.append(int(fractional[1]) if fractional else 0)
    space = available - sum(fixed)
    if space < -0.01 or (sum(weights) and space <= 0):
        raise _InvalidDocument()
    unit = space / (sum(weights) or 1)
    return [width or weight * unit for width, weight in zip(fixed, weights, strict=True)]


def _justify(justify: str, count: int, extra: float) -> tuple[float, float, float]:
    """Additional space before, between and after the items on one line."""
    if justify == "center":
        return extra / 2, 0, extra / 2
    if justify in {"end", "flex-end"}:
        return extra, 0, 0
    if justify == "space-between" and count > 1:
        return 0, extra / (count - 1), 0
    if justify == "space-evenly":
        share = extra / (count + 1)
        return share, share, share
    if justify == "space-around":
        share = extra / count
        return share / 2, share, share / 2
    return 0, 0, extra


class _Columns:
    """Lay out a grid or Flexbox lines using Qt's paginated text tables."""

    def __init__(self, depth: int, style: dict[str, str]) -> None:
        self.depth = depth
        self.style = style
        self.items: list[tuple[int, dict[str, str]]] = []
        self.images: dict[int, tuple[int, dict[str, str], dict[str, str]]] = {}

    def _flex_lines(
        self, area: QSizeF, gap: float, images: list[QImage]
    ) -> Iterator[list[tuple[float, int]]]:
        wrap = self.style.get("flex-wrap") == "wrap"
        # On a single line, percentages share the width left after all gaps.
        width = area.width() if wrap else area.width() - gap * (len(self.items) - 1)
        if width < _MIN_CELL_WIDTH:
            raise _InvalidDocument()
        line: list[tuple[float, int]] = []
        used = 0.0
        for pos, style in self.items:
            basis = style.get("flex-basis", "auto")
            if pos in self.images:
                # A direct image is itself the item. Resolve its percentages here,
                # not again inside the resulting cell as for a nested image.
                index, fields, css = self.images[pos]
                image = images[index - 1]
                if basis not in ("auto", "0", "0%"):
                    css = {**css, "width": basis}
                pixels, _ = _image_size(
                    image.width(), image.height(), QSizeF(width, area.height()), fields, css
                )
                if basis == "auto":
                    basis = str(pixels)
                self.images[pos] = (index, {}, {"width": str(pixels)})
            elif basis == "auto":
                basis = style.get("width", "")
            grow = int(style.get("flex-grow", "0" if basis else "1"))
            size = 0.0 if basis in ("", "0", "0%") else _length(basis, width)
            # Reserve a minimum for items with no basis when packing a line.
            demand = max(size, _MIN_CELL_WIDTH)
            if wrap and line and (len(line) == _MAX_COLUMNS or used + gap + demand > width):
                yield line
                line, used = [], 0.0
            if len(line) >= _MAX_COLUMNS:
                raise _InvalidDocument()
            size = min(width, size) if wrap else size
            used += demand + (gap if line else 0)
            line.append((size, grow))
        if line:
            yield line

    def _cell(
        self,
        parts: list[str],
        images: list[QImage],
        i: int,
        width: float,
        area: QSizeF,
    ) -> list[str]:
        if width < _MIN_CELL_WIDTH:
            raise _InvalidDocument()
        start, style = self.items[i]
        align = style.get("align-self", "auto")
        if align == "auto":
            align = self.style.get("align-items", "start")
        vertical = (
            "middle" if align == "center" else "bottom" if align in {"end", "flex-end"} else "top"
        )
        cell = {"vertical-align": vertical}
        for key in style:
            if key.startswith("padding") or key in {"background-color", "border"}:
                cell[key] = style[key]
        result = [f'<td width="{100 * width / area.width():.4f}%" style="{_inline(cell)}">']
        end = self.items[i + 1][0] if i + 1 < len(self.items) else len(parts)
        for pos in range(start, end):
            if pos in self.images:
                index, fields, css = self.images[pos]
                box = _image_box(width, area.height(), cell)
                parts[pos] = _image_tag(index, images[index - 1], box, fields, css)
            result.append(parts[pos])
        result.append("</td>")
        return result

    def _flex(self, parts: list[str], area: QSizeF, images: list[QImage], gap: float) -> list[str]:
        width = area.width()
        vertical = round(_space(self.style.get("row-gap", "0")) / 0.75)
        justify = self.style.get("justify-content", "start")
        result = []
        i = 0
        for line in self._flex_lines(area, gap, images):
            n = len(line)
            remaining = width - sum(base for base, _ in line) - gap * (n - 1)
            if remaining < -0.01:
                raise _InvalidDocument()
            total = sum(grow for _, grow in line)
            left, extra, right = _justify(justify, n, 0 if total else remaining)
            # Qt shares column widths across table rows. Each flex line needs
            # its own table, including the final, often incomplete, line.
            result.append(
                '<table width="100%" cellspacing="0" cellpadding="0" '
                f'style="margin-top:{vertical if i else 0}px"><tr>'
            )
            for j, (base, grow) in enumerate(line):
                before = gap + extra if j else left
                if before >= 0.5:
                    result.append(f'<td width="{100 * before / width:.4f}%"></td>')
                size = base + remaining * grow / (total or 1)
                result.extend(self._cell(parts, images, i, size, area))
                i += 1
            if right >= 0.5:
                result.append(f'<td width="{100 * right / width:.4f}%"></td>')
            result.append("</tr></table>")
        return result

    def layout(self, parts: list[str], area: QSizeF, images: list[QImage]) -> None:
        if not self.items:
            return
        gap = _space(self.style.get("column-gap", "0"))
        grid = self.style["display"].endswith("grid")
        if not grid and self.style.get("flex-direction") != "column":
            parts[self.items[0][0] :] = self._flex(parts, area, images, gap)
            return
        spacing = round((gap if grid else _space(self.style.get("row-gap", "0"))) / 0.75)
        tracks = (
            _grid_tracks(
                self.style.get("grid-template-columns", "1fr"),
                area.width(),
                spacing * 0.75,
                len(self.items),
            )
            if grid
            else ["1fr"]
        )
        # Qt also reserves one inter-cell space on each outer edge.
        available = area.width() - 0.75 * spacing * (len(tracks) + 1)
        widths = _widths(tracks, available)
        if min(widths) < _MIN_CELL_WIDTH:
            raise _InvalidDocument()
        inner = QSizeF(available, area.height() - 1.5 * spacing)
        result = [f'<table border="0" cellspacing="{spacing}" cellpadding="0" width="100%">']
        for i in range(len(self.items)):
            col = i % len(widths)
            if not col:
                result.append("<tr>")
            result.extend(self._cell(parts, images, i, widths[col], inner))
            if col == len(widths) - 1 or i == len(self.items) - 1:
                result.append("</tr>")
        result.append("</table>")
        parts[self.items[0][0] :] = result


def _image_tag(
    index: int, image: QImage, box: QSizeF, fields: dict[str, str], styles: dict[str, str]
) -> str:
    size = _image_size(image.width(), image.height(), box, fields, styles)
    return f'<img src="priveopdf:image{index}" width="{size[0]}" height="{size[1]}">'


class _StaticHtml(HTMLParser):
    """Rebuild markup from known tags and typed attributes, never copy source HTML."""

    def __init__(self, area: QSizeF | None = None) -> None:
        super().__init__()
        self.stack: list[str] = []
        self.parts: list[str] = []
        self.nodes = 0
        self.rules: list[tuple[int, str, str, bool, dict[str, str]]] = []
        self.scope: list[set[str]] = []
        self.area = area or QSizeF(500, 750)
        self.images: list[QImage] = []
        self.pixels = 0
        self.css_length = 0
        self.cells = 0
        self.columns: _Columns | None = None
        # Tag that continues each open list, empty for bullets, and its next number.
        self.lists: list[tuple[str, int]] = []

    def _stylesheet(self, data: str) -> None:
        self.css_length += len(data)
        if self.css_length > 32768:
            raise OverflowError
        # Only class, id and tag selectors, optionally under one parent or
        # ancestor. Neither the stylesheet nor any unrecognised values reach Qt.
        print_rule = True
        for rule in _without_comments(data).split("}"):
            if not rule.strip():
                print_rule = True
                continue
            selectors, _, body = rule.partition("{")
            condition = selectors.strip().lower().split()
            if condition and condition[0] == "@media":
                print_rule = condition[1:] in (["print"], ["all"])
                selectors, _, body = body.partition("{")
            styles = _styles(body)
            if not print_rule:
                continue
            for item in selectors.split(","):
                parts = item.replace(">", " ").split()
                if not 1 <= len(parts) <= 2 or not all(re.fullmatch(_SELECTOR, p) for p in parts):
                    continue
                if len(self.rules) >= 128:
                    raise OverflowError
                weight = (
                    100 * item.count("#")
                    + 10 * item.count(".")
                    + sum(p[0].isalpha() for p in parts)
                )
                parent = parts[0] if len(parts) == 2 else ""
                self.rules.append((weight, parts[-1], parent, ">" in item, styles))
        self.rules.sort(key=lambda rule: rule[0])

    def _selectors(self, tag: str, fields: dict[str, str]) -> set[str]:
        classes = fields.get("class", "").split()
        if len(classes) > 32:
            raise OverflowError
        keys = {tag}
        for key in ("#" + fields.get("id", ""), *("." + name for name in classes)):
            if 1 < len(key) <= 50:
                keys.update((key, tag + key))
        return keys

    def _image(self, fields: dict[str, str], styles: dict[str, str]) -> None:
        if len(self.images) >= _MAX_IMAGES:
            raise OverflowError
        prefix, _, encoded = fields.get("src", "").partition(",")
        fmt = {"data:image/png;base64": "PNG", "data:image/jpeg;base64": "JPEG"}.get(prefix.lower())
        if not fmt or not encoded or "srcset" in fields:
            raise _InvalidDocument()
        data = base64.b64decode("".join(encoded.split()), validate=True)
        w, h, pixels = _rgb_pixels(data, fmt, (_MAX_PIXELS - self.pixels) * 3)
        self.pixels += w * h
        # Never give Qt the original URI, compressed payload or metadata.
        self.images.append(QImage(pixels, w, h, w * 3, QImage.Format.Format_RGB888).copy())
        index = len(self.images)
        if self.columns:
            # Size against the final cell, including for images inside a paragraph.
            self.columns.images[len(self.parts)] = (index, fields, styles)
            self.parts.append("")
        else:
            self.parts.append(_image_tag(index, self.images[-1], self.area, fields, styles))

    def handle_decl(self, decl: str) -> None:
        if decl.lower().split() != ["doctype", "html"]:
            raise _InvalidDocument()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.nodes += 1
        if self.nodes > 12000 or len(self.stack) >= 48 or len(attrs) > 80:
            raise OverflowError
        if any(k in {"hidden", "http-equiv"} or k.startswith("on") for k, _ in attrs):
            raise _InvalidDocument()
        inline = {}
        for key, value in attrs:
            if key == "style":
                # Reject hidden content even in a duplicate style attribute.
                inline = _styles(_without_comments(value or ""))
        name = _ALIAS.get(tag, tag)
        if name not in _TAGS | _SKIP | _VOID:
            raise _InvalidDocument()
        fields = {k: v or "" for k, v in attrs}
        keys = self._selectors(tag, fields)
        parents = self.scope
        if tag not in _VOID:
            self.stack.append(tag)
            self.scope.append(keys)
            parents = self.scope[:-1]
        if name in _SKIP or name == "meta" or "head" in self.stack or "title" in self.stack:
            return
        if name == "table" and (self.columns or self.stack.count("table") > 1):
            raise _InvalidDocument()
        if name in {"td", "th"}:
            self.cells += 1
            if self.cells > 4000:
                raise OverflowError
        styles: dict[str, str] = {}
        for _, selector, ancestor, direct, css in self.rules:
            if selector not in keys:
                continue
            if not ancestor or any(ancestor in p for p in (parents[-1:] if direct else parents)):
                styles.update(css)
        if tag == "mark":
            styles["background-color"] = "#fff099"
        align = fields.get("align", "").lower()
        if re.fullmatch(_PROPERTIES["text-align"], align):
            styles["text-align"] = align
        styles.update(inline)
        if styles.get("display", "").endswith(("grid", "flex")):
            if self.columns or "table" in self.stack or name != "div":
                raise _InvalidDocument()
            self.columns = _Columns(len(self.stack), styles)
        elif self.columns and len(parents) == self.columns.depth:
            self._item(styles)
        if tag == "img":
            self._image(fields, styles)
            return
        safe = _inline(styles)
        extra = (
            ' border="1" cellspacing="0" cellpadding="4" width="100%"' if name == "table" else ""
        )
        if name in {"td", "th"}:
            for attr in ("colspan", "rowspan"):
                value = fields.get(attr, "1")
                if not re.fullmatch(r"[1-9]|1[0-6]", value):
                    raise _InvalidDocument()
                if value != "1":
                    extra += f' {attr}="{value}"'
        if name in {"ol", "ul"}:
            extra += self._list(name, fields, styles)
        elif name == "li" and self.lists and self.lists[-1][0]:
            again, expected = self.lists[-1]
            number = _number(fields.get("value", ""), expected)
            if number != expected:
                # Qt ignores the value of an item: go on in a list that starts there.
                self.parts.append(f'</ol>{again} start="{number}">')
            self.lists[-1] = again, number + 1
        self.parts.append(f'<{name} style="{safe}"{extra}>')

    def _list(self, name: str, fields: dict[str, str], styles: dict[str, str]) -> str:
        if name == "ul":
            self.lists.append(("", 1))
            return ""
        kind = fields.get("type", "")
        # For Qt, unlike a browser, this attribute wins over the style.
        known = kind in {"1", "a", "A", "i", "I"} and "list-style-type" not in styles
        extra = f' type="{kind}"' if known else ""
        same_page = {k: v for k, v in styles.items() if not k.startswith("page-break")}
        number = _number(fields.get("start", ""), 1)
        self.lists.append((f'<ol style="{_inline(same_page)}"{extra}', number))
        return f'{extra} start="{number}"'

    def _item(self, styles: dict[str, str]) -> None:
        self.cells += 1
        if self.cells > 4000:
            raise OverflowError
        if self.columns:
            self.columns.items.append((len(self.parts), styles))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in _VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if not self.stack or self.stack.pop() != tag:
            raise _InvalidDocument()
        self.scope.pop()
        if self.columns and len(self.stack) < self.columns.depth:
            self.columns.layout(self.parts, self.area, self.images)
            self.columns = None
        if tag not in _SKIP and "head" not in self.stack and "title" not in self.stack:
            if tag in {"ol", "ul"}:
                self.lists.pop()
            self.parts.append(f"</{_ALIAS.get(tag, tag)}>")

    def handle_data(self, data: str) -> None:
        if self.stack and self.stack[-1] == "style":
            self._stylesheet(data)
            return
        if "head" not in self.stack and "title" not in self.stack:
            if self.columns and len(self.stack) == self.columns.depth:
                if not data.strip():
                    return
                self._item({})
            self.parts.append(escape(data, quote=False))

    def sanitized(self, data: bytes) -> str:
        try:
            self.feed(data.decode("utf-8-sig"))
            self.close()
        except (ValueError, AssertionError):
            raise _InvalidDocument() from None
        if not self.nodes or self.stack:
            raise _InvalidDocument()
        return "".join(self.parts)


class _Document(QTextDocument):
    def loadResource(self, type: int, name: QUrl) -> object:  # noqa: N802
        # Even if support for an additional tag is added, it cannot fetch files.
        return None


def add_html_pages(
    pdf: pikepdf.Pdf, data: bytes, dimensions: tuple[float, float], margin: float
) -> None:
    global _APP
    width, height = dimensions
    area = QSizeF(width - 2 * margin, height - 2 * margin)
    parser = _StaticHtml(area)
    html = parser.sanitized(data)
    if QGuiApplication.instance() is None:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        _APP = QGuiApplication([])
        keep_c_numeric_locale()
    document = _Document()
    for index, image in enumerate(parser.images, 1):
        document.addResource(
            QTextDocument.ResourceType.ImageResource, QUrl(f"priveopdf:image{index}"), image
        )
    document.setDocumentMargin(0)
    document.setDefaultStyleSheet("body, p {font-size:11pt} th {background-color:#e5eaf2}")
    document.setHtml(html)
    if not document.toPlainText().strip():
        raise _InvalidDocument()
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    writer = QPdfWriter(buf)
    writer.setResolution(72)
    writer.setPageSize(
        QPageSize(
            QSizeF(width, height), QPageSize.Unit.Point, "PDF", QPageSize.SizeMatchPolicy.ExactMatch
        )
    )
    writer.setPageMargins(QMarginsF(), QPageLayout.Unit.Point)
    document.documentLayout().setPaintDevice(writer)
    document.setPageSize(area)
    pages = document.pageCount()
    if not 1 <= pages <= MAX_PAGES:
        raise OverflowError
    if document.size().width() > area.width() + 1:
        raise _InvalidDocument()
    painter = QPainter(writer)
    try:
        if not painter.isActive():
            raise _InvalidDocument()
        for number in range(pages):
            if number and not writer.newPage():
                raise _InvalidDocument()
            offset = number * area.height()
            painter.save()
            painter.translate(margin, margin - offset)
            clip = QRectF(0, offset, area.width(), area.height())
            painter.setClipRect(clip)
            document.drawContents(painter, clip)
            painter.restore()
    finally:
        painter.end()
    buf.close()
    with pikepdf.open(io.BytesIO(buf.data().data()), attempt_recovery=False) as rendered:
        if len(rendered.pages) != pages or any(p.obj.get("/Annots") for p in rendered.pages):
            raise _InvalidDocument()
        for page in rendered.pages:
            if "/Annots" in page.obj:
                del page.obj["/Annots"]
        pdf.pages.extend(rendered.pages)
