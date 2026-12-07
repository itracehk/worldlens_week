#!/usr/bin/env python3
"""工人脫離管理庫（硬）：正本＝`goods/week/<slug>/` 碟路徑；庫／emit／lifecycle＝可選。

預設 **不寫** `WEEK_CATALOG`、不呼叫 `ai_stage_emit`／`flash_lifecycle_print`（僅改 goods）。

啟用庫收尾（O25／管家）：
  `WORLDLENS_WORKER_SYNC_SYSTEM=1`
  或匯入 CLI `--sync-catalog`

與 `WORLDLENS_DB_STRICT`（`ops/system/production_survive.py`）正交。
"""
from __future__ import annotations

import os
import re
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
OPS = OUT / "ops"

_VIDEO_ID_RE = re.compile(r"^video_id=(\S+)", re.M)


def sync_system_enabled() -> bool:
    v = os.environ.get("WORLDLENS_WORKER_SYNC_SYSTEM", "0").strip().lower()
    return v in ("1", "true", "yes", "on")


def resolve_sync_system(explicit: bool | None) -> bool:
    if explicit is not None:
        return explicit
    return sync_system_enabled()


def goods_run_dir(slug: str, item: dict | None = None) -> Path:
    """集目錄：優先存在中的 `goods/week/<slug>`；無庫亦可指新集路徑。"""
    slug = (slug or "").strip()
    primary = OUT / "goods" / "week" / slug
    if primary.is_dir():
        return primary
    import sys

    sys.path.insert(0, str(OPS))
    from product_run_paths import run_dir as _run_dir  # noqa: WPS433

    leg = _run_dir(slug, item)
    if leg.is_dir():
        return leg
    return primary


def goods_has_published_video(run: Path) -> bool:
    """⑧營運：deliver 結果檔已有 video_id → 禁覆寫（無庫亦擋）。"""
    deliver = run / "deliver"
    if not deliver.is_dir():
        return False
    for p in sorted(deliver.glob("yt_upload_result*")):
        if not p.is_file():
            continue
        try:
            txt = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        m = _VIDEO_ID_RE.search(txt)
        if m and m.group(1).strip() not in ("", "—", "-"):
            return True
    meta = deliver / "youtube_meta.json"
    if meta.is_file():
        try:
            import json

            data = json.loads(meta.read_text(encoding="utf-8"))
            if isinstance(data, dict) and str(data.get("video_id") or "").strip():
                return True
        except (OSError, json.JSONDecodeError):
            pass
    return False