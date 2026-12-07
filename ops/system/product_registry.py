#!/usr/bin/env python3
"""產品 UID 正本（WEEK_CATALOG.product_codes.items[]）。

`uid`＝穩定鍵（改名只改 `code` 人眼名）；工人／DB 用 uid。
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from _paths import OPS, OUT  # noqa: E402

CATALOG = OPS / "template" / "FLASH" / "WEEK_CATALOG.json"
UID_RE = re.compile(r"^[a-z][a-z0-9_]{0,31}$")


@lru_cache(maxsize=1)
def _items() -> list[dict[str, Any]]:
    if not CATALOG.is_file():
        return []
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    pc = data.get("product_codes")
    if not isinstance(pc, dict):
        return []
    items = pc.get("items")
    if not isinstance(items, list):
        return []
    return [x for x in items if isinstance(x, dict)]


def _item_uid(item: dict[str, Any]) -> str:
    uid = str(item.get("uid") or item.get("prefix") or "").strip().lower()
    if uid and UID_RE.match(uid):
        return uid
    code = str(item.get("code") or "").strip()
    if code:
        return re.sub(r"[^\w]+", "_", code).lower()[:32] or "unknown"
    return "unknown"


@lru_cache(maxsize=64)
def resolve_product_uid(ref: str) -> str:
    """人眼名／舊 code／uid → 穩定 product_uid。"""
    r = (ref or "").strip()
    if not r:
        raise SystemExit("缺 product（須 product_uid，例 flash｜week）")
    if UID_RE.match(r.lower()):
        low = r.lower()
        for item in _items():
            if _item_uid(item) == low:
                return low
        return low
    for item in _items():
        if str(item.get("code") or "").strip() == r:
            return _item_uid(item)
    # 匯報＝現名；週報＝舊顯示名相容
    legacy = {"快訊": "flash", "匯報": "week", "週報": "week", "外攜短卡": "portable"}
    if r in legacy:
        return legacy[r]
    raise SystemExit(f"未知產品 ref={r!r}｜見 WEEK_CATALOG.product_codes")


def product_label(uid: str) -> str:
    u = resolve_product_uid(uid)
    for item in _items():
        if _item_uid(item) == u:
            return str(item.get("code") or u)
    return u


def upload_config_product_keys(uid: str) -> list[str]:
    """CHANNEL upload_config 查詢鍵（uid 優先，相容舊中文 key）。"""
    u = resolve_product_uid(uid)
    keys = [u, product_label(u)]
    out: list[str] = []
    for k in keys:
        if k and k not in out:
            out.append(k)
    return out