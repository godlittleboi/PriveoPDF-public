"""A fixed-purpose DEV broker. No document, application ID or path comes from the UI."""

from __future__ import annotations

import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import time
from contextlib import suppress
from pathlib import Path

from priveopdf.ui.i18n_reader import READER
from priveopdf.workers.network_isolation import document_namespace_verified

SPOOL = Path("/tmp/priveopdf-default")  # noqa: S108 - private launch mount
DESKTOP = "priveopdf-dev.desktop"
_ID = r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,220}\.desktop"
_ROW = re.compile(rf"application/pdf[ \t]*=[ \t]*(?:{_ID};)*{_ID};?")
_REQUEST = re.compile(r"([0-9a-f]{32})_(fr|en|es)_(query|set|restore)")
_SECTION = "[Default Applications]"


def _read(path: Path, limit: int = 1024**2) -> str | None:
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as file:
        info = os.fstat(fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_nlink != 1
            or info.st_size > limit
            or info.st_mode & stat.S_IWOTH
        ):
            raise ValueError
        data = file.read(limit + 1)
        if len(data) != info.st_size or os.fstat(fd).st_ctime_ns != info.st_ctime_ns:
            raise ValueError
        return data.decode("utf-8")


def _write(path: Path, expected: str | None, updated: str | None) -> None:
    # The directory lock serialises PriveoPDF instances. Check for unrelated edits too.
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            if updated is not None:
                f.write(updated)
                f.flush()
                os.fsync(f.fileno())
        if _read(path) != expected:
            raise ValueError
        if updated is None:
            path.unlink()
        else:
            Path(name).replace(path)
    finally:
        Path(name).unlink(missing_ok=True)


def _desktop_valid(project: Path, data: Path) -> bool:
    # Match the installed template including %F. No alternate Exec, actions or D-Bus.
    try:
        if not re.fullmatch(r"/[\w/.+@-]+", str(project)):
            return False
        template = (project / "priveopdf-dev.desktop.in").read_text(encoding="utf-8")
        icon = data / "icons/hicolor/scalable/apps/priveopdf-dev.svg"
        wanted = template.replace("@@PROJECT@@", str(project)).replace("@@DEV_ICON@@", str(icon))
        desktop = data / "applications" / DESKTOP
        return (
            _read(desktop, 8192) == wanted
            and f"Exec=/bin/bash {project}/tools/launch_priveopdf_dev.sh %F\n" in wanted
            and "MimeType=application/pdf;\n" in wanted
            and all(
                (project / "tools" / script).is_file()
                for script in ("launch_priveopdf.sh", "launch_priveopdf_dev.sh")
            )
        )
    except (OSError, ValueError):
        return False


def _current() -> str:
    # A fresh GIO process observes the effective handler, including desktop overrides.
    result = subprocess.run(  # noqa: S603
        ["/usr/bin/gio", "mime", "application/pdf"],
        env={**os.environ, "LC_ALL": "C.UTF-8", "LANGUAGE": "C"},
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=True,
        timeout=4,
    )
    first = result.stdout.decode("utf-8").splitlines()[0]
    if first == "No default applications for “application/pdf”":
        return ""
    match = re.fullmatch(rf"Default application for “application/pdf”: ({_ID})", first)
    if not match:
        raise ValueError
    return match.group(1)


def _replace_row(content: str, row: str, *, drop_section: bool = False) -> tuple[str, str, bool]:
    # Preserve comments, other MIME types and Added/Removed Associations verbatim.
    lines = content.splitlines(keepends=True)
    inside = False
    section = found = None
    for index, line in enumerate(lines):
        clean = line.strip()
        if clean.startswith("["):
            inside = clean == _SECTION
            if inside:
                if section is not None:
                    raise ValueError
                section = index
        elif inside and clean.partition("=")[0].strip() == "application/pdf":
            if found is not None or not _ROW.fullmatch(clean):
                raise ValueError
            found = index
    previous = ""
    if found is not None:
        previous = lines.pop(found)
        if row:
            lines.insert(found, row)
    elif section is None:
        lines[:0] = [_SECTION + "\n", row]
    else:
        if not lines[section].endswith("\n"):
            lines[section] += "\n"
        lines.insert(section + 1, row)
    if drop_section and section is not None:
        # Ignore unrelated comments when checking whether the added section is empty.
        for line in lines[section + 1 :]:
            if line.strip() and not line.strip().startswith("#"):
                if line.strip().startswith("["):
                    lines.pop(section)
                break
        else:
            lines.pop(section)
    return "".join(lines), previous, section is None


def _confirm(action: str, locale: str, previous: str, request: Path) -> bool:
    labels = READER[locale]
    detail = labels["association." + action + "_prompt"].format(
        previous=previous or labels["association.none"]
    )
    with subprocess.Popen(  # noqa: S603
        [
            "/usr/bin/zenity",
            "--question",
            "--no-markup",
            "--default-cancel",
            "--title=PriveoPDF DEV",
            "--text=" + detail,
            "--ok-label=" + labels["association." + action],
            "--cancel-label=" + labels["reader.abort"],
        ],
        env={**os.environ, "XDG_CONFIG_HOME": "/tmp", "GSETTINGS_BACKEND": "memory"},  # noqa: S108
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ) as prompt:
        deadline = time.monotonic() + 75
        while prompt.poll() is None:
            if time.monotonic() >= deadline or not request.is_file() or request.is_symlink():
                prompt.kill()
                return False
            time.sleep(0.2)
        return prompt.returncode == 0


def _desired(previous: str) -> str:
    return "application/pdf=" + DESKTOP + ";" + (previous + ";" if previous else "") + "\n"


def _handle(
    request: Path, action: str, locale: str, project: Path, config: Path, data: Path
) -> str:
    path = config / "mimeapps.list"
    backup = config / ".priveopdf-dev-pdf-default"
    if not _desktop_valid(project, data):
        return "missing"
    original = _read(path)
    saved = _read(backup, 8192)
    current = _current()
    if current == DESKTOP:
        if saved is None:
            return "active"
        previous, row, header, absent = json.loads(saved)
        if (
            not isinstance(previous, str)
            or (previous and not re.fullmatch(_ID, previous))
            or not isinstance(row, str)
            or (row and (len(row.splitlines()) != 1 or not _ROW.fullmatch(row.strip())))
            or type(header) is not bool
            or type(absent) is not bool
        ):
            raise ValueError
        # Restoring cannot introduce an arbitrary line or swallow an unrelated entry.
        if (
            row
            and not row.endswith("\n")
            and (original or "").splitlines(keepends=True)[-1:] != [_desired(previous)]
        ):
            row = row.rstrip("\r\n") + "\n"
        updated, old, _ = _replace_row(original or "", row, drop_section=header)
        if old != _desired(previous):
            return "active"
        target = previous
        changed = None if absent and not updated else updated
        expected = "restore"
    else:
        previous = current
        changed, old, header = _replace_row(original or "", _desired(previous))
        target = DESKTOP
        expected = "set"
    if action == "query":
        return expected
    if action != expected:
        return "changed"
    if not _confirm(action, locale, previous, request):
        return "cancel"
    if not request.is_file() or request.is_symlink() or not _desktop_valid(project, data):
        return "cancel"
    if _current() != current or _read(path) != original or _read(backup, 8192) != saved:
        return "changed"
    record = ""
    if action == "set":
        record = json.dumps([previous, old, header, original is None])
        if len(record) > 8192:
            return "failed"
        _write(backup, saved, record)
    try:
        _write(path, original, changed)
    except (OSError, ValueError):
        if action == "set":
            _write(backup, record, saved)
        raise
    try:
        if _current() != target or _read(path) != changed:
            raise ValueError
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        _write(path, changed, original)
        if action == "set":
            _write(backup, record, saved)
        return "rollback" if _current() == current else "failed"
    if action == "restore":
        _write(backup, saved, None)
        return "restored"
    return "selected"


def _service_once(spool: Path, project: Path, config: Path, data: Path) -> None:
    import fcntl

    for request in spool.iterdir():
        match = _REQUEST.fullmatch(request.name)
        if not match or request.is_symlink() or not request.is_file():
            continue
        key, locale, action = match.groups()
        result = "failed"
        try:
            if _read(request, 0) != "":
                raise ValueError
            fd = os.open(config, os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                result = _handle(request, action, locale, project, config, data)
            finally:
                os.close(fd)
        except BlockingIOError:
            result = "busy"
        except (OSError, ValueError, TypeError, IndexError, subprocess.SubprocessError):
            pass
        if request.exists():
            request.unlink()
            (spool / (key + "." + result)).touch(mode=0o600, exist_ok=False)
        return


def main() -> int:
    if len(sys.argv) != 2 or not document_namespace_verified() or not SPOOL.is_dir():
        return 78
    os.umask(0o077)
    while True:
        with suppress(OSError):
            _service_once(
                SPOOL,
                Path(sys.argv[1]),
                Path(os.environ["XDG_CONFIG_HOME"]),
                Path(os.environ["XDG_DATA_HOME"]),
            )
        time.sleep(0.25)


if __name__ == "__main__":
    raise SystemExit(main())
