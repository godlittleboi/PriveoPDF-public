"""Edit one drawing occurrence, cloning only its chain of shared Form XObjects."""

from __future__ import annotations

import hashlib
import math
import zlib
from dataclasses import dataclass, replace
from decimal import Decimal
from pathlib import Path

import pikepdf
from pikepdf import ContentStreamInstruction as Instruction
from pikepdf import Dictionary, Matrix, Name, Operator, Stream

from priveopdf.domain.errors import PdfModError
from priveopdf.engine.pdf_cleanup import content_fingerprints
from priveopdf.engine.pdf_compression import (
    SignedPdfError,
    _geometry,
    _reject_signatures,
    pdf_syntax_warnings,
    reject_decompression_bombs,
)
from priveopdf.engine.pdf_creation import MAX_IMAGE_BYTES, _read_source, _rgb_pixels
from priveopdf.engine.pdf_share import _save_raw_streams
from priveopdf.engine.pdf_text_edit import (
    TextMissing,
    TextUnsupported,
    _check_font_encoding,
    _decoded_length,
    _instructions,
    _runs,
)
from priveopdf.engine.pdf_watermark import _rotation, page_box

type Box = tuple[float, float, float, float]
type Point = tuple[float, float]
# Map displayed points back to each clip's own axes, even through skewed groups.
type Clips = tuple[tuple[Matrix, Box], ...]
_PATH = {"m": 2, "l": 2, "c": 6, "v": 4, "y": 4, "h": 0, "re": 4}
_PAINT = {"S", "s", "f", "F", "f*", "B", "B*", "b", "b*"}
_MAX_OBJECTS = 500
_MAX_DEPTH = 4
_FORM_KEYS = {
    "/Type",
    "/Subtype",
    "/FormType",
    "/Group",
    "/BBox",
    "/Matrix",
    "/Name",
    "/Resources",
    "/Length",
    "/Filter",
    "/DL",
}


@dataclass(frozen=True)
class _Form:
    stream: Stream
    call: int
    contents: list[Instruction]


@dataclass(frozen=True)
class _Item:
    kind: str
    start: int
    stop: int
    matrix: Matrix
    points: tuple[Point, ...]
    position: int | None = None
    parents: tuple[_Form, ...] = ()
    clips: Clips = ()
    text_safe: bool = True

    @property
    def bounds(self) -> Box:
        xs, ys = zip(*self.points, strict=True)
        return min(xs), min(ys), max(xs), max(ys)


def _numbers(op: Instruction, count: int) -> list[float]:
    if len(op.operands) != count or any(not isinstance(v, (int, Decimal)) for v in op.operands):
        raise ValueError("layout")
    values = [float(v) for v in op.operands]
    if any(not math.isfinite(v) or abs(v) > 1e7 for v in values):
        raise ValueError("layout")
    return values


def _corners(x: float, y: float, w: float, h: float) -> list[Point]:
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def _mapped(matrix: Matrix, points: list[Point]) -> tuple[Point, ...]:
    mapped = tuple(matrix.transform(point) for point in points)
    if not mapped or any(not math.isfinite(x) or abs(x) > 1e7 for p in mapped for x in p):
        raise ValueError("layout")
    return mapped


def _fits(points: tuple[Point, ...], clips: Clips) -> bool:
    for inverse, (left, top, right, bottom) in clips:
        for point in points:
            x, y = inverse.transform(point)
            if not (left - 1e-6 <= x <= right + 1e-6 and top - 1e-6 <= y <= bottom + 1e-6):
                return False
    return True


def _clip(clips: Clips, matrix: Matrix, bounds: Box) -> Clips | None:
    a, b, c, d, _, _ = matrix.shorthand
    if len(clips) >= 16 or abs(a * d - b * c) < 1e-10:
        return None
    return (*clips, (matrix.inverse(), bounds))


def _opacity(resources: Dictionary, op: Instruction) -> bool:
    states = resources.get("/ExtGState")
    if not isinstance(states, Dictionary) or len(op.operands) != 1:
        return False
    settings = states.get(str(op.operands[0]))
    return (
        isinstance(settings, Dictionary)
        and not set(settings.keys()) - {"/Type", "/CA", "/ca", "/BM", "/AIS", "/SMask"}
        and settings.get("/SMask", Name("/None")) == Name("/None")
    )


def _in_view(bounds: Box, width: float, height: float) -> bool:
    left, top, right, bottom = bounds
    return (
        min(left, top) >= -0.01
        and right <= width + 0.01
        and bottom <= height + 0.01
        and max(right - left, bottom - top) >= 1
    )


def _frame(page: pikepdf.Page) -> tuple[Matrix, float, float]:
    x, y, r, b = page_box(page)
    if float(page.obj.get("/UserUnit", 1)) != 1:
        raise ValueError("layout")
    turn = _rotation(page) // 90
    matrix = (
        Matrix(1, 0, 0, -1, -x, b),
        Matrix(0, 1, 1, 0, -y, -x),
        Matrix(-1, 0, 0, 1, r, -y),
        Matrix(0, -1, -1, 0, b, r),
    )[turn]
    return (matrix, b - y, r - x) if turn % 2 else (matrix, r - x, b - y)


def _placement(op: Instruction) -> Matrix:
    if str(op.operator) == "Tm":
        return Matrix(*_numbers(op, 6))
    return Matrix(1, 0, 0, 1, *_numbers(op, 2))


def _text(
    resources: Dictionary, ops: list[Instruction], start: int, stop: int, matrix: Matrix
) -> _Item | None:
    # A single visible text show at one explicit origin. Leave all font, colour
    # and spacing operators intact so later text inherits the very same state.
    if stop - start > 24 or stop - start < 4 or str(ops[stop - 1].operator) not in ("Tj", "TJ"):
        return None
    position = None
    for i in range(start + 1, stop - 1):
        key = str(ops[i].operator)
        if key in ("Tm", "Td") and position is None:
            position = i
        elif key not in ("Tf", "rg", "g", "k", "TL"):
            return None
    if position is None:
        return None
    run = _runs(ops[start : stop + 1])[0]
    if (
        not run.font
        or not 0 < float(run.size) <= 500
        or not run.data.strip()
        or len(run.data) > 240
    ):
        return None
    fonts = resources.get("/Font")
    entry = fonts.get(run.font) if isinstance(fonts, Dictionary) else None
    if not isinstance(entry, Dictionary):
        return None
    try:
        _check_font_encoding(entry, run, b"")
    except TextUnsupported:
        return None
    font = str(entry.get("/BaseFont", ""))
    if not font.startswith(("/Helvetica", "/Times-", "/Courier")):
        return None
    local = _placement(ops[position])
    size = float(run.size)
    if font.startswith("/Courier"):
        width = 0.6 * size * len(run.data)
    else:
        from priveopdf.domain.watermark_layout import text_width

        try:
            width = text_width(run.data.decode("cp1252"), size)
        except ValueError:
            return None
    area = _mapped(local @ matrix, _corners(0, -size * 0.24, width, size * 1.1))
    return _Item("text", stop - 1, stop, matrix, area, position)


def _drawings(
    ops: list[Instruction],
    resources: Dictionary,
    matrix: Matrix,
    clips: Clips | None,
    *,
    text_safe: bool,
) -> list[_Item]:
    objects = resources.get("/XObject", Dictionary())
    if not isinstance(objects, Dictionary):
        raise ValueError("layout")
    found = []
    stack = []
    start = None
    i = 0
    while i < len(ops):
        op = ops[i]
        key = str(op.operator)
        item = None
        if key == "q":
            stack.append((matrix, text_safe, clips))
        elif key == "Q":
            if not stack:
                raise ValueError("layout")
            matrix, text_safe, clips = stack.pop()
        elif key == "cm":
            matrix = Matrix(*_numbers(op, 6)) @ matrix
        elif key == "BT":
            start = i
            while i < len(ops) and str(ops[i].operator) != "ET":
                if str(ops[i].operator) in ("Tr", "Ts", "Tc", "Tw", "Tz", "gs"):
                    text_safe = False
                if str(ops[i].operator) == "Tr" and _numbers(ops[i], 1)[0] >= 4:
                    # The text outlines become a non-rectangular clip at ET.
                    clips = None
                if str(ops[i].operator) in ("cm", "q", "Q"):
                    raise ValueError("layout")
                i += 1
            if i >= len(ops):
                raise ValueError("layout")
            if text_safe:
                item = _text(resources, ops, start, i, matrix)
        elif key in ("m", "re"):
            start = i
            points = []
            while i < len(ops) and (part := str(ops[i].operator)) in _PATH:
                values = _numbers(ops[i], _PATH[part])
                if part == "re":
                    points.extend(_corners(*values))
                else:
                    points.extend(zip(values[::2], values[1::2], strict=True))
                i += 1
            if i >= len(ops):
                raise ValueError("layout")
            end = str(ops[i].operator)
            if end in _PAINT:
                item = _Item("shape", start, i + 1, matrix, _mapped(matrix, points))
            elif end in ("W", "W*"):
                # PDF saves clipping in graphics state. Unsupported paths remain
                # unselectable until the corresponding Q restores the previous clip.
                if (
                    clips is not None
                    and key == "re"
                    and i == start + 1
                    and i + 1 < len(ops)
                    and str(ops[i + 1].operator) == "n"
                ):
                    x, y, w, h = _numbers(op, 4)
                    rect = min(x, x + w), min(y, y + h), max(x, x + w), max(y, y + h)
                    clips = _clip(clips, matrix, rect)
                else:
                    clips = None
            elif end != "n":
                raise ValueError("layout")
        elif key == "Do" and len(op.operands) == 1:
            obj = objects.get(str(op.operands[0]))
            if not isinstance(obj, Stream):
                raise ValueError("layout")
            if obj.get("/Subtype") == Name.Image:
                item = _Item("image", i, i + 1, matrix, _mapped(matrix, _corners(0, 0, 1, 1)))
            elif obj.get("/Subtype") == Name.Form and "/BBox" in obj:
                a, b, c, d = map(float, obj.BBox)
                local = Matrix(*map(float, obj.get("/Matrix", [1, 0, 0, 1, 0, 0])))
                item = _Item(
                    "group", i, i + 1, matrix, _mapped(local @ matrix, _corners(a, b, c - a, d - b))
                )
        elif key in ("Tr", "Ts", "Tc", "Tw", "Tz") or (key == "gs" and not _opacity(resources, op)):
            text_safe = False
            if key == "Tr" and _numbers(op, 1)[0] >= 4:
                clips = None
        elif key in _PATH or key in _PAINT or key == "ET":
            raise ValueError("layout")
        if item and clips is not None and _fits(item.points, clips):
            if len(found) >= _MAX_OBJECTS:
                raise ValueError("limit")
            found.append(replace(item, clips=clips, text_safe=text_safe))
        i += 1
    if stack:
        raise ValueError("layout")
    return found


def _items(
    page: pikepdf.Page, ops: list[Instruction], nested: bool
) -> tuple[list[_Item], float, float]:
    """Bound the whole tree, including repeated references, not only each stream."""
    frame, width, height = _frame(page)
    budget = 2 * 1024**2
    operators = 50_000 - len(ops)
    result = []

    def visit(
        contents: list[Instruction],
        resources: Dictionary,
        matrix: Matrix,
        clips: Clips,
        parents: tuple[_Form, ...],
        text_safe: bool,
    ) -> None:
        nonlocal budget, operators
        entries = _drawings(contents, resources, matrix, clips, text_safe=text_safe)
        for item in entries:
            if not _in_view(item.bounds, width, height):
                continue
            if len(result) >= _MAX_OBJECTS:
                raise ValueError("limit")
            result.append(replace(item, parents=parents))
            if item.kind != "group" or not nested or len(parents) >= _MAX_DEPTH:
                continue
            name = str(contents[item.start].operands[0])
            form = resources.XObject[name]
            if not isinstance(form, Stream) or any(f.stream.objgen == form.objgen for f in parents):
                raise ValueError("layout")
            # Preserve the transparency group's isolated compositing on the
            # clone. External references and tagged forms stay indivisible.
            group = form.get("/Group")
            if group is not None and (
                not isinstance(group, Dictionary)
                or group.get("/S") != Name.Transparency
                or set(group.keys()) - {"/Type", "/S", "/CS", "/I", "/K"}
            ):
                continue
            inner = form.get("/Resources")
            if (
                set(form.keys()) - _FORM_KEYS
                or not isinstance(inner, Dictionary)
                or form.get("/FormType", 1) != 1
            ):
                continue
            local = Matrix(*map(float, form.get("/Matrix", [1, 0, 0, 1, 0, 0]))) @ item.matrix
            x, y, right, bottom = map(float, form.BBox)
            limits = _clip(item.clips, local, (x, y, right, bottom))
            if limits is None:
                continue
            try:
                budget -= _decoded_length(form, budget)
            except TextUnsupported:
                raise ValueError("layout") from None
            if budget < 0:
                raise ValueError("limit")
            child = []
            for op in pikepdf.parse_content_stream(form):
                operators -= 1
                if operators < 0:
                    raise ValueError("limit")
                if not isinstance(op, Instruction):
                    raise ValueError("layout")
                child.append(op)
            if any(
                str(op.operator) in ("BDC", "BMC")
                or (str(op.operator) == "gs" and not _opacity(inner, op))
                for op in child
            ):
                continue
            scope = _Form(form, item.start, child)
            visit(child, inner, local, limits, (*parents, scope), item.text_safe)

    visit(ops, page.resources, frame, (), (), True)
    return result, width, height


def _wrap(ops: list[Instruction], matrix: Matrix) -> list[Instruction]:
    return [
        Instruction([], Operator("q")),
        Instruction([Decimal(f"{n:.12f}") for n in matrix.shorthand], Operator("cm")),
        *ops,
        Instruction([], Operator("Q")),
    ]


def _register(resources: Dictionary, stream: Stream) -> tuple[Dictionary, Name]:
    """Never extend a resource dictionary that other occurrences may share."""
    copied = Dictionary(dict(resources.items()))
    objects = Dictionary(dict(resources.XObject.items()))
    i = 0
    while f"/PriveoObject{i}" in objects:
        i += 1
    key = Name(f"/PriveoObject{i}")
    objects[key] = stream
    copied.XObject = objects
    return copied, key


def _new_image(
    pdf: pikepdf.Pdf, resources: Dictionary, item: _Item, path: Path
) -> tuple[Dictionary, list[Instruction]]:
    fmt = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG"}.get(path.suffix.lower())
    if not fmt:
        raise ValueError("image")
    try:
        width, height, pixels = _rgb_pixels(_read_source(path, MAX_IMAGE_BYTES), fmt, 64 * 1024**2)
    except PdfModError:
        raise ValueError("image") from None
    image = Stream(
        pdf,
        zlib.compress(pixels),
        Type=Name.XObject,
        Subtype=Name.Image,
        Width=width,
        Height=height,
        ColorSpace=Name.DeviceRGB,
        BitsPerComponent=8,
        Filter=Name.FlateDecode,
    )
    resources, key = _register(resources, image)
    # Fit inside the existing image's axes, keeping aspect, orientation and centre.
    a, b, c, d, _, _ = item.matrix.shorthand
    w, h = math.hypot(a, b), math.hypot(c, d)
    if min(w, h) < 0.01:
        raise ValueError("layout")
    scale = min(w / width, h / height)
    x, y = width * scale / w, height * scale / h
    return resources, _wrap(
        [Instruction([key], Operator("Do"))], Matrix(x, 0, 0, y, (1 - x) / 2, (1 - y) / 2)
    )


def _apply(
    pdf: pikepdf.Pdf,
    page: pikepdf.Page,
    ops: list[Instruction],
    item: _Item,
    action: str,
    image: Path | None,
    shift: tuple[int, int],
    w: float,
    h: float,
    scale: tuple[int, int],
) -> bytes:
    page_ops = ops
    resources = page.resources
    if item.parents:
        scope = item.parents[-1]
        ops = scope.contents
        resources = scope.stream.Resources
        if not isinstance(resources, Dictionary):
            raise ValueError("layout")
    if action == "object_remove":
        del ops[item.start : item.stop]
    elif action == "object_replace" and item.kind == "image" and image:
        resources, replacement = _new_image(pdf, resources, item, image)
        ops[item.start : item.stop] = replacement
    elif action in ("object_move", "object_resize"):
        dx, dy = shift
        sx, sy = scale[0] / 100, scale[1] / 100
        left, top, right, bottom = item.bounds
        dest = (
            left + dx,
            top + dy,
            left + dx + (right - left) * sx,
            top + dy + (bottom - top) * sy,
        )
        if dest == item.bounds or not _in_view(dest, w, h):
            raise ValueError("outside")
        # Convert an on-screen transform, anchored at the top left, into
        # the coordinate system of this occurrence (including crop + rotation).
        change = Matrix(sx, 0, 0, sy, dx + left * (1 - sx), dy + top * (1 - sy))
        if not _fits(tuple(change.transform(p) for p in item.points), item.clips):
            raise ValueError("outside")
        local = item.matrix @ change @ item.matrix.inverse()
        if not all(math.isfinite(n) and abs(n) < 1e7 for n in local.shorthand):
            raise ValueError("layout")
        if item.position is not None:
            # The single placement is relative to BT's identity text matrix.
            # Change only Tm, keeping the original bytes and inherited font size.
            placement = _placement(ops[item.position]) @ local
            values = [Decimal(f"{n:.12f}") for n in placement.shorthand]
            ops[item.position] = Instruction(values, Operator("Tm"))
        else:
            ops[item.start : item.stop] = _wrap(ops[item.start : item.stop], local)
    else:
        raise ValueError("layout")
    data = pikepdf.unparse_content_stream(ops)
    for level in reversed(range(len(item.parents))):
        form = item.parents[level]
        clone = Stream(pdf, data)
        for key in ("/Type", "/Subtype", "/FormType", "/BBox", "/Matrix", "/Name", "/Group"):
            if key in form.stream:
                clone[key] = form.stream[key]
        clone.Resources = resources
        parent = item.parents[level - 1] if level else None
        original = parent.stream.Resources if parent else page.resources
        if not isinstance(original, Dictionary):
            raise ValueError("layout")
        resources, key = _register(original, clone)
        owner = parent.contents if parent else page_ops
        owner[form.call] = Instruction([key], Operator("Do"))
        data = pikepdf.unparse_content_stream(owner)
    if item.parents or action == "object_replace":
        page.Resources = resources
    return data


def _resources(page: pikepdf.Page, nested: bool) -> dict[str, bytes]:
    # Include resources of cloned groups, with a shared budget and no decoding.
    seen: dict[tuple[int, int], bytes] = {}
    remaining = 128 * 1024**2
    entries = 4096

    def visit(resources: Dictionary, depth: int) -> dict[str, bytes]:
        nonlocal remaining, entries
        digest = {}
        objects = resources.get("/XObject", Dictionary())
        if not isinstance(objects, Dictionary):
            raise ValueError("layout")
        entries -= len(objects)
        if depth > 8 or entries < 0:
            raise ValueError("limit")
        for key, obj in objects.items():
            if not isinstance(obj, Stream):
                raise ValueError("layout")
            if obj.objgen not in seen:
                if int(obj.get("/Length", -1)) > remaining:
                    raise ValueError("limit")
                raw = obj.read_raw_bytes()
                remaining -= len(raw)
                if remaining < 0:
                    raise ValueError("limit")
                checksum = hashlib.sha256(raw)
                inner = obj.get("/Resources")
                if nested and obj.get("/Subtype") == Name.Form and isinstance(inner, Dictionary):
                    for name, value in sorted(visit(inner, depth + 1).items()):
                        encoded = name.encode("utf-8")
                        checksum.update(len(encoded).to_bytes(4))
                        checksum.update(encoded)
                        checksum.update(value)
                seen[obj.objgen] = checksum.digest()
            digest[str(key)] = seen[obj.objgen]
        return digest

    return visit(page.resources, 0)


def edit_objects(
    source: Path,
    target: Path | None,
    action: str,
    number: int,
    index: int,
    dx: int,
    dy: int,
    image: Path | None,
    *,
    scale_x: int = 100,
    scale_y: int = 100,
    nested: bool = False,
) -> dict:
    if (
        any(type(x) is not int for x in (number, index, dx, dy))
        or type(nested) is not bool
        or any(type(n) is not int or not 5 <= n <= 1000 for n in (scale_x, scale_y))
        or ((scale_x, scale_y) != (100, 100)) != (action == "object_resize")
        or max(abs(dx), abs(dy)) > 14400
        or not 1 <= number <= 500
        or bool(image) != (action == "object_replace")
        or (action not in ("object_move", "object_resize") and (dx or dy))
    ):
        raise ValueError("layout")
    with pikepdf.open(source, attempt_recovery=False) as pdf:
        if pdf.is_encrypted or "/OCProperties" in pdf.Root or "/StructTreeRoot" in pdf.Root:
            raise ValueError("layout")
        if not 1 <= len(pdf.pages) <= 500 or number > len(pdf.pages):
            raise ValueError("pages")
        reject_decompression_bombs(pdf)
        try:
            _reject_signatures(pdf)
        except SignedPdfError:
            raise ValueError("signed") from None
        if pdf_syntax_warnings(pdf):
            raise ValueError("layout")
        page = pdf.pages[number - 1]
        try:
            ops = _instructions(page)
        except TextMissing:
            ops = []
        items, w, h = _items(page, ops, nested)
        if pdf.get_warnings():
            raise ValueError("layout")
        if action == "objects":
            return {
                "pages": len(pdf.pages),
                "items": [[it.kind, *it.bounds] for it in items],
                "depths": [len(it.parents) for it in items],
            }
        if target is None or not 0 <= index < len(items):
            raise ValueError("layout")
        item = items[index]
        geometry = _geometry(pdf)
        expected = list(content_fingerprints(pdf))
        resources = _resources(page, nested)
        data = _apply(pdf, page, ops, item, action, image, (dx, dy), w, h, (scale_x, scale_y))
        page.Contents = Stream(pdf, data)
        check_resources = _resources(page, nested)
        if not resources.items() <= check_resources.items():
            raise ValueError("layout")
        expected[number - 1] = (hashlib.sha256(data).digest(),)
        with target.open("xb") as handle:
            _save_raw_streams(pdf, handle)
        with pikepdf.open(target, attempt_recovery=False) as check:
            if (
                _geometry(check) != geometry
                or pdf_syntax_warnings(check)
                or content_fingerprints(check) != tuple(expected)
                or _resources(check.pages[number - 1], nested) != check_resources
            ):
                raise ValueError("layout")
        return {"bounds": item.bounds, "size": [w, h]}
