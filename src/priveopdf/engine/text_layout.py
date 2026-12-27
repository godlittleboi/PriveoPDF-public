"""Recover approximate text positions from the same PDFium selection used for TXT."""

from __future__ import annotations

import itertools
import math
import re
import unicodedata
from bisect import bisect_right
from dataclasses import dataclass
from statistics import median

from PIL import Image, ImageDraw
from PySide6.QtPdf import QPdfDocument

from priveopdf.engine.pdf_photocopy import PhotocopyError, render_pixels


@dataclass(frozen=True, slots=True)
class TextBox:
    text: str
    x: float
    y: float
    width: float
    height: float


type TextRows = list[list[TextBox]]


def _units(text: str) -> int:
    """Length for Qt, which counts UTF-16 units: two for an emoji."""
    return len(text) + sum(c > "\uffff" for c in text)


def _left_out(renderer: QPdfDocument, page: int, text: str, end: int) -> list[tuple[int, int]]:
    """Offset in the text and number of the drawn characters that PDFium leaves out of it.

    It counts U+FFFE and some control characters but drops them, even when the font
    gives such a value to a digit. A blank one is a space: no visible text is lost.
    """
    units = _units(text)
    drawn: list[tuple[int, int]] = []
    unsure: list[tuple[int, int]] = []
    # Halve the page until each range is only made of such characters. Each check reads
    # the page again: a font that gives such a value to its space must not cost minutes.
    checks = max(40, 500_000 // end)
    ranges = [(0, end, units, 0)]
    while ranges:
        low, high, before, after = ranges.pop()  # Lengths of the text from both ends.
        count = high - low - (before - after)
        if not count:
            continue
        found = units - before, count
        if count < high - low:
            if checks <= 0:
                unsure.append(found)
                continue
            checks -= 1
            middle = (low + high) // 2
            rest = renderer.getSelectionAtIndex(page, middle, end - middle).text()
            # QString drops a first U+FFFE, as in read_page.
            kept = _units(rest) + (not text.endswith(rest))
            ranges += [(middle, high, kept, after), (low, middle, before, kept)]
            continue
        if before:
            boxes = renderer.getSelectionAtIndex(page, low, count).bounds()
            visible = any(b.boundingRect().normalized().isValid() for b in boxes)
        else:
            found, ranges = (units, end - low), []
            blank = len(text) - len(text.rstrip())  # PDFium adds spaces that have no box.
            visible = _ink_at_end(renderer, page, max(0, low - 1 - blank))
        if visible:
            checks += 0 if drawn else 5_000_000 // end
            drawn.append(found)
    return sorted(drawn + unsure) if drawn else []


def _ink_at_end(renderer: QPdfDocument, page: int, last: int) -> bool:
    """Whether the last line goes on after `last`: Qt gives no box for what follows the text."""
    lines = renderer.getAllText(page).bounds()
    if not lines:
        return False
    line = lines[-1].boundingRect()
    box = renderer.getSelectionAtIndex(page, last, 1).boundingRectangle()
    same = line.adjusted(-1, -1, 1, 1).contains(box.center())
    left = box.right() + 1 if same else line.left()
    if left >= line.right() or line.height() <= 0:
        return False
    size = renderer.pagePointSize(page)
    try:
        pixels = render_pixels(renderer, page, (size.width(), size.height()), 144)
    except PhotocopyError:
        return False
    with Image.frombytes("RGB", (pixels.width, pixels.height), pixels.pixels) as image:
        area = 2 * left, 2 * line.top(), 2 * line.right(), 2 * line.bottom()
        colours = image.crop(area).convert("L").getcolors(1)
        return colours is None  # More than one shade: something is drawn there.


def read_page(renderer: QPdfDocument, page: int) -> str:
    """Page text at Qt's offsets: U+FFFE is a hyphen at a line end, U+FFFF an unreadable glyph.

    PDFium writes U+FFFE for both. Only a hyphen stands between a letter and a
    character drawn on another line; dropping the glyph would change an amount.
    """
    whole = renderer.getAllText(page)
    text = whole.text()
    end = whole.endIndex()
    if (
        text
        and end > _units(text)
        and not renderer.getSelectionAtIndex(page, 0, 1).text()
        and renderer.getSelectionAtIndex(page, 1, end - 1).text() != text
    ):
        # QString takes a first U+FFFE for a byte order mark: it drops it and swaps the
        # bytes of the whole page. Any U+FFFE that follows then reads U+FEFF.
        first = 1 + len(text) - len(text.lstrip("\ufeff"))
        text = "\ufffe" * first + renderer.getSelectionAtIndex(page, first, end - first).text()
    # PDFium counts some characters that it leaves out of the text.
    units = _units(text)
    missing = end - units
    lost = _left_out(renderer, page, text, end) if text and missing else []
    hyphens = set()
    start = before = 0
    # Each check reads the page again: bound their number by its length.
    checks = 50_000_000 // (len(text) + 1)
    for match in re.finditer(r"(?<=[^\W\d_])\ufffe(?=[^\W_])", text):
        checks -= 1 + missing.bit_length()
        if checks < 0:
            break
        previous = match.start() - 1
        before += _units(text[start:previous])
        start = previous
        # Offset of the letter: where the rest of the page no longer holds it. Read from
        # its start, a page that begins with such characters gives shifted lengths.
        offset = bisect_right(
            range(before + missing),
            before - units,
            before,
            key=lambda i: -_units(renderer.getSelectionAtIndex(page, i + 1, end - i - 1).text()),
        )
        selected = renderer.getSelectionAtIndex(page, offset, _units(text[start : start + 3]))
        boxes = [polygon.boundingRect() for polygon in selected.bounds()]
        if boxes and abs(boxes[-1].center().y() - boxes[0].center().y()) > 0.55 * max(
            boxes[0].height(), boxes[-1].height()
        ):
            hyphens.add(match.start())
    text = re.sub("\ufffe", lambda m: m[0] if m.start() in hyphens else "\uffff", text)
    if lost:
        data = bytearray(text.encode("utf-16-le", "surrogatepass"))
        for offset, count in reversed(lost):
            data[2 * offset : 2 * offset] = b"\xff\xff" * count
        text = data.decode("utf-16-le", "surrogatepass")
    return text


def page_text(text: str) -> str:
    """Rejoin a word hyphenated at a line end. Before a digit, the hyphen was a printed one."""
    return re.sub(r"\ufffe(?=\d)", "-", text).replace("\ufffe", "")


def _words(renderer: QPdfDocument, page: int, text: str) -> list[TextBox]:
    # Each Qt call performs a native selection. Bound work separately from TXT.
    if len(text) > 100_000 or any(
        unicodedata.bidirectional(c) in {"R", "AL", "RLE", "RLO", "RLI"} for c in text
    ):
        return []
    words: list[TextBox] = []
    ends: list[tuple[int, int]] = []
    turned = False
    start = offset = 0
    for match in re.finditer(r"\S+", text):
        if len(words) >= 5000:
            return []
        offset += _units(text[start : match.start()])
        start = match.start()
        # Offsets index Qt's own text. A rejoined word stays where its first part
        # is drawn: a box spanning both lines would reorder the row.
        head = match[0].split("\ufffe", 1)[0] or match[0]
        selected = renderer.getSelectionAtIndex(page, offset, _units(head))
        rect = selected.boundingRectangle()
        if min(rect.width(), rect.height()) < 0:  # On a turned page.
            turned, rect = True, rect.normalized()
        # Qt rounds to whole points: a lone colon or dash often has no width or height.
        bounds = rect.x(), rect.y(), max(1.0, rect.width()), max(1.0, rect.height())
        if (
            selected.text() != head
            or rect.isNull()
            or not all(math.isfinite(v) and abs(v) <= 14400 for v in bounds)
        ):
            return []
        if word := page_text(match[0]):
            words.append(TextBox(word, *bounds))
            if len(head) > 1:
                ends.append((offset, offset + _units(head[:-1])))
    # Turned the wrong way, words form no rows: their last letter is not on the
    # right of the first. A sample bounds the native calls.
    sample = ends[:: len(ends) // 20 + 1] if turned else []
    upright = 0
    for pair in sample:
        first, last = (
            renderer.getSelectionAtIndex(page, i, 1).boundingRectangle().center() for i in pair
        )
        upright += last.x() - first.x() > abs(last.y() - first.y())
    return [] if turned and 2 * upright <= len(sample) else words


def layout_text(renderer: QPdfDocument, page: int, text: str) -> TextRows:
    """Group aligned words into rows and fields. An empty layout requests plain text."""
    return [_fields(row) for row in _group(_words(renderer, page, text))]


def _group(words: list[TextBox]) -> TextRows:
    rows: TextRows = []
    for word in sorted(words, key=lambda w: w.y + w.height / 2):
        if not rows:
            rows.append([word])
            continue
        anchor = rows[-1][0]
        offset = (word.y + word.height / 2) - (anchor.y + anchor.height / 2)
        # A blank to fill in is drawn just under the other words of its line.
        gap = word.y - (anchor.y + anchor.height)
        blank = not word.text.strip("._") and gap <= max(3, 0.8 * anchor.height)
        if offset > 0.55 * max(word.height, anchor.height) and not blank:
            rows.append([word])
        else:
            rows[-1].append(word)
    return rows


def _fields(row: list[TextBox]) -> list[TextBox]:
    fields: list[TextBox] = []
    for word in sorted(row, key=lambda w: w.x):
        if fields:
            previous = fields[-1]
            gap = word.x - (previous.x + previous.width)
            if gap <= max(8, 1.4 * max(previous.height, word.height)):
                left, top = previous.x, min(previous.y, word.y)
                right = max(previous.x + previous.width, word.x + word.width)
                bottom = max(previous.y + previous.height, word.y + word.height)
                fields[-1] = TextBox(
                    previous.text + " " + word.text, left, top, right - left, bottom - top
                )
                continue
        fields.append(word)
    return fields


def _column(columns: list[TextBox], box: TextBox) -> int:
    """Labels can be left aligned and values right aligned or centred."""
    best = -1
    error = max(10.0, box.height)
    for i, reference in enumerate(columns):
        delta = box.x - reference.x
        span = box.width - reference.width
        distance = min(abs(delta), abs(delta + span), abs(delta + span / 2))
        if distance <= error:
            best, error = i, distance
    return best


def _columns(group: TextRows) -> list[TextBox]:
    # A table need not contain a single complete row. Extend the fullest
    # observed row only for other anchors repeated on distinct rows.
    columns = list(max(group, key=len))
    pending: list[TextBox] = []
    for row in group:
        additions = []
        for box in row:
            if _column(columns, box) >= 0:
                continue
            if _column(pending, box) >= 0:
                if len(columns) == 64:
                    return []
                columns.append(box)
            elif len(pending) + len(additions) < 64:
                additions.append(box)
        pending.extend(additions)
    return sorted(columns, key=lambda b: b.x)


def table_rows(rows: TextRows, grids: list[RuledTable] | None = None) -> list[list[str]]:
    """Infer blanks only in aligned text outside the already identified grids."""
    result = [[box.text for box in row] for row in rows]
    ends = {t.start: t.stop for t in grids or []}
    start = 0
    while start < len(rows):
        if start in ends:
            start = ends[start]
            continue
        if not 2 <= len(rows[start]) <= 64:
            start += 1
            continue
        end = start + 1
        while end < len(rows) and end not in ends and 1 <= len(rows[end]) <= 64:
            prev, current = rows[end - 1][0], rows[end][0]
            if current.y - prev.y > max(34, 3.6 * max(current.height, prev.height)):
                break
            # Do not pull unrelated paragraphs into the preceding table.
            if len(rows[end]) == len(rows[end - 1]) == 1:
                break
            end += 1
        group = rows[start:end]
        columns = _columns(group)
        for i in range(start, end):
            if len(rows[i]) >= len(columns):
                continue
            occupied = -1
            cells = [""] * len(columns)
            for box in rows[i]:
                column = _column(columns, box)
                if column <= occupied:
                    break
                occupied = column
                cells[column] = box.text
            else:
                # A single trailing line at the left may be prose, not a row.
                if len(rows[i]) > 1 or occupied > 0 or i < end - 1:
                    result[i] = cells
        start = end
    return result


type _Coord = tuple[int, int]
type _Rules = dict[int, list[_Coord]]


@dataclass(slots=True)
class RuledTable:
    start: int  # First and past-last visual rows replaced by the grid
    stop: int
    x: list[int]  # PDF points, measured from the displayed top-left corner
    y: list[int]
    font_size: float
    cells: list[list[str]]
    origins: list[list[_Coord]]
    spans: dict[_Coord, _Coord]  # (row, column) -> (height, width), including 1x1


def _rules(image: Image.Image) -> _Rules:
    """Thin lines of at least 10 points, joining the two sides of a raster stroke."""
    data = image.tobytes()
    width = image.width
    rules: _Rules = {}
    count = 0
    start = -2
    last = -2
    streaks = re.compile(rb"\x00{20,}")
    for y in range(image.height):
        scan = data[y * width : (y + 1) * width]
        if b"\0" * 20 not in scan:
            continue
        runs = [(m.start(), m.end()) for m in streaks.finditer(scan)]
        count += len(runs)
        if count > 4096:
            return {}
        if y != last + 1:
            start = y
            rules[start] = runs
        elif y - start >= 6:
            rules.pop(start, None)  # A solid background is not a boundary.
        elif sum(b - a for a, b in runs) > sum(b - a for a, b in rules[start]):
            rules[start] = runs
        last = y
    return rules


def _cuts(rules: _Rules, lo: int, hi: int, start: int, end: int) -> list[int]:
    cuts = [
        n
        for n, runs in rules.items()
        if lo - 4 <= n <= hi + 4 and any(a < end - 4 and b > start + 4 for a, b in runs)
    ]
    if len(cuts) < 3 or abs(cuts[0] - lo) > 4 or abs(cuts[-1] - hi) > 4:
        return []
    # Separations smaller than the stroke tolerance are ambiguous.
    return cuts if all(b - a > 8 for a, b in itertools.pairwise(cuts)) else []


def _walls(rules: _Rules, lines: list[int], cuts: list[int]) -> list[list[bool]]:
    """Refuse a broken or unrelated stroke ending partway through a cell."""
    walls = []
    for line in lines:
        row = []
        for lo, hi in itertools.pairwise(cuts):
            present = False
            for a, b in rules[line]:
                if a >= hi - 4 or b <= lo + 4:
                    continue
                if a > lo + 4 or b < hi - 4:
                    return []
                present = True
            row.append(present)
        walls.append(row)
    return walls if all(walls[0]) and all(walls[-1]) else []


def _regions(
    horizontal: list[list[bool]], vertical: list[list[bool]]
) -> tuple[list[list[_Coord]], dict[_Coord, _Coord]]:
    """Open edges join neighbours only when the entire region is rectangular."""
    origins: list[list[_Coord]] = []
    spans: dict[_Coord, _Coord] = {}
    for i, row in enumerate(horizontal[:-1]):
        current: list[_Coord] = []
        for j, top in enumerate(row):
            left = vertical[j][i]
            if top and left:
                origin = i, j
            else:
                origin = current[-1] if top else origins[i - 1][j]
                if (not left and current[-1] != origin) or (left and origin[1] != j):
                    return [], {}
            r, c = origin
            if top and r != i:
                return [], {}
            spans[origin] = (i - r + 1, max(spans.get(origin, (0, 0))[1], j - c + 1))
            current.append(origin)
        origins.append(current)
    if sum(h * w for h, w in spans.values()) != len(origins) * len(origins[0]):
        return [], {}
    return origins, spans


def _table(
    words: list[TextBox], horizontal: _Rules, vertical: _Rules, x: list[int], y: list[int]
) -> RuledTable | None:
    if not 3 <= len(x) <= 65 or not 3 <= len(y) <= 257 or (len(x) - 1) * (len(y) - 1) > 5000:
        return None
    h = _walls(horizontal, y, x)
    v = _walls(vertical, x, y)
    if not h or not v:
        return None
    origins, spans = _regions(h, v)
    if not spans:
        return None
    contents: dict[_Coord, list[TextBox]] = {}
    for word in words:
        i = bisect_right(y, 2 * word.y + word.height) - 1
        j = bisect_right(x, 2 * word.x + word.width) - 1
        if not 0 <= i < len(y) - 1 or not 0 <= j < len(x) - 1:
            return None
        r, c = origin = origins[i][j]
        height, width = spans[origin]
        if (
            2 * word.x < x[c] - 4
            or 2 * (word.x + word.width) > x[c + width] + 4
            or 2 * word.y < y[r] - 4
            or 2 * (word.y + word.height) > y[r + height] + 4
        ):
            return None
        contents.setdefault(origin, []).append(word)
    if len(contents) < 3:
        return None
    cells = [[""] * (len(x) - 1) for _ in origins]
    for (i, j), words in contents.items():
        cells[i][j] = "\n".join(
            " ".join(w.text for w in sorted(line, key=lambda w: w.x)) for line in _group(words)
        )
    return RuledTable(
        0,
        0,
        [round(n / 2) for n in x],
        [round(n / 2) for n in y],
        median(word.height for words in contents.values() for word in words) * 1.22,
        cells,
        origins,
        spans,
    )


def office_layout(
    renderer: QPdfDocument, page: int, text: str
) -> tuple[TextRows, list[RuledTable]]:
    """Detect closed grids on a bounded PDFium preview, including clipped and nested drawings."""
    words = _words(renderer, page, text)
    rows = _group(words)
    fields = [_fields(row) for row in rows]
    size = renderer.pagePointSize(page)
    # 144 dpi. On a large page, ambiguous layout or failed preview use the
    # existing whitespace-based reconstruction without dropping any text.
    if (
        len(rows) < 2
        or all(len(row) == 1 and abs(row[0].x - fields[0][0].x) < 5 for row in fields)
        or len(words) < 3
        or max(size.width(), size.height()) > 1800
        or size.width() * size.height() > 900_000
    ):
        return fields, []
    try:
        pixels = render_pixels(renderer, page, (size.width(), size.height()), 144)
    except PhotocopyError:
        return fields, []
    with Image.frombytes("RGB", (pixels.width, pixels.height), pixels.pixels) as image:
        mask = image.convert("L").point([0] * 211 + [255] * 45)
        draw = ImageDraw.Draw(mask)
        for word in words:
            # Only tall glyphs can leave 10-point vertical strokes. Expanding
            # smaller words would erase adjacent borders in scaled spreadsheets.
            padding = 1 if word.height >= 10 else 0
            draw.rectangle(
                (
                    2 * word.x - padding,
                    2 * word.y,
                    2 * (word.x + word.width) + padding,
                    2 * (word.y + word.height),
                ),
                fill=255,
            )
        horizontal = _rules(mask)
        if not 3 <= len(horizontal) <= 300:
            return fields, []
        vertical = _rules(mask.transpose(Image.Transpose.TRANSPOSE))
    if not 3 <= len(vertical) <= 128:
        return fields, []
    grids: list[tuple[RuledTable, list[TextBox]]] = []
    for top, segments in horizontal.items():
        for left, right in segments:
            bottom = next(
                (
                    b
                    for n, runs in vertical.items()
                    if abs(n - left) <= 4
                    for a, b in runs
                    if abs(a - top) <= 4
                ),
                None,
            )
            if bottom is None:
                continue
            # Stacked grids may share their outline but have different columns.
            x = _cuts(vertical, left, right, top, bottom)
            y = _cuts(horizontal, top, bottom, left, right)
            if not x or not y:
                continue
            # A baseline can cross two unrelated grids and a margin note.
            # Assign whole words by bounds, rejecting partial intersections
            # in _table and never consuming a word for two overlapping grids.
            if any(
                x[0] < t.x[-1] * 2
                and x[-1] > t.x[0] * 2
                and y[0] < t.y[-1] * 2
                and y[-1] > t.y[0] * 2
                for t, _ in grids
            ):
                continue
            inside = [
                w
                for w in words
                if 2 * w.x < x[-1]
                and 2 * (w.x + w.width) > x[0]
                and 2 * w.y < y[-1]
                and 2 * (w.y + w.height) > y[0]
            ]
            table = _table(inside, horizontal, vertical, x, y)
            if table:
                grids.append((table, inside))
    if not grids:
        return fields, []

    # Keep paragraphs outside the grids. Each exporter receives disjoint
    # runs of rows even when the original PDF had coincident baselines.
    used = {id(w) for _, inside in grids for w in inside}
    prose = iter(_group([w for w in words if id(w) not in used]))
    row = next(prose, None)
    result: TextRows = []
    for table, inside in grids:
        while row and row[0].y + row[0].height / 2 < table.y[0]:
            result.append(_fields(row))
            row = next(prose, None)
        table.start = len(result)
        result.extend(_fields(line) for line in _group(inside))
        table.stop = len(result)
    if row:
        result.append(_fields(row))
    result.extend(_fields(line) for line in prose)
    return result, [table for table, _ in grids]
