#!/usr/bin/env python3
"""匯報 plate 佈局｜程式繪字（替代 OpenArt 燒 credits）。

schema：`worldlens.plate_layout/v1`
字級／色／字型／間距＝`plate_layout.config.json`（禁 hardcode）

用法：
  # 單檔
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_plate_layout.py \\
    --layout path/to/plate_layout.v1.json --out path/to/plate.png
  # 工人｜本集全鏡只重渲（讀已有 layout｜$0｜禁 Vertex）
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_plate_layout.py \\
    --slug <產品ID> --render-shots
  # 單鏡
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_plate_layout.py \\
    --slug <產品ID> --render-shot N
"""
from __future__ import annotations

import argparse
import json
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

SCHEMA = "worldlens.plate_layout/v1"
_CONFIG_NAME = "plate_layout.config.json"

# 僅缺 config 時的最後後備（正本＝config）
_FALLBACK = {
    "canvas": {"w": 1920, "h": 1080, "bg": "#F6F3EC"},
    "colors": {
        "ink": "#1C2430",
        "muted": "#5A6470",
        "accent": "#244878",
        "bar": "#466E96",
        "card": "#FFFFFF",
        "card_outline": "#DCD6CC",
        "bar_track": "#E6EAEE",
        "step_fill": "#ECF2F8",
    },
    "fonts": {
        "candidates": [
            {"path": "/System/Library/Fonts/PingFang.ttc", "index": 1},
            {"path": "/System/Library/Fonts/PingFang.ttc", "index": 2},
            {"path": "/System/Library/Fonts/PingFang.ttc", "index": 0},
        ],
        "sizes": {
            "title": 72,
            "bullet": 52,
            "label": 46,
            "note": 42,
            "footer": 32,
        },
    },
    "layout": {
        "margin_x": 80,
        "safe_bottom": 100,
        "footer_h": 44,
        "title_line_h": 84,
        "bullet_line_h": 62,
        "bullet_gap": 4,
        "after_title_gap": 6,
        "after_bullets_gap": 10,
        "title_y": 40,
        "content_pad_bottom": 16,
        "chart": {
            "card_pad": 12,
            "card_radius": 24,
            "card_outline_w": 2,
            "inner_pad": 8,
            "top_pad": 28,
            "min_h": 120,
            "min_block_h": 160,
        },
        "keywords": {
            "title_after_gap": 10,
            "bullet_after_gap": 8,
            "chart_card_extra_w": 24,
            "chart_before_gap": 20,
            "chart_min_h": 220,
            "chart_min_h_no_card": 200,
            "bar_stack_top_pad": 28,
            "footer_y_offset": 8,
            "text_overlay_pad": 4,
            "text_overlay_min_h": 32,
            "inner_w_trim": 16,
        },
        "bars": {
            "row_h_min": 72,
            "row_h_max": 128,
            "bar_h": 36,
            "gap": 16,
            "note_col_w": 240,
            "note_col_frac_max": 0.28,
            "left_col_frac_min": 0.58,
            "label_col_frac": 0.3,
            "label_col_frac_max": 0.42,
            "label_col_frac_min": 0.22,
            "label_budget_frac": 0.38,
            "label_pad": 12,
            "note_pad": 8,
            "bar_min_w": 72,
            "bar_min_w_plate": 120,
            "fill_min_w": 8,
            "bar_radius": 10,
            "row_pad_y": 12,
            "row_inner_pad": 8,
            "label_line_h": 52,
            "note_line_h": 52,
            "label_lines_max": 2,
            "note_lines_max": 2,
            "row_gap_lines": 2,
            "row_gap": 0,
        },
        "two_col": {"label_line_h": 52, "note_line_h": 46},
        "steps": {"label_line_h": 52, "note_line_h": 46},
    },
}


def _week_dir() -> Path:
    return Path(__file__).resolve().parent


def _hex_rgb(hex_rgb: str, fallback: tuple[int, int, int]) -> tuple[int, int, int]:
    h = (hex_rgb or "").strip().lstrip("#")
    if len(h) != 6:
        return fallback
    try:
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except ValueError:
        return fallback


@lru_cache(maxsize=1)
def load_plate_config() -> dict[str, Any]:
    p = _week_dir() / _CONFIG_NAME
    if not p.is_file():
        print(f"WARN｜缺 {_CONFIG_NAME}｜用內建後備", file=sys.stderr)
        return json.loads(json.dumps(_FALLBACK))
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"WARN｜讀 {_CONFIG_NAME} 失敗：{exc}｜用內建後備", file=sys.stderr)
        return json.loads(json.dumps(_FALLBACK))
    if not isinstance(raw, dict):
        return json.loads(json.dumps(_FALLBACK))
    # 淺合併：缺鍵用後備
    out = json.loads(json.dumps(_FALLBACK))
    for k, v in raw.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k].update(v)
        else:
            out[k] = v
    # nested fonts.sizes / layout.bars
    if isinstance(raw.get("fonts"), dict):
        fs = raw["fonts"]
        if isinstance(fs.get("sizes"), dict):
            out["fonts"]["sizes"].update(fs["sizes"])
        if isinstance(fs.get("candidates"), list) and fs["candidates"]:
            out["fonts"]["candidates"] = fs["candidates"]
    if isinstance(raw.get("layout"), dict):
        lay = raw["layout"]
        for sub in ("bars", "two_col", "steps", "chart", "keywords"):
            if isinstance(lay.get(sub), dict):
                out["layout"].setdefault(sub, {}).update(lay[sub])
    return out


def bars_row_gap(bars_cfg: dict[str, Any] | None = None) -> int:
    """列與列之間空白（預設 2 行高）。"""
    bars_cfg = bars_cfg if bars_cfg is not None else (_cfg_layout().get("bars") or {})
    fixed = int(bars_cfg.get("row_gap") or 0)
    if fixed > 0:
        return fixed
    lines = float(bars_cfg.get("row_gap_lines") or 2)
    lh = int(bars_cfg.get("label_line_h") or 46)
    return max(8, int(lines * lh))


def bar_column_widths(
    inner_w: int,
    bars_cfg: dict[str, Any] | None = None,
    *,
    label: str = "",
    note: str = "",
    font_label: ImageFont.ImageFont | None = None,
    font_note: ImageFont.ImageFont | None = None,
    plate_static: bool = False,
) -> dict[str, int]:
    """長條三欄寬度（layout.bars｜正本 plate_layout.config.json）。"""
    bars_cfg = bars_cfg if bars_cfg is not None else (_cfg_layout().get("bars") or {})
    gap = int(bars_cfg.get("gap") or 16)
    note_frac_max = float(bars_cfg.get("note_col_frac_max") or 0.28)
    left_frac_min = float(bars_cfg.get("left_col_frac_min") or 0.58)
    label_col_frac = float(bars_cfg.get("label_col_frac") or 0.3)
    label_frac_max = float(bars_cfg.get("label_col_frac_max") or 0.42)
    label_frac_min = float(bars_cfg.get("label_col_frac_min") or 0.22)
    label_budget_frac = float(bars_cfg.get("label_budget_frac") or 0.38)
    label_pad = int(bars_cfg.get("label_pad") or 12)
    note_pad = int(bars_cfg.get("note_pad") or 8)
    bar_min = int(
        bars_cfg.get("bar_min_w_plate" if plate_static else "bar_min_w") or (120 if plate_static else 72)
    )

    note_col_w = min(int(bars_cfg.get("note_col_w") or 260), int(inner_w * note_frac_max))
    left_budget = max(int(inner_w * left_frac_min), inner_w - note_col_w - gap)

    if plate_static or not (label and font_label):
        label_col_w = int(left_budget * label_col_frac)
        bar_max_w = max(bar_min, left_budget - label_col_w - gap)
        return {
            "gap": gap,
            "label_col_w": label_col_w,
            "bar_max_w": bar_max_w,
            "note_col_w": note_col_w,
            "left_budget": left_budget,
        }

    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    label_max_w = int(left_budget * max(label_budget_frac, label_col_frac))
    label_lines_max = int(bars_cfg.get("label_lines_max") or 2)
    note_lines_max = int(bars_cfg.get("note_lines_max") or 2)
    label_lines = _wrap(probe, label, font_label, label_max_w)[:label_lines_max]
    label_need = max(
        (int(probe.textlength(ln, font=font_label)) for ln in label_lines),
        default=0,
    )
    label_col_w = min(
        int(left_budget * label_frac_max),
        max(int(left_budget * label_frac_min), label_need + label_pad),
    )
    if note and font_note:
        note_lines = _wrap(probe, note, font_note, note_col_w)[:note_lines_max]
        if note_lines:
            note_need = max(int(probe.textlength(ln, font=font_note)) for ln in note_lines) + note_pad
            note_col_w = min(max(note_col_w, note_need), int(inner_w * note_frac_max))
    bar_max_w = max(bar_min, left_budget - label_col_w - gap)
    if label_col_w + gap + bar_max_w + gap + note_col_w > inner_w:
        bar_max_w = max(bar_min, inner_w - label_col_w - note_col_w - gap * 2)
    return {
        "gap": gap,
        "label_col_w": label_col_w,
        "bar_max_w": bar_max_w,
        "note_col_w": note_col_w,
        "left_budget": left_budget,
    }


def _cfg_sizes() -> dict[str, int]:
    sizes = (load_plate_config().get("fonts") or {}).get("sizes") or {}
    return {k: int(sizes.get(k, _FALLBACK["fonts"]["sizes"][k])) for k in _FALLBACK["fonts"]["sizes"]}


def _cfg_layout() -> dict[str, Any]:
    return load_plate_config().get("layout") or _FALLBACK["layout"]


def _cfg_colors() -> dict[str, tuple[int, int, int]]:
    c = load_plate_config().get("colors") or {}
    fb = _FALLBACK["colors"]
    return {
        "ink": _hex_rgb(str(c.get("ink") or fb["ink"]), (28, 36, 48)),
        "muted": _hex_rgb(str(c.get("muted") or fb["muted"]), (90, 100, 112)),
        "accent": _hex_rgb(str(c.get("accent") or fb["accent"]), (36, 72, 120)),
        "bar": _hex_rgb(str(c.get("bar") or fb["bar"]), (70, 110, 150)),
        "card": _hex_rgb(str(c.get("card") or fb["card"]), (255, 255, 255)),
        "card_outline": _hex_rgb(
            str(c.get("card_outline") or fb["card_outline"]), (220, 214, 204)
        ),
        "bar_track": _hex_rgb(str(c.get("bar_track") or fb["bar_track"]), (230, 234, 238)),
        "step_fill": _hex_rgb(str(c.get("step_fill") or fb["step_fill"]), (236, 242, 248)),
    }


def _cfg_canvas() -> tuple[int, int, tuple[int, int, int]]:
    c = load_plate_config().get("canvas") or _FALLBACK["canvas"]
    w = int(c.get("w") or 1920)
    h = int(c.get("h") or 1080)
    bg = _hex_rgb(str(c.get("bg") or "#F6F3EC"), (246, 243, 236))
    return w, h, bg


def plate_transparent(layout: dict[str, Any] | None = None) -> bool:
    """透明底 plate（合成 mp4 疊字）；layout.transparent 優先，其次 config.canvas.transparent。"""
    if isinstance(layout, dict) and layout.get("transparent") is True:
        return True
    c = (load_plate_config().get("canvas") or {})
    return bool(c.get("transparent"))


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    cands = (load_plate_config().get("fonts") or {}).get("candidates") or []
    for row in cands:
        if not isinstance(row, dict):
            continue
        path = str(row.get("path") or "").strip()
        if not path:
            continue
        p = Path(path)
        if not p.is_file():
            continue
        index = row.get("index", None)
        try:
            if index is None:
                return ImageFont.truetype(str(p), size=size)
            return ImageFont.truetype(str(p), size=size, index=int(index))
        except OSError:
            continue
    return ImageFont.load_default()


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_w: int) -> list[str]:
    text = (text or "").replace("\n", " ").strip()
    if not text:
        return []
    lines: list[str] = []
    buf = ""
    for ch in text:
        trial = buf + ch
        if draw.textlength(trial, font=font) <= max_w:
            buf = trial
        else:
            if buf:
                lines.append(buf)
            buf = ch
    if buf:
        lines.append(buf)
    return lines


def _font_line_stride(
    draw: ImageDraw.ImageDraw,
    font: ImageFont.ImageFont,
    configured: int,
) -> int:
    """單行步進：至少涵蓋字型 bbox，避免 note 字級 > note_line_h 時裁切第二行。"""
    _x0, y0, _x1, y1 = draw.textbbox((0, 0), "國gy", font=font)
    return max(int(configured), y1 - y0 + 8)


def _lines_block_h(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    font: ImageFont.ImageFont,
    configured_line_h: int,
) -> int:
    if not lines:
        return 0
    stride = _font_line_stride(draw, font, configured_line_h)
    return len(lines) * stride


def normalize_layout(raw: dict[str, Any]) -> dict[str, Any]:
    w, h, bg = _cfg_canvas()
    bg_hex = "#%02X%02X%02X" % bg
    data = dict(raw) if isinstance(raw, dict) else {}
    data["schema"] = SCHEMA
    data.setdefault("canvas", {"w": w, "h": h, "bg": bg_hex})
    title = str(data.get("title") or "").strip() or "（無標題）"
    bullets = data.get("bullets")
    if not isinstance(bullets, list):
        bullets = []
    bullets = [str(b).strip() for b in bullets if str(b).strip()][:5]
    while len(bullets) < 3:
        bullets.append("")
    chart = data.get("chart") if isinstance(data.get("chart"), dict) else {}
    kind = str(chart.get("kind") or "bars").strip().lower()
    if kind not in ("bars", "steps", "two_col", "none"):
        kind = "bars"
    items_in = chart.get("items") if isinstance(chart.get("items"), list) else []
    items: list[dict[str, Any]] = []
    for it in items_in[:6]:
        if not isinstance(it, dict):
            continue
        label = str(it.get("label") or "").strip()
        if not label:
            continue
        try:
            value = float(it.get("value") if it.get("value") is not None else 0.5)
        except (TypeError, ValueError):
            value = 0.5
        value = max(0.0, min(1.0, value))
        items.append(
            {
                "label": label,
                "value": value,
                "note": str(it.get("note") or "").strip(),
            }
        )
    return {
        "schema": SCHEMA,
        "id": data.get("id"),
        "name": str(data.get("name") or "").strip(),
        "title": title,
        "bullets": [b for b in bullets if b][:5],
        "chart": {"kind": kind, "items": items},
        "footer": str(data.get("footer") or "").strip(),
        "canvas": {"w": w, "h": h, "bg": bg_hex},
    }


def _fit_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.ImageFont,
    max_w: int,
) -> str:
    text = (text or "").strip()
    if not text:
        return ""
    if draw.textlength(text, font=font) <= max_w:
        return text
    ell = "…"
    while text and draw.textlength(text + ell, font=font) > max_w:
        text = text[:-1]
    return (text + ell) if text else ell


def render_plate(layout: dict[str, Any]) -> Image.Image:
    lay = normalize_layout(layout)
    w, h, bg = _cfg_canvas()
    transparent = plate_transparent(lay)
    colors = _cfg_colors()
    sizes = _cfg_sizes()
    L = _cfg_layout()
    bars_cfg = L.get("bars") or {}
    two_cfg = L.get("two_col") or {}
    steps_cfg = L.get("steps") or {}

    if transparent:
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    else:
        img = Image.new("RGB", (w, h), bg)
    draw = ImageDraw.Draw(img)

    font_title = _font(sizes["title"])
    font_bullet = _font(sizes["bullet"])
    font_label = _font(sizes["label"])
    font_note = _font(sizes["note"])
    font_foot = _font(sizes["footer"])

    margin_x = int(L.get("margin_x") or 80)
    safe_bottom = int(L.get("safe_bottom") or 100)
    footer_h = int(L.get("footer_h") or 44)
    content_pad_bottom = int(L.get("content_pad_bottom") or 16)
    content_bottom = h - safe_bottom - footer_h - content_pad_bottom
    title_line_h = int(L.get("title_line_h") or 84)
    bullet_line_h = int(L.get("bullet_line_h") or 62)
    bullet_gap = int(L.get("bullet_gap") or 4)
    after_title_gap = int(L.get("after_title_gap") or 6)
    after_bullets_gap = int(L.get("after_bullets_gap") or 10)
    chart_cfg = L.get("chart") or {}
    card_pad = int(chart_cfg.get("card_pad") or 12)
    card_radius = int(chart_cfg.get("card_radius") or 24)
    card_outline_w = int(chart_cfg.get("card_outline_w") or 2)
    chart_inner_pad = int(chart_cfg.get("inner_pad") or 8)
    chart_top_pad = int(chart_cfg.get("top_pad") or 28)
    chart_min_h = int(chart_cfg.get("min_h") or 120)
    chart_min_block = int(chart_cfg.get("min_block_h") or 160)

    y = int(L.get("title_y") or 40)
    max_text_w = w - margin_x * 2

    for line in _wrap(draw, lay["title"], font_title, max_text_w)[:2]:
        draw.text((margin_x, y), line, font=font_title, fill=colors["ink"])
        y += title_line_h
    y += after_title_gap

    for i, b in enumerate(lay["bullets"][:3]):
        prefix = ("①", "②", "③")[i] if not b[:1] in "①②③" else ""
        text = f"{prefix}{b}" if prefix and not b.startswith(("①", "②", "③")) else b
        for line in _wrap(draw, text, font_bullet, max_text_w)[:2]:
            draw.text((margin_x, y), line, font=font_bullet, fill=colors["accent"])
            y += bullet_line_h
        y += bullet_gap

    y += after_bullets_gap
    chart = lay["chart"]
    kind = chart["kind"]
    items = chart["items"]
    chart_top = y
    chart_bottom = max(chart_top + chart_min_block, content_bottom)
    chart_h = max(chart_min_h, chart_bottom - chart_top)
    card_right = w - margin_x + card_pad

    if kind != "none" and items:
        if not transparent:
            draw.rounded_rectangle(
                (margin_x - card_pad, chart_top - card_pad, card_right, chart_bottom),
                radius=card_radius,
                fill=colors["card"],
                outline=colors["card_outline"],
                width=card_outline_w,
            )
        else:
            chart_bottom = chart_top + chart_min_block
            chart_h = max(chart_min_h, chart_bottom - chart_top)
        inner_left = margin_x + chart_inner_pad
        inner_right = w - margin_x - chart_inner_pad
        inner_w = inner_right - inner_left

        if kind == "two_col":
            col_w = (inner_w - 40) // 2
            lab_h = int(two_cfg.get("label_line_h") or 52)
            note_h = int(two_cfg.get("note_line_h") or 46)
            for i, it in enumerate(items[:4]):
                col = i % 2
                row = i // 2
                x0 = inner_left + col * (col_w + 40)
                y0 = chart_top + 24 + row * (chart_h // 2)
                for line in _wrap(draw, it["label"], font_label, col_w)[:2]:
                    draw.text((x0, y0), line, font=font_label, fill=colors["ink"])
                    y0 += lab_h
                if it["note"]:
                    for line in _wrap(draw, it["note"], font_note, col_w)[:2]:
                        draw.text((x0, y0), line, font=font_note, fill=colors["muted"])
                        y0 += note_h
        elif kind == "steps":
            n = max(len(items), 1)
            gap = 28
            box_w = (inner_w - gap * (n - 1)) // n
            box_h = min(280, chart_h - 48)
            lab_h = int(steps_cfg.get("label_line_h") or 52)
            note_h = int(steps_cfg.get("note_line_h") or 46)
            for i, it in enumerate(items):
                x0 = inner_left + i * (box_w + gap)
                y0 = chart_top + 28
                if not transparent:
                    draw.rounded_rectangle(
                        (x0, y0, x0 + box_w, y0 + box_h),
                        radius=16,
                        fill=colors["step_fill"],
                        outline=colors["accent"],
                        width=2,
                    )
                draw.text((x0 + 20, y0 + 16), f"{i + 1}", font=font_title, fill=colors["accent"])
                ty = y0 + 100
                for line in _wrap(draw, it["label"], font_label, box_w - 40)[:4]:
                    draw.text((x0 + 20, ty), line, font=font_label, fill=colors["ink"])
                    ty += lab_h
                if it["note"]:
                    for line in _wrap(draw, it["note"], font_note, box_w - 40)[:2]:
                        draw.text((x0 + 20, ty + 8), line, font=font_note, fill=colors["muted"])
                        ty += note_h
                if i < n - 1:
                    ax = x0 + box_w + 4
                    ay = y0 + box_h // 2
                    draw.polygon(
                        [(ax, ay - 10), (ax + 16, ay), (ax, ay + 10)],
                        fill=colors["accent"],
                    )
        else:
            row_h_min = int(bars_cfg.get("row_h_min") or 72)
            bar_h = int(bars_cfg.get("bar_h") or 36)
            bar_radius = int(bars_cfg.get("bar_radius") or 10)
            row_inner = int(bars_cfg.get("row_inner_pad") or 8)
            lab_line_h = int(bars_cfg.get("label_line_h") or 52)
            note_line_h = int(bars_cfg.get("note_line_h") or 52)
            label_lines_max = int(bars_cfg.get("label_lines_max") or 2)
            note_lines_max = int(bars_cfg.get("note_lines_max") or 2)
            cols = bar_column_widths(inner_w, bars_cfg, plate_static=True)
            gap = cols["gap"]
            label_col_w = cols["label_col_w"]
            bar_max_w = cols["bar_max_w"]
            note_col_w = cols["note_col_w"]
            bx0 = inner_left + label_col_w + gap
            note_x = bx0 + bar_max_w + gap
            row_gap = bars_row_gap(bars_cfg)
            y_cursor = chart_top + chart_top_pad
            for it in items:
                label_lines = _wrap(draw, it["label"], font_label, label_col_w - 8)[
                    :label_lines_max
                ]
                note_lines = (
                    _wrap(draw, it["note"], font_note, note_col_w)[:note_lines_max]
                    if it.get("note")
                    else []
                )
                label_block = _lines_block_h(draw, label_lines, font_label, lab_line_h)
                note_block = _lines_block_h(draw, note_lines, font_note, note_line_h)
                text_block = max(label_block, note_block, bar_h)
                row_h = max(row_h_min, row_inner * 2 + text_block)
                y0 = y_cursor
                ly = y0 + row_inner
                label_stride = _font_line_stride(draw, font_label, lab_line_h)
                for ln in label_lines:
                    draw.text((inner_left, ly), ln, font=font_label, fill=colors["ink"])
                    ly += label_stride
                by = y0 + row_inner + (text_block - bar_h) // 2
                bw = max(8, int(bar_max_w * it["value"]))
                draw.rounded_rectangle(
                    (bx0, by, bx0 + bar_max_w, by + bar_h),
                    radius=bar_radius,
                    fill=colors["bar_track"],
                )
                draw.rounded_rectangle(
                    (bx0, by, bx0 + bw, by + bar_h),
                    radius=bar_radius,
                    fill=colors["bar"],
                )
                if note_lines:
                    ny = y0 + row_inner
                    note_stride = _font_line_stride(draw, font_note, note_line_h)
                    for nl in note_lines:
                        draw.text((note_x, ny), nl, font=font_note, fill=colors["muted"])
                        ny += note_stride
                y_cursor += row_h + row_gap

    foot = lay.get("footer") or ""
    if not transparent:
        draw.rectangle((0, h - safe_bottom, w, h), fill=bg)
    if foot:
        foot_y = h - safe_bottom - footer_h
        foot_txt = _fit_text(draw, foot, font_foot, max_text_w)
        draw.text((margin_x, foot_y), foot_txt, font=font_foot, fill=colors["muted"])
    return img


def save_plate(layout: dict[str, Any], out: Path) -> Path:
    from goods_write_archive import write_bytes  # noqa: WPS433

    img = render_plate(layout)
    buf = __import__("io").BytesIO()
    img.save(buf, format="PNG", optimize=True)
    write_bytes(out, buf.getvalue(), note="week_plate_layout")
    return out


def demo_layout() -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "id": 1,
        "name": "開場｜雙軌定案總覽",
        "title": "雙軌定案｜董事會裁示落地",
        "bullets": [
            "① 繼承協議本週落槌，五子席凍結",
            "② 信託條款改寫：防兒防女算計浮上檯面",
            "③ 對外體面不變，對內權力重切一刀",
        ],
        "chart": {
            "kind": "bars",
            "items": [
                {"label": "董事會裁示", "value": 0.95, "note": "已落地"},
                {"label": "信託改寫", "value": 0.7, "note": "進行中"},
                {"label": "公開口徑", "value": 0.4, "note": "僅體面詞"},
            ],
        },
        "footer": "階段進度 開場｜本階收束｜帶走兩件",
    }


def _goods_run(slug: str) -> Path:
    try:
        from path_core import OUT_ROOT  # noqa: WPS433

        root = Path(OUT_ROOT)
    except Exception:  # noqa: BLE001
        root = Path.cwd()
    return root / "goods" / "week" / slug.strip()


def render_shots_for_slug(slug: str, shot: int | None = None) -> int:
    """工人：$0 讀已有 plate_layout → 重渲 plate.png（禁 Vertex／禁 AI 逐鏡）。"""
    run = _goods_run(slug)
    pieces = run / "deliver" / "shot_pieces"
    if not pieces.is_dir():
        print(f"MISS｜shot_pieces {pieces}", file=sys.stderr)
        return 2
    dirs: list[Path]
    if shot and shot > 0:
        d = pieces / f"shot_{int(shot):02d}"
        dirs = [d] if d.is_dir() else []
    else:
        dirs = sorted(
            p for p in pieces.iterdir() if p.is_dir() and p.name.startswith("shot_")
        )
    if not dirs:
        print("MISS｜無 shot_NN", file=sys.stderr)
        return 2
    ok = 0
    miss = 0
    for d in dirs:
        lay_p = d / "plate_layout.v1.json"
        out_p = d / "plate.png"
        if not lay_p.is_file():
            print(f"MISS layout｜{d.name}", flush=True)
            miss += 1
            continue
        lay = json.loads(lay_p.read_text(encoding="utf-8"))
        save_plate(lay, out_p)
        print(f"OK plate → {out_p}", flush=True)
        ok += 1
    print(f"分鏡 plate 重渲完成 ok={ok} miss={miss}｜config={_CONFIG_NAME}", flush=True)
    return 0 if ok else 2


def main() -> int:
    ap = argparse.ArgumentParser(description="plate_layout → plate.png（Pillow｜無 OpenArt）")
    ap.add_argument("--layout", type=Path, help="plate_layout.v1.json")
    ap.add_argument("--out", type=Path, help="輸出 plate.png（單檔模式必填）")
    ap.add_argument("--demo", action="store_true", help="用內建示範 layout")
    ap.add_argument("--slug", default="", help="產品ID｜搭配 --render-shots／--render-shot")
    ap.add_argument(
        "--render-shots",
        action="store_true",
        help="本集全鏡只重渲 plate（讀已有 layout｜$0）",
    )
    ap.add_argument("--render-shot", type=int, default=0, help="只重渲一鏡 N")
    args = ap.parse_args()

    slug = (args.slug or "").strip()
    if args.render_shots or (args.render_shot and int(args.render_shot) > 0):
        if not slug:
            print("MISS｜--slug 必填（--render-shots／--render-shot）", file=sys.stderr)
            return 2
        shot = int(args.render_shot) if args.render_shot and int(args.render_shot) > 0 else None
        return render_shots_for_slug(slug, shot=shot)

    if args.demo:
        lay = demo_layout()
    elif args.layout and args.layout.is_file():
        lay = json.loads(args.layout.read_text(encoding="utf-8"))
    else:
        print("MISS｜--layout／--demo 或 --slug --render-shots", file=sys.stderr)
        return 2
    if not args.out:
        print("MISS｜單檔模式必 --out", file=sys.stderr)
        return 2
    out = save_plate(lay, args.out)
    print(f"OK plate → {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
