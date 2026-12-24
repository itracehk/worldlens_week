#!/usr/bin/env python3
"""匯報 P05：有限張分鏡靜幀 → 時間軸合成（淡入換鏡）+ P04 底欄歌詞。

省錢路線：不重燒 AI 影片；`shot_XX.jpg` × N + 口播。
正本：`migration_prompts/P05_畫面備忘卡.md`（鏡像 `flash_week_spec_sync`）
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

PKG = Path(__file__).resolve().parent

SHOT_TIME_RE = re.compile(
    r"^##\s*分鏡\s*(\d+)\s*｜.+?[（(](\d{1,2}):(\d{2})\s*[–\-—]\s*(\d{1,2}):(\d{2})",
    re.M,
)
MEMO_SHOT_HEAD_RE = re.compile(r"^##\s*分鏡\s*(\d+)\s*｜", re.M)
MEMO_NARRATION_INLINE_RE = re.compile(
    r"^##\s*分鏡\s*(\d+)\s*｜.+$[\s\S]*?^- \*\*對應講稿\*\*：\s*(.+)$",
    re.M,
)


def _mmss(mm: str, ss: str) -> float:
    return int(mm) * 60 + int(ss)


def _extract_narration_block(section: str) -> str:
    """從單鏡 memo 段抽出「對應講稿」（可多行；舊稿激素標由對齊層剝離）。"""
    lines = (section or "").splitlines()
    out: list[str] = []
    mode = False
    for line in lines:
        if re.match(r"^\s*-\s*\*\*對應講稿\*\*\s*：", line):
            mode = True
            tail = re.sub(r"^\s*-\s*\*\*對應講稿\*\*\s*：\s*", "", line).strip()
            if tail:
                out.append(tail)
            continue
        if mode:
            if re.match(r"^\s*-\s*\*\*", line) or re.match(r"^##\s", line):
                break
            s = line.strip()
            if not s:
                if out:
                    break
                continue
            # 縮排續行／標籤句
            out.append(s)
    return "\n".join(out).strip()


def parse_memo_narration_blocks(memo: Path) -> list[tuple[int, str]]:
    """分鏡備忘「對應講稿」全文（鏡號升序｜多行可）。"""
    if not memo.is_file():
        return []
    text = memo.read_text(encoding="utf-8", errors="replace")
    heads = list(MEMO_SHOT_HEAD_RE.finditer(text))
    rows: list[tuple[int, str]] = []
    if heads:
        for i, m in enumerate(heads):
            num = int(m.group(1))
            start = m.start()
            end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
            body = _extract_narration_block(text[start:end])
            if body:
                rows.append((num, body))
    if not rows:
        # 舊單行相容
        for m in MEMO_NARRATION_INLINE_RE.finditer(text):
            num = int(m.group(1))
            body = m.group(2).strip()
            if body:
                rows.append((num, body))
    rows.sort(key=lambda x: x[0])
    return rows


def _norm_chunk_match(s: str) -> str:
    from make_yt_video import strip_keep_markup  # noqa: WPS433
    from narration_format import strip_hormone_line  # noqa: WPS433

    body = strip_hormone_line(s)
    body, _ = strip_keep_markup(body)
    body = re.sub(r"[\s\u3000]+", "", body)
    body = re.sub(r"[〔〕\[\]\(\)（）]", "", body)
    return body


def shot_chunk_spans_from_memo(
    memo: Path,
    chunks: list[tuple[str, int, list[str]]],
    shot_count: int,
) -> list[tuple[int, int]] | None:
    """依 memo「對應講稿」起句對齊 TTS chunk 邊界（禁權重四捨五入漏句）。"""
    blocks = parse_memo_narration_blocks(memo)
    if not blocks or len(blocks) != shot_count:
        return None
    nc = len(chunks)
    if nc <= 0:
        return None
    starts: list[int] = []
    used: set[int] = set()
    for _num, block in blocks:
        nb = _norm_chunk_match(block)
        if len(nb) < 8:
            return None
        head = nb[:20]
        found = -1
        for ci, (body, _pause, _tags) in enumerate(chunks):
            if ci in used:
                continue
            cb = _norm_chunk_match(body)
            if not cb:
                continue
            if cb in nb or nb.startswith(cb) or cb.startswith(head) or head in cb:
                found = ci
                break
        if found < 0:
            for ci, (body, _pause, _tags) in enumerate(chunks):
                if ci in used:
                    continue
                cb = _norm_chunk_match(body)
                if cb[:12] and cb[:12] in nb:
                    found = ci
                    break
        if found < 0:
            return None
        starts.append(found)
        used.add(found)
    if starts != sorted(starts):
        return None
    spans: list[tuple[int, int]] = []
    for i, c0 in enumerate(starts):
        c1 = starts[i + 1] if i + 1 < len(starts) else nc
        if c0 >= c1:
            return None
        spans.append((c0, c1))
    return spans


def parse_shot_timeline(memo: Path) -> list[tuple[int, float, float]]:
    if not memo.is_file():
        return []
    text = memo.read_text(encoding="utf-8", errors="replace")
    rows: list[tuple[int, float, float]] = []
    for m in SHOT_TIME_RE.finditer(text):
        num = int(m.group(1))
        t0 = _mmss(m.group(2), m.group(3))
        t1 = _mmss(m.group(4), m.group(5))
        if t1 <= t0:
            t1 = t0 + 5.0
        rows.append((num, t0, t1))
    rows.sort(key=lambda x: x[0])
    return rows


def shot_image(frames_dir: Path, num: int) -> Path | None:
    for name in (
        f"shot_{num:02d}.png",
        f"shot_{num:02d}.jpg",
        f"shot_{num}.png",
        f"shot_{num}.jpg",
    ):
        p = frames_dir / name
        if p.is_file():
            return p
    return None


def build_shot_segments(
    timeline: list[tuple[int, float, float]],
    frames_dir: Path,
    audio_dur: float,
) -> tuple[list[tuple[Path, float]], list[tuple[int, float, float]]]:
    """→ ([(圖, 秒), …], 時間軸紀錄)。"""
    segments: list[tuple[Path, float]] = []
    applied: list[tuple[int, float, float]] = []
    for i, (num, t0, t1) in enumerate(timeline):
        img = shot_image(frames_dir, num)
        if img is None:
            raise SystemExit(f"MISS 分鏡圖 shot_{num:02d}（png/jpg｜{frames_dir}）")
        if i + 1 < len(timeline):
            t_end = timeline[i + 1][1]
        else:
            t_end = max(t1, audio_dur)
        dur = max(0.25, t_end - t0)
        applied.append((num, t0, t_end))
        segments.append((img, dur))
    return segments, applied


def build_shot_segments_equal(
    timeline: list[tuple[int, float, float]],
    frames_dir: Path,
    total_sec: float,
    *,
    fade: float,
) -> list[tuple[Path, float]]:
    """試剪用：N 鏡均分 total_sec（扣 xfade），短時軸內快換全部分鏡。"""
    n = len(timeline)
    if n < 1:
        return []
    fade = max(0.0, fade) if n > 1 else 0.0
    d_each = max(0.25, (total_sec + fade * (n - 1)) / n)
    segments: list[tuple[Path, float]] = []
    for num, _t0, _t1 in timeline:
        img = shot_image(frames_dir, num)
        if img is None:
            raise SystemExit(f"MISS shot_{num:02d}（png/jpg｜{frames_dir}）")
        segments.append((img, d_each))
    return segments


def _crossfade_sec() -> float:
    raw = (os.environ.get("WEEK_MEMO_CROSSFADE") or "0.5").strip()
    try:
        v = float(raw)
    except ValueError:
        v = 0.5
    return max(0.0, min(v, 2.0))


def _frame_fit() -> str:
    """safe＝整圖進中卡、底欄留給歌詞（預設）；letterbox＝全幅等比補邊；cover＝滿寬裁高（易壓歌詞）。"""
    raw = (os.environ.get("WEEK_MEMO_FIT") or "safe").strip().lower()
    return raw if raw in ("safe", "cover", "letterbox") else "safe"


def _ken_burns_enabled() -> bool:
    raw = (os.environ.get("WEEK_MEMO_KEN_BURNS") or "0").strip().lower()
    return raw not in ("0", "false", "no", "off")


def _export_fps() -> int:
    raw = (os.environ.get("WEEK_MEMO_FPS") or "25").strip()
    try:
        fps = int(raw)
    except ValueError:
        fps = 25
    return max(1, min(fps, 60))


def _lyric_safe_bottom(height: int) -> int:
    from flash_video_spec import WEEK_MEMO_LYRIC_SAFE_BOTTOM  # noqa: WPS433

    raw = (os.environ.get("WEEK_MEMO_LYRIC_SAFE_BOTTOM") or str(WEEK_MEMO_LYRIC_SAFE_BOTTOM)).strip()
    try:
        v = int(raw)
    except ValueError:
        v = WEEK_MEMO_LYRIC_SAFE_BOTTOM
    return max(100, min(v, max(100, height // 3)))


def _scale_vf(width: int, height: int, fit: str) -> str:
    from flash_video_spec import WEEK_MEMO_BG_FFMPEG  # noqa: WPS433

    if fit == "letterbox":
        return (
            f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color={WEEK_MEMO_BG_FFMPEG},"
            "format=yuv420p,setsar=1"
        )
    if fit == "safe":
        # 方圖／高圖不裁：縮進「畫面高−底欄」；頂對齊；底欄同色留給 ASS 歌詞
        content_h = max(480, height - _lyric_safe_bottom(height))
        return (
            f"scale={width}:{content_h}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:0:color={WEEK_MEMO_BG_FFMPEG},"
            "format=yuv420p,setsar=1"
        )
    # cover：滿寬裁高（舊行為；人點 WEEK_MEMO_FIT=cover 才用）
    return (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},format=yuv420p,setsar=1"
    )


def _per_shot_video_vf(
    *,
    width: int,
    height: int,
    fit: str,
    dur: float,
    ken_burns: bool,
    fps: int,
) -> str:
    base = _scale_vf(width, height, fit)
    if not ken_burns:
        return f"{base},fps={fps}"
    frames = max(2, int(dur * fps) + 2)
    zoom_end = 1.15
    return (
        f"{base},"
        f"zoompan=z='min({zoom_end},1+{zoom_end - 1:.4f}*on/{frames})':"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={frames}:s={width}x{height}:fps={fps}"
    )


def encode_shot_timeline_xfade(
    segments: list[tuple[Path, float]],
    mp3: Path,
    out_mp4: Path,
    ass_path: Path,
    *,
    width: int,
    height: int,
    fade: float,
    fit: str | None = None,
    ken_burns: bool | None = None,
    fps: int | None = None,
) -> None:
    """N 張分鏡 + xfade + ASS。"""
    n = len(segments)
    fit = fit or _frame_fit()
    ken_burns = _ken_burns_enabled() if ken_burns is None else ken_burns
    fps = _export_fps() if fps is None else fps
    ass_esc = str(ass_path).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    cmd: list[str] = ["ffmpeg", "-y"]
    durations = [d for _, d in segments]
    for path, dur in segments:
        t_in = dur + (fade if fade > 0 and n > 1 else 0) + 0.05
        cmd += ["-loop", "1", "-t", f"{t_in:.3f}", "-i", str(path)]
    cmd += ["-i", str(mp3)]
    aud_i = n
    fc: list[str] = [
        f"[{i}:v]{_per_shot_video_vf(width=width, height=height, fit=fit, dur=durations[i], ken_burns=ken_burns, fps=fps)}[v{i}]"
        for i in range(n)
    ]
    if n == 1 or fade <= 0:
        fc.append(f"[v0]ass={ass_esc}[vout]")
    else:
        prev = "v0"
        acc = durations[0]
        for i in range(1, n):
            offset = max(0.05, acc - fade)
            mid = f"vx{i}" if i < n - 1 else "vpre"
            fc.append(
                f"[{prev}][v{i}]xfade=transition=fade:duration={fade:.3f}:offset={offset:.3f}[{mid}]"
            )
            prev = mid
            acc = acc + durations[i] - fade
        fc.append(f"[{prev}]ass={ass_esc}[vout]")
    cmd += [
        "-filter_complex",
        ";".join(fc),
        "-map",
        "[vout]",
        "-map",
        f"{aud_i}:a",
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
        "-shortest",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)


def _week_lyric_safe_lr(width: int) -> int:
    """中卡內容區邊距 + 底欄歌詞留白（無金框線）。"""
    from flash_video_spec import (  # noqa: WPS433
        WEEK_MEMO_CONTENT_INSET_LR,
        WEEK_MEMO_LYRIC_PAD,
    )

    inset = int(
        (
            os.environ.get("WEEK_MEMO_CONTENT_INSET_LR")
            or os.environ.get("WEEK_MEMO_GOLD_INSET_LR")
            or str(WEEK_MEMO_CONTENT_INSET_LR)
        ).strip()
    )
    pad = int(
        (
            os.environ.get("WEEK_MEMO_LYRIC_PAD")
            or os.environ.get("WEEK_MEMO_LYRIC_PAD_GOLD")
            or str(WEEK_MEMO_LYRIC_PAD)
        ).strip()
    )
    inset = max(60, min(inset, 420))
    pad = max(20, min(pad, 200))
    return inset + pad


def _week_lyric_clip_box(
    width: int, height: int, fs: int, margin_v: int
) -> tuple[int, int, int, int]:
    inset = _week_lyric_safe_lr(width)
    x1, x2 = inset, width - inset
    y2 = height - max(8, margin_v // 3)
    y1 = max(0, y2 - int(fs * 1.4))
    return x1, y1, x2, y2


def _week_lyric_wrap_chars(width: int, fs: int, margin_lr: int) -> int:
    from flash_video_spec import WEEK_LYRIC_WRAP_MAX  # noqa: WPS433

    raw = (os.environ.get("WEEK_LYRIC_WRAP") or "").strip()
    if raw:
        return max(8, min(int(raw), 40))
    usable = max(320, width - 2 * margin_lr)
    # 中文粗體；2026-12-02 放寬（舊 fs×1.08／28 → 約 12 字太短）
    est = int(usable / max(26, fs * 1.02))
    # 預設 18＝舊 12＋6
    cap_raw = (os.environ.get("WEEK_LYRIC_WRAP_MAX") or str(WEEK_LYRIC_WRAP_MAX)).strip()
    cap = max(8, min(int(cap_raw), 28))
    return max(8, min(est, cap))


def _week_lyric_layout(
    width: int, height: int
) -> tuple[int, int, int, int, int, tuple[int, int, int, int]]:
    """P04/P05 底欄：橫板每次僅一行；安全區＝內容邊距＋底欄留白。"""
    from flash_video_spec import WEEK_MEMO_LYRIC_FS, WEEK_MEMO_LYRIC_MARGIN_V  # noqa: WPS433

    fs = int((os.environ.get("WEEK_LYRIC_FS") or str(WEEK_MEMO_LYRIC_FS)).strip())
    margin_v = int(
        (os.environ.get("WEEK_LYRIC_MARGIN_V") or str(WEEK_MEMO_LYRIC_MARGIN_V)).strip()
    )
    raw_lr = (os.environ.get("WEEK_LYRIC_MARGIN_LR") or "").strip()
    margin_lr = int(raw_lr) if raw_lr else _week_lyric_safe_lr(width)
    fs = max(36, min(fs, 140))
    margin_v = max(12, min(margin_v, 200))
    margin_lr = max(120, min(margin_lr, 520))
    wrap_w = _week_lyric_wrap_chars(width, fs, margin_lr)
    clip = _week_lyric_clip_box(width, height, fs, margin_v)
    return fs, margin_lr, margin_v, wrap_w, 1, clip


def write_ass_week(
    cues,
    path: Path,
    font: str,
    width: int,
    height: int,
    time_offset: float = 0.0,
) -> None:
    """P04 底欄：單行大字、底中；禁 FLASH「本集熱點」帶。"""
    from flash_video_spec import WEEK_MEMO_TEXT_NAVY, ass_bgr  # noqa: WPS433
    from make_yt_video import ass_escape, ass_time, layout_clause_pages  # noqa: WPS433
    from week_lyric_display import display_lyric

    fs, margin_lr, margin_v, wrap_w, max_lines, clip = _week_lyric_layout(width, height)
    x1, y1, x2, y2 = clip
    baseline_y = height - margin_v
    pos_x = width // 2
    lyrics_align = 2
    # 字型／粗細／描邊＝lyrics.config.json → ass.*（禁 hardcode）
    primary = ass_bgr(WEEK_MEMO_TEXT_NAVY)
    bold = 0
    outline_w = 0
    try:
        from make_yt_video import load_lyrics_config  # noqa: WPS433

        ass_cfg = load_lyrics_config().get("ass") or {}
        bold = 1 if int(ass_cfg.get("bold") or 0) else 0
        outline_w = max(0, min(4, int(ass_cfg.get("outline") or 0)))
    except Exception:  # noqa: BLE001
        pass
    outline = primary
    # libass 單行有時無視 Style 左右邊距；clip + pos 鎖在底欄安全區
    tag_prefix = rf"{{\clip({x1},{y1},{x2},{y2})\an2\pos({pos_x},{baseline_y})}}"
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Lyrics,{font},{fs},{primary},{primary},{outline},&H00000000,{bold},0,0,0,100,100,0,0,1,{outline_w},0,{lyrics_align},{margin_lr},{margin_lr},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    off = max(0.0, time_offset)
    for start, end, text, _icons, _scene in cues:
        plain, _pause = display_lyric(text)
        if not plain:
            continue
        pages = layout_clause_pages(ass_escape(plain), width=wrap_w, max_per_page=max_lines)
        dur = max(0.05, end - start)
        cursor = start + off
        end_o = end + off
        n_pages = max(1, len(pages))
        for i, page in enumerate(pages):
            if not page:
                continue
            # 橫板硬：一個畫面只一行（禁 \\N 堆多行）
            line = page[0] if max_lines == 1 else "\\N".join(page)
            if i == n_pages - 1:
                pe = end_o
            else:
                pe = min(end_o - 0.05, max(cursor + 0.8, cursor + dur / n_pages))
            lines.append(
                f"Dialogue: 0,{ass_time(cursor)},{ass_time(pe)},Lyrics,,"
                f"{margin_lr},{margin_lr},{margin_v},,{tag_prefix}{line}\n"
            )
            cursor = pe
    path.write_text("".join(lines), encoding="utf-8")


def render_week_memo(run: Path, *, out_mp4: Path | None = None) -> Path:
    from flash_video_spec import WEEK_FRAME_H, WEEK_FRAME_W, WEEK_MIN_SEC
    from make_yt_video import (  # noqa: WPS433
        build_cues,
        find_mp3,
        find_narration,
        find_segs_dir,
        media_duration,
        parse_chunks,
        pick_ass_font,
    )

    if not shutil.which("ffmpeg"):
        raise SystemExit("需要本機 ffmpeg")
    run = run.resolve()
    memo = run / "deliver" / "storyboard_memo_v14.md"
    frames_dir = run / "deliver" / "storyboard_frames"
    mp3 = find_mp3(run)
    audio_dur = media_duration(mp3)
    if audio_dur <= 0:
        raise SystemExit(f"無法讀取音檔時長：{mp3}")
    if audio_dur <= WEEK_MIN_SEC:
        raise SystemExit(f"匯報音軌過短 {audio_dur:.1f}s（須 >{WEEK_MIN_SEC:.0f}s）")

    timeline = parse_shot_timeline(memo)
    if not timeline:
        raise SystemExit(f"分鏡時軸未解析：{memo}")

    from goods_write_archive import prepare_replace, write_text as _goods_write_text  # noqa: WPS433

    deliver = run / "deliver"
    deliver.mkdir(parents=True, exist_ok=True)
    out = out_mp4 or (deliver / "yt_upload.mp4")
    ass_path = deliver / "lyrics_week.ass"

    narr = find_narration(run)
    if not narr:
        raise SystemExit("缺 narration 講稿")
    chunks = parse_chunks(narr)
    segs = find_segs_dir(run)
    cues = build_cues(chunks, segs)
    for p in (ass_path, out):
        arch = prepare_replace(p, note="week_memo")
        if arch:
            print(f"archive ← {arch}", flush=True)
    write_ass_week(cues, ass_path, pick_ass_font(), WEEK_FRAME_W, WEEK_FRAME_H)

    segments, _applied = build_shot_segments(timeline, frames_dir, audio_dur)
    fade = _crossfade_sec()
    fit = _frame_fit()
    encode_shot_timeline_xfade(
        segments,
        mp3,
        out,
        ass_path,
        width=WEEK_FRAME_W,
        height=WEEK_FRAME_H,
        fade=fade,
        fit=fit,
    )

    meta = deliver / "week_memo_render.json"
    import json

    _goods_write_text(
        meta,
        json.dumps(
            {
                "mode": "week_memo_v14",
                "shots": len(timeline),
                "crossfade_sec": fade,
                "frame_fit": fit,
                "audio_sec": audio_dur,
                "memo": str(memo.relative_to(run)),
                "frames_dir": str(frames_dir.relative_to(run)),
            },
            ensure_ascii=False,
            indent=2,
        ),
        note="week_memo_meta",
    )
    print(
        f"week_memo cues={len(cues)} shots={len(timeline)} "
        f"crossfade={fade}s audio={audio_dur:.1f}s → {out.name}"
    )
    return out


def _clip_cues(cues, max_sec: float):
    out = []
    for start, end, text, icons, scene in cues:
        if start >= max_sec:
            break
        out.append((start, min(end, max_sec), text, icons, scene))
    return out


def render_week_memo_preview(
    run: Path,
    *,
    preview_sec: float,
    out_mp4: Path | None = None,
    first_shot_only: bool = True,
) -> Path:
    """CapCut 式試剪：首鏡（預設）+ 截斷口播 + ASS 歌詞。"""
    import json
    import tempfile

    from flash_video_spec import WEEK_FRAME_H, WEEK_FRAME_W
    from make_yt_video import (  # noqa: WPS433
        build_cues,
        find_mp3,
        find_narration,
        find_segs_dir,
        parse_chunks,
        pick_ass_font,
    )

    if preview_sec <= 0:
        raise SystemExit("preview_sec 須 > 0")
    run = run.resolve()
    memo = run / "deliver" / "storyboard_memo_v14.md"
    frames_dir = run / "deliver" / "storyboard_frames"
    timeline = parse_shot_timeline(memo)
    if not timeline:
        raise SystemExit(f"分鏡時軸未解析：{memo}")
    from goods_write_archive import prepare_replace, write_text as _goods_write_text  # noqa: WPS433

    mp3 = find_mp3(run)
    deliver = run / "deliver"
    deliver.mkdir(parents=True, exist_ok=True)
    out = out_mp4 or (deliver / "storyboard_capcut_preview.mp4")
    ass_path = deliver / "lyrics_capcut_preview.ass"

    narr = find_narration(run)
    if not narr:
        raise SystemExit("缺 narration 講稿")
    cues = _clip_cues(
        build_cues(parse_chunks(narr), find_segs_dir(run)),
        preview_sec,
    )
    for p in (ass_path, out):
        arch = prepare_replace(p, note="week_memo_preview")
        if arch:
            print(f"archive ← {arch}", flush=True)
    write_ass_week(cues, ass_path, pick_ass_font(), WEEK_FRAME_W, WEEK_FRAME_H)

    if first_shot_only:
        num = timeline[0][0]
        img = shot_image(frames_dir, num)
        if img is None:
            raise SystemExit(f"MISS shot_{num:02d}.jpg")
        segments = [(img, preview_sec)]
    else:
        fade_plan = _crossfade_sec()
        segments = build_shot_segments_equal(
            timeline, frames_dir, preview_sec, fade=fade_plan
        )

    tmpdir = tempfile.mkdtemp(prefix="week_capcut_preview_")
    tmp_aac = Path(tmpdir) / "audio_trim.aac"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(mp3),
            "-t",
            f"{preview_sec:.3f}",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            str(tmp_aac),
        ],
        check=True,
        capture_output=True,
    )
    fade = _crossfade_sec() if len(segments) > 1 else 0.0
    fit = _frame_fit()
    encode_shot_timeline_xfade(
        segments,
        tmp_aac,
        out,
        ass_path,
        width=WEEK_FRAME_W,
        height=WEEK_FRAME_H,
        fade=fade,
        fit=fit,
    )
    meta = deliver / "capcut_compose_preview.json"
    _goods_write_text(
        meta,
        json.dumps(
            {
                "mode": "capcut_preview",
                "preview_sec": preview_sec,
                "shots_in_preview": len(segments),
                "shot_timing": "equal" if not first_shot_only else "first_only",
                "frame_fit": fit,
                "crossfade_sec": fade,
                "ken_burns": _ken_burns_enabled(),
                "fps": _export_fps(),
                "output": out.name,
            },
            ensure_ascii=False,
            indent=2,
        ),
        note="week_memo_preview_meta",
    )
    print(f"capcut_preview {preview_sec}s shots={len(segments)} → {out.name}")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="匯報分鏡成片（P05 v14）")
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--output", type=Path, default=None)
    args = ap.parse_args()
    out = render_week_memo(args.run, out_mp4=args.output)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())