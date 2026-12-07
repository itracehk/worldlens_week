#!/usr/bin/env python3
"""清除 Studio 已下架快訊之本機成品樹。

判定＝與 O25「下架」同：`flash_lifecycle_print._is_dead`。
刪：`goods/week/<slug>`、`trash/week/<slug>` 及 `product_run_paths` 相容舊徑。
預設（硬｜產品 ID 史禁抹）：庫留 `items` 鍵＋寫 `local_tree_purged_at`。
例外自庫刪列：須 **同人本輪** `WEEK_CATALOG_ALLOW_DROP=1` **且** `--drop-catalog --apply`
（墓碑→`runs/WEEK_CATALOG_TOMBSTONES.jsonl`；`WEEK_UPLOAD_ID_INDEX`／`event_log` 仍禁抹）。

  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_offline_purge.py --apply
  WEEK_CATALOG_ALLOW_DROP=1 OUT_ROOT="$(pwd -L)" python3 .../flash_offline_purge.py --apply --drop-catalog
  # 系統 clone 後｜刪全部本機成品＋清庫 items（須 drop）：
  WEEK_CATALOG_ALLOW_DROP=1 OUT_ROOT="$(pwd -L)" python3 .../flash_offline_purge.py --clone-local --apply --drop-catalog
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import sys
import time
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
OPS = PKG.parents[1]
OUT = PKG.parents[2]
TOMBSTONES = OUT / "runs" / "WEEK_CATALOG_TOMBSTONES.jsonl"
DROP_CATALOG_ENV = "WEEK_CATALOG_ALLOW_DROP"
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OPS))

from flash_lifecycle_print import _is_dead  # noqa: E402
from flash_manifest import effective_youtube, load_catalog, patch_item, save_catalog  # noqa: E402
from product_run_paths import active_relpath, product_key, trash_relpath  # noqa: E402


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _run_paths(slug: str) -> list[Path]:
    rels = [
        active_relpath(slug),
        trash_relpath(slug),
        f"products/week/{slug}",
        f"flash/{slug}",
        f"runs/{slug}",
    ]
    out: list[Path] = []
    for rel in rels:
        p = OUT / rel
        if p.is_dir():
            out.append(p)
    return out


def _tombstone_row(slug: str, it: dict[str, Any]) -> dict[str, Any]:
    yt = effective_youtube(it)
    hist = it.get("upload_history") or []
    vids = [
        str(r.get("video_id") or "").strip()
        for r in hist
        if isinstance(r, dict) and r.get("video_id")
    ]
    if not vids and (yt.get("video_id") or "").strip():
        vids = [str(yt.get("video_id")).strip()]
    return {
        "schema": "worldlens.flash_catalog_tombstone/v1",
        "at": _now(),
        "slug": slug,
        "title": str(yt.get("title") or it.get("title") or "")[:300],
        "video_ids": vids,
        "stage": it.get("stage"),
        "youtube": {
            k: yt.get(k)
            for k in ("video_id", "privacy", "upload_status", "watch_uri")
            if yt.get(k)
        },
        "upload_history_len": len(hist) if isinstance(hist, list) else 0,
        "local_tree_purged_at": it.get("local_tree_purged_at"),
        "notes": (it.get("notes") or "")[:500],
    }


def _append_tombstones(rows: list[dict[str, Any]], *, dry: bool) -> None:
    if dry or not rows:
        return
    TOMBSTONES.parent.mkdir(parents=True, exist_ok=True)
    with TOMBSTONES.open("a", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def _emit(note: str, slugs: list[str], *, dry: bool, drop_catalog: bool) -> None:
    try:
        from catalog_report_emit import emit as report_emit  # noqa: WPS433
    except Exception:
        return
    report_emit(
        host=socket.gethostname().split(".")[0],
        action="flash_offline_purge",
        slug=None,
        note=f"{'dry' if dry else 'apply'}｜n={len(slugs)}｜{note[:200]}",
        payload={
            "slugs": slugs[:80],
            "count": len(slugs),
            "dry_run": dry,
            "drop_catalog": drop_catalog,
        },
        refresh=False,
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="清除下架快訊本機樹（可選自庫刪列）")
    ap.add_argument("--apply", action="store_true", help="實際刪除（預設 dry-run）")
    ap.add_argument(
        "--drop-catalog",
        action="store_true",
        help="禁抹例外：須 WEEK_CATALOG_ALLOW_DROP=1 且 --apply",
    )
    ap.add_argument(
        "--clone-local",
        action="store_true",
        help="移植 clone 後：全部 flash 本機成品樹＋庫 items；須 --drop-catalog --apply",
    )
    args = ap.parse_args()
    dry = not args.apply
    drop_catalog = bool(args.drop_catalog)
    clone_local = bool(args.clone_local)
    if clone_local and not drop_catalog:
        raise SystemExit("拒絕 --clone-local：須同輪 --drop-catalog --apply")
    if drop_catalog and dry:
        print("WARN: --drop-catalog 需搭配 --apply", flush=True)
    if drop_catalog and os.environ.get(DROP_CATALOG_ENV, "").strip() != "1":
        raise SystemExit(
            f"拒絕 --drop-catalog（產品 ID 史禁抹｜常態）："
            f"本輪請設 {DROP_CATALOG_ENV}=1 後再跑"
        )

    data = load_catalog()
    items: dict[str, Any] = data.get("items") or {}
    queue = list(data.get("queue") or [])

    targets: list[str] = []
    catalog_slugs: set[str] = set()
    for slug, it in items.items():
        if product_key(slug) != "week" or not isinstance(it, dict):
            continue
        catalog_slugs.add(slug)
        if clone_local:
            targets.append(slug)
            continue
        if not _is_dead(it):
            continue
        if not drop_catalog and (it.get("local_tree_purged_at") or "").strip():
            continue
        targets.append(slug)

    if clone_local:
        goods_flash = OUT / "goods" / "flash"
        if goods_flash.is_dir():
            for p in goods_flash.iterdir():
                if p.is_dir() and not p.name.startswith("."):
                    catalog_slugs.add(p.name)
        targets = sorted(catalog_slugs)

    removed_dirs = 0
    tomb_rows: list[dict[str, Any]] = []
    dropped = 0
    for slug in sorted(targets):
        paths = _run_paths(slug)
        if not paths and not drop_catalog:
            print(f"skip {slug}（無本機目錄）")
        for p in paths:
            print(f"{'rm' if not dry else 'dry'} {p.relative_to(OUT)}")
            if dry:
                continue
            shutil.rmtree(p, ignore_errors=True)
            removed_dirs += 1
        if dry:
            if drop_catalog and slug in items:
                print(f"dry drop-catalog {slug}")
            continue
        it = items.get(slug)
        if drop_catalog and isinstance(it, dict):
            tomb_rows.append(_tombstone_row(slug, it))
            items.pop(slug, None)
            dropped += 1
            print(f"drop-catalog {slug}")
        elif drop_catalog and slug not in items:
            print(f"drop-catalog-skip {slug}（庫無列）")
        elif isinstance(it, dict):
            note = (it.get("notes") or "").rstrip("｜")
            tag = f"local_tree_purged {_now()}"
            patch_item(
                slug,
                notes=(note + "｜" + tag).strip("｜") if note else tag,
                local_tree_purged_at=_now(),
                run_uri="",
            )
        if slug in queue:
            queue = [q for q in queue if q != slug]

    if not dry and (targets or dropped):
        if drop_catalog:
            data["items"] = items
        if clone_local and drop_catalog:
            data["produce_queue"] = []
            data["publish_queue"] = []
            queue = []
        data["queue"] = queue
        data["updated_at"] = _now()
        save_catalog(data)
        _append_tombstones(tomb_rows, dry=False)
        tag = "clone-local" if clone_local else "下架清除"
        _emit(
            tag + ("+drop-catalog" if drop_catalog else ""),
            targets,
            dry=False,
            drop_catalog=drop_catalog,
        )
    elif dry and targets:
        tag = "clone-local dry-run" if clone_local else "下架清除 dry-run"
        _emit(tag, targets, dry=True, drop_catalog=drop_catalog)

    label = "clone_slugs" if clone_local else "offline_slugs"
    print(
        f"{label}={len(targets)} removed_dir_roots={removed_dirs} "
        f"dropped_catalog={dropped} dry={dry} drop_catalog={drop_catalog} "
        f"clone_local={clone_local}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
