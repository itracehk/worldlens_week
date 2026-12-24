#!/usr/bin/env python3
"""人眼看過封面 pass｜只寫 FLASH 庫＋本機收據｜禁 YouTube API｜禁 Cursor。

用法：
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_thumb_human_pass.py \\
    --slug goods/week/<slug>  # 或裸 slug

前提：Studio 已對（手動或 API）；本腳本不重傳片、不 thumbnails.set。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
OPS = PKG.parents[1]
if str(OPS) not in sys.path:
    sys.path.insert(0, str(OPS))
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))

from flash_manifest import effective_youtube, get_item, record_studio  # noqa: E402
from product_run_paths import run_dir  # noqa: E402


def _norm_slug(raw: str) -> str:
    s = (raw or "").strip().replace("\\", "/")
    for prefix in ("goods/week/", "flash/"):
        if s.startswith(prefix):
            s = s[len(prefix) :]
    return s.strip("/")


def _patch_receipts(run: Path) -> int:
    deliver = run / "deliver"
    if not deliver.is_dir():
        return 0
    paths = [deliver / "yt_upload_result.txt"]
    paths.extend(sorted(deliver.glob("yt_upload_result.*.txt")))
    n = 0
    for meta in paths:
        if not meta.is_file():
            continue
        lines = [
            ln
            for ln in meta.read_text(encoding="utf-8").splitlines()
            if not ln.startswith("thumb=")
        ]
        lines.append("thumb=human_pass")
        meta.write_text("\n".join(lines) + "\n", encoding="utf-8")
        n += 1
    return n


def main() -> None:
    ap = argparse.ArgumentParser(description="人眼封面 pass｜寫庫 human_pass")
    ap.add_argument("--slug", required=True, help="集 slug 或 goods/week/<slug>")
    args = ap.parse_args()
    slug = _norm_slug(args.slug)
    if not slug:
        raise SystemExit("缺 slug")
    it = get_item(slug) or {}
    yt = effective_youtube(it)
    vid = str(yt.get("video_id") or "").strip()
    if not vid:
        raise SystemExit(f"缺 video_id｜先確認已上載：{slug}")
    record_studio(
        slug,
        video_id=vid,
        thumb_status="human_pass",
        upload_status="uploaded",
        stage="uploaded",
        privacy=yt.get("privacy"),
        title=yt.get("title"),
    )
    run = run_dir(slug)
    n_rec = _patch_receipts(run)
    try:
        sys.path.insert(0, str(OPS / "system"))
        from catalog_report_emit import emit as report_emit  # noqa: WPS433
        from host_registry import host_identity  # noqa: WPS433

        ident = host_identity()
        host = str(ident.get("nickname") or ident.get("hostname") or "MBP")
        priv = str(yt.get("privacy") or "")
        report_emit(
            host=host,
            action="thumb_uploaded",
            slug=slug,
            note=f"human_pass video_id={vid} privacy={priv}",
            refresh=False,
        )
    except Exception as ex:  # noqa: BLE001
        print(f"WARN report_emit thumb_uploaded: {type(ex).__name__}: {ex}", flush=True)
    print(f"OK thumb=human_pass｜slug={slug}｜video_id={vid}｜receipts={n_rec}", flush=True)


if __name__ == "__main__":
    main()