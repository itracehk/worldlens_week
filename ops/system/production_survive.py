#!/usr/bin/env python3
"""製片生存：工序不得被缺失的 JSON DB 卡住（硬｜2026-11-30）。

預設＝**軟 DB**（缺檔、寫失敗只 WARN）。要恢復舊「缺庫即 exit 2」＝`WORLDLENS_DB_STRICT=1`。
工人預設只碰 goods、不寫庫＝`ops/template/WEEK/worker_standalone.py`（`WORLDLENS_WORKER_SYNC_SYSTEM=1` 才同步庫）。
正本敘述：`docs/PRODUCT_SHEET.md`（部件正本＝goods；庫＝可選紀錄）。
"""
from __future__ import annotations

import os
from pathlib import Path

from _paths import OPS  # noqa: E402


def db_strict() -> bool:
    """缺庫即拒跑（相容舊線／對帳）。"""
    v = os.environ.get("WORLDLENS_DB_STRICT", "0").strip().lower()
    return v in ("1", "true", "yes", "on")


def db_optional() -> bool:
    """缺庫仍可製片／可嘗試發佈（憑 goods ＋口令＋secrets）。"""
    return not db_strict()


def channel_keys_on_disk() -> frozenset[str]:
    root = OPS / "secrets" / "channels"
    if not root.is_dir():
        return frozenset()
    return frozenset(
        p.name
        for p in root.iterdir()
        if p.is_dir() and not p.name.startswith(".")
    )


def secrets_dir_for_key(channel_key: str) -> Path | None:
    key = (channel_key or "").strip()
    if not key:
        return None
    primary = OPS / "secrets" / "channels" / key
    if primary.is_dir():
        return primary
    named = OPS / "secrets" / key
    if named.is_dir():
        return named
    slot = key.upper()
    if slot in ("A", "B"):
        leg = OPS / "secrets" / slot
        if leg.is_dir():
            return leg
    return None