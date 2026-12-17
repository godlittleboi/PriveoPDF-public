"""Receive a signed Linux package after the document and network processes exit."""

from __future__ import annotations

import hashlib
import os
import stat
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO

from packaging.version import Version

from priveopdf.app import update_checker as updates
from priveopdf.app.app_info import get_app_version
from priveopdf.ui.i18n import tr


@contextmanager
def _regular(path: Path, limit: int) -> Iterator[BinaryIO]:
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as file:
        info = os.fstat(file.fileno())
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_nlink != 1
            or not 0 < info.st_size <= limit
        ):
            raise ValueError("invalid staged file")
        yield file


def verified_offer(directory: Path) -> updates.VersionManifest:
    info = directory.lstat()
    if (
        not updates.package_channel_ready()
        or not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.getuid()
        or info.st_mode & 0o077
    ):
        raise ValueError("unavailable channel")
    with _regular(directory / "manifest.json", updates.MAX_RESPONSE_BYTES) as file:
        envelope = updates.decode_manifest_json(file.read(updates.MAX_RESPONSE_BYTES + 1))
    manifest = updates.parse_version_manifest(envelope, expected_channel="stable")
    version = Version(manifest.latest_version)
    if (
        version <= Version(get_app_version())
        or version.is_prerelease
        or version.is_devrelease
        or version.local is not None
        or not manifest.download_url.split("?", 1)[0].endswith(".deb")
    ):
        raise ValueError("invalid version")
    with _regular(directory / "priveopdf.deb", updates.MAX_PACKAGE_BYTES) as file:
        digest = hashlib.sha256()
        while block := file.read(256 * 1024):
            digest.update(block)
        if digest.hexdigest() != manifest.sha256:
            raise ValueError("package changed")
    return manifest


def save_package(directory: Path, folder: Path, manifest: updates.VersionManifest) -> Path:
    """Copy to a fresh, non-executable file. Never replace an existing file."""
    target = folder / f"priveopdf-{manifest.latest_version}.deb"
    with (
        _regular(directory / "priveopdf.deb", updates.MAX_PACKAGE_BYTES) as file,
        tempfile.NamedTemporaryFile(dir=folder, delete_on_close=False) as saved,
    ):
        digest = hashlib.sha256()
        remaining = updates.MAX_PACKAGE_BYTES
        while block := file.read(256 * 1024):
            remaining -= len(block)
            if remaining < 0:
                raise ValueError("package too large")
            saved.write(block)
            digest.update(block)
        if digest.hexdigest() != manifest.sha256:
            raise ValueError("package changed")
        saved.flush()
        os.fsync(saved.fileno())
        os.link(saved.name, target)
    return target


def offer(directory: Path) -> int:
    from PySide6.QtCore import QStandardPaths, QUrl
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

    from priveopdf.app.settings import AppSettings

    if not updates.package_channel_ready():
        return 1
    app = QApplication.instance() or QApplication(["PriveoPDF"])
    if not isinstance(app, QApplication):
        return 1
    app.setQuitOnLastWindowClosed(False)
    settings = AppSettings()
    if not settings.automatic_package_downloads():
        return 0
    locale = settings.language()
    try:
        manifest = verified_offer(directory)
        version = manifest.latest_version
        folder = QFileDialog.getExistingDirectory(
            None,
            tr("package.folder", locale, version=version),
            QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation),
        )
        # Another process may have withdrawn consent while the dialog was open.
        if not folder or not AppSettings().automatic_package_downloads():
            return 0
        target = save_package(directory, Path(folder), manifest)
        # Source and DEV never open an installer. The desktop owns the final
        # installation prompt and authorisation, even in an installed build.
        if (
            getattr(sys, "frozen", False)
            and QMessageBox.question(
                None,
                "PriveoPDF",
                tr("package.open", locale, version=version),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            == QMessageBox.StandardButton.Yes
            and AppSettings().automatic_package_downloads()
        ):
            opened = QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))
            if not opened:
                QMessageBox.warning(None, "PriveoPDF", tr("package.saved", locale))
        return 0
    except (OSError, ValueError, updates.UpdateCheckError):
        QMessageBox.warning(None, "PriveoPDF", tr("package.failure", locale))
        return 1


if __name__ == "__main__" and len(sys.argv) == 2:
    raise SystemExit(offer(Path(sys.argv[1])))
