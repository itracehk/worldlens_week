#!/usr/bin/env python3
"""用戶已在 Studio 刪片 → 登記 deleted、清本機收據、入隊待重上載（修正版 mp4）。

用法：
  python3 ops/template/WEEK/studio_reupload_prepare.py \\
    --slug 2026-11-24_celeb-huang-ceo-reinstate \\
    --video-id XdkbmQHPt9Y \\
    --reason '歌詞修正｜Studio刪片' \\
    --head
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OUT / "ops" / "system"))


def _slug_arg(raw: str) -> str:
    s = (raw or "").strip().replace("\\", "/")
    if "/" in s:
        s = Path(s).name
    return s


def prepare(
    slug: str,
    *,
    video_id: str,
    reason: str = "",
    head: bool = False,
    host: str = "MBP",
) -> None:
    from flash_manifest import record_video_deleted, patch_item, get_item, upsert_item
    from queue_bump import reorder

    slug = _slug_arg(slug)
    item = get_item(slug)
    sys.path.insert(0, str(OUT / "ops"))
    from product_run_paths import run_dir as _run_dir  # noqa: WPS433

    run = _run_dir(slug, item if isinstance(item, dict) else None)
    if not run.is_dir():
        raise SystemExit(f"無 run 目錄: flash/｜trash/week/｜runs/{slug}")

    vid = (video_id or "").strip()
    if not vid:
        res = run / "deliver" / "yt_upload_result.txt"
        if res.is_file():
            for line in res.read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith("video_id="):
                    vid = line.split("=", 1)[1].strip()
                    break
    if not vid:
        item = get_item(slug) or {}
        vid = (item.get("youtube") or {}).get("video_id") or ""
    if not vid:
        raise SystemExit("需要 --video-id 或本機 yt_upload_result.txt")

    note = (reason or "用戶Studio刪片｜待重上載")[:240]
    record_video_deleted(slug, video_id=vid, reason=note)
    # 活跃 youtube 欄清 id（歷史在 upload_history）；否則 prune_stale_queue 誤剔隊列
    patch_item(
        slug,
        youtube={
            "video_id": None,
            "watch_uri": None,
            "studio_uri": None,
            "privacy": None,
            "upload_status": None,
        },
    )
    item = get_item(slug) or {}
    ybc = dict(item.get("youtube_by_channel") or {})
    for ck, ent in list(ybc.items()):
        if not isinstance(ent, dict):
            continue
        if str(ent.get("video_id") or "").strip() != vid:
            continue
        ent = dict(ent)
        ent["video_id"] = None
        ent["watch_uri"] = None
        ent["studio_uri"] = None
        ent["privacy"] = "deleted"
        ent["upload_status"] = "deleted"
        ybc[ck] = ent
    if ybc:
        patch_item(slug, youtube_by_channel=ybc)

    result = run / "deliver" / "yt_upload_result.txt"
    if result.is_file():
        bak = run / "deliver" / f"yt_upload_result.{vid}.deleted.bak"
        shutil.move(str(result), str(bak))
        from flash_shot_pieces import out_rel  # noqa: WPS433

        print(f"archived: {out_rel(bak)}", flush=True)

    (run / ".queue_done").unlink(missing_ok=True)

    item = get_item(slug) or {}
    item = dict(item)
    item["stage"] = "produced"
    item["last_error"] = f"{note}｜old_id={vid} deleted｜upload_retry"
    upsert_item(slug, item, enqueue=True)
    if head:
        reorder(slug, head=True)

    try:
        from catalog_report_emit import emit as report_emit  # noqa: WPS433

        report_emit(
            host=host,
            action="studio_deleted",
            slug=slug,
            note=f"{vid}｜{note}｜重做入隊",
        )
    except Exception as e:  # noqa: BLE001
        print(f"WARN report_emit: {type(e).__name__}: {e}", flush=True)

    patch_item(slug, stage="queued")
    print(f"OK studio_reupload_prepare: {slug} queue_head_ready old={vid}", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="Studio 刪片 → 重上載準備")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--video-id", default="")
    ap.add_argument("--reason", default="")
    ap.add_argument("--head", action="store_true", help="入隊後排隊首")
    ap.add_argument("--host", default="MBP")
    args = ap.parse_args()
    prepare(
        args.slug,
        video_id=args.video_id,
        reason=args.reason,
        head=args.head,
        host=args.host,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())