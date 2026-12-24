"""匯報底欄歌詞行：剝產線標籤＋〔〕去括（大眾叫法一枚）。"""
from __future__ import annotations

import re

from keep_markup import strip_keep_markup

_TAG_RE = re.compile(r"^\[([A-Za-z$]+)\]\s*")


def display_lyric(raw: str) -> tuple[str, int]:
    """回傳 (歌詞plain, 行末停頓ms)。與快訊 strip_keep_markup 規則一致。"""
    s = (raw or "").strip()
    while True:
        m = _TAG_RE.match(s)
        if not m:
            break
        s = s[m.end() :]
    m = re.search(r"\|(\d+)\s*$", s)
    pause = int(m.group(1)) if m else 400
    s = re.sub(r"\|\d+\s*$", "", s).strip()
    s, _ = strip_keep_markup(s)
    s = re.sub(r"\*+", "", s)
    return s.strip(), pause