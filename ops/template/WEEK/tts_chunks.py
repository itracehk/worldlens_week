#!/usr/bin/env python3
"""意群講稿 → Edge TTS mp3（段間停頓＝tts.config pause）。念講稿原文；歌詞整詞＝lyrics_keep_phrases.txt。"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

try:
    import edge_tts
except ImportError:
    sys.stderr.write("需要: pip3 install --user edge-tts\n")
    sys.exit(1)

TAG_RE = re.compile(r"^(\[[A-Z$]+\])+")
LINE_RE = re.compile(r"^(.*)\|(\d+)\s*$")

_OPS = Path(__file__).resolve().parent
_OUT = _OPS.parents[2]
_TTS_CONFIG = _OPS / "tts.config.json"
if str(_OPS) not in sys.path:
    sys.path.insert(0, str(_OPS))
from keep_markup import strip_keep_markup  # noqa: E402

_REQUIRED_TOP = (
    "voice",
    "rate",
    "pitch",
    "retry_pitch",
    "pause",
    "audio",
    "retry",
)
_BANNED_PRONOUNCE_KEYS = (
    "pronounce_table",
    "pronounce_regex_table",
    "pronounce_regex",
    "keep_phrases_table",
)
_REQUIRED_PAUSE = ("default_ms", "min_ms", "max_ms", "last_max_ms")
_REQUIRED_AUDIO = (
    "sample_rate",
    "channels",
    "fade_in_sec",
    "mp3_qscale",
    "tiny_bytes",
    "segs_dirname",
)
_REQUIRED_RETRY = (
    "attempts",
    "pitch_switch_after",
    "sleep_base_sec",
    "sleep_step_sec",
)


def load_tts_config(path: Path | None = None) -> dict[str, Any]:
    """正本：ops/template/WEEK/tts.config.json（缺檔／缺鍵＝硬失敗；禁 py 內建預設）。"""
    cfg_path = path or _TTS_CONFIG
    if not cfg_path.is_file():
        raise FileNotFoundError(
            f"缺 TTS 設定檔：{cfg_path}（正本 ops/template/WEEK/tts.config.json）"
        )
    try:
        data = json.loads(cfg_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"TTS 設定檔無法讀取：{cfg_path}｜{exc}") from exc
    if not isinstance(data, dict):
        raise RuntimeError(f"TTS 設定檔格式錯誤（須 object）：{cfg_path}")
    for key in _REQUIRED_TOP:
        if key not in data or data.get(key) in (None, ""):
            raise RuntimeError(f"TTS 設定缺鍵 {key!r}：{cfg_path}")
    pause = data["pause"]
    audio = data["audio"]
    retry = data["retry"]
    if not isinstance(pause, dict) or not isinstance(audio, dict) or not isinstance(retry, dict):
        raise RuntimeError(f"TTS 設定 pause/audio/retry 須為 object：{cfg_path}")
    for key in _REQUIRED_PAUSE:
        if key not in pause:
            raise RuntimeError(f"TTS 設定缺 pause.{key}：{cfg_path}")
    for key in _REQUIRED_AUDIO:
        if key not in audio:
            raise RuntimeError(f"TTS 設定缺 audio.{key}：{cfg_path}")
    for key in _REQUIRED_RETRY:
        if key not in retry:
            raise RuntimeError(f"TTS 設定缺 retry.{key}：{cfg_path}")
    for key in _BANNED_PRONOUNCE_KEYS:
        if key in data:
            raise RuntimeError(
                f"TTS 設定禁 {key!r}｜整詞只認 ops/assets/lyrics_keep_phrases.txt"
                f"（歌詞用；TTS 念原文）"
                f"：{cfg_path}"
            )
    return data


def resolve_tts_settings(
    *,
    voice: str | None = None,
    rate: str | None = None,
    pitch: str | None = None,
    config_path: Path | None = None,
) -> tuple[str, str, str, dict[str, Any]]:
    """優先序：CLI 明示 > FLASH_TTS_* env > tts.config.json（無硬編碼底線）。"""
    cfg = load_tts_config(config_path)
    v = (
        (voice or "").strip()
        or (os.environ.get("FLASH_TTS_VOICE") or "").strip()
        or str(cfg.get("voice") or "").strip()
    )
    r = (
        (rate or "").strip()
        or (os.environ.get("FLASH_TTS_RATE") or "").strip()
        or str(cfg.get("rate") or "").strip()
    )
    p = (
        (pitch or "").strip()
        or (os.environ.get("FLASH_TTS_PITCH") or "").strip()
        or str(cfg.get("pitch") or "").strip()
    )
    if not v or not r or not p:
        raise RuntimeError("TTS voice/rate/pitch 空白｜請改 tts.config.json")
    explicit = bool((voice or "").strip() or (os.environ.get("FLASH_TTS_VOICE") or "").strip())
    banned_prefix = str(cfg.get("banned_voice_prefix") or "").strip()
    if (
        cfg.get("ban_default_zh_CN") is True
        and not explicit
        and banned_prefix
        and v.startswith(banned_prefix)
    ):
        hint = str(cfg.get("allowed_voice_prefix_hint") or "").strip() or "zh-TW-"
        raise RuntimeError(
            f"tts.config.json voice={v!r} 觸發 ban_default_zh_CN｜改 voice 為 {hint}* "
            f"或設 ban_default_zh_CN=false"
        )
    return v, r, p, cfg


def clamp_pause_ms(pause: int, cfg: dict[str, Any]) -> int:
    pcfg = cfg["pause"]
    return max(int(pcfg["min_ms"]), min(int(pause), int(pcfg["max_ms"])))


def apply_last_pause_ms(pause: int, cfg: dict[str, Any]) -> int:
    return min(int(pause), int(cfg["pause"]["last_max_ms"]))


def pronounce_for_tts(text: str, cfg: dict[str, Any] | None = None) -> str:
    """講稿 → TTS：念原文（禁詞對表；歌詞整詞＝lyrics_keep_phrases.txt）。"""
    _ = cfg
    return text


def parse_chunks(path: Path, cfg: dict[str, Any] | None = None) -> list[tuple[str, int]]:
    if cfg is None:
        cfg = load_tts_config()
    default_ms = int(cfg["pause"]["default_ms"])
    chunks: list[tuple[str, int]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw or raw.startswith("#"):
            continue
        m = LINE_RE.match(raw)
        body = m.group(1).strip() if m else raw
        body = TAG_RE.sub("", body).strip()
        body, _ = strip_keep_markup(body)
        body = re.sub(r"\*+", "", body)
        if not body:
            continue
        chunks.append((body, clamp_pause_ms(default_ms, cfg)))
    if chunks:
        t, p = chunks[-1]
        chunks[-1] = (t, apply_last_pause_ms(p, cfg))
    return chunks


async def synth_one(
    text: str,
    mp3: Path,
    voice: str,
    rate: str,
    pitch: str,
    *,
    retry_pitch: str,
    cfg: dict[str, Any],
) -> None:
    speak = pronounce_for_tts(text, cfg)
    rcfg = cfg["retry"]
    acfg = cfg["audio"]
    attempts = int(rcfg["attempts"])
    switch_after = int(rcfg["pitch_switch_after"])
    sleep_base = float(rcfg["sleep_base_sec"])
    sleep_step = float(rcfg["sleep_step_sec"])
    tiny = int(acfg["tiny_bytes"])
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            p = pitch if attempt < switch_after else retry_pitch
            await edge_tts.Communicate(speak, voice, rate=rate, pitch=p).save(str(mp3))
            if mp3.stat().st_size < tiny:
                raise RuntimeError("tiny audio")
            return
        except Exception as e:  # noqa: BLE001
            last = e
            await asyncio.sleep(sleep_base + attempt * sleep_step)
    raise RuntimeError(f"TTS failed: {text[:40]}… ({last})")


def ffmpeg(*args: str) -> None:
    subprocess.check_call(
        ["ffmpeg", "-y", *args],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


async def build(
    input_path: Path,
    output_path: Path,
    voice: str,
    rate: str,
    pitch: str,
    *,
    retry_pitch: str,
    cfg: dict[str, Any],
) -> None:
    chunks = parse_chunks(input_path, cfg)
    if not chunks:
        raise SystemExit(f"無有效段落: {input_path}")

    acfg = cfg["audio"]
    sample_rate = int(acfg["sample_rate"])
    channels = int(acfg["channels"])
    fade_in = float(acfg["fade_in_sec"])
    qscale = int(acfg["mp3_qscale"])
    segs_name = str(acfg["segs_dirname"]).strip()
    if not segs_name:
        raise RuntimeError("tts.config.json audio.segs_dirname 空白")
    ch_label = "mono" if channels == 1 else f"{channels}c"
    fade_af = f"afade=t=in:st=0:d={fade_in}"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="wl_tts_") as td:
        td_path = Path(td)
        wavs: list[Path] = []
        for i, (text, pause_ms) in enumerate(chunks):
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
            ffmpeg(
                "-i",
                str(mp3),
                "-ar",
                str(sample_rate),
                "-ac",
                str(channels),
                "-af",
                fade_af,
                str(wav),
            )
            wavs.append(wav)
            sil = td_path / f"p_{i:03d}.wav"
            ffmpeg(
                "-f",
                "lavfi",
                "-i",
                f"anullsrc=r={sample_rate}:cl={ch_label}",
                "-t",
                f"{pause_ms / 1000:.3f}",
                str(sil),
            )
            wavs.append(sil)
            print(f"ok {i + 1}/{len(chunks)} +{pause_ms}ms", flush=True)

        lst = td_path / "list.txt"
        lst.write_text("".join(f"file '{p.name}'\n" for p in wavs), encoding="utf-8")
        full = td_path / "full.wav"
        subprocess.check_call(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(full)],
            cwd=str(td_path),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        ffmpeg(
            "-i",
            str(full),
            "-codec:a",
            "libmp3lame",
            "-qscale:a",
            str(qscale),
            str(output_path),
        )
        segs = output_path.parent / segs_name
        if segs.exists():
            shutil.rmtree(segs)
        segs.mkdir(parents=True, exist_ok=True)
        for i in range(len(chunks)):
            src = td_path / f"c_{i:03d}.wav"
            if src.exists():
                shutil.copy2(src, segs / f"c_{i:03d}.wav")
        print(f"segs → {segs} ({len(chunks)} clips)", flush=True)
    print(f"DONE {output_path}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Worldlens chunk TTS")
    ap.add_argument("--input", "-i", type=Path, required=True)
    ap.add_argument("--output", "-o", type=Path, required=True)
    ap.add_argument(
        "--config",
        type=Path,
        default=None,
        help="TTS 設定（預設 ops/template/WEEK/tts.config.json）",
    )
    ap.add_argument("--voice", default=None)
    ap.add_argument("--rate", default=None)
    ap.add_argument("--pitch", default=None)
    args = ap.parse_args()
    voice, rate, pitch, cfg = resolve_tts_settings(
        voice=args.voice,
        rate=args.rate,
        pitch=args.pitch,
        config_path=args.config,
    )
    retry_pitch = str(cfg.get("retry_pitch") or "").strip()
    if not retry_pitch:
        raise RuntimeError("tts.config.json retry_pitch 空白")
    cfg_path = args.config or _TTS_CONFIG
    try:
        cfg_rel = str(cfg_path.resolve().relative_to(_OUT))
    except ValueError:
        cfg_rel = str(cfg_path)
    print(
        f"TTS voice={voice} rate={rate} pitch={pitch} retry_pitch={retry_pitch}"
        f"｜config={cfg_rel}",
        flush=True,
    )
    asyncio.run(
        build(
            args.input,
            args.output,
            voice,
            rate,
            pitch,
            retry_pitch=retry_pitch,
            cfg=cfg,
        )
    )


if __name__ == "__main__":
    main()