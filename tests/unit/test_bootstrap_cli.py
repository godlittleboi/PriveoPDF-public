from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from priveopdf.app.bootstrap import (
    document_network_isolation_verified,
    parse_initial_file_paths,
)

ROOT = Path(__file__).resolve().parents[2]


def test_parse_initial_file_paths_preserves_invalid_arguments(tmp_path: Path) -> None:
    missing = tmp_path / "missing.pdf"
    notes = tmp_path / "notes.txt"

    assert parse_initial_file_paths(["priveopdf", str(missing), str(notes)]) == (missing, notes)


def test_initial_file_paths_are_absolute(monkeypatch, tmp_path: Path) -> None:
    """`priveopdf rapport.pdf`: the workers run elsewhere, a relative path was lost."""
    monkeypatch.chdir(tmp_path)
    assert parse_initial_file_paths(["priveopdf", "rapport.pdf"]) == (tmp_path / "rapport.pdf",)


def test_run_app_sets_runtime_desktop_identity() -> None:
    content = (ROOT / "src" / "priveopdf" / "app" / "bootstrap.py").read_text(encoding="utf-8")

    assert "runtime_app_id = get_runtime_app_id()" in content
    assert "app.setApplicationName(runtime_app_id)" in content
    assert "app.setApplicationDisplayName(get_runtime_display_name())" in content
    assert "app.setDesktopFileName(runtime_app_id)" in content


def test_linux_bootstrap_requires_verified_document_namespace(tmp_path: Path) -> None:
    devices = tmp_path / "net-dev"
    devices.write_text(
        "Inter-| Receive | Transmit\n"
        " face |bytes packets errs drop fifo frame compressed multicast|bytes\n"
        "    lo: 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0\n",
        encoding="ascii",
    )

    assert not document_network_isolation_verified(
        network_devices_path=devices,
        environment={},
        platform_name="linux",
    )
    assert document_network_isolation_verified(
        network_devices_path=devices,
        environment={"PRIVEOPDF_DOCUMENT_SANDBOX": "1"},
        platform_name="linux",
    )
    devices.write_text(
        devices.read_text(encoding="ascii") + "  eth0: 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0\n",
        encoding="ascii",
    )
    assert not document_network_isolation_verified(
        network_devices_path=devices,
        environment={"PRIVEOPDF_DOCUMENT_SANDBOX": "1"},
        platform_name="linux",
    )


def test_public_application_window_bootstraps(tmp_path: Path) -> None:
    # Qt application styles are process-wide; do not leak them into other tests.
    subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from PySide6.QtWidgets import QApplication; "
                "from priveopdf.ui.main_window import MainWindow; "
                "app = QApplication([]); window = MainWindow(initial_files=()); "
                "window.show(); assert window.isVisible(); window.close(); app.processEvents()"
            ),
        ],
        env={
            **os.environ,
            "QT_QPA_PLATFORM": "offscreen",
            "XDG_CONFIG_HOME": str(tmp_path / "config"),
            "XDG_STATE_HOME": str(tmp_path / "state"),
        },
        check=True,
        timeout=30,
    )


def test_run_app_keeps_garbage_collection_in_the_gui_thread(tmp_path: Path) -> None:
    """A collection in a worker thread could freeze the window (#501)."""
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import gc; from PySide6.QtWidgets import QApplication; "
                "from priveopdf.app.bootstrap import run_app; "
                "QApplication.exec = lambda *_: print('automatic', gc.isenabled()) or 0; "
                "raise SystemExit(run_app(['priveopdf']))"
            ),
        ],
        env={
            **os.environ,
            "HOME": str(tmp_path),
            "PRIVEOPDF_ALLOW_UNSANDBOXED_DEV": "1",
            "QT_QPA_PLATFORM": "offscreen",
            "XDG_CONFIG_HOME": str(tmp_path / "config"),
            "XDG_DATA_HOME": str(tmp_path / "data"),
            "XDG_STATE_HOME": str(tmp_path / "state"),
        },
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    assert result.stdout.splitlines() == ["automatic False"]


@pytest.mark.parametrize("platform", ["win32", "darwin"])
def test_other_platforms_require_explicit_source_opt_in(monkeypatch, platform):
    check = document_network_isolation_verified
    assert not check(platform_name=platform, environment={})
    assert not check(platform_name=platform, environment={"PRIVEOPDF_DOCUMENT_SANDBOX": "1"})
    opt_in = {"PRIVEOPDF_ALLOW_UNSANDBOXED_DEV": "1"}
    assert check(platform_name=platform, environment=opt_in)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert not check(platform_name=platform, environment=opt_in)


@pytest.mark.parametrize("platform", ["win32", "darwin"])
def test_foreign_source_entry_refuses_before_qt_or_posix_lock(platform):
    # No third-party or site modules available, as on an unprepared native host.
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-S",
            "-B",
            "-c",
            "import sys; sys.path.insert(0,sys.argv[1]); sys.platform=sys.argv[2]; "
            "from priveopdf.app.main import main; raise SystemExit(main())",
            str(ROOT / "src"),
            platform,
        ],
        env={
            **os.environ,
            "PRIVEOPDF_ALLOW_UNSANDBOXED_DEV": "0",
            "PRIVEOPDF_DOCUMENT_SANDBOX": "1",
        },
        capture_output=True,
        check=False,
        timeout=10,
    )
    assert result.returncode == 78
    assert result.stderr.startswith(b"network_isolation_unavailable:")


@pytest.mark.parametrize("platform", ["win32", "darwin"])
def test_foreign_workers_refuse_before_parsing_or_reading_stdin(monkeypatch, platform):
    from priveopdf.workers import pdf_worker, render_worker
    from priveopdf.workers.network_isolation import worker_platform_allowed

    monkeypatch.setattr(sys, "platform", platform)
    monkeypatch.delenv("PRIVEOPDF_ALLOW_UNSANDBOXED_DEV", raising=False)
    monkeypatch.setenv("PRIVEOPDF_DOCUMENT_SANDBOX", "1")
    assert pdf_worker.main([]) == 78
    assert render_worker.main() == 78
    monkeypatch.setenv("PRIVEOPDF_ALLOW_UNSANDBOXED_DEV", "1")
    assert worker_platform_allowed()
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert pdf_worker.main([]) == 78
    assert render_worker.main() == 78
