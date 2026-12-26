"""One bounded PDF rendering request. Never imported by the GUI process."""

from __future__ import annotations

import json
import math
import os
import stat
import sys
from argparse import Namespace
from contextlib import suppress
from pathlib import Path

MAX_PIXELS = 4_000_000
# Private writable memory (heap, image buffers, decoded streams) one rendering
# may own, enforced by the kernel (RLIMIT_DATA): a hostile stream is stopped
# here even if it grows faster than the client's 768 MiB resident watcher polls
# (F01, CA3). Measured on the versioned corpus: 61 MiB at most for a 4 Mpx
# page. Two renderings run at once, so the reader's budget is twice this.
RENDER_DATA_BYTES = 1024 * 1024**2
MAX_PAGES = 10_000
MAX_HEADER = 2_000_000
MAX_TEXT_RECTS = 5_000
MAX_SEARCH_MATCHES = 1_000
MAX_QUERY = 256


def _page_links(doc, page: int) -> list:
    from PySide6.QtCore import QModelIndex
    from PySide6.QtPdf import QPdfLinkModel

    from priveopdf.app.reader_portal import valid_https

    model = QPdfLinkModel()
    model.setDocument(doc)
    model.setPage(page)
    entries = []
    for i in range(min(256, model.rowCount(QModelIndex()))):
        link = model.data(model.index(i, 0), model.Role.Link.value)
        url = bytes(link.url().toEncoded()).decode("ascii", "replace")
        if url and not valid_https(url):
            continue
        if not url and not 0 <= link.page() < doc.pageCount():
            continue
        for area in link.rectangles()[:8]:
            box = area.normalized()
            coords = [box.x(), box.y(), box.width(), box.height()]
            if (
                all(math.isfinite(v) and abs(v) <= 100_000 for v in coords)
                and box.width() > 0
                and box.height() > 0
            ):
                entries.append([coords, url or link.page()])
                if len(entries) >= 256:
                    return entries
    return entries


def _file_identity(info: os.stat_result) -> tuple[int, ...]:
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _show_form_fields(path: Path, page: int, initial: tuple[int, ...], image, options) -> None:
    """Composite a verified, in-memory form layer on annotated renders only."""
    for signature in (False, True):
        _show_widget_layer(path, page, initial, image, options, signature=signature)


def _show_widget_layer(path, page, initial, image, options, *, signature: bool) -> None:
    try:
        with path.open("rb") as stream:
            # No extra native import or parsing for ordinary input. The marker
            # is an inexpensive hint only, validated again in the document.
            if _file_identity(os.fstat(stream.fileno())) != initial:
                return
            if signature:
                from priveopdf.utils import may_hold_signature_mark

                if not may_hold_signature_mark(stream):
                    return
                from priveopdf.engine.signature_mark import mark_render_layer

                stream.seek(0)
                data = mark_render_layer(stream, page)
            else:
                if b"/PriveoForm " not in stream.read(16384):
                    return
                from priveopdf.engine.pdf_forms import form_render_layer

                stream.seek(0)
                data = form_render_layer(stream, page)
            if not data or _file_identity(os.fstat(stream.fileno())) != initial:
                return
        from PIL import Image
        from PySide6.QtCore import QBuffer, QIODevice
        from PySide6.QtGui import QImage
        from PySide6.QtPdf import QPdfDocument

        buffer = QBuffer()
        buffer.setData(data)
        buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        layer = QPdfDocument()
        try:
            layer.load(buffer)
            if layer.pageCount() != 1:
                return
            overlay = layer.render(0, image.size(), options)
            if overlay.isNull() or not overlay.hasAlphaChannel():
                return
            # QPainter.drawImage may wait indefinitely for a raster thread
            # when the desktop UID has reached the worker's RLIMIT_NPROC.
            # Composite the two bounded, straight-alpha RGBA planes serially.
            overlay = overlay.convertToFormat(QImage.Format.Format_RGBA8888)
            if overlay.isNull() or overlay.size() != image.size():
                return
            size = (image.width(), image.height())
            with (
                Image.frombuffer(
                    "RGBA", size, bytes(image.constBits()), "raw", "RGBA", 0, 1
                ) as base,
                Image.frombuffer(
                    "RGBA", size, bytes(overlay.constBits()), "raw", "RGBA", 0, 1
                ) as fields,
                Image.alpha_composite(base, fields) as result,
            ):
                pixels = result.tobytes()
            image.bits()[:] = pixels
        finally:
            layer.close()
            buffer.close()
    except Exception:  # noqa: BLE001 - an unknown or malformed form keeps the normal PDF render
        return


def _reply(result: dict[str, object], pixels: bytes) -> int:
    header = json.dumps(result, allow_nan=False, separators=(",", ":")).encode()
    if len(header) > MAX_HEADER:
        raise ValueError("header")
    sys.stdout.buffer.write(len(header).to_bytes(4, "big") + header + pixels)
    sys.stdout.buffer.flush()
    return 0


def _preview_image(path: Path, stamp: object) -> int:
    """Decode a single exported PNG/JPEG here. The UI only receives bounded RGBA."""
    from PIL import Image

    fmt = {".png": "PNG", ".jpg": "JPEG"}[path.suffix.lower()]
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or not 0 < info.st_size <= 256 * 1024**2
            or list(_file_identity(info)) != stamp
        ):
            raise ValueError("changed image")
        with Image.open(stream, formats=(fmt,)) as image:
            if image.width * image.height > 20_000_000 or getattr(image, "is_animated", False):
                raise ValueError("invalid image dimensions")
            image.thumbnail((1600, 1600))
            with image.convert("RGBA") as rgba:
                pixels = rgba.tobytes()
                size = rgba.size
        if list(_file_identity(os.fstat(fd))) != stamp:
            raise ValueError("changed image")
    return _reply({"size": size}, pixels)


def main() -> int:
    from priveopdf.workers.network_isolation import worker_platform_allowed

    if not worker_platform_allowed():
        return 78

    from priveopdf.workers.local_confinement import apply_worker_profile
    from priveopdf.workers.pdf_worker import _apply_resource_limits, _set_limit

    try:
        apply_worker_profile()
    except (OSError, ValueError):
        return 78

    # PDFium reserves a large virtual address cage; this is NOT a resident-memory cap.
    _apply_resource_limits(
        Namespace(
            render_memory=False,
            memory_bytes=64 * 1024**3,
            cpu_seconds=30,
            file_size_bytes=16 * 1024**2,
            open_files=64,
            # RLIMIT_NPROC is per real UID, including existing desktop threads.
            # The renderer needs Qt threads; this is not a per-worker process quota.
            processes=1024,
        )
    )
    if sys.platform.startswith("linux"):
        import resource

        _set_limit(resource.RLIMIT_DATA, RENDER_DATA_BYTES)
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    try:
        frame = sys.stdin.buffer.read(16_385)
        if len(frame) > 16_384:
            raise ValueError("request too large")
        request = json.loads(frame)
        if request.get("action") == "preview_image":
            return _preview_image(Path(request["path"]), request["stamp"])
        from PySide6.QtCore import QPointF, QSize
        from PySide6.QtGui import QGuiApplication, QImage
        from PySide6.QtPdf import QPdfDocument, QPdfDocumentRenderOptions

        _app = QGuiApplication([])
        from priveopdf.utils import keep_c_numeric_locale

        keep_c_numeric_locale()
        initial = None
        if request.get("action") == "render" and request.get("annotations") is True:
            with suppress(OSError):
                # A link is followed, as the reads below do.
                initial = _file_identity(Path(request["path"]).stat())
        doc = QPdfDocument()
        error = doc.load(request["path"])
        if error != QPdfDocument.Error.None_:
            result: dict[str, object] = {
                "error": "password" if error == QPdfDocument.Error.IncorrectPassword else "load"
            }
            pixels = b""
        else:
            count = doc.pageCount()
            if not 0 < count <= MAX_PAGES:
                raise ValueError("page limit")
            action = request["action"]
            pixels = b""
            if action == "search":
                query = request["query"]
                if (
                    not isinstance(query, str)
                    or not 0 < len(query) <= MAX_QUERY
                    or not query.isprintable()
                ):
                    raise ValueError("query")
                from PySide6.QtPdf import QPdfSearchModel

                # QtPdf searches without case; each page is searched on demand.
                model = QPdfSearchModel()
                model.setDocument(doc)
                model.setSearchString(query)
                matches = []
                contexts = []
                for number in range(count):
                    for link in model.resultsOnPage(number):
                        # Stop at the cap, even inside a page full of matches.
                        if len(matches) >= MAX_SEARCH_MATCHES:
                            break
                        rects = [r.normalized() for r in link.rectangles()[:16]]
                        boxes = [
                            [round(v, 2) for v in (r.x(), r.y(), r.width(), r.height())]
                            for r in rects
                            if r.width() > 0 and r.height() > 0
                        ]
                        if boxes:
                            matches.append([number, boxes])
                            texts = [link.contextBefore()[-40:], link.contextAfter()[:40]]
                            contexts.append(
                                [
                                    "".join(c if c.isprintable() else " " for c in part)
                                    for part in texts
                                ]
                            )
                    if len(matches) >= MAX_SEARCH_MATCHES:
                        break
                result = {"matches": matches, "contexts": contexts}
            elif action == "outline":
                from PySide6.QtPdf import QPdfBookmarkModel

                tree = QPdfBookmarkModel()
                tree.setDocument(doc)
                entries = []
                pending = [
                    (tree.index(i, 0), 0) for i in reversed(range(min(1000, tree.rowCount())))
                ]
                remaining = 1000
                while pending and remaining:
                    index, depth = pending.pop()
                    remaining -= 1
                    target = tree.data(index, tree.Role.Page)
                    title = tree.data(index, tree.Role.Title)
                    if type(target) is int and 0 <= target < count and isinstance(title, str):
                        label = " ".join(title[:96].split())
                        entries.append(
                            [target, depth, "".join(c for c in label if c.isprintable())]
                        )
                    if depth < 32:
                        take = min(remaining, tree.rowCount(index))
                        pending.extend(
                            (tree.index(i, 0, index), depth + 1) for i in reversed(range(take))
                        )
                result = {"entries": entries}
            elif action == "metadata":
                result = {
                    "pages": [
                        [doc.pagePointSize(p).width(), doc.pagePointSize(p).height()]
                        for p in range(count)
                    ]
                }
            else:
                page = request["page"]
                if type(page) is not int or not 0 <= page < count:
                    raise ValueError("page")
                if action == "editable_marks":
                    from dataclasses import asdict

                    from priveopdf.engine.pdf_annotation_import import inspect_page

                    marks = inspect_page(Path(request["path"]), page)
                    result = {"marks": [asdict(mark) for mark in marks]}
                elif action == "render":
                    width, height = request["size"]
                    if (
                        type(width) is not int
                        or type(height) is not int
                        or min(width, height) < 1
                        or max(width, height) > 8192
                        or width * height > MAX_PIXELS
                    ):
                        raise ValueError("size")
                    angle = request.get("rotation", 0)
                    if angle not in (0, 90, 180, 270):
                        raise ValueError("rotation")
                    annotations = request.get("annotations", False)
                    if annotations is not True and annotations is not False:
                        raise ValueError("annotations")
                    options = QPdfDocumentRenderOptions()
                    options.setRotation(QPdfDocumentRenderOptions.Rotation(angle // 90))
                    if annotations:
                        # What the photocopy prints (stamps, filled fields): a
                        # tool that blacks out the printed page shows it too.
                        options.setRenderFlags(QPdfDocumentRenderOptions.RenderFlag.Annotations)
                    if request.get("exclude"):
                        from PySide6.QtCore import QBuffer, QIODevice

                        from priveopdf.engine.pdf_annotation_import import annotation_background

                        data = annotation_background(
                            Path(request["path"]), page, request["exclude"]
                        )
                        buffer = QBuffer()
                        buffer.setData(data)
                        buffer.open(QIODevice.OpenModeFlag.ReadOnly)
                        background = QPdfDocument()
                        try:
                            background.load(buffer)
                            if background.pageCount() != 1 or background.pagePointSize(
                                0
                            ) != doc.pagePointSize(page):
                                raise ValueError("invalid annotation background")
                            image = background.render(0, QSize(width, height), options)
                        finally:
                            background.close()
                            buffer.close()
                    else:
                        image = doc.render(page, QSize(width, height), options)
                    image = image.convertToFormat(QImage.Format.Format_RGBA8888)
                    if image.isNull() or image.width() != width or image.height() != height:
                        raise ValueError("render")
                    if initial is not None:
                        _show_form_fields(Path(request["path"]), page, initial, image, options)
                    pixels = bytes(image.constBits())
                    result = {"size": [width, height]}
                elif action == "page_text":
                    selection = doc.getAllText(page)
                    text = selection.text()
                    if len(text) > 100_000:
                        raise ValueError("text")
                    result = {"text": text}
                    if request.get("check_margins") is True:
                        size = doc.pagePointSize(page)
                        outside = []
                        for polygon in selection.bounds():
                            box = polygon.boundingRect()
                            if (
                                box.left() < -0.5
                                or box.top() < -0.5
                                or box.right() > size.width() + 0.5
                                or box.bottom() > size.height() + 0.5
                            ):
                                if len(outside) >= 4096:
                                    raise ValueError("too many clipped lines")
                                outside.append([box.x(), box.y(), box.width(), box.height()])
                        result["bounds"] = outside
                elif action == "selection":
                    coords = request["points"]
                    if len(coords) != 4 or any(
                        not isinstance(v, (int, float)) or not math.isfinite(v) or abs(v) > 100_000
                        for v in coords
                    ):
                        raise ValueError("selection")
                    start, end = QPointF(*coords[:2]), QPointF(*coords[2:])
                    # QtPdf includes the last character only in reading order, which
                    # runs backwards on a turned page: keep the fuller of both orders.
                    selection = max(
                        (doc.getSelection(page, start, end), doc.getSelection(page, end, start)),
                        key=lambda candidate: len(candidate.text()),
                    )
                    following = doc.getSelectionAtIndex(page, selection.endIndex(), 1)
                    box = following.boundingRectangle().normalized()
                    if selection.text() and (box.contains(start) or box.contains(end)):
                        # On a page turned a quarter, QtPdf leaves out the pointed character.
                        first = selection.startIndex()
                        selection = doc.getSelectionAtIndex(
                            page, first, selection.endIndex() + 1 - first
                        )
                    bounds = [polygon.boundingRect() for polygon in selection.bounds()[:4096]]
                    result = {
                        "text": selection.text()[:100_000],
                        "bounds": [
                            [rect.x(), rect.y(), rect.width(), rect.height()] for rect in bounds
                        ],
                    }
                    if request.get("identify_line") is True and 0 < len(selection.text()) < 100_000:
                        from priveopdf.domain.edits import line_positions

                        full = doc.getAllText(page).text()
                        if len(full) <= 100_000:
                            # Qt indexes UTF-16 units. Obtain the prefix from Qt
                            # rather than slicing Python at a UTF-16 offset.
                            prefix = doc.getSelectionAtIndex(page, 0, selection.startIndex()).text()
                            value = "\n".join(selection.text().splitlines())
                            before = prefix.replace("\r\n", "\n").replace("\r", "\n")
                            text = full.replace("\r\n", "\n").replace("\r", "\n")
                            if (
                                text.startswith(before + value)
                                and text.find(value, text.find(value) + 1) >= 0
                            ):
                                matches = line_positions(text, value)
                                if len(before) in matches:
                                    result["target"] = [
                                        matches.index(len(before)) + 1,
                                        len(matches),
                                    ]
                elif action == "links":
                    result = {"links": _page_links(doc, page)}
                elif action == "text_lines":
                    # Text boxes in reading order, for the viewer's selection geometry.
                    rects = [
                        polygon.boundingRect()
                        for polygon in doc.getAllText(page).bounds()[:MAX_TEXT_RECTS]
                    ]
                    result = {
                        "rects": [
                            [round(v, 2) for v in (r.x(), r.y(), r.width(), r.height())]
                            for r in rects
                            if r.width() > 0 and r.height() > 0
                        ]
                    }
                    if request.get("links") is True:
                        result["links"] = _page_links(doc, page)
                else:
                    raise ValueError("action")
        return _reply(result, pixels)
    except Exception:
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
