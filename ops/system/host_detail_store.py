#!/usr/bin/env python3
"""各機詳細資料正本 ops/host/<host_id>/host-detail.json（HOST_CATALOG 只留 status）。"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from _paths import OUT  # noqa: E402

DETAIL_NAME = "host-detail.json"
DETAIL_SCHEMA = "worldlens.host_detail.v1"
HOST_ID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
    re.I,
)
CATALOG_ONLY = frozenset({"host_id", "status"})
FAT_INDICATORS = frozenset(
    {
        "nickname",
        "hostname",
        "token_hash",
        "last_seen_at",
        "crontab_ok",
        "timers_n",
    }
)


def _parse_ts(raw: str) -> datetime | None:
    s = (raw or "").strip()
    if not s:
        return None
    try:
        if s.endswith("Z"):
            return datetime.fromisoformat(s.replace("Z", "+00:00"))
        return datetime.fromisoformat(s)
    except ValueError:
        return None


def host_detail_path(host_id: str) -> Path:
    hid = (host_id or "").strip()
    if not HOST_ID_RE.match(hid):
        raise ValueError(f"host_id 須為 UUID（得 {host_id!r}）")
    return OUT / "ops" / "host" / hid / DETAIL_NAME


def load_host_detail(host_id: str) -> dict[str, Any] | None:
    p = host_detail_path(host_id)
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def save_host_detail(host_id: str, payload: dict[str, Any]) -> Path:
    p = host_detail_path(host_id)
    p.parent.mkdir(parents=True, exist_ok=True)
    body = {
        "schema": DETAIL_SCHEMA,
        "host_id": host_id,
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        **{k: v for k, v in payload.items() if k not in ("schema", "host_id")},
    }
    text = json.dumps(body, ensure_ascii=False, indent=2) + "\n"
    tmp = p.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(p)
    return p


def compute_status(detail: dict[str, Any] | None, *, stale_min: int = 90) -> str:
    if not detail:
        return "unknown"
    ts = str(detail.get("last_seen_at") or "")
    t0 = _parse_ts(ts)
    if not t0:
        return "unknown"
    now = datetime.now(timezone.utc)
    if t0.tzinfo is None:
        t0 = t0.replace(tzinfo=timezone.utc)
    age_m = int((now - t0).total_seconds() // 60)
    if age_m <= stale_min:
        return "online"
    return "offline"


def is_fat_catalog_entry(rec: dict[str, Any]) -> bool:
    return any(k in rec for k in FAT_INDICATORS)


def slim_catalog_entry(host_id: str, detail: dict[str, Any], *, stale_min: int) -> dict[str, Any]:
    return {
        "host_id": host_id,
        "status": compute_status(detail, stale_min=stale_min),
    }


def catalog_to_detail(host_id: str, rec: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in rec.items() if k not in CATALOG_ONLY and k != "host_id"}


def _overlay_flash_soft_flags(host_id: str, rec: dict[str, Any]) -> None:
    """各機 write.on／publish.on（Dropbox 同步）覆寫庫內 flash_* 快照。"""
    hid = (host_id or "").strip()
    if not hid or not HOST_ID_RE.match(hid):
        return
    hdir = OUT / "ops" / "host" / hid

    def _pair(on_name: str, off_name: str) -> dict[str, str] | None:
        on_p, off_p = hdir / on_name, hdir / off_name
        on_rel = f"ops/host/{hid}/{on_name}"
        off_rel = f"ops/host/{hid}/{off_name}"
        if off_p.is_file():
            return {"state": "停", "basis": off_rel}
        if on_p.is_file():
            return {"state": "開", "basis": on_rel}
        return None

    fw = rec.get("flash_write") if isinstance(rec.get("flash_write"), dict) else {}
    fp = rec.get("flash_publish") if isinstance(rec.get("flash_publish"), dict) else {}
    w = _pair("write.on", "write.off")
    if w:
        rec["flash_write"] = {**fw, **w}
    p = _pair("publish.on", "publish.off")
    if p:
        rec["flash_publish"] = {**fp, **p}


def merge_host_record(
    catalog: dict[str, Any] | None,
    detail: dict[str, Any] | None,
    *,
    host_id: str,
    stale_min: int = 90,
) -> dict[str, Any]:
    """產線／遠端用：catalog 狀態 + detail 欄位。"""
    out: dict[str, Any] = {"host_id": host_id}
    if detail:
        out.update({k: v for k, v in detail.items() if k not in ("schema",)})
    if catalog:
        out["status"] = catalog.get("status") or compute_status(detail, stale_min=stale_min)
    else:
        out["status"] = compute_status(detail, stale_min=stale_min)
    if detail and "last_seen_at" in detail:
        t0 = _parse_ts(str(detail["last_seen_at"]))
        if t0:
            now = datetime.now(timezone.utc)
            if t0.tzinfo is None:
                t0 = t0.replace(tzinfo=timezone.utc)
            out["age_min"] = int((now - t0).total_seconds() // 60)
    out["alive"] = out.get("status") == "online"
    out["stale"] = not out["alive"]
    _overlay_flash_soft_flags(host_id, out)
    return out