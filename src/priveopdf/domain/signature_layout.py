"""Placement in display points, shared by preview and isolated signer."""

from __future__ import annotations

from priveopdf.domain.jobs import NUMBER_POSITIONS

WIDTH, HEIGHT = 216, 56
MARGIN = 16


def signature_rect(width: float, height: float, position: str) -> tuple[float, float, int, int]:
    if not (
        position in NUMBER_POSITIONS
        and WIDTH + 2 * MARGIN <= width <= 14_400
        and HEIGHT + 2 * MARGIN <= height <= 14_400
    ):
        raise ValueError("unsupported signature placement")
    vertical, horizontal = position.split("_")
    x = {"left": MARGIN, "center": (width - WIDTH) / 2, "right": width - WIDTH - MARGIN}
    y = MARGIN if vertical == "top" else height - HEIGHT - MARGIN
    return x[horizontal], y, WIDTH, HEIGHT
