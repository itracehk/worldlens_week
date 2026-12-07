#!/usr/bin/env python3
"""OUT 系統層｜影片製作口令（正本＝影片*；零快訊字）。

- 系統＝影片／工序／O25；不建模格式、不帶快訊主詞。
- 插件＝`ops/template/WEEK/`（uid `flash`）；品牌文案只在插件門牌。
- legacy：舊 chat 仍可打「快訊*」→ `normalize_cmd` 轉正本。
"""
from __future__ import annotations

from typing import Any

O25_PAGE_TITLE = "week Maker"

_LEGACY_PREFIX = "快訊"
_CANON_PREFIX = "影片"

_LEGACY_CMD_ALIASES: dict[str, str] = {
    "快訊產品列表": O25_PAGE_TITLE,
    "快訊生命週期報": O25_PAGE_TITLE,
    "影片列表": O25_PAGE_TITLE,
    "生命週期報": O25_PAGE_TITLE,
    "影片產品列表": O25_PAGE_TITLE,
    "影片製作主頁": O25_PAGE_TITLE,
}


def is_week_maker_cmd(raw: str) -> bool:
    """兩詞口令；week × Maker/maker（含全大寫、多空白）。"""
    c = " ".join((raw or "").strip().split())
    parts = c.split(" ", 1)
    if len(parts) != 2:
        return False
    return parts[0].casefold() == "week" and parts[1].casefold() == "maker"


def is_week_maker_token(raw: str) -> bool:
    """單詞捷徑：week／Maker／maker（整段僅一詞）。"""
    c = " ".join((raw or "").strip().split())
    if not c or " " in (raw or "").strip():
        return False
    return c.casefold() in ("week", "maker")


def normalize_cmd(cmd: str) -> str:
    """口令正本（影片*）；接受 legacy 快訊*、week Maker 任意大小寫／單詞捷徑。"""
    c = (cmd or "").strip()
    if c in _LEGACY_CMD_ALIASES:
        return _LEGACY_CMD_ALIASES[c]
    if is_week_maker_cmd(c) or is_week_maker_token(c):
        return O25_PAGE_TITLE
    if c.startswith(_LEGACY_PREFIX):
        return _CANON_PREFIX + c[len(_LEGACY_PREFIX) :]
    return c


def cmd_ui_label(cmd: str) -> str:
    return normalize_cmd(cmd)


def do_ui_card(do: str) -> str:
    d = (do or "").strip()
    if d.startswith("快訊｜"):
        return _CANON_PREFIX + "｜" + d[len("快訊｜") :]
    return d


def flash_menu_group_title(title: str) -> str:
    t = (title or "").strip()
    if t.startswith("快訊｜"):
        return _CANON_PREFIX + "｜" + t[len("快訊｜") :]
    return t


def _legacy_alias_for_cmd(cmd: str) -> list[str]:
    c = (cmd or "").strip()
    if c == O25_PAGE_TITLE or c in (
        "影片列表",
        "影片產品列表",
        "生命週期報",
        "影片製作主頁",
    ):
        return [
            "快訊產品列表",
            "快訊生命週期報",
            "影片列表",
            "影片製作主頁",
            "week maker",
            "Week Maker",
            "Week maker",
            "WEEK MAKER",
            "WEEK maker",
            "week MAKER",
            "week",
            "WEEK",
            "Maker",
            "maker",
            "MAKER",
        ]
    if c.startswith(_CANON_PREFIX):
        tail = c[len(_CANON_PREFIX) :]
        return [_LEGACY_PREFIX + tail] if tail else []
    return []


def merge_cmd_ui_alias(item: dict[str, Any]) -> bool:
    """為影片口令補 legacy 快訊*／week Maker alias；並清掉舊 davit 叫法。"""
    cmd = str(item.get("cmd") or "").strip()
    if not cmd:
        return False
    aliases = item.setdefault("aliases", [])
    if not isinstance(aliases, list):
        item["aliases"] = [str(aliases)]
        aliases = item["aliases"]
    changed = False
    cleaned = [a for a in aliases if "davit" not in str(a).casefold()]
    if cleaned != aliases:
        item["aliases"] = cleaned
        aliases = cleaned
        changed = True
    for leg in _legacy_alias_for_cmd(cmd):
        if leg not in aliases:
            aliases.append(leg)
            changed = True
    return changed


def ensure_all_flash_ui_aliases(cmds: dict[str, Any]) -> bool:
    changed = False
    for sec in ("mbp", "mini", "mbp_auto", "week", "ops", "admin"):
        for item in cmds.get(sec) or []:
            if isinstance(item, dict) and merge_cmd_ui_alias(item):
                changed = True
        for item in cmds.get(sec) or []:
            if not isinstance(item, dict):
                continue
            for p in item.get("pick_presets") or []:
                if isinstance(p, dict) and merge_cmd_ui_alias(p):
                    changed = True
    return changed
