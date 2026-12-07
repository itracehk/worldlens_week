#!/usr/bin/env python3
"""補寫庫內單集頻道欄（channel_key｜channel_id＝UC）。

同一 DB（flash／week）缺欄時，依 resolve 或產品預設填入；已 upload 未標者＝大亨 B（歷史片）。

用法（OUT 根）：
  python3 ops/system/channel_catalog_stamp.py --dry-run
  python3 ops/system/channel_catalog_stamp.py --apply
  python3 ops/system/channel_catalog_stamp.py --apply --week
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from _paths import OPS, OUT  # noqa: E402

FLASH_DB = OPS / "template" / "FLASH" / "WEEK_CATALOG.json"
WEEK_DB = OPS / "template" / "WEEK" / "WEEK_CATALOG.json"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _needs_stamp(item: dict[str, Any]) -> bool:
    if item.get("channel_id") and item.get("channel_key"):
        return False
    return True


def _stamp_flash_item(slug: str, item: dict[str, Any]) -> bool:
    from channel_registry import (  # noqa: WPS433
        get_channel,
        product_default_channel_id,
        resolve_for_flash_run,
        stamp_item_channel_fields,
    )

    if not _needs_stamp(item):
        return False
    vid = (item.get("youtube") or {}).get("video_id")
    if isinstance(vid, str) and vid.strip() and vid.strip() not in ("—", "-", "null"):
        try:
            rec = resolve_for_flash_run(slug)
        except SystemExit:
            key = product_default_channel_id("flash")
            rec = get_channel(key)
    else:
        rec = resolve_for_flash_run(slug)
    stamp_item_channel_fields(item, rec=rec)
    return True


def _stamp_week_item(slug: str, item: dict[str, Any]) -> bool:
    from channel_registry import resolve_for_week_slug, stamp_item_channel_fields  # noqa: WPS433

    if not _needs_stamp(item):
        return False
    rec = resolve_for_week_slug(slug)
    stamp_item_channel_fields(item, rec=rec)
    return True


def _run_flash(*, apply: bool) -> tuple[int, int]:
    if not FLASH_DB.is_file():
        raise SystemExit("缺 WEEK_CATALOG")
    data = json.loads(FLASH_DB.read_text(encoding="utf-8"))
    items = data.get("items") if isinstance(data.get("items"), dict) else {}
    touched = 0
    for slug, raw in items.items():
        if not isinstance(raw, dict):
            continue
        item = dict(raw)
        if _stamp_flash_item(slug, item):
            touched += 1
            print(f"  flash {slug} → key={item.get('channel_key')} id={item.get('channel_id')}")
            if apply:
                items[slug] = item
    if apply and touched:
        data["items"] = items
        data["updated_at"] = _now()
        FLASH_DB.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return len(items), touched


def _run_week(*, apply: bool) -> tuple[int, int]:
    if not WEEK_DB.is_file():
        return 0, 0
    data = json.loads(WEEK_DB.read_text(encoding="utf-8"))
    items = data.get("items") if isinstance(data.get("items"), dict) else {}
    touched = 0
    for slug, raw in items.items():
        if not isinstance(raw, dict):
            continue
        item = dict(raw)
        if _stamp_week_item(slug, item):
            touched += 1
            print(f"  week {slug} → key={item.get('channel_key')} id={item.get('channel_id')}")
            if apply:
                items[slug] = item
    if apply and touched:
        data["items"] = items
        data["updated_at"] = _now()
        WEEK_DB.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return len(items), touched


def main() -> int:
    ap = argparse.ArgumentParser(description="補寫單集 channel_key / channel_id（UC）")
    ap.add_argument("--dry-run", action="store_true", help="只列將改（預設）")
    ap.add_argument("--apply", action="store_true", help="寫回庫")
    ap.add_argument("--week", action="store_true", help="含匯報庫")
    args = ap.parse_args()
    apply = bool(args.apply)
    if not apply:
        print("[stamp] dry-run（要寫回加 --apply）", flush=True)
    n, t = _run_flash(apply=apply)
    print(f"[stamp] flash items={n} touched={t}", flush=True)
    if args.week:
        wn, wt = _run_week(apply=apply)
        print(f"[stamp] week items={wn} touched={wt}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())