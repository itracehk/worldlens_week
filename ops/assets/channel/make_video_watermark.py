#!/usr/bin/env python3
"""國際視野 · YouTube 影片浮水印（純幾何／PIL，透明底）。

規格：建議 150×150、靜態 PNG、<1MB；播放器右下角。
用法：
  python3 ops/assets/channel/make_video_watermark.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent
SIZE = 150
# 先畫大圖再縮，線條較乾淨
HIRES = 600
RING = (120, 190, 220, 255)
RING_SOFT = (70, 120, 150, 230)
INK = (245, 248, 252, 255)
ACCENT = (160, 220, 245, 255)


def _draw_globe_lens(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int) -> None:
    scale = r / 270
    outer_pad = max(4, int(18 * scale))
    ring_w = max(2, int(14 * scale))
    soft_w = max(1, int(3 * scale))
    globe_w = max(2, int(6 * scale))

    d.ellipse(
        (cx - r - outer_pad, cy - r - outer_pad, cx + r + outer_pad, cy + r + outer_pad),
        outline=RING,
        width=ring_w,
    )
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=RING_SOFT, width=soft_w)

    pad = max(8, int(32 * scale))
    d.ellipse(
        (cx - r + pad, cy - r + pad, cx + r - pad, cy + r - pad),
        outline=RING,
        width=globe_w,
    )

    for frac in (0.38, 0.68, 1.0):
        w = int((r - pad) * frac)
        d.ellipse(
            (cx - w, cy - r + pad, cx + w, cy + r - pad),
            outline=RING_SOFT,
            width=soft_w,
        )

    equator = r - max(10, int(40 * scale))
    band = max(4, int(24 * scale))
    for dy, rx in (
        (0, equator),
        (-int(r * 0.37), int(equator * 0.82)),
        (int(r * 0.37), int(equator * 0.82)),
    ):
        d.ellipse(
            (cx - rx, cy + dy - band, cx + rx, cy + dy + band),
            outline=RING_SOFT,
            width=soft_w,
        )

    pupil = max(8, int(58 * scale))
    accent_w = max(2, int(7 * scale))
    d.ellipse(
        (cx - pupil - accent_w * 2, cy - pupil - accent_w * 2,
         cx + pupil + accent_w * 2, cy + pupil + accent_w * 2),
        outline=ACCENT,
        width=accent_w,
    )
    d.ellipse((cx - pupil, cy - pupil, cx + pupil, cy + pupil), fill=RING)
    hx = max(2, int(18 * scale))
    d.ellipse((cx - hx, cy - int(30 * scale), cx - hx // 3, cy - int(12 * scale)), fill=INK)


def render(size: int = SIZE) -> Image.Image:
    hi = Image.new("RGBA", (HIRES, HIRES), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)
    cx = cy = HIRES // 2
    # 略留邊，避免圓被裁
    r = int(HIRES * 0.38)
    _draw_globe_lens(d, cx, cy, r)
    return hi.resize((size, size), Image.Resampling.LANCZOS)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    img = render(SIZE)
    path = OUT / "video_watermark.png"
    img.save(path, format="PNG", optimize=True)
    assert path.stat().st_size < 1024 * 1024
    # 深底預覽（實際播放器多半是深色）
    preview = Image.new("RGB", (SIZE, SIZE), (20, 22, 28))
    preview.paste(img.convert("RGB"), (0, 0), img.split()[-1])
    prev_path = OUT / "video_watermark_on_dark_preview.png"
    preview.save(prev_path, format="PNG", optimize=True)
    for p in (path, prev_path):
        print(f"{p.name}\t{p.stat().st_size}B\t{Image.open(p).size}")


if __name__ == "__main__":
    main()
