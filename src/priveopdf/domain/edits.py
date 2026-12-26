"""Visible marks in points of the displayed page, origin at top left."""

from __future__ import annotations

import base64
import json
import math
import struct
from dataclasses import dataclass, field, replace

from priveopdf.domain.links import valid_https
from priveopdf.domain.text_metrics import line_width

type Point = tuple[float, float]
type Points = tuple[Point, ...]
TEXT_KINDS = ("text", "note", "stamp")
FREEHAND = ("pen", "signature")
KINDS = (*TEXT_KINDS, *FREEHAND, "highlight", "box", "oval", "arrow", "cover")
# Document ink, independent of the application theme.
INKS = {
    "black": (24, 26, 30),
    "blue": (20, 77, 178),
    "red": (192, 35, 43),
    "green": (0, 114, 64),
    "yellow": (255, 213, 0),
    "white": (255, 255, 255),
}
PAPER = (255, 241, 164)
MAX_STROKE = 1024
MAX_POINTS = 10000
MAX_MARKS = MAX_POINTS // 2  # two points minimum per mark
MAX_WEIGHT = 990_000
MAX_REPLACEMENT = 160_000
MAX_CORRECTIONS = 512
FAMILIES = ("Helvetica", "Times", "Courier")


def text_face(family: str, bold: bool, italic: bool) -> str:
    if family not in FAMILIES:
        return f"@{int(bold)}{int(italic)}{family}"
    suffix = ("Bold" if bold else "") + (
        ("Italic" if family == "Times" else "Oblique") if italic else ""
    )
    if not suffix:
        return "Times-Roman" if family == "Times" else family
    return f"{family}-{suffix}"


TEXT_FONTS = tuple(
    text_face(f, b, i) for f in FAMILIES for i in (False, True) for b in (False, True)
)


def face_parts(face: str) -> tuple[str, bool, bool]:
    if face in TEXT_FONTS:
        return face.split("-")[0], "Bold" in face, face.endswith(("Italic", "Oblique"))
    # System font names stay plain data, never PDF names or executable instructions.
    if (
        isinstance(face, str)
        and 4 <= len(face) <= 259
        and face[0] == "@"
        and face[1:3] in ("00", "01", "10", "11")
        and face[3:].isprintable()
        and face[3:].strip()
    ):
        return face[3:], face[1] == "1", face[2] == "1"
    raise ValueError("invalid font")


def mark_text(value: str) -> str:
    if not value.strip() or len(value) > 160000:
        raise ValueError("missing or oversized text")
    if any(
        (ord(c) < 32 and c != "\n") or 127 <= ord(c) < 160 or c in "\ufffc\ufffe\uffff"
        for c in value
    ):
        raise ValueError("invalid annotation character")
    value.encode("utf-8")
    return value


def _int(value: object, limit: int, minimum: int = 0) -> bool:
    return type(value) is int and minimum <= value <= limit


def rich_parts(data: str, text: str) -> tuple[list, list, list]:
    """Validate formatting as data. Only text, spans, paragraphs and flat tables cross IPC."""
    if not data:
        return [], [], []
    if len(data) > 500000:
        raise ValueError("oversized formatting")
    try:
        parts = json.loads(data)
    except RecursionError:
        raise ValueError("invalid formatting") from None
    if (
        not isinstance(parts, list)
        or len(parts) != 3
        or not all(isinstance(a, list) for a in parts)
    ):
        raise ValueError("invalid formatting")
    runs, paragraphs, tables = parts
    lines = [line.encode("utf-16-le") for line in text.split("\n")]
    _validate_runs(runs, lines)
    _validate_paragraphs(paragraphs, len(lines) - 1)
    _validate_tables(tables, len(lines) - 1)
    return runs, paragraphs, tables


def _validate_runs(runs: list, lines: list[bytes]) -> None:
    limits = [len(line) // 2 for line in lines]
    last = len(limits) - 1
    previous = (-1, 0)
    for row in runs:
        if not isinstance(row, list) or len(row) != 7:
            raise ValueError("invalid text span")
        i, start, count, font, size, ink, underline = row
        if (
            not _int(i, last)
            or not _int(start, limits[i])
            or not _int(count, limits[i] - start, 1)
            or (i, start) < previous
            or not _int(size, 72, 1)
            or not isinstance(ink, str)
            or ink not in INKS
            or type(underline) is not bool
        ):
            raise ValueError("invalid text span")
        for point in (start, start + count):
            if point < limits[i] and 0xDC <= lines[i][2 * point + 1] <= 0xDF:
                raise ValueError("span splits a surrogate pair")
        face_parts(font)
        previous = i, start + count


def _validate_paragraphs(paragraphs: list, last: int) -> None:
    block = -1
    for para in paragraphs:
        if (
            not isinstance(para, list)
            or len(para) != 4
            or not _int(para[0], last, block + 1)
            or para[1] not in ("left", "right", "center", "justify")
            or not _int(para[2], 300, 100)
            # The rest of an item begun on the previous page has no marker.
            or not (type(para[3]) is bool or para[3] == "continued")
        ):
            raise ValueError("invalid paragraph")
        block = para[0]


def _validate_tables(tables: list, last: int) -> None:
    end = 0
    for table in tables:
        if not isinstance(table, list) or len(table) != 3:
            raise ValueError("invalid table")
        start, cols, cells = table
        if (
            not _int(start, last, end + 1)
            or not _int(cols, 100, 1)
            or not isinstance(cells, list)
            or not 1 <= len(cells) <= 10000
            or len(cells) % cols
            or not all(_int(n, last, 1) for n in cells)
        ):
            raise ValueError("invalid table cells")
        end = start + sum(cells)
        if end > last:
            raise ValueError("missing table boundary")


def valid_target(target: object) -> bool:
    """A clicked occurrence and the number of identical whole passages on its page."""
    return isinstance(target, tuple) and (
        not target
        or (
            len(target) == 2 and all(_int(n, 100_000, 1) for n in target) and target[0] <= target[1]
        )
    )


def valid_reflow(metrics: object) -> bool:
    """Page measurements for resuming an on-page correction through the text panel."""
    return isinstance(metrics, tuple) and (
        not metrics
        or (
            len(metrics) == 4
            and all(type(v) in (int, float) and 0 <= v <= 1_000_000 for v in metrics)
            and min(metrics[:3]) >= 0.01
        )
    )


def line_positions(text: str, original: str) -> list[int]:
    """Offsets of whole lines in normalized reader text, including consecutive copies."""
    padded = "\n" + text + "\n"
    needle = "\n" + original + "\n"
    positions = []
    pos = 0
    while (pos := padded.find(needle, pos)) >= 0:
        positions.append(pos)
        pos += 1
    return positions


@dataclass(frozen=True)
class TextSpan:
    """Character overrides in the replacement. Offsets are UTF-16 like Qt's cursor."""

    start: int
    end: int
    font: str = ""
    size: int = 0
    ink: str = ""
    bold: bool = False
    italic: bool = False
    underline: bool = False

    def __post_init__(self) -> None:
        if (
            not _int(self.start, 2 * MAX_REPLACEMENT)
            or not _int(self.end, 2 * MAX_REPLACEMENT, self.start + 1)
            or not isinstance(self.font, str)
            or not _int(self.size, 72)
            or 0 < self.size < 5
            or not isinstance(self.ink, str)
            or self.ink not in ("", *INKS)
            or any(type(x) is not bool for x in (self.bold, self.italic, self.underline))
            or not (
                self.font or self.size or self.ink or self.bold or self.italic or self.underline
            )
        ):
            raise ValueError("invalid replacement style")
        if self.font:
            face_parts(self.font)


def read_spans(rows: object) -> tuple[TextSpan, ...]:
    if not isinstance(rows, list) or len(rows) > 2048:
        raise ValueError("invalid replacement styles")
    keys = set(TextSpan.__dataclass_fields__)
    if any(not isinstance(item, dict) or set(item) != keys for item in rows):
        raise ValueError("invalid replacement style")
    return tuple(TextSpan(**item) for item in rows)


def check_spans(spans: tuple[TextSpan, ...], text: str) -> None:
    if not isinstance(spans, tuple) or len(spans) > 2048:
        raise ValueError("invalid replacement styles")
    if not spans:
        return
    data = text.encode("utf-16-le")
    stop = 0
    for span in spans:
        if not isinstance(span, TextSpan) or span.start < stop or span.end > len(data) // 2:
            raise ValueError("invalid style range")
        fragment = data[2 * span.start : 2 * span.end].decode("utf-16-le")
        if "\n" in fragment:
            raise ValueError("replacement style crosses a paragraph")
        stop = span.end


@dataclass(frozen=True)
class TextChange:
    page: int
    original: str = field(repr=False)
    replacement: str = field(repr=False)
    font: str = ""
    size: int = 0
    ink: str = ""
    previous: tuple[TextChange, ...] = field(default=(), repr=False)
    target: tuple[int, ...] = ()
    reflow: tuple[float, ...] = ()
    spans: tuple[TextSpan, ...] = field(default=(), repr=False)

    def __post_init__(self) -> None:
        if type(self.page) is not int or not 0 <= self.page < 10000:
            raise ValueError("invalid text page")
        if (
            not valid_target(self.target)
            or not valid_reflow(self.reflow)
            or not isinstance(self.previous, tuple)
            or len(self.previous) >= MAX_CORRECTIONS
            or any(
                not isinstance(change, TextChange) or change.previous for change in self.previous
            )
            or type(self.size) is not int
            or (self.size != 0 and not 5 <= self.size <= 72)
            or not isinstance(self.font, str)
            or self.ink not in ("", *INKS)
        ):
            raise ValueError("invalid text style or correction count")
        if self.font:
            face_parts(self.font)
        # Only an on-page selection carries measured line geometry. A blank
        # manual replacement or invalid style must never imply removal.
        remove = (
            self.replacement == ""
            and self.reflow
            and not (self.font or self.size or self.ink or self.spans)
        )
        for passage in (self.original,) if remove else (self.original, self.replacement):
            if (
                not isinstance(passage, str)
                or not passage.strip()
                or len(passage) > MAX_REPLACEMENT
            ):
                raise ValueError("missing or oversized text passage")
            mark_text(passage)
        if any(not line.strip() for line in self.original.split("\n")):
            raise ValueError("empty source line")
        check_spans(self.spans, self.replacement)
        if sum(len(c.spans) for c in self.corrections) > 2048:
            raise ValueError("too many replacement styles")
        if self.original == self.replacement and not (
            self.size or self.font or self.ink or self.spans
        ):
            raise ValueError("unchanged text")
        if sum(len(c.original) + len(c.replacement) for c in self.corrections) > MAX_REPLACEMENT:
            raise ValueError("oversized correction list")

    @property
    def corrections(self) -> tuple[TextChange, ...]:
        return (*self.previous, self)


def read_change(value: object) -> TextChange:
    keys = set(TextChange.__dataclass_fields__)
    if not isinstance(value, dict) or set(value) != keys:
        raise ValueError("invalid text change")

    def decode(item: dict, earlier: tuple[TextChange, ...]) -> TextChange:
        if not isinstance(item["target"], list) or not isinstance(item["reflow"], list):
            raise ValueError("invalid correction target")
        return TextChange(
            **{
                **item,
                "previous": earlier,
                "target": tuple(item["target"]),
                "reflow": tuple(item["reflow"]),
                "spans": read_spans(item["spans"]),
            }
        )

    previous = value["previous"]
    if not isinstance(previous, list) or len(previous) >= MAX_CORRECTIONS:
        raise ValueError("invalid change list")
    flat = []
    for item in previous:
        if not isinstance(item, dict) or set(item) != keys or item["previous"] != []:
            raise ValueError("invalid previous change")
        flat.append(decode(item, ()))
    return decode(value, tuple(flat))


IMAGE_KINDS = ("image", "logo")
REMOVE_ONLY = ("existing_link", "existing_stamp")
ART_MAX_SIDE = 2048
ART_MAX_BYTES = 4 * ART_MAX_SIDE**2  # 16 MiB across the document
ART_THUMBNAIL_SIDE = 384
ART_INLINE_BYTES = 4 * ART_THUMBNAIL_SIDE**2


@dataclass(frozen=True, repr=False)
class Artwork:
    width: int
    height: int
    rgba: bytes

    def __post_init__(self) -> None:
        if (
            any(type(v) is not int or not 1 <= v <= ART_MAX_SIDE for v in (self.width, self.height))
            or not isinstance(self.rgba, bytes)
            or len(self.rgba) != 4 * self.width * self.height
        ):
            raise ValueError("invalid artwork")

    def encoded(self) -> str:
        return base64.b64encode(struct.pack(">HH", self.width, self.height) + self.rgba).decode(
            "ascii"
        )

    @classmethod
    def decode(cls, data: object) -> Artwork:
        # Base64 encodes a four-byte dimension header then the RGBA data.
        limit = 4 * ((4 + ART_MAX_BYTES + 2) // 3)
        if not isinstance(data, str) or not 12 <= len(data) <= limit:
            raise ValueError("invalid artwork")
        payload = base64.b64decode(data, validate=True)
        return cls(*struct.unpack(">HH", payload[:4]), payload[4:])


@dataclass(frozen=True)
class Mark:
    page: int
    kind: str
    points: Points
    ink: str = "blue"
    size: int = 2
    text: str = field(default="", repr=False)
    artwork: Artwork | None = field(default=None, repr=False)
    origin: int | None = None
    font: str = "Helvetica-Bold"
    underline: bool = False
    # An absolute HTTPS address or a zero-based destination in the same PDF.
    link: str | int | None = field(default=None, repr=False)
    removed: bool = False
    rich: str = field(default="", repr=False)

    def __post_init__(self) -> None:
        if (
            type(self.page) is not int
            or not 0 <= self.page < 10000
            or type(self.size) is not int
            or not 1 <= self.size <= 72
            or (
                self.origin is not None
                and (
                    type(self.origin) is not int
                    or not 0 <= self.origin < 10000
                    or self.kind
                    not in (
                        "text",
                        "note",
                        "box",
                        "oval",
                        "highlight",
                        "pen",
                        "arrow",
                        *REMOVE_ONLY,
                    )
                )
            )
            or not isinstance(self.kind, str)
            or self.kind not in (*KINDS, *IMAGE_KINDS, "link", *REMOVE_ONLY)
            or type(self.removed) is not bool
            or ((self.removed or self.kind in REMOVE_ONLY) and self.origin is None)
            or (self.kind in IMAGE_KINDS) != (self.artwork is not None)
            or (self.artwork is not None and not isinstance(self.artwork, Artwork))
            or not isinstance(self.ink, str)
            or self.ink not in INKS
            or not isinstance(self.text, str)
            or not isinstance(self.rich, str)
            or not isinstance(self.font, str)
            or type(self.underline) is not bool
        ):
            raise ValueError("invalid mark attributes")
        if self.kind == "link":
            if not ((type(self.link) is int and 0 <= self.link < 10000) or valid_https(self.link)):
                raise ValueError("invalid link destination")
        elif self.link is not None:
            raise ValueError("unexpected link destination")
        if self.kind in TEXT_KINDS:
            face_parts(self.font)
            tables = rich_parts(self.rich, self.text)[2]
            if self.text.strip() or not tables:
                mark_text(self.text)
            elif len(self.text) > 160000 or self.text.strip("\n "):
                raise ValueError("invalid table content")
        elif self.rich or self.text or self.underline or self.font != "Helvetica-Bold":
            raise ValueError("unexpected mark label")
        if (
            not isinstance(self.points, tuple)
            or not 2 <= len(self.points) <= MAX_STROKE
            or (len(self.points) != 2 and self.kind not in FREEHAND)
        ):
            raise ValueError("invalid stroke length")
        for pair in self.points:
            if (
                not isinstance(pair, tuple)
                or len(pair) != 2
                or any(type(v) not in (int, float) or not 0 <= v <= 14400 for v in pair)
            ):
                raise ValueError("invalid mark coordinate")
        x, y, r, b = self.bounds
        if max(r - x, b - y) < 1 or (
            self.kind not in (*FREEHAND, "arrow") and min(r - x, b - y) < 2
        ):
            raise ValueError("empty mark")

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        xs, ys = zip(*self.points, strict=True)
        return min(xs), min(ys), max(xs), max(ys)

    def move(self, dx: float, dy: float, width: float, height: float) -> Mark:
        x, y, r, b = self.bounds
        dx, dy = max(-x, min(width - r, dx)), max(-y, min(height - b, dy))
        return replace(self, points=tuple((px + dx, py + dy) for px, py in self.points))

    @property
    def typeset(self) -> bool:
        if self.kind not in TEXT_KINDS:
            return False
        if self.rich or self.font not in TEXT_FONTS or len(self.text) > 120:
            return True
        try:
            for line in self.text.split("\n"):
                if line:
                    line_width(line, self.font)
        except (ValueError, UnicodeError):
            return True
        return False

    def fit_text(self) -> tuple[float, float, float]:
        """Size and left baseline relative to the mark, in displayed points."""
        x, y, r, b = self.bounds
        w, h = r - x, b - y
        if self.typeset:
            return float(self.size), 0.0, float(self.size)
        pad = min(self.size * 0.24, w * 0.1, h * 0.1)
        lines = self.text.split("\n")
        longest = max(line_width(line, self.font) for line in lines if line)
        size = min(float(self.size), (h - 2 * pad) / (1.3 * len(lines)), (w - 2 * pad) / longest)
        left = (w - longest * size) / 2 if self.kind == "stamp" else pad
        return size, left, (h + (0.66 - 1.3 * (len(lines) - 1)) * size) / 2

    def text_rows(self) -> tuple[tuple[str, float, float, float], ...]:
        """Line, x, baseline and advance shared by the preview and the PDF."""
        size, left, base = self.fit_text()
        w = self.bounds[2] - self.bounds[0]
        rows = []
        for i, line in enumerate(self.text.split("\n")):
            if not line:
                continue  # Keep the baseline gap, without an empty PDF text command.
            width = line_width(line, self.font, size)
            x = (w - width) / 2 if self.kind == "stamp" else left
            rows.append((line, x, base + i * 1.3 * size, width))
        return tuple(rows)

    def artwork_box(self) -> tuple[float, float, float, float]:
        if self.artwork is None:
            raise ValueError("missing image")
        x, y, r, b = self.bounds
        scale = min((r - x) / self.artwork.width, (b - y) / self.artwork.height)
        w, h = scale * self.artwork.width, scale * self.artwork.height
        return (x + r - w) / 2, (y + b - h) / 2, w, h

    def on_page(self, page: int, source: tuple[float, float], dest: tuple[float, float]) -> Mark:
        if page == self.page:
            return self
        if self.kind != "logo" or min(*source, *dest) <= 0:
            raise ValueError("only a logo can repeat")
        return replace(
            self,
            page=page,
            points=tuple(
                (x * dest[0] / source[0], y * dest[1] / source[1]) for x, y in self.points
            ),
        )

    def path(self) -> Points:
        if self.kind != "arrow":
            return self.points
        start, end = self.points
        x, y = end
        angle = math.atan2(y - start[1], x - start[0])
        reach = min(math.dist(start, end) * 0.4, 5 + 3 * self.size)

        def wing(a: float) -> Point:
            return x - reach * math.cos(a), y - reach * math.sin(a)

        return start, end, wing(angle + 0.5), end, wing(angle - 0.5)


def mark_weight(mark: Mark) -> int:
    """Upper bound of the space taken by a mark in a worker request, without its pixels."""
    return (
        len(mark.points) * 40
        + len(mark.text.encode("utf-16-le")) * 3
        + len(mark.rich.encode("utf-8")) * 2
        + len(mark.font) * 6
        + (len(mark.link) if isinstance(mark.link, str) else 0)
        + 224
        + (16 if mark.artwork else 0)
    )


def check_marks(marks: object) -> tuple[Mark, ...]:
    if (
        not isinstance(marks, tuple)
        or not 1 <= len(marks) <= MAX_MARKS
        or not all(isinstance(m, Mark) for m in marks)
        or sum(len(m.points) for m in marks) > MAX_POINTS
        or sum(len(m.artwork.rgba) for m in marks if m.artwork) > ART_MAX_BYTES
        or sum(m.kind == "logo" for m in marks) > 1
        or sum(map(mark_weight, marks)) > MAX_WEIGHT
    ):
        raise ValueError("invalid annotation list")
    origins = [(m.page, m.origin) for m in marks if m.origin is not None]
    if len(origins) != len(set(origins)):
        raise ValueError("duplicate annotation")
    return marks


def read_marks(data: object, *, pixels: bytes = b"") -> tuple[Mark, ...]:
    if not isinstance(data, list) or not 1 <= len(data) <= MAX_MARKS:
        raise ValueError("invalid annotation list")
    if len(pixels) > ART_MAX_BYTES:
        raise ValueError("oversized artwork")
    used = 0
    marks = []
    for row in data:
        if not isinstance(row, dict) or set(row) != set(Mark.__dataclass_fields__):
            raise ValueError("invalid annotation attributes")
        pairs = row["points"]
        if (
            not isinstance(pairs, list)
            or len(pairs) > MAX_STROKE
            or any(not isinstance(p, list) or len(p) != 2 for p in pairs)
        ):
            raise ValueError("invalid annotation points")
        art = None
        value = row["artwork"]
        if value is not None:
            if pixels:
                if (
                    not isinstance(value, list)
                    or len(value) != 2
                    or any(not _int(side, ART_MAX_SIDE, 1) for side in value)
                ):
                    raise ValueError("invalid artwork size")
                width, height = value
                art = Artwork(width, height, pixels[used : used + width * height * 4])
            else:
                art = Artwork.decode(value)
            used += len(art.rgba)
            if used > ART_MAX_BYTES:
                raise ValueError("oversized artwork")
        marks.append(Mark(**{**row, "artwork": art, "points": tuple(tuple(p) for p in pairs)}))
    if pixels and len(pixels) != used:
        raise ValueError("unused artwork")
    return check_marks(tuple(marks))
