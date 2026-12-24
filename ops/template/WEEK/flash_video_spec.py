"""快訊宿主｜匯報橫板成片規格（工人共用常數）。"""
from __future__ import annotations

from pathlib import Path

WEEK_MIN_SEC = 180.0
SHORTS_MAX_SEC = 120.0  # 僅 --vertical 遺留豎片
WEEK_FRAME_W = 1920
WEEK_FRAME_H = 1080
# 匯報備忘卡底色（OpenArt 滿版底 ＋ ffmpeg letterbox 補邊同色）
WEEK_MEMO_BG = "#F6F3EC"
WEEK_MEMO_BG_FFMPEG = "0xF6F3EC"
WEEK_MEMO_ACCENT_GOLD = "#C5A059"
WEEK_MEMO_TEXT_NAVY = "#1B2432"
# 中卡內容區左右安全邊（無金框；cover 1920 約 12%）
WEEK_MEMO_CONTENT_INSET_LR = 120
# 底欄歌詞在內容區再留白（ASS 左右）
WEEK_MEMO_LYRIC_PAD = 96
# 方圖合成：底欄不裁進中卡（1920×1080；ASS 單行約 fs81＋邊｜shot≈content_h）
# 200→112＝中卡方圖約 +10%（880→968）
WEEK_MEMO_LYRIC_SAFE_BOTTOM = 112
# 底欄歌詞距幀底（ASS MarginV／pos 基線）；愈小愈貼底、愈不壓中卡圖
WEEK_MEMO_LYRIC_MARGIN_V = 16
# 橫板底欄字級（81×0.8≒65｜較前再小 2/10）
WEEK_MEMO_LYRIC_FS = 65
# 橫板底欄單行字數上限（18×4/3＝24｜WEEK_LYRIC_WRAP_MAX 可覆寫）
WEEK_LYRIC_WRAP_MAX = 24
# 相容舊 env 名
WEEK_MEMO_GOLD_INSET_LR = WEEK_MEMO_CONTENT_INSET_LR
WEEK_MEMO_LYRIC_PAD_GOLD = WEEK_MEMO_LYRIC_PAD


def ass_bgr(hex_rgb: str) -> str:
    """#RRGGBB → ASS PrimaryColour（&HAABBGGRR，AA=00）。"""
    h = (hex_rgb or "").strip().lstrip("#")
    if len(h) != 6:
        return "&H0032241B"
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"&H00{b:02X}{g:02X}{r:02X}"
DELIVER_MP4_PRIMARY = "yt_upload.mp4"
DELIVER_MP4_LEGACY = "yt_upload_vertical.mp4"


def deliver_mp4_names() -> tuple[str, ...]:
    return (DELIVER_MP4_PRIMARY, DELIVER_MP4_LEGACY)


def resolve_deliver_mp4(run: Path, explicit: Path | None = None) -> Path | None:
    if explicit is not None and explicit.is_file():
        return explicit
    for name in deliver_mp4_names():
        p = run / "deliver" / name
        if p.is_file() and p.stat().st_size >= 1024:
            return p
    return None


def is_legacy_vertical_mp4(path: Path) -> bool:
    n = path.name.lower()
    return "vertical" in n or n.endswith("_vertical.mp4")