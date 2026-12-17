"""Bounded text alignment for the two extracted page strings."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TextDifference:
    left: tuple[int, int]
    right: tuple[int, int]


def _anchor(left: str, right: str) -> tuple[int, int] | None:
    """Resynchronise on nearby matching context without a quadratic sequence diff."""
    starts: dict[str, int] = {}
    for i in range(len(left) - 3):
        starts.setdefault(left[i : i + 4], i)
    candidates = []
    for j in range(len(right) - 3):
        i = starts.get(right[j : j + 4])
        if i is not None:
            candidates.append((i + j, i, j))
    if not candidates:
        return None
    _, x, y = min(candidates)
    return x, y


def text_differences(left: str, right: str) -> list[TextDifference]:
    """Return all changed spans, grouping dense edits and long unmatched runs."""
    changes: list[TextDifference] = []
    i = j = 0
    a, b = len(left), len(right)
    # Keep the first offset stable when an insertion repeats a neighbouring character.
    while i < a and j < b and left[i] == right[j]:
        i += 1
        j += 1
    while i < a or j < b:
        align = (
            _anchor(left[i : min(i + 132, a)], right[j : min(j + 132, b)])
            if len(changes) < 249
            else None
        )
        if align is None:
            while a > i and b > j and left[a - 1] == right[b - 1]:
                a -= 1
                b -= 1
            changes.append(TextDifference((i, a), (j, b)))
            break
        dx, dy = align
        changes.append(TextDifference((i, i + dx), (j, j + dy)))
        i += dx
        j += dy
        while i < a and j < b and left[i] == right[j]:
            i += 1
            j += 1
    return changes
