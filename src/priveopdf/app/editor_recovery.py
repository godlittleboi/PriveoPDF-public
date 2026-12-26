"""Private, opt-in editing state. Unverified corrections never become PDF content."""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import secrets
import stat
from contextlib import suppress
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

from priveopdf.domain.edits import (
    INKS,
    MAX_CORRECTIONS,
    MAX_REPLACEMENT,
    TEXT_KINDS,
    Mark,
    TextChange,
    TextSpan,
    check_spans,
    face_parts,
    read_change,
    read_marks,
    read_spans,
    valid_reflow,
    valid_target,
)
from priveopdf.domain.errors import OutputWriteError
from priveopdf.utils.secure_paths import atomic_write_no_replace

# Drafts folders this process writes in. The lock ends with it, even after a crash.
_claimed: dict[Path, int] = {}
# The text budget plus the base64 representation of the editor's image budget.
_MAX_BYTES = 24 * 1024 * 1024


def _identity(s: os.stat_result) -> tuple[int, ...]:
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def _private(folder: Path) -> bool:
    info = folder.lstat()
    return (
        folder.name.startswith("PriveoPDF-")
        and folder.resolve(strict=True) == folder
        and stat.S_ISDIR(info.st_mode)
        and (os.name != "posix" or (info.st_uid == os.getuid() and not info.st_mode & 0o077))
    )


@dataclass(frozen=True, repr=False)
class EditorInput:
    source: Path
    identity: tuple[int, ...]
    page: int
    flatten: bool
    marks: tuple[Mark, ...] = ()
    inline: int = -1
    caret: int = 0
    pending: tuple[TextChange, ...] = ()
    original: str = ""
    replacement: str = ""
    font: str = ""
    size: int = 0
    ink: str = ""
    continuation_pages: int = 0
    target: tuple[int, ...] = ()
    reflow: tuple[float, ...] = ()
    spans: tuple[TextSpan, ...] = ()

    def validate(self) -> None:
        if (
            not self.source.is_absolute()
            or self.source.suffix.lower() != ".pdf"
            or len(str(self.source)) > 4096
            or self.source.resolve(strict=True) != self.source
            or not stat.S_ISREG((info := self.source.lstat()).st_mode)
            or any(type(i) is not int for i in self.identity)
            or self.identity != _identity(info)
            or type(self.page) is not int
            or not 0 <= self.page < 1_000_000
            or not valid_target(self.target)
            or not valid_reflow(self.reflow)
            or ((self.target or self.reflow) and not self.original)
            or type(self.continuation_pages) is not int
            or not 0 <= self.continuation_pages <= 1000
            or type(self.flatten) is not bool
            or type(self.inline) is not int
            or not -1 <= self.inline < len(self.marks)
            or type(self.caret) is not int
            or not 0 <= self.caret <= 2 * MAX_REPLACEMENT
            or (
                self.inline >= 0
                and (
                    self.marks[self.inline].kind not in TEXT_KINDS
                    or self.marks[self.inline].removed
                )
            )
            or any(
                not isinstance(s, str)
                for s in (self.original, self.replacement, self.font, self.ink)
            )
            or len(self.original) + len(self.replacement) > 2 * MAX_REPLACEMENT
            or type(self.size) is not int
            or not 0 <= self.size <= 72
            or self.ink not in ("", *INKS)
            or not (self.marks or self.pending or self.original or self.replacement)
            or (self.inline >= 0 and (self.original or self.replacement))
        ):
            raise ValueError("invalid editor input")
        check_spans(self.spans, self.replacement)
        if self.pending:
            # Validate the aggregate budget before restoring any of the passages.
            replace(self.pending[-1], previous=self.pending[:-1])
        if self.font:
            face_parts(self.font)

    def save(self, folder: Path) -> str:
        self.validate()
        if not _private(folder):
            raise ValueError("unsafe input folder")
        rows = [
            {**vars(m), "artwork": m.artwork.encoded() if m.artwork else None} for m in self.marks
        ]
        payload = {
            **vars(self),
            "source": str(self.source),
            "marks": rows,
            "pending": [asdict(c) for c in self.pending],
            "spans": [asdict(span) for span in self.spans],
        }
        data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
        if len(data) > _MAX_BYTES:
            raise ValueError("oversized editor input")
        path = folder / f"PriveoPDF-input-{secrets.token_hex(16)}.json"
        atomic_write_no_replace(
            path, lambda stream: stream.write(data), allowed_dir=folder, required_suffix=".json"
        )
        return json.dumps([str(path), _identity(path.lstat()), hashlib.sha256(data).hexdigest()])

    @classmethod
    def load(cls, reference: str) -> EditorInput:
        path, identity, digest = _locate(reference)
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        with os.fdopen(os.open(path, flags), "rb") as stream:
            if _identity(os.fstat(stream.fileno())) != identity:
                raise ValueError("replaced editor input")
            data = stream.read(_MAX_BYTES + 1)
        if len(data) > _MAX_BYTES or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("changed editor input")
        fields = json.loads(data)
        if isinstance(fields, dict):
            fields.setdefault("continuation_pages", 0)  # Drafts saved before sheet previews.
            fields["spans"] = read_spans(fields.get("spans", []))
            for key in ("target", "reflow"):
                if not isinstance(fields.setdefault(key, []), list):
                    raise ValueError("invalid text target")
                fields[key] = tuple(fields[key])
        if not isinstance(fields, dict) or set(fields) != set(cls.__dataclass_fields__):
            raise ValueError("invalid editor input")
        pending = fields["pending"]
        if not isinstance(pending, list) or len(pending) > MAX_CORRECTIONS:
            raise ValueError("invalid correction list")
        for item in pending:
            if isinstance(item, dict):
                item.setdefault("spans", [])
                item.setdefault("reflow", [])
                item.setdefault("target", [])  # Drafts saved before targeted edits.
        fields["pending"] = tuple(read_change(c) for c in pending)
        if any(c.previous for c in fields["pending"]):
            raise ValueError("nested corrections")
        fields["source"] = Path(fields["source"])
        fields["identity"] = tuple(fields["identity"])
        fields["marks"] = () if fields["marks"] == [] else read_marks(fields["marks"])
        result = cls(**fields)
        result.validate()
        return result


def _locate(reference: str) -> tuple[Path, tuple[int, ...], str]:
    name, values, digest = json.loads(reference)
    path = Path(name)
    info = path.lstat()
    if (
        not re.fullmatch(r"PriveoPDF-input-[a-f0-9]{32}\.json", path.name)
        or not _private(path.parent)
        or not stat.S_ISREG(info.st_mode)
        or info.st_nlink != 1
        or not 0 < info.st_size <= _MAX_BYTES
        or (os.name == "posix" and (info.st_uid != os.getuid() or info.st_mode & 0o077))
        or not isinstance(values, list)
        or any(type(i) is not int for i in values)
        or tuple(values) != _identity(info)
        or not isinstance(digest, str)
        or len(digest) != 64
    ):
        raise ValueError("unsafe editor input")
    return path, tuple(values), digest


def input_folder(reference: str) -> Path | None:
    try:
        return _locate(reference)[0].parent
    except (OSError, ValueError, TypeError, RuntimeError, OverflowError):
        return None


def folder_name(reference: str) -> str:
    """Name of the drafts folder of an entry, even out of reach. Empty once its files are gone."""
    try:
        folder = Path(json.loads(reference)[0]).parent
    except (ValueError, TypeError, LookupError):
        return ""
    with suppress(OSError):
        if folder.parent.is_dir() and not (folder.is_dir() and any(folder.iterdir())):
            return ""
    return folder.name


def discard_input(reference: str) -> None:
    if reference:
        with suppress(OSError, ValueError, TypeError, RuntimeError, OverflowError, RecursionError):
            path, _, _ = _locate(reference)
            path.unlink()


def claim_folder(folder: Path) -> bool:
    """Keep a drafts folder for this process. False while another one writes there."""
    if folder in _claimed:
        return True
    try:
        fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except OSError:
        return True  # Reading the entry reports a missing folder.
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return False
    except OSError:
        os.close(fd)
        return True  # This disk has no locks.
    _claimed[folder] = fd
    return True


def release_folder(folder: Path) -> None:
    if (fd := _claimed.pop(folder, None)) is not None:
        os.close(fd)


def claim_input(reference: str) -> bool:
    folder = input_folder(reference)
    return folder is None or claim_folder(folder)


class _Result(QObject):
    ready = Signal(object, object)


class InputTask(QRunnable):
    """One checkpoint at a time, including serialization and fsync outside the UI."""

    def __init__(self, target: Path | str, state: EditorInput | None = None) -> None:
        super().__init__()
        self.target, self.state = target, state
        self.result = _Result()
        self.obsolete = False

    def start(self, callback) -> None:
        self.result.ready.connect(callback)
        QThreadPool.globalInstance().start(self)

    def run(self) -> None:
        value: str | EditorInput | None = None
        try:
            if self.state is not None and isinstance(self.target, Path):
                value = self.state.save(self.target)
            elif isinstance(self.target, str):
                value = EditorInput.load(self.target)
        except (OSError, RuntimeError, TypeError, ValueError, OverflowError, OutputWriteError):
            pass
        if self.obsolete and isinstance(value, str):
            discard_input(value)
            value = None
        with suppress(RuntimeError):
            self.result.ready.emit(self, value)
