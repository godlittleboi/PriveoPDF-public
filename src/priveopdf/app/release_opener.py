"""Open a verified release page or a confirmed email draft in the user's desktop session.

The brokers run in sandboxes without the user's home, session bus or desktop
settings: a browser or an email app started there cannot use the user's own. The
launcher therefore runs this helper outside every sandbox. From the update broker
it accepts a single release page of the public repository; from the confirmation
service, the name of a private folder that holds ``document.pdf`` (#539). It never
receives a path, a recipient or a command, and reports what the program accepted.
"""

from __future__ import annotations

import argparse
import configparser
import os
import re
import shutil
import stat
import subprocess
import time
from collections.abc import Callable, Sequence
from contextlib import suppress
from pathlib import Path

OPEN_RELEASE_REQUEST = "open-release.request"
OPEN_RELEASE_STATUS = "open-release.status"
# The broker waits this long for a status; keep the opener's own wait below it.
STATUS_WAIT_SECONDS = 2.5
OPENER_GRACE_SECONDS = 1.5
XDG_OPEN = Path("/usr/bin/xdg-open")  # xdg-utils, a package dependency; never from PATH (F05)
XDG_MIME = Path("/usr/bin/xdg-mime")  # xdg-utils too
# The distribution's own Thunderbird. A snap or a Flatpak cannot read the private copy; the
# launcher that Ubuntu's snap leaves in /usr/bin comes without the program itself.
THUNDERBIRD = Path("/usr/bin/thunderbird")
THUNDERBIRD_PROGRAM = Path("/usr/lib/thunderbird/thunderbird")
_DRAFT_FOLDER = re.compile(r"tmp[a-z0-9_]{8}")  # the names of tempfile.mkdtemp
_RELEASE_URL = re.compile(
    r"https://github\.com/godlittleboi/PriveoPDF(?:-public)?/releases(?:/tag/[A-Za-z0-9._-]{1,64})?\Z"
)


def is_release_page(url: str) -> bool:
    return _RELEASE_URL.match(url) is not None


def _start(*command: str) -> bool:
    """True when the program accepted the request, or is still running."""
    try:
        process = subprocess.Popen(  # noqa: S603 - fixed program, validated argument
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            start_new_session=True,
        )
    except OSError:
        return False
    try:
        return process.wait(timeout=OPENER_GRACE_SECONDS) == 0
    except subprocess.TimeoutExpired:
        return True  # some programs stay in the foreground once their window is up


def open_release_page(url: str) -> bool:
    return XDG_OPEN.is_file() and is_release_page(url) and _start(str(XDG_OPEN), url)


def _default_mail_command() -> str:
    """The command line in the desktop entry of the default email app."""
    name = subprocess.run(  # noqa: S603 - fixed program and arguments
        (str(XDG_MIME), "query", "default", "x-scheme-handler/mailto"),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=False,
        timeout=2,
    ).stdout.decode()
    folders = (
        os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share",
        *(os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":"),
    )
    for folder in folders:
        entry = configparser.RawConfigParser(strict=False, delimiters="=")
        # read() skips a missing entry and a folder closed to the user.
        if entry.read(Path(folder, "applications", name.strip()), encoding="utf-8"):
            return entry.get("Desktop Entry", "Exec", fallback="")
    return ""


def thunderbird_is_default() -> bool:
    """True when email goes to the distribution's own Thunderbird, not to another copy of it.

    The name of the entry does not tell: Thunderbird writes ``userapp-Thunderbird-….desktop``
    when the user makes it the default there. Its command is compared here, never run.
    """
    try:
        if not THUNDERBIRD.is_file() or not THUNDERBIRD_PROGRAM.is_file():
            return False
        program, _, argument = _default_mail_command().partition(" ")
        found = shutil.which(program)
        return (
            argument.strip() == "%u"
            and found is not None
            and any(own.samefile(found) for own in (THUNDERBIRD, THUNDERBIRD_PROGRAM))
        )
    except (OSError, ValueError, configparser.Error, subprocess.TimeoutExpired):
        return False


def compose_in_thunderbird(document: Path) -> bool:
    """Open a draft with this private copy attached, without recipient or text.

    The desktop portal passes the copy in a ``mailto:`` address, whose attachment
    Thunderbird ignores.
    """
    try:
        folder, info = document.parent.lstat(), document.lstat()
    except OSError:
        return False
    if (
        not stat.S_ISDIR(folder.st_mode)
        or not stat.S_ISREG(info.st_mode)
        or not folder.st_uid == info.st_uid == os.getuid()
        or info.st_nlink != 1
        or not thunderbird_is_default()
    ):
        return False
    # as_uri() leaves no quote, comma or space that could end or split the value.
    return _start(str(THUNDERBIRD), "-compose", f"attachment='{document.as_uri()}'")


def serve_once(directory: Path, opener: Callable[[str], bool] = open_release_page) -> bool:
    """Handle one pending request; False when there is none."""
    request = directory / OPEN_RELEASE_REQUEST
    try:
        descriptor = os.open(request, os.O_RDONLY | os.O_NOFOLLOW)
    except OSError:
        return False
    with os.fdopen(descriptor, "rb") as stream:
        raw = stream.read(4096)
    request.unlink(missing_ok=True)
    url = raw.decode("ascii", errors="replace").strip()
    status = "ok" if opener(url) else "failed"
    pending = directory / f".{OPEN_RELEASE_STATUS}.{os.getpid()}"
    pending.write_text(status + "\n", encoding="ascii")
    pending.replace(directory / OPEN_RELEASE_STATUS)
    return True


def serve_draft_once(
    attachments: Path, composer: Callable[[Path], bool] = compose_in_thunderbird
) -> bool:
    """Handle one pending draft; False when there is none."""
    try:
        requests = [entry for entry in attachments.iterdir() if entry.suffix == ".draft"]
    except OSError:
        return False  # no confirmation service in this session
    for request in requests:
        if not _DRAFT_FOLDER.fullmatch(request.stem):
            continue
        try:
            request.unlink()  # whoever removes it owns the draft
        except OSError:
            continue  # withdrawn: the service has turned to the portal
        folder = request.with_suffix("")
        answer = ".ok" if composer(folder / "document.pdf") else ".portal"
        with suppress(OSError):
            folder.with_suffix(answer).touch(mode=0o600, exist_ok=False)
        return True
    return False


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path, required=True)
    parser.add_argument("--attachments", type=Path, required=True)
    options = parser.parse_args(arguments)
    directory = options.dir.resolve(strict=True)
    # The launcher stops this helper on exit; a killed launcher cannot (N7). One killed
    # before this line leaves a folder that the next start removes.
    launcher = os.getppid()
    while os.getppid() == launcher and directory.is_dir():
        if not serve_once(directory) and not serve_draft_once(options.attachments):
            time.sleep(0.1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
