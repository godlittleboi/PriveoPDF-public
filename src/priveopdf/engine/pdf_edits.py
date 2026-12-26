"""Write printable PDF annotations with self-contained normal appearances."""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path

import pikepdf
from pikepdf import Array, Dictionary, Name
from PIL import Image

from priveopdf.domain.edits import (
    ART_MAX_SIDE,
    ART_THUMBNAIL_SIDE,
    INKS,
    PAPER,
    REMOVE_ONLY,
    TEXT_KINDS,
    Artwork,
    Mark,
)
from priveopdf.domain.errors import InvalidPdfError, UnsupportedPdfFeatureError
from priveopdf.domain.watermark_layout import encode_text
from priveopdf.engine.pdf_watermark import _balance, _free_name, _own_resources, _rotation, page_box


@dataclass(frozen=True)
class _Expected:
    page: int
    index: int
    rect: tuple[float, ...]
    appearance: bytes
    subtype: str
    image: Artwork | None
    flags: int = 4
    overlay: str = ""
    content_digest: bytes = b""
    story_digest: bytes = b""
    link: str | int | None = field(default=None, repr=False)


def read_artwork(path: Path, *, thumbnail: bool = False) -> Artwork:
    """Only decoded, downsampled RGBA crosses from the confined worker."""
    from priveopdf.engine.pdf_creation import (
        MAX_IMAGE_BYTES,
        _read_source,
        screen_colors,
        still_image,
        turn_upright,
    )

    with still_image(_read_source(path, MAX_IMAGE_BYTES), ("JPEG", "PNG")) as image:
        side = ART_THUMBNAIL_SIDE if thumbnail else ART_MAX_SIDE
        # By default Pillow first divides a large picture, which it cannot do in 16-bit grey.
        gap = None if image.mode == "I;16" else 2.0
        image.thumbnail((side, side), Image.Resampling.LANCZOS, gap)
        turn_upright(image)
        rgba = screen_colors(image).convert("RGBA")
        if not rgba.getbbox():
            raise InvalidPdfError()
        return Artwork(rgba.width, rgba.height, rgba.tobytes())


def _image(pdf: pikepdf.Pdf, art: Artwork) -> pikepdf.Object:
    with Image.frombytes("RGBA", (art.width, art.height), art.rgba) as image:
        rgb = pdf.make_stream(image.convert("RGB").tobytes())
        alpha = pdf.make_stream(art.rgba[3::4])
        for obj in (rgb, alpha):
            obj.Type = Name.XObject
            obj.Subtype = Name.Image
            obj.Width = art.width
            obj.Height = art.height
            obj.BitsPerComponent = 8
        rgb.ColorSpace = Name.DeviceRGB
        alpha.ColorSpace = Name.DeviceGray
        rgb.SMask = alpha
        return rgb


def _display_size(page: pikepdf.Page) -> tuple[float, float]:
    x, y, r, b = page_box(page)
    return (b - y, r - x) if _rotation(page) % 180 else (r - x, b - y)


def _add_sheet(pdf: pikepdf.Pdf) -> None:
    """Continue on a page of the same visible size and unit as the last one."""
    last = pdf.pages[-1]
    page = pdf.add_blank_page(page_size=_display_size(last))
    if "/UserUnit" in last.obj:
        page.obj.UserUnit = last.obj.UserUnit


def _numbers(*values: float) -> str:
    return " ".join(f"{v:.5f}" for v in values)


def _rgb(color: tuple[int, int, int]) -> str:
    return _numbers(*(c / 255 for c in color))


def _appearance(mark: Mark, left: float, top: float) -> tuple[str, Dictionary]:
    x, y, r, b = mark.bounds
    w, h = r - x, b - y
    ink = _rgb(INKS[mark.ink])
    local = Dictionary()
    line = mark.size
    ops = [f"{ink} RG {ink} rg {line} w 1 J 1 j"]
    kind = mark.kind

    def rect(op: str) -> None:
        ops.append(f"0 0 {_numbers(w, h)} re {op}")

    if kind in TEXT_KINDS:
        size = mark.fit_text()[0]
        if kind == "note":
            ops.append(f"{_rgb(PAPER)} rg")
            rect("f")
        if kind == "stamp":
            ops.append(f"{min(2, size / 8):.4f} w")
            rect("S")
        local.Font = Dictionary(
            F1=Dictionary(
                Type=Name.Font,
                Subtype=Name.Type1,
                BaseFont=Name("/" + mark.font),
                Encoding=Name.WinAnsiEncoding,
            )
        )
        for text, dx, base, width in mark.text_rows():
            label = encode_text(text).hex()
            ops.append(f"{ink} rg BT /F1 {size:.5f} Tf {_numbers(dx, h - base)} Td <{label}> Tj ET")
            if mark.underline:
                y_line = h - base - 0.12 * size
                ops.append(
                    f"{size * 0.055:.5f} w {_numbers(dx, y_line)} m "
                    f"{_numbers(dx + width, y_line)} l S"
                )
    elif mark.artwork:
        ix, iy, iw, ih = mark.artwork_box()
        if kind == "logo":
            local.ExtGState = Dictionary(G=Dictionary(Type=Name.ExtGState, ca=0.35))
            ops.append("/G gs")
        ops.append(f"{_numbers(iw, 0, 0, ih, ix - x, b - iy - ih)} cm /Logo Do")
    elif kind == "highlight":
        local.ExtGState = Dictionary(G=Dictionary(Type=Name.ExtGState, ca=0.42, BM=Name.Multiply))
        ops.append("/G gs")
        rect("f")
    elif kind == "cover":
        ops.append("1 g")
        rect("f")
    elif kind == "box":
        rect("S")
    elif kind == "oval":
        a, c = w / 2, h / 2
        u, v = a * 0.55228475, c * 0.55228475
        ops.extend(
            (
                f"{_numbers(0, c)} m",
                f"{_numbers(0, c + v, a - u, h, a, h)} c",
                f"{_numbers(a + u, h, w, c + v, w, c)} c",
                f"{_numbers(w, c - v, a + u, 0, a, 0)} c",
                f"{_numbers(a - u, 0, 0, c - v, 0, c)} c h S",
            )
        )
    else:
        for i, (px, py) in enumerate(mark.path()):
            ops.append(f"{_numbers(px - x, b - py)} {'l' if i else 'm'}")
        ops.append("S")
    return f"1 0 0 1 {_numbers(x - left, top - b)} cm\n" + "\n".join(ops), local


def _link_annotation(
    pdf: pikepdf.Pdf,
    page: pikepdf.Page,
    rect: tuple[float, ...],
    target: str | int | None,
    retiring: set[int],
) -> Dictionary:
    # Two overlapping click targets could activate a different action in another reader.
    for index, existing in enumerate(page.obj.Annots):
        if index in retiring:
            continue
        if not isinstance(existing, Dictionary) or existing.get("/Subtype") not in (
            Name.Link,
            Name.Widget,
        ):
            continue
        a, b, c, d = map(float, existing.Rect)
        x, y, r, t = rect
        if min(r, max(a, c)) > max(x, min(a, c)) and min(t, max(b, d)) > max(y, min(b, d)):
            raise UnsupportedPdfFeatureError()
    obj = Dictionary(
        Type=Name.Annot, Subtype=Name.Link, Rect=Array(rect), Border=Array([0, 0, 0]), F=0
    )
    if type(target) is int and 0 <= target < len(pdf.pages):
        obj.Dest = Array([pdf.pages[target].obj, Name.Fit])
    elif isinstance(target, str):
        obj.A = Dictionary(S=Name.URI, URI=target)
    else:
        raise InvalidPdfError()
    return obj


def _verify_link(pdf: pikepdf.Pdf, obj: pikepdf.Object, target: str | int) -> bool:
    if list(obj.Border) != [0, 0, 0] or set(obj.keys()) != {
        "/Type",
        "/Subtype",
        "/Rect",
        "/Border",
        "/F",
        "/Dest" if type(target) is int else "/A",
    }:
        return False
    if type(target) is int:
        return (
            isinstance(obj.Dest, Array)
            and len(obj.Dest) == 2
            and obj.Dest[0].objgen == pdf.pages[target].objgen
            and obj.Dest[1] == Name.Fit
        )
    return (
        isinstance(obj.A, Dictionary)
        and set(obj.A.keys()) == {"/S", "/URI"}
        and obj.A.S == Name.URI
        and isinstance(obj.A.URI, pikepdf.String)
        and str(obj.A.URI) == target
    )


def _annotation(
    pdf: pikepdf.Pdf,
    page: pikepdf.Page,
    mark: Mark,
    images: dict[Artwork, pikepdf.Object],
    retiring: set[int],
    typeset: pikepdf.Object | None = None,
) -> tuple[Dictionary, tuple[float, ...], bytes]:
    x0, y0, x1, y1 = page_box(page)
    turn = _rotation(page) // 90
    width, height = x1 - x0, y1 - y0
    if turn % 2:
        width, height = height, width
    x, y, r, b = mark.bounds
    # /UserUnit scales the page and its annotations together: no conversion here.
    if r > width + 0.05 or b > height + 0.05:
        raise InvalidPdfError()
    if mark.kind in TEXT_KINDS and mark.fit_text()[0] < 3:
        raise InvalidPdfError()
    # Preserve even horizontal and vertical strokes. Include both wings of an arrow.
    xs, ys = zip(*mark.path(), strict=True)
    pad = (
        0.0
        if mark.kind in ("cover", "highlight", "note", "text", "link")
        else (1.0 if mark.kind == "stamp" else mark.size / 2)
    )
    left, top = max(0.0, min(xs) - pad), max(0.0, min(ys) - pad)
    right, bottom = min(width, max(xs) + pad), min(height, max(ys) + pad)
    w, h = right - left, bottom - top
    if w <= 0 or h <= 0:
        raise InvalidPdfError()

    def position(px: float, py: float) -> tuple[float, float]:
        return ((x0 + px, y1 - py), (x0 + py, y0 + px), (x1 - px, y0 + py), (x1 - py, y1 - px))[
            turn
        ]

    ax, ay = position(left, top)
    bx, by = position(right, bottom)
    rect = (min(ax, bx), min(ay, by), max(ax, bx), max(ay, by))
    if mark.kind == "link":
        return _link_annotation(pdf, page, rect, mark.link, retiring), rect, b""
    turn_matrix = (
        (1, 0, 0, 1, 0, 0),
        (0, 1, -1, 0, h, 0),
        (-1, 0, 0, -1, w, h),
        (0, -1, 1, 0, 0, w),
    )[turn]
    if typeset is not None:
        resources = Dictionary(XObject=Dictionary(Story=typeset))
        # XObject coordinates originate at the bottom of the typeset sheet.
        sheet_top = float(typeset.BBox[3])
        body = ""
        if mark.kind == "note":
            body += f"{_rgb(PAPER)} rg 0 0 {_numbers(w, h)} re f\n"
        if mark.kind == "stamp":
            body += f"{_rgb(INKS[mark.ink])} RG 1 w 0 0 {_numbers(w, h)} re S\n"
        body += f"1 0 0 1 {_numbers(x - left, bottom - y - sheet_top)} cm /Story Do"
    else:
        body, resources = _appearance(mark, left, bottom)
        if mark.kind in TEXT_KINDS:
            # Readers index fonts in a form XObject by their indirect object ID.
            resources.Font.F1 = pdf.make_indirect(resources.Font.F1)
    data = ("q " + _numbers(*turn_matrix) + " cm\n" + body + "\nQ\n").encode("ascii")
    ap = pdf.make_stream(data)
    ap.Type = Name.XObject
    ap.Subtype = Name.Form
    ap.BBox = Array([0, 0, abs(ax - bx), abs(ay - by)])
    if mark.artwork:
        if mark.artwork not in images:
            images[mark.artwork] = _image(pdf, mark.artwork)
        resources.XObject = Dictionary(Logo=images[mark.artwork])
    ap.Resources = resources
    kinds = {
        "box": Name.Square,
        "oval": Name.Circle,
        "pen": Name.Ink,
        "signature": Name.Ink,
        "arrow": Name.Line,
        "text": Name.FreeText,
        "note": Name.FreeText,
        "highlight": Name.Highlight,
    }
    subtype = kinds.get(mark.kind, Name.Stamp)
    obj = Dictionary(
        Type=Name.Annot,
        Subtype=subtype,
        F=4,
        Rect=Array(rect),
        AP=Dictionary(N=ap),
        C=Array([c / 255 for c in INKS[mark.ink]]),
        Border=Array([0, 0, 0]),
    )
    if mark.kind in TEXT_KINDS:
        obj.Contents = mark.text
        if mark.font.startswith("@"):
            obj.PriveoFamily = mark.font
        else:
            obj.PriveoFont = Name("/" + mark.font)
        if mark.rich:
            obj.PriveoLayout = mark.rich
        obj.PriveoUnderline = mark.underline
    if mark.kind == "note":
        obj.PriveoNote = True
    if subtype == Name.FreeText:
        # A reader that redraws a free text fills its box with /C, letters in /DA.
        del obj.C
        if mark.kind == "note":
            obj.C = Array([c / 255 for c in PAPER])
        obj.DA = f"/F1 {mark.fit_text()[0]:.4f} Tf {_rgb(INKS[mark.ink])} rg"
    elif subtype == Name.Ink:
        obj.InkList = Array([Array([v for p in mark.points for v in position(*p)])])
    elif subtype == Name.Highlight:
        obj.QuadPoints = Array([v for p in ((x, y), (r, y), (x, b), (r, b)) for v in position(*p)])
    elif subtype == Name.Line:
        obj.L = Array([v for p in mark.points for v in position(*p)])
        obj.LE = Array([Name("/None"), Name.OpenArrow])
    if subtype in (Name.Ink, Name.Line, Name.Square, Name.Circle):
        obj.BS = Dictionary(W=mark.size, S=Name.S)
    return obj, rect, data


def _embed(
    pdf: pikepdf.Pdf,
    page: pikepdf.Page,
    additions: list[tuple[int, pikepdf.Object]],
    expected: list[_Expected],
) -> None:
    # Copy both dictionaries. They may be inherited or shared by unrelated pages.
    resources = Dictionary(dict(_own_resources(pdf, page).items()))
    old = resources.get("/XObject", Dictionary())
    if not isinstance(old, Dictionary):
        raise InvalidPdfError()
    objects = Dictionary(dict(old.items()))
    resources.XObject = objects
    page.obj.Resources = resources
    commands = bytearray()
    for i, form in additions:
        key = _free_name(objects, "PriveoMark", form)
        objects[key] = form
        x, y = expected[i].rect[:2]
        commands.extend(f"q 1 0 0 1 {_numbers(x, y)} cm {key} Do Q\n".encode("ascii"))
        expected[i] = replace(expected[i], overlay=key)
    page.contents_coalesce()
    existing = page.obj.get("/Contents")
    original = existing.read_bytes() if isinstance(existing, pikepdf.Stream) else b""
    excess, unclosed, in_text = _balance(existing)
    merged = (
        b"q\n" * (1 + excess)
        + original
        + (b"\nET" if in_text else b"")
        + b"\nQ" * (1 + unclosed)
        + b"\n"
        + commands
    )
    page.obj.Contents = pdf.make_stream(merged)
    fingerprint = hashlib.sha256(merged).digest()
    for i, _ in additions:
        expected[i] = replace(expected[i], content_digest=fingerprint)


@dataclass(frozen=True)
class _Remaining:
    page: int
    count: int
    digest: bytes


def _remaining(page: pikepdf.Page, number: int, skip: set[int]) -> _Remaining:
    """Protect the order, identities, bounds and normal appearances of the neighbours."""
    digest = hashlib.sha256()
    budget = 32 * 1024**2
    count = 0
    for index, obj in enumerate(page.obj.get("/Annots", Array())):
        if index in skip:
            continue
        if obj is None:  # A deleted object keeps its place in the list, and shows nothing.
            count += 1
            digest.update(b"null")
            continue
        if not isinstance(obj, Dictionary) or len(obj.Rect) != 4:
            raise InvalidPdfError()
        count += 1
        rect = tuple(float(v) for v in obj.Rect)
        digest.update(repr((str(obj.Subtype), rect, obj.get("/F", 0))).encode())
        for key in ("/NM", "/Contents", "/T", "/Subj", "/AS"):
            value = obj.get(key)
            if value is not None and not isinstance(value, (pikepdf.String, Name)):
                raise InvalidPdfError()
            raw = bytes(value) if value is not None else b""
            budget -= len(raw)
            if budget < 0:
                raise InvalidPdfError()
            digest.update(hashlib.sha256(raw).digest())
        normal = obj.get("/AP", Dictionary()).get("/N")
        if normal is None:
            continue
        streams = sorted(normal.items()) if isinstance(normal, Dictionary) else [("", normal)]
        for label, stream in streams:
            if not isinstance(stream, pikepdf.Stream):
                raise InvalidPdfError()
            raw = stream.read_bytes()
            budget -= len(raw)
            if budget < 0:
                raise InvalidPdfError()
            digest.update(label.encode())
            digest.update(hashlib.sha256(raw).digest())
    return _Remaining(number, count, digest.digest())


def _remove_originals(
    pdf: pikepdf.Pdf, removals: dict[int, set[int]], expected: list[_Expected]
) -> list[_Expected | _Remaining]:
    from priveopdf.engine.pdf_cleanup import _dictionaries

    checks: list[_Expected | _Remaining] = []
    removed = set()
    for number, indices in removals.items():
        page = pdf.pages[number]
        checks.append(_remaining(page, number, indices))
        old = page.obj.Annots
        for i in indices:
            if old[i].is_indirect:
                removed.add(old[i].objgen)
        page.obj.Annots = Array(obj for i, obj in enumerate(old) if i not in indices)
    # A reply on another page, a shared annotation or a form tree may still point
    # to the original. Refuse the copy instead of following or severing such a link.
    if removed and any(obj.objgen in removed for obj in _dictionaries(pdf)):
        raise InvalidPdfError()
    for item in expected:
        shift = sum(i < item.index for i in removals.get(item.page, ()))
        checks.append(replace(item, index=item.index - shift) if shift else item)
    return checks


def apply_marks(
    pdf: pikepdf.Pdf, marks: Sequence[Mark], *, flatten: bool = False, continuation_pages: int = 0
) -> list[_Expected | _Remaining]:
    expected: list[_Expected] = []
    removals: dict[int, set[int]] = {}
    inserts: dict[int, list[tuple[int, pikepdf.Object]]] = {}
    seen = set()
    expanded: list[tuple[Mark, pikepdf.Object | None, bool]] = []
    images: dict[Artwork, pikepdf.Object] = {}
    original_count = len(pdf.pages)
    # Only explicit targets on previewed sheets need allocation in advance.
    # The text layout itself can still extend the document below.
    target = max((max(m.page, m.link if type(m.link) is int else -1) for m in marks), default=-1)
    if (
        not original_count
        or type(continuation_pages) is not int
        or continuation_pages != max(0, target + 1 - original_count)
        or continuation_pages > 1000
        or target >= 10000
        or any(m.origin is not None and m.page >= original_count for m in marks)
    ):
        raise InvalidPdfError()
    for _ in range(continuation_pages):
        _add_sheet(pdf)
    logo = None
    for mark in marks:
        # Only new additions may be flattened. Continuations of an imported
        # note need new slots, but still belong to the original annotation.
        embed = flatten and mark.origin is None and mark.kind != "link"
        if mark.kind == "logo":
            # Expand only after pagination, at the original stacking order.
            if logo is not None:
                raise InvalidPdfError()
            logo = (len(expanded), mark)
        elif mark.typeset and not mark.removed:
            from priveopdf.engine.annotation_text import rendered_pages

            if mark.page >= len(pdf.pages):
                raise InvalidPdfError()
            pieces = rendered_pages(pdf, mark)
            if mark.origin is not None and pieces[0][0].page != mark.page:
                # Blank opening lines may push the whole note onto a later
                # page. Retire its old slot using the same reference checks.
                expanded.append((replace(mark, removed=True), None, False))
            for piece, form in pieces:
                if piece.page >= original_count + 1000:
                    raise InvalidPdfError()
                while piece.page >= len(pdf.pages):
                    _add_sheet(pdf)
                expanded.append((piece, form, embed))
        else:
            expanded.append((mark, None, embed))
    if logo is not None:
        if len(pdf.pages) > 500:
            raise InvalidPdfError()
        slot, stamp = logo
        size = _display_size(pdf.pages[stamp.page])
        expanded[slot:slot] = [
            (stamp.on_page(i, size, _display_size(p)), None, flatten)
            for i, p in enumerate(pdf.pages)
        ]
    # A new destination can reuse an old hotspot that is being removed.
    # Only genuine original indices are included, never newly appended links.
    for mark, _, _ in expanded:
        if mark.removed and mark.origin is not None:
            removals.setdefault(mark.page, set()).add(mark.origin)
    # Resolve original indices before appending any new annotation to this document.
    originals: dict[int, dict[int | None, Mark]] = {}
    for number in {mark.page for mark in marks if mark.origin is not None}:
        from priveopdf.engine.pdf_annotation_import import editable_marks

        if number >= len(pdf.pages):
            raise InvalidPdfError()
        originals[number] = {m.origin: m for m in editable_marks(pdf.pages[number], number)}
    for mark, typeset, embed in expanded:
        if mark.page >= len(pdf.pages):
            raise InvalidPdfError()
        page = pdf.pages[mark.page]
        if not embed and mark.page not in seen:
            current = page.obj.get("/Annots", Array())
            if not isinstance(current, Array) or len(current) > 10000:
                raise InvalidPdfError()
            # A PDF may share an indirect array across different pages.
            page.obj.Annots = Array(current)
            seen.add(mark.page)
        if mark.origin is not None:
            original = originals[mark.page].pop(mark.origin, None)
            if original is None or original.kind != mark.kind:
                raise InvalidPdfError()
            if mark.removed:
                continue
        if mark.kind in REMOVE_ONLY:
            raise InvalidPdfError()
        obj, rect, data = _annotation(
            pdf, page, mark, images, removals.get(mark.page, set()), typeset
        )
        if mark.origin is not None:
            source = page.obj.Annots[mark.origin]
            obj.F = int(source.get("/F", 0))
            for key in ("/NM", "/T", "/Subj", "/CreationDate", "/Contents"):
                if key in source and key not in obj:
                    obj[key] = source[key]
        expected.append(
            _Expected(
                mark.page,
                mark.origin if mark.origin is not None else (-1 if embed else len(page.obj.Annots)),
                rect,
                hashlib.sha256(data).digest(),
                str(obj.Subtype),
                mark.artwork,
                flags=int(obj.F),
                link=mark.link,
                story_digest=hashlib.sha256(typeset.read_bytes()).digest()
                if typeset is not None
                else b"",
            )
        )
        if mark.origin is not None:
            page.obj.Annots[mark.origin] = pdf.make_indirect(obj)
        elif embed:
            inserts.setdefault(mark.page, []).append((len(expected) - 1, obj.AP.N))
        else:
            page.obj.Annots.append(pdf.make_indirect(obj))
    for number, items in inserts.items():
        _embed(pdf, pdf.pages[number], items, expected)
    if removals:
        return _remove_originals(pdf, removals, expected)
    return list(expected)


def marked_fingerprints(
    corrected: tuple[tuple[bytes, ...], ...],
    expected: Sequence[_Expected | _Remaining],
    count: int,
) -> tuple[tuple[bytes, ...], ...]:
    """Only flattened overlays change streams. Overflow starts on blank pages."""
    streams = list(corrected)
    streams.extend([(hashlib.sha256(b"").digest(),)] * (count - len(streams)))
    for item in expected:
        if isinstance(item, _Expected) and item.overlay:
            streams[item.page] = (item.content_digest,)
    return tuple(streams)


def verify_marks(pdf: pikepdf.Pdf, expected: Sequence[_Expected | _Remaining]) -> bool:
    try:
        verified = set()
        hashes: dict[int, bytes] = {}
        for check in expected:
            if isinstance(check, _Remaining):
                if _remaining(pdf.pages[check.page], check.page, set()) != check:
                    return False
                continue
            page = pdf.pages[check.page].obj
            if check.overlay:
                if check.page not in hashes:
                    hashes[check.page] = hashlib.sha256(page.Contents.read_bytes()).digest()
                if hashes[check.page] != check.content_digest:
                    return False
                appearance = page.Resources.XObject[check.overlay]
            else:
                obj = page.Annots[check.index]
                if (
                    obj.Type != Name.Annot
                    or check.flags != obj.F
                    or str(obj.Subtype) != check.subtype
                    or any(
                        abs(float(v) - want) > 0.001
                        for v, want in zip(obj.Rect, check.rect, strict=True)
                    )
                ):
                    return False
                if check.link is not None:
                    if not _verify_link(pdf, obj, check.link):
                        return False
                    continue
                appearance = obj.AP.N
            if (
                appearance.Subtype != Name.Form
                or hashlib.sha256(appearance.read_bytes()).digest() != check.appearance
            ):
                return False
            if check.story_digest:
                story = appearance.Resources.XObject.Story
                if (
                    story.Subtype != Name.Form
                    or hashlib.sha256(story.read_bytes()).digest() != check.story_digest
                ):
                    return False
            if check.image:
                art = check.image
                tile = appearance.Resources.XObject.Logo
                key = (tile.objgen, art)
                if key not in verified:
                    if (
                        tile.Width != art.width
                        or tile.Height != art.height
                        or tile.SMask.read_bytes() != art.rgba[3::4]
                    ):
                        return False
                    rgb = tile.read_bytes()
                    if any(rgb[i::3] != art.rgba[i::4] for i in range(3)):
                        return False
                    verified.add(key)
    except (IndexError, KeyError, AttributeError, ValueError, TypeError, pikepdf.PdfError):
        return False
    return bool(expected)
