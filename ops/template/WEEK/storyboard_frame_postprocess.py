#!/usr/bin/env python3
"""匯報分鏡靜幀後處理｜OpenArt 盤＝真透明 PNG（預設）／可選烤死奶油 JPEG（舊）。

預設（硬）：`apply_alpha_plate` → `shot_XX.png` RGBA；奶油底僅 compose 背景板 `#F6F3EC`。
舊路：`apply_cream_fill` → `shot_XX.jpg`（僅 `WEEK_STORYBOARD_CREAM_FILL=1` 且 `ALPHA_PLATE=0`）。

環境：
  WEEK_STORYBOARD_ALPHA_PLATE=1（預設）｜0 關
  WEEK_STORYBOARD_CREAM_FILL=1  → 烤死底（禁與 ALPHA 同開）
  WEEK_STORYBOARD_CHROMA_THRESH → 色鍵色鍵閾值（預設 28）
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any


CREAM_RGB = (0xF6, 0xF3, 0xEC)


def alpha_plate_enabled() -> bool:
    raw = (os.environ.get("WEEK_STORYBOARD_ALPHA_PLATE") or "1").strip().lower()
    return raw not in ("0", "false", "no", "off")


def cream_fill_enabled() -> bool:
    if alpha_plate_enabled():
        return False
    raw = (os.environ.get("WEEK_STORYBOARD_CREAM_FILL") or "0").strip().lower()
    return raw in ("1", "true", "yes", "on")


def _chroma_thresh() -> int:
    raw = (os.environ.get("WEEK_STORYBOARD_CHROMA_THRESH") or "28").strip()
    try:
        return max(8, min(int(raw), 80))
    except ValueError:
        return 28


def _alpha_useful(path: Path) -> bool:
    from PIL import Image
    import numpy as np

    im = Image.open(path)
    if "A" not in im.mode:
        return False
    a = np.asarray(im.convert("RGBA"))[:, :, 3]
    return float((a < 16).mean()) >= 0.05


def _near_bg_to_rgba(src: Path, *, thresh: int) -> Any:
    from PIL import Image
    import numpy as np

    im = Image.open(src).convert("RGBA")
    arr = np.asarray(im).astype("int16")
    rgb = arr[:, :, :3]
    cream = np.array(CREAM_RGB, dtype="int16")
    white = np.array([255, 255, 255], dtype="int16")
    d_cream = np.max(np.abs(rgb - cream), axis=2)
    d_white = np.max(np.abs(rgb - white), axis=2)
    mask = (d_cream <= thresh) | (d_white <= thresh)
    h, w = mask.shape
    corners = [rgb[2, 2], rgb[2, w - 3], rgb[h - 3, 2], rgb[h - 3, w - 3]]
    corner_stack = np.array(corners, dtype="int16")
    corner_mean = np.mean(corner_stack, axis=0)
    d_corner = np.max(np.abs(rgb - corner_mean.astype("int16")), axis=2)
    # 四角同色／近奶油／近白 → 整面單色底可鍵（含 OpenArt 灰米色邊框）
    corner_spread = float(np.max(np.std(corner_stack, axis=0)))
    near_cream = float(np.mean([np.max(np.abs(c - cream)) for c in corners])) < 40
    near_white = float(np.mean([np.max(np.abs(c - white)) for c in corners])) < 40
    uniform_backdrop = corner_spread < 14.0
    if near_cream or near_white or uniform_backdrop:
        mask = mask | (d_corner <= max(thresh, 36))
    out = arr.astype("uint8").copy()
    out[:, :, 3] = np.where(mask, 0, 255).astype("uint8")
    return Image.fromarray(out, "RGBA"), float(mask.mean())


def apply_alpha_plate(dest: Path) -> dict[str, Any]:
    """圖層 1：保留／推算 alpha → PNG（可分割重用）。"""
    from PIL import Image

    if not dest.is_file():
        return {"ok": False, "error": "missing_file", "dest": str(dest)}
    png = dest if dest.suffix.lower() == ".png" else dest.with_suffix(".png")
    thresh = _chroma_thresh()
    path_kind = "native_rgba" if _alpha_useful(dest) else "chroma_fallback"
    keyed_pct = 0.0
    if path_kind == "native_rgba":
        fg = Image.open(dest).convert("RGBA")
    else:
        fg, keyed_pct = _near_bg_to_rgba(dest, thresh=thresh)
    tmp = png.with_name(f"{png.stem}.alpha_plate.tmp.png")
    fg.save(tmp, "PNG", optimize=True)
    tmp.replace(png)
    if dest.resolve() != png.resolve() and dest.is_file():
        dest.unlink()
    return {
        "ok": True,
        "dest": str(png),
        "path": path_kind,
        "keyed_pct": round(100.0 * keyed_pct, 2) if path_kind == "chroma_fallback" else 0.0,
        "alpha_plate": True,
        "thresh": thresh,
    }


def apply_cream_fill(dest: Path) -> dict[str, Any]:
    """就地把 dest 變成填 #F6F3EC 的 JPEG（給 shot_XX.jpg）。"""
    from PIL import Image

    if not cream_fill_enabled():
        return {"ok": True, "skipped": True, "reason": "WEEK_STORYBOARD_CREAM_FILL=0"}
    if not dest.is_file():
        return {"ok": False, "error": "missing_file", "dest": str(dest)}

    thresh = _chroma_thresh()
    path_kind = "native_rgba" if _alpha_useful(dest) else "chroma_fallback"
    keyed_pct = 0.0
    if path_kind == "native_rgba":
        fg = Image.open(dest).convert("RGBA")
    else:
        fg, keyed_pct = _near_bg_to_rgba(dest, thresh=thresh)
    bg = Image.new("RGBA", fg.size, (*CREAM_RGB, 255))
    comp = Image.alpha_composite(bg, fg).convert("RGB")

    # 一律寫 JPEG 給成片工人（shot_XX.jpg）
    out = dest if dest.suffix.lower() in {".jpg", ".jpeg"} else dest.with_suffix(".jpg")
    if out != dest and dest.is_file():
        # dest 若是 png：填色後寫 jpg，保留原檔名契約由呼叫端決定
        pass
    tmp = out.with_name(f"{out.stem}.cream_fill.tmp.jpg")
    comp.save(tmp, "JPEG", quality=92)
    tmp.replace(out)
    return {
        "ok": True,
        "dest": str(out),
        "path": path_kind,
        "keyed_pct": round(100.0 * keyed_pct, 2) if path_kind == "chroma_fallback" else 0.0,
        "fill": "#F6F3EC",
        "thresh": thresh,
    }
