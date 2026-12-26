"""Linux broker. Only a separate confirmation can hand a URL or PDF to the desktop."""

from __future__ import annotations

import os
import re
import stat
import sys
import tempfile
import time
from contextlib import suppress
from pathlib import Path

from priveopdf.domain.links import plain_line, valid_https
from priveopdf.ui.i18n_reader import READER
from priveopdf.workers.network_isolation import document_namespace_verified

SPOOL = Path("/tmp/priveopdf-reader")  # noqa: S108 - private session mount
MAX_BYTES = 25 * 1024**2
DRAFT_CLAIM_SECONDS = 2.5  # the helper normally answers in less than 2 seconds
DRAFT_ANSWER_SECONDS = 5.0  # above the helper's own limits once it has taken the request
_REQUEST = re.compile(r"([0-9a-f]{32})_(fr|en|es)\.(web|mail)")
_PORTAL = "org.freedesktop.portal.Desktop"
_BASE = "/org/freedesktop/portal/desktop"
_PROXY = "/run/reader-portal.sock"


def _read(path: Path, limit: int) -> bytes:
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_nlink != 1
            or not 0 < info.st_size <= limit
        ):
            raise ValueError("invalid request")
        data = stream.read(limit + 1)
        if len(data) != info.st_size or os.fstat(fd).st_ctime_ns != info.st_ctime_ns:
            raise ValueError("changed request")
        return data


def _confirm(request: Path, kind: str, locale: str, detail: str) -> bool:
    # GTK is loaded only on the isolated side. Never pass URL or filename in argv.
    import gi  # pyright: ignore[reportMissingImports]

    gi.require_version("Gtk", "3.0")
    from gi.repository import GLib, Gtk, Pango  # pyright: ignore[reportMissingImports]

    labels = READER[locale]
    dialog = Gtk.MessageDialog(
        message_type=Gtk.MessageType.QUESTION,
        buttons=Gtk.ButtonsType.NONE,
        text=labels["reader." + kind + "_question"],
    )
    dialog.set_title("PriveoPDF")
    dialog.format_secondary_text(detail + "\n\n" + labels["reader." + kind + "_warning"])
    # An unbroken, 512-byte address must not push either decision off screen.
    for label in dialog.get_message_area().get_children():
        if isinstance(label, Gtk.Label):
            label.set_max_width_chars(58)
            label.set_line_wrap(True)
            label.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    dialog.add_button(labels["reader.abort"], Gtk.ResponseType.CANCEL)
    dialog.add_button(labels["reader." + kind + "_allow"], Gtk.ResponseType.OK)
    dialog.set_default_response(Gtk.ResponseType.CANCEL)
    end = time.monotonic() + 90

    def check():
        if not request.is_file() or time.monotonic() >= end:
            dialog.response(Gtk.ResponseType.CANCEL)
        return True

    timer = GLib.timeout_add(250, check)
    try:
        return dialog.run() == Gtk.ResponseType.OK
    finally:
        GLib.source_remove(timer)
        dialog.destroy()


def _thunderbird_draft(attachment: Path) -> str | None:
    """Ask the launcher's helper, outside this sandbox, for a draft in a native Thunderbird.

    None when it opened nothing and never will: the portal can then take over (#539).
    """
    folder = attachment.parent
    request = folder.with_suffix(".draft")

    def answer(seconds: float) -> str | None:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            for suffix in (".ok", ".portal"):
                with suppress(FileNotFoundError):
                    folder.with_suffix(suffix).unlink()
                    return suffix
            time.sleep(0.05)
        return None

    request.touch(mode=0o600, exist_ok=False)
    found = answer(DRAFT_CLAIM_SECONDS)
    if found is None:
        try:
            request.unlink()  # whoever removes it owns the draft
            return None
        except FileNotFoundError:
            found = answer(DRAFT_ANSWER_SECONDS)
    if found is None:
        return "unknown"  # the draft may be open: never open a second one
    return "ok" if found == ".ok" else None


def _handoff(kind: str, detail: str, attachment: Path | None) -> str:
    from gi.repository import Gio, GLib  # pyright: ignore[reportMissingImports]

    flags = Gio.DBusConnectionFlags
    bus = Gio.DBusConnection.new_for_address_sync(
        "unix:path=" + _PROXY,
        flags.AUTHENTICATION_CLIENT | flags.MESSAGE_BUS_CONNECTION,
        None,
        None,
    )
    bus.set_exit_on_close(False)
    response = []
    loop = GLib.MainLoop()

    def receive(_bus, _sender, path, _interface, _signal, params):
        if path == handle:
            response.append(params.unpack()[0])
            loop.quit()

    sub = bus.signal_subscribe(
        _PORTAL,
        "org.freedesktop.portal.Request",
        "Response",
        None,
        None,
        Gio.DBusSignalFlags.NO_MATCH_RULE,
        receive,
    )
    try:
        files = Gio.UnixFDList.new()
        if kind == "web" and valid_https(detail):
            interface, method = "OpenURI", "OpenURI"
            args = GLib.Variant("(ssa{sv})", ("", detail, {"ask": GLib.Variant("b", True)}))
        elif kind == "mail" and attachment is not None:
            interface, method = "Email", "ComposeEmail"
            with attachment.open("rb") as stream:
                idx = files.append(stream.fileno())
            args = GLib.Variant("(sa{sv})", ("", {"attachment_fds": GLib.Variant("ah", [idx])}))
        else:
            return "failed"
        reply, _ = bus.call_with_unix_fd_list_sync(
            _PORTAL,
            _BASE,
            "org.freedesktop.portal." + interface,
            method,
            args,
            GLib.VariantType.new("(o)"),
            Gio.DBusCallFlags.NONE,
            10_000,
            files,
            None,
        )
        (handle,) = reply.unpack()

        def wait():
            if time.monotonic() >= end:
                loop.quit()
            return True

        end = time.monotonic() + 90
        timer = GLib.timeout_add(500, wait)
        try:
            loop.run()
        finally:
            GLib.source_remove(timer)
        if not response:
            return "unknown"
        return {0: "ok", 1: "cancel"}.get(response[0], "failed")
    finally:
        bus.signal_unsubscribe(sub)
        bus.close_sync(None)


def _pending(request: Path) -> bool:
    return request.is_file() and not request.is_symlink()


def _service_once(root: Path, private: Path) -> None:
    for request in root.iterdir():
        match = _REQUEST.fullmatch(request.name)
        if not match or not _pending(request):
            continue
        token, locale, kind = match.groups()
        candidate = root / (token + ".pdf")
        copied = None
        result = "failed"
        try:
            detail = _read(request, 1024).decode("utf-8")
            if kind == "web":
                if not valid_https(detail):
                    raise ValueError
            else:
                if not (
                    plain_line(detail) and "/" not in detail and detail.lower().endswith(".pdf")
                ):
                    raise ValueError
                data = _read(candidate, MAX_BYTES)
                if not data.startswith(b"%PDF-"):
                    raise ValueError
                if (
                    sum(p.stat().st_size for p in private.glob("*/document.pdf")) + len(data)
                    > 4 * MAX_BYTES
                ):
                    raise ValueError
                copied = Path(tempfile.mkdtemp(dir=private)) / "document.pdf"
                copied.write_bytes(data)
                copied.chmod(0o400)
                del data
            result = "cancel"
            if _confirm(request, kind, locale, detail) and _pending(request):
                drafted = _thunderbird_draft(copied) if copied is not None else None
                # The user may have cancelled in PriveoPDF while the helper was awaited.
                if drafted or _pending(request):
                    result = drafted or _handoff(kind, detail, copied)
        except Exception:
            # Portal/GTK exceptions may contain private information. Report only a fixed code.
            result = "failed"
        finally:
            if copied is not None and result not in {"ok", "unknown"}:
                copied.unlink(missing_ok=True)
                copied.parent.rmdir()
            if kind == "mail":
                candidate.unlink(missing_ok=True)
            if _pending(request):
                request.unlink()
                (root / (token + "." + result)).touch(mode=0o600, exist_ok=False)
        return


def main() -> int:
    if len(sys.argv) != 2 or not document_namespace_verified() or not Path(_PROXY).is_socket():
        return 78
    private = Path(sys.argv[1])
    if not private.is_dir() or private.is_symlink() or not SPOOL.is_dir() or SPOOL.is_symlink():
        return 78
    os.umask(0o077)
    while True:
        with suppress(OSError):
            _service_once(SPOOL, private)
        time.sleep(0.25)


if __name__ == "__main__":
    raise SystemExit(main())
