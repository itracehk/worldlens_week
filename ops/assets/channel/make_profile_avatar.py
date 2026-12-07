#!/usr/bin/env python3
"""國際視野 · YouTube 個人資料相片（純幾何／PIL，非 AI prompt）。

規格：≥98×98、靜態 PNG、<4MB。預設出 800×800。
用法：
  python3 ops/assets/channel/make_profile_avatar.py
  python3 ops/assets/channel/make_profile_avatar.py --with-text
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
SIZE = 800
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
    """地球經緯線＋中心瞳孔／鏡頭。"""
    d.ellipse(
        (cx - r - 18, cy - r - 18, cx + r + 18, cy + r + 18),
        outline=RING,
        width=14 if r >= 260 else 12,
    )
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=RING_SOFT, width=3)

    pad = 32 if r >= 260 else 28
    d.ellipse((cx - r + pad, cy - r + pad, cx + r - pad, cy + r - pad), outline=RING, width=6)

    for frac in (0.38, 0.68, 1.0):
        w = int((r - pad) * frac)
        d.ellipse((cx - w, cy - r + pad, cx + w, cy + r - pad), outline=RING_SOFT, width=3)

    equator = r - 40 if r >= 260 else r - 36
    for dy, rx in (
        (0, equator),
        (-int(r * 0.37), int(equator * 0.82)),
        (int(r * 0.37), int(equator * 0.82)),
    ):
        band = 24 if r >= 260 else 22
        d.ellipse(
            (cx - rx, cy + dy - band, cx + rx, cy + dy + band),
            outline=RING_SOFT,
            width=3,
        )

    pupil = 58 if r >= 260 else 52
    d.ellipse(
        (cx - pupil - 20, cy - pupil - 20, cx + pupil + 20, cy + pupil + 20),
        outline=ACCENT,
        width=7 if r >= 260 else 6,
    )
    d.ellipse((cx - pupil, cy - pupil, cx + pupil, cy + pupil), fill=RING)
    d.ellipse((cx - 20, cy - 30, cx - 2, cy - 12), fill=INK)


def render(*, with_text: bool) -> Image.Image:
    img = Image.new("RGB", (SIZE, SIZE), BG)
    d = ImageDraw.Draw(img)
    cx = cy = SIZE // 2

    if with_text:
        icon_cy = cy - 36
        r = 248
        _draw_globe_lens(d, cx, icon_cy, r)
        font = _font(92)
        text = "視野"
        bbox = d.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx = cx - tw / 2 - bbox[0]
        ty = icon_cy + r + 28 - bbox[1]
        for ox, oy in ((2, 2), (1, 0), (-1, 0), (0, 1)):
            d.text((tx + ox, ty + oy), text, font=font, fill=(8, 10, 14))
        d.text((tx, ty), text, font=font, fill=INK)
    else:
        _draw_globe_lens(d, cx, cy, 270)

    return img


def circle_preview(src: Image.Image, bg=(40, 42, 48)) -> Image.Image:
    size = src.size[0]
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    rgba = src.convert("RGBA")
    rgba.putalpha(mask)
    out = Image.new("RGB", (size, size), bg)
    out.paste(rgba.convert("RGB"), (0, 0), rgba.split()[-1])
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Make YouTube channel profile avatar PNGs")
    ap.add_argument(
        "--with-text",
        action="store_true",
        help="圖示＋「視野」；預設為純圖示（正式上傳建議）",
    )
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    img = render(with_text=args.with_text)
    if args.with_text:
        main_path = OUT / "profile_avatar.png"
        preview_path = OUT / "profile_avatar_circle_preview.png"
        tiny_path = OUT / "profile_avatar_98px_check.png"
    else:
        main_path = OUT / "profile_avatar_icon_only.png"
        preview_path = OUT / "profile_avatar_icon_only_circle_preview.png"
        tiny_path = OUT / "profile_avatar_icon_only_98px.png"

    img.save(main_path, format="PNG", optimize=True)
    circle_preview(img).save(preview_path, format="PNG", optimize=True)
    img.resize((98, 98), Image.Resampling.LANCZOS).save(tiny_path, format="PNG", optimize=True)

    for p in (main_path, preview_path, tiny_path):
        print(f"{p.name}\t{p.stat().st_size}B\t{Image.open(p).size}")


if __name__ == "__main__":
    main()
