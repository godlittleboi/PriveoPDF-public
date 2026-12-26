"""Positioned glyphs for horizontal PDF text, including Qt and Writer subsets.

QPDF tokenizes both the content and the ToUnicode streams. Only the declarative
Unicode mappings are used, never executable PostScript or an external CMap.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import Decimal

import pikepdf
from pikepdf import Array, ContentStreamInstruction, Dictionary, Name, String

from priveopdf.domain.edits import TEXT_FONTS
from priveopdf.domain.text_metrics import line_width


def _code(value, step: int) -> int:
    if not isinstance(value, String) or len(bytes(value)) != step:
        raise ValueError("unsupported character code")
    return int.from_bytes(bytes(value), "big")


def _number(value) -> float:
    if type(value) not in (int, Decimal) or abs(value) > 1_000_000:
        raise ValueError("invalid glyph metric")
    return float(value)


def _unicode(cmap: pikepdf.Object, step: int) -> dict[int, str]:
    result = {}
    domain = None
    blocks = {"codespacerange": 2, "bfchar": 2, "bfrange": 3}
    active = closed = False
    expected = ""
    count = 0
    for op in pikepdf.parse_content_stream(cmap):
        if not isinstance(op, ContentStreamInstruction):
            raise ValueError("invalid character map")
        key = str(op.operator)
        args = op.operands
        if expected:
            if key != expected or len(args) != count:
                raise ValueError("incomplete character map block")
            expected = ""
        elif key == "begincmap":
            if active or closed:
                raise ValueError("duplicate character map")
            active = True
        elif key == "endcmap":
            if not active:
                raise ValueError("unbalanced character map")
            active, closed = False, True
        elif key.startswith("begin") and key[5:] in blocks:
            if not active or len(args) != 1 or type(args[0]) is not int or args[0] < 1:
                raise ValueError("invalid character map block")
            expected = "end" + key[5:]
            count = int(args[0]) * blocks[key[5:]]
        elif key.startswith("end") and key[3:] in blocks:
            raise ValueError("missing character map block")
        if key == "endcodespacerange":
            if len(args) != 2 or domain is not None:
                raise ValueError("unsupported codespace")
            domain = _code(args[0], step), _code(args[1], step)
        if key == "usecmap":
            raise ValueError("inherited character map")
        if key not in ("endbfchar", "endbfrange"):
            continue
        stride = 2 if key == "endbfchar" else 3
        if len(args) % stride or domain is None:
            raise ValueError("invalid character map")
        for i in range(0, len(args), stride):
            first = _code(args[i], step)
            last = _code(args[i + stride - 2], step)
            values = args[i + stride - 1]
            if not domain[0] <= first <= last <= domain[1]:
                raise ValueError("invalid glyph range")
            if isinstance(values, Array):
                if len(values) != last - first + 1:
                    raise ValueError("incomplete glyph range")
            elif not isinstance(values, String):
                raise ValueError("invalid Unicode target")
            for code in range(first, last + 1):
                value = values[code - first] if isinstance(values, Array) else values
                if code in result or not isinstance(value, String):
                    raise ValueError("ambiguous glyph")
                raw = bytes(value)
                if not 2 <= len(raw) <= 32 or len(raw) % 2:
                    raise ValueError("invalid Unicode target")
                if not isinstance(values, Array) and first != code:
                    raw = (int.from_bytes(raw, "big") + code - first).to_bytes(len(raw), "big")
                # Qt sometimes maps the space glyph to U+0009.
                result[code] = raw.decode("utf-16-be").replace("\t", " ")
    if not closed or expected or not result:
        raise ValueError("incomplete character map")
    return result


def _widths(font) -> tuple[dict[int, float], float]:
    if font.Subtype != Name.Type0:
        start, values = font.get("/FirstChar"), font.get("/Widths")
        if type(start) is not int or not isinstance(values, Array) or len(values) > 256:
            raise ValueError("missing simple widths")
        return {start + i: _number(value) for i, value in enumerate(values)}, -1
    children = font.get("/DescendantFonts")
    if (
        not isinstance(children, Array)
        or len(children) != 1
        or not isinstance(children[0], Dictionary)
    ):
        raise ValueError("invalid descendant font")
    child = children[0]
    widths = child.get("/W", Array())
    if not isinstance(widths, Array):
        raise ValueError("invalid CID widths")
    i = 0
    result = {}
    while i < len(widths):
        if i + 1 >= len(widths) or type(widths[i]) is not int:
            raise ValueError("missing CID widths")
        first, values = int(widths[i]), widths[i + 1]
        i += 2
        if isinstance(values, Array):
            last = first + len(values) - 1
        elif type(values) is int and i < len(widths):
            last, values = int(values), _number(widths[i])
            i += 1
        else:
            raise ValueError("invalid CID range")
        if not 0 <= first <= last <= 65535:
            raise ValueError("invalid CID range")
        for code in range(first, last + 1):
            if code in result:
                raise ValueError("duplicate CID width")
            result[code] = _number(values[code - first]) if isinstance(values, Array) else values
    return result, _number(child.get("/DW", 1000))


@dataclass(frozen=True, slots=True, repr=False)
class Glyph:
    raw: bytes
    text: str
    x: float
    advance: float


@dataclass(frozen=True, slots=True, repr=False)
class GlyphLine:
    glyphs: list[Glyph]
    text: str
    last_origin: float
    native: dict[str, tuple[bytes, float]]
    advance: float

    def substitute(self, start: int, end: int, text: str) -> GlyphLine | None:
        """Reuse the original PDF glyph positions for equal-width substitutions."""
        if not self.native or len(text) != end - start:
            return None
        changed = []
        for letter, glyph in zip(text, self.glyphs[start:end], strict=True):
            if letter == glyph.text:
                changed.append(glyph)
                continue
            replacement = self.native.get(letter)
            if not replacement or replacement[1] != glyph.advance:
                return None
            changed.append(replace(glyph, text=letter, raw=replacement[0]))
        glyphs = self.glyphs[:start] + changed + self.glyphs[end:]
        return replace(self, glyphs=glyphs, text="".join(g.text for g in glyphs))

    def boundaries(self) -> dict[int, int]:
        """Map complete Unicode spans to glyph cuts, never bisect a ligature."""
        indices = {0: 0}
        offset = 0
        for i, glyph in enumerate(self.glyphs):
            offset += len(glyph.text)
            indices[offset] = i + 1
        return indices

    def retain(self, start: int, end: int, size: float) -> list[ContentStreamInstruction]:
        """Keep original font bytes and advances, relative to the first text matrix."""
        if self.last_origin:
            # Preserve Qt's independent text placements. Joining the codes into
            # one TJ can turn spaces into literal tabs in a PDF reader.
            ops = []
            x = 0.0
            for glyph in self.glyphs[start:end]:
                if not glyph.raw:
                    continue
                ops.append(
                    ContentStreamInstruction(
                        [(glyph.x - x) * size / 1000, 0], pikepdf.Operator("Td")
                    )
                )
                ops.append(ContentStreamInstruction([String(glyph.raw)], pikepdf.Operator("Tj")))
                x = glyph.x
            return ops
        pieces = Array()
        x = 0.0
        chunk = bytearray()
        for glyph in self.glyphs[start:end]:
            if not glyph.raw:
                continue
            delta = round(x - glyph.x, 6)
            if delta:
                if chunk:
                    pieces.append(String(bytes(chunk)))
                    chunk.clear()
                pieces.append(delta)
            chunk.extend(glyph.raw)
            x = glyph.x + glyph.advance
        pieces.append(String(bytes(chunk)))
        return [ContentStreamInstruction([pieces], pikepdf.Operator("TJ"))]


def _simple_map(font) -> tuple[dict[int, str], dict[int, float]]:
    """Use the font's own advances, or the bundled metrics for PDF core faces."""
    face = str(font.get("/BaseFont", "")).lstrip("/")
    encoding = font.get("/Encoding")
    core = font.Subtype == Name.Type1 and face in TEXT_FONTS
    if encoding == Name.WinAnsiEncoding:
        codes = range(32, 256)
    elif core and encoding in (None, Name.StandardEncoding):
        # Only unambiguous ASCII codes are shared with StandardEncoding.
        codes = [i for i in range(32, 127) if i not in (39, 96)]
    else:
        raise ValueError("unsupported simple encoding")
    chars = {i: bytes([i]).decode("cp1252", "ignore") for i in codes if i != 127}
    if "/Widths" in font:
        return chars, _widths(font)[0]
    if not core:
        raise ValueError("missing simple widths")
    # line_width rejects blank labels. Pair a space with a printable letter.
    space = line_width("x ", face, 1000) - line_width("x", face, 1000)
    widths = {
        i: space if char.isspace() else line_width(char, face, 1000)
        for i, char in chars.items()
        if char and char != "\xad"
    }
    return chars, widths


class FontMap:
    def __init__(self, font: pikepdf.Object):
        self.step = 2 if font.Subtype == Name.Type0 else 1
        if self.step == 2 and font.get("/Encoding") != Name("/Identity-H"):
            raise ValueError("unsupported CID encoding")
        self.native = {}
        if "/ToUnicode" in font:
            self.chars = _unicode(font.ToUnicode, self.step)
            self.widths, self.default = _widths(font)
        else:
            self.chars, self.widths = _simple_map(font)
            self.default = -1
            if "/Widths" not in font and "/FontDescriptor" not in font:
                self.native = {
                    self.chars[i]: (bytes([i]), width) for i, width in self.widths.items()
                }
        self.word_gap = next(
            (
                self.widths.get(code, self.default) / 2
                for code, char in self.chars.items()
                if char == " "
            ),
            140.0,
        )

    def line(
        self, ops: list[ContentStreamInstruction], index: int, size: float, font: str
    ) -> tuple[GlyphLine, int]:
        glyphs = []
        origin = x = 0.0
        while index < len(ops):
            op = ops[index]
            key = str(op.operator)
            if (
                key == "Td"
                and len(op.operands) == 2
                and op.operands[1] == 0
                and index + 1 < len(ops)
            ):
                # Qt advances the line matrix separately for every glyph.
                nxt = origin + _number(op.operands[0]) * 1000 / size
                if (
                    nxt <= origin
                    or abs(nxt - x) > 250
                    or str(ops[index + 1].operator) not in ("Tj", "TJ")
                ):
                    break
                origin = x = nxt
            elif key == "Tf" and len(op.operands) == 2:
                if str(op.operands[0]) != font or _number(op.operands[1]) != size:
                    break
            elif key in ("Tj", "TJ") and len(op.operands) == 1:
                items = op.operands if key == "Tj" else op.operands[0]
                if key == "TJ" and not isinstance(items, Array):
                    raise ValueError("invalid glyph array")
                for obj in items:
                    if not isinstance(obj, String):
                        if key != "TJ":
                            raise ValueError("invalid glyph string")
                        x -= _number(obj)
                        continue
                    raw = bytes(obj)
                    if len(raw) % self.step:
                        raise ValueError("incomplete glyph")
                    for i in range(0, len(raw), self.step):
                        data = raw[i : i + self.step]
                        code = int.from_bytes(data, "big")
                        label = self.chars.get(code)
                        width = self.widths.get(code, self.default)
                        if not label or width < 0 or len(glyphs) >= 160000:
                            raise ValueError("missing character")
                        if glyphs and not label[0].isspace():
                            # A TJ advance can stand in for a space in the reader.
                            # The gap is only a selection boundary, never a new PDF glyph.
                            prev = glyphs[-1]
                            edge = prev.x + prev.advance
                            if (
                                not prev.text[-1].isspace()
                                and max(100.0, self.word_gap) <= x - edge <= 500
                            ):
                                glyphs.append(Glyph(b"", " ", edge, 0))
                        # The reader shows a no-break space as a plain one.
                        glyphs.append(Glyph(data, label.replace("\xa0", " "), x, width))
                        x += width
            else:
                break
            index += 1
        if not glyphs:
            raise ValueError("empty glyph run")
        return GlyphLine(glyphs, "".join(g.text for g in glyphs), origin, self.native, x), index
