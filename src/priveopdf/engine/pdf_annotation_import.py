"""Read supported annotations inside a confined worker, never in the GUI."""

from __future__ import annotations

import io
import math
import re
from dataclasses import replace
from pathlib import Path

import pikepdf
from pikepdf import Array, Dictionary, Name, String

from priveopdf.domain.edits import (
    INKS,
    MAX_MARKS,
    MAX_POINTS,
    MAX_STROKE,
    MAX_WEIGHT,
    TEXT_FONTS,
    Mark,
    check_marks,
    mark_weight,
)
from priveopdf.engine.pdf_watermark import _rotation, page_box

_KINDS = {
    "/FreeText": "text",
    "/Square": "box",
    "/Circle": "oval",
    "/Highlight": "highlight",
    "/Ink": "pen",
    "/Line": "arrow",
    "/Link": "existing_link",
    "/Stamp": "existing_stamp",
}
# No fields, scripts, locked or hidden annotations, alternate
# representations, layered content or threaded discussions.
_UNSUPPORTED = (
    "/FT",
    "/V",
    "/Kids",
    "/Lock",
    "/AF",
    "/PresSteps",
    "/AA",
    "/Parent",
    "/Popup",
    "/IRT",
    "/RC",
    "/OC",
    "/StructParent",
    "/RO",
    "/FS",
    "/Sound",
    "/Redact",
    "/IT",
    "/IC",
    "/CL",
    "/BE",
)


def _coords(value, count: int) -> list[float]:
    if not isinstance(value, Array) or len(value) != count:
        raise ValueError("annotation coordinates")
    result = [float(v) for v in value]
    if not all(math.isfinite(n) and abs(n) <= 100000 for n in result):
        raise ValueError("annotation range")
    return result


def _colour(obj: Dictionary, kind: str) -> str:
    ink = obj.get("/C")
    if ink is None:
        return "yellow" if kind == "highlight" else "black"
    rgb = _coords(ink, 3)
    if any(not 0 <= v <= 1 for v in rgb):
        raise ValueError("annotation colour")
    return min(INKS, key=lambda k: math.dist(INKS[k], [x * 255 for x in rgb]))


def _text_colour(obj: Dictionary, style: str) -> str:
    """Letters take the last fill of /DA. The /C of a free text paints its background."""
    words = style.split()
    fills = [i for i, word in enumerate(words) if word in ("g", "rg", "k")]
    if not fills:
        return "black"
    count = {"g": 1, "rg": 3, "k": 4}[words[fills[-1]]]
    try:
        fill = [min(1.0, max(0.0, float(v))) for v in words[: fills[-1]][-count:]]
    except ValueError:
        return "black"
    if len(fill) != count:
        return "black"
    rgb = [(1 - v) * (1 - fill[3]) for v in fill[:3]] if count == 4 else fill * (3 // count)
    if max(rgb) - min(rgb) < 0.2:
        # By distance alone a grey would turn red or green, and a light one white.
        ink = "white" if min(rgb) > 0.9 else "black"
    else:
        ink = min(INKS, key=lambda k: math.dist(INKS[k], [v * 255 for v in rgb]))
    if (
        ink in ("white", "yellow")
        and len(obj.get("/C", Array()))
        and obj.get("/PriveoNote") is not True
        and _colour(obj, "text") != ink
    ):
        # A copy loses this background: the text must stay readable, and be offered for deletion.
        return "black"
    return ink


def _simple_link(obj: Dictionary) -> bool:
    """Inspect the action kind only. Never follow a link or send its target to the UI."""
    from priveopdf.app.reader_portal import valid_https

    destination = obj.get("/Dest")
    action = obj.get("/A")
    if action is not None:
        if destination is not None or not isinstance(action, Dictionary):
            return False
        if action.get("/S") == Name.URI:
            return (
                set(action.keys()) <= {"/Type", "/S", "/URI"}
                and isinstance(action.get("/URI"), String)
                and valid_https(str(action.URI))
            )
        if action.get("/S") != Name.GoTo or set(action.keys()) - {"/Type", "/S", "/D"}:
            return False
        destination = action.get("/D")
    return (
        isinstance(destination, Array)
        and 2 <= len(destination) <= 6
        and isinstance(destination[0], Dictionary)
        and destination[0].get("/Type") == Name.Page
        and isinstance(destination[1], Name)
    )


def _image_stamp(obj: Dictionary) -> bool:
    ap = obj.get("/AP")
    if not isinstance(ap, Dictionary) or set(ap.keys()) != {"/N"}:
        return False
    normal = ap.N
    if not isinstance(normal, pikepdf.Stream) or normal.get("/Subtype") != Name.Form:
        return False
    images = normal.Resources.XObject
    if not isinstance(images, Dictionary) or len(images) != 1:
        return False
    image = next(iter(images.items()))[1]
    return isinstance(image, pikepdf.Stream) and image.get("/Subtype") == Name.Image


def _read_one(page: pikepdf.Page, number: int, index: int, obj: Dictionary) -> Mark:
    kind = _KINDS[str(obj.Subtype)]
    if (
        any(key in obj for key in _UNSUPPORTED)
        or type(obj.get("/F", 0)) is not int
        or obj.get("/F", 0) not in (0, 4)
        or (kind != "existing_link" and ("/A" in obj or "/Dest" in obj))
        or (kind == "existing_link" and not _simple_link(obj))
        or (kind == "existing_stamp" and not _image_stamp(obj))
        or obj.get("/Type", Name.Annot) != Name.Annot
        or any(
            # The text has its own limits: mark_text and the weight of the page.
            not isinstance(obj[k], String) or (k != "/Contents" and len(bytes(obj[k])) > 4096)
            for k in ("/NM", "/T", "/Subj", "/CreationDate", "/Contents")
            if k in obj
        )
    ):
        raise ValueError("unsupported annotation")
    x0, y0, x1, y1 = page_box(page)
    turn = _rotation(page) // 90

    def display(x: float, y: float) -> tuple[float, float]:
        if not x0 <= x <= x1 or not y0 <= y <= y1:
            raise ValueError("annotation outside page")
        return ((x - x0, y1 - y), (y - y0, x - x0), (x1 - x, y - y0), (y1 - y, x1 - x))[turn]

    left, bottom, right, top = _coords(obj.Rect, 4)
    if right <= left or top <= bottom:
        raise ValueError("invalid rectangle")
    points = (display(left, top), display(right, bottom))
    if kind in ("existing_link", "existing_stamp"):
        return Mark(number, kind, points, origin=index)
    colour = "black" if kind == "text" else _colour(obj, kind)
    size = 2
    text = ""
    font = "Helvetica-Bold"
    underline = False
    rich = ""
    if kind == "text":
        text = str(obj.Contents).replace("\r\n", "\n").replace("\r", "\n")
        style = str(obj.get("/DA", ""))
        if len(style) > 1024:
            raise ValueError("annotation style")
        face = str(obj.get("/PriveoFont", "")).removeprefix("/")
        if face in TEXT_FONTS:
            font = face
        elif not re.search(r"/\S*(?:Bold|B[oO]\b|BI\b)", style):
            font = "Helvetica"
        for key in ("/PriveoLayout", "/PriveoFamily"):
            if key in obj and (not isinstance(obj[key], String) or len(bytes(obj[key])) > 500000):
                raise ValueError("invalid format")
        font = str(obj.get("/PriveoFamily", font))
        rich = str(obj.get("/PriveoLayout", ""))
        underline = obj.get("/PriveoUnderline") is True
        colour = _text_colour(obj, style)
        match = re.search(r"\s([0-9.]{1,12})\s+Tf\b", style)
        size = max(5, min(72, round(float(match[1])))) if match else 12
        if obj.get("/PriveoNote") is True:
            kind = "note"
    elif kind == "highlight":
        quad = _coords(obj.QuadPoints, 8)
        corners = {(x, y) for x, y in zip(quad[::2], quad[1::2], strict=True)}
        if (
            len(corners) != 4
            or len({x for x, _ in corners}) != 2
            or len({y for _, y in corners}) != 2
        ):
            raise ValueError("multiple or skewed highlights")
        points = (display(*min(corners)), display(*max(corners)))
    else:
        border = obj.get("/BS", Dictionary())
        if not isinstance(border, Dictionary) or border.get("/S", Name.S) != Name.S:
            raise ValueError("unsupported border")
        size = max(1, min(16, round(float(border.get("/W", 1)))))
        if kind in ("box", "oval"):
            inset = size / 2
            if left + inset >= right - inset or bottom + inset >= top - inset:
                raise ValueError("empty outline")
            points = (display(left + inset, top - inset), display(right - inset, bottom + inset))
        elif kind == "pen":
            paths = obj.InkList
            if not isinstance(paths, Array) or len(paths) != 1 or not isinstance(paths[0], Array):
                raise ValueError("multiple strokes")
            count = len(paths[0])
            if not 4 <= count <= MAX_STROKE * 2:
                raise ValueError("stroke length")
            coords = _coords(paths[0], count)
            points = tuple(display(x, y) for x, y in zip(coords[::2], coords[1::2], strict=True))
        elif kind == "arrow":
            if not isinstance(obj.LE, Array) or list(obj.LE) != [Name("/None"), Name.OpenArrow]:
                raise ValueError("unsupported arrow")
            a, b, c, d = _coords(obj.L, 4)
            points = (display(a, b), display(c, d))
    mark = Mark(
        number,
        kind,
        points,
        colour,
        size,
        text,
        origin=index,
        font=font,
        underline=underline,
        rich=rich,
    )
    if (
        kind == "text"
        and not any(k in obj for k in ("/PriveoFont", "/PriveoFamily", "/PriveoLayout"))
        and mark.fit_text()[0] < size
    ):
        # Another program wrapped this text in its frame. An empty layout wraps it
        # too, instead of shrinking it to a single line. It needs the height of a
        # line: without that room above the edge of the page, the text shrinks.
        x, y, r, b = mark.bounds
        b = max(b, y + 1.25 * size)
        if b <= (x1 - x0 if turn % 2 else y1 - y0):
            return replace(mark, points=((x, y), (r, b)), rich="[[],[],[]]")
    return mark


def editable_marks(page: pikepdf.Page, number: int) -> tuple[Mark, ...]:
    annotations = page.obj.get("/Annots", Array())
    if not isinstance(annotations, Array) or len(annotations) > 10000:
        raise ValueError("invalid annotations")
    linked = {
        obj[k].objgen
        for obj in annotations
        if isinstance(obj, Dictionary)
        for k in ("/Parent", "/IRT")
        if isinstance(obj.get(k), Dictionary)
    }
    result = []
    points = weight = 0
    for index, obj in enumerate(annotations):
        if not isinstance(obj, Dictionary) or obj.objgen in linked:
            continue
        try:
            mark = _read_one(page, number, index, obj)
        except (ValueError, TypeError, OverflowError, KeyError, AttributeError, pikepdf.PdfError):
            continue
        cost = mark_weight(mark)
        if weight + cost > MAX_WEIGHT:
            continue
        weight += cost
        points += len(mark.points)
        if points > MAX_POINTS or len(result) >= MAX_MARKS:
            break
        result.append(mark)
    return check_marks(tuple(result)) if result else ()


def inspect_page(path: Path, number: int) -> tuple[Mark, ...]:
    with pikepdf.open(path, attempt_recovery=False) as pdf:
        return editable_marks(pdf.pages[number], number)


def annotation_background(path: Path, number: int, excluded: object) -> bytes:
    """Render without originals being replaced, preserving all other annotations."""
    if (
        not isinstance(excluded, list)
        or not 1 <= len(excluded) <= MAX_MARKS
        or any(type(item) is not int for item in excluded)
        or len(set(excluded)) != len(excluded)
    ):
        raise ValueError("annotation indices")
    with pikepdf.open(path, attempt_recovery=False) as pdf, pikepdf.new() as single:
        page = pdf.pages[number]
        if not set(excluded) <= {m.origin for m in editable_marks(page, number)}:
            raise ValueError("annotation unavailable")
        page.obj.Annots = Array(a for i, a in enumerate(page.obj.Annots) if i not in excluded)
        single.pages.append(page)
        output = io.BytesIO()
        single.save(output)
        if output.tell() > 32 * 1024**2:
            raise ValueError("page too large")
        return output.getvalue()
