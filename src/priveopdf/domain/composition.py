"""Plan a bounded composition using existing, independently validated PDF operations."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from priveopdf.domain.jobs import MAX_FIRST_NUMBER, NUMBER_POSITIONS, JobRequest, OperationType
from priveopdf.domain.page_ranges import parse_page_ranges, validate_page_numbers

STEP_KINDS = ("merge", "keep", "remove", "reverse", "rotate", "numbers", "compress")
MAX_STEPS = 12
MAX_SOURCES = 20
MAX_PAGES = 5000


@dataclass(frozen=True)
class Step:
    kind: str
    pages: str = ""
    angle: int = 90
    first: int = 1
    position: str = "bottom_center"
    total: bool = False

    def __post_init__(self) -> None:
        if self.kind not in STEP_KINDS or len(self.pages) > 256:
            raise ValueError("unknown step")
        if self.angle not in (90, 180, 270) or self.position not in NUMBER_POSITIONS:
            raise ValueError("invalid settings")
        if type(self.first) is not int or not 1 <= self.first <= MAX_FIRST_NUMBER:
            raise ValueError("invalid first number")

    def selection(self, count: int) -> tuple[int, ...]:
        if self.kind == "rotate" and not self.pages.strip():
            return tuple(range(1, count + 1))
        pages = tuple(parse_page_ranges(self.pages))
        validate_page_numbers(pages, count)
        if self.kind == "keep":
            return pages
        return tuple(dict.fromkeys(pages))

    def count_after(self, count: int, extra: int) -> int:
        if self.kind == "merge":
            return count + extra
        if self.kind == "keep":
            return len(self.selection(count))
        if self.kind == "remove":
            return count - len(self.selection(count))
        if self.kind == "rotate":
            self.selection(count)
        return count

    def request(
        self, current: Path, others: tuple[Path, ...], count: int, target: Path
    ) -> JobRequest:
        options: dict[str, object] = {"output_path": target}
        files = (current,)
        match self.kind:
            case "merge":
                operation = OperationType.MERGE_PDFS
                files = (current, *others)
            case "keep":
                operation = OperationType.EXTRACT_PAGES
                options["page_numbers"] = self.selection(count)
            case "remove":
                operation = OperationType.REMOVE_PAGES
                options["page_numbers"] = self.selection(count)
            case "reverse":
                operation = OperationType.REORDER_PAGES
                options["page_order"] = tuple(range(count, 0, -1))
            case "rotate":
                operation = OperationType.ROTATE_PAGES
                options.update(page_numbers=self.selection(count), angle=self.angle)
            case "numbers":
                operation = OperationType.WATERMARK_PDF
                options.update(
                    layout="numbers",
                    first_number=self.first,
                    position=self.position,
                    show_total=self.total,
                )
            case "compress":
                operation = OperationType.COMPRESS_PDF
                options["profile"] = "lossless"
            case _:
                raise ValueError("unknown step")
        return JobRequest(operation, files, target.parent, options)


@dataclass(frozen=True)
class Plan:
    """counts[0] is the first PDF. Each next count is one step's output."""

    counts: tuple[int, ...]
    issue: str = ""
    index: int = 0


def plan_steps(counts: tuple[int, ...], steps: tuple[Step, ...]) -> Plan:
    if not counts or any(count <= 0 for count in counts):
        return Plan((), "source")
    if len(counts) > MAX_SOURCES or len(steps) > MAX_STEPS or sum(counts) > MAX_PAGES:
        return Plan((), "limit")
    if not steps:
        return Plan((), "choose")
    merges = sum(step.kind == "merge" for step in steps)
    if merges != int(len(counts) > 1):
        return Plan((), "merge_required" if not merges else "merge_invalid")
    result = [counts[0]]
    for index, step in enumerate(steps, 1):
        try:
            after = step.count_after(result[-1], sum(counts[1:]))
        except ValueError:
            return Plan(tuple(result), "invalid", index)
        if after < 1:
            return Plan(tuple(result), "invalid", index)
        if after > MAX_PAGES:
            return Plan(tuple(result), "limit")
        result.append(after)
    return Plan(tuple(result))
