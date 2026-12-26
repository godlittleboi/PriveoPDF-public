"""Shared layout for text and labeled AcroForm widgets."""

from dataclasses import replace

from priveopdf.domain.forms import MAX_OPTIONS, FieldArea, FormField, drawn_text
from priveopdf.domain.watermark_layout import text_width


def value_size(item: FormField) -> float:
    if item.kind in ("check", "radio") or not item.value:
        return 0
    width, height = item.area[3:]
    lines = drawn_text(item.value).split("\n")
    longest = max((text_width(s) for s in lines if s.strip()), default=1)
    size = min(12, (height - 2) * 0.8 / len(lines), (width - 5) / longest)
    if size < 6:
        raise ValueError("form value too wide")
    return size


def radio_size(item: FormField) -> float:
    # Existing square radio buttons need no caption: the page already has it.
    width, height = item.area[3:]
    if width <= height + 5:
        return 0
    try:
        return value_size(
            FormField(item.name, "text", (*item.area[:3], width - height, height), item.choices[0])
        )
    except ValueError:
        return 0


def create_fields(
    name: str, kind: str, area: FieldArea, choices: tuple[str, ...]
) -> tuple[FormField, ...]:
    if "." in name or not name.strip():
        raise ValueError
    if kind in ("choice", "radio") and not 2 <= len(choices) <= MAX_OPTIONS:
        raise ValueError
    if kind == "radio":
        page, x, y, w, h = area
        row = round(h / len(choices), 4)
        fields = tuple(
            FormField(
                name, "radio", (page, x, round(y + i * h / len(choices), 4), w, row), "0", (label,)
            )
            for i, label in enumerate(choices)
        )
        if not all(radio_size(field) for field in fields):
            raise ValueError
        return fields
    field = FormField(name, kind, area, "0" if kind == "check" else "", choices)
    for label in choices:
        value_size(replace(field, value=label))
    return (field,)
