#!/usr/bin/env python3
"""部件版备份（可選；外製覆寫不必跑）。NEVER gate：失败只 warn，不挡工序。

用法：
  python3 ops/template/WEEK/flash_part_archive.py \\
    --slug <产品ID> --part topic|narration|portrait|audio|video|thumb|title_desc
"""
from __future__ import annotations

import argparse
import shutil
import sys
import time
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
sys.path.insert(0, str(PKG))

from flash_manifest import (  # noqa: E402
    append_part_archive,
    episode_run_dir,
    get_item,
    rel_uri,
)

PART_ARCHIVE_SUBDIR: dict[str, tuple[str, str]] = {
    "topic": ("topic/archive", "topic_archive"),
    "narration": ("audio/archive", "narration_archive"),
    "portrait": ("assets/archive", "portrait_run_archive"),
    "audio": ("audio/archive", "audio_archive"),
    "video": ("deliver/archive", "video_archive"),
    "thumb": ("deliver/archive", "video_archive"),
    "title_desc": ("deliver/archive", "topic_archive"),
}

PART_REL_PATHS: dict[str, str] = {
    "topic": "topic/CURRENT.md",
    "narration": "audio/narration_v2_hormone.txt",
    "portrait": "assets/portrait.jpg",
    "audio": "audio/ep_auto_1p2x.mp3",
    "video": "deliver/yt_upload.mp4",
    "thumb": "deliver/thumb.jpg",
    "title_desc": "deliver/yt_title_desc.txt",
}


def _stamp() -> str:
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())


def archive_part(slug: str, part: str, *, note: str = "") -> dict[str, Any]:
    """若正本存在且非空目录占位，复制到 archive 并写库。不抛错挡路。"""
    part = (part or "").strip().lower()
    if part not in PART_ARCHIVE_SUBDIR:
        return {"ok": False, "reason": f"unknown part: {part}"}
    try:
        item = get_item(slug)
        run = episode_run_dir(slug, item)
    except Exception as exc:  # noqa: BLE001
        print(f"WARN archive_part: no run {slug}: {exc}", flush=True)
        return {"ok": False, "reason": str(exc)}
    rel = PART_REL_PATHS[part]
    src = run / rel
    if not src.is_file():
        return {"ok": True, "skipped": True, "reason": "no file"}
    if src.stat().st_size == 0 and part in ("audio", "video"):
        return {"ok": True, "skipped": True, "reason": "empty shell"}
    sub, cat_key = PART_ARCHIVE_SUBDIR[part]
    arch_dir = run / sub
    arch_dir.mkdir(parents=True, exist_ok=True)
    stem = src.stem
    dest = arch_dir / f"{stem}_REV_{_stamp()}{src.suffix}"
    try:
        shutil.copy2(src, dest)
    except OSError as exc:
        print(f"WARN archive_part copy failed: {exc}", flush=True)
        return {"ok": False, "reason": str(exc)}
    snap = rel_uri(dest)
    sidecar = Path(f"{src}.PLACEHOLDER")
    if sidecar.is_file():
        try:
            shutil.copy2(sidecar, arch_dir / f"{sidecar.name}_REV_{_stamp()}")
        except OSError:
            pass
    try:
        append_part_archive(
            slug,
            cat_key,
            {
                "uri": snap,
                "saved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "note": (note or "").strip()[:280] or None,
                "kind": "redo_snapshot",
                "source_uri": rel_uri(src),
                "part": part,
            },
        )
    except Exception as exc:  # noqa: BLE001
        print(f"WARN archive_part catalog: {exc}", flush=True)
    print(f"OK archive_part slug={slug} part={part} -> {snap}", flush=True)
    return {"ok": True, "uri": snap, "part": part}


def main() -> None:
    ap = argparse.ArgumentParser(description="部件备份（非闸門）")
    ap.add_argument("--slug", required=True)
    ap.add_argument(
        "--part",
        required=True,
        choices=sorted(PART_ARCHIVE_SUBDIR.keys()),
    )
    ap.add_argument("--note", default="")
    args = ap.parse_args()
    r = archive_part(args.slug, args.part, note=args.note)
    raise SystemExit(0 if r.get("ok") else 1)


if __name__ == "__main__":
    main()