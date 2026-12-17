"""Local direct queues only. Separate network namespace, no home or update sockets."""

from __future__ import annotations

import os
import re
import stat
import subprocess
import time
from contextlib import suppress
from pathlib import Path
from typing import cast

from priveopdf.ui.i18n import Locale, tr
from priveopdf.workers.network_isolation import document_namespace_verified

SPOOL = Path("/tmp/priveopdf-print")  # noqa: S108 - session-private mount in the launcher
_QUEUE = r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,126}"
_JOB = re.compile(
    rf"([a-f0-9]{{32}})_(fr|en|es)_([1-9]\d{{0,2}})_([1-9]\d{{0,2}})_([1-9]|10)_({_QUEUE})\.job",
    re.ASCII,
)
_CUPS = "/run/cups/cups.sock"


def direct_queues(output: str) -> list[str]:
    queues = []
    for line in output.splitlines():
        match = re.fullmatch(
            rf"device for ({_QUEUE}): (?:usb://|hp:/usb/|parallel:/dev/|serial:/dev/).+", line
        )
        if match:
            queues.append(match[1])
    return sorted(set(queues))[:100]


def _queues() -> list[str]:
    try:
        check = subprocess.run(  # noqa: S603 - fixed local UNIX socket
            ("/usr/bin/lpstat", "-h", _CUPS, "-v"), capture_output=True, timeout=4, check=True
        )
        return direct_queues(check.stdout.decode("utf-8", "replace"))
    except (OSError, subprocess.SubprocessError):
        return []


def _confirm(title: str, text: str) -> bool:
    # The document UI cannot itself authorise a spool operation.
    confirm = subprocess.run(  # noqa: S603 - fixed binary, no markup, validated arguments
        (
            "/usr/bin/zenity",
            "--question",
            "--default-cancel",
            "--no-markup",
            "--title",
            title,
            "--text",
            text,
        ),
        check=False,
        timeout=90,
        stdin=subprocess.DEVNULL,
    )
    return confirm.returncode == 0


def _submit(path: Path, locale: Locale, first: int, last: int, copies: int, queue: str) -> str:
    if not (
        1 <= first <= last <= 500
        and 1 <= copies <= 10
        and re.fullmatch(_QUEUE, queue)
        and queue in _queues()
    ):
        return "fail"
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as data:
        info = os.fstat(fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or not 1 <= info.st_size <= 300 * 1024**2
        ):
            return "fail"
        prompt = tr("print.question", locale, queue=queue, first=first, last=last, count=copies)
        if not _confirm(tr("print.title", locale), prompt):
            return "cancel"
        if queue not in _queues() or path.stat(follow_symlinks=False) != info:
            return "fail"
        try:
            command = (
                "/usr/bin/lp",
                "-h",
                _CUPS,
                "-d",
                queue,
                "-t",
                "PriveoPDF",
                "-n",
                str(copies),
                "-P",
                f"{first}-{last}",
                "-o",
                "fit-to-page",
                "-",
            )
            result = subprocess.run(command, stdin=data, timeout=25, check=False)  # noqa: S603
        except subprocess.TimeoutExpired:
            return "unknown"
        return "ok" if result.returncode == 0 else "fail"


def _service_once(root: Path) -> None:
    refresh = root / "refresh"
    if refresh.is_file():
        refresh.unlink()
        pending = root / "pending"
        with pending.open("x", encoding="ascii") as f:
            f.write("\n".join(_queues()))
        pending.replace(root / "queues")
    for request in root.glob("*.job"):
        match = _JOB.fullmatch(request.name)
        if not match:
            continue
        request.unlink()
        nonce, locale, first, last, count, queue = match.groups()
        payload = root / (nonce + ".pdf")
        try:
            result = _submit(
                payload, cast(Locale, locale), int(first), int(last), int(count), queue
            )
        except (OSError, subprocess.SubprocessError):
            result = "fail"
        payload.unlink(missing_ok=True)
        (root / (nonce + "." + result)).touch(exist_ok=False)
        return


def main() -> int:
    if not document_namespace_verified() or not Path(_CUPS).is_socket():
        return 78
    os.umask(0o077)
    while True:
        with suppress(OSError):
            _service_once(SPOOL)
        time.sleep(0.4)


if __name__ == "__main__":
    raise SystemExit(main())
