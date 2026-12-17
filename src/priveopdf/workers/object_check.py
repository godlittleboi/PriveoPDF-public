"""Validate bounded drawing reports and the pixels of an isolated edit."""

from __future__ import annotations

import math
import shutil
import tempfile
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from PySide6.QtGui import QImage

from priveopdf.utils.secure_paths import atomic_write_no_replace
from priveopdf.workers.local_tasks import LocalError, Task, execute, fingerprint


def object_paths(page: int, depths: list[int]) -> list[tuple[int, ...]]:
    """Index siblings independently of whether the user has expanded groups."""
    paths = []
    counters = []
    for depth in depths:
        if depth > len(counters):
            raise LocalError("layout")
        if depth == len(counters):
            counters.append(0)
        else:
            del counters[depth + 1 :]
            counters[depth] += 1
        paths.append((page, *counters))
    return paths


@dataclass(frozen=True)
class ObjectChange:
    path: tuple[int, ...]
    occurrence: int
    nested: bool
    action: str
    dx: int = 0
    dy: int = 0
    scale_x: int = 100
    scale_y: int = 100
    image: Path | None = None
    image_id: tuple[int, ...] = ()

    def verify_image(self) -> None:
        if self.image is not None and fingerprint(self.image) != self.image_id:
            raise LocalError("changed")

    def task(self, source: Path, target: Path) -> Task:
        if self.action not in ("move", "resize", "replace", "remove"):
            raise LocalError("layout")
        result = Task(
            "object_" + self.action,
            source,
            (self.image,) if self.image else (),
            output=target,
            first=self.path[0],
            occurrence=self.occurrence,
            dx=self.dx,
            dy=self.dy,
            scale_x=self.scale_x,
            scale_y=self.scale_y,
            nested=self.nested,
        )
        if self.image and result.identities[1] != self.image_id:
            raise LocalError("changed")
        return result


def validate_changes(changes: tuple[ObjectChange, ...]) -> None:
    if not isinstance(changes, tuple) or not 1 <= len(changes) <= 64:
        raise LocalError("object_limit")
    if any(
        not isinstance(c, ObjectChange)
        or not 2 <= len(c.path) <= 6
        or any(type(v) is not int or not 0 <= v <= 500 for v in c.path)
        or not c.path[0]
        or (not c.nested and c.path != (c.path[0], c.occurrence))
        for c in changes
    ):
        raise LocalError("layout")
    paths = {change.path for change in changes}
    if len(paths) != len(changes):
        raise LocalError("layout")
    for change in changes:
        path = change.path
        if change.action == "remove" and any(
            other != path and other[: len(path)] == path for other in paths
        ):
            raise LocalError("group_conflict")


def change_order(task: Task) -> list[ObjectChange]:
    # Edit children before parents, and later siblings before any earlier removal.
    return sorted(task.changes, key=lambda c: c.path, reverse=True)


def execute_changes(
    task: Task, stop: threading.Event, progress: Callable[[int, int], None] | None
) -> dict:
    """Apply backwards so removals cannot renumber any pending occurrence.

    Each step reuses single-edit confinement, structural checks and pixel comparison.
    Keep only the last verified intermediate in a private directory.
    """
    if task.output is None:
        raise LocalError("layout")
    changes = change_order(task)
    current = task.source
    with tempfile.TemporaryDirectory(prefix="priveopdf-objects-") as directory:
        if progress:
            progress(0, len(changes))
        previous = task.identities[0]
        for index, change in enumerate(changes, 1):
            if stop.is_set():
                raise LocalError("cancel")
            target = Path(directory) / f"{index}.pdf"
            step = change.task(current, target)
            if step.identities[0] != previous:
                raise LocalError("changed")
            execute(step, stop)
            previous = fingerprint(target)
            if current != task.source:
                current.unlink()
            current = target
            if progress:
                progress(index, len(changes))

        def publish(stream: BinaryIO) -> None:
            with current.open("rb") as verified:
                shutil.copyfileobj(verified, stream)
            task.verify()
            if fingerprint(current) != previous:
                raise LocalError("changed")
            if stop.is_set():
                raise LocalError("cancel")

        inputs = (task.source, *(c.image for c in changes if c.image))
        atomic_write_no_replace(task.output, publish, inputs, required_suffix=".pdf")
    return {}


def _values(values: object, count: int) -> list[float]:
    if (
        not isinstance(values, list)
        or len(values) != count
        or any(
            type(v) not in (float, int) or not math.isfinite(v) or not -0.01 <= v <= 14401
            for v in values
        )
    ):
        raise LocalError("layout")
    return values


def validate_objects(report: dict) -> None:
    count = report.get("pages")
    items = report.get("items")
    if (
        type(count) is not int
        or not 1 <= count <= 500
        or not isinstance(items, list)
        or len(items) > 500
    ):
        raise LocalError("layout")
    depths = report.get("depths")
    if (
        not isinstance(depths, list)
        or len(depths) != len(items)
        or any(type(n) is not int or not 0 <= n <= 4 for n in depths)
    ):
        raise LocalError("layout")
    object_paths(1, depths)
    for row in items:
        if (
            not isinstance(row, list)
            or len(row) != 5
            or row[0] not in ("text", "shape", "image", "group")
        ):
            raise LocalError("layout")
        x, y, r, b = _values(row[1:], 4)
        if x > r or y > b or max(r - x, b - y) < 1:
            raise LocalError("layout")


def check_object_render(task: Task, candidate: Path, report: dict, stop: threading.Event) -> None:
    from priveopdf.workers.render_client import RenderSupervisor

    width, height = _values(report.get("size"), 2)
    x, y, r, b = _values(report.get("bounds"), 4)
    if min(width, height) <= 1 or x > r or y > b or r > width + 0.01 or b > height + 0.01:
        raise LocalError("layout")
    scale = 1440 / max(width, height)
    w, h = max(1, round(width * scale)), max(1, round(height * scale))
    # Give antialiasing and stroke outlines a small safety margin.
    margin = math.ceil(4 * scale) + 2
    boxes = [(x, y, r, b)]
    if task.op in ("object_move", "object_resize"):
        left, top = x + task.dx, y + task.dy
        right, bottom = left + (r - x) * task.scale_x / 100, top + (b - y) * task.scale_y / 100
        if min(left, top) < -0.01 or right > width + 0.01 or bottom > height + 0.01:
            raise LocalError("layout")
        boxes.append((left, top, right, bottom))
    regions = [
        (
            max(0, round(left * scale) - margin),
            max(0, round(top * scale) - margin),
            min(w, round(right * scale) + margin),
            min(h, round(bottom * scale) + margin),
        )
        for left, top, right, bottom in boxes
    ]
    images = []
    for path in (task.source, candidate):
        if stop.is_set():
            raise LocalError("cancel")
        image = RenderSupervisor().request(
            path, "render", page=task.first - 1, size=[w, h], annotations=True
        )
        if not isinstance(image, QImage) or image.width() != w or image.height() != h:
            raise LocalError("layout")
        images.append(bytearray(image.constBits()))
    before, after = images
    # A hidden or unchanged occurrence cannot be reliably verified. For a move,
    # require a visible change in the destination as well as the original area.
    for a, t, c, d in regions:
        if not any(
            before[4 * (j * w + a) : 4 * (j * w + c)] != after[4 * (j * w + a) : 4 * (j * w + c)]
            for j in range(t, d)
        ):
            raise LocalError("unchanged_object")
    for a, t, c, d in regions:
        for j in range(t, d):
            row = slice(4 * (j * w + a), 4 * (j * w + c))
            before[row] = after[row]
    if before != after:
        raise LocalError("layout")
