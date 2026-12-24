"""〔名詞〕標註：去括號＋防拉丁連寫／中英黏字。

規則／regex 只認 keep_markup.config.json（禁 py hardcode）。
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

_CFG_PATH = Path(__file__).resolve().parent / "keep_markup.config.json"
_CFG_CACHE: dict[str, Any] | None = None
_COMPILED: dict[str, Any] | None = None

_REQUIRED_KEYS = (
    "keep_mark_re",
    "mark_split_re",
    "cjk_re",
    "dup_pair_re",
    "dup_pair_replace",
    "cjk_then_mark_re",
    "latin_letter_re",
    "latin_token_re",
    "latin_trail_re",
    "mark_open",
    "mark_close",
    "boundary_pad",
    "latin_sep_suffixes",
)


def load_keep_markup_config(path: Path | None = None) -> dict[str, Any]:
    """正本：ops/template/WEEK/keep_markup.config.json（缺檔／缺鍵＝硬失敗）。"""
    global _CFG_CACHE
    cfg_path = path or _CFG_PATH
    if _CFG_CACHE is not None and path is None:
        return _CFG_CACHE
    if not cfg_path.is_file():
        raise FileNotFoundError(
            f"缺 keep_markup 設定檔：{cfg_path}（正本 ops/template/WEEK/keep_markup.config.json）"
        )
    try:
        data = json.loads(cfg_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"keep_markup 設定檔無法讀取：{cfg_path}｜{exc}") from exc
    if not isinstance(data, dict):
        raise RuntimeError(f"keep_markup 設定檔格式錯誤（須 object）：{cfg_path}")
    for key in _REQUIRED_KEYS:
        if key not in data:
            raise RuntimeError(f"keep_markup 設定缺鍵 {key!r}：{cfg_path}")
        val = data[key]
        if val is None:
            raise RuntimeError(f"keep_markup 設定鍵 {key!r} 空白：{cfg_path}")
        if isinstance(val, str) and key not in ("boundary_pad",) and not val:
            raise RuntimeError(f"keep_markup 設定鍵 {key!r} 空白：{cfg_path}")
        if key == "latin_sep_suffixes" and not isinstance(val, list):
            raise RuntimeError(f"keep_markup 設定 latin_sep_suffixes 須為 list：{cfg_path}")
    if path is None:
        _CFG_CACHE = data
    return data


def _compiled(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    global _COMPILED
    cfg = cfg or load_keep_markup_config()
    if _COMPILED is not None and cfg is _CFG_CACHE:
        return _COMPILED
    latin_letter = str(cfg["latin_letter_re"])
    cjk = str(cfg["cjk_re"])
    out = {
        "keep_mark": re.compile(str(cfg["keep_mark_re"])),
        "mark_split": re.compile(str(cfg["mark_split_re"])),
        "cjk": re.compile(cjk),
        "dup_pair": re.compile(str(cfg["dup_pair_re"])),
        "dup_pair_replace": str(cfg["dup_pair_replace"]),
        "cjk_then_mark": re.compile(str(cfg["cjk_then_mark_re"])),
        "cjk_then_latin": re.compile(rf"({cjk})({latin_letter})"),
        "latin_then_cjk": re.compile(rf"({latin_letter})({cjk})"),
        "latin_token": re.compile(str(cfg["latin_token_re"])),
        "latin_trail": re.compile(str(cfg["latin_trail_re"])),
        "mark_open": str(cfg["mark_open"]),
        "mark_close": str(cfg["mark_close"]),
        "boundary_pad": str(cfg["boundary_pad"]),
        "latin_sep_suffixes": tuple(str(x) for x in cfg["latin_sep_suffixes"]),
    }
    if cfg is _CFG_CACHE or _CFG_CACHE is None:
        _COMPILED = out
    return out


def collapse_dup_keep_marks(text: str, cfg: dict[str, Any] | None = None) -> str:
    """〔GitHub〕〔GitHub〕→〔GitHub〕（重跑至穩）。"""
    c = _compiled(cfg)
    rx, rep = c["dup_pair"], c["dup_pair_replace"]
    prev = None
    while prev != text:
        prev = text
        text = rx.sub(rep, text)
    return text


def is_latin_token(w: str, cfg: dict[str, Any] | None = None) -> bool:
    c = _compiled(cfg)
    w = (w or "").strip()
    if not w or c["cjk"].search(w):
        return False
    return bool(c["latin_token"].search(w))


def collapse_cjk_latin_pairs(text: str, cfg: dict[str, Any] | None = None) -> str:
    """〔特斯拉〕〔Tesla〕→〔特斯拉〕；拉丁雙枚另由 collapse_dup 處理。"""
    c = _compiled(cfg)
    open_m, close_m = c["mark_open"], c["mark_close"]
    prev = None
    while prev != text:
        prev = text

        def _one_pair(m: re.Match[str]) -> str:
            a, b = (m.group(1) or "").strip(), (m.group(2) or "").strip()
            if a == b:
                return f"{open_m}{a}{close_m}"
            if c["cjk"].search(a) and is_latin_token(b, cfg) and not c["cjk"].search(b):
                return f"{open_m}{a}{close_m}"
            return m.group(0)

        text = c["cjk_then_mark"].sub(_one_pair, text)
    return text


def pad_cjk_latin_boundaries(text: str, cfg: dict[str, Any] | None = None) -> str:
    """中英交界補 boundary_pad；已有空白不重插。"""
    c = _compiled(cfg)
    pad = c["boundary_pad"]
    prev = None
    s = text or ""

    def _pad_cjk_latin(m: re.Match[str]) -> str:
        return f"{m.group(1)}{pad}{m.group(2)}"

    def _pad_latin_cjk(m: re.Match[str]) -> str:
        return f"{m.group(1)}{pad}{m.group(2)}"

    while prev != s:
        prev = s
        s = c["cjk_then_latin"].sub(_pad_cjk_latin, s)
        s = c["latin_then_cjk"].sub(_pad_latin_cjk, s)
    return s


def strip_keep_markup(text: str, cfg: dict[str, Any] | None = None) -> tuple[str, list[str]]:
    """〔名詞〕→ 顯示／口播去括號；回傳 (plain, 括內詞列表)。

    括內詞列表僅供除錯／相容；歌詞整詞權威＝ops/assets/lyrics_keep_phrases.txt
   （make_yt_video 不把本列表當 keep）。規則只認 keep_markup.config.json。
    """
    c = _compiled(cfg)
    text = collapse_cjk_latin_pairs(collapse_dup_keep_marks(text or "", cfg), cfg)
    extras: list[str] = []
    out: list[str] = []
    prev_latin = False
    sep = c["latin_sep_suffixes"]
    pad = c["boundary_pad"]
    for part in c["mark_split"].split(text):
        if not part:
            continue
        m = c["keep_mark"].fullmatch(part)
        if m:
            w = (m.group(1) or "").strip()
            if w:
                extras.append(w)
            lat = is_latin_token(w, cfg)
            if lat and prev_latin and out and not out[-1].endswith(sep):
                out.append(pad)
            out.append(w)
            prev_latin = lat
            continue
        out.append(part)
        stripped = part.rstrip()
        if not stripped:
            continue
        if c["cjk"].search(stripped[-1]):
            prev_latin = False
        elif c["latin_trail"].search(stripped):
            prev_latin = True
        else:
            prev_latin = False
    plain = pad_cjk_latin_boundaries("".join(out), cfg)
    return plain, extras


# 相容舊 import：自 config 編譯
KEEP_MARK_RE = _compiled()["keep_mark"]
