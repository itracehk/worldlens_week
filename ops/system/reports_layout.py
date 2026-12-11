#!/usr/bin/env python3
"""報表路徑正本（硬｜2026-11-26）：全景 MD＋產線／產品 HTML。

已刪報表（不併入）：分眾角色 HTML、INDEX、PROJECT_RESOURCES.html、
PIPELINE_STATUS.public、PRODUCT_STATUS_PM、CHANGES.html。
"""
from __future__ import annotations

from pathlib import Path

from _paths import OUT  # noqa: E402

REPORTS = OUT / "reports"
REL_PREFIX = "reports"

HUMAN_MD = REPORTS / "PROJECT_RESOURCES.md"

PIPELINE_STATUS = REPORTS / "PIPELINE_STATUS.html"
PRODUCT_STATUS = REPORTS / "PRODUCT_STATUS.html"

# 影片列表正本在產品包（硬｜2026-11-30）
import sys as _sys

_FLASH_PKG = OUT / "ops" / "template" / "FLASH"
if str(_FLASH_PKG) not in _sys.path:
    _sys.path.insert(0, str(_FLASH_PKG))
from flash_reports_layout import (  # noqa: E402
    LIFECYCLE_DATA as FLASH_LIFECYCLE_DATA,
    LIFECYCLE_DATA_REL as FLASH_LIFECYCLE_DATA_REL,
    LIFECYCLE_DATA_HTTP,
    LIFECYCLE_HTML as FLASH_LIFECYCLE,
    LIFECYCLE_HTTP,
    LIFECYCLE_REL as FLASH_LIFECYCLE_REL,
    LEGACY_LIFECYCLE,
    LEGACY_LIFECYCLE_REL,
)

COMMAND_MENU_HTML = OUT / "ops" / "COMMAND_MENU.html"
COMMAND_MENU_HTTP_PATH = "COMMAND_MENU.html"  # reports-http 根路徑（碟上仍 ops/）
RESOURCE_MINISTER = REPORTS / "RESOURCE_MINISTER.html"
OPS_CONSOLE = REPORTS / "OPS_CONSOLE.html"
MARKET_YT_PERFORMANCE = REPORTS / "MARKET_YT_PERFORMANCE.html"
MARKET_YT_INSIGHTS = REPORTS / "MARKET_YT_INSIGHTS.html"


def rel(name: str) -> str:
    return f"{REL_PREFIX}/{name}"


HUMAN_PANORAMA_REL = rel("PROJECT_RESOURCES.md")
PIPELINE_STATUS_REL = rel("PIPELINE_STATUS.html")
PRODUCT_STATUS_REL = rel("PRODUCT_STATUS.html")
# FLASH_LIFECYCLE_* 見 flash_reports_layout（產物進包）
RESOURCE_MINISTER_REL = rel("RESOURCE_MINISTER.html")
OPS_CONSOLE_REL = rel("OPS_CONSOLE.html")
MARKET_YT_PERFORMANCE_REL = rel("MARKET_YT_PERFORMANCE.html")
MARKET_YT_INSIGHTS_REL = rel("MARKET_YT_INSIGHTS.html")
OPS_CONSOLE_HTTP = "OPS_CONSOLE.html"

# PM／PjM 郵件／TG 正本｜Dropbox 分享頁（禁嵌整份 HTML 進信｜手機 mail 劣化）
PIPELINE_STATUS_SHARE_URL = (
    "https://www.dropbox.com/scl/fi/negvwi2x4nn08jr2c2zk2/"
    "PIPELINE_STATUS.html?rlkey=k9at3nn310ou8aay21pthhdpn&st=4snls8pj&dl=0"
)
PRODUCT_STATUS_SHARE_URL = (
    "https://www.dropbox.com/scl/fi/3ldc8d01dok40zo2wtj7i/"
    "PRODUCT_STATUS.html?rlkey=mx0argwwuohvfja5jfh8t43h4&st=2f4teahg&dl=0"
)