"""Bounded indicators for manual privacy review. Never return text samples."""

from __future__ import annotations

import hashlib
import re
import struct
import time
from dataclasses import dataclass, field, replace
from io import BytesIO
from itertools import islice
from math import floor, hypot, isclose

import pikepdf
from PIL import Image, JpegImagePlugin

from priveopdf.engine.pdf_compression import page_boxes

_STAMP_OPS = frozenset(
    ["q", "Q", "cm", "rg", "RG", "g", "G", "k", "K", "w", "J", "j", "re", "f", "F", "f*"]
)
_BAND_HEIGHT = 24


def _has_glyphs(value) -> bool:
    # TJ also accepts numbers for spacing. Only sample the start of long runs.
    parts = islice(value, 64) if isinstance(value, pikepdf.Array) else (value,)
    return any(isinstance(item, pikepdf.String) and item for item in parts)


@dataclass
class _Graphics:
    mode: int = 0
    fill: float = 1
    stroke: float = 1
    fill_white: bool = False
    stroke_white: bool = False
    font: float | None = None
    horizontal: float = 1
    leading: float = 0
    rise: float = 0
    matrix: pikepdf.Matrix = field(default_factory=pikepdf.Matrix)

    clip: tuple[float, float, float, float] | None = None

    def bounds(self, left: float, bottom: float, right: float, top: float):
        # The axis-aligned extent is conservative even after rotation and shear.
        corners = [self.matrix.transform((x, y)) for x in (left, right) for y in (bottom, top)]
        xx, yy = zip(*corners, strict=True)
        return min(xx), min(yy), max(xx), max(yy)

    def restrict(self, bounds) -> None:
        if self.clip is None:
            self.clip = bounds
        else:
            x, y, u, v = self.clip
            a, b, c, d = bounds
            self.clip = (max(x, a), max(y, b), min(u, c), min(v, d))

    def paint(self, op, args, resources) -> None:
        if op == "gs":
            spec = resources.get("/ExtGState", {}).get(str(args[0]), {})
            self.fill = float(spec.get("/ca", self.fill))
            self.stroke = float(spec.get("/CA", self.stroke))
        elif op in {"g", "rg", "k", "cs", "sc", "scn"}:
            self.fill_white = _white(op, args)
        elif op in {"G", "RG", "K", "CS", "SC", "SCN"}:
            self.stroke_white = _white(op.lower(), args)
        elif op == "cm":
            self.matrix = pikepdf.Matrix(*args) @ self.matrix

    def text(self, op, args) -> None:
        if op == "Tr":
            self.mode = int(args[0])
        elif op == "Tf":
            self.font = abs(float(args[1]))
        elif op == "Tz":
            self.horizontal = abs(float(args[0]) / 100)
        elif op == "Ts":
            self.rise = float(args[0])
        elif op == "TL":
            self.leading = float(args[0])

    def inspect(self, line, box, findings: set[str]) -> tuple[float, float] | None:
        paint = []
        if self.mode in (0, 2, 4, 6):
            paint.append((self.fill, self.fill_white))
        if self.mode in (1, 2, 5, 6):
            paint.append((self.stroke, self.stroke_white))
        visible = [(alpha, white) for alpha, white in paint if alpha > 0]
        if not visible:
            findings.add("hidden")
            return None
        if all(alpha <= 0.08 or white for alpha, white in visible):
            findings.add("faint")
        # Text line origins are reliable without font widths. Individual glyph positions
        # and the end of a string are not, so this is only a review hint.
        matrix = line @ self.matrix
        x, y = matrix.transform((0, self.rise))
        if not (box[0] <= x <= box[2] and box[1] <= y <= box[3]):
            findings.add("outside_text")
        if self.clip is not None:
            a, b, c, d = self.clip
            if not (a <= x <= c and b <= y <= d):
                findings.add("clipped")
        height = hypot(matrix.c, matrix.d)
        width = hypot(matrix.a, matrix.b) * self.horizontal
        size = self.font if self.font is not None else 12
        if min(width, height) * size <= 1:
            findings.add("tiny")
        # Probe just above the baseline near the start of the line. No font
        # decoding or text fragments are needed to flag a possible overlap.
        x, y = matrix.transform((0.2 * size * self.horizontal, self.rise + 0.35 * size))
        if not (box[0] <= x <= box[2] and box[1] <= y <= box[3]):
            return None
        if self.clip is not None:
            a, b, c, d = self.clip
            if not (a <= x <= c and b <= y <= d):
                return None
        return x, y


def _white(op, args) -> bool:
    if op == "k":
        return all(float(channel) <= 0.02 for channel in args)
    return op in ("g", "rg") and all(float(channel) >= 0.98 for channel in args)


def _properties(args, resources, findings) -> None:
    if str(args[0]) == "/OC":
        findings.add("layer")
    obj = args[-1]
    if isinstance(obj, pikepdf.Name):
        obj = resources.get("/Properties", {}).get(str(obj))
    if isinstance(obj, pikepdf.Dictionary) and ("/ActualText" in obj or "/Alt" in obj):
        findings.add("alternate")


def _line(op, args, line, state):
    if op == "BT":
        return pikepdf.Matrix()
    if op == "Tm":
        return pikepdf.Matrix(*args)
    if op in ("Td", "TD"):
        if op == "TD":
            state.leading = -float(args[1])
        return pikepdf.Matrix().translated(*map(float, args)) @ line
    if op in ("T*", "'", '"'):
        return pikepdf.Matrix().translated(0, -state.leading) @ line
    return line


@dataclass
class _Scan:
    remaining: int = 400_000
    deadline: float | None = None
    starts: dict[int, set[tuple[float, float]]] = field(default_factory=dict)
    # Bound comparisons independently of the command count. Repeated boxes
    # after thousands of lines must not make inspection quadratic.
    comparisons: int = 4_000_000

    def cover(self, rect, findings, clip=None) -> None:
        if "covered" in findings or not self.starts:
            return
        a, b, c, d = rect
        if clip is not None:
            a, b, c, d = max(a, clip[0]), max(b, clip[1]), min(c, clip[2]), min(d, clip[3])
        if a >= c or b >= d:
            return
        # Compare only nearby rows. Never iterate an unbounded page dimension.
        first, last = floor(b / _BAND_HEIGHT), floor(d / _BAND_HEIGHT)
        rows = range(first, last + 1) if last - first < len(self.starts) else self.starts
        self.comparisons -= len(rows)
        if self.comparisons < 0:
            raise ValueError("limit")
        for row in rows:
            if first <= row <= last and row in self.starts:
                points = self.starts[row]
                self.comparisons -= len(points)
                if self.comparisons < 0:
                    raise ValueError("limit")
                if any(a < x < c and b < y < d for x, y in points):
                    findings.add("covered")
                    return

    def stamp(self, annot, rect, findings) -> None:
        # The editor's unflattened white mask is a small stamp. Only inspect
        # simple, self-contained appearances already sized to their rectangle.
        if not self.starts or "covered" in findings:
            return
        normal = annot.get("/AP", {}).get("/N")
        x, y, u, v = rect
        if (
            not isinstance(normal, pikepdf.Stream)
            or normal.get("/Subtype") != pikepdf.Name.Form
            or normal.get("/Resources")
            or normal.get("/Filter") not in (None, pikepdf.Name.FlateDecode)
            or any(key in normal for key in ("/F", "/Matrix", "/DecodeParms", "/Group"))
            or not 0 < int(normal.get("/Length", 0)) <= 1024
            or not isinstance(normal.get("/BBox"), pikepdf.Array)
            or len(normal.BBox) != 4
            or not all(
                isclose(float(actual), expected, rel_tol=0, abs_tol=0.001)
                for actual, expected in zip(normal.BBox, (0, 0, u - x, v - y), strict=True)
            )
        ):
            return
        state = _Graphics(matrix=pikepdf.Matrix().translated(x, y), clip=rect)
        self.walk(normal, {}, state, rect, findings, stamp_only=True)

    def walk(self, stream, resources, state, box, findings, depth=0, *, stamp_only=False) -> None:
        if depth > 12:
            raise ValueError("limit")
        stack = []
        line = pikepdf.Matrix()
        rect = None
        other_path = clipping = axis_aligned = False
        if self.deadline is not None and time.monotonic() > self.deadline:
            raise ValueError("limit")
        for args, command in pikepdf.parse_content_stream(stream):
            self.remaining -= 1
            if self.remaining < 0 or len(stack) > 1024:
                raise ValueError("limit")
            if (
                self.remaining % 1024 == 0
                and self.deadline is not None
                and time.monotonic() > self.deadline
            ):
                raise ValueError("limit")
            op = str(command)
            if stamp_only and op not in _STAMP_OPS:
                return
            if op == "re":
                x, y, w, h = map(float, args)
                other_path |= rect is not None
                rect = state.bounds(x, y, x + w, y + h)
                m = state.matrix
                axis_aligned = m.b == m.c == 0 or m.a == m.d == 0
            elif op in ("m", "l", "c", "v", "y"):
                other_path = True
            elif op in ("W", "W*"):
                clipping = True
            elif op in ("n", "S", "s", "f", "F", "f*", "B", "B*", "b", "b*"):
                if rect is not None and not other_path:
                    if axis_aligned and op not in ("n", "S", "s") and state.fill >= 0.98:
                        self.cover(rect, findings, state.clip)
                    if clipping:
                        state.restrict(rect)
                rect = None
                other_path = clipping = False
            elif op == "q":
                stack.append(replace(state))
            elif op == "Q" and stack:
                state = stack.pop()
            elif op in {"BDC", "DP"}:
                _properties(args, resources, findings)
            elif op == "Do":
                obj = resources.get("/XObject", {}).get(str(args[0]))
                if obj is not None:
                    self.external(obj, resources, state, box, findings, depth)
            else:
                state.paint(op, args, resources)
                state.text(op, args)
                line = _line(op, args, line, state)
                if op in ("Tj", "TJ", "'", '"'):
                    point = state.inspect(line, box, findings)
                    if point is not None and "covered" not in findings and _has_glyphs(args[-1]):
                        self.starts.setdefault(floor(point[1] / _BAND_HEIGHT), set()).add(point)

    def external(self, obj, resources, state, box, findings, depth):
        if "/OC" in obj:
            findings.add("layer")
        if obj.get("/Subtype") == pikepdf.Name.Form:
            matrix = pikepdf.Matrix(*obj.get("/Matrix", [])) @ state.matrix
            nested = replace(state, matrix=matrix)
            if "/BBox" in obj:
                nested.restrict(nested.bounds(*map(float, obj.BBox)))
            self.walk(
                obj,
                obj.get("/Resources", resources),
                nested,
                box,
                findings,
                depth + 1,
            )


def _page_markers(page, media, box, findings, scan):
    if box[0] > media[0] or box[1] > media[1] or box[2] < media[2] or box[3] < media[3]:
        findings.add("cropped")
    if "/Thumb" in page.obj:
        findings.add("thumbnail")
    for annot in page.obj.get("/Annots", []):
        if annot is None:  # A deleted object: nothing left to hide.
            continue
        hidden = int(annot.get("/F", 0)) & (1 | 2 | 32)
        if hidden:
            findings.add("hidden_note")
        if annot.get("/Subtype") == pikepdf.Name.Redact:
            findings.add("pending_redaction")
        if "/OC" in annot:
            findings.add("layer")
        if "/Rect" in annot:
            left, bottom, right, top = map(float, annot.Rect)
            if left >= box[2] or bottom >= box[3] or right <= box[0] or top <= box[1]:
                findings.add("hidden_note")
                continue
            kind = annot.get("/Subtype")
            if hidden or kind not in (pikepdf.Name.Stamp, pikepdf.Name.Square):
                continue
            if float(annot.get("/CA", 1)) < 0.98:
                continue
            if kind == pikepdf.Name.Stamp:
                scan.stamp(annot, (left, bottom, right, top), findings)
            elif isinstance(annot.get("/IC"), pikepdf.Array) and len(annot.IC) in (1, 3, 4):
                scan.cover((left, bottom, right, top), findings)


def page_signals(pdf: pikepdf.Pdf, *, deadline: float | None = None) -> dict[str, list[int]]:
    """Page numbers only. Deliberately keep confirmed render modes apart from hints."""
    signals: dict[str, list[int]] = {}
    scan = _Scan(deadline=deadline)
    for n, page in enumerate(pdf.pages, 1):
        findings: set[str] = set()
        media, box = page_boxes(page)
        scan.starts.clear()
        scan.walk(page, page.resources, _Graphics(), box, findings)
        # Annotations are painted after the page content.
        _page_markers(page, media, box, findings, scan)
        for key in sorted(findings):
            signals.setdefault(key, []).append(n)
    return signals


@dataclass
class PhotoMetadata:
    """Bound JPEG inspection and lossless tag removal across all reachable streams."""

    remaining: int = 64 * 1024**2
    pixels: int = 50_000_000

    def check(self, obj: pikepdf.Object, *, remove: bool = False) -> bool:
        if not isinstance(obj, pikepdf.Stream) or obj.get("/Subtype") != pikepdf.Name.Image:
            return False
        filters = obj.get("/Filter")
        if not isinstance(filters, (pikepdf.Array, pikepdf.Name)):
            return False
        names = filters if isinstance(filters, pikepdf.Array) else [filters]
        if pikepdf.Name.DCTDecode not in names:
            return False
        size = obj.get("/Length")
        if len(names) != 1 or type(size) is not int or not 0 < size <= self.remaining:
            raise ValueError("unsupported JPEG stream")
        self.remaining -= size
        data = obj.read_raw_bytes()
        if len(data) != size:
            raise ValueError("invalid JPEG size")
        try:
            with BytesIO(data) as source, JpegImagePlugin.JpegImageFile(source) as photo:
                last = _jpeg_end(data)
                if not data[last:].strip(b"\0\t\n\f\r \xff"):
                    last = size  # Plain padding.
                if last == size and not any(_private_tag(*tag) for tag in photo.applist):
                    return False
                pixels = photo.width * photo.height
                if not 0 < pixels <= min(self.pixels, 20_000_000):
                    raise ValueError("image limit")
                self.pixels -= pixels
                if remove:
                    clean = _without_photo_tags(photo, data, source.tell(), last)
                    params = obj.get("/DecodeParms")
                    if params is not None and not isinstance(
                        params, (pikepdf.Dictionary, pikepdf.Array)
                    ):
                        raise ValueError("invalid JPEG parameters")
                    obj.write(clean, filter=filters, decode_parms=params)
            return True
        except (
            OSError,
            SyntaxError,
            IndexError,
            KeyError,
            struct.error,
            ArithmeticError,
            Image.DecompressionBombError,
        ) as exc:
            raise ValueError("unreadable JPEG") from exc


# Every marker except the ones without a length: restarts, start of image, temporary.
_JPEG_MARKER = re.compile(rb"\xff([^\x00\x01\xd0-\xd8\xff])")


def _jpeg_end(data: bytes) -> int:
    """End of the image that is shown. A phone can store another one, or a video, after it."""
    position = 0
    while marker := _JPEG_MARKER.search(data, position):
        position = marker.end()
        if marker[1] == b"\xd9":
            return position
        # Skip the whole segment: a thumbnail inside has an end marker of its own.
        position += int.from_bytes(data[position : position + 2], "big")
    return len(data)


def _private_tag(kind: str, payload: bytes) -> bool:
    # MPF lists the images stored after the first one.
    return kind in {"APP1", "APP13", "COM"} or (kind == "APP2" and payload.startswith(b"MPF\0"))


def _without_photo_tags(
    photo: JpegImagePlugin.JpegImageFile, data: bytes, end: int, last: int
) -> bytes:
    """Keep the compressed scan and colour profile. Verify the decoded pixels as well."""
    result = bytearray()
    keep = offset = 0
    retained = []
    for kind, payload in photo.applist:
        marker = 0xFE if kind == "COM" else 0xE0 + int(kind[3:])
        block = bytes((255, marker)) + (len(payload) + 2).to_bytes(2, "big") + payload
        start = data.find(block, offset, end)
        if start < 0:
            raise ValueError("ambiguous marker")
        offset = start + len(block)
        if _private_tag(kind, payload):
            result.extend(data[keep:start])
            keep = offset
        else:
            retained.append((kind, payload))
    result.extend(data[keep:last])
    clean = bytes(result)
    with JpegImagePlugin.JpegImageFile(BytesIO(clean)) as checked:
        if (
            checked.applist != retained
            or checked.mode != photo.mode
            or checked.size != photo.size
            or hashlib.sha256(photo.tobytes()).digest()
            != hashlib.sha256(checked.tobytes()).digest()
        ):
            raise ValueError("JPEG changed")
    return clean
