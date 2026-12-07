#!/usr/bin/env python3
"""非 TOP10 肖像庫 → `_archive/` 凍結（硬｜防誤製片）。

正本：`ops/template/WEEK/TOP10_PERSON_ALLOW.json`
作用目錄：`ops/assets/portraits/<slug>/` → `ops/assets/portraits/_archive/<slug>/`
**不加 portrait_gate 閘**（唯一上載閘＝靜默發佈驗內容非空／`--upload-ready`）

  OUT_ROOT="$(pwd -L)" python3 ops/system/portrait_top10_archive.py
  OUT_ROOT="$(pwd -L)" python3 ops/system/portrait_top10_archive.py --apply
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import socket
import sys
import time
from pathlib import Path

OPS = Path(__file__).resolve().parents[1]
OUT = OPS.parent
PORTRAITS = OUT / "resources"
ARCHIVE = OUT / "resources" / "portraits" / "_archive"
TOP10 = OUT / "ops/template/WEEK/TOP10_PERSON_ALLOW.json"
MANIFEST = ARCHIVE / "MANIFEST.jsonl"


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _top10() -> frozenset[str]:
    data = json.loads(TOP10.read_text(encoding="utf-8"))
    slugs = data.get("library_slugs") or []
    return frozenset(str(s).strip() for s in slugs if str(s).strip())


def _emit(moved: list[str], *, dry: bool) -> None:
    try:
        sys.path.insert(0, str(OPS / "system"))
        from catalog_report_emit import emit as report_emit  # noqa: WPS433

        report_emit(
            host=socket.gethostname().split(".")[0],
            action="portrait_top10_archive",
            slug=None,
            note=f"{'dry' if dry else 'apply'}｜moved={len(moved)}",
            payload={"slugs": moved, "dry_run": dry, "top10": sorted(_top10())},
            refresh=False,
        )
    except Exception:
        pass


def main() -> int:
    ap = argparse.ArgumentParser(description="TOP10 外肖像凍結至 _archive")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    dry = not args.apply

    allow = _top10()
    if not allow:
        raise SystemExit("TOP10_PERSON_ALLOW.json 空")

    sys.path.insert(0, str(OUT / "ops/template/WEEK"))
    from resource_meta_parse import meta_field  # noqa: WPS433

    to_move: list[tuple[str, str]] = []
    for p in sorted(PORTRAITS.iterdir()):
        if not p.is_dir() or p.name.startswith("_") or p.name == "portraits":
            continue
        from resources_scan import normalize_lib_id  # noqa: WPS433

        if not normalize_lib_id(p.name):
            continue
        meta = p / "META.md"
        if not meta.is_file():
            continue
        text = meta.read_text(encoding="utf-8", errors="replace")
        if (meta_field(text, "kind") or "").lower() != "portrait":
            continue
        slug = (meta_field(text, "library_slug") or meta_field(text, "related_slug") or "").strip()
        if not slug or slug in allow:
            continue
        to_move.append((p.name, slug))

    moved: list[str] = []
    for lib_id, slug in to_move:
        src = PORTRAITS / lib_id
        dest = ARCHIVE / lib_id
        if dry:
            print(f"dry mv {src.relative_to(OUT)} → {dest.relative_to(OUT)}")
            continue
        ARCHIVE.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            print(f"SKIP exists {dest.relative_to(OUT)}", flush=True)
            continue
        shutil.move(str(src), str(dest))
        moved.append(slug)
        print(f"archive {slug}", flush=True)
        with MANIFEST.open("a", encoding="utf-8") as f:
            f.write(
                json.dumps(
                    {
                        "schema": "worldlens.portrait_archive/v1",
                        "at": _now(),
                        "slug": slug,
                        "reason": "not_top10_freeze",
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )

    if not dry:
        _emit(moved, dry=False)
    elif to_move:
        _emit(to_move, dry=True)

    print(f"top10={len(allow)} to_archive={len(to_move)} moved={len(moved)} dry={dry}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())