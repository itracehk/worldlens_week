#!/usr/bin/env python3
"""本機主機身分檔（在 OUT 內、按 hostname 分槽；禁 ~/.worldlens）。

每台機器只寫 ops/host/local/<hostname>/，Dropbox 不同槽不互踩。
正本／Fleet 對照仍為 runs/HOST_CATALOG.json + ops/host/<host_id>/host-detail.json。
"""
from __future__ import annotations

import re
import shutil
import socket
from pathlib import Path

from _paths import OUT  # noqa: E402

_LEGACY_HOME = Path.home() / ".worldlens"
_SLOT_RE = re.compile(r"[^a-zA-Z0-9._-]+")


def local_hostname_slot() -> str:
    try:
        hn = socket.gethostname().split(".")[0]
    except OSError:
        hn = "unknown"
    s = _SLOT_RE.sub("_", hn).strip("._")[:64]
    return s or "unknown"


def local_host_dir(*, mkdir: bool = True) -> Path:
    d = OUT / "ops/host/local" / local_hostname_slot()
    if mkdir:
        d.mkdir(parents=True, exist_ok=True)
    return d


def _migrate_one(name: str, dest: Path) -> None:
    leg = _LEGACY_HOME / name
    if dest.is_file() or not leg.is_file():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(leg, dest)


def migrate_legacy_local_files() -> None:
    """一次性：~/.worldlens → ops/host/local/<hostname>/。"""
    d = local_host_dir()
    for name in ("host_id", "host_token", "host_nickname", "host_remote.json"):
        _migrate_one(name, d / name)


def path_host_id() -> Path:
    migrate_legacy_local_files()
    return local_host_dir() / "host_id"


def path_host_token() -> Path:
    migrate_legacy_local_files()
    return local_host_dir() / "host_token"


def path_host_nickname() -> Path:
    migrate_legacy_local_files()
    return local_host_dir() / "host_nickname"


def path_host_remote() -> Path:
    migrate_legacy_local_files()
    return local_host_dir() / "host_remote.json"