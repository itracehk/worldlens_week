#!/usr/bin/env python3
"""快訊人眼報表路徑正本（硬｜2026-11-30）｜產物進包、與 OPS reports_layout 對接。"""
from __future__ import annotations

from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]

FLASH_REPORTS = PKG / "reports"
LIFECYCLE_HTML = FLASH_REPORTS / "LIFECYCLE.html"
LIFECYCLE_DATA = FLASH_REPORTS / "LIFECYCLE.data.json"
WORKSHOP_HTML = FLASH_REPORTS / "WORKSHOP.html"
WORKSHOP_DIR = FLASH_REPORTS / "workshop"

# 碟上相對 OUT（meta／管家連結）
LIFECYCLE_REL = "ops/template/WEEK/reports/LIFECYCLE.html"
LIFECYCLE_DATA_REL = "ops/template/WEEK/reports/LIFECYCLE.data.json"
WORKSHOP_REL = "ops/template/WEEK/reports/WORKSHOP.html"
WORKSHOP_DIR_REL = "ops/template/WEEK/reports/workshop"

# reports-http URL 路徑（選配 --http｜week OUT 用 /week/ 勿與 flash 搶同 URL）
LIFECYCLE_HTTP = "week/LIFECYCLE.html"
LIFECYCLE_DATA_HTTP = "week/LIFECYCLE.data.json"
WORKSHOP_HTTP = "week/WORKSHOP.html"
# 與 LIFECYCLE.html 同目錄；file:// 與 http /week/ 皆用兄弟路徑
LIFECYCLE_DATA_SIBLING = "LIFECYCLE.data.json"
WORKSHOP_HTML_SIBLING = "WORKSHOP.html"
WORKSHOP_DIR_SIBLING = "workshop"

# 舊址（過渡 redirect stub，非正本）
LEGACY_LIFECYCLE_REL = "reports/FLASH_LIFECYCLE.html"
LEGACY_LIFECYCLE = OUT / "reports" / "FLASH_LIFECYCLE.html"