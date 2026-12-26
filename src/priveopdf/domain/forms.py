"""Bounded, transient description of simple AcroForm widgets."""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, localcontext

MAX_FIELDS = 80
MAX_OPTIONS = 32
MAX_FIELD_TEXT = 120
MAX_FORM_PAGES = 500
FORM_OPERATIONS = ("add", "subtract", "multiply", "divide", "percent", "sum")

type FieldArea = tuple[int, float, float, float, float]


def drawn_text(text: str) -> str:
    """No-break spaces, common in copied amounts, are kept in the answer but drawn plain."""
    return text.replace("\u00a0", " ").replace("\u202f", " ")


def _plain(value: object) -> bool:
    return (
        isinstance(value, str) and len(value) <= MAX_FIELD_TEXT and drawn_text(value).isprintable()
    )


def _valid_rule(rule: tuple[str, ...]) -> bool:
    if (
        not 3 <= len(rule) <= MAX_OPTIONS + 1
        or rule[0] not in FORM_OPERATIONS
        or not all(_plain(s) and s.strip() for s in rule)
    ):
        return False
    if rule[0] == "sum":
        return len(set(rule[1:])) == len(rule) - 1
    return len(rule) == 3


@dataclass(frozen=True, repr=False)
class FormField:
    name: str
    kind: str
    area: FieldArea  # page index, x, y, width, height in displayed points from top left
    value: str = ""
    choices: tuple[str, ...] = ()
    limit: int = MAX_FIELD_TEXT
    locked: bool = False
    required: bool = False
    calculation: tuple[str, ...] = ()
    required_when: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if (
            not _plain(self.name)
            or not self.name.strip()
            or self.kind not in ("text", "multiline", "check", "choice", "radio")
            or type(self.locked) is not bool
            or type(self.required) is not bool
            or not isinstance(self.required_when, tuple)
            or (
                self.required_when
                and (
                    self.locked
                    or len(self.required_when) != 2
                    or not all(_plain(v) and v for v in self.required_when)
                    or self.required_when[0] == self.name
                )
            )
            or not isinstance(self.calculation, tuple)
            or (
                self.calculation
                and (
                    not _valid_rule(self.calculation)
                    or self.kind != "text"
                    or not self.locked
                    or self.required
                    or self.limit != MAX_FIELD_TEXT
                )
            )
            or type(self.limit) is not int
            or not 1 <= self.limit <= MAX_FIELD_TEXT
            or not isinstance(self.value, str)
            or len(self.value) > self.limit
            or not _plain(self.value.replace("\n", " ") if self.kind == "multiline" else self.value)
            or not isinstance(self.choices, tuple)
            or len(self.choices) > MAX_OPTIONS
            or not all(_plain(choice) and choice for choice in self.choices)
            or len(set(self.choices)) != len(self.choices)
            or (self.kind in ("choice", "radio")) != bool(self.choices)
            or (self.kind == "radio" and len(self.choices) != 1)
            or (self.kind == "choice" and self.value and self.value not in self.choices)
            or (self.kind in ("check", "radio") and self.value not in ("0", "1"))
        ):
            raise ValueError("invalid form field")
        if not isinstance(self.area, tuple) or len(self.area) != 5:
            raise ValueError("invalid widget rectangle")
        page, x, y, w, h = self.area
        if (
            type(page) is not int
            or not 0 <= page < MAX_FORM_PAGES
            or not all(
                type(v) in (int, float) and 0 <= v <= 14400 and math.isfinite(v)
                for v in self.area[1:]
            )
            or min(w, h) < 10
            or x + w > 14400
            or y + h > 14400
        ):
            raise ValueError("invalid widget rectangle")

    @property
    def identifier(self) -> tuple[str, str]:
        # Each radio widget carries just its own option in the group.
        return (self.name, self.choices[0] if self.kind == "radio" else "")


def calculated_value(rule: tuple[str, ...], values: dict[str, str]) -> str:
    """Only explicit operations on decimal fields. Never interpret expressions."""
    if not _valid_rule(rule) or any(name not in values for name in rule[1:]):
        raise ValueError("invalid calculation")
    operation = rule[0]
    inputs = tuple(values[name].strip() for name in rule[1:])
    if any(s and not re.fullmatch(r"[+-]?[0-9]{1,12}(?:[.,][0-9]{1,6})?", s) for s in inputs):
        raise ValueError("invalid decimal operand")
    if not all(inputs):
        return ""
    numbers = tuple(Decimal(s.replace(",", ".")) for s in inputs)
    x, y = numbers[:2]
    with localcontext() as ctx:
        ctx.prec = 48
        if operation == "add":
            result = x + y
        elif operation == "subtract":
            result = x - y
        elif operation == "multiply":
            result = x * y
        elif operation == "sum":
            result = sum(numbers, Decimal(0))
        elif operation == "percent":
            result = x * y / 100
        else:
            if not y:
                raise ValueError("division by zero")
            result = x / y
        scale = Decimal("0.01" if operation == "percent" else "0.000001")
        result = result.quantize(scale, rounding=ROUND_HALF_UP)
    if not result:
        return "0"
    text = format(result, "f").rstrip("0").rstrip(".")
    return text.replace(".", ",") if any("," in s for s in inputs) else text


def form_values(fields: Iterable[tuple[FormField, str]]) -> dict[str, str]:
    """Resolve dependencies once, independently of page order. Omit invalid results."""
    values: dict[str, str] = {}
    pending: dict[str, tuple[str, ...]] = {}
    for item, value in fields:
        if item.calculation:
            pending[item.name] = item.calculation
        elif item.kind == "text":
            values[item.name] = value

    def resolve(name: str) -> None:
        # Remove before descending. Cycles leave a missing operand, never a cached PDF value.
        rule = pending.pop(name, None)
        if rule is None:
            return
        for source in rule[1:]:
            resolve(source)
        try:
            values[name] = calculated_value(rule, values)
        except ValueError:
            return

    for name in tuple(pending):
        resolve(name)
    return values


def condition_choices(fields: Iterable[FormField]) -> dict[str, tuple[str, ...]]:
    """Only explicit selections can trigger a requirement, never an expression."""
    sources: dict[str, tuple[str, ...]] = {}
    for item in fields:
        if item.kind == "check":
            sources[item.name] = ("1", "0")
        elif item.kind in ("choice", "radio"):
            sources[item.name] = sources.get(item.name, ()) + item.choices
    return sources


def form_selections(fields: Iterable[tuple[FormField, str]]) -> dict[str, str]:
    """Use the selected label for both dropdowns and groups of radio buttons."""
    answers: dict[str, str] = {}
    for item, value in fields:
        if item.kind == "radio" and value == "1":
            answers[item.name] = item.choices[0]
        elif item.kind in ("check", "choice"):
            answers[item.name] = value
    return answers


def missing_required(fields: tuple[FormField, ...], *, flatten: bool) -> tuple[int, ...]:
    """Indices of unanswered required fields, once per radio group, in form order."""
    checked = {item.name for item in fields if item.kind == "radio" and item.value == "1"}
    missing: dict[str, int] = {}
    for index, item in enumerate(fields):
        if not item.required or not (flatten or item.locked):
            continue
        if item.kind == "radio":
            empty = item.name not in checked
        elif item.kind == "check":
            empty = item.value != "1"
        else:
            empty = not item.value.strip()
        if empty:
            missing.setdefault(item.name, index)
    return tuple(missing.values())


def empty_required(fields: tuple[FormField, ...], *, flatten: bool) -> str:
    missing = missing_required(fields, flatten=flatten)
    return fields[missing[0]].name if missing else ""


def validate_fields(fields: tuple[FormField, ...]) -> None:
    if (
        not isinstance(fields, tuple)
        or len(fields) > MAX_FIELDS
        or not all(isinstance(item, FormField) for item in fields)
        or len({item.identifier for item in fields}) != len(fields)
        or sum(len(s) for item in fields for s in item.choices) > 30000
    ):
        raise ValueError("invalid form fields")
    for name in {item.name for item in fields if item.kind == "radio"}:
        group = [item for item in fields if item.name == name]
        if (
            not 2 <= len(group) <= MAX_OPTIONS
            or any(item.kind != "radio" for item in group)
            or len({(item.locked, item.required, item.required_when) for item in group}) != 1
            or sum(item.value == "1" for item in group) > 1
        ):
            raise ValueError("invalid radio group")

    values = form_values((item, item.value) for item in fields)
    sources = condition_choices(fields)
    answers = form_selections((item, item.value) for item in fields)
    for item in fields:
        if item.required_when:
            name, expected = item.required_when
            if expected not in sources.get(name, ()) or item.required != (
                answers.get(name) == expected
            ):
                raise ValueError("invalid conditional requirement")
        if item.calculation and item.value != values.get(item.name):
            raise ValueError("inconsistent calculated value")


@dataclass(frozen=True)
class FormReport:
    fields: tuple[FormField, ...] = field(default=(), repr=False)
    error: str = ""

    def __post_init__(self) -> None:
        validate_fields(self.fields)
        if self.error not in ("", "unsupported", "signed", "unavailable") or (
            self.error and self.fields
        ):
            raise ValueError("invalid form inspection")
