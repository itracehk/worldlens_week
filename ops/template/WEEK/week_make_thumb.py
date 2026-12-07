#!/usr/bin/env python3
"""匯報封面｜1280×720 橫幅（feed 可讀）。

硬：禁把 preview_*_hero／結尾備忘幀當封面（字密＋日曆＝手機醜）。
版面：左大圓頭｜右「名｜國際視野匯報」或雙拍短標（禁「的一週」｜BANNED_WORDS §H）。
雙拍硬：≠ 快訊 Shorts 大標（例禁再撞「復出與拒收」「合併與身價」）；匯報自有刀口。
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
OPS = PKG.parents[1]
W, H = 1280, 720


def font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in (
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
    ):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size, index=0)
            except Exception:
                pass
    return ImageFont.load_default()


def circ(path: Path, size: int) -> Image.Image:
    im = Image.open(path).convert("RGB")
    s = min(im.size)
    l, t = (im.width - s) // 2, (im.height - s) // 2
    im = im.crop((l, t, l + s, t + s)).resize((size, size), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size - 1, size - 1], fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, (0, 0))
    out.putalpha(mask)
    # gold ring
    ring = Image.new("RGBA", (size + 16, size + 16), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    rd.ellipse([0, 0, size + 15, size + 15], outline=(245, 210, 120, 255), width=6)
    ring.paste(out, (8, 8), out)
    return ring


def make(
    *,
    portrait: Path,
    title: str,
    beat: str,
    out: Path,
) -> Path:
    im = Image.new("RGB", (W, H), (12, 16, 22))
    d = ImageDraw.Draw(im)
    # soft vignette blocks
    d.rectangle([0, 0, W // 2, H], fill=(18, 24, 32))
    d.rectangle([W // 2, 0, W, H], fill=(10, 12, 16))

    face = circ(portrait, 420)
    fx, fy = 72, (H - face.height) // 2
    im.paste(face, (fx, fy), face)

    f_title = font(96)
    f_beat = font(52)
    f_tag = font(36)

    tx = 560
    # eyebrow
    d.text((tx, 168), "匯報", font=f_tag, fill=(180, 190, 200))
    # title
    tb = d.textbbox((0, 0), title, font=f_title)
    tw = tb[2] - tb[0]
    d.text((tx, 220), title, font=f_title, fill=(250, 250, 248))
    # gold rule｜與標題同寬
    y_rule = 220 + (tb[3] - tb[1]) + 28
    d.rectangle([tx, y_rule, tx + max(tw, 1), y_rule + 5], fill=(245, 210, 120))
    # dual beat
    d.text((tx, y_rule + 36), beat, font=f_beat, fill=(245, 210, 120))

    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, "JPEG", quality=92, optimize=True)
    return out


def main() -> None:
    import sys

    sys.path.insert(0, str(OUT / "ops"))
    from product_prompt_gate import require_online  # noqa: WPS433

    require_online("匯報")
    ap = argparse.ArgumentParser(description="匯報封面｜禁 hero 結尾幀")
    ap.add_argument("--portrait", required=True, type=Path)
    ap.add_argument("--title", required=True, help="例：馬斯克｜國際視野匯報（禁××的一週）")
    ap.add_argument("--beat", required=True, help="體面雙拍｜匯報自有刀｜例：算力與門口｜禁撞快訊大標")
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    if not args.portrait.is_file():
        raise SystemExit(f"缺頭像 {args.portrait}")
    path = make(
        portrait=args.portrait,
        title=args.title.strip(),
        beat=args.beat.strip(),
        out=args.out,
    )
    print("DONE", path, path.stat().st_size)


if __name__ == "__main__":
    main()
