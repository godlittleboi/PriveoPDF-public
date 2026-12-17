"""Small declarative workflows. Never persist source files or destinations."""

from __future__ import annotations

import json
import re
from dataclasses import asdict

from priveopdf.domain.composition import MAX_STEPS, Step


def valid_name(name: str) -> bool:
    return bool(name.strip() and re.fullmatch(r"[\w +()-]{1,60}", name))


def store_presets(items: dict[str, tuple[Step, ...]]) -> str:
    return json.dumps(
        {key: [asdict(s) for s in steps] for key, steps in items.items()},
        ensure_ascii=False,
        separators=(",", ":"),
    )


def read_presets(raw: str) -> dict[str, tuple[Step, ...]]:
    if not raw or len(raw) > 256000:
        return {}
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        return {}
    if not isinstance(data, dict) or len(data) > 30:
        return {}
    result = {}
    for name, entries in data.items():
        if (
            not valid_name(name)
            or not isinstance(entries, list)
            or not 1 <= len(entries) <= MAX_STEPS
        ):
            continue
        try:
            steps = tuple(Step(**entry) for entry in entries)
        except (TypeError, ValueError):
            continue
        if all(
            type(s.angle) is int
            and type(s.total) is bool
            and isinstance(s.pages, str)
            and re.fullmatch(r"[0-9, -]*", s.pages)
            for s in steps
        ):
            result[name] = steps
    return result


MAX_COMPRESSION_PRESETS = 20
type CompressionPreset = tuple[int, int | None, bool]


def read_compression_presets(raw: str) -> dict[str, CompressionPreset]:
    """Only JPEG quality, resolution and the large-image filter are reusable."""
    from priveopdf.domain.jobs import IMAGE_RESOLUTIONS, JPEG_QUALITY_MAX, JPEG_QUALITY_MIN

    if not raw or len(raw) > 8192:
        return {}
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        return {}
    if not isinstance(data, dict) or len(data) > MAX_COMPRESSION_PRESETS:
        return {}
    result = {}
    for name, values in data.items():
        if (
            not valid_name(name)
            or name != name.strip()
            or len(name) > 32
            or not isinstance(values, list)
            or len(values) != 3
        ):
            continue
        quality, dpi, large = values
        if (
            type(quality) is int
            and JPEG_QUALITY_MIN <= quality <= JPEG_QUALITY_MAX
            and (dpi is None or (type(dpi) is int and dpi in IMAGE_RESOLUTIONS))
            and type(large) is bool
        ):
            result[name] = quality, dpi, large
    return result
