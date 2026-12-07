#!/usr/bin/env python3
"""國際視野 · YouTube 頻道橫幅（純幾何／PIL，非 AI prompt）。

規格：建議 2560×1440、<6MB。安全區正中約 1544×423。
注意：頻道頁頭像疊在橫幅左下；橫幅勿再放地球圖示（會變雙地球）。
預設產出無圖示版 channel_banner_text_only.png（正式候選）。
用法：
  python3 ops/assets/channel/make_channel_banner.py
  python3 ops/assets/channel/make_channel_banner.py --with-icon   # 僅存檔對照，勿上傳
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
W, H = 2560, 1440
SAFE_W, SAFE_H = 1544, 423
BG = (14, 16, 22)
RING = (120, 190, 220)
RING_SOFT = (70, 120, 150)
INK = (245, 248, 252)
ACCENT = (160, 220, 245)
FONT_PATH = "/System/Library/Fonts/PingFang.ttc"


def _font(size: int):
    for idx in (1, 0, 2, 3):
        try:
            return ImageFont.truetype(FONT_PATH, size, index=idx)
        except OSError:
            continue
    return ImageFont.truetype("/Library/Fonts/Arial Unicode.ttf", size)


def _draw_globe_lens(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int) -> None:
    d.ellipse((cx - r - 8, cy - r - 8, cx + r + 8, cy + r + 8), outline=RING, width=6)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=RING_SOFT, width=2)
    pad = max(12, r // 8)
    d.ellipse((cx - r + pad, cy - r + pad, cx + r - pad, cy + r - pad), outline=RING, width=3)
    for frac in (0.4, 0.7, 1.0):
        ww = int((r - pad) * frac)
        d.ellipse((cx - ww, cy - r + pad, cx + ww, cy + r - pad), outline=RING_SOFT, width=2)
    eq = r - pad - 4
    for dy in (0, -int(r * 0.35), int(r * 0.35)):
        d.ellipse((cx - eq, cy + dy - 10, cx + eq, cy + dy + 10), outline=RING_SOFT, width=2)
    pupil = max(14, r // 5)
    d.ellipse(
        (cx - pupil - 6, cy - pupil - 6, cx + pupil + 6, cy + pupil + 6),
        outline=ACCENT,
        width=3,
    )
    d.ellipse((cx - pupil, cy - pupil, cx + pupil, cy + pupil), fill=RING)
    d.ellipse((cx - pupil // 2, cy - pupil // 2 - 4, cx - pupil // 4, cy - pupil // 4), fill=INK)


def _safe_box() -> tuple[int, int, int, int]:
    left = (W - SAFE_W) // 2
    top = (H - SAFE_H) // 2
    return left, top, left + SAFE_W, top + SAFE_H


def render(*, with_icon: bool, show_safe_guides: bool = False) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    for y in range(0, H, 96):
        d.line((0, y, W, y), fill=(22, 28, 36), width=1)
    for x in range(0, W, 160):
        d.line((x, 0, x, H), fill=(20, 24, 32), width=1)

    sl, st, sr, sb = _safe_box()
    scx = (sl + sr) // 2
    scy = (st + sb) // 2

    title = "國際視野"
    font_t = _font(120)
    tb = d.textbbox((0, 0), title, font=font_t)
    tw = tb[2] - tb[0]
    title_y = scy - (tb[3] - tb[1]) // 2 - tb[1]

    if with_icon:
        # 舊版對照用：頭像區會疊出雙地球，勿當正式上傳
        icon_r = 78
        gap = 48
        block_w = icon_r * 2 + gap + tw
        icon_cx = scx - block_w // 2 + icon_r
        text_left = icon_cx + icon_r + gap - tb[0]
        _draw_globe_lens(d, icon_cx, scy, icon_r)
    else:
        # 無圖示；略偏右，避開頭像蓋住的左下角
        text_left = scx - tw // 2 + 80 - tb[0]

    d.text((text_left, title_y), title, font=font_t, fill=INK)
    line_y = min(sb - 36, title_y + tb[3] + 28)
    d.line((text_left, line_y, text_left + tw, line_y), fill=RING_SOFT, width=2)

    if show_safe_guides:
        d.rectangle((sl, st, sr - 1, sb - 1), outline=(255, 80, 80), width=3)

    return img


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--with-icon",
        action="store_true",
        help="產出含地球圖示的舊版 channel_banner.png（勿上傳；頭像會疊成雙地球）",
    )
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    with_icon = args.with_icon
    banner = render(with_icon=with_icon, show_safe_guides=False)
    guide = render(with_icon=with_icon, show_safe_guides=True)
    sl, st, sr, sb = _safe_box()
    crop = banner.crop((sl, st, sr, sb))

    if with_icon:
        banner_path = OUT / "channel_banner.png"
        guide_path = OUT / "channel_banner_safe_guide.png"
        crop_path = OUT / "channel_banner_safe_crop_preview.png"
    else:
        banner_path = OUT / "channel_banner_text_only.png"
        guide_path = OUT / "channel_banner_text_only_safe_guide.png"
        crop_path = OUT / "channel_banner_text_only_safe_crop_preview.png"

    banner.save(banner_path, format="PNG", optimize=True)
    guide.save(guide_path, format="PNG", optimize=True)
    crop.save(crop_path, format="PNG", optimize=True)

    for p in (banner_path, guide_path, crop_path):
        assert p.stat().st_size < 6 * 1024 * 1024
        print(f"{p.name}\t{p.stat().st_size}B\t{Image.open(p).size}")


if __name__ == "__main__":
    main()
