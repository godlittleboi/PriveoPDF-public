"""Correct original text at unambiguous line origins without editing shared streams in place."""

from __future__ import annotations

import base64
import hashlib
import math
import re
import unicodedata
import zlib
from dataclasses import dataclass, replace
from decimal import Decimal
from itertools import pairwise
from typing import cast

import pikepdf
from pikepdf import Array, ContentStreamInstruction, Dictionary, Name, Stream, String

from priveopdf.domain.edits import INKS, TEXT_FONTS, Mark, TextChange
from priveopdf.domain.errors import PdfModError
from priveopdf.engine.pdf_cleanup import CleanupRefused, content_fingerprints
from priveopdf.engine.pdf_text_glyphs import FontMap, GlyphLine

_MAX_PAGE_BYTES = 2 * 1024 * 1024
_MAX_OPERATORS = 50_000
type Fingerprints = tuple[tuple[bytes, ...], ...]


class TextUnsupported(PdfModError):
    user_message = "Police ou mise en page incompatible."
    technical_code = "text_unsupported"


class TextMissing(PdfModError):
    user_message = "Passage introuvable ou fragmenté."
    technical_code = "text_missing"


class TextAmbiguous(PdfModError):
    user_message = "Le passage a plusieurs occurrences."
    technical_code = "text_ambiguous"


@dataclass(frozen=True, repr=False)
class _Run:
    index: int
    data: bytes
    font: str
    size: int | Decimal
    color: ContentStreamInstruction | None
    visible: bool
    stop: int
    joins: frozenset[int] = frozenset()
    glyphs: GlyphLine | None = None
    standard_spacing: bool = True
    # Points of the page per unit of the font size.
    scale: float = 1.0
    bounded: bool = False
    ctm: tuple[float, ...] = (1, 0, 0, 1, 0, 0)
    limit: float | None = None

    @property
    def text(self) -> str:
        if self.glyphs:
            return self.glyphs.text
        # The reader, which fills in the passage, shows a no-break space as a plain one.
        return self.data.decode("cp1252", "replace").replace("\xa0", " ")


def _decoded_length(stream: Stream, limit: int) -> int:
    if int(stream.get("/Length", 0)) > _MAX_PAGE_BYTES or stream.get("/DecodeParms") is not None:
        raise TextUnsupported()
    raw = stream.read_raw_bytes()
    encoding = stream.get("/Filter")
    filters = list(encoding) if isinstance(encoding, Array) else [encoding]
    if filters and filters[0] == Name.ASCII85Decode:
        if len(filters) > 1 and filters[1:] != [Name.FlateDecode]:
            raise TextUnsupported()
        # Common in generated invoices. Bound the intermediate data too, since
        # each "z" expands to four bytes before an optional deflate pass.
        encoded = raw.translate(None, b" \t\r\n\f\x00")
        if not encoded.endswith(b"~>"):
            raise TextUnsupported()
        payload = encoded[:-2]
        zeros = payload.count(b"z")
        size, tail = divmod(len(payload) - zeros, 5)
        length = 4 * (size + zeros) + max(0, tail - 1)
        if tail == 1 or length > _MAX_PAGE_BYTES or (len(filters) == 1 and length > limit):
            raise TextUnsupported()
        try:
            raw = base64.a85decode(payload, ignorechars=b"")
        except ValueError:
            raise TextUnsupported() from None
        filters.pop(0)
    if not filters or encoding is None:
        return len(raw)
    if filters != [Name.FlateDecode]:
        raise TextUnsupported()
    inflater = zlib.decompressobj()
    data = inflater.decompress(raw, limit + 1)
    if not inflater.eof or inflater.unused_data:
        raise TextUnsupported()
    return len(data)


def _instructions(page: pikepdf.Page) -> list[ContentStreamInstruction]:
    contents = page.obj.get("/Contents")
    if contents is None:
        raise TextMissing()
    streams = contents if isinstance(contents, Array) else (contents,)
    remaining = _MAX_PAGE_BYTES
    for stream in streams:
        if not isinstance(stream, Stream):
            raise TextUnsupported()
        remaining -= _decoded_length(stream, remaining)
        if remaining < 0:
            raise TextUnsupported()
    instructions = []
    for op in pikepdf.parse_content_stream(page):
        if not isinstance(op, ContentStreamInstruction) or len(instructions) >= _MAX_OPERATORS:
            raise TextUnsupported()
        instructions.append(op)
    return instructions


def _simple_string(op: ContentStreamInstruction) -> bytes | None:
    """Do not discard kerning, displacements, or partial glyphs in a TJ array."""
    if len(op.operands) != 1:
        return None
    value = op.operands[0]
    if str(op.operator) == "Tj" and isinstance(value, String):
        return bytes(value)
    if str(op.operator) != "TJ" or not isinstance(value, Array):
        return None
    chunks = []
    for item in value:
        if isinstance(item, String):
            chunks.append(bytes(item))
        elif not isinstance(item, (int, Decimal)) or item != 0:
            return None
    return b"".join(chunks)


def _matrix(values) -> pikepdf.Matrix:
    if len(values) != 6 or not all(type(v) in (int, Decimal, float) for v in values):
        raise TextUnsupported()
    return pikepdf.Matrix(*map(float, values))


def _scale(matrix: pikepdf.Matrix) -> float:
    """A point size is a height above the baseline: condensed text only changes its width."""
    a, b, c, d, _, _ = matrix.shorthand
    width = math.hypot(a, b)
    return abs(a * d - b * c) / width if width else 0.0


def _runs(ops: list[ContentStreamInstruction], spaces=None) -> list[_Run]:
    runs = []
    font = ""
    size: int | Decimal = 0
    color = ContentStreamInstruction([0], pikepdf.Operator("g"))
    fill = "g"
    visible = True
    spacing: set[str] = set()
    line = ctm = pikepdf.Matrix()
    in_text = False
    stack = []
    for index, op in enumerate(ops):
        key = str(op.operator)
        if key == "q":
            stack.append((font, size, color, fill, visible, spacing.copy(), ctm))
        elif key == "Q":
            if not stack:
                raise TextUnsupported()
            font, size, color, fill, visible, spacing, ctm = stack.pop()
        elif key == "cm":
            # A printer's coordinates can be in device dots, e.g. 1/1200 inch.
            ctm = _matrix(op.operands) @ ctm
        elif key == "gs":
            font = ""
        elif key in ("BT", "ET"):
            if in_text == (key == "BT"):
                raise TextUnsupported()
            in_text = key == "BT"
            line = pikepdf.Matrix()
        elif key == "Tm":
            line = _matrix(op.operands)
        elif key == "Tf":
            if len(op.operands) != 2 or not isinstance(op.operands[1], (int, Decimal)):
                raise TextUnsupported()
            font, size = str(op.operands[0]), cast(int | Decimal, op.operands[1])
        elif key in ("Tc", "Tw", "Tz", "Ts", "Tr"):
            if key == "Tr":
                visible = len(op.operands) == 1 and op.operands[0] in (0, 1, 2)
            if len(op.operands) == 1 and op.operands[0] == (100 if key == "Tz" else 0):
                spacing.discard(key)
            else:
                spacing.add(key)
        elif key in ("rg", "g", "k"):
            color, fill = op, key
        elif key == "cs":
            # Qt refers to device colours through a named page resource.
            if len(op.operands) != 1 or not isinstance(op.operands[0], Name):
                raise TextUnsupported()
            space = op.operands[0]
            if isinstance(spaces, Dictionary) and isinstance(space, Name):
                space = spaces.get(str(space), space)
            fill = {"/DeviceRGB": "rg", "/DeviceGray": "g", "/DeviceCMYK": "k"}.get(
                str(space) if isinstance(space, Name) else "", ""
            )
            color = None
        elif key in ("sc", "scn"):
            color = _op(fill, *op.operands) if fill else None
        elif key in ("Tj", "TJ", "'", '"'):
            runs.append(
                _Run(
                    index,
                    _simple_string(op) or b"",
                    font,
                    size,
                    color,
                    in_text and visible,
                    index + 1,
                    standard_spacing=not spacing,
                    scale=_scale(line @ ctm),
                    ctm=ctm.shorthand,
                )
            )
    if in_text or stack:
        raise TextUnsupported()
    return runs


def _explicit_lines(ops: list[ContentStreamInstruction]) -> list[ContentStreamInstruction]:
    """Expose the line origin, spacing and text implicit in PDF quote operators."""
    result = []
    dy: int | Decimal | None = None
    for op in ops:
        key = str(op.operator)
        args = op.operands
        if key in ("BT", "ET", "q", "Q", "gs"):
            dy = None
        elif key in ("TL", "TD"):
            if len(args) != (1 if key == "TL" else 2) or not isinstance(args[-1], (int, Decimal)):
                raise TextUnsupported()
            value = cast(int | Decimal, args[-1])
            dy = -value if key == "TL" else value
        if key not in ("'", '"', "T*"):
            result.append(op)
            continue
        if key == "T*":
            if args:
                raise TextUnsupported()
        elif len(args) != (1 if key == "'" else 3) or not isinstance(args[-1], String):
            raise TextUnsupported()
        if key == '"':
            if not all(isinstance(value, (int, Decimal)) for value in args[:2]):
                raise TextUnsupported()
            result.append(ContentStreamInstruction([args[0]], pikepdf.Operator("Tw")))
            result.append(ContentStreamInstruction([args[1]], pikepdf.Operator("Tc")))
        if dy is None:
            result.append(ContentStreamInstruction([], pikepdf.Operator("T*")))
        else:
            result.append(ContentStreamInstruction([0, dy], pikepdf.Operator("Td")))
        if key != "T*":
            result.append(ContentStreamInstruction([args[-1]], pikepdf.Operator("Tj")))
    return result


def _positioned(font, ops, runs, i: int) -> bool:
    """Locate nonzero kerning or relative word placements in a same-style line."""
    # An unrelated line of symbols or custom encodings need not be editable.
    encoding = font.get("/Encoding")
    if font.Subtype == Name.Type1 and str(font.get("/BaseFont", "")).lstrip("/") in TEXT_FONTS:
        if encoding not in (None, Name.StandardEncoding, Name.WinAnsiEncoding):
            return False
    elif encoding != Name.WinAnsiEncoding or "/Widths" not in font:
        return False
    first = runs[i]
    while True:
        run = runs[i]
        if not run.data:
            op = ops[run.index]
            return str(op.operator) == "TJ" and len(op.operands) == 1 and bool(op.operands[0])
        i += 1
        if i >= len(runs) or runs[i].font != first.font or runs[i].size != first.size:
            return False
        for op in ops[run.stop : runs[i].index]:
            if str(op.operator) != "Tf":
                return str(op.operator) == "Td" and len(op.operands) == 2 and op.operands[1] == 0
            if str(op.operands[0]) != first.font or op.operands[1] != first.size:
                return False


def _lines(page: pikepdf.Page, ops: list[ContentStreamInstruction]) -> list[_Run]:
    """Group contiguous string shows without crossing a new origin or style change."""
    runs = _runs(ops, page.resources.get("/ColorSpace"))
    fonts = page.resources.get("/Font")
    maps: dict[str, FontMap] = {}
    budget = _MAX_PAGE_BYTES
    map_entries = 262_144
    remaining = 160_000
    lines = []
    i = 0
    while i < len(runs):
        first = runs[i]
        i += 1
        font = fonts.get(first.font) if isinstance(fonts, Dictionary) and first.font else None
        if isinstance(font, Dictionary) and (
            "/ToUnicode" in font
            or (
                font.get("/Subtype") in (Name.TrueType, Name.Type1)
                and _positioned(font, ops, runs, i - 1)
            )
        ):
            if first.font not in maps:
                if len(maps) >= 32 or font.get("/Subtype") not in (
                    Name.TrueType,
                    Name.Type0,
                    Name.Type1,
                ):
                    raise TextUnsupported()
                if "/ToUnicode" in font:
                    cmap = font.ToUnicode
                    if not isinstance(cmap, Stream) or "/UseCMap" in cmap:
                        raise TextUnsupported()
                    budget -= _decoded_length(cmap, budget)
                    if budget < 0:
                        raise TextUnsupported()
                mapping = FontMap(font)
                map_entries -= len(mapping.widths) + len(mapping.chars)
                if map_entries < 0:
                    raise TextUnsupported()
                maps[first.font] = mapping
            if not 0 < float(first.size) <= 10000:
                raise TextUnsupported()
            glyphs, stop = maps[first.font].line(ops, first.index, float(first.size), first.font)
            remaining -= len(glyphs.text)
            if remaining < 0:
                raise TextUnsupported()
            while i < len(runs) and runs[i].index < stop:
                i += 1
            lines.append(replace(first, data=b"", glyphs=glyphs, stop=stop))
            continue
        parts = [first.data]
        joins = set()
        length = len(first.data)
        stop = first.stop
        while length and i < len(runs):
            fragment = runs[i]
            if (
                not fragment.data
                or fragment.font != first.font
                or fragment.size != first.size
                or any(str(op.operator) != "Tf" for op in ops[stop : fragment.index])
            ):
                break
            joins.add(length)
            length += len(fragment.data)
            parts.append(fragment.data)
            stop = fragment.stop
            i += 1
        if joins:
            first = replace(first, data=b"".join(parts), stop=stop, joins=frozenset(joins))
        lines.append(first)
    return lines


def _match(runs: list[_Run], lines: list[str], target: tuple[int, ...] = ()) -> list[_Run]:
    if target:
        # Reader and content stream must agree on the entire set. Never
        # reinterpret a clicked line as an arbitrary substring elsewhere.
        from priveopdf.domain.edits import line_positions

        if any("\n" in run.text or "\r" in run.text for run in runs):
            raise TextAmbiguous()
        text = "\n".join(run.text for run in runs)
        positions = line_positions(text, "\n".join(lines))
        occurrence, count = target
        if len(positions) != count:
            raise TextAmbiguous()
        first = text.count("\n", 0, positions[occurrence - 1])
        selected = runs[first : first + len(lines)]
        if [run.text for run in selected] != lines:
            raise TextAmbiguous()
        return selected
    match = None
    for i in range(len(runs) - len(lines) + 1):
        if len(lines) == 1:
            if lines[0] not in runs[i].text:
                continue
        elif (
            not runs[i].text.endswith(lines[0])
            or not runs[i + len(lines) - 1].text.startswith(lines[-1])
            or any(runs[i + j].text != lines[j] for j in range(1, len(lines) - 1))
        ):
            continue
        if match is not None:
            raise TextAmbiguous()
        match = runs[i : i + len(lines)]
    if not match:
        raise TextMissing()
    if len(lines) == 1 and match[0].text.find(lines[0]) != match[0].text.rfind(lines[0]):
        raise TextAmbiguous()
    return match


def _check_encoding(page: pikepdf.Page, run: _Run, changed: bytes) -> None:
    fonts = page.resources.get("/Font")
    font = fonts.get(run.font) if isinstance(fonts, Dictionary) else None
    _check_font_encoding(font, run, changed)


def _check_font_encoding(font: object, run: _Run, changed: bytes) -> None:
    if not isinstance(font, Dictionary) or font.get("/Subtype") not in (Name.Type1, Name.TrueType):
        raise TextUnsupported()
    encoding = font.get("/Encoding")
    if encoding == Name.WinAnsiEncoding:
        return
    # Outside the ASCII core StandardEncoding and WinAnsi map bytes differently.
    if (
        encoding not in (None, Name.StandardEncoding)
        or font.get("/Subtype") != Name.Type1
        or str(font.get("/BaseFont", "")).split("-")[0] not in ("/Helvetica", "/Courier", "/Times")
        or any(c < 32 or c > 126 or c in (39, 96) for c in run.data + changed)
    ):
        raise TextUnsupported()


def _outlines(font: Dictionary, shown: str, added: str) -> bool | None:
    """Ask the embedded font, read by Qt, whether it draws every added letter.

    None when there is no usable font, or when Qt does not find in it the letters that the
    line already shows: its answer would then prove nothing.
    """
    from PySide6.QtCore import QByteArray
    from PySide6.QtGui import QFont, QRawFont

    from priveopdf.engine.annotation_text import ensure_gui

    descriptor = font.get("/FontDescriptor")
    if not isinstance(descriptor, Dictionary):
        return None
    files = (descriptor.get(key) for key in ("/FontFile", "/FontFile2", "/FontFile3"))
    program = next((item for item in files if isinstance(item, Stream)), None)
    if program is None:
        return None
    try:
        _decoded_length(program, _MAX_PAGE_BYTES)
    except (TextUnsupported, zlib.error):
        return None
    ensure_gui()
    raw = QRawFont(QByteArray(program.read_bytes()), 100, QFont.HintingPreference.PreferNoHinting)

    def drawn(text: str) -> bool:
        glyphs = [raw.glyphIndexesForString(c) for c in set(text) if not c.isspace()]
        # Glyph 0 is the "missing letter" box; an emptied glyph keeps its number.
        return all(g and g[0] and not raw.pathForGlyph(g[0]).isEmpty() for g in glyphs)

    return drawn(added) if raw.isValid() and drawn(shown) else None


def _lacks_letters(page: pikepdf.Page, runs: list[_Run], run: _Run, line: str) -> bool:
    """Tell whether the original font prints nothing for a letter new to this run.

    An embedded font often holds only the letters of its document, and its encoding does
    not say which ones.
    """
    added = set(line.encode("cp1252", "ignore")) - set(run.data)
    fonts = page.resources.get("/Font")
    font = fonts.get(run.font) if isinstance(fonts, Dictionary) else None
    # A new line is always redrawn. A custom encoding is refused by _check_encoding.
    if (
        not added
        or "\n" in line
        or not isinstance(font, Dictionary)
        or isinstance(font.get("/Encoding"), Dictionary)
    ):
        return False
    if "/Widths" in font:
        first, widths = int(font.get("/FirstChar", 0)), font.Widths
        default = font.get("/FontDescriptor", Dictionary()).get("/MissingWidth", 0)
        if any(
            (widths[c - first] if 0 <= c - first < len(widths) else default) <= 0 for c in added
        ):
            return True
    # WinAnsi 0xAD is a visible hyphen.
    shown, new = (
        bytes(data).replace(b"\xad", b"-").decode("cp1252", "ignore") for data in (run.data, added)
    )
    outlined = _outlines(font, shown, new)
    if outlined is not None:
        return not outlined
    if not re.match(r"/[A-Z]{6}\+", str(font.get("/BaseFont", ""))):
        return False
    # The last proof available: the letter is already shown on the page.
    for other in runs:
        if other.visible and other.font == run.font:
            added -= set(other.data)
            if other.glyphs:
                added -= {c for glyph in other.glyphs.glyphs for c in glyph.raw}
    return bool(added)


def _fonts(page: pikepdf.Page, changes: list[TextChange]) -> dict[str, Name]:
    # Both dictionaries can be inherited from or shared with other pages.
    names = sorted({change.font for change in changes if change.font in TEXT_FONTS})
    if not names:
        return {}
    resources = Dictionary(dict(page.resources.items()))
    fonts = Dictionary(dict(resources.Font.items()))
    result = {}
    index = 0
    for name in names:
        while Name(f"/PriveoText{index}") in fonts:
            index += 1
        key = Name(f"/PriveoText{index}")
        fonts[key] = Dictionary(
            Type=Name.Font,
            Subtype=Name.Type1,
            BaseFont=Name("/" + name),
            Encoding=Name.WinAnsiEncoding,
        )
        result[name] = key
    resources.Font = fonts
    page.Resources = resources
    return result


def _replacement(
    run: _Run, edits: list[tuple[int, int, bytes, TextChange]], fonts: dict[str, Name]
) -> list[ContentStreamInstruction]:
    def show(text: bytes):
        return ContentStreamInstruction([String(text)], pikepdf.Operator("Tj"))

    result = []
    offset = 0
    for start, end, text, change in sorted(edits, key=lambda item: item[0]):
        if start < offset:
            raise TextAmbiguous()
        if offset < start:
            result.append(show(run.data[offset:start]))
        if not text:
            offset = end
            continue
        if change.font or change.size:
            selected = fonts[change.font] if change.font else Name(run.font)
            size = run.size
            if change.size:
                size = change.size / _points(run)
            result.append(ContentStreamInstruction([selected, size], pikepdf.Operator("Tf")))
        if change.ink:
            if run.color is None:
                raise TextUnsupported()
            rgb = [round(c / 255, 6) for c in INKS[change.ink]]
            result.append(ContentStreamInstruction(rgb, pikepdf.Operator("rg")))
        result.append(show(text))
        if change.ink and run.color is not None:
            result.append(run.color)
        if change.font or change.size:
            result.append(
                ContentStreamInstruction([Name(run.font), run.size], pikepdf.Operator("Tf"))
            )
        offset = end
    if offset < len(run.data):
        result.append(show(run.data[offset:]))
    return result


def _points(run: _Run) -> float:
    """A chosen size is in points of the page: many PDFs scale their font with a matrix."""
    if not 1e-6 <= run.scale <= 1e6:
        raise TextUnsupported()
    return run.scale


def _line_origin(ops: list[ContentStreamInstruction], run: _Run) -> tuple[float, ...]:
    """Recover the original baseline only when a positioning command fixes its origin."""
    offsets = []
    for i in range(run.index - 1, -1, -1):
        op = ops[i]
        key = str(op.operator)
        if key in ("Td", "TD", "Tm"):
            if len(op.operands) != (6 if key == "Tm" else 2) or not all(
                isinstance(n, (int, Decimal)) and abs(n) <= 1_000_000 for n in op.operands
            ):
                raise TextUnsupported()
            if key == "Tm":
                a, b, c, d, x, y = map(float, op.operands)
                break
            offsets.append(tuple(map(float, op.operands)))
        elif key == "BT":
            a, b, c, d, x, y = 1.0, 0.0, 0.0, 1.0, 0.0, 0.0
            break
        elif key in ("T*", "'", '"', "ET") or (key in ("Tj", "TJ") and not offsets):
            raise TextUnsupported()
    else:
        raise TextUnsupported()
    for dx, dy in reversed(offsets):
        x += a * dx + c * dy
        y += b * dx + d * dy
    if abs(a * d - b * c) < 1e-8 or max(abs(x), abs(y)) > 1_000_000:
        raise TextUnsupported()
    return a, b, c, d, x, y


def _source_colour(run: _Run):
    from PySide6.QtGui import QColor

    if run.color is None:
        raise TextUnsupported()
    op = str(run.color.operator)
    values = [float(v) for v in run.color.operands]
    if not all(0 <= n <= 1 for n in values):
        raise TextUnsupported()
    if op == "g" and len(values) == 1:
        return QColor.fromRgbF(*values * 3)
    if op == "rg" and len(values) == 3:
        return QColor.fromRgbF(*values)
    if op == "k" and len(values) == 4:
        return QColor.fromCmykF(*values)
    raise TextUnsupported()


def _style_context(
    doc, run: _Run, face: str, size: float, prefix: int, suffix: int, explicit_ink: bool
):
    from PySide6.QtGui import QTextCursor

    from priveopdf.text_layout import Style

    if not prefix and not suffix:
        return
    if face not in TEXT_FONTS or size > 2000:
        raise TextUnsupported()
    fmt = Style(face, 1, "black", False).format()
    fmt.setFontPointSize(size)
    if explicit_ink:
        fmt.setForeground(_source_colour(run))
    # The original data is WinAnsi, so one byte is exactly one UTF-16 code unit.
    # Anchor the suffix to the document end, even after multiline or astral text.
    cursor = QTextCursor(doc)
    end = doc.characterCount() - 1
    for start, length in ((0, prefix), (end - suffix, suffix)):
        if length:
            cursor.setPosition(start)
            cursor.setPosition(start + length, QTextCursor.MoveMode.KeepAnchor)
            cursor.mergeCharFormat(fmt)


def _local_face(base: str) -> str:
    from PySide6.QtGui import QFontDatabase

    from priveopdf.domain.edits import text_face

    family, _, style = base.split("+")[-1].partition("-")
    name = family.lower().replace(" ", "")
    for installed in QFontDatabase.families():
        if installed.lower().replace(" ", "") == name:
            return text_face(installed, "Bold" in style, "Italic" in style or "Oblique" in style)
    return "Helvetica"


def _op(key, *args):
    return ContentStreamInstruction(list(args), pikepdf.Operator(key))


def _inline_shape(page, form, ink, *, styled: bool = False):
    """Emit the locally shaped words in reading order, outside an XObject.

    A form boundary in the middle of a line forces spurious line breaks in
    PDFium. Only copy text instructions from our own Qt writer, remapping its
    subset fonts into the page's private font dictionary.
    """
    resources = Dictionary(dict(page.resources.items()))
    fonts = Dictionary(dict(resources.Font.items()))
    names = {}
    index = len(fonts)
    source_fonts = form.Resources.get("/Font")
    if not isinstance(source_fonts, Dictionary):
        raise TextUnsupported()
    for original, font in source_fonts.items():
        while Name(f"/PriveoText{index}") in fonts:
            index += 1
        key = Name(f"/PriveoText{index}")
        fonts[key] = font
        names[original] = key
    resources.Font = fonts
    page.Resources = resources
    result = []
    if ink:
        result.append(_op("rg", *(v / 255 for v in INKS[ink])))
    for item in pikepdf.parse_content_stream(form):
        if not isinstance(item, ContentStreamInstruction):
            raise TextUnsupported()
        key = str(item.operator)
        if key == "Tf":
            if len(item.operands) != 2 or str(item.operands[0]) not in names:
                raise TextUnsupported()
            result.append(_op(key, names[str(item.operands[0])], item.operands[1]))
        elif key in ("BT", "ET", "cm", "Tj", "TJ", "Td", "Tm", "TD", "Tc", "Tw", "Tz"):
            result.append(item)
        elif styled and key in ("scn", "SCN"):
            # Only RGB emitted by the local Qt writer. Never copy resource names.
            if len(item.operands) != 3 or not all(0 <= float(v) <= 1 for v in item.operands):
                raise TextUnsupported()
            result.append(_op("rg" if key == "scn" else "RG", *item.operands))
        elif styled and key in ("q", "Q", "m", "l", "S", "J", "j", "w"):
            # Underlines are stroked paths in the Qt PDF output.
            result.append(item)
        elif key in ("Do", "BI"):
            raise TextUnsupported()
    return result


def _reshaped(
    pdf: pikepdf.Pdf,
    page: pikepdf.Page,
    ops: list[ContentStreamInstruction],
    run: _Run,
    change: TextChange,
    text: str,
    start: int,
    end: int,
) -> list[ContentStreamInstruction]:
    """Substitute a shaped run at its baseline, preserving the next line matrix."""
    from priveopdf.engine.annotation_text import ensure_gui, render_form
    from priveopdf.text_layout import layout_document

    matrix = _line_origin(ops, run)
    ensure_gui()
    # WinAnsi 0xAD is a visible hyphen. Qt hides the CP1252 soft hyphen,
    # which could turn a negative amount outside the selection positive.
    original = run.data.replace(b"\xad", b"-")
    prefix, suffix = original[:start], original[end:]
    text = prefix.decode("cp1252") + text + suffix.decode("cp1252")
    base = str(page.resources.Font[run.font].get("/BaseFont", "")).lstrip("/")
    font = change.font or (base if base in TEXT_FONTS else "Helvetica")
    if run.glyphs:
        font = change.font or (base if base in TEXT_FONTS else _local_face(base))
    scale = _points(run)
    source_size = float(run.size) * scale
    size = change.size or min(72, max(1, round(source_size)))
    # Shape in points when a size was chosen. Otherwise scale the whole points
    # that Qt lays out to the exact original size, with the unselected words.
    points = bool(change.size or any(s.size for s in change.spans))
    sx = sy = 1 / scale if points else float(run.size) / size
    mark = Mark(0, "text", ((0, 0), (14400, 14400)), change.ink or "black", size, text, font=font)
    doc = layout_document(mark)
    if change.spans:
        from PySide6.QtGui import QTextCharFormat, QTextCursor

        from priveopdf.text_layout import apply_spans

        if points and not change.size:
            cursor = QTextCursor(doc)
            cursor.select(QTextCursor.SelectionType.Document)
            fmt = QTextCharFormat()
            fmt.setFontPointSize(source_size)
            cursor.mergeCharFormat(fmt)
        if not change.ink:
            cursor = QTextCursor(doc)
            cursor.select(QTextCursor.SelectionType.Document)
            fmt = QTextCharFormat()
            fmt.setForeground(_source_colour(run))
            cursor.mergeCharFormat(fmt)
        apply_spans(doc, change.spans, len(prefix))
    context_size = float(run.size) / sy
    explicit_ink = bool(change.ink or change.spans)
    _style_context(doc, run, base, context_size, len(prefix), len(suffix), explicit_ink)
    height = math.ceil(doc.size().height())
    width = max(2, math.ceil(doc.idealWidth()) + 2)
    if width > 14400 or height > 14400 or doc.lineCount() != doc.blockCount():
        raise TextUnsupported()
    x = 0.0
    if run.glyphs:
        glyphs = run.glyphs.glyphs
        x = glyphs[start].x * float(run.size) / 1000
        if end < len(glyphs) or run.bounded:
            right = glyphs[end - 1].x + glyphs[end - 1].advance
            if end < len(glyphs):
                right = min(glyphs[end].x, right)
            available = (
                run.limit
                if run.limit is not None and end == len(glyphs)
                else right * float(run.size) / 1000
            ) - x
            if available <= 0 or doc.idealWidth() <= 0:
                raise TextUnsupported()
            # Keep the following word in its original position. Never squash an
            # arbitrarily long replacement into a small word.
            sx = min(sx, available / doc.idealWidth())
            if sx < sy * 0.5:
                raise TextUnsupported()
    ascent = doc.firstBlock().layout().lineAt(0).ascent()
    form = render_form(
        pdf,
        replace(mark, points=((0, 0), (width, height))),
        inherit_ink=not change.ink and not change.spans,
        document=doc,
    )
    if run.glyphs or change.spans:
        drawing = _inline_shape(page, form, change.ink, styled=bool(change.spans))
    else:
        resources = Dictionary(dict(page.resources.items()))
        objects = Dictionary(dict(resources.get("/XObject", Dictionary()).items()))
        index = len(objects)
        while Name(f"/PriveoLine{index}") in objects:
            index += 1
        name = Name(f"/PriveoLine{index}")
        objects[name] = form
        resources.XObject = objects
        page.Resources = resources
        drawing = [_op("Do", name)]
    return [
        _op("ET"),
        _op("q"),
        _op("cm", *matrix),
        _op("cm", sx, 0, 0, sy, x, (ascent - height) * sy),
        *drawing,
        _op("Q"),
        _op("BT"),
        _op("Tm", *matrix),
    ]


def _changed_words(original: str, replacement: str) -> tuple[int, int, str]:
    """A direct edit submits the whole line. Keep unchanged outer words in place."""
    left = right = 0
    for i, (a, b) in enumerate(zip(original, replacement, strict=False)):
        if a != b:
            break
        if a == " ":
            left = i + 1
    if (
        len(original) > len(replacement)
        and original.endswith(replacement[left:])
        and original[len(original) - len(replacement) + left - 1] == " "
    ):
        return left, len(replacement) - left, ""
    for i, (a, b) in enumerate(
        zip(reversed(original[left:]), reversed(replacement[left:]), strict=False)
    ):
        if a != b:
            break
        if a == " ":
            right = i + 1
    content = replacement[left : len(replacement) - right]
    if not content.strip() or left + right >= len(original):
        return 0, 0, replacement
    return left, right, content


def _styled_region(original: str, replacement: str, change: TextChange):
    """Keep glyphs on either side of a styled selection at their original origins."""
    data = replacement.encode("utf-16-le")
    prefix = data[: 2 * change.spans[0].start].decode("utf-16-le")
    suffix = data[2 * change.spans[-1].end :].decode("utf-16-le")
    left = 0
    while left < min(len(prefix), len(original)) and prefix[left] == original[left]:
        left += 1
    right = 0
    while (
        right < min(len(suffix), len(original) - left)
        and suffix[-right - 1] == original[-right - 1]
    ):
        right += 1
    if left + right >= len(original) or "\n" in replacement:
        return 0, len(original), replacement, change
    offset = len(replacement[:left].encode("utf-16-le")) // 2
    content = replacement[left : len(replacement) - right]
    spans = tuple(replace(s, start=s.start - offset, end=s.end - offset) for s in change.spans)
    return left, len(original) - right, content, replace(change, spans=spans, replacement=content)


def _measure(page, ops, run: _Run) -> _Run:
    if run.glyphs:
        return run
    _check_encoding(page, run, b"")
    font = page.resources.Font[run.font]
    glyphs, stop = FontMap(font).line(ops, run.index, float(run.size), run.font)
    # FontMap also consumes redundant Tf switches before a colour change.
    if (
        stop < run.stop
        or any(str(op.operator) != "Tf" for op in ops[run.stop : stop])
        or glyphs.text != run.text
    ):
        raise TextUnsupported()
    return replace(run, data=b"", glyphs=glyphs)


def _anchor_styles(page, ops, runs: list[_Run], changes) -> list[_Run]:
    """Pin the cursor across inline font/ink switches, retaining the line origin for Td."""
    anchors = {}
    pinned = set()
    i = 0
    while i < len(runs):
        first = i
        i += 1
        while i < len(runs) and all(
            str(op.operator) in ("Tf", "TL", "g", "rg", "k", "cs", "sc", "scn")
            for op in ops[runs[i - 1].stop : runs[i].index]
        ):
            i += 1
        if i == first + 1:
            continue
        group = runs[first:i]
        text = "".join(r.text for r in group)
        if not any(c.original in text or text in c.original for c in changes):
            continue
        if not all(r.visible and r.standard_spacing and r.font and r.size > 0 for r in group):
            continue
        matrix = _line_origin(ops, group[0])
        advance = 0.0
        for current, following in pairwise(group):
            glyphs = _measure(page, ops, current).glyphs
            if not glyphs or glyphs.last_origin:
                raise TextUnsupported()
            advance += glyphs.advance * float(current.size)
            if not 0 < advance / float(following.size) < 1_000_000:
                raise TextUnsupported()
            pinned.add(following.index + 2 * len(anchors) + 1)
            anchors[following.index] = (
                _op("Tm", *matrix),
                _op("TJ", Array([-advance / float(following.size)])),
            )
    if not anchors:
        return runs
    if len(ops) + 2 * len(anchors) > _MAX_OPERATORS:
        raise TextUnsupported()
    ops[:] = [item for i, op in enumerate(ops) for item in (*anchors.get(i, ()), op)]
    runs = _lines(page, ops)
    for i, run in enumerate(runs):
        if run.index in pinned:
            runs[i - 1] = replace(runs[i - 1], bounded=True)
    return runs


def _visual_row(page, ops, runs: list[_Run], start: int, length: int):
    """Measure a candidate in page coordinates, including independent text objects."""
    offset = 0
    baseline = edge = None
    for run in runs:
        pos = offset
        offset += len(run.text)
        if pos >= start + length:
            break
        if offset <= start:
            continue
        if not (
            run.visible
            and run.standard_spacing
            and run.font
            and run.size > 0
            and _ends_line(ops, run.stop)
        ):
            raise TextMissing()
        run = _measure(page, ops, run)
        line = run.glyphs
        if not line:
            raise TextMissing()
        matrix = pikepdf.Matrix(*_line_origin(ops, run)) @ pikepdf.Matrix(*run.ctm)
        a, b, c, d, x, y = matrix.shorthand
        if b or c or not (0 < a <= 1e6 and 0 < d <= 1e6 and math.isfinite(x) and math.isfinite(y)):
            raise TextMissing()
        scale = a * float(run.size) / 1000
        gap = x + line.glyphs[0].x * scale
        if baseline is None:
            baseline = y
        if abs(y - baseline) > 0.4 or (
            edge is not None and not -120 * scale <= gap - edge <= 500 * scale
        ):
            raise TextMissing()
        last = line.glyphs[-1]
        edge = x + (last.x + last.advance) * scale
        yield run, pos - start, x, a


def _unique_start(page, ops, runs: list[_Run], needle: str) -> int:
    # An occurrence crossing a style switch competes with a single-run hit.
    # Two unrelated rows ending and starting with half a word do not.
    text = "".join(run.text for run in runs)
    pos = text.find(needle)
    if pos == text.rfind(needle):
        return pos
    match = -1
    for _ in range(16):
        if pos < 0:
            return match
        try:
            list(_visual_row(page, ops, runs, pos, len(needle)))
        except TextMissing:
            pass
        else:
            if match >= 0:
                raise TextAmbiguous()
            match = pos
        pos = text.find(needle, pos + 1)
    raise TextAmbiguous()


def _whole_rows(page, ops, runs: list[_Run], change: TextChange):
    """Resolve full rows across fonts. Never count fragments from two columns."""
    lines = change.original.split("\n")
    occurrence, count = change.target or (1, 1)
    offsets = {0: 0}
    position = 0
    for i, run in enumerate(runs, 1):
        if "\n" in run.text or "\r" in run.text:
            raise TextAmbiguous()
        position += len(run.text)
        if not run.bounded:
            offsets[position] = i
    text = "".join(run.text for run in runs)
    needle = "".join(lines)
    matches = []
    pos = text.find(needle)
    while pos != -1:
        if pos in offsets and pos + len(needle) in offsets:
            matches.append(pos)
            if len(matches) > count:
                raise TextAmbiguous()
        pos = text.find(needle, pos + 1)
    if len(matches) != count:
        if change.target:
            raise TextAmbiguous()
        raise TextMissing()
    chosen = []
    for index, pos in enumerate(matches, 1):
        previous = None
        for line in lines:
            end = pos + len(line)
            if end not in offsets:
                raise TextMissing()
            group = runs[offsets[pos] : offsets[end]]
            row = list(_visual_row(page, ops, group, 0, len(line)))
            if not row:
                raise TextMissing()
            if len(lines) > 1:
                run, _, x, a = row[0]
                matrix = pikepdf.Matrix(*_line_origin(ops, run)) @ pikepdf.Matrix(*run.ctm)
                y = matrix.f
                height = matrix.d * float(run.size)
                if run.glyphs is None:
                    raise TextMissing()
                x += run.glyphs.glyphs[0].x * a * float(run.size) / 1000
                if previous is not None:
                    px, py, ph = previous
                    em = max(ph, height)
                    if not (0.4 < py - y <= 3 * em and abs(px - x) <= 2 * em):
                        raise TextMissing()
                previous = x, y, height
            if index == occurrence:
                chosen.append(row)
            pos = end
    return chosen


def _mixed_ranges(change: TextChange):
    original, content = change.original, change.replacement
    if change.size or change.ink or change.font:
        yield 0, len(original), content, change
        return
    if change.spans:
        left, end, content, change = _styled_region(original, content, change)
    else:
        left, right, content = _changed_words(original, content)
        end = len(original) - right
    # For parallel word edits, preserve the original font, ink and position
    # of each unchanged word between them. Keep ranges spanning spaces intact.
    old, new = original[left:end].split(" "), content.split(" ")
    if (
        1 < len(old) == len(new) <= 64
        and all(old)
        and all(new)
        and any(a == b for a, b in zip(old, new, strict=True))
    ):
        pos, offset = left, 0
        edits = []
        remaining = len(change.spans)
        for a, b in zip(old, new, strict=True):
            stop = offset + len(b.encode("utf-16-le")) // 2
            spans = tuple(
                replace(s, start=s.start - offset, end=s.end - offset)
                for s in change.spans
                if offset <= s.start and s.end <= stop
            )
            remaining -= len(spans)
            if a != b or spans:
                style = replace(change, original=a, replacement=b, spans=spans, previous=())
                edits.append((pos, pos + len(a), b, style))
            pos += len(a) + 1
            offset = stop + 1
        if not remaining:
            yield from edits
            return
    yield from _separate_styles(original, [(left, end, content, change)])


def _mixed_edits(page, ops, runs: list[_Run], change: TextChange, start: int):
    """Place each disjoint selection once, leaving the intervening glyphs untouched."""
    if change.target or not change.replacement or "\n" in change.original:
        rows = _whole_rows(page, ops, runs, change)
    elif start >= 0:
        rows = [list(_visual_row(page, ops, runs, start, len(change.original)))]
    else:
        raise TextMissing()
    replacements = change.replacement.split("\n")
    if len(replacements) > len(rows):
        raise TextUnsupported()
    replacements.extend([""] * (len(rows) - len(replacements)))
    offset = 0
    for row, original, updated in zip(rows, change.original.split("\n"), replacements, strict=True):
        if not updated:
            yield from _place_range(row, 0, len(original), "", change)
            continue
        stop = offset + len(updated.encode("utf-16-le")) // 2
        spans = tuple(
            replace(s, start=s.start - offset, end=s.end - offset)
            for s in change.spans
            if offset <= s.start and s.end <= stop
        )
        offset = stop + 1
        if original == updated and not (change.size or change.ink or change.font or spans):
            continue
        piece = replace(
            change, original=original, replacement=updated, spans=spans, previous=(), target=()
        )
        for left, end, content, style in _mixed_ranges(piece):
            yield from _place_range(row, left, end, content, style)


def _place_range(row, left, end, content, change):
    parts = []
    for run, pos, x, a in row:
        line = run.glyphs
        scale = a * float(run.size) / 1000
        lo, hi = max(0, left - pos), min(len(run.text), end - pos)
        if lo >= hi:
            continue
        cuts = line.boundaries()
        if lo not in cuts or hi not in cuts:
            raise TextUnsupported()
        last = line.glyphs[cuts[hi] - 1]
        right = last.x + last.advance
        if cuts[hi] < len(line.glyphs):
            right = min(right, line.glyphs[cuts[hi]].x)
        boundary = x + right * scale
        parts.append((run, lo, hi, x, a, boundary))
    if not parts:
        raise TextMissing()
    first, lo, hi, origin, factor, _ = parts[0]
    limit = (parts[-1][-1] - origin) / factor
    yield replace(first, bounded=True, limit=limit), (lo, hi, content, change)
    for run, lo, hi, *_ in parts[1:]:
        yield replace(run, bounded=True), (lo, hi, "", change)


def _separate_styles(text, edits):
    """Preserve unstyled glyphs between non-contiguous selections, including their kerning."""
    for edit in edits:
        start, end, content, change = edit
        if (
            # A heavily styled line is cheaper to shape in one pass than to
            # embed hundreds of fonts for individual letters.
            not 2 <= len(change.spans) <= 64
            or change.font
            or change.size
            or change.ink
            or text[start:end] != content
        ):
            yield edit
            continue
        data = content.encode("utf-16-le")
        position = start
        offset = 0
        for span in change.spans:
            position += len(data[2 * offset : 2 * span.start].decode("utf-16-le"))
            piece = data[2 * span.start : 2 * span.end].decode("utf-16-le")
            if piece.strip():
                style = replace(span, start=0, end=span.end - span.start)
                yield (
                    position,
                    position + len(piece),
                    piece,
                    replace(change, original=piece, replacement=piece, previous=(), spans=(style,)),
                )
            position += len(piece)
            offset = span.end


def _replace_glyphs(pdf, page, ops, run, edits):
    if not run.standard_spacing:
        raise TextUnsupported()
    line = run.glyphs
    cuts = line.boundaries()
    output = []
    cursor = 0
    for start, end, content, change in _separate_styles(
        line.text, sorted(edits, key=lambda e: e[0])
    ):
        plain = len(edits) == 1 and not (change.font or change.ink or change.size or change.spans)
        if (
            content
            and run.limit is None
            and change.spans
            and not (change.font or change.ink or change.size)
        ):
            left, stop, content, change = _styled_region(line.text[start:end], content, change)
            end = start + stop
            start += left
        if (
            plain
            and not run.bounded
            and "\n" not in content
            and start == 0
            and end == len(line.text)
        ):
            left, right, content = _changed_words(line.text, content)
            start += left
            end -= right
        if start not in cuts or end not in cuts:
            raise TextUnsupported()
        begin, stop = cuts[start], cuts[end]
        # TJ displacements can encode distinct columns or overlaid text.
        # A replacement must not span independent visual groups.
        for index in range(begin + 1, stop):
            left, right = line.glyphs[index - 1], line.glyphs[index]
            if abs(right.x - left.x - left.advance) > 500:
                raise TextUnsupported()
        if plain and (native := line.substitute(begin, stop, content)):
            # Keep the entire line editable, without embedding a separate subset.
            line = native
            break
        if begin < cursor:
            raise TextAmbiguous()
        if begin > cursor:
            output.extend(line.retain(cursor, begin, float(run.size)))
        if content:
            output.extend(_reshaped(pdf, page, ops, run, change, content, begin, stop))
        elif begin and stop < len(line.glyphs):
            output.append(_op("Tm", *_line_origin(ops, run)))
        cursor = stop
    if cursor < len(line.glyphs):
        output.extend(line.retain(cursor, len(line.glyphs), float(run.size)))
    if line.last_origin:
        output.append(_op("Tm", *_line_origin(ops, run)))
        output.append(
            ContentStreamInstruction(
                [line.last_origin * float(run.size) / 1000, 0], pikepdf.Operator("Td")
            )
        )
    return output


def _ends_line(ops: list[ContentStreamInstruction], start: int) -> bool:
    for i in range(start, len(ops)):
        key = str(ops[i].operator)
        if key not in ("Tc", "Tw", "TL", "Tf", "rg", "g", "k", "cs", "sc", "scn"):
            return key in ("ET", "Tm", "Td", "TD", "T*")
    return False


def _join_suffix(ops: list[ContentStreamInstruction], destination: _Run, tail: _Run) -> None:
    # A changed text transform, column, spacing, or colour could shift or restyle
    # an unselected value. Only transfer it between aligned lines of the same style.
    if (
        tail.font != destination.font
        or tail.size != destination.size
        or tail.color is None
        or tail.color != destination.color
        or any(
            str(op.operator) not in ("BT", "ET", "Tj", "TJ", "Tf", "Td", "TD", "Tm", "TL")
            for op in ops[destination.stop : tail.index]
        )
    ):
        raise TextUnsupported()
    first = _line_origin(ops, destination)
    last = _line_origin(ops, tail)
    if first[:5] != last[:5] or first[1] or first[2] or first[3] <= 0 or last[5] >= first[5]:
        raise TextUnsupported()


def _rewrite(pdf: pikepdf.Pdf, page: pikepdf.Page, changes: list[TextChange]) -> bytes:
    ops = _explicit_lines(_instructions(page))
    runs = _anchor_styles(page, ops, _lines(page, ops), changes)
    mapped: dict[int, list[tuple[int, int, str, TextChange]]] = {}
    measured: dict[int, _Run] = {}
    suffixes: dict[int, bytes] = {}
    locations: dict[int, list[tuple[int, int, bytes, TextChange]]] = {}
    shaped: dict[int, tuple[TextChange, str, int, int]] = {}
    for change in changes:
        old = change.original.split("\n")
        new = change.replacement.split("\n", len(old) - 1)
        start = (
            _unique_start(page, ops, runs, old[0]) if len(old) == 1 and not change.target else -1
        )
        try:
            matched = _match(runs, old, change.target)
        except (TextMissing, TextAmbiguous) as exc:
            if not change.target and isinstance(exc, TextAmbiguous):
                raise
            incoming = set()
            for part, edit in _mixed_edits(page, ops, runs, change, start):
                if (
                    part.index in locations
                    or part.index in shaped
                    or (part.index in mapped and part.index not in incoming)
                ):
                    raise TextAmbiguous() from None
                incoming.add(part.index)
                measured[part.index] = part
                mapped.setdefault(part.index, []).append(edit)
            continue
        if change.reflow and len(old) > 1:
            # A text extractor's line break can also separate columns or
            # distant blocks. Enforce the same geometry for a single face.
            rows = _whole_rows(page, ops, runs, change)
            if any(
                len(row) != 1 or row[0][0].index != run.index
                for row, run in zip(rows, matched, strict=True)
            ):
                raise TextAmbiguous()
        if not change.replacement:
            first_index = runs.index(matched[0])
            if (
                [run.text for run in matched] != old
                or matched[-1].bounded
                or (first_index and runs[first_index - 1].bounded)
            ):
                raise TextUnsupported()
        # If the selection contracts, the text after it now belongs on the last
        # replacement line. Keep its original style and leave later baselines alone.
        if len(new) < len(old):
            tail, destination = matched[-1], matched[len(new) - 1]
            if tail.glyphs and len(old[-1]) != len(tail.text):
                raise TextUnsupported()
            suffix = tail.data[len(old[-1]) :]
            if suffix:
                # Moving a WinAnsi suffix behind right-to-left text can reorder
                # its signs and digits even when its characters are unchanged.
                if destination.glyphs or any(
                    unicodedata.bidirectional(c) in {"R", "AL", "AN", "RLE", "RLO", "RLI"}
                    for c in new[-1]
                ):
                    raise TextUnsupported()
                _join_suffix(ops, destination, tail)
                suffixes[destination.index] = suffix
                old[-1] = tail.text
        new += [""] * (len(old) - len(new))
        offset = 0
        spans = iter(change.spans)
        span = next(spans, None)
        source_change = change
        for i, (run, needle, line) in enumerate(zip(matched, old, new, strict=True)):
            change = source_change
            if source_change.spans and line:
                limit = offset + len(line.encode("utf-16-le")) // 2
                overrides = []
                while span is not None and span.start < limit:
                    overrides.append(
                        replace(span, start=span.start - offset, end=span.end - offset)
                    )
                    span = next(spans, None)
                offset = limit + 1
                if (
                    not overrides
                    and line == needle
                    and not (change.font or change.ink or change.size)
                ):
                    continue
                change = replace(
                    change, original=needle, replacement=line, previous=(), spans=tuple(overrides)
                )
            elif source_change.spans:
                offset += 1
            start = (
                run.text.index(needle)
                if len(old) == 1
                else (0 if i else len(run.text) - len(needle))
            )
            end = start + len(needle)
            if end in run.joins and len(run.data[end - 1 : end + 1].strip()) == 2:
                raise TextUnsupported()
            # Never move an adjacent word or amount sharing this text origin.
            if not run.visible or not run.font or run.size <= 0 or not _ends_line(ops, run.stop):
                raise TextUnsupported()
            run = measured.get(run.index, run)
            if run.limit is not None:
                raise TextAmbiguous()
            missing = not run.glyphs and not change.font and _lacks_letters(page, runs, run, line)
            if (
                line
                and not run.glyphs
                and (change.spans or run.bounded or (missing and run.standard_spacing))
            ):
                if run.index in shaped or (run.index in locations and not missing):
                    raise TextUnsupported()
                run = _measure(page, ops, run)
                measured[run.index] = run
                # Earlier corrections of this line follow it to the redrawn words.
                mapped[run.index] = [
                    (first, last, text.decode("cp1252"), entry)
                    for first, last, text, entry in locations.pop(run.index, [])
                ]
            if run.glyphs:
                mapped.setdefault(run.index, []).append((start, end, line, change))
                continue
            needle.encode("cp1252")
            if run.index in shaped:
                raise TextAmbiguous()
            if (
                missing
                or change.font.startswith("@")
                or "\n" in line
                or line.encode("cp1252", "ignore").decode("cp1252") != line
            ) and line:
                if run.index in locations:
                    raise TextAmbiguous()
                _check_encoding(page, run, b"")
                shaped[run.index] = change, line, start, end
                continue
            text = line.encode("cp1252")
            if b"\xa0" in run.data[start:end] and line != needle:
                # Keep the no-break spaces that the reader could not show.
                left, right, content = _changed_words(needle, line)
                text = run.data[start : start + left] + content.encode("cp1252")
                text += run.data[end - right : end]
            _check_encoding(page, run, b"" if change.font else text)
            locations.setdefault(run.index, []).append((start, end, text, change))
    fonts = _fonts(page, changes)
    for run in reversed(runs):
        if run.index in suffixes:
            run = replace(run, data=run.data + suffixes[run.index])
            # Measured glyphs cover only the old line. Shape a styled join
            # with its original context so the transferred suffix keeps its style.
            if run.index in mapped:
                if len(mapped[run.index]) != 1 or run.bounded or not run.standard_spacing:
                    raise TextUnsupported()
                start, end, content, change = mapped.pop(run.index)[0]
                shaped[run.index] = change, content, start, end
        if run.index in mapped:
            run = measured.get(run.index, run)
            ops[run.index : run.stop] = _replace_glyphs(pdf, page, ops, run, mapped[run.index])
        elif run.index in shaped:
            change, content, begin, stop = shaped[run.index]
            ops[run.index : run.stop] = _reshaped(pdf, page, ops, run, change, content, begin, stop)
        elif run.index in locations:
            edits = locations[run.index]
            if all(not (entry.font or entry.ink or entry.size) for _, _, _, entry in edits):
                # Keep a single editable PDF run for text-only corrections.
                data = run.data
                until = len(data)
                for start, end, text, _ in sorted(edits, key=lambda item: -item[0]):
                    if end > until:
                        raise TextAmbiguous()
                    data = data[:start] + text + data[end:]
                    until = start
                ops[run.index : run.stop] = [
                    ContentStreamInstruction([String(data)], pikepdf.Operator("Tj"))
                ]
            else:
                ops[run.index : run.stop] = _replacement(run, edits, fonts)
        elif run.index in suffixes:
            # The destination text can be unchanged when another line was styled.
            ops.insert(run.stop, _op("Tj", String(suffixes[run.index])))
    if len(ops) > _MAX_OPERATORS:
        raise TextUnsupported()
    output = pikepdf.unparse_content_stream(ops)
    if len(output) > _MAX_PAGE_BYTES:
        raise TextUnsupported()
    return output


def apply_text_change(pdf: pikepdf.Pdf, change: TextChange) -> Fingerprints:
    if "/OCProperties" in pdf.Root or pdf.is_encrypted:
        raise TextUnsupported()
    try:
        before = list(content_fingerprints(pdf))
        changes: dict[int, list[TextChange]] = {}
        for entry in change.corrections:
            if entry.page >= len(pdf.pages):
                raise TextUnsupported()
            changes.setdefault(entry.page, []).append(entry)
        for index, items in changes.items():
            page = pdf.pages[index]
            data = _rewrite(pdf, page, items)
            if pdf.get_warnings():
                raise TextUnsupported()
            page.Contents = Stream(pdf, data)
            before[index] = (hashlib.sha256(data).digest(),)
        return tuple(before)
    except (CleanupRefused, ValueError, TypeError, OverflowError, pikepdf.PdfError, zlib.error):
        raise TextUnsupported() from None
