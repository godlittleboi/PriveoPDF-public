"""Fixed SANE commands inside a USB-only helper. There is no implicit discovery."""

from __future__ import annotations

import os
import re
import subprocess
import time
import uuid
from contextlib import suppress
from pathlib import Path
from typing import BinaryIO, cast

from priveopdf.ui.i18n import Locale
from priveopdf.ui.scanner_i18n import scan_text
from priveopdf.workers.network_isolation import document_namespace_verified

SPOOL = Path("/tmp/priveopdf-scan")  # noqa: S108 - private mount in both namespaces
_CONFIG = Path("/tmp/sane-local")  # noqa: S108 - helper-private tmpfs
_SCANIMAGE = "/usr/bin/scanimage"
BACKENDS = (
    "avision",
    "canon_dr",
    "canon_lide70",
    "epson",
    "epson2",
    "epsonds",
    "genesys",
    "hp5400",
    "pixma",
    "plustek",
    "snapscan",
    "xerox_mfp",
)
SOURCES = {"auto": "", "flatbed": "Flatbed", "adf": "ADF"}
MODES = {"color": "Color", "gray": "Gray"}
RESOLUTIONS = (150, 200, 300)
MAX_SCAN_BYTES = 32 * 1024**2
MAX_SESSION_BYTES = 200 * 1024**2
MAX_SCANS = 25
MAX_LIST_BYTES = 8192
_NONCE_PATTERN = r"[a-f0-9]{32}"
_LIST = re.compile(rf"({_NONCE_PATTERN})\.list")
_ACQUIRE = re.compile(
    rf"({_NONCE_PATTERN})_(fr|en|es)_({_NONCE_PATTERN})_(auto|flatbed|adf)_(color|gray)_(150|200|300)\.scan"
)
_DEVICE = re.compile(r"([a-z0-9_]+):libusb:([0-9]{3}):([0-9]{3})")
_LABEL = re.compile(r"[A-Za-z0-9 .()+_-]{1,80}")


def _usb(name: str) -> bool:
    match = _DEVICE.fullmatch(name)
    if match:
        return match[1] in BACKENDS and 0 < int(match[2]) < 256 and 0 < int(match[3]) < 128
    # Canon's local pixma driver uses VID/PID_serial. Its network variant
    # starts with a protocol rather than a USB vendor ID.
    return re.fullmatch(r"pixma:04[Aa]9[0-9A-Fa-f]{4}_[A-Za-z0-9-]{1,64}", name) is not None


def _config(root: Path, profiles: Path) -> None:
    """Use only USB rules, never the host's network, daemon or device lists."""
    root.mkdir(mode=0o700)
    (root / "dll.conf").write_text("\n".join(BACKENDS) + "\n", encoding="ascii")
    for backend in BACKENDS:
        rules = []
        with suppress(OSError), (profiles / f"{backend}.conf").open("rb") as stream:
            for raw in stream.read(256 * 1024).splitlines():
                text = raw.split(b"#", 1)[0].strip()
                if re.fullmatch(rb"usb(?:[ \t]+0x[0-9a-fA-F]{4}[ \t]+0x[0-9a-fA-F]{4})?", text):
                    rules.append(text)
        if rules:
            (root / f"{backend}.conf").write_bytes(b"\n".join(rules) + b"\n")


def _command(
    command: tuple[str, ...], request: Path, timeout: float, output: BinaryIO | None = None
) -> str:
    if not request.is_file() or request.is_symlink():
        return "cancel"
    # Absolute executable, strict backend + option lists, no shell, no document names.
    with subprocess.Popen(  # noqa: S603
        command,
        stdin=subprocess.DEVNULL,
        stdout=output if output is not None else subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ) as process:
        deadline = time.monotonic() + timeout
        while process.poll() is None:
            if not request.exists() or time.monotonic() >= deadline:
                process.kill()
                process.wait()
                return "cancel" if not request.exists() else "timeout"
            time.sleep(0.08)
        return "ok" if process.returncode == 0 else "failed"


def _discover(request: Path) -> dict[str, str]:
    import tempfile

    with tempfile.TemporaryFile() as data:
        status = _command((_SCANIMAGE, "--formatted-device-list=%d|%v %m%n"), request, 20, data)
        if status != "ok" or data.tell() > 65536:
            raise OSError("enumeration unavailable")
        data.seek(0)
        found = {}
        for line in data.read(65536).decode("ascii", "replace").splitlines():
            name, _, model = line.partition("|")
            if not _usb(name):
                continue
            cleaned = re.sub(r"[^A-Za-z0-9 .()+_-]", "", model).strip()[:60]
            found[name] = f"{cleaned or name.split(':')[0]} (USB {len(found) + 1})"
            if len(found) >= 32:
                break
        return found


def decode_devices(data: bytes) -> list[tuple[str, str]]:
    if len(data) > MAX_LIST_BYTES:
        raise ValueError("device list too large")
    devices = []
    for line in data.decode("ascii").splitlines():
        token, _, label = line.partition("|")
        if (
            len(devices) >= 32
            or not re.fullmatch(_NONCE_PATTERN, token)
            or not _LABEL.fullmatch(label)
        ):
            raise ValueError("invalid device entry")
        devices.append((token, label))
    return devices


def _acquire(
    request: Path,
    device: str,
    label: str,
    locale: Locale,
    source: str,
    mode: str,
    dpi: int,
    output: BinaryIO,
) -> str:
    if not (
        _usb(device)
        and _LABEL.fullmatch(label)
        and source in SOURCES
        and mode in MODES
        and dpi in RESOLUTIONS
    ):
        return "failed"
    decision = _command(
        (
            "/usr/bin/zenity",
            "--question",
            "--default-cancel",
            "--no-markup",
            "--title",
            scan_text("title", locale),
            "--text",
            scan_text("confirm", locale, device=label, dpi=dpi),
        ),
        request,
        75,
    )
    if decision != "ok":
        return "timeout" if decision == "timeout" else "cancel"
    if not request.exists() or _discover(request).get(device) != label:
        return "changed"
    command: tuple[str, ...] = (_SCANIMAGE, "--device-name=" + device, "--format=png")
    # Changing source can reset mode and resolution in a SANE driver.
    if SOURCES[source]:
        command += ("--source", SOURCES[source])
    command += ("--mode", MODES[mode], "--resolution", str(dpi))
    result = _command(command, request, 120, output)
    if result != "ok":
        return result
    size = output.tell()
    output.seek(0)
    if not 8 < size <= MAX_SCAN_BYTES or output.read(8) != b"\x89PNG\r\n\x1a\n":
        return "failed"
    return "png"


def _at_limit(root: Path, addition: int = 0) -> bool:
    pages = tuple(p for p in root.glob("*.png") if re.fullmatch(_NONCE_PATTERN, p.stem))
    return (
        len(pages) >= MAX_SCANS
        or sum(p.lstat().st_size for p in pages) + max(1, addition) > MAX_SESSION_BYTES
    )


def _service_once(root: Path, devices: dict[str, tuple[str, str]]) -> None:
    for request in root.iterdir():
        listing = _LIST.fullmatch(request.name)
        scan = _ACQUIRE.fullmatch(request.name)
        match = listing or scan
        if match is None or request.is_symlink() or not request.is_file():
            continue
        token = match[1]
        candidate = root / (token + ".part")
        try:
            with candidate.open("x+b") as stream:
                if listing:
                    devices.clear()
                    devices.update(
                        (uuid.uuid4().hex, (name, label))
                        for name, label in _discover(request).items()
                    )
                    stream.write(
                        "".join(f"{key}|{value[1]}\n" for key, value in devices.items()).encode(
                            "ascii"
                        )
                    )
                    result = "devices"
                elif _at_limit(root):
                    result = "limit"
                elif scan and scan[3] in devices:
                    device, label = devices[scan[3]]
                    result = _acquire(
                        request,
                        device,
                        label,
                        cast(Locale, scan[2]),
                        scan[4],
                        scan[5],
                        int(scan[6]),
                        stream,
                    )
                    if result == "png":
                        stream.seek(0, os.SEEK_END)
                        if _at_limit(root, stream.tell()):
                            result = "limit"
                else:
                    result = "changed"
            if request.exists():
                if result in {"devices", "png"}:
                    candidate.replace(root / (token + "." + result))
                else:
                    (root / (token + "." + result)).touch(exist_ok=False)
        except (OSError, subprocess.SubprocessError):
            if request.exists():
                (root / (token + ".failed")).touch(exist_ok=False)
        finally:
            candidate.unlink(missing_ok=True)
            request.unlink(missing_ok=True)
        return


def main() -> int:
    if not document_namespace_verified() or not SPOOL.is_dir() or not Path("/dev/bus/usb").is_dir():
        return 78
    import resource

    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_SCAN_BYTES, MAX_SCAN_BYTES))
    _config(_CONFIG, Path("/profiles"))
    os.environ["SANE_CONFIG_DIR"] = str(_CONFIG)
    devices: dict[str, tuple[str, str]] = {}
    while True:
        with suppress(OSError):
            _service_once(SPOOL, devices)
        time.sleep(0.25)


if __name__ == "__main__":
    raise SystemExit(main())
