#!/usr/bin/env python3
"""FLASH 宿主路徑／庫名 → WEEK（2026-12-01）。

  OUT_ROOT="$(pwd -L)" python3 ops/system/product_rehome_week.py --dry-run
  OUT_ROOT="$(pwd -L)" python3 ops/system/product_rehome_week.py --apply
"""
from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path

OUT = Path(__file__).resolve().parents[2]
TEXT_SUFFIX = {".py", ".sh", ".md", ".json", ".jsonl", ".html", ".mdc", ".txt", ".conf"}
SKIP_DIR = frozenset(
    {
        "backup",
        "node_modules",
        ".git",
        "flash_system_migration",
        "exports",
    }
)

REPLACES: list[tuple[str, str]] = [
    ("ops/template/WEEK", "ops/template/WEEK"),
    ("template/WEEK/", "template/WEEK/"),
    ("goods/week/", "goods/week/"),
    ("goods/week", "goods/week"),
    ("trash/week/", "trash/week/"),
    ("trash/week", "trash/week"),
    ("products/week/", "products/week/"),
    ("WEEK_CATALOG.json", "WEEK_CATALOG.json"),
    ("WEEK_CATALOG_TOMBSTONES", "WEEK_CATALOG_TOMBSTONES"),
    ("WEEK_UPLOAD_ID_INDEX", "WEEK_UPLOAD_ID_INDEX"),
    ("WEEK_CATALOG_RECORD", "WEEK_CATALOG_RECORD"),
    ("WEEK_RUN_SLUG", "WEEK_RUN_SLUG"),
    ("WEEK_PUBLISH_", "WEEK_PUBLISH_"),
    ("WEEK_GOODS_", "WEEK_GOODS_"),
    ("WEEK_CATALOG", "WEEK_CATALOG"),
    ("product:week", "product:week"),
    ('"db:week"', '"db:week"'),
    ('product_uid": "week"', 'product_uid": "week"'),
    ('product_code": "week"', 'product_code": "week"'),
    ('entity": "product:week"', 'entity": "product:week"'),
    ("db/week/", "db/week/"),
    ("backup/product/week/", "backup/product/week/"),
]

SCAN_ROOTS = ("ops", "runs", "docs", ".cursor", "reports", "rules", "chatlogs", "thinkings")


def _move_fs(*, dry: bool) -> None:
    flash_tpl = OUT / "ops" / "template" / "FLASH"
    week_tpl = OUT / "ops" / "template" / "WEEK"
    if flash_tpl.is_dir() and not week_tpl.exists():
        print(f"{'dry' if dry else 'mv'} {flash_tpl.name} → WEEK")
        if not dry:
            flash_tpl.rename(week_tpl)
    elif week_tpl.is_dir():
        pass
    else:
        raise SystemExit("缺 ops/template/WEEK 或 WEEK")

    cat_old = week_tpl / "WEEK_CATALOG.json"
    cat_new = week_tpl / "WEEK_CATALOG.json"
    if cat_old.is_file() and not cat_new.is_file():
        print(f"{'dry' if dry else 'mv'} WEEK_CATALOG.json → WEEK_CATALOG.json")
        if not dry:
            cat_old.rename(cat_new)

    idx_old = week_tpl / "WEEK_UPLOAD_ID_INDEX.txt"
    idx_new = week_tpl / "WEEK_UPLOAD_ID_INDEX.txt"
    if idx_old.is_file() and not idx_new.is_file():
        print(f"{'dry' if dry else 'mv'} WEEK_UPLOAD_ID_INDEX → WEEK_UPLOAD_ID_INDEX")
        if not dry:
            idx_old.rename(idx_new)

    for pair in (
        (OUT / "goods" / "flash", OUT / "goods" / "week"),
        (OUT / "trash" / "flash", OUT / "trash" / "week"),
    ):
        src, dst = pair
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            if not dst.exists():
                print(f"{'dry' if dry else 'mv'} {src.relative_to(OUT)} → {dst.relative_to(OUT)}")
                if not dry:
                    src.rename(dst)
            elif not any(src.iterdir()):
                print(f"{'dry' if dry else 'rmdir'} empty {src.relative_to(OUT)}")
                if not dry:
                    src.rmdir()

    ts_old = OUT / "runs" / "WEEK_CATALOG_TOMBSTONES.jsonl"
    ts_new = OUT / "runs" / "WEEK_CATALOG_TOMBSTONES.jsonl"
    if ts_old.is_file() and not ts_new.is_file():
        print(f"{'dry' if dry else 'mv'} tombstones → WEEK")
        if not dry:
            ts_old.rename(ts_new)

    infra = OUT / "backup" / "INFRA_SET.json"
    if infra.is_file():
        raw = infra.read_text(encoding="utf-8")
        new = raw
        for a, b in REPLACES:
            new = new.replace(a, b)
        if new != raw:
            print(f"{'dry' if dry else 'patch'} backup/INFRA_SET.json")
            if not dry:
                infra.write_text(new, encoding="utf-8")


def _iter_files() -> list[Path]:
    out: list[Path] = []
    for root_name in SCAN_ROOTS:
        root = OUT / root_name
        if not root.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIR]
            for fn in filenames:
                p = Path(dirpath) / fn
                if p.suffix in TEXT_SUFFIX or fn.endswith(".mdc"):
                    out.append(p)
    return out


def _patch_text(*, dry: bool) -> int:
    n = 0
    for p in _iter_files():
        try:
            raw = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        new = raw
        for a, b in REPLACES:
            new = new.replace(a, b)
        if new == raw:
            continue
        print(f"{'dry' if dry else 'write'} {p.relative_to(OUT)}")
        if not dry:
            p.write_text(new, encoding="utf-8")
        n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dry = not args.apply
    _move_fs(dry=dry)
    n = _patch_text(dry=dry)
    print(f"patched_files={n} dry={dry}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())