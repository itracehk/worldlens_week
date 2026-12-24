#!/usr/bin/env python3
"""Compose keywords 動畫旁路｜不依 plate.png，吃 shot compose 內 keywords[]（$0｜ffmpeg）。

產物（每鏡）：
  keywords_shot_NN.mp4 — 實底＋字＋口播（CapCut／併片正路）
  （廢）keywords_overlay_NN.webm — 透明字軌；預設不再產；CapCut 用 mp4 即可
  口播對軌用 keywords_shot_NN.mp4 或 shot_pieces/audio.mp3
併片＝keywords_full_shots.mp4（只吃 mp4；不覆寫 movie.mp4）

全鏡統一（硬）：渲片一律 plate_layout.v1.json → keywords_from_plate_layout；
compose keywords[] 僅供備份／檢視（--sync-*）；手調須 shot.keywords_manual=true。

用法：
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_compose_keywords_render.py \\
    --run goods/week/<slug> --union
  # 或 --all-shots；經 week_capcut_worker --render-shots-keywords
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from PIL import Image

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
KEYWORDS_PHASE1_DIR = "phase1_keywords_shots"
KEYWORDS_PHASE1_DIR_LEGACY = "output_phase1"
KEYWORDS_SHOT_BASENAME = "keywords_shot_{:02d}.mp4"
OVERLAY_CODEC_EXT: dict[str, str] = {"vp9": ".webm", "hevc": ".mov", "prores": ".mov"}
DEFAULT_OVERLAY_CODEC = "vp9"
KEYWORDS_FULL_BASENAME = "keywords_full_shots.mp4"
SHOT_MOVIE_KEYWORDS_LEGACY = "movie_keywords.mp4"


def keywords_phase1_dir(run: Path) -> Path:
    return run.resolve() / "deliver" / KEYWORDS_PHASE1_DIR


def keywords_shot_out_path(run: Path, shot_id: int) -> Path:
    return keywords_phase1_dir(run) / KEYWORDS_SHOT_BASENAME.format(shot_id)


def keywords_overlay_out_path(
    run: Path,
    shot_id: int,
    overlay_codec: str | None = None,
) -> Path:
    codec = (overlay_codec or DEFAULT_OVERLAY_CODEC).strip().lower()
    ext = OVERLAY_CODEC_EXT.get(codec, ".webm")
    return keywords_phase1_dir(run) / f"keywords_overlay_{shot_id:02d}{ext}"


def resolve_keywords_overlay_mov(run: Path, shot_id: int) -> Path | None:
    """透明字軌（.webm 正本；相容舊 .mov ProRes）。"""
    d = keywords_phase1_dir(run)
    for ext in (".webm", ".mov"):
        p = d / f"keywords_overlay_{shot_id:02d}{ext}"
        if p.is_file() and p.stat().st_size > 500:
            return p
    return None


def keywords_full_out_path(run: Path) -> Path:
    return keywords_phase1_dir(run) / KEYWORDS_FULL_BASENAME


def resolve_keywords_shot_mp4(run: Path, shot_id: int) -> Path | None:
    """讀關鍵字鏡片：phase1_keywords_shots 正本；相容 output_phase1／movie_keywords.mp4。"""
    from flash_shot_pieces import piece_dir  # noqa: WPS433

    run = run.resolve()
    leg_dir = run / "deliver" / KEYWORDS_PHASE1_DIR_LEGACY
    leg_shot = leg_dir / KEYWORDS_SHOT_BASENAME.format(shot_id)
    for p in (
        keywords_shot_out_path(run, shot_id),
        leg_shot,
        piece_dir(run, shot_id) / SHOT_MOVIE_KEYWORDS_LEGACY,
    ):
        if p.is_file() and p.stat().st_size > 500:
            return p
    return None


def _run_ffmpeg(cmd: list[str], *, shot_id: int) -> None:
    if cmd and cmd[0] == "ffmpeg":
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostats", *cmd[1:]]
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        err = ((exc.stderr or "") + (exc.stdout or "")).strip()
        if not err:
            err = f"exit {exc.returncode}"
        if len(err) > 3000:
            err = err[-3000:]
        raise SystemExit(f"ffmpeg FAIL shot {shot_id}: {err}") from exc


_KW_SCHEMA_NOTE = (
    "shots[].keywords[]：kind title|bullet|chart_card|bar|footer；"
    "in.at 本鏡相對；effect fade|slide_left|slide_up|scale_in|grow（bar 預設 grow）"
)


def _shot_keywords(shot: dict[str, Any]) -> list[dict[str, Any]]:
    raw = shot.get("keywords")
    if not isinstance(raw, list):
        return []
    out: list[dict[str, Any]] = []
    for i, row in enumerate(raw):
        if not isinstance(row, dict):
            continue
        text = str(row.get("text") or row.get("label") or "").strip()
        kind = str(row.get("kind") or "bullet").strip().lower()
        if kind == "bar":
            if not str(row.get("label") or "").strip():
                continue
        elif kind not in ("chart_card",) and not text:
            continue
        inn = row.get("in") if isinstance(row.get("in"), dict) else {}
        out.append(
            {
                "id": str(row.get("id") or f"kw-{i + 1}"),
                "kind": kind,
                "text": text,
                "label": str(row.get("label") or "").strip(),
                "note": str(row.get("note") or "").strip(),
                "value": float(row.get("value") if row.get("value") is not None else 0.5),
                "in": {
                    "at": str(inn.get("at") or "00:00.000"),
                    "effect": str(
                        inn.get("effect")
                        or ("grow" if kind == "bar" else "cut")
                    ),
                    "dur_sec": float(
                        inn.get("dur_sec")
                        if inn.get("dur_sec") is not None
                        else (0.85 if kind == "bar" else 0.0)
                    ),
                },
            }
        )
    return out


def keywords_from_plate_layout(layout: dict[str, Any], *, stagger: float = 3.0) -> list[dict[str, Any]]:
    """由 plate_layout.v1 組預設 keywords 時間軸（可再手改 compose）。"""
    from week_plate_layout import normalize_layout  # noqa: WPS433

    lay = normalize_layout(layout)
    t = 0.0
    kws: list[dict[str, Any]] = []

    def _at(sec: float) -> str:
        m = int(sec // 60)
        s = sec - m * 60
        return f"{m:02d}:{s:06.3f}"

    def _push(
        *,
        kid: str,
        kind: str,
        text: str = "",
        label: str = "",
        note: str = "",
        value: float = 0.5,
        effect: str = "fade",
        dur_sec: float = 0.5,
    ) -> None:
        nonlocal t
        row: dict[str, Any] = {
            "id": kid,
            "kind": kind,
            "in": {"at": _at(t), "effect": effect, "dur_sec": dur_sec},
        }
        if kind == "bar":
            row["label"] = label
            row["note"] = note
            row["value"] = value
        else:
            row["text"] = text
        kws.append(row)
        t += stagger

    _push(kid="kw-title", kind="title", text=lay["title"], effect="cut", dur_sec=0.0)
    t = max(t, 0.5)
    for i, b in enumerate(lay["bullets"][:3]):
        if not b:
            continue
        _push(
            kid=f"kw-b{i + 1}",
            kind="bullet",
            text=b,
            effect="cut",
            dur_sec=0.0,
        )
    items = (lay.get("chart") or {}).get("items") or []
    chart_t: float | None = None
    if items:
        chart_t = t
        _push(kid="kw-chart", kind="chart_card", effect="cut", dur_sec=0.0)
        t = max(t - stagger + 1.0, t - 2.0)
        for j, it in enumerate(items[:6]):
            if not isinstance(it, dict):
                continue
            _push(
                kid=f"kw-bar{j + 1}",
                kind="bar",
                label=str(it.get("label") or ""),
                note=str(it.get("note") or ""),
                value=float(it.get("value") or 0.5),
                effect="grow",
                dur_sec=0.85,
            )
    foot = lay.get("footer") or ""
    if foot:
        if chart_t is not None:
            kws.append(
                {
                    "id": "kw-foot",
                    "kind": "footer",
                    "text": foot,
                    "in": {"at": _at(chart_t), "effect": "cut", "dur_sec": 0.0},
                }
            )
        else:
            _push(kid="kw-foot", kind="footer", text=foot, effect="cut", dur_sec=0.0)
    return kws


def _load_keywords_for_shot(run: Path, shot_id: int, shot: dict[str, Any]) -> list[dict[str, Any]]:
    """全鏡同路：預設 plate_layout；僅 keywords_manual 時讀 compose keywords[]。"""
    from flash_shot_pieces import piece_dir  # noqa: WPS433

    lay_p = piece_dir(run, shot_id) / "plate_layout.v1.json"
    if shot.get("keywords_manual") is not True and lay_p.is_file():
        layout = json.loads(lay_p.read_text(encoding="utf-8"))
        return keywords_from_plate_layout(layout)
    kws = _shot_keywords(shot)
    if kws:
        return kws
    if lay_p.is_file():
        layout = json.loads(lay_p.read_text(encoding="utf-8"))
        return keywords_from_plate_layout(layout)
    return []


def _canvas_bg_rgb(bg_hex: str | None = None) -> tuple[int, int, int]:
    from week_plate_layout import _cfg_canvas, _hex_rgb  # noqa: WPS433

    _w, _h, default = _cfg_canvas()
    return _hex_rgb(bg_hex or "", default)


def _text_overlay_png(
    text: str,
    *,
    style: str,
    max_w: int,
) -> "Image.Image":
    """只繪字（透明底）；進場由 compose effect=cut／slide，禁整條底色 fade。"""
    from PIL import Image, ImageDraw  # noqa: WPS433

    from week_plate_layout import _cfg_colors, _cfg_layout, _cfg_sizes, _font, _wrap  # noqa: WPS433

    colors = _cfg_colors()
    sizes = _cfg_sizes()
    L = _cfg_layout()
    if style == "title":
        font = _font(sizes["title"])
        fill = colors["ink"]
        line_h = int(L.get("title_line_h") or 84)
    elif style == "bullet":
        font = _font(sizes["bullet"])
        fill = colors["accent"]
        line_h = int(L.get("bullet_line_h") or 62)
    elif style == "footer":
        font = _font(sizes["footer"])
        fill = colors["muted"]
        line_h = int(L.get("footer_h") or 44)
    else:
        font = _font(sizes["label"])
        fill = colors["ink"]
        line_h = 52

    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8), (0, 0, 0, 0)))
    lines = _wrap(probe, text, font, max_w)
    if not lines:
        lines = [" "]
    kw_cfg = L.get("keywords") or {}
    pad = int(kw_cfg.get("text_overlay_pad") or 4)
    min_h = int(kw_cfg.get("text_overlay_min_h") or 32)
    h = max(min_h, line_h * len(lines) + pad * 2)
    img = Image.new("RGBA", (max_w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    y = pad
    for ln in lines:
        draw.text((0, y), ln, font=font, fill=fill)
        y += line_h
    return img


def _color_rgb(hex_color: str, fallback: tuple[int, int, int]) -> tuple[int, int, int]:
    from week_plate_layout import _hex_rgb  # noqa: WPS433

    return _hex_rgb(str(hex_color or ""), fallback)


def _chart_card_png(w: int, h: int) -> "Image.Image":
    from PIL import Image, ImageDraw  # noqa: WPS433

    from week_plate_layout import _cfg_colors, _cfg_layout  # noqa: WPS433

    colors = _cfg_colors()
    chart_cfg = (_cfg_layout().get("chart") or {})
    radius = int(chart_cfg.get("card_radius") or 24)
    outline_w = int(chart_cfg.get("card_outline_w") or 2)
    card = _color_rgb(colors["card"], (255, 255, 255))
    outline = _color_rgb(colors["card_outline"], (220, 214, 204))
    img = Image.new("RGB", (w, h), card)
    draw = ImageDraw.Draw(img)
    inset = max(1, outline_w)
    draw.rounded_rectangle(
        (inset, inset, w - inset - 1, h - inset - 1),
        radius=radius,
        outline=outline,
        width=outline_w,
    )
    return img


def _bar_row_pngs(
    label: str,
    note: str,
    value: float,
    *,
    inner_w: int,
) -> tuple["Image.Image", "Image.Image", int, int, int]:
    """回傳 (列底圖含標籤軌道, 色條 fill, fill_x, fill_y, fill_full_w)。"""
    from PIL import Image, ImageDraw  # noqa: WPS433

    from week_plate_layout import (  # noqa: WPS433
        _cfg_colors,
        _cfg_layout,
        _cfg_sizes,
        _font,
        _wrap,
        bar_column_widths,
    )

    colors = _cfg_colors()
    sizes = _cfg_sizes()
    bars_cfg = (_cfg_layout().get("bars") or {})
    font_label = _font(sizes["label"])
    font_note = _font(sizes["note"])
    gap = int(bars_cfg.get("gap") or 16)
    bar_h = int(bars_cfg.get("bar_h") or 36)
    row_h_min = int(bars_cfg.get("row_h_min") or 64)
    lab_line_h = int(bars_cfg.get("label_line_h") or 46)
    note_line_h = int(bars_cfg.get("note_line_h") or 40)
    row_pad_y = int(bars_cfg.get("row_pad_y") or 12)
    row_inner = int(bars_cfg.get("row_inner_pad") or 8)
    bar_radius = int(bars_cfg.get("bar_radius") or 10)
    fill_min = int(bars_cfg.get("fill_min_w") or 8)
    label_lines_max = int(bars_cfg.get("label_lines_max") or 2)
    note_lines_max = int(bars_cfg.get("note_lines_max") or 2)
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    cols = bar_column_widths(
        inner_w,
        bars_cfg,
        label=label,
        note=note,
        font_label=font_label,
        font_note=font_note,
    )
    label_col_w = cols["label_col_w"]
    bar_max_w = cols["bar_max_w"]
    note_col_w = cols["note_col_w"]
    label_max_w = int(cols["left_budget"] * float(bars_cfg.get("label_budget_frac") or 0.38))
    from week_plate_layout import _font_line_stride, _lines_block_h  # noqa: WPS433

    label_lines = _wrap(probe, label, font_label, label_max_w)[:label_lines_max]
    note_lines = _wrap(probe, note, font_note, note_col_w)[:note_lines_max] if note else []
    label_stride = _font_line_stride(probe, font_label, lab_line_h)
    note_stride = _font_line_stride(probe, font_note, note_line_h)
    label_block = _lines_block_h(probe, label_lines, font_label, lab_line_h)
    note_block = _lines_block_h(probe, note_lines, font_note, note_line_h)
    text_block = max(label_block, note_block, bar_h)
    row_h = max(row_h_min, row_inner * 2 + text_block)
    value = max(0.0, min(1.0, float(value)))
    fill_w = max(fill_min, int(bar_max_w * value))

    card = _color_rgb(colors["card"], (255, 255, 255))
    track = _color_rgb(colors["bar_track"], (230, 234, 238))
    bar_col = _color_rgb(colors["bar"], (70, 110, 150))
    ink = _color_rgb(colors["ink"], (28, 36, 48))
    muted = _color_rgb(colors["muted"], (90, 100, 112))
    row = Image.new("RGB", (inner_w, row_h), card)
    draw = ImageDraw.Draw(row)
    ly = row_inner
    for ln in label_lines:
        draw.text((0, ly), ln, font=font_label, fill=ink)
        ly += label_stride
    bx0 = label_col_w + gap
    by = row_inner + (text_block - bar_h) // 2
    draw.rounded_rectangle(
        (bx0, by, bx0 + bar_max_w, by + bar_h),
        radius=bar_radius,
        fill=track,
    )
    if note_lines:
        nx = bx0 + bar_max_w + gap
        ny = row_inner
        for nl in note_lines:
            draw.text((nx, ny), nl, font=font_note, fill=muted)
            ny += note_stride

    fill = Image.new("RGBA", (fill_w, bar_h), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fill)
    fd.rounded_rectangle((0, 0, fill_w, bar_h), radius=bar_radius, fill=bar_col)
    return row, fill, bx0, by, fill_w


def _layout_metrics(canvas_w: int, canvas_h: int) -> dict[str, int]:
    from week_plate_layout import _cfg_layout  # noqa: WPS433

    L = _cfg_layout()
    kw_cfg = L.get("keywords") or {}
    chart_cfg = L.get("chart") or {}
    margin_x = int(L.get("margin_x") or 80)
    safe_bottom = int(L.get("safe_bottom") or 100)
    footer_h = int(L.get("footer_h") or 44)
    content_pad = int(L.get("content_pad_bottom") or 16)
    inner_trim = int(kw_cfg.get("inner_w_trim") or 16)
    return {
        "margin_x": margin_x,
        "safe_bottom": safe_bottom,
        "footer_h": footer_h,
        "content_bottom": canvas_h - safe_bottom - footer_h - content_pad,
        "title_y": int(L.get("title_y") or 40),
        "title_line_h": int(L.get("title_line_h") or 84),
        "bullet_line_h": int(L.get("bullet_line_h") or 62),
        "title_after_gap": int(kw_cfg.get("title_after_gap") or 10),
        "bullet_after_gap": int(kw_cfg.get("bullet_after_gap") or 8),
        "chart_card_pad": int(chart_cfg.get("card_pad") or 12),
        "chart_card_extra_w": int(kw_cfg.get("chart_card_extra_w") or 24),
        "chart_before_gap": int(kw_cfg.get("chart_before_gap") or 20),
        "chart_min_h": int(kw_cfg.get("chart_min_h") or 220),
        "chart_min_h_no_card": int(kw_cfg.get("chart_min_h_no_card") or 200),
        "bar_stack_top_pad": int(kw_cfg.get("bar_stack_top_pad") or 28),
        "footer_y_offset": int(kw_cfg.get("footer_y_offset") or 8),
        "inner_w": canvas_w - margin_x * 2 - inner_trim,
    }


def _rasterize_layers(
    keywords: list[dict[str, Any]],
    *,
    canvas_w: int,
    canvas_h: int,
    tmp: Path,
    bg_hex: str | None = None,  # noqa: ARG001 — 保留與 canvas 同步擴充
) -> list[dict[str, Any]]:
    from week_storyboard_compose_render import _at_to_sec  # noqa: WPS433

    m = _layout_metrics(canvas_w, canvas_h)
    margin_x = m["margin_x"]
    max_text_w = canvas_w - margin_x * 2
    y = m["title_y"]
    title_line_h = m["title_line_h"]
    bullet_line_h = m["bullet_line_h"]
    chart_top: int | None = None
    chart_h = 0
    layers: list[dict[str, Any]] = []

    bar_rows: list[dict[str, Any]] = []
    for kw in keywords:
        kind = kw["kind"]
        inn = kw["in"]
        t_in = _at_to_sec(inn["at"])
        effect = str(inn.get("effect") or "fade")
        dur = float(inn.get("dur_sec") or 0.5)
        if kind == "chart_card":
            if chart_top is None:
                chart_top = y + m["chart_before_gap"]
            chart_h = max(m["chart_min_h"], m["content_bottom"] - chart_top)
            img = _chart_card_png(max_text_w + m["chart_card_extra_w"], chart_h)
            path = tmp / f"{kw['id']}_card.png"
            img.save(path, "PNG")
            layers.append(
                {
                    "path": path,
                    "x": margin_x - m["chart_card_pad"],
                    "y": chart_top - m["chart_card_pad"],
                    "w": img.width,
                    "h": img.height,
                    "t_in": t_in,
                    "dur": dur,
                    "effect": effect,
                    "grow": False,
                    "alpha": False,
                    "z": 5,
                }
            )
            continue
        if kind == "bar":
            bar_rows.append({**kw, "t_in": t_in, "dur": dur, "effect": effect})
            continue
        if kind == "title":
            img = _text_overlay_png(kw["text"], style="title", max_w=max_text_w)
            path = tmp / f"{kw['id']}.png"
            img.save(path, "PNG")
            layers.append(
                {
                    "path": path,
                    "x": margin_x,
                    "y": y,
                    "w": img.width,
                    "h": img.height,
                    "t_in": t_in,
                    "dur": dur,
                    "effect": effect,
                    "grow": False,
                    "alpha": True,
                }
            )
            y += title_line_h + m["title_after_gap"]
        elif kind == "bullet":
            img = _text_overlay_png(kw["text"], style="bullet", max_w=max_text_w)
            path = tmp / f"{kw['id']}.png"
            img.save(path, "PNG")
            layers.append(
                {
                    "path": path,
                    "x": margin_x,
                    "y": y,
                    "w": img.width,
                    "h": img.height,
                    "t_in": t_in,
                    "dur": dur,
                    "effect": effect,
                    "grow": False,
                    "alpha": True,
                }
            )
            y += bullet_line_h + m["bullet_after_gap"]
        elif kind == "footer":
            img = _text_overlay_png(kw["text"], style="footer", max_w=max_text_w)
            path = tmp / f"{kw['id']}.png"
            img.save(path, "PNG")
            fy = canvas_h - m["safe_bottom"] + m["footer_y_offset"]
            layers.append(
                {
                    "path": path,
                    "x": margin_x,
                    "y": fy,
                    "w": img.width,
                    "h": img.height,
                    "t_in": t_in,
                    "dur": dur,
                    "effect": effect,
                    "grow": False,
                    "alpha": True,
                }
            )

    if chart_top is None and bar_rows:
        chart_top = y + m["chart_before_gap"]
        chart_h = max(m["chart_min_h_no_card"], m["content_bottom"] - chart_top)

    inner_w = m["inner_w"]
    from week_plate_layout import _cfg_layout, bars_row_gap  # noqa: WPS433

    bars_cfg = (_cfg_layout().get("bars") or {})
    row_gap = bars_row_gap(bars_cfg)
    bar_y = (chart_top or y) + m["bar_stack_top_pad"]
    for i, br in enumerate(bar_rows):
        row, fill, fx, fy, fw = _bar_row_pngs(
            br["label"],
            br["note"],
            br["value"],
            inner_w=inner_w,
        )
        cy = bar_y
        bar_y += row.height + row_gap
        row_p = tmp / f"{br['id']}_row.png"
        row.save(row_p, "PNG")
        layers.append(
            {
                "path": row_p,
                "x": margin_x + 8,
                "y": cy,
                "w": row.width,
                "h": row.height,
                "t_in": br["t_in"],
                "dur": br["dur"],
                "effect": "cut",
                "grow": False,
                "alpha": False,
                "z": 10,
            }
        )
        fill_p = tmp / f"{br['id']}_fill.png"
        fill.save(fill_p, "PNG")
        layers.append(
            {
                "path": fill_p,
                "x": margin_x + 8 + fx,
                "y": cy + fy,
                "w": fw,
                "h": fill.height,
                "t_in": br["t_in"],
                "dur": br["dur"],
                "effect": "grow",
                "grow": True,
                "alpha": True,
                "z": 11,
            }
        )

    layers.sort(key=lambda L: (L["t_in"], int(L.get("z") or 0)))
    return layers


def _keyword_overlay_vf(
    *,
    w: int,
    h: int,
    effect: str,
    t_in: float,
    dur: float,
    grow: bool,
    alpha: bool,
) -> str:
    """關鍵字疊層：文字透明底＝禁整條 fade；僅 bar grow 動長度。"""
    if grow:
        dur = max(0.12, dur)
        return (
            "format=rgba,"
            f"scale=w='if(lt(t\\,{t_in:.3f})\\,0,"
            f"if(lt(t\\,{t_in + dur:.3f})\\,max(1\\,floor(iw*(t-{t_in:.3f})/{dur:.3f}))\\,iw))':"
            f"h={h}:eval=frame"
        )
    pix = "rgba" if alpha else "yuv420p"
    base = f"scale={w}:{h},format={pix}"
    if effect in ("fade", "scale_in") and dur > 0 and alpha:
        base += f",fade=t=in:st={max(0.0, t_in):.3f}:d={dur:.3f}:alpha=1"
    elif effect in ("fade", "scale_in") and dur > 0 and not alpha:
        base += f",fade=t=in:st={max(0.0, t_in):.3f}:d={dur:.3f}"
    return base


def _lavfi_pad_color(bg_hex: str | None) -> str:
    r, g, b = _canvas_bg_rgb(bg_hex)
    return f"0x{r:02X}{g:02X}{b:02X}"


def _keywords_video_codec_args(
    *,
    transparent_bg: bool,
    overlay_codec: str = DEFAULT_OVERLAY_CODEC,
) -> list[str]:
    if not transparent_bg:
        return [
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
        ]
    codec = (overlay_codec or DEFAULT_OVERLAY_CODEC).strip().lower()
    if codec == "vp9":
        # 稀疏透明字：遠小於 ProRes 全幅點陣
        return [
            "-c:v",
            "libvpx-vp9",
            "-pix_fmt",
            "yuva420p",
            "-b:v",
            "0",
            "-crf",
            "38",
            "-row-mt",
            "1",
            "-cpu-used",
            "2",
        ]
    if codec == "hevc":
        return [
            "-c:v",
            "hevc_videotoolbox",
            "-allow_sw",
            "1",
            "-alpha_quality",
            "0.45",
            "-tag:v",
            "hvc1",
        ]
    if codec == "prores":
        return [
            "-c:v",
            "prores_ks",
            "-profile:v",
            "4444",
            "-pix_fmt",
            "yuva444p10le",
        ]
    raise SystemExit(f"未知 overlay_codec={overlay_codec!r}（vp9｜hevc｜prores）")


def render_keywords_video(
    run: Path,
    *,
    shot_id: int,
    duration: float,
    keywords: list[dict[str, Any]],
    out_mp4: Path,
    ass_path: Path | None = None,
    mp3: Path | None = None,
    width: int = 1920,
    height: int = 1080,
    fps: int = 25,
    bg_hex: str | None = None,
    transparent_bg: bool = False,
    overlay_codec: str = DEFAULT_OVERLAY_CODEC,
) -> Path:
    from week_storyboard_compose_render import (  # noqa: WPS433
        _hold_frame_through_shot_audio,
        _overlay_position_expr,
    )

    if not transparent_bg and not bg_hex:
        bg_hex = "#F6F3EC"
    tmp = out_mp4.parent / "_keywords_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    rlayers = _rasterize_layers(
        keywords,
        canvas_w=width,
        canvas_h=height,
        tmp=tmp,
        bg_hex=bg_hex,
    )
    if not rlayers:
        raise SystemExit(f"shot {shot_id} 無 keywords（compose 或 plate_layout）")

    hold = _hold_frame_through_shot_audio()
    if transparent_bg:
        base_vf = f"color=c=black@0.0:s={width}x{height}:r={fps},format=rgba"
    else:
        pad_color = _lavfi_pad_color(bg_hex or "#F6F3EC")
        base_vf = f"color=c={pad_color}:s={width}x{height}:r={fps}"
    cmd: list[str] = ["ffmpeg", "-y", "-f", "lavfi", "-i", base_vf]
    for lay in rlayers:
        cmd += ["-loop", "1", "-t", f"{duration:.3f}", "-i", str(lay["path"])]

    has_audio = mp3 and mp3.is_file()
    if has_audio:
        cmd += ["-i", str(mp3)]

    fc: list[str] = []
    prev = "0:v"
    for oi, lay in enumerate(rlayers, start=1):
        t_in = lay["t_in"]
        dur = lay["dur"]
        effect = lay["effect"]
        w, h = lay["w"], lay["h"]
        grow = bool(lay.get("grow"))
        alpha = bool(lay.get("alpha"))
        vf = _keyword_overlay_vf(
            w=w,
            h=h,
            effect=effect,
            t_in=max(0.0, t_in),
            dur=dur,
            grow=grow,
            alpha=alpha,
        )
        x, y = lay["x"], lay["y"]
        if effect == "slide_up" and not lay.get("grow"):
            y0 = y + 48
            t_end = t_in + max(0.08, dur)
            pos = (
                f"x={x}:"
                f"y='if(lt(t\\,{t_in:.3f})\\,{y0},"
                f"if(lt(t\\,{t_end:.3f})\\,{y}+({y0}-{y})*(1-(t-{t_in})/{t_end - t_in})\\,{y}))'"
            )
        else:
            pos = _overlay_position_expr(
                x,
                y,
                w,
                effect=effect if effect != "grow" else "fade",
                t_in=max(0.0, t_in),
                dur=dur,
                canvas_w=width,
            )
        tag_in = f"kw{oi}"
        tag_out = f"vx{oi}"
        fc.append(f"[{oi}:v]{vf}[{tag_in}]")
        enable = f"gte(t\\,{max(0, t_in):.3f})"
        ov_fmt = "format=auto" if (grow or alpha) else "format=rgb"
        fc.append(f"[{prev}][{tag_in}]overlay={pos}:{ov_fmt}:enable='{enable}'[{tag_out}]")
        prev = tag_out

    if ass_path and ass_path.is_file():
        ass_esc = str(ass_path).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
        fc.append(f"[{prev}]ass={ass_esc}[vass]")
        prev = "vass"

    if transparent_bg:
        ocodec = (overlay_codec or DEFAULT_OVERLAY_CODEC).strip().lower()
        out_pix = "yuva444p10le" if ocodec == "prores" else "yuva420p"
        fc.append(f"[{prev}]format={out_pix}[vout]")
    else:
        fc.append(f"[{prev}]null[vout]")

    cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]"]
    if has_audio:
        aud_i = len(rlayers) + 1
        cmd += ["-map", f"{aud_i}:a", "-t", f"{duration:.3f}", "-c:a", "aac", "-b:a", "192k"]
    cmd += [
        "-r",
        str(fps),
        *_keywords_video_codec_args(
            transparent_bg=transparent_bg,
            overlay_codec=overlay_codec,
        ),
    ]
    if not has_audio:
        cmd += ["-t", f"{duration:.3f}"]
    cmd.append(str(out_mp4))
    _run_ffmpeg(cmd, shot_id=shot_id)
    if has_audio:
        from week_storyboard_compose_render import _input_has_audio  # noqa: WPS433

        if not _input_has_audio(out_mp4):
            raise SystemExit(f"keywords mp4 無音軌（應嵌入 {mp3.name}）shot {shot_id}")
    return out_mp4


def render_compose_shot_keywords(
    run: Path,
    shot_id: int,
    *,
    with_review_audio: bool = True,
    out_mp4: Path | None = None,
    with_overlay: bool = False,
    overlay_codec: str = DEFAULT_OVERLAY_CODEC,
) -> Path:
    from flash_shot_pieces import (  # noqa: WPS433
        piece_dir,
        piece_review_ass_path,
    )
    from flash_video_spec import WEEK_FRAME_H, WEEK_FRAME_W  # noqa: WPS433
    from goods_write_archive import prepare_replace  # noqa: WPS433
    from make_yt_video import media_duration, pick_ass_font  # noqa: WPS433
    from week_memo_video import _export_fps, write_ass_week  # noqa: WPS433
    from week_storyboard_compose_render import (  # noqa: WPS433
        _at_to_sec,
        _load_compose_for_shot,
        _per_shot_narration_mp3,
        _shot_piece_review_cues,
        _shot_spec,
    )

    run = run.resolve()
    compose = _load_compose_for_shot(run, shot_id)
    shot_meta = _shot_spec(compose, shot_id)
    if not shot_meta:
        raise SystemExit(f"MISS compose shot id={shot_id}")
    canvas = compose.get("canvas") if isinstance(compose.get("canvas"), dict) else {}
    bg_hex = str(canvas.get("bg") or "#F6F3EC").strip()
    fps = int(canvas.get("fps") or _export_fps())
    frame_w = int(canvas.get("w") or WEEK_FRAME_W)
    frame_h = int(canvas.get("h") or WEEK_FRAME_H)

    keywords = _load_keywords_for_shot(run, shot_id, shot_meta)
    if not keywords:
        raise SystemExit(
            f"MISS keywords｜shot {shot_id} compose 加 keywords[] "
            f"或 keyword_source＋plate_layout.v1.json｜{_KW_SCHEMA_NOTE}"
        )

    out = out_mp4 or keywords_shot_out_path(run, shot_id)
    keywords_phase1_dir(run).mkdir(parents=True, exist_ok=True)
    arch = prepare_replace(out, note=f"compose_keywords_shot_{shot_id:02d}")
    if arch:
        print(f"archive ← {arch}", flush=True)

    t0 = _at_to_sec(shot_meta.get("t0"))
    t1 = _at_to_sec(shot_meta.get("t1"))
    dur = max(0.5, t1 - t0) if t1 > t0 else 10.0
    ass_path: Path | None = None
    mp3: Path | None = None

    if with_review_audio:
        per_mp3 = _per_shot_narration_mp3(run, shot_id)
        if not per_mp3:
            raise SystemExit(f"MISS shot_pieces/shot_{shot_id:02d}/audio.mp3")
        mp3 = per_mp3
        ad = media_duration(mp3)
        if ad and ad > 0.15:
            dur = float(ad)
        shot_cues = _shot_piece_review_cues(run, shot_id, mp3)
        if shot_cues:
            ass_path = piece_review_ass_path(run, shot_id)
            write_ass_week(shot_cues, ass_path, pick_ass_font(), frame_w, frame_h)

    render_keywords_video(
        run,
        shot_id=shot_id,
        duration=dur,
        keywords=keywords,
        out_mp4=out,
        ass_path=ass_path,
        mp3=mp3,
        width=frame_w,
        height=frame_h,
        fps=fps,
        bg_hex=bg_hex,
        transparent_bg=False,
    )
    print(f"wrote keywords mp4 → {out.name} ({dur:.1f}s)", flush=True)

    if with_overlay:
        ocodec = (overlay_codec or DEFAULT_OVERLAY_CODEC).strip().lower()
        overlay = keywords_overlay_out_path(run, shot_id, ocodec)
        arch_ov = prepare_replace(overlay, note=f"compose_keywords_overlay_{shot_id:02d}")
        if arch_ov:
            print(f"archive ← {arch_ov}", flush=True)
        render_keywords_video(
            run,
            shot_id=shot_id,
            duration=dur,
            keywords=keywords,
            out_mp4=overlay,
            ass_path=ass_path,
            mp3=None,
            width=frame_w,
            height=frame_h,
            fps=fps,
            bg_hex=None,
            transparent_bg=True,
            overlay_codec=ocodec,
        )
        sz_mb = overlay.stat().st_size / (1024 * 1024)
        print(
            f"wrote keywords overlay → {overlay.name} ({dur:.1f}s｜{ocodec}｜{sz_mb:.1f}MB｜無音軌)",
            flush=True,
        )

    return out


def sync_shot_compose_keywords(run: Path, shot_id: int) -> Path:
    """plate_layout.v1.json → 寫入 shot compose keywords[]（cut 進場規則）。"""
    from flash_shot_pieces import piece_dir  # noqa: WPS433
    from goods_write_archive import prepare_replace, write_text  # noqa: WPS433

    run = run.resolve()
    home = piece_dir(run, shot_id)
    compose_p = home / "compose.json"
    layout_p = home / "plate_layout.v1.json"
    if not compose_p.is_file():
        raise SystemExit(f"MISS {compose_p.name} shot {shot_id}")
    if not layout_p.is_file():
        raise SystemExit(f"MISS plate_layout shot {shot_id}")
    doc = json.loads(compose_p.read_text(encoding="utf-8"))
    layout = json.loads(layout_p.read_text(encoding="utf-8"))
    shots = doc.get("shots") if isinstance(doc.get("shots"), list) else []
    shot_row = next((s for s in shots if int(s.get("id") or 0) == shot_id), None)
    if not shot_row and shots:
        shot_row = shots[0]
    if not isinstance(shot_row, dict):
        raise SystemExit(f"MISS compose shots[] shot {shot_id}")
    shot_row["keyword_source"] = "plate_layout.v1.json"
    shot_row["keywords"] = keywords_from_plate_layout(layout)
    arch = prepare_replace(compose_p, note=f"sync_keywords_shot_{shot_id:02d}")
    if arch:
        print(f"archive ← {arch}", flush=True)
    write_text(
        compose_p,
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
        note=f"sync_keywords_shot_{shot_id:02d}",
    )
    print(f"synced keywords → shot_{shot_id:02d}/compose.json", flush=True)
    return compose_p


def merge_keywords_shots(run: Path, *, out_mp4: Path | None = None) -> Path:
    """串接各鏡 keywords_shot_NN.mp4 → deliver/phase1_keywords_shots/keywords_full_shots.mp4。"""
    from flash_shot_pieces import list_piece_shot_ids, out_rel  # noqa: WPS433
    from goods_write_archive import prepare_replace  # noqa: WPS433
    from make_yt_video import media_duration  # noqa: WPS433
    from week_storyboard_compose_render import (  # noqa: WPS433
        _concat_compose_shots_copy,
        _input_has_audio,
    )

    run = run.resolve()
    shot_ids = list_piece_shot_ids(run)
    if not shot_ids:
        raise SystemExit("MISS shot_pieces（無鏡可併）")
    segments: list[tuple[Path, float]] = []
    silent: list[int] = []
    for sid in shot_ids:
        p = resolve_keywords_shot_mp4(run, sid)
        if not p:
            raise SystemExit(
                f"MISS keywords_shot_{sid:02d}.mp4"
                f"（deliver/phase1_keywords_shots/ 或 deliver/output_phase1/｜先 M11）"
            )
        if not _input_has_audio(p):
            silent.append(sid)
        ad = media_duration(p)
        dur = float(ad) if ad and ad > 0.1 else 10.0
        segments.append((p, dur))
    if silent:
        raise SystemExit(
            "FAIL 併片：鏡 "
            + ",".join(f"{i:02d}" for i in silent)
            + " 的 keywords mp4 無音軌｜正路＝M11 預設嵌 shot audio.mp3"
        )
    out = out_mp4 or keywords_full_out_path(run)
    keywords_phase1_dir(run).mkdir(parents=True, exist_ok=True)
    arch = prepare_replace(out, note="keywords_full_shots_merge")
    if arch:
        print(f"archive ← {arch}", flush=True)
    print(
        f"merge: {len(segments)}× keywords_shot → {out.name}（concat copy｜各鏡自含口播）",
        flush=True,
    )
    _concat_compose_shots_copy(segments, out)
    print(f"merged {len(segments)} keywords shots → {out_rel(out)}", flush=True)
    return out


def sync_all_compose_keywords(
    run: Path,
    shot_ids: list[int] | None = None,
    *,
    skip: set[int] | None = None,
) -> list[int]:
    from flash_shot_pieces import list_piece_shot_ids  # noqa: WPS433

    ids = shot_ids or list_piece_shot_ids(run)
    skip = skip or set()
    done: list[int] = []
    for sid in ids:
        if sid in skip:
            continue
        try:
            sync_shot_compose_keywords(run, sid)
            done.append(sid)
        except SystemExit as e:
            print(str(e), file=sys.stderr)
    return done


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(
        description="compose keywords → deliver/phase1_keywords_shots/keywords_shot_NN.mp4",
    )
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--shot", type=int, default=0)
    ap.add_argument(
        "--all-shots",
        action="store_true",
        help="渲全部鏡 deliver/phase1_keywords_shots/keywords_shot_NN.mp4",
    )
    ap.add_argument(
        "--merge-keywords-shots",
        action="store_true",
        help="concat 各鏡 keywords_shot → deliver/phase1_keywords_shots/keywords_full_shots.mp4",
    )
    ap.add_argument(
        "--sync-keywords",
        action="store_true",
        help="plate_layout → compose keywords[]（可先不渲）",
    )
    ap.add_argument(
        "--sync-all",
        action="store_true",
        help="本集每鏡 plate_layout → compose keywords[]（全鏡同規則）",
    )
    ap.add_argument(
        "--union",
        action="store_true",
        help="--sync-all ＋ --all-shots（全鏡同步並渲 keywords_shot）",
    )
    ap.add_argument(
        "--no-audio",
        action="store_true",
        help="僅畫面預覽（不嵌 shot audio.mp3／不燒 review 字幕）",
    )
    ap.add_argument(
        "--with-overlay",
        action="store_true",
        help="（選配）另產 keywords_overlay_NN.webm 透明字軌；正路＝僅 mp4",
    )
    ap.add_argument(
        "--no-overlay",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    ap.add_argument(
        "--overlay-codec",
        choices=("vp9", "hevc", "prores"),
        default=DEFAULT_OVERLAY_CODEC,
        help="--with-overlay 時透明字軌編碼（預設 vp9/webm）",
    )
    args = ap.parse_args()
    run = args.run
    if not run.is_absolute():
        run = OUT / run
    run = run.resolve()
    if args.union:
        args.sync_all = True
        args.all_shots = True
    merge_after = bool(args.merge_keywords_shots)
    if args.sync_all:
        sync_all_compose_keywords(run)
    elif args.sync_keywords:
        sid = args.shot if args.shot > 0 else 1
        sync_shot_compose_keywords(run, sid)
    with_overlay = bool(args.with_overlay) and not bool(args.no_overlay)
    if args.all_shots:
        from flash_shot_pieces import list_piece_shot_ids  # noqa: WPS433

        shot_ids = list_piece_shot_ids(run)
        total = len(shot_ids)
        failed: list[int] = []
        for idx, sid in enumerate(shot_ids, start=1):
            print(f"=== M11 shot {sid:02d} ({idx}/{total}) ===", flush=True)
            try:
                render_compose_shot_keywords(
                    run,
                    sid,
                    with_review_audio=not args.no_audio,
                    with_overlay=with_overlay,
                    overlay_codec=args.overlay_codec,
                )
            except (SystemExit, subprocess.CalledProcessError) as exc:
                print(str(exc), file=sys.stderr, flush=True)
                failed.append(sid)
            except Exception as exc:
                print(f"FAIL shot {sid}: {exc}", file=sys.stderr, flush=True)
                failed.append(sid)
        if failed:
            raise SystemExit(f"M11 failed shots: {failed}")
        if merge_after:
            merge_keywords_shots(run)
        return 0
    if args.sync_all or args.sync_keywords:
        if not args.all_shots and args.shot <= 0:
            if merge_after:
                merge_keywords_shots(run)
            return 0
    if merge_after and args.shot <= 0:
        merge_keywords_shots(run)
        return 0
    if args.shot <= 0:
        ap.error("需要 --shot N、--all-shots、--merge-keywords-shots 或 --sync-keywords／--sync-all")
    render_compose_shot_keywords(
        run,
        args.shot,
        with_review_audio=not args.no_audio,
        with_overlay=with_overlay,
        overlay_codec=args.overlay_codec,
    )
    if merge_after:
        merge_keywords_shots(run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())