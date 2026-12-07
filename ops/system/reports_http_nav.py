#!/usr/bin/env python3
"""報表橫向導覽（碟上相對路徑；選配 reports-http 仍可用 / 前綴外開）。"""
from __future__ import annotations

import html
import os
from pathlib import Path

from _paths import OUT  # noqa: E402
from video_ui_labels import O25_PAGE_TITLE  # noqa: E402

# OUT 相對路徑（# 為頁內錨）
_NAV_PAGES: tuple[tuple[str, str, str], ...] = (
    ("lifecycle", "ops/template/WEEK/reports/LIFECYCLE.html", O25_PAGE_TITLE),
    ("commands", "reports/OPS_CONSOLE.html#ops-commands", "口令菜單"),
    ("pipeline", "reports/OPS_CONSOLE.html#ops-pipeline", "出貨節奏"),
    ("minister", "reports/OPS_CONSOLE.html#ops-minister", "資源大臣"),
)

_ANCHOR_DIR: dict[str, Path] = {
    "lifecycle": OUT / "ops" / "template" / "FLASH" / "reports",
    "ops_console": OUT / "reports",
}


def _href_from(base_dir: Path, out_rel: str) -> str:
    frag = ""
    path_part = out_rel
    if "#" in out_rel:
        path_part, frag = out_rel.split("#", 1)
    target = (OUT / path_part).resolve()
    rel_s = os.path.relpath(str(target), str(base_dir.resolve())).replace("\\", "/")
    if frag:
        return f"{rel_s}#{frag}"
    return rel_s


def ops_console_href(
    *, anchor: str = "lifecycle", fragment: str | None = "ops-commands"
) -> str:
    """`reports/OPS_CONSOLE.html` 錨點；anchor＝報表所在目錄（lifecycle｜ops_console）。"""
    base = _ANCHOR_DIR.get(anchor) or _ANCHOR_DIR["lifecycle"]
    rel = "reports/OPS_CONSOLE.html"
    if fragment is not None:
        frag = (fragment or "ops-commands").lstrip("#")
        rel = f"{rel}#{frag}"
    return _href_from(base, rel)


def nav_bar(*, anchor: str = "lifecycle", suffix: str = "（碟上）", o25: bool = False) -> str:
    """anchor：lifecycle＝flash 插件 reports（系統稱影片列表）；ops_console＝reports/。"""
    base = _ANCHOR_DIR.get(anchor) or _ANCHOR_DIR["lifecycle"]
    if o25:
        href_ops = _href_from(base, "reports/OPS_CONSOLE.html")
        return (
            '<p class="wl-reports-nav">'
            f'<a href="{html.escape(href_ops)}">OPS</a>'
            ' · '
            '<button type="button" class="tbtn lc-o25-shutdown" id="lc-o25-shutdown-btn" '
            'title="停本機全部 O25 HTTP（reports-http＋o25-exec）">關閉系統</button>'
            "</p>"
        )
    if anchor == "ops_console":
        href_lc = _href_from(base, "ops/template/WEEK/reports/LIFECYCLE.html")
        return (
            '<p class="wl-reports-nav">'
            f'<a href="{html.escape(href_lc)}">{html.escape(O25_PAGE_TITLE)}</a></p>'
        )
    parts = ['<p class="wl-reports-nav">']
    for i, (_key, out_rel, label) in enumerate(_NAV_PAGES):
        if i:
            parts.append(" · ")
        href = _href_from(base, out_rel)
        parts.append(f'<a href="{html.escape(href)}">{html.escape(label)}</a>')
    parts.append(html.escape(suffix))
    parts.append("</p>")
    return "".join(parts)


def page_head_css() -> str:
    """標題列＋右上角跨頁連結（week Maker ↔ OPS）。"""
    return (
        ".wl-page-head{display:flex;align-items:baseline;justify-content:space-between;"
        "gap:12px;flex-wrap:wrap;margin:0 0 10px;width:100%}"
        ".wl-page-head h1,.wl-page-head .report-h1{margin:0;flex:1 1 auto;min-width:0}"
        ".wl-page-head .wl-reports-nav{margin:0;flex:0 0 auto;text-align:right;align-self:center}"
    )


def nav_bar_css(*, dark: bool = False) -> str:
    if dark:
        return (
            page_head_css()
            + ".wl-reports-nav{font-size:.88rem}"
            ".wl-reports-nav a{color:#81c995;font-weight:600;text-decoration:none}"
            ".wl-reports-nav a:hover{text-decoration:underline}"
        )
    return (
        page_head_css()
        + ".wl-reports-nav{font-size:15px;line-height:1.45;color:#3a4654}"
        ".wl-reports-nav a{color:#1f4b3a;font-weight:600;text-decoration:none}"
        ".wl-reports-nav a:hover{text-decoration:underline}"
        ".wl-reports-nav .lc-o25-shutdown{font:inherit;font-size:13px;padding:3px 10px;"
        "color:#991b1b;border:1px solid #fca5a5;border-radius:5px;background:#fff;"
        "font-weight:700;cursor:pointer;vertical-align:baseline}"
        ".wl-reports-nav .lc-o25-shutdown:hover{background:#fef2f2}"
    )