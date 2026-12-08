#!/usr/bin/env python3
"""意群講稿 → Edge TTS mp3（段間停頓）。參數／念法／聲線只認 tts.config.json。"""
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
_REQUIRED_KEYS = (
    "voice",
    "rate",
    "pitch",
    "retry_pitch",
    "pronounce_table",
    "pause_default_ms",
    "pause_min_ms",
    "pause_max_ms",
    "pause_last_max_ms",
    "synth_attempts",
    "retry_pitch_after_attempt",
    "min_mp3_bytes",
    "retry_sleep_base_sec",
    "retry_sleep_step_sec",
    "sample_rate",
    "afade_in_sec",
    "mp3_qscale",
)
if str(_OPS) not in sys.path:
    sys.path.insert(0, str(_OPS))
from keep_markup import strip_keep_markup  # noqa: E402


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
    for key in _REQUIRED_KEYS:
        if data.get(key) is None or (isinstance(data.get(key), str) and not str(data.get(key)).strip()):
            raise RuntimeError(f"TTS 設定缺鍵 {key!r}：{cfg_path}")
    if not isinstance(data.get("pronounce_regex"), list):
        raise RuntimeError(f"TTS 設定缺鍵 'pronounce_regex'（須 list）：{cfg_path}")
    return data


def _cfg_int(cfg: dict[str, Any], key: str) -> int:
    try:
        return int(cfg[key])
    except (KeyError, TypeError, ValueError) as exc:
        raise RuntimeError(f"tts.config.json {key!r} 須為整數") from exc


def _cfg_float(cfg: dict[str, Any], key: str) -> float:
    try:
        return float(cfg[key])
    except (KeyError, TypeError, ValueError) as exc:
        raise RuntimeError(f"tts.config.json {key!r} 須為數字") from exc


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
        hint = str(cfg.get("allowed_voice_prefix_hint") or "").strip() or "改 voice"
        raise RuntimeError(
            f"tts.config.json voice={v!r} 觸發 ban_default_zh_CN｜改 voice 為 {hint}* "
            f"或設 ban_default_zh_CN=false"
        )
    return v, r, p, cfg


_TTS_PRONOUNCE_CACHE: list[tuple[str, str]] | None = None
_TTS_PRONOUNCE_PATH: Path | None = None
_TTS_REGEX_CACHE: list[tuple[re.Pattern[str], str]] | None = None
_TTS_REGEX_KEY: str | None = None


def _pronounce_table_path(cfg: dict[str, Any] | None = None) -> Path:
    rel = str((cfg or {}).get("pronounce_table") or "").strip()
    if not rel:
        raise RuntimeError("tts.config.json 缺 pronounce_table")
    p = Path(rel)
    if not p.is_absolute():
        p = _OUT / p
    return p


def _load_tts_pronounce(cfg: dict[str, Any] | None = None) -> list[tuple[str, str]]:
    """長詞優先；詞對只來自 config 指定的 pronounce_table。"""
    global _TTS_PRONOUNCE_CACHE, _TTS_PRONOUNCE_PATH
    path = _pronounce_table_path(cfg)
    if _TTS_PRONOUNCE_CACHE is not None and _TTS_PRONOUNCE_PATH == path:
        return _TTS_PRONOUNCE_CACHE
    pairs: list[tuple[str, str]] = []
    if not path.is_file():
        raise FileNotFoundError(f"缺 TTS 念法表：{path}")
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if "|" not in s:
            continue
        src, dst = s.split("|", 1)
        src, dst = src.strip(), dst.strip()
        if src and dst:
            pairs.append((src, dst))
    by_src: dict[str, str] = {}
    for src, dst in pairs:
        by_src[src] = dst
    uniq = sorted(by_src.items(), key=lambda p: (-len(p[0]), p[0]))
    _TTS_PRONOUNCE_CACHE = uniq
    _TTS_PRONOUNCE_PATH = path
    return uniq


def _load_pronounce_regex(cfg: dict[str, Any] | None = None) -> list[tuple[re.Pattern[str], str]]:
    """結構補漏 regex 只來自 tts.config.json pronounce_regex。"""
    global _TTS_REGEX_CACHE, _TTS_REGEX_KEY
    raw = (cfg or {}).get("pronounce_regex")
    if not isinstance(raw, list):
        raise RuntimeError("tts.config.json 缺 pronounce_regex（須 list）")
    key = json.dumps(raw, ensure_ascii=False, sort_keys=True)
    if _TTS_REGEX_CACHE is not None and _TTS_REGEX_KEY == key:
        return _TTS_REGEX_CACHE
    compiled: list[tuple[re.Pattern[str], str]] = []
    for i, item in enumerate(raw):
        if not isinstance(item, dict):
            raise RuntimeError(f"tts.config.json pronounce_regex[{i}] 須為 object")
        pat = str(item.get("pattern") or "").strip()
        rep = str(item.get("replace") or "").strip()
        if not pat or not rep:
            raise RuntimeError(f"tts.config.json pronounce_regex[{i}] 缺 pattern／replace")
        compiled.append((re.compile(pat), rep))
    _TTS_REGEX_CACHE = compiled
    _TTS_REGEX_KEY = key
    return compiled


def pronounce_for_tts(text: str, cfg: dict[str, Any] | None = None) -> str:
    """講稿顯示字 → TTS 念法（同音替換，不改語義語感）。"""
    if cfg is None:
        cfg = load_tts_config()
    out = text
    for src, dst in _load_tts_pronounce(cfg):
        if src in out:
            out = out.replace(src, dst)
    for rx, rep in _load_pronounce_regex(cfg):
        out = rx.sub(rep, out)
    return out


def parse_chunks(path: Path, cfg: dict[str, Any] | None = None) -> list[tuple[str, int]]:
    if cfg is None:
        cfg = load_tts_config()
    pause_default = _cfg_int(cfg, "pause_default_ms")
    pause_min = _cfg_int(cfg, "pause_min_ms")
    pause_max = _cfg_int(cfg, "pause_max_ms")
    pause_last_max = _cfg_int(cfg, "pause_last_max_ms")
    chunks: list[tuple[str, int]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw or raw.startswith("#"):
            continue
        m = LINE_RE.match(raw)
        body, pause = (m.group(1).strip(), int(m.group(2))) if m else (raw, pause_default)
        body = TAG_RE.sub("", body).strip()
        body, _ = strip_keep_markup(body)
        body = re.sub(r"\*+", "", body)
        if not body:
            continue
        pause = max(pause_min, min(pause, pause_max))
        chunks.append((body, pause))
    if chunks:
        t, _ = chunks[-1]
        chunks[-1] = (t, min(chunks[-1][1], pause_last_max))
    return chunks


async def synth_one(
    text: str,
    mp3: Path,
    voice: str,
    rate: str,
    pitch: str,
    *,
    retry_pitch: str,
    cfg: dict[str, Any] | None = None,
) -> None:
    if cfg is None:
        cfg = load_tts_config()
    speak = pronounce_for_tts(text, cfg)
    attempts = _cfg_int(cfg, "synth_attempts")
    switch_after = _cfg_int(cfg, "retry_pitch_after_attempt")
    min_bytes = _cfg_int(cfg, "min_mp3_bytes")
    sleep_base = _cfg_float(cfg, "retry_sleep_base_sec")
    sleep_step = _cfg_float(cfg, "retry_sleep_step_sec")
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            p = pitch if attempt < switch_after else retry_pitch
            await edge_tts.Communicate(speak, voice, rate=rate, pitch=p).save(str(mp3))
            if mp3.stat().st_size < min_bytes:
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
    cfg: dict[str, Any] | None = None,
) -> None:
    if cfg is None:
        cfg = load_tts_config()
    chunks = parse_chunks(input_path, cfg)
    if not chunks:
        raise SystemExit(f"無有效段落: {input_path}")

    sample_rate = _cfg_int(cfg, "sample_rate")
    afade = _cfg_float(cfg, "afade_in_sec")
    qscale = _cfg_int(cfg, "mp3_qscale")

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
                "1",
                "-af",
                f"afade=t=in:st=0:d={afade}",
                str(wav),
            )
            wavs.append(wav)
            sil = td_path / f"p_{i:03d}.wav"
            ffmpeg(
                "-f",
                "lavfi",
                "-i",
                f"anullsrc=r={sample_rate}:cl=mono",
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
        # 保留分段 wav，供出片字幕對齊真實時長（勿均估）
        segs = output_path.parent / "segs_v2"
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
    # None＝未在 CLI 指定 → 走 config／env；空字串勿當覆寫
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
