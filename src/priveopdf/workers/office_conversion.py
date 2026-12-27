"""Isolated Office import. Only byte copies and bounded sheet names reach the host."""

from __future__ import annotations

import hashlib
import json
import os
import re
import signal
import stat
import subprocess  # nosec B404
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from threading import Event
from typing import Literal

from priveopdf.domain.jobs import JobRequest, JobResult, OperationType, RemoveMetadataOptions
from priveopdf.domain.links import plain_line
from priveopdf.workers.process_supervisor import ProcessSupervisor, _signal_process_group

type OfficeKind = Literal["word", "excel", "powerpoint"]
OFFICE_SUFFIXES: dict[OfficeKind, tuple[str, ...]] = {
    "word": (".doc", ".docx", ".odt"),
    "excel": (".xls", ".xlsx", ".ods"),
    "powerpoint": (".ppt", ".pptx", ".odp"),
}
_SANDBOX = "/tmp"  # noqa: S108  # nosec B108
_MAX_BYTES = 64 * 1024**2
_MAX_PDF = 128 * 1024**2


@dataclass(frozen=True)
class SheetInventory:
    names: tuple[str, ...]
    digest: bytes


@dataclass(frozen=True)
class OfficeRequest:
    kind: OfficeKind
    source: Path
    output: Path | None = None
    digest: bytes = b""
    sheets: tuple[int, ...] = ()
    fit_width: bool = False


class OfficeError(Exception):
    """A fixed, localizable failure code. Do not propagate process diagnostics."""


def _selection(request: OfficeRequest) -> str:
    if request.source.suffix.lower() not in OFFICE_SUFFIXES[request.kind]:
        raise OfficeError("invalid")
    if type(request.fit_width) is not bool or (
        request.fit_width and (request.kind != "excel" or request.output is None)
    ):
        raise OfficeError("invalid")
    if request.output is None:
        if request.kind != "excel":
            raise OfficeError("invalid")
        return "inspect"
    # Answers "free" in a folder out of reach, where Path.exists raises: the job refuses it.
    if request.output.suffix.lower() != ".pdf" or os.path.lexists(request.output):
        raise OfficeError("output")
    if request.kind != "excel":
        return "all"
    if (
        not request.digest
        or not 0 < len(request.sheets) <= 256
        or any(type(i) is not int or not 0 <= i < 256 for i in request.sheets)
    ):
        raise OfficeError("select")
    return ("width:" if request.fit_width else "") + ",".join(map(str, request.sheets))


def _stage(path: Path, copy: Path) -> bytes:
    if not stat.S_ISREG(path.lstat().st_mode):
        raise OfficeError("invalid")
    digest = hashlib.sha256()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as source:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= _MAX_BYTES:
            raise OfficeError("invalid")
        with copy.open("xb") as dest:
            while chunk := source.read(1024**2):
                if dest.tell() + len(chunk) > before.st_size:
                    raise OfficeError("changed")
                dest.write(chunk)
                digest.update(chunk)
            if dest.tell() != before.st_size or before.st_ctime_ns != os.fstat(fd).st_ctime_ns:
                raise OfficeError("changed")
    return digest.digest()


def _region() -> str:
    """Regional formats of the session, such as fr-FR. Empty keeps LibreOffice's en-US."""
    # The launcher sets LC_ALL to C.UTF-8 when the session leaves it unset.
    for name in ("LC_ALL", "LANG"):
        if found := re.match(r"([a-z]{2,3})_([A-Z]{2})(?![^.@])", os.environ.get(name, "")):
            return "-".join(found.groups())
    return ""


def _command(source: Path, result: Path, selection: str) -> tuple[str, ...]:
    # No host home, IPC sockets, display, user configuration or destination mount.
    # /tmp and the office profile live inside the namespace only. The result
    # file is pre-created so there is no host directory to enumerate or replace.
    helper = Path(__file__).with_name("office_export.py").resolve(strict=True)
    # fmt: off
    return (
        "/usr/bin/bwrap", "--unshare-all", "--die-with-parent", "--new-session",
        "--cap-drop", "ALL", "--clearenv",
        "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib",
        "--symlink", "usr/lib64", "/lib64", "--symlink", "usr/bin", "/bin",
        "--ro-bind", "/etc/libreoffice", "/etc/libreoffice",
        "--ro-bind", "/etc/fonts", "/etc/fonts",
        "--size", "536870912", "--tmpfs", _SANDBOX, "--dir", _SANDBOX + "/home",
        "--proc", "/proc", "--dev", "/dev", "--chdir", _SANDBOX,
        "--ro-bind", str(source), _SANDBOX + "/source" + source.suffix,
        "--ro-bind", str(helper), _SANDBOX + "/office_export.py",
        "--bind", str(result), _SANDBOX + "/result",
        "--setenv", "HOME", _SANDBOX + "/home", "--setenv", "TMPDIR", _SANDBOX,
        "--setenv", "PATH", "/usr/bin:/bin", "--setenv", "LANG", "C.UTF-8",
        "--setenv", "SAL_USE_VCLPLUGIN", "svp", "--setenv", "PRIVEOPDF_REGION", _region(),
        "--", "/usr/bin/prlimit", "--as=3221225472", "--cpu=55",
        f"--fsize={_MAX_PDF}", "--nofile=1024", "--core=0",
        "--", "/usr/bin/python3", "-I", "-B", _SANDBOX + "/office_export.py",
        source.suffix[1:], selection,
    )
    # fmt: on


def valid_sheet_name(name: object) -> bool:
    return isinstance(name, str) and 0 < len(name) <= 255 and plain_line(name)


def _inventory(path: Path, digest: bytes) -> SheetInventory:
    if not 0 < path.stat().st_size <= 256 * 1024:
        raise OfficeError("invalid")
    names = json.loads(path.read_bytes())
    if (
        type(names) is not list
        or not 0 < len(names) <= 256
        or not all(map(valid_sheet_name, names))
        or len(set(names)) != len(names)
    ):
        raise OfficeError("invalid")
    return SheetInventory(tuple(names), digest)


class OfficeConversion:
    def __init__(self) -> None:
        self._cancel = Event()
        self._supervisor = ProcessSupervisor()

    def cancel(self) -> None:
        self._cancel.set()
        self._supervisor.request_cancel()

    def _export(self, source: Path, result: Path, selection: str) -> None:
        if not all(
            Path(p).is_file()
            for p in (
                "/usr/bin/bwrap",
                "/usr/lib/libreoffice/program/soffice",
                "/usr/bin/prlimit",
                "/usr/bin/python3",
                "/usr/lib/python3/dist-packages/uno.py",
            )
        ):
            raise OfficeError("unavailable")
        deadline = time.monotonic() + 65
        with subprocess.Popen(  # noqa: S603  # nosec B603
            _command(source, result, selection),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env={},
            close_fds=True,
            start_new_session=True,
        ) as process:
            try:
                while process.poll() is None:
                    if self._cancel.wait(0.05):
                        raise OfficeError("cancelled")
                    if time.monotonic() >= deadline:
                        raise OfficeError("timeout")
                if process.returncode != 0:
                    raise OfficeError("failed" if process.returncode == 65 else "unavailable")
            finally:
                # The whole group: a sandbox still starting does not watch its parent yet.
                _signal_process_group(process, signal.SIGKILL)

    def run(self, request: OfficeRequest) -> JobResult | SheetInventory:
        selection = _selection(request)
        if self._cancel.is_set():
            raise OfficeError("cancelled")
        with tempfile.TemporaryDirectory(prefix="priveopdf-office-") as directory:
            source = Path(directory) / ("source" + request.source.suffix.lower())
            candidate = Path(directory) / "result.pdf"
            candidate.touch(mode=0o600, exist_ok=False)
            digest = _stage(request.source, source)
            if request.digest and digest != request.digest:
                raise OfficeError("changed")
            self._export(source, candidate, selection)
            if self._cancel.is_set():
                raise OfficeError("cancelled")
            if request.output is None:
                return _inventory(candidate, digest)
            info = candidate.lstat()
            if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= _MAX_PDF:
                raise OfficeError("failed")
            # Existing isolated worker removes links, actions, attachments, metadata and
            # annotations, checks page geometry and streams, then publishes atomically.
            options = RemoveMetadataOptions(
                output_path=request.output,
                deep_clean=True,
                remove_attachments=True,
                source_identity=(
                    info.st_dev,
                    info.st_ino,
                    info.st_size,
                    info.st_mtime_ns,
                    info.st_ctime_ns,
                ),
            )
            return self._supervisor.run_job(
                JobRequest(
                    OperationType.REMOVE_METADATA, (candidate,), request.output.parent, options
                )
            )
