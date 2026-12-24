#!/usr/bin/env python3
"""$0｜從分鏡 memo 抽 plate layout（禁 Vertex／OpenArt）。"""
from __future__ import annotations

import re
from typing import Any

from week_plate_layout import SCHEMA, normalize_layout

_BULLET_IN_QUOTES = re.compile(r"「([①②③][^」]{2,80})」")
_BULLET_PLAIN = re.compile(r"(①[^①②③\n「」]{2,60}|②[^①②③\n「」]{2,60}|③[^①②③\n「」]{2,60})")
_TITLE_IN_PROMPT = re.compile(r"(?:超大標題|主標題|標題)「([^」]{2,40})」")
_SHOT_HEAD = re.compile(r"^##\s*分鏡\s*(\d+)\s*[｜|]\s*([^｜|\n（(]+)(?:[｜|]\s*([^｜|\n（(]+))?", re.M)
_FOOTER = re.compile(
    r"(?:階段進度[：:]\s*|成片底欄[：:]\s*|【成片底欄】\s*)([^\n]+)",
    re.M,
)


def _segment_title(text: str, shot_id: int) -> str:
    for m in _SHOT_HEAD.finditer(text or ""):
        if int(m.group(1)) != int(shot_id):
            continue
        part2 = (m.group(3) or m.group(2) or "").strip()
        if part2:
            return part2[:24]
    return f"分鏡 {shot_id}"


def _prompt_block(text: str) -> str:
    idx = (text or "").find("**AI 視覺生成 Prompt**")
    if idx < 0:
        idx = (text or "").find("AI 視覺生成 Prompt")
    if idx < 0:
        return text or ""
    return text[idx:]


def _extract_bullets(text: str) -> list[str]:
    block = _prompt_block(text)
    found: list[str] = []
    for m in _BULLET_IN_QUOTES.finditer(block):
        b = m.group(1).strip()
        if b and b not in found:
            found.append(b)
    if len(found) >= 3:
        return found[:3]
    for m in _BULLET_PLAIN.finditer(block):
        b = m.group(1).strip()
        if b and b not in found:
            found.append(b)
    return found[:3]


def _extract_title(text: str, shot_id: int) -> str:
    block = _prompt_block(text)
    m = _TITLE_IN_PROMPT.search(block)
    if m:
        return m.group(1).strip()[:28]
    return _segment_title(text, shot_id)


def _extract_footer(text: str) -> str:
    m = _FOOTER.search(text or "")
    if m:
        return m.group(1).strip()[:80]
    return ""


def layout_from_memo_text(text: str, *, shot_id: int) -> dict[str, Any]:
    """單鏡 memo.md／memo chunk → plate_layout.v1（透明底關鍵字）。"""
    bullets = _extract_bullets(text)
    while len(bullets) < 3:
        bullets.append("")
    raw: dict[str, Any] = {
        "schema": SCHEMA,
        "id": int(shot_id),
        "name": _segment_title(text, shot_id),
        "title": _extract_title(text, shot_id),
        "bullets": bullets,
        "chart": {"kind": "none", "items": []},
        "footer": _extract_footer(text),
        "transparent": True,
    }
    lay = normalize_layout(raw)
    lay["transparent"] = True
    return lay