#!/usr/bin/env python3
"""快訊包內路徑正本（禁 runs/ 當產品 marker）。"""
from __future__ import annotations

from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
WEEK_CATALOG = PKG / "WEEK_CATALOG.json"
UPLOAD_ID_INDEX = PKG / "WEEK_UPLOAD_ID_INDEX.txt"
AUTO_LAST_RUN = PKG / "AUTO_LAST_RUN.txt"
LEGACY_AUTO_LAST_RUN = OUT / "runs" / ".auto_full_last_run.txt"


def auto_last_run_path(*, prefer_legacy: bool = True) -> Path:
    if AUTO_LAST_RUN.is_file():
        return AUTO_LAST_RUN
    if prefer_legacy and LEGACY_AUTO_LAST_RUN.is_file():
        return LEGACY_AUTO_LAST_RUN
    return AUTO_LAST_RUN