#!/usr/bin/env python3
"""集體搬 episode：runs/<slug> → flash/｜week/｜trash/*/；回寫 FLASH／WEEK 庫 URI。

  python3 ops/system/product_run_migrate.py --dry-run
  python3 ops/system/product_run_migrate.py --apply
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

OPS = Path(__file__).resolve().parents[1]
OUT = OPS.parent
sys.path.insert(0, str(OPS))

from product_run_paths import (  # noqa: E402
    is_trash,
    patch_item_uris,
    product_key,
    trash_relpath,
    active_relpath,
)

FLASH_DB = OUT / "ops/template/WEEK/WEEK_CATALOG.json"
WEEK_DB = OUT / "ops/template/WEEK/WEEK_CATALOG.json"
RUNS = OUT / "runs"
SKIP_RUNS = {
    "event_log",
    "trash",
    "download_from_youtube_studio",
    "_save",
}


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _find_src(slug: str) -> Path | None:
    for rel in (
        f"goods/week/{slug}",
        f"goods/week/{slug}",
        f"products/week/{slug}",
        f"products/week/{slug}",
        f"trash/week/{slug}",
        f"trash/week/{slug}",
        f"flash/{slug}",
        f"week/{slug}",
        f"runs/{slug}",
        f"runs/trash/{slug}",
    ):
        p = OUT / rel
        if p.is_dir():
            return p
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="實際搬移＋寫庫（預設只列印）")
    args = ap.parse_args()
    dry = not args.apply
    flash = json.loads(FLASH_DB.read_text(encoding="utf-8"))
    week = json.loads(WEEK_DB.read_text(encoding="utf-8"))
    flash_items = flash.get("items") or {}
    week_items = week.get("items") or {}

    slugs: set[str] = set()
    if RUNS.is_dir():
        for p in RUNS.iterdir():
            if not p.is_dir() or p.name in SKIP_RUNS or p.name.startswith("."):
                continue
            slugs.add(p.name)
    slugs.update(flash_items.keys())
    slugs.update(week_items.keys())

    moved = 0
    for slug in sorted(slugs):
        src = _find_src(slug)
        if src is None:
            continue
        item = week_items.get(slug) if product_key(slug) == "week" else flash_items.get(slug)
        if not isinstance(item, dict):
            item = None
        dest_rel = trash_relpath(slug) if is_trash(slug, item) else active_relpath(slug)
        dest = OUT / dest_rel
        if src.resolve() == dest.resolve():
            if isinstance(item, dict):
                patch_item_uris(item, slug, dest_rel)
            continue
        if dest.exists():
            print(f"SKIP exists {dest_rel} (src={src.relative_to(OUT)})")
            continue
        print(f"{'mv' if not dry else 'dry'} {src.relative_to(OUT)} → {dest_rel}")
        if not dry:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dest))
            moved += 1
        if isinstance(item, dict):
            patch_item_uris(item, slug, dest_rel)
            note = item.get("notes") or ""
            tag = f"run→{dest_rel.split('/', 1)[0]} {_now()}"
            if tag not in note:
                item["notes"] = (note.rstrip("｜") + "｜" + tag).strip("｜")

    flash["updated_at"] = _now()
    week["updated_at"] = _now()
    if not dry:
        FLASH_DB.write_text(
            json.dumps(flash, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        WEEK_DB.write_text(json.dumps(week, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done moved={moved} dry={dry}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())