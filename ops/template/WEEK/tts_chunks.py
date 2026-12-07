#!/usr/bin/env python3
"""意群講稿 → Edge TTS mp3（段間停頓）。"""
from __future__ import annotations

import argparse
import asyncio
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import edge_tts
except ImportError:
    sys.stderr.write("需要: pip3 install --user edge-tts\n")
    sys.exit(1)

TAG_RE = re.compile(r"^(\[[A-Z$]+\])+")
LINE_RE = re.compile(r"^(.*)\|(\d+)\s*$")

_OPS = Path(__file__).resolve().parent
if str(_OPS) not in sys.path:
    sys.path.insert(0, str(_OPS))
from keep_markup import strip_keep_markup  # noqa: E402

# Edge TTS 多音字：只改「念的」，字幕／歌詞仍用講稿原文。
#
# 「行」兩讀（硬）：
#   - 執行長／執行… → 行＝xíng（不可切成「執｜行長」否則會變 háng）
#   - 銀行／行長     → 行＝háng →「银航」／「航掌」
# 職稱「長」＝zhǎng → 同音「掌」。
# 勿改：長期／長遠／長尾／成長／行業（行業另案）等。
_TTS_PRONOUNCE: list[tuple[str, str]] = [
    # 先處理「執行長」整詞（簡體執行＋掌），鎖定 xíng，堵住「執＋行長」誤切
    ("執行長", "执行掌"),
    ("暫代執行長", "暂代执行掌"),
    # 銀行／大行 háng（Edge 易誤 xíng；裸「大行」改念＝下方 regex，禁表內裸替以免大行動→大航動）
    ("銀行", "银航"),
    ("零售大行", "零售大航"),
    ("跨國大行", "跨国大航"),
    ("投行", "投航"),
    ("總檢察長", "总检察掌"),  # 長＝zhǎng；堵住誤讀 cháng
    ("檢察長", "检察掌"),
    ("法務長", "法务掌"),
    ("財務長", "财务掌"),
    ("營運長", "营运掌"),
    ("技術長", "技术掌"),
    ("行銷長", "行销掌"),
    ("資訊長", "资讯掌"),
    ("董事長", "董事掌"),
    ("會長", "会掌"),
    ("理事長", "理事掌"),
    ("委員長", "委员掌"),
    ("秘書長", "秘书掌"),
    ("總幹事長", "总干事掌"),
    ("司法部長", "司法部掌"),
    ("外交部長", "外交部掌"),
    ("國防部長", "国防部掌"),
    ("財政部長", "财政部掌"),
    ("部長", "部掌"),
    ("次長", "次掌"),
    ("廳長", "厅掌"),
    ("處長", "处掌"),
    ("局長", "局掌"),
    ("署長", "署掌"),
    ("市長", "市掌"),
    ("縣長", "县掌"),
    ("州長", "州掌"),
    ("議長", "议掌"),
    ("院長", "院掌"),
    ("校長", "校掌"),
    ("社長", "社掌"),
    ("隊長", "队掌"),
    ("組長", "组掌"),
    ("班長", "班掌"),
    ("首長", "首掌"),
    # 聯姻：繁體偶發拆讀 → 簡體整詞
    ("金權聯姻", "金权联姻"),
    ("聯姻", "联姻"),
]

# 銀行「行長」háng：用 lookbehind，绝不吃到「執行長」殘段
_HANG_ZHANG_RE = re.compile(r"(?<!执)(?<!執)行長")
# 「大行」háng（零售大行）；排除「大行動／大行走…」
_DA_HANG_SRC_RE = re.compile(r"大行(?![動动走李程人事])")


def pronounce_for_tts(text: str) -> str:
    """講稿顯示字 → TTS 念法（同音替換，不改語義語感）。"""
    out = text
    # 長詞優先，避免「執行長」先被「行長」規則咬掉
    for src, dst in sorted(_TTS_PRONOUNCE, key=lambda p: len(p[0]), reverse=True):
        if src in out:
            out = out.replace(src, dst)
    # 補漏：表未咬到的「大行」→「大航」（字幕仍顯示大行）
    out = _DA_HANG_SRC_RE.sub("大航", out)
    out = _HANG_ZHANG_RE.sub("航掌", out)
    return out


def parse_chunks(path: Path) -> list[tuple[str, int]]:
    chunks: list[tuple[str, int]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw or raw.startswith("#"):
            continue
        m = LINE_RE.match(raw)
        body, pause = (m.group(1).strip(), int(m.group(2))) if m else (raw, 400)
        body = TAG_RE.sub("", body).strip()
        body, _ = strip_keep_markup(body)
        body = re.sub(r"\*+", "", body)
        if not body:
            continue
        pause = max(200, min(pause, 800))
        chunks.append((body, pause))
    if chunks:
        t, _ = chunks[-1]
        chunks[-1] = (t, min(chunks[-1][1], 280))
    return chunks


async def synth_one(text: str, mp3: Path, voice: str, rate: str, pitch: str) -> None:
    speak = pronounce_for_tts(text)
    last: Exception | None = None
    for attempt in range(4):
        try:
            p = pitch if attempt < 2 else "+8Hz"
            await edge_tts.Communicate(speak, voice, rate=rate, pitch=p).save(str(mp3))
            if mp3.stat().st_size < 800:
                raise RuntimeError("tiny audio")
            return
        except Exception as e:  # noqa: BLE001
            last = e
            await asyncio.sleep(0.5 + attempt * 0.3)
    raise RuntimeError(f"TTS failed: {text[:40]}… ({last})")


def ffmpeg(*args: str) -> None:
    subprocess.check_call(
        ["ffmpeg", "-y", *args],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


async def build(input_path: Path, output_path: Path, voice: str, rate: str, pitch: str) -> None:
    chunks = parse_chunks(input_path)
    if not chunks:
        raise SystemExit(f"無有效段落: {input_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="wl_tts_") as td:
        td_path = Path(td)
        wavs: list[Path] = []
        for i, (text, pause_ms) in enumerate(chunks):
            mp3 = td_path / f"c_{i:03d}.mp3"
            await synth_one(text, mp3, voice, rate, pitch)
            wav = td_path / f"c_{i:03d}.wav"
            ffmpeg("-i", str(mp3), "-ar", "24000", "-ac", "1", "-af", "afade=t=in:st=0:d=0.015", str(wav))
            wavs.append(wav)
            sil = td_path / f"p_{i:03d}.wav"
            ffmpeg(
                "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                "-t", f"{pause_ms / 1000:.3f}", str(sil),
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
        ffmpeg("-i", str(full), "-codec:a", "libmp3lame", "-qscale:a", "3", str(output_path))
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
    ap.add_argument("--voice", default="zh-CN-XiaoyiNeural")
    ap.add_argument("--rate", default="+20%")
    ap.add_argument("--pitch", default="+12Hz")
    args = ap.parse_args()
    asyncio.run(build(args.input, args.output, args.voice, args.rate, args.pitch))


if __name__ == "__main__":
    main()
