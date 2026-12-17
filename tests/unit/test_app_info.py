from __future__ import annotations

from importlib import metadata
from pathlib import Path

import pytest

from priveopdf.app import app_info


def test_app_version_uses_package_metadata_first(monkeypatch, tmp_path: Path) -> None:  # noqa: ANN001
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[project]\nversion = "9.9.9"\n', encoding="utf-8")
    monkeypatch.setattr(app_info, "PYPROJECT_PATH", pyproject)
    monkeypatch.setattr(app_info.metadata, "version", lambda distribution: "1.2.3")

    assert app_info.get_app_version() == "1.2.3"


def test_app_version_falls_back_to_pyproject_in_dev(monkeypatch, tmp_path: Path) -> None:  # noqa: ANN001
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[project]\nversion = "2.0.0"\n', encoding="utf-8")
    monkeypatch.setattr(app_info, "PYPROJECT_PATH", pyproject)

    def raise_not_found(distribution: str) -> str:
        raise metadata.PackageNotFoundError(distribution)

    monkeypatch.setattr(app_info.metadata, "version", raise_not_found)

    assert app_info.get_app_version() == "2.0.0"


def test_runtime_identity_distinguishes_public_dev_and_beta(monkeypatch, tmp_path: Path) -> None:  # noqa: ANN001
    marker = tmp_path / "owner-decisions.md"
    monkeypatch.setattr(app_info, "DEV_RUNTIME_MARKER", marker)
    monkeypatch.delenv(app_info.DEV_RUNTIME_ENV, raising=False)
    monkeypatch.delenv(app_info.BETA_RUNTIME_ENV, raising=False)
    assert app_info.is_dev_runtime() is False
    assert app_info.is_beta_runtime() is False
    assert app_info.get_runtime_app_id() == app_info.APP_ID
    assert app_info.get_runtime_display_name() == app_info.APP_DISPLAY_NAME

    monkeypatch.setenv(app_info.DEV_RUNTIME_ENV, "1")
    assert app_info.is_dev_runtime() is False
    assert app_info.get_runtime_display_name() == app_info.APP_DISPLAY_NAME

    marker.write_text("private canonical marker\n", encoding="utf-8")
    assert app_info.is_dev_runtime() is True
    assert app_info.get_runtime_app_id() == app_info.DEV_APP_ID
    assert app_info.get_runtime_display_name() == app_info.DEV_APP_DISPLAY_NAME

    monkeypatch.setattr(app_info, "get_app_version", lambda: "1.0.0")
    assert app_info.get_app_channel() == "stable"
    for locale in ("fr", "en", "es"):
        assert app_info.get_display_version(locale) == "v1.0.0 DEV"

    monkeypatch.setenv(app_info.BETA_RUNTIME_ENV, "1")
    assert app_info.get_display_version("fr") == "v1.0.0 beta"
    assert app_info.is_beta_runtime() is True
    assert app_info.is_dev_runtime() is False
    assert app_info.get_runtime_app_id() == app_info.BETA_APP_ID
    assert app_info.get_runtime_display_name() == app_info.BETA_APP_DISPLAY_NAME


def test_display_version_keeps_installed_version_separate(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.delenv(app_info.DEV_RUNTIME_ENV, raising=False)
    monkeypatch.setattr(app_info, "get_app_version", lambda: "0.1.0b1")

    assert app_info.get_display_version("en") == "v0.1.0b1 beta"


@pytest.mark.parametrize(
    ("version", "channel"),
    [
        ("0.1.0", "stable"),
        ("1.0.0", "stable"),
        ("1.0.0.post1", "stable"),
        ("1.0.0b1", "beta"),
        ("1.0.0rc1", "beta"),
        ("1.0.0a1", "alpha"),
        ("1.0.0.dev1", "alpha"),
        ("unknown", "beta"),
    ],
)
def test_release_channel_and_label_follow_installed_version(
    monkeypatch, version: str, channel: str
) -> None:  # noqa: ANN001
    monkeypatch.delenv(app_info.BETA_RUNTIME_ENV, raising=False)
    monkeypatch.delenv(app_info.DEV_RUNTIME_ENV, raising=False)
    monkeypatch.setattr(app_info.metadata, "version", lambda _distribution: version)

    assert app_info.get_app_channel() == channel
    for locale in ("fr", "en"):
        assert app_info.get_display_version(locale) == f"v{version} {channel}"


def test_local_beta_keeps_its_channel_with_final_source_version(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setenv(app_info.BETA_RUNTIME_ENV, "1")
    monkeypatch.setattr(app_info.metadata, "version", lambda _distribution: "1.0.0")

    assert app_info.get_app_channel() == "beta"
