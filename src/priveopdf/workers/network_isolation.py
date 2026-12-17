"""Linux namespace verification without importing Qt or a document engine."""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping
from pathlib import Path

_PROC_NET_DEV = Path("/proc/net/dev")


def document_namespace_verified(network_devices_path: Path | None = None) -> bool:
    if os.environ.get("PRIVEOPDF_DOCUMENT_SANDBOX") != "1":
        return False
    if not sys.platform.startswith("linux"):
        return False
    try:
        lines = (network_devices_path or _PROC_NET_DEV).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return False
    interfaces: set[str] = set()
    for line in lines[2:]:
        if not line.strip():
            continue
        name, separator, _statistics = line.partition(":")
        interface = name.strip()
        if not separator or not interface:
            return False
        interfaces.add(interface)
    return bool(interfaces) and interfaces <= {"lo"}


def unsandboxed_development_allowed(environment: Mapping[str, str] | None = None) -> bool:
    """Only an explicit choice in a source process can enable this exception (F03)."""
    values = os.environ if environment is None else environment
    return (
        not getattr(sys, "frozen", False) and values.get("PRIVEOPDF_ALLOW_UNSANDBOXED_DEV") == "1"
    )


def worker_platform_allowed() -> bool:
    """CA6. Linux still needs the namespace checks in its launcher and supervisor."""
    return sys.platform.startswith("linux") or unsandboxed_development_allowed()
