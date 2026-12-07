"""〔名詞〕標註：去括號＋防拉丁連寫（匯報包內正本｜禁轉發已刪 FLASH 路徑）。"""
from __future__ import annotations

import re

KEEP_MARK_RE = re.compile(r"〔([^〕]+)〕")
_MARK_SPLIT_RE = re.compile(r"(〔[^〕]+〕)")
_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_DUP_PAIR_RE = re.compile(r"〔([^〕]+)〕\s*〔\1〕")


def collapse_dup_keep_marks(text: str) -> str:
    """〔GitHub〕〔GitHub〕→〔GitHub〕（重跑至穩）。"""
    prev = None
    while prev != text:
        prev = text
        text = _DUP_PAIR_RE.sub(r"〔\1〕", text)
    return text


def is_latin_token(w: str) -> bool:
    w = (w or "").strip()
    if not w or _CJK_RE.search(w):
        return False
    return bool(re.search(r"[A-Za-z]", w))


def strip_keep_markup(text: str) -> tuple[str, list[str]]:
    """〔名詞〕→ 顯示／口播去括號；回傳 (plain, 臨時整詞列表)。"""
    text = collapse_dup_keep_marks(text or "")
    extras: list[str] = []
    out: list[str] = []
    prev_latin = False
    for part in _MARK_SPLIT_RE.split(text):
        if not part:
            continue
        m = KEEP_MARK_RE.fullmatch(part)
        if m:
            w = (m.group(1) or "").strip()
            if w:
                extras.append(w)
            lat = is_latin_token(w)
            if (
                lat
                and prev_latin
                and out
                and not out[-1].endswith((" ", "\n", "\t", "、", "，", ",", "/", "-", "·"))
            ):
                out.append(" ")
            out.append(w)
            prev_latin = lat
            continue
        out.append(part)
        stripped = part.rstrip()
        if not stripped:
            continue
        if _CJK_RE.search(stripped[-1]):
            prev_latin = False
        elif re.search(r"[A-Za-z0-9]$", stripped):
            prev_latin = True
        else:
            prev_latin = False
    return "".join(out), extras


def collapse_cjk_latin_pairs(text: str) -> str:
    """華語＋黏拉丁修復（占位；匯報主路徑靠 strip_keep_markup）。"""
    return text or ""


def pad_cjk_latin_boundaries(text: str) -> str:
    return text or ""


__all__ = [
    "collapse_cjk_latin_pairs",
    "collapse_dup_keep_marks",
    "is_latin_token",
    "pad_cjk_latin_boundaries",
    "strip_keep_markup",
]