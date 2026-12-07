#!/usr/bin/env python3
"""小秘書 · YouTube 個人資料相片（純幾何／PIL，非 AI）。

與國際視野地球鏡頭分軌；暖色秘書／整理感圖示。
規格：≥98×98、靜態 PNG、<4MB。預設 800×800。
用法（OUT 根）：
  python3 ops/assets/channel/xiaomishu/make_profile_avatar.py
  python3 ops/assets/channel/xiaomishu/make_profile_avatar.py --with-text
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
SIZE = 800
BG = (24, 20, 30)
PAPER = (248, 242, 234)
PAPER_EDGE = (200, 188, 172)
ROSE = (188, 128, 148)
ROSE_SOFT = (140, 95, 118)
INK = (42, 36, 48)
INK_SOFT = (88, 78, 98)
GOLD = (212, 178, 118)
FONT_PATH = "/System/Library/Fonts/PingFang.ttc"


def _font(size: int, *, bold: bool = False):
    idx = 1 if bold else 0
    for try_idx in (idx, 0, 1, 2, 3):
        try:
            return ImageFont.truetype(FONT_PATH, size, index=try_idx)
        except OSError:
            continue
    return ImageFont.truetype("/Library/Fonts/Arial Unicode.ttf", size)


def _round_rect(
    d: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    radius: int,
    *,
    fill=None,
    outline=None,
    width: int = 1,
) -> None:
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _draw_secretary_clipboard(d: ImageDraw.ImageDraw, cx: int, cy: int, scale: float = 1.0) -> None:
    """剪貼板＋三行整理線＋小圓點（口播／秘書）。"""
    s = scale
    pw, ph = int(280 * s), int(360 * s)
    x0, y0 = cx - pw // 2, cy - ph // 2 + int(24 * s)
    clip_w, clip_h = int(72 * s), int(36 * s)
    clip_x0 = cx - clip_w // 2
    clip_y0 = y0 - clip_h + int(6 * s)
    _round_rect(d, (clip_x0, clip_y0, clip_x0 + clip_w, clip_y0 + clip_h), int(10 * s), fill=GOLD, outline=PAPER_EDGE, width=max(2, int(3 * s)))
    hole_r = int(9 * s)
    d.ellipse(
        (cx - hole_r, clip_y0 + int(14 * s) - hole_r, cx + hole_r, clip_y0 + int(14 * s) + hole_r),
        fill=INK_SOFT,
    )

    _round_rect(
        d,
        (x0, y0, x0 + pw, y0 + ph),
        int(28 * s),
        fill=PAPER,
        outline=ROSE_SOFT,
        width=max(3, int(5 * s)),
    )

    line_y0 = y0 + int(72 * s)
    line_h = max(2, int(8 * s))
    gap = int(36 * s)
    margin = int(44 * s)
    for i, width_frac in enumerate((1.0, 0.82, 0.68)):
        ly = line_y0 + i * gap
        lw = int((pw - 2 * margin) * width_frac)
        d.rounded_rectangle(
            (x0 + margin, ly, x0 + margin + lw, ly + line_h),
            radius=line_h // 2,
            fill=ROSE_SOFT if i == 0 else PAPER_EDGE,
        )

    check_r = int(46 * s)
    check_cy = y0 + ph - int(88 * s)
    check_cx = cx + int(72 * s)
    d.ellipse(
        (check_cx - check_r, check_cy - check_r, check_cx + check_r, check_cy + check_r),
        fill=ROSE,
        outline=INK_SOFT,
        width=max(2, int(4 * s)),
    )
    tick_w = max(3, int(7 * s))
    d.line(
        (
            check_cx - int(22 * s),
            check_cy + int(2 * s),
            check_cx - int(4 * s),
            check_cy + int(22 * s),
            check_cx + int(26 * s),
            check_cy - int(20 * s),
        ),
        fill=PAPER,
        width=tick_w,
        joint="curve",
    )

    mic_r = int(28 * s)
    mic_cx, mic_cy = cx - int(98 * s), y0 + ph - int(78 * s)
    d.ellipse(
        (mic_cx - mic_r, mic_cy - mic_r, mic_cx + mic_r, mic_cy + mic_r),
        fill=INK,
        outline=GOLD,
        width=max(2, int(4 * s)),
    )
    d.ellipse(
        (mic_cx - int(10 * s), mic_cy - int(14 * s), mic_cx + int(10 * s), mic_cy + int(8 * s)),
        fill=ROSE,
    )


def render(*, with_text: bool) -> Image.Image:
    img = Image.new("RGB", (SIZE, SIZE), BG)
    d = ImageDraw.Draw(img)
    cx = cy = SIZE // 2

    # 外圈柔光（區隔國際視野冷藍地球）
    ring_r = 368 if with_text else 372
    d.ellipse(
        (cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r),
        outline=ROSE_SOFT,
        width=6,
    )

    if with_text:
        icon_cy = cy - 42
        _draw_secretary_clipboard(d, cx, icon_cy, scale=0.92)
        font = _font(78, bold=True)
        text = "小秘書"
        bbox = d.textbbox((0, 0), text, font=font)
        tx = cx - (bbox[2] - bbox[0]) / 2 - bbox[0]
        ty = icon_cy + int(200) - bbox[1]
        for ox, oy in ((2, 2), (1, 0), (-1, 0), (0, 1)):
            d.text((tx + ox, ty + oy), text, font=font, fill=(12, 10, 16))
        d.text((tx, ty), text, font=font, fill=PAPER)
    else:
        _draw_secretary_clipboard(d, cx, cy, scale=1.0)

    return img


def circle_preview(src: Image.Image, bg=(36, 32, 42)) -> Image.Image:
    size = src.size[0]
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    rgba = src.convert("RGBA")
    rgba.putalpha(mask)
    out = Image.new("RGB", (size, size), bg)
    out.paste(rgba.convert("RGB"), (0, 0), rgba.split()[-1])
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="小秘書頻道 YouTube 頭像 PNG")
    ap.add_argument(
        "--with-text",
        action="store_true",
        help="圖示＋「小秘書」；預設純圖示（正式上傳建議）",
    )
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    img = render(with_text=args.with_text)
    if args.with_text:
        main_path = OUT / "profile_avatar.png"
        preview_path = OUT / "profile_avatar_circle_preview.png"
        tiny_path = OUT / "profile_avatar_98px.png"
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