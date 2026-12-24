#!/usr/bin/env python3
"""匯報 M01｜分鏡口播工人（與錄像逐鏡 1:1）。

用法：
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_shot_audio_worker.py --run goods/week/<slug> --plan
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_shot_audio_worker.py --run goods/week/<slug> --render-shots
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_shot_audio_worker.py --run goods/week/<slug> --render-shot 2
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_shot_audio_worker.py --run goods/week/<slug> --merge-shots
"""
from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]


def _rel(p: Path) -> str:
    """邏輯 OUT 相對（goods symlink 實樹 → goods/week/…）。"""
    from flash_shot_pieces import out_rel  # noqa: WPS433

    return out_rel(p)


def _shot_ids(run: Path) -> list[int]:
    compose_p = run / "deliver" / "storyboard_compose.v1.json"
    if compose_p.is_file():
        try:
            raw = json.loads(compose_p.read_text(encoding="utf-8"))
            ids: list[int] = []
            for sh in raw.get("shots") or []:
                if isinstance(sh, dict):
                    sid = int(sh.get("id") or 0)
                    if sid > 0:
                        ids.append(sid)
            if ids:
                return sorted(set(ids))
        except (OSError, json.JSONDecodeError, ValueError, TypeError):
            pass
    from week_memo_video import parse_shot_timeline  # noqa: WPS433

    memo = run / "deliver" / "storyboard_memo_v14.md"
    rows = parse_shot_timeline(memo)
    return sorted({n for n, _t0, _t1 in rows})


def _shot_meta(run: Path) -> dict[int, str]:
    out: dict[int, str] = {}
    compose_p = run / "deliver" / "storyboard_compose.v1.json"
    if not compose_p.is_file():
        return out
    try:
        raw = json.loads(compose_p.read_text(encoding="utf-8"))
        for sh in raw.get("shots") or []:
            if not isinstance(sh, dict):
                continue
            sid = int(sh.get("id") or 0)
            if sid > 0:
                out[sid] = str(sh.get("name") or sh.get("title") or "").strip()
    except (OSError, json.JSONDecodeError, ValueError, TypeError):
        pass
    return out


def _shot_piece_chunks(
    run: Path, shot_id: int
) -> tuple[Path, list[tuple[str, int, list[str]]], tuple[int, int]] | None:
    """本鏡 shot_pieces/narration.txt → TTS chunks（禁整本 memo 對齊）。"""
    from flash_shot_pieces import piece_narration_path  # noqa: WPS433
    from make_yt_video import parse_chunks  # noqa: WPS433

    piece = piece_narration_path(run, shot_id)
    if not piece:
        return None
    chunks = parse_chunks(piece)
    if not chunks:
        return None
    return piece, chunks, (0, len(chunks))


def _resolve_spans(run: Path) -> tuple[list[tuple[str, int, list[str]]], list[tuple[int, int]], list[int]]:
    from make_yt_video import find_narration, parse_chunks  # noqa: WPS433
    from week_memo_video import shot_chunk_spans_from_memo  # noqa: WPS433

    narr = find_narration(run)
    memo = run / "deliver" / "storyboard_memo_v14.md"
    if not narr or not memo.is_file():
        raise SystemExit(f"MISS narration 或 storyboard_memo_v14.md：{_rel(run)}")
    chunks = parse_chunks(narr)
    if not chunks:
        raise SystemExit(f"無有效講稿 chunk：{_rel(narr)}")
    ids = _shot_ids(run)
    if not ids:
        raise SystemExit("MISS 鏡表（storyboard_compose.v1.json 或 memo 時軸）")
    spans = shot_chunk_spans_from_memo(memo, chunks, len(ids))
    if not spans or len(spans) != len(ids):
        raise SystemExit("無法對齊 memo 分鏡與講稿 chunk（檢查「對應講稿」）")
    return chunks, spans, ids


def _ffmpeg(*args: str) -> None:
    subprocess.check_call(
        ["ffmpeg", "-y", *args],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def _concat_wavs_to_mp3(wavs: list[Path], out_mp3: Path) -> None:
    if not wavs:
        raise SystemExit("無音訊段可合併")
    with tempfile.TemporaryDirectory(prefix="wl_shot_aud_") as td:
        td_path = Path(td)
        lst = td_path / "list.txt"
        lst.write_text(
            "".join(f"file '{p.resolve()}'\n" for p in wavs),
            encoding="utf-8",
        )
        full = td_path / "full.wav"
        subprocess.check_call(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(full)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        _ffmpeg("-i", str(full), "-codec:a", "libmp3lame", "-qscale:a", "3", str(out_mp3))


async def _tts_span(
    chunks: list[tuple[str, int, list[str]]],
    c0: int,
    c1: int,
    *,
    voice: str,
    rate: str,
    pitch: str,
    retry_pitch: str,
    cfg: dict[str, Any] | None,
    td_path: Path,
) -> list[Path]:
    from tts_chunks import synth_one  # noqa: WPS433

    if cfg is None:
        raise RuntimeError("TTS cfg 空白｜須由 resolve_tts_settings 提供")
    acfg = cfg["audio"]
    sample_rate = int(acfg["sample_rate"])
    afade = float(acfg["fade_in_sec"])
    wavs: list[Path] = []
    for i in range(c0, c1):
        text, pause_ms, _tags = chunks[i]
        mp3 = td_path / f"c_{i:03d}.mp3"
        await synth_one(
            text,
            mp3,
            voice,
            rate,
            pitch,
            retry_pitch=retry_pitch,
            cfg=cfg,
        )
        wav = td_path / f"c_{i:03d}.wav"
        _ffmpeg(
            "-i",
            str(mp3),
            "-ar",
            str(sample_rate),
            "-ac",
            "1",
            "-af",
            f"afade=t=in:st=0:d={afade}",
            str(wav),
        )
        wavs.append(wav)
        sil = td_path / f"p_{i:03d}.wav"
        _ffmpeg(
            "-f",
            "lavfi",
            "-i",
            f"anullsrc=r={sample_rate}:cl=mono",
            "-t",
            f"{pause_ms / 1000:.3f}",
            str(sil),
        )
        wavs.append(sil)
        print(f"tts ok chunk {i + 1}/{len(chunks)} +{pause_ms}ms", flush=True)
    return wavs


def render_shot_audio(
    run: Path,
    shot_id: int,
    *,
    voice: str | None = None,
    rate: str | None = None,
    pitch: str | None = None,
) -> Path:
    """本鏡口播｜正路 shot_pieces/narration.txt → TTS → audio.mp3（禁全集 segs 切片）。"""
    from goods_write_archive import prepare_replace  # noqa: WPS433
    from tts_chunks import resolve_tts_settings  # noqa: WPS433

    voice, rate, pitch, cfg = resolve_tts_settings(voice=voice, rate=rate, pitch=pitch)
    retry_pitch = str(cfg.get("retry_pitch") or "").strip()

    piece_src = _shot_piece_chunks(run, shot_id)
    narr_source = ""
    if piece_src:
        piece_path, chunks, (c0, c1) = piece_src
        narr_source = _rel(piece_path)
        ids = _shot_ids(run)
        spans = None
    else:
        chunks, spans, ids = _resolve_spans(run)
        if shot_id not in ids:
            raise SystemExit(f"無效鏡號 {shot_id}；合法：{ids}")
        idx = ids.index(shot_id)
        c0, c1 = spans[idx]

    from flash_shot_pieces import piece_audio_path, piece_dir  # noqa: WPS433

    piece_dir(run, shot_id).mkdir(parents=True, exist_ok=True)
    out_mp3 = piece_audio_path(run, shot_id)
    arch = prepare_replace(out_mp3, note=f"shot_audio_{shot_id}")
    if arch:
        print(f"archive ← {_rel(arch)}", flush=True)

    with tempfile.TemporaryDirectory(prefix="wl_shot_aud_") as td:
        td_path = Path(td)
        wavs = asyncio.run(
            _tts_span(
                chunks,
                c0,
                c1,
                voice=voice,
                rate=rate,
                pitch=pitch,
                retry_pitch=retry_pitch,
                cfg=cfg,
                td_path=td_path,
            )
        )
        _concat_wavs_to_mp3(wavs, out_mp3)

    if piece_src:
        mode = f"shot_piece|{narr_source}"
        _patch_shot_manifest(
            run,
            shot_id,
            [c0, c1],
            mode=mode,
            chunk_count=len(chunks),
            last=f"render_shot_{shot_id:02d}",
        )
    else:
        assert spans is not None
        mode = "tts_span"
        _write_manifest(
            run, chunks, spans, ids, last=f"render_shot_{shot_id:02d}", mode=mode
        )
    print(f"wrote {_rel(out_mp3)} ({mode} chunks {c0}:{c1})")
    return out_mp3


def render_all_shot_audio(run: Path) -> Path:
    _, spans, ids = _resolve_spans(run)
    del spans
    for sid in ids:
        render_shot_audio(run, sid)
    path = run / "audio" / "storyboard_shots" / "compose_audio_manifest.json"
    return path


def merge_shot_audio(run: Path, *, output: Path | None = None) -> Path:
    from goods_write_archive import prepare_replace  # noqa: WPS433

    ids = _shot_ids(run)
    parts: list[Path] = []
    from flash_shot_pieces import resolve_shot_audio  # noqa: WPS433

    for sid in ids:
        p = resolve_shot_audio(run, sid)
        if not p:
            raise SystemExit(
                f"MISS shot_pieces/shot_{sid:02d}/audio.mp3｜先逐鏡 --render-shot"
            )
        parts.append(p)

    out_mp3 = output or (run / "audio" / "ep_auto_1p2x.mp3")
    arch = prepare_replace(out_mp3, note="merge_shots")
    if arch:
        print(f"archive ← {_rel(arch)}", flush=True)

    with tempfile.TemporaryDirectory(prefix="wl_shot_aud_merge_") as td:
        td_path = Path(td)
        lst = td_path / "list.txt"
        lst.write_text(
            "".join(f"file '{p.resolve()}'\n" for p in parts),
            encoding="utf-8",
        )
        _ffmpeg(
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(lst),
            "-codec:a",
            "libmp3lame",
            "-qscale:a",
            "3",
            str(out_mp3),
        )

    chunks, spans, shot_ids = _resolve_spans(run)
    _write_manifest(run, chunks, spans, shot_ids, last="merge_shots", mode="merge")
    print(f"wrote {_rel(out_mp3)}")
    return out_mp3


def _patch_shot_manifest(
    run: Path,
    shot_id: int,
    chunk_span: list[int],
    *,
    mode: str,
    chunk_count: int,
    last: str,
) -> None:
    """本鏡 narration.txt 路徑；不強求整本 memo chunk 對齊。"""
    shots_dir = run / "audio" / "storyboard_shots"
    shots_dir.mkdir(parents=True, exist_ok=True)
    path = shots_dir / "compose_audio_manifest.json"
    body: dict[str, Any] = {}
    if path.is_file():
        try:
            body = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            body = {}
    meta = _shot_meta(run)
    from flash_shot_pieces import piece_audio_path  # noqa: WPS433

    mp3_rel = _rel(piece_audio_path(run, shot_id))
    entry = {
        "id": shot_id,
        "name": meta.get(shot_id, ""),
        "mp3": mp3_rel,
        "chunk_span": chunk_span,
        "narration_piece": mode.split("|", 1)[-1] if "|" in mode else "",
        "piece_lines": chunk_count,
        "status": "ok" if (run / mp3_rel).is_file() else "missing",
    }
    shots = [s for s in (body.get("shots") or []) if int(s.get("id") or 0) != shot_id]
    shots.append(entry)
    shots.sort(key=lambda s: int(s.get("id") or 0))
    body.update(
        {
            "worker": "week_shot_audio_worker.py",
            "run": _rel(run),
            "last_action": last,
            "mode": mode,
            "shots": shots,
            "merge_target": "audio/ep_auto_1p2x.mp3",
        }
    )
    path.write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_manifest(
    run: Path,
    chunks: list[tuple[str, int, list[str]]],
    spans: list[tuple[int, int]],
    ids: list[int],
    *,
    last: str,
    mode: str,
) -> None:
    shots_dir = run / "audio" / "storyboard_shots"
    shots_dir.mkdir(parents=True, exist_ok=True)
    meta = _shot_meta(run)
    entries = []
    for i, sid in enumerate(ids):
        c0, c1 = spans[i]
        from flash_shot_pieces import piece_audio_path, resolve_shot_audio  # noqa: WPS433

        mp3_p = resolve_shot_audio(run, sid) or piece_audio_path(run, sid)
        mp3_rel = _rel(mp3_p)
        p = mp3_p
        entries.append(
            {
                "id": sid,
                "name": meta.get(sid, ""),
                "mp3": mp3_rel,
                "chunk_span": [c0, c1],
                "status": "ok" if p.is_file() else "missing",
            }
        )
    body = {
        "worker": "week_shot_audio_worker.py",
        "run": _rel(run),
        "last_action": last,
        "mode": mode,
        "chunk_count": len(chunks),
        "shots": entries,
        "merge_target": "audio/ep_auto_1p2x.mp3",
    }
    path = shots_dir / "compose_audio_manifest.json"
    path.write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")


def audio_plan(run: Path) -> dict:
    run = run.resolve()
    ids = _shot_ids(run)
    return {
        "worker": "week_shot_audio_worker.py",
        "run": _rel(run),
        "shot_ids": ids,
        "outputs": {
            "per_shot": "deliver/shot_pieces/shot_NN/audio.mp3",
            "manifest": "audio/storyboard_shots/compose_audio_manifest.json",
            "merge": "audio/ep_auto_1p2x.mp3",
        },
        "cli": {
            "render_shots": (
                f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_shot_audio_worker.py '
                f'--run {_rel(run)} --render-shots'
            ),
            "merge_shots": (
                f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_shot_audio_worker.py '
                f'--run {_rel(run)} --merge-shots'
            ),
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="分鏡口播工人（與錄像鏡號對齊）")
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--render-shots", action="store_true")
    ap.add_argument("--render-shot", type=int, metavar="N", default=0)
    ap.add_argument("--merge-shots", action="store_true")
    ap.add_argument("--output", type=Path, default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    run = args.run
    if not run.is_absolute():
        run = OUT / run
    run = run.resolve()
    if not run.is_dir():
        print(f"MISS run {run}", file=sys.stderr)
        return 2

    compose = run / "deliver" / "storyboard_compose.v1.json"
    if not compose.is_file() and not (run / "deliver" / "storyboard_memo_v14.md").is_file():
        print("MISS storyboard_compose.v1.json 或 storyboard_memo_v14.md", file=sys.stderr)
        return 2

    if args.plan:
        plan = audio_plan(run)
        if args.json:
            print(json.dumps(plan, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    if not args.render_shots and not args.render_shot and not args.merge_shots:
        ap.error("需要 --plan、--render-shots、--render-shot N 或 --merge-shots")

    if args.merge_shots:
        merge_shot_audio(run, output=args.output)
        return 0
    if args.render_shot > 0:
        render_shot_audio(run, args.render_shot)
        return 0
    render_all_shot_audio(run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())