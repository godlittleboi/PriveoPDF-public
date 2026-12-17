"""Advance one request at a time on the shared isolated job runner."""

from __future__ import annotations

import stat
import tempfile
from pathlib import Path

from priveopdf.domain.composition import Plan, Step, plan_steps
from priveopdf.domain.errors import InputPathError
from priveopdf.domain.jobs import JobRequest, JobResult, OperationType
from priveopdf.utils.validation import prepare_pdf_output_path


def _identity(path: Path) -> tuple[int, ...]:
    info = path.stat(follow_symlinks=False)
    if not stat.S_ISREG(info.st_mode):
        raise InputPathError()
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


class InvalidComposition(ValueError):
    """Expose the step and its page count without exposing a source path."""

    def __init__(self, plan: Plan) -> None:
        self.plan = plan
        super().__init__("invalid composition")


class Composition:
    """Only the final exact-copy worker may publish outside the private folder."""

    def __init__(
        self,
        files: tuple[Path, ...],
        counts: tuple[int, ...],
        steps: tuple[Step, ...],
        output: Path,
    ) -> None:
        self.plan = plan_steps(counts, steps)
        if self.plan.issue:
            raise InvalidComposition(self.plan)
        if len(files) != len(counts):
            raise ValueError("invalid composition")
        self.files = files
        self.steps = steps
        self.output = prepare_pdf_output_path(output, files)
        self._sources = tuple(_identity(path) for path in files)
        self._current = files[0]
        self._version = self._sources[0]
        self.index = 0
        self.cancelled = False
        self.skipped = False
        self._temporary = tempfile.TemporaryDirectory(prefix="priveopdf-compose-")
        self.folder = Path(self._temporary.name).resolve()

    def close(self) -> None:
        self._temporary.cleanup()

    @property
    def publishing(self) -> bool:
        return self.index == len(self.steps)

    def _target(self) -> Path:
        return self.folder / f"stage-{self.index}.pdf"

    def next_job(self) -> JobRequest:
        if self.cancelled:
            raise ValueError("cancelled")
        if self._sources != tuple(
            _identity(path) for path in self.files
        ) or self._version != _identity(self._current):
            raise InputPathError()
        if self.publishing:
            prepare_pdf_output_path(self.output, self.files)
            return JobRequest(
                OperationType.COPY_PDF,
                (self._current,),
                self.output.parent,
                {"output_path": self.output, "source_identity": self._version},
            )
        return self.steps[self.index].request(
            self._current, self.files[1:], self.plan.counts[self.index], self._target()
        )

    def advance(self, result: JobResult) -> JobResult | None:
        if self.publishing:
            if result.success and result.output_files != (self.output,):
                raise ValueError("unexpected output")
            return result
        if self.cancelled:
            return JobResult(False, (), (), "Cancelled", "user_cancelled")
        if result.success:
            if result.output_files != (self._target(),):
                raise ValueError("unexpected step result")
            previous = self._current
            self._current = self._target()
            self._version = _identity(self._current)
            if previous not in self.files:
                previous.unlink(missing_ok=True)
        elif (
            self.steps[self.index].kind == "compress"
            and result.technical_detail == "compression_no_gain"
        ):
            self.skipped = True
            if self.index + 1 == len(self.steps) and self._current in self.files:
                return result
        else:
            return result
        self.index += 1
        return None
