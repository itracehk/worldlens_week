#!/usr/bin/env python3
"""匯報 P05｜讀 storyboard_compose.v1.json 疊公開資源（ffmpeg｜非人手）。

  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_storyboard_compose_render.py \\
    --run goods/week/<slug> --shot 1 --duration 10
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
COMPOSE_NAME = "storyboard_compose.v1.json"
SHOTS_DIRNAME = "storyboard_shots"
SHOTS_MANIFEST = "compose_shots_manifest.json"


def _rel(p: Path) -> str:
    """邏輯 OUT 相對路徑（硬｜goods 實樹可搬：…/week/<slug> → goods/week/<slug>）。

    禁依賴絕對路徑／goods-week 實體名；正本＝flash_shot_pieces.out_rel。
    """
    from flash_shot_pieces import out_rel  # noqa: WPS433

    return out_rel(p)


def _image_pixel_size(path: Path) -> tuple[int, int] | None:
    """讀 raster 寬高（合成 OpenArt 勿再 scale）。"""
    if not path.is_file():
        return None
    if shutil.which("ffprobe"):
        r = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height",
                "-of",
                "csv=p=0:s=x",
                str(path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if r.returncode == 0 and "x" in (r.stdout or ""):
            parts = r.stdout.strip().split("x", 1)
            if len(parts) == 2:
                try:
                    return int(parts[0]), int(parts[1])
                except ValueError:
                    pass
    if sys.platform == "darwin" and shutil.which("sips"):
        r = subprocess.run(
            ["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(path)],
            capture_output=True,
            text=True,
            check=False,
        )
        w = h = 0
        for line in (r.stdout or "").splitlines():
            if "pixelWidth:" in line:
                w = int(line.split(":")[-1].strip())
            if "pixelHeight:" in line:
                h = int(line.split(":")[-1].strip())
        if w > 0 and h > 0:
            return w, h
    return None


def _openart_plate_no_scale() -> bool:
    """OpenArt 盤已按門牌出圖；分鏡合成預設不再 scale（僅 format／fps）。"""
    return os.environ.get("WEEK_COMPOSE_PLATE_SCALE", "0").strip().lower() not in (
        "1",
        "true",
        "yes",
    )


def _hold_frame_through_shot_audio() -> bool:
    """動畫／layers 結束後凍結最後合成畫面，直到本鏡口播 cue 結束（預設開）。"""
    return os.environ.get("WEEK_COMPOSE_HOLD_FRAME", "1").strip().lower() not in (
        "0",
        "false",
        "no",
    )


def _layer_at_in_shot(shot: dict[str, Any], at_raw: Any) -> float:
    """層 at：本鏡 0:00 相對秒優先；否則全片絕對→減 shot.t0。"""
    t0 = _at_to_sec(shot.get("t0"))
    t1 = _at_to_sec(shot.get("t1"))
    span = max(0.1, t1 - t0)
    t = _at_to_sec(at_raw)
    mode = str(shot.get("timeline") or "").strip().lower()
    if mode == "local" or t <= span + 0.05:
        return max(0.0, t)
    return max(0.0, t - t0)


def _storyboard_shots_dir(run: Path) -> Path:
    d = run / "deliver" / SHOTS_DIRNAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def _per_shot_narration_mp3(run: Path, shot_id: int) -> Path | None:
    """逐鏡口播正本：shot_pieces/shot_NN/audio.mp3（與錄像 1:1）。"""
    from flash_shot_pieces import resolve_shot_audio  # noqa: WPS433

    return resolve_shot_audio(run, shot_id)


def _shot_piece_review_cues(
    run: Path, shot_id: int, mp3: Path
) -> list[tuple[Any, ...]]:
    """本鏡歌詞＝shot_pieces/narration.txt＋對齊本鏡 audio.mp3 時長。

    禁沿用全集 segs_v2／hormone cue 切片（舊時軸 → 對不上重錄口播）。
    """
    from make_yt_video import build_cues, media_duration, parse_chunks  # noqa: WPS433
    from flash_shot_pieces import piece_narration_path  # noqa: WPS433

    narr_p = piece_narration_path(run, shot_id)
    if not narr_p:
        return []
    chunks = parse_chunks(narr_p)
    if not chunks:
        return []
    cues = build_cues(chunks, None)
    if not cues:
        return []
    ad = float(media_duration(mp3) or 0.0)
    if ad <= 0.2:
        return cues
    # build_cues 估時 ≠ Edge TTS 實長 → 比例拉伸到本鏡 mp3
    last_end = float(cues[-1][1])
    if last_end < 0.05:
        return cues
    scale = ad / last_end
    out: list[tuple[Any, ...]] = []
    for s, e, text, icons, scene in cues:
        ns = max(0.0, float(s) * scale)
        ne = max(ns + 0.05, float(e) * scale)
        if ne > ad:
            ne = ad
        if ns >= ad:
            break
        out.append((ns, ne, text, icons, scene))
    return out


def _shot_chunk_spans(
    run: Path, shots: list[dict[str, Any]], nc: int
) -> list[tuple[int, int]]:
    from make_yt_video import find_narration, parse_chunks  # noqa: WPS433
    from week_memo_video import shot_chunk_spans_from_memo  # noqa: WPS433

    memo = run / "deliver" / "storyboard_memo_v14.md"
    narr = find_narration(run)
    if not narr or not memo.is_file():
        n = len(shots)
        return [(i, i + 1) for i in range(n)] if n else []
    chunks = parse_chunks(narr)
    spans = shot_chunk_spans_from_memo(memo, chunks, len(shots))
    if spans:
        return spans
    raise SystemExit(
        "FAIL 口播切鏡：memo「對應講稿」須與 narration chunk 一一對齊"
        f"（鏡數={len(shots)} chunk={len(chunks)}）｜"
        "禁按表頭時間權重比例切分｜請修 storyboard_memo_v14.md 或講稿"
    )


def _shot_durations_from_cues(
    run: Path,
    shots: list[dict[str, Any]],
    cues: list,
) -> list[float]:
    """每鏡片長＝memo「對應講稿」所涵蓋 cue 實長（禁表頭時間比例切 chunk）。"""
    from make_yt_video import find_narration, parse_chunks  # noqa: WPS433

    memo = run / "deliver" / "storyboard_memo_v14.md"
    narr = find_narration(run)
    if not narr or not memo.is_file() or not cues:
        raise SystemExit(
            "FAIL 口播切鏡：缺 narration／memo 或 cues｜須先錄音＋分鏡對應講稿"
        )
    chunks = parse_chunks(narr)
    spans = _shot_chunk_spans(run, shots, len(chunks))
    durs: list[float] = []
    for c0, c1 in spans:
        if c0 >= c1 or not cues:
            durs.append(0.25)
            continue
        d0 = float(cues[c0][0])
        # 含本鏡最後一句 chunk 的 pause，至下一 chunk 起點（避免句尾如「另篇再報」被切）
        if c1 < len(cues):
            d1 = float(cues[c1][0])
        else:
            d1 = float(cues[c1 - 1][1])
        durs.append(max(0.25, d1 - d0))
    return durs


def _shot_audio_windows(shot_durs: list[float]) -> list[tuple[float, float]]:
    t = 0.0
    out: list[tuple[float, float]] = []
    for d in shot_durs:
        out.append((t, t + d))
        t += d
    return out


def _compose_render_context(run: Path):
    from make_yt_video import (  # noqa: WPS433
        build_cues,
        find_mp3_optional,
        find_narration,
        find_segs_dir,
        media_duration,
        parse_chunks,
        pick_ass_font,
    )
    from week_memo_video import _export_fps, write_ass_week  # noqa: WPS433
    from flash_video_spec import WEEK_FRAME_H, WEEK_FRAME_W  # noqa: WPS433

    compose = _load_compose(run)
    shots = [s for s in (compose.get("shots") or []) if isinstance(s, dict)]
    shots.sort(key=lambda s: int(s.get("id") or 0))
    mp3 = find_mp3_optional(run)
    narr = find_narration(run)
    cues = (
        build_cues(parse_chunks(narr), find_segs_dir(run)) if narr and mp3 else []
    )
    if mp3 and cues:
        shot_durs = _shot_durations_from_cues(run, shots, cues)
    else:
        shot_durs = []
        for s in shots:
            t0 = _at_to_sec(s.get("t0"))
            t1 = _at_to_sec(s.get("t1"))
            shot_durs.append(max(0.5, t1 - t0) if t1 > t0 else 10.0)
    spans = _shot_chunk_spans(run, shots, len(parse_chunks(narr)) if narr else 0)
    canvas = compose.get("canvas") if isinstance(compose.get("canvas"), dict) else {}
    fps = int(canvas.get("fps") or _export_fps())
    audio_dur = media_duration(mp3) if mp3 else 0.0
    return {
        "compose": compose,
        "shots": shots,
        "shot_durs": shot_durs,
        "spans": spans,
        "cues": cues,
        "mp3": mp3,
        "narr": narr,
        "fps": fps,
        "audio_dur": audio_dur,
        "font": pick_ass_font(),
        "frame_w": WEEK_FRAME_W,
        "frame_h": WEEK_FRAME_H,
    }


def _flatten_plate_on_bg(plate: Path, bg_hex: str, tmpdir: Path) -> Path:
    """RGBA 盤先壓平到畫布色（原圖尺寸 JPEG），再疊在 lavfi 奶油底上（與 shot1/2 同型）。

    快取鍵＝plate mtime＋size（禁只比 mtime｜手改／cp -p 會讓舊 flat 永遠較新）。
    """
    st = plate.stat()
    stamp = f"{int(st.st_mtime)}_{st.st_size}"
    out = tmpdir / f"{plate.stem}_flat_{stamp}.jpg"
    if out.is_file():
        return out
    try:
        from PIL import Image
    except ImportError:
        raise SystemExit(
            "FAIL 合成需要 Pillow：PNG 盤須先壓平到 #F6F3EC（與 shot1/2 同型）"
        )
    h = bg_hex.lstrip("#")
    if len(h) != 6:
        h = "F6F3EC"
    bg = tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))
    im = Image.open(plate).convert("RGBA")
    base = Image.new("RGBA", im.size, bg + (255,))
    flat = Image.alpha_composite(base, im).convert("RGB")
    tmpdir.mkdir(parents=True, exist_ok=True)
    # 清同 stem 舊 flat，免堆 junk
    for old in tmpdir.glob(f"{plate.stem}_flat*.jpg"):
        if old != out:
            try:
                old.unlink()
            except OSError:
                pass
    flat.save(out, quality=95)
    return out


def _at_to_sec(raw: Any) -> float:
    s = str(raw or "0").strip()
    if re.fullmatch(r"\d+(\.\d+)?", s):
        return float(s)
    if ":" not in s:
        return float(s)
    head, ms = s, "0"
    if "." in s:
        head, ms = s.split(".", 1)
    parts = head.split(":")
    if len(parts) == 3:
        h, m, sec = int(parts[0]), int(parts[1]), int(parts[2])
        return h * 3600 + m * 60 + sec + float(f"0.{ms}")
    if len(parts) == 2:
        m, sec = int(parts[0]), int(parts[1])
        return m * 60 + sec + float(f"0.{ms}")
    return 0.0


def _load_compose(run: Path) -> dict[str, Any]:
    p = run / "deliver" / COMPOSE_NAME
    if not p.is_file():
        raise SystemExit(f"MISS {_rel(p)}")
    return json.loads(p.read_text(encoding="utf-8"))


def _compose_shots_ordered(run: Path) -> list[dict[str, Any]]:
    """分鏡列表（不依整軌 mp3／cues）。"""
    compose = _load_compose(run)
    shots = [s for s in (compose.get("shots") or []) if isinstance(s, dict)]
    shots.sort(key=lambda s: int(s.get("id") or 0))
    return shots


def _load_compose_for_shot(run: Path, shot_id: int) -> dict[str, Any]:
    """單鏡正本＝shot_pieces/shot_NN/compose.json；缺才回落全集 compose。"""
    from flash_shot_pieces import piece_dir  # noqa: WPS433

    piece_c = piece_dir(run, shot_id) / "compose.json"
    if piece_c.is_file() and piece_c.stat().st_size > 20:
        raw = json.loads(piece_c.read_text(encoding="utf-8"))
        if isinstance(raw, dict) and raw.get("shots"):
            return raw
    return _load_compose(run)


def _resolve_asset(run: Path, rid: str, resources: dict[str, Any]) -> Path | None:
    """只認本集 goods 內檔（local_ref）；禁回落 workspace resources/。"""
    meta = resources.get(rid) if isinstance(resources, dict) else None
    if not isinstance(meta, dict):
        return None
    ref = str(meta.get("local_ref") or "").strip()
    if not ref or ref.startswith("http"):
        return None
    candidates: list[Path] = []
    p = Path(ref)
    if p.is_absolute():
        candidates.append(p)
    else:
        candidates.append(run / ref)
        if ref.startswith("goods/week/"):
            tail = ref.split("goods/week/", 1)[-1]
            if "/" in tail:
                candidates.append(run / tail.split("/", 1)[1])
        candidates.append(OUT / ref)
        if ref.startswith("deliver/"):
            candidates.append(run / ref)
    for c in candidates:
        if c.is_file():
            return c.resolve()
    return None


def _plate_overlay_xy(
    plate_lay: dict[str, Any] | None,
    *,
    shot_id: int,
) -> str:
    """OpenArt 盤落點：compose 必寫 x,y（禁工人 0:0／居中）。"""
    if not isinstance(plate_lay, dict):
        raise SystemExit(f"FAIL shot {shot_id} 缺 SHOT-PLATE layer")
    if plate_lay.get("x") is None or plate_lay.get("y") is None:
        raise SystemExit(
            f"FAIL shot {shot_id} SHOT-PLATE 必須 x,y（見 P05／分鏡合成機械軸；禁默認居中）"
        )
    return f"{int(plate_lay['x'])}:{int(plate_lay['y'])}"


def _overlay_wh(
    lay: dict[str, Any],
    *,
    rid: str,
    path: Path,
    canvas_w: int,
    canvas_h: int,
) -> tuple[int, int]:
    w_px = lay.get("w")
    h_px = lay.get("h")
    if w_px is not None and h_px is not None:
        return max(16, int(w_px)), max(16, int(h_px))
    w_pct = float(lay.get("w_pct") or 14)
    w = max(64, int(canvas_w * w_pct / 100.0))
    is_logo = rid == "RES-02" or path.suffix.lower() == ".svg" and "logo" in path.name.lower()
    if is_logo:
        ar = 40.825 / 331.644
        h = max(36, int(w * ar))
    else:
        h = w
    return w, h


def _overlay_xy_top_right_cluster(
    *,
    w: int,
    h: int,
    canvas_w: int,
    margin: int,
    slot: str,
    logo_w: int,
) -> tuple[int, int]:
    y = margin
    if slot == "logo":
        x = canvas_w - margin - w
    else:
        x = canvas_w - margin - logo_w - 20 - w
    return x, y


def _overlay_xy_for_anchor(
    anchor: str,
    *,
    w: int,
    h: int,
    canvas_w: int,
    canvas_h: int,
    margin: int,
    slot: str,
    logo_w: int,
) -> tuple[int, int]:
    """JSON anchor 落點（禁非 top-right 仍塞右上）。"""
    from week_memo_video import _lyric_safe_bottom  # noqa: WPS433

    a = (anchor or "top-right").strip().lower()
    safe_b = _lyric_safe_bottom(canvas_h)
    if a == "top-right":
        return _overlay_xy_top_right_cluster(
            w=w, h=h, canvas_w=canvas_w, margin=margin, slot=slot, logo_w=logo_w
        )
    if a in ("top-left", "upper-left"):
        return margin, margin
    if a in ("bottom-left", "lower-left"):
        y = max(margin, canvas_h - safe_b - margin - h)
        return margin, y
    if a in ("bottom-right", "lower-right"):
        y = max(margin, canvas_h - safe_b - margin - h)
        return canvas_w - margin - w, y
    if a in ("mid-right", "center-right"):
        y = max(margin, (canvas_h - safe_b - h) // 2)
        return canvas_w - margin - w, y
    if a in ("mid-left", "center-left"):
        y = max(margin, (canvas_h - safe_b - h) // 2)
        return margin, y
    return canvas_w - margin - w, margin


def _shot_spec(compose: dict[str, Any], shot_id: int) -> dict[str, Any] | None:
    for sh in compose.get("shots") or []:
        if isinstance(sh, dict) and int(sh.get("id") or 0) == shot_id:
            return sh
    return None


def _plate_path(run: Path, rid: str, resources: dict[str, Any]) -> Path | None:
    p = _resolve_asset(run, rid, resources)
    if p:
        return p
    m = resources.get(rid) if isinstance(resources, dict) else None
    if isinstance(m, dict):
        uri = str(m.get("uri") or "")
        if uri.startswith("deliver/"):
            cand = run / uri
            if cand.is_file():
                return cand
    return None


def _circle_rgba_vf(w: int, h: int) -> str:
    r = min(w, h) // 2 - 2
    return (
        f"scale={w}:{h}:force_original_aspect_ratio=increase,"
        f"crop={w}:{h},format=rgba,"
        f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':"
        f"a='if(lte(hypot(X-W/2,Y-H/2),{r}),255,0)'"
    )


def _raster_if_svg(path: Path, cache: Path) -> Path:
    if path.suffix.lower() != ".svg":
        return path
    cache.mkdir(parents=True, exist_ok=True)
    out = cache / f"{path.stem}_raster.png"
    if out.is_file() and out.stat().st_mtime >= path.stat().st_mtime:
        return out
    subprocess.run(
        [
            "qlmanage",
            "-t",
            "-s",
            "512",
            "-o",
            str(cache),
            str(path),
        ],
        check=False,
        capture_output=True,
    )
    gen = cache / f"{path.name}.png"
    if gen.is_file():
        gen.replace(out)
        return out
    raise SystemExit(f"FAIL rasterize svg {path}")


def _compose_plate_kb_enabled() -> bool:
    """整張 OpenArt 底盤緩推鏡（預設關；建議與 WEEK_COMPOSE_PLATE_SCALE=1 同開）。"""
    return os.environ.get("WEEK_COMPOSE_PLATE_KB", "0").strip().lower() in (
        "1",
        "true",
        "yes",
    )


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _compose_plate_kb_zoom_range() -> tuple[float, float]:
    """底盤 zoompan 起迄（zoom 倍率）。

    KB 路線＝contain+pad 後再推鏡；預設 1.0→1.14（開場全圖在畫內）。
    覆寫：`WEEK_COMPOSE_PLATE_KB_Z0`／`Z1`。
    """
    z0 = _env_float("WEEK_COMPOSE_PLATE_KB_Z0", 1.0)
    z1 = _env_float("WEEK_COMPOSE_PLATE_KB_Z1", 1.14)
    z0 = max(0.35, min(z0, 2.0))
    z1 = max(z0 + 0.01, min(z1, 2.5))
    return z0, z1


def _plate_layer_scale_vf(
    plate_in: int,
    tw: int,
    th: int,
    *,
    fps: int,
    pixel_fmt: str,
    pad_color: str,
    plate_kb: bool,
) -> str:
    """底盤進 layer：KB＝contain+pad（開場全圖）；否則 cover crop。"""
    if plate_kb:
        return (
            f"[{plate_in}:v]scale={tw}:{th}:force_original_aspect_ratio=decrease,"
            f"pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2:color={pad_color},"
            f"format={pixel_fmt}"
        )
    return (
        f"[{plate_in}:v]scale={tw}:{th}:force_original_aspect_ratio=increase,"
        f"crop={tw}:{th},format={pixel_fmt},fps={fps}"
    )


def _plate_vf_with_optional_kb(
    plate_vf: str,
    *,
    pw: int,
    ph: int,
    fps: int,
    duration: float,
    pixel_fmt: str = "yuv420p",
) -> str:
    if not _compose_plate_kb_enabled():
        return plate_vf
    z0, z1 = _compose_plate_kb_zoom_range()
    tail = _zoompan_overlay_tail(
        pw,
        ph,
        fps,
        duration,
        0.05,
        duration,
        effect="fade",
        ken_burns=True,
        z_start=z0,
        z_peak=z1,
    )
    if not tail:
        return plate_vf
    buf = max(2.0, 1.08 / max(z0, 0.35))
    ss = f"scale={max(pw + 1, int(pw * buf))}:{max(ph + 1, int(ph * buf))}:flags=lanczos,"
    anchor = f"crop={pw}:{ph},"
    if anchor in plate_vf:
        return plate_vf.replace(anchor, f"{anchor}{ss}{tail},format={pixel_fmt}", 1)
    sfx = f",format={pixel_fmt}"
    if plate_vf.endswith(sfx) and f"pad={pw}:{ph}" in plate_vf:
        base = plate_vf[: -len(sfx)]
        return f"{base},{ss}{tail},format={pixel_fmt}"
    if "format=yuv420p" in plate_vf:
        return plate_vf.replace("format=yuv420p", f"{ss}{tail},format=yuv420p", 1)
    if "format=rgba" in plate_vf:
        return plate_vf.replace("format=rgba", f"{ss}{tail},format=rgba", 1)
    return plate_vf


def _compose_portrait_ken_burns(lay: dict[str, Any], rid: str) -> bool:
    motion = str(lay.get("motion") or "").strip().lower()
    if motion in ("ken_burns", "kb", "doc_zoom"):
        return True
    if motion in ("0", "static", "off"):
        return False
    raw = (os.environ.get("WEEK_COMPOSE_PORTRAIT_KB") or "0").strip().lower()
    if raw in ("0", "false", "no", "off"):
        return False
    crop = str(lay.get("crop") or "")
    return rid == "RES-01" or crop == "circle" or "portrait" in rid.lower()


def _zoompan_overlay_tail(
    w: int,
    h: int,
    fps: int,
    shot_dur: float,
    ent_dur: float,
    vis_dur: float,
    *,
    effect: str,
    ken_burns: bool,
    z_start: float = 1.0,
    z_peak: float = 1.08,
) -> str:
    ent_f = max(1, int(ent_dur * fps))
    tot_f = max(ent_f + 1, int(max(vis_dur, ent_dur) * fps))
    d_frames = max(tot_f + 1, int(shot_dur * fps) + 1)
    z_start = float(z_start)
    z_ent = 0.86
    if effect == "scale_in":
        z_peak = max(1.01, float(z_peak))
        z_expr = (
            f"if(lt(on\\,{ent_f})\\,{z_ent}+{1 - z_ent:.4f}*on/{ent_f},"
            f"if(lt(on\\,{tot_f})\\,1+{z_peak - 1:.4f}*(on-{ent_f})/({tot_f}-{ent_f})\\,{z_peak}))"
        )
    elif ken_burns:
        z0 = max(0.35, z_start)
        z1 = max(z0 + 0.01, min(float(z_peak), 2.5))
        z_expr = (
            f"if(lt(on\\,{tot_f})\\,{z0}+{z1 - z0:.4f}*on/{tot_f}\\,{z1})"
        )
    else:
        return ""
    return (
        f"zoompan=z='{z_expr}':"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={d_frames}:s={w}x{h}:fps={fps}"
    )


def _prep_overlay_vf(
    path: Path,
    *,
    w: int,
    h: int,
    effect: str,
    t_in: float,
    dur: float,
    circle: bool,
    fps: int = 25,
    shot_dur: float = 10.0,
    vis_dur: float = 10.0,
    ken_burns: bool = False,
) -> str:
    ext = path.suffix.lower()
    want_motion = ken_burns or effect == "scale_in"
    pad = int(max(w, h) * 1.18)
    if circle and want_motion:
        base = (
            f"scale={pad}:{pad}:force_original_aspect_ratio=increase,"
            f"crop={pad}:{pad},"
            f"{_zoompan_overlay_tail(w, h, fps, shot_dur, dur, vis_dur, effect=effect, ken_burns=ken_burns)},"
            f"format=rgba,{_circle_rgba_vf(w, h)}"
        )
    elif ext == ".svg":
        base = f"scale={w}:{h}"
    elif circle:
        base = _circle_rgba_vf(w, h)
    else:
        base = f"scale={w}:{h}:force_original_aspect_ratio=decrease,format=rgba"
    fade_d = dur if effect in ("fade", "scale_in") and dur > 0 else (
        dur if effect == "fade" and dur > 0 else 0
    )
    if fade_d > 0:
        base += f",fade=t=in:st={max(0.0, t_in):.3f}:d={fade_d:.3f}:alpha=1"
    if ext == ".png" or ext in {".jpg", ".jpeg", ".webp"}:
        if not circle:
            base += ",colorkey=0xFFFFFF:0.15:0.1"
    return base


def _overlay_position_expr(
    x: int,
    y: int,
    w: int,
    *,
    effect: str,
    t_in: float,
    dur: float,
    canvas_w: int,
) -> str:
    t_end = t_in + max(0.08, dur)
    if effect == "slide_left":
        x0 = canvas_w
        return (
            f"x='if(lt(t\\,{t_in:.3f})\\,{x0},"
            f"if(lt(t\\,{t_end:.3f})\\,{x}+({x0}-{x})*(1-(t-{t_in})/{t_end - t_in})\\,{x}))'"
            f":y={y}"
        )
    if effect == "slide_right":
        x0 = -w
        return (
            f"x='if(lt(t\\,{t_in:.3f})\\,{x0},"
            f"if(lt(t\\,{t_end:.3f})\\,{x}+({x0}-{x})*(1-(t-{t_in})/{t_end - t_in})\\,{x}))'"
            f":y={y}"
        )
    return f"x={x}:y={y}"


def render_shot_with_compose(
    run: Path,
    *,
    shot_id: int = 1,
    duration: float,
    out_mp4: Path,
    ass_path: Path | None = None,
    mp3: Path | None = None,
    width: int = 1920,
    height: int = 1080,
    fps: int = 25,
    plate_tmpdir: Path | None = None,
    mp3_start: float = 0.0,
) -> Path:
    """單鏡時長內：底盤 + compose layers（RES 等）疊加。"""
    from flash_video_spec import WEEK_FRAME_H, WEEK_FRAME_W  # noqa: WPS433

    width = width or WEEK_FRAME_W
    height = height or WEEK_FRAME_H
    compose = _load_compose_for_shot(run, shot_id)
    canvas = compose.get("canvas") if isinstance(compose.get("canvas"), dict) else {}
    bg_hex = str(canvas.get("bg") or "#F6F3EC").lstrip("#")
    pad_color = f"0x{bg_hex}"
    shot = _shot_spec(compose, shot_id)
    if not shot:
        raise SystemExit(f"MISS 本鏡 compose｜shot id={shot_id}")
    resources = compose.get("resources") or {}
    shot_t0 = _at_to_sec(shot.get("t0"))
    layers = sorted(
        [x for x in (shot.get("layers") or []) if isinstance(x, dict)],
        key=lambda x: int(x.get("z") or 0),
    )
    plate_rid = ""
    plate_lay: dict[str, Any] | None = None
    overlays: list[dict[str, Any]] = []
    for lay in layers:
        rid = str(lay.get("rid") or "")
        if rid.startswith("SHOT-"):
            plate_rid = rid
            plate_lay = lay
            continue
        # 2026-12-09：禁 RES／URI 疊圖（OpenArt 合不了）；舊稿殘層略過、不擋成片
        if rid.upper().startswith("RES-"):
            print(f"SKIP RES overlay {rid}（plate-only）", file=sys.stderr)
            continue
        overlays.append(lay)

    plate = _plate_path(run, plate_rid, resources) if plate_rid else None
    if plate is None:
        from flash_shot_pieces import piece_plate_path  # noqa: WPS433

        plate = piece_plate_path(run, shot_id)
    if plate is None or not plate.is_file():
        raise SystemExit(
            f"MISS 底盤｜shot_pieces/shot_{shot_id:02d}/plate.png（先 OpenArt）"
        )

    plate_xy = _plate_overlay_xy(plate_lay, shot_id=shot_id)
    plate_alpha = plate.suffix.lower() == ".png"
    if plate_alpha and plate_tmpdir is not None:
        plate = _flatten_plate_on_bg(plate, bg_hex, plate_tmpdir)
        plate_alpha = False
    plate_kb = _compose_plate_kb_enabled()
    cmd: list[str] = ["ffmpeg", "-y"]
    cmd += [
        "-f",
        "lavfi",
        "-i",
        f"color=c={pad_color}:s={width}x{height}:r={fps}",
    ]
    if plate_kb:
        cmd += ["-loop", "1", "-i", str(plate)]
    else:
        cmd += [
            "-loop",
            "1",
            "-t",
            f"{duration:.3f}",
            "-i",
            str(plate),
        ]
    plate_in = 1
    ov_items: list[tuple[dict[str, Any], Path]] = []
    raster_cache = run / "deliver" / "storyboard_refs" / "_raster"
    for lay in overlays:
        p = _resolve_asset(run, str(lay.get("rid")), resources)
        if p and p.is_file():
            p = _raster_if_svg(p, raster_cache)
            ov_items.append((lay, p))
        else:
            print(f"SKIP overlay MISS {lay.get('rid')}", file=sys.stderr)

    for _, p in ov_items:
        cmd += ["-loop", "1", "-t", f"{duration:.3f}", "-i", str(p)]

    has_audio = mp3 and mp3.is_file()
    if has_audio:
        if mp3_start > 0.01:
            cmd += ["-ss", f"{mp3_start:.3f}"]
        cmd += ["-i", str(mp3)]

    plate_inn = plate_lay.get("in") if isinstance(plate_lay, dict) else {}
    plate_outn = plate_lay.get("out") if isinstance(plate_lay, dict) else {}
    if isinstance(plate_inn, dict) and plate_inn.get("at"):
        p_t_in = _layer_at_in_shot(shot, plate_inn.get("at"))
    else:
        p_t_in = 0.0
    if isinstance(plate_outn, dict) and plate_outn.get("at"):
        p_t_out = _layer_at_in_shot(shot, plate_outn.get("at"))
    else:
        p_t_out = duration
    p_t_in = max(0.0, p_t_in)
    p_t_out = max(p_t_in + 0.05, min(duration, p_t_out))
    p_dur = float(plate_inn.get("dur_sec") or 0.5) if isinstance(plate_inn, dict) else 0.5
    p_effect = str(plate_inn.get("effect") or "fade") if isinstance(plate_inn, dict) else "fade"
    hold = _hold_frame_through_shot_audio()
    plate_enable = (
        f"gte(t\\,{p_t_in:.3f})"
        if hold
        else f"between(t\\,{p_t_in:.3f}\\,{p_t_out:.3f})"
    )

    fc: list[str] = []
    # 圖層 1＝ffmpeg 背景板；OpenArt 透明盤依 layers[] in/out 疊上（與 RES 同一時鐘，相對 shot t0）
    plate_native = _openart_plate_no_scale()
    if plate_kb:
        # 推鏡＝contain+pad + zoompan（單幀 -loop 1）；禁 PIL 預生成分叉
        plate_native = False
    if plate_alpha:
        if plate_native:
            plate_vf = f"[{plate_in}:v]format=rgba,fps={fps}"
        else:
            tw = max(1, int(plate_lay.get("w") or width)) if isinstance(plate_lay, dict) else width
            th = max(1, int(plate_lay.get("h") or height)) if isinstance(plate_lay, dict) else height
            plate_vf = _plate_layer_scale_vf(
                plate_in,
                tw,
                th,
                fps=fps,
                pixel_fmt="rgba",
                pad_color=pad_color,
                plate_kb=plate_kb,
            )
            plate_vf = _plate_vf_with_optional_kb(
                plate_vf,
                pw=tw,
                ph=th,
                fps=fps,
                duration=duration,
                pixel_fmt="rgba",
            )
        if p_effect == "fade" and p_dur > 0:
            plate_vf += f",fade=t=in:st={p_t_in:.3f}:d={p_dur:.3f}:alpha=1"
        plate_vf += "[fg]"
        fc.append(plate_vf)
        fc.append(
            f"[0:v][fg]overlay={plate_xy}:format=auto:enable='{plate_enable}',"
            f"format=yuv420p,fps={fps}[base]"
        )
    else:
        if plate_native:
            plate_vf = f"[{plate_in}:v]format=yuv420p,fps={fps}[platepad]"
            fc.append(plate_vf)
        else:
            tw = max(1, int(plate_lay.get("w") or width)) if isinstance(plate_lay, dict) else width
            th = max(1, int(plate_lay.get("h") or height)) if isinstance(plate_lay, dict) else height
            plate_vf = _plate_layer_scale_vf(
                plate_in,
                tw,
                th,
                fps=fps,
                pixel_fmt="yuv420p",
                pad_color=pad_color,
                plate_kb=plate_kb,
            )
            plate_vf = _plate_vf_with_optional_kb(
                plate_vf,
                pw=tw,
                ph=th,
                fps=fps,
                duration=duration,
                pixel_fmt="yuv420p",
            )
            if p_effect == "fade" and p_dur > 0:
                plate_vf += f",fade=t=in:st={p_t_in:.3f}:d={p_dur:.3f}:alpha=1"
            plate_vf += "[platepad]"
            fc.append(plate_vf)
        if p_effect == "fade" and p_dur > 0 and plate_native:
            # fade 須在 overlay 後較複雜；OpenArt 盤多為 PNG alpha 路徑
            pass
        fc.append(
            f"[0:v][platepad]overlay={plate_xy}:enable='{plate_enable}'[base]"
        )
    prev = "base"
    margin = 56
    sizes: list[tuple[dict[str, Any], Path, int, int, str]] = []
    for lay, path in ov_items:
        rid = str(lay.get("rid") or "")
        w, h = _overlay_wh(lay, rid=rid, path=path, canvas_w=width, canvas_h=height)
        slot = "logo" if rid == "RES-02" else "other"
        sizes.append((lay, path, w, h, slot))
    logo_w = next((w for _, _, w, _, s in sizes if s == "logo"), 0)

    oi = plate_in + 1
    for lay, path, w, h, slot in sizes:
        rid = str(lay.get("rid") or "")
        inn = lay.get("in") if isinstance(lay.get("in"), dict) else {}
        outn = lay.get("out") if isinstance(lay.get("out"), dict) else {}
        t_in = _layer_at_in_shot(shot, inn.get("at"))
        t_out = _layer_at_in_shot(shot, outn.get("at"))
        if t_out <= 0 or t_out > duration:
            t_out = duration
        vis_end = duration if hold else t_out
        dur = float(inn.get("dur_sec") or 0.5)
        effect = str(inn.get("effect") or "fade")
        crop = str(lay.get("crop") or "")
        circle = crop == "circle" or rid == "RES-01" or "portrait" in rid.lower()
        ken_burns = circle and _compose_portrait_ken_burns(lay, rid)
        vis_dur = max(0.25, vis_end - max(0.0, t_in))
        if lay.get("x") is not None and lay.get("y") is not None:
            x, y = int(lay["x"]), int(lay["y"])
        else:
            anchor = str(lay.get("anchor") or "top-right")
            x, y = _overlay_xy_for_anchor(
                anchor,
                w=w,
                h=h,
                canvas_w=width,
                canvas_h=height,
                margin=margin,
                slot=slot,
                logo_w=logo_w,
            )
        vf = _prep_overlay_vf(
            path,
            w=w,
            h=h,
            effect=effect,
            t_in=max(0.0, t_in),
            dur=dur,
            circle=circle,
            fps=fps,
            shot_dur=duration,
            vis_dur=vis_dur,
            ken_burns=ken_burns,
        )
        pos = _overlay_position_expr(
            x,
            y,
            w,
            effect=effect,
            t_in=max(0.0, t_in),
            dur=dur,
            canvas_w=width,
        )
        tag_in = f"ov{oi}"
        tag_out = f"vx{oi}"
        fc.append(f"[{oi}:v]{vf}[{tag_in}]")
        enable = (
            f"gte(t\\,{max(0, t_in):.3f})"
            if hold
            else f"between(t\\,{max(0, t_in):.3f}\\,{vis_end:.3f})"
        )
        fc.append(f"[{prev}][{tag_in}]overlay={pos}:enable='{enable}'[{tag_out}]")
        prev = tag_out
        oi += 1

    if ass_path and ass_path.is_file():
        ass_esc = (
            str(ass_path)
            .replace("\\", "/")
            .replace(":", "\\:")
            .replace("'", "\\'")
        )
        fc.append(f"[{prev}]ass={ass_esc}[vout]")
    else:
        fc.append(f"[{prev}]null[vout]")

    cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]"]
    if has_audio:
        aud_i = plate_in + 1 + len(ov_items)
        cmd += [
            "-map",
            f"{aud_i}:a",
            "-t",
            f"{duration:.3f}",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
        ]
    cmd += [
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "20",
        "-r",
        str(fps),
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
    ]
    if not has_audio:
        cmd += ["-t", f"{duration:.3f}"]
    cmd += [str(out_mp4)]
    subprocess.run(cmd, check=True)
    return out_mp4


def _input_has_audio(path: Path) -> bool:
    """分鏡 mp4 是否內含音軌（merge 用 segment audio concat）。"""
    if not path.is_file():
        return False
    if shutil.which("ffprobe"):
        r = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "a",
                "-show_entries",
                "stream=codec_type",
                "-of",
                "csv=p=0",
                str(path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        return bool((r.stdout or "").strip())
    if shutil.which("ffmpeg"):
        r = subprocess.run(
            ["ffmpeg", "-i", str(path)],
            capture_output=True,
            text=True,
            check=False,
        )
        blob = (r.stderr or "") + (r.stdout or "")
        return bool(re.search(r"Stream #\d+:\d+.*Audio:", blob))
    return False


def _concat_compose_shots_copy(
    segments: list[tuple[Path, float]],
    out_mp4: Path,
) -> None:
    """各鏡 mp4 已含口播＋燒字 → concat demuxer 串接，不重掛 mp3、不重編。"""
    if not shutil.which("ffmpeg"):
        raise SystemExit(
            "需要 ffmpeg（PATH 內找不到）｜Mac：brew install ffmpeg；"
            "O25 sidecar 須與終端同一 PATH"
        )
    paths = [p for p, _ in segments]
    if not paths:
        raise SystemExit("無分鏡可合併")
    if len(paths) == 1:
        shutil.copy2(paths[0], out_mp4)
        return
    import tempfile

    with tempfile.TemporaryDirectory(prefix="wl_compose_concat_") as td:
        lst = Path(td) / "list.txt"
        lst.write_text(
            "".join(f"file '{p.resolve()}'\n" for p in paths),
            encoding="utf-8",
        )
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(lst),
                "-c",
                "copy",
                "-movflags",
                "+faststart",
                str(out_mp4),
            ],
            check=True,
        )


def _encode_compose_xfade(
    segments: list[tuple[Path, float]],
    mp3: Path,
    out_mp4: Path,
    ass_path: Path,
    *,
    fps: int,
    fade: float,
) -> None:
    """多段 compose 鏡 concat（預設各鏡 mp4 已含口播）+ 全軌 ASS。"""
    n = len(segments)
    if not shutil.which("ffmpeg"):
        raise SystemExit(
            "需要 ffmpeg（PATH 內找不到）｜Mac：brew install ffmpeg；"
            "O25 sidecar 須與終端同一 PATH"
        )
    ass_esc = (
        str(ass_path).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    )
    cmd: list[str] = ["ffmpeg", "-y"]
    durations = [d for _, d in segments]
    for path, _dur in segments:
        cmd += ["-i", str(path)]
    use_seg_audio = n > 0 and all(_input_has_audio(p) for p, _ in segments)
    aud_i: int | None = None
    if not use_seg_audio:
        cmd += ["-i", str(mp3)]
        aud_i = n
    fc: list[str] = [
        f"[{i}:v]fps={fps},format=yuv420p[v{i}]" for i in range(n)
    ]
    if use_seg_audio and n > 1:
        fc += [f"[{i}:a]aresample=async=1:first_pts=0[a{i}]" for i in range(n)]
    out_a = "acat"
    if fade <= 0:
        if n == 1:
            fc.append(f"[v0]ass={ass_esc}[vout]")
        else:
            v_in = "".join(f"[v{i}]" for i in range(n))
            if use_seg_audio:
                # concat v=1:a=1 須 v,a 交錯，禁先全 v 再全 a
                va_in = "".join(f"[v{i}][a{i}]" for i in range(n))
                fc.append(f"{va_in}concat=n={n}:v=1:a=1[vcat][{out_a}]")
            else:
                fc.append(f"{v_in}concat=n={n}:v=1:a=0[vcat]")
            fc.append(f"[vcat]ass={ass_esc}[vout]")
    else:
        prev = "v0"
        acc = durations[0]
        for i in range(1, n):
            offset = max(0.05, acc - fade)
            mid = f"vx{i}" if i < n - 1 else "vpre"
            fc.append(
                f"[{prev}][v{i}]xfade=transition=fade:duration={fade:.3f}:"
                f"offset={offset:.3f}[{mid}]"
            )
            prev = mid
            acc = acc + durations[i] - fade
        fc.append(f"[{prev}]ass={ass_esc}[vout]")
        use_seg_audio = False
    cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]"]
    if use_seg_audio:
        if n > 1:
            cmd += ["-map", f"[{out_a}]"]
        else:
            cmd += ["-map", "0:a"]
    elif aud_i is not None:
        cmd += ["-map", f"{aud_i}:a", "-shortest"]
    cmd += [
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "20",
        "-r",
        str(fps),
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)


def render_compose_shot(
    run: Path,
    shot_id: int,
    *,
    with_review_audio: bool = True,
    out_mp4: Path | None = None,
) -> Path:
    """單鏡審片 → shot_pieces/shot_NN/movie.mp4（自洽：本鏡旁白／mp3／歌詞／compose）。"""
    import json

    from flash_shot_pieces import (  # noqa: WPS433
        piece_dir,
        piece_review_ass_path,
        piece_video_path,
    )
    from flash_video_spec import WEEK_FRAME_H, WEEK_FRAME_W  # noqa: WPS433
    from goods_write_archive import prepare_replace, write_text  # noqa: WPS433
    from make_yt_video import media_duration, pick_ass_font  # noqa: WPS433
    from week_memo_video import _export_fps, write_ass_week  # noqa: WPS433

    run = run.resolve()
    compose = _load_compose_for_shot(run, shot_id)
    shots = [s for s in (compose.get("shots") or []) if isinstance(s, dict)]
    shot_meta = next((s for s in shots if int(s.get("id") or 0) == shot_id), None)
    if not shot_meta:
        raise SystemExit(f"MISS 本鏡 compose｜shot id={shot_id}")
    canvas = compose.get("canvas") if isinstance(compose.get("canvas"), dict) else {}
    fps = int(canvas.get("fps") or _export_fps())
    frame_w = int(canvas.get("w") or WEEK_FRAME_W)
    frame_h = int(canvas.get("h") or WEEK_FRAME_H)
    font = pick_ass_font()

    shot_home = piece_dir(run, shot_id)
    shot_home.mkdir(parents=True, exist_ok=True)
    shots_dir = _storyboard_shots_dir(run)  # plates_tmp／合併相容
    out = out_mp4 or piece_video_path(run, shot_id)
    arch = prepare_replace(out, note=f"compose_shot_{shot_id:02d}")
    if arch:
        print(f"archive ← {arch}", flush=True)
    plate_tmp = shot_home / "_plates_tmp"
    plate_tmp.mkdir(parents=True, exist_ok=True)

    ass_path: Path | None = None
    mp3: Path | None = None
    mp3_start = 0.0
    # 片長預設＝本鏡 compose 表頭；有口播則改跟本鏡 mp3
    t0 = _at_to_sec(shot_meta.get("t0"))
    t1 = _at_to_sec(shot_meta.get("t1"))
    dur = max(0.5, t1 - t0) if t1 > t0 else 10.0

    if with_review_audio:
        per_mp3 = _per_shot_narration_mp3(run, shot_id)
        if not per_mp3:
            raise SystemExit(
                f"MISS shot_pieces/shot_{shot_id:02d}/audio.mp3｜先①口播（禁用全集 mp3）"
            )
        mp3 = per_mp3
        ad = media_duration(mp3)
        if ad and ad > 0.15:
            dur = float(ad)
        shot_cues = _shot_piece_review_cues(run, shot_id, mp3)
        if not shot_cues:
            raise SystemExit(
                f"MISS shot_pieces/shot_{shot_id:02d}/narration.txt｜"
                "歌詞只吃本鏡旁白（禁用全集 hormone／segs）"
            )
        ass_path = piece_review_ass_path(run, shot_id)
        write_ass_week(shot_cues, ass_path, font, frame_w, frame_h)
        print(
            f"audio 鏡 {shot_id}: shot_pieces 自洽 ({dur:.1f}s)｜"
            f"旁白→歌詞→mp3→mp4",
            flush=True,
        )

    render_shot_with_compose(
        run,
        shot_id=shot_id,
        duration=dur,
        out_mp4=out,
        ass_path=ass_path,
        mp3=mp3,
        fps=fps,
        plate_tmpdir=plate_tmp,
        mp3_start=mp3_start,
        width=frame_w,
        height=frame_h,
    )
    manifest_p = shots_dir / SHOTS_MANIFEST
    manifest: dict[str, Any] = {"schema": "worldlens.compose_shots_manifest/v1", "shots": []}
    if manifest_p.is_file():
        try:
            manifest = json.loads(manifest_p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    rows = [
        x
        for x in (manifest.get("shots") or [])
        if int(x.get("id") or 0) != shot_id
    ]
    rows.append(
        {
            "id": shot_id,
            "name": shot_meta.get("name"),
            "duration_sec": round(dur, 3),
            "audio_t0": 0.0,
            "mp4": f"deliver/shot_pieces/shot_{shot_id:02d}/movie.mp4",
            "status": "pending",
        }
    )
    rows.sort(key=lambda x: int(x.get("id") or 0))
    manifest["shots"] = rows
    manifest["merge_ready"] = False
    write_text(
        manifest_p,
        json.dumps(manifest, ensure_ascii=False, indent=2),
        note="compose_shots_manifest",
    )
    print(f"OK shot {shot_id} → {_rel(out)} ({dur:.1f}s)", flush=True)
    return out


def render_compose_all_shots(
    run: Path,
    *,
    with_review_audio: bool = True,
    shot_ids: list[int] | None = None,
) -> list[Path]:
    """全部鏡 → shot_pieces/shot_NN/movie.mp4（各鏡自洽 mp3；審核後 --merge-shots）。"""
    shots = _compose_shots_ordered(run)
    ids = shot_ids or [int(s.get("id") or 0) for s in shots]
    outs: list[Path] = []
    for sid in ids:
        if sid < 1:
            continue
        outs.append(
            render_compose_shot(run, sid, with_review_audio=with_review_audio)
        )
    print(f"分鏡獨立完成 {len(outs)} 鏡鏡｜審核後：week_capcut_worker --merge-shots", flush=True)
    return outs


def merge_compose_shots(run: Path, *, out_mp4: Path | None = None) -> Path:
    """串接各鏡 movie.mp4（鏡內已含本鏡 mp3＋字幕）→ deliver/yt_upload.mp4。"""
    from goods_write_archive import prepare_replace  # noqa: WPS433
    from make_yt_video import media_duration  # noqa: WPS433

    run = run.resolve()
    shots = _compose_shots_ordered(run)
    shots_dir = _storyboard_shots_dir(run)
    manifest_p = shots_dir / SHOTS_MANIFEST
    if not manifest_p.is_file():
        raise SystemExit(f"MISS {_rel(manifest_p)}（先 --render-shots）")
    from flash_shot_pieces import resolve_shot_video  # noqa: WPS433

    segments: list[tuple[Path, float]] = []
    silent: list[int] = []
    for shot in shots:
        sid = int(shot.get("id") or 0)
        if sid < 1:
            continue
        p = resolve_shot_video(run, sid)
        if not p:
            raise SystemExit(
                f"MISS shot_pieces/shot_{sid:02d}/movie.mp4（先 --render-shots 或 --render-shot {sid}）"
            )
        if not _input_has_audio(p):
            silent.append(sid)
        ad = media_duration(p)
        dur = float(ad) if ad and ad > 0.1 else max(
            0.5,
            _at_to_sec(shot.get("t1")) - _at_to_sec(shot.get("t0")),
        )
        segments.append((p, dur))
    if silent:
        raise SystemExit(
            "FAIL 併片：鏡 "
            + ",".join(f"{i:02d}" for i in silent)
            + " 的 movie.mp4 無音軌｜正路＝各鏡 shot_pieces/audio.mp3 → "
            "--render-shots（禁整軌 audio/*.mp3 併入）"
        )
    deliver = run / "deliver"
    out = out_mp4 or (deliver / "yt_upload.mp4")
    arch = prepare_replace(out, note="week_compose_merge")
    if arch:
        print(f"archive ← {arch}", flush=True)
    print(
        f"merge: {len(segments)}× movie.mp4 → {out.name}（concat copy｜各鏡自含口播）",
        flush=True,
    )
    _concat_compose_shots_copy(segments, out)
    import json

    from goods_write_archive import write_text  # noqa: WPS433

    manifest = json.loads(manifest_p.read_text(encoding="utf-8"))
    manifest["merge_ready"] = True
    manifest["merged_to"] = f"deliver/{out.name}"
    write_text(manifest_p, json.dumps(manifest, ensure_ascii=False, indent=2), note="compose_shots_merged")
    print(f"merged {len(segments)} shots → {_rel(out)}", flush=True)
    return out


def render_week_compose_full(run: Path, *, out_mp4: Path | None = None) -> Path:
    """【一次全做】= render_shots + merge（審核流程請分步）。"""
    render_compose_all_shots(run, with_review_audio=True)
    return merge_compose_shots(run, out_mp4=out_mp4)


def main() -> int:
    ap = argparse.ArgumentParser(description="分鏡 compose 疊層渲染")
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--shot", type=int, default=1)
    ap.add_argument("--duration", type=float, default=10.0)
    ap.add_argument("--output", type=Path, default=None)
    ap.add_argument(
        "--full",
        action="store_true",
        help="全片多鏡 compose 串接 → deliver/yt_upload.mp4",
    )
    args = ap.parse_args()
    run = args.run if args.run.is_absolute() else OUT / args.run
    run = run.resolve()
    if args.full:
        out = render_week_compose_full(run, out_mp4=args.output)
        print(f"OK {_rel(out)}")
        return 0
    out = args.output or (run / "deliver" / "storyboard_compose_preview.mp4")
    mp3 = None
    for pattern in ("audio/ep_auto_1p2x.mp3", "audio/ep_auto_1p0x.mp3", "audio/*.mp3"):
        hits = sorted(run.glob(pattern.replace("audio/", "audio/")))
        if hits:
            mp3 = hits[0]
            break
    ass = run / "deliver" / "lyrics_capcut_preview.ass"
    if not ass.is_file():
        ass = None
    render_shot_with_compose(
        run,
        shot_id=args.shot,
        duration=args.duration,
        out_mp4=out,
        ass_path=ass,
        mp3=mp3,
    )
    print(f"OK {_rel(out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())