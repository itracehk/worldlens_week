"""歌詞整詞唯一正本：ops/assets/lyrics_keep_phrases.txt（禁第二份 keep／禁詞對表）。"""
from __future__ import annotations

from pathlib import Path

_OPS = Path(__file__).resolve().parents[2]
KEEP_PHRASES_FILE = _OPS / "assets" / "lyrics_keep_phrases.txt"

_PHRASES_CACHE: list[str] | None = None


def load_keep_phrases() -> list[str]:
    """長詞優先；唯一權威＝lyrics_keep_phrases.txt（忽略誤寫的 |后缀）。"""
    global _PHRASES_CACHE
    if _PHRASES_CACHE is not None:
        return _PHRASES_CACHE
    if not KEEP_PHRASES_FILE.is_file():
        raise FileNotFoundError(
            f"缺整詞正本：{KEEP_PHRASES_FILE}（唯一權威；見 make_yt_video）"
        )
    phrases: list[str] = []
    for line in KEEP_PHRASES_FILE.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if "|" in s:
            # 歷史誤寫「詞|念法」→ 只取整詞左側（禁再用 | 當 TTS 表）
            s = s.split("|", 1)[0].strip()
        if s:
            phrases.append(s)
    uniq = sorted(set(phrases), key=lambda p: (-len(p), p))
    _PHRASES_CACHE = uniq
    return uniq