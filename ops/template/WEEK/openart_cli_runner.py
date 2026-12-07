#!/usr/bin/env python3
"""呼叫 OpenArt 官方 CLI（https://github.com/OpenArt-AI/cli）生圖。"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

OPENART_INSTALL = (
    "安裝：curl -fsSL https://raw.githubusercontent.com/OpenArt-AI/cli/main/install.sh | sh\n"
    "登入：openart login\n"
    "查餘額：openart account"
)


def openart_bin() -> str | None:
    override = (os.environ.get("OPENART_BIN") or "").strip()
    if override:
        return override if Path(override).is_file() else shutil.which(override)
    return shutil.which("openart")


def require_openart() -> str:
    bin_ = openart_bin()
    if not bin_:
        print("MISS openart CLI（終端生圖必裝）", file=sys.stderr)
        print(OPENART_INSTALL, file=sys.stderr)
        raise SystemExit(2)
    return bin_


def _run_cmd(cmd: list[str], *, timeout_s: float = 600.0) -> tuple[int, str, str]:
    """跑 CLI｜stdout/stderr 邊跑邊印（給 o25 彈層），勿整段 capture 等到結束才出 log。"""
    import threading
    import time

    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
    except OSError as exc:
        return 127, "", str(exc)

    chunks: list[str] = []
    stop_hb = threading.Event()

    def _heartbeat() -> None:
        t0 = time.monotonic()
        while not stop_hb.wait(15.0):
            elapsed = int(time.monotonic() - t0)
            print(
                f"OPENART …仍在等 CLI（已 {elapsed}s／timeout {int(timeout_s)}s）",
                file=sys.stderr,
                flush=True,
            )

    hb = threading.Thread(target=_heartbeat, daemon=True)
    hb.start()
    try:
        assert proc.stdout is not None
        for line in proc.stdout:
            chunks.append(line)
            sys.stderr.write(line)
            if not line.endswith("\n"):
                sys.stderr.write("\n")
            sys.stderr.flush()
        code = proc.wait(timeout=max(1.0, timeout_s))
    except subprocess.TimeoutExpired:
        proc.kill()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        stop_hb.set()
        return 124, "".join(chunks), f"timeout after {timeout_s}s"
    finally:
        stop_hb.set()
    merged = "".join(chunks)
    return int(code if code is not None else 1), merged, ""


def _parse_generate_json(stdout: str) -> dict[str, Any]:
    text = stdout.strip()
    if not text:
        return {}
    # CLI --json 可能一整段 JSON 或多行；取最後個合法 object
    for chunk in reversed(re.split(r"\n(?=\{)", text)):
        chunk = chunk.strip()
        if not chunk.startswith("{"):
            continue
        try:
            return json.loads(chunk)
        except json.JSONDecodeError:
            continue
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}


def _extract_url(data: dict[str, Any]) -> str:
    for key in ("url", "imageUrl", "image_url", "downloadUrl", "download_url"):
        v = data.get(key)
        if isinstance(v, str) and v.startswith("http"):
            return v
    inner = data.get("data")
    if isinstance(inner, dict):
        return _extract_url(inner)
    if isinstance(inner, list) and inner:
        first = inner[0]
        if isinstance(first, dict):
            return _extract_url(first)
    return ""


def _download_url(url: str, dest: Path) -> None:
    from goods_write_archive import write_bytes  # noqa: WPS433

    req = urllib.request.Request(url, headers={"User-Agent": "worldlens-week/1"})
    with urllib.request.urlopen(req, timeout=120) as resp:  # noqa: S310
        data = resp.read()
    archived = write_bytes(dest, data, note="openart_download")
    if archived:
        print(f"archive ← {archived}", file=sys.stderr)


def _reframe_169_enabled() -> bool:
    raw = (os.environ.get("OPENART_REFRAME_169") or "0").strip().lower()
    return raw not in ("0", "false", "no", "off")


def _archive_openart_raw(dest: Path) -> Path | None:
    """另存 *_openart_raw；舊 raw 先 archive 再覆寫。"""
    from goods_write_archive import copy2_replace  # noqa: WPS433

    if not dest.is_file():
        return None
    suffix = dest.suffix.lower() or ".jpg"
    raw = dest.with_name(f"{dest.stem}_openart_raw{suffix}")
    if raw.exists() and raw.resolve() == dest.resolve():
        return None
    archived = copy2_replace(dest, raw, note="openart_raw")
    if archived:
        print(f"archive ← {archived}", file=sys.stderr)
    return raw


def reframe_jpeg_to_169(
    path: Path,
    *,
    width: int = 1920,
    height: int = 1080,
) -> bool:
    """方圖／非 16:9 → 裁切滿版 1920×1080（不重買圖時補救）。"""
    ffm = shutil.which("ffmpeg")
    if not ffm or not path.is_file():
        return False
    tmp = path.with_name(f"{path.stem}.reframe.tmp{path.suffix}")
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height}"
    )
    cmd = [
        ffm,
        "-y",
        "-i",
        str(path),
        "-vf",
        vf,
        "-frames:v",
        "1",
        "-q:v",
        "2",
        str(tmp),
    ]
    code, _, err = _run_cmd(cmd, timeout_s=120.0)
    if code != 0 or not tmp.is_file():
        if tmp.is_file():
            tmp.unlink()
        if err.strip():
            print(f"OPENART reframe warn: {err.strip()[:500]}", file=sys.stderr)
        return False
    tmp.replace(path)
    return True


def generate_image_to_file(
    *,
    prompt: str,
    dest: Path,
    model: str,
    aspect_ratio: str = "16:9",
    resolution: str = "2K",
    dry_run: bool = False,
    timeout_s: float = 900.0,
) -> dict[str, Any]:
    """單張 text2image；成功寫入 dest（.jpg/.png 依下載內容）。

    openart CLI 0.1.1 的 image 子命令只送 prompt（預設 1:1 → 常見 1024²）。
    模型表單支援 aspectRatio／resolution，但須等 CLI 補旗標或改走 OpenArt MCP。
    下載後預設保留原圖（不裁）；OPENART_REFRAME_169=1 時先存 *_openart_raw.* 再 ffmpeg 裁 1920×1080。
    """
    from goods_write_archive import prepare_replace  # noqa: WPS433

    bin_ = require_openart()
    dest.parent.mkdir(parents=True, exist_ok=True)
    # CLI／下載覆寫前：舊 shot 先 archive
    archived0 = prepare_replace(dest, note="openart_pre_generate")
    if archived0:
        print(f"archive ← {archived0}", file=sys.stderr)
    full_prompt = prompt.strip()
    if aspect_ratio and aspect_ratio not in full_prompt:
        full_prompt = f"{full_prompt} Aspect ratio {aspect_ratio}."
    if resolution and resolution not in full_prompt:
        full_prompt = f"{full_prompt} Resolution {resolution}."
    cmd = [
        bin_,
        "generate",
        "image",
        full_prompt,
        "--model",
        model,
        "-o",
        str(dest),
        "--json",
        "--no-input",
        "--yes",
        "--timeout",
        "12m",
    ]
    if dry_run:
        cmd.append("--dry-run")
    code, out, err = _run_cmd(cmd, timeout_s=timeout_s)
    row: dict[str, Any] = {
        "ok": code == 0,
        "exit_code": code,
        "dest": str(dest),
        "cmd_preview": f"{bin_} generate image <prompt> --model {model} -o {dest.name}",
    }
    if err.strip():
        row["stderr"] = err.strip()[:2000]
    if not row["ok"]:
        return row
    data = _parse_generate_json(out)
    row["response"] = data
    if dry_run:
        row["dry_run"] = True
        return row
    url = _extract_url(data)
    if url:
        try:
            _download_url(url, dest)
            row["downloaded"] = True
        except (urllib.error.URLError, OSError) as exc:
            row["download_error"] = str(exc)
    else:
        # CLI 可能已用 -o 寫檔；找目錄內最新檔
        latest = None
        latest_mtime = 0.0
        for p in dest.parent.iterdir():
            if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"} and p.is_file():
                mt = p.stat().st_mtime
                if mt >= latest_mtime:
                    latest_mtime = mt
                    latest = p
        if latest and latest != dest:
            from goods_write_archive import prepare_replace as _prep  # noqa: WPS433

            arch = _prep(dest, note="openart_rename")
            if arch:
                print(f"archive ← {arch}", file=sys.stderr)
            latest.rename(dest)
            row["renamed_from"] = str(latest)
        elif latest and latest == dest:
            row["downloaded"] = True
        else:
            row["warn"] = "no_url_and_no_new_file"
    if not dry_run and dest.is_file():
        archived = _archive_openart_raw(dest)
        if archived is not None:
            row["openart_raw"] = str(archived)
        # 分鏡靜幀：透明／近白底 → 填 #F6F3EC（字級加大＋統一奶油底｜可 WEEK_STORYBOARD_CREAM_FILL=0 關）
        try:
            from storyboard_frame_postprocess import (  # noqa: WPS433
                alpha_plate_enabled,
                apply_alpha_plate,
                apply_cream_fill,
                cream_fill_enabled,
            )

            if alpha_plate_enabled():
                fill_row = apply_alpha_plate(dest)
                row["alpha_plate"] = fill_row
                dest_png = Path(str(fill_row.get("dest") or dest))
                if dest_png.is_file():
                    row["dest"] = str(dest_png)
                if fill_row.get("path") == "chroma_fallback":
                    print(
                        f"OPENART alpha_plate chroma keyed={fill_row.get('keyed_pct')}% → {dest_png.name}",
                        file=sys.stderr,
                    )
                elif fill_row.get("ok"):
                    print(f"OPENART alpha_plate → {dest_png.name}", file=sys.stderr)
            elif cream_fill_enabled():
                fill_row = apply_cream_fill(dest)
                row["cream_fill"] = fill_row
                if fill_row.get("path") == "chroma_fallback":
                    print(
                        f"OPENART cream_fill chroma keyed={fill_row.get('keyed_pct')}% → {dest.name}",
                        file=sys.stderr,
                    )
                elif fill_row.get("ok") and not fill_row.get("skipped"):
                    print(f"OPENART cream_fill native_rgba → {dest.name}", file=sys.stderr)
        except Exception as exc:  # noqa: BLE001
            row["postprocess_error"] = str(exc)
            print(f"OPENART postprocess warn: {exc}", file=sys.stderr)
    dest_p = Path(row.get("dest") or dest)
    if (
        not dry_run
        and dest_p.is_file()
        and aspect_ratio in ("16:9", "16/9")
        and _reframe_169_enabled()
    ):
        if reframe_jpeg_to_169(dest_p):
            row["reframed_16_9"] = True
        else:
            row["reframed_16_9"] = False
            print(
                "OPENART warn: 出圖可能非 16:9（CLI 未送 aspectRatio）；"
                "成片預設 cover 滿屏裁切；重畫請 OpenArt MCP params 16:9+2K",
                file=sys.stderr,
            )
    return row


def run_storyboard_batch(
    shots: list[dict[str, str]],
    *,
    frames_dir: Path,
    model: str,
    dry_run: bool = False,
    slug: str = "",
    batch_no: int = 0,
) -> dict[str, Any]:
    """依序生圖 → 一鏡一夾則 plate.png；否則 storyboard_frames/shot_XX.png。"""
    require_openart()
    from storyboard_frame_postprocess import alpha_plate_enabled  # noqa: WPS433

    plate_ext = "png" if alpha_plate_enabled() else "jpg"
    shot_folder = bool(re.match(r"^shot_\d+$", frames_dir.name, re.I))
    results: list[dict[str, Any]] = []
    for s in shots:
        num = str(s.get("shot") or "0").zfill(2)
        if shot_folder:
            dest = frames_dir / (f"plate.{plate_ext}")
        else:
            dest = frames_dir / f"shot_{num}.{plate_ext}"
        prompt = (s.get("prompt") or "").strip()
        if not prompt:
            # 0 輸入＝拒做（勿 continue 當成「略過一鏡仍成功」）
            results.append(
                {
                    "shot": s.get("shot"),
                    "ok": False,
                    "error": "empty_prompt",
                }
            )
            break
        print(
            f"OPENART shot {s.get('shot')} → {dest.name}"
            + (" (dry-run)" if dry_run else ""),
            file=sys.stderr,
            flush=True,
        )
        print(
            "OPENART 呼叫 CLI 生圖中（API 常要 1–3 分；期間會每 15s 心跳）…",
            file=sys.stderr,
            flush=True,
        )
        # 不改寫 prompt（禁追加英文 Aspect ratio／Resolution）＝與外 AI／Google 同句
        row = generate_image_to_file(
            prompt=prompt,
            dest=dest,
            model=model,
            dry_run=dry_run,
            aspect_ratio="",
            resolution="",
        )
        row["shot"] = s.get("shot")
        row["label"] = s.get("label")
        results.append(row)
        if not row.get("ok") and not dry_run:
            break
    manifest = {
        "slug": slug,
        "batch": batch_no,
        "model": model,
        "frames_dir": str(frames_dir),
        "dry_run": dry_run,
        "results": results,
    }
    if not dry_run and frames_dir.is_dir():
        from goods_write_archive import write_text as _gw  # noqa: WPS433

        manifest_path = (
            frames_dir / "openart_manifest.json"
            if shot_folder
            else frames_dir / f"batch_{batch_no:02d}_manifest.json"
        )
        arch = _gw(
            manifest_path,
            json.dumps(manifest, ensure_ascii=False, indent=2),
            note="openart_manifest",
        )
        if arch:
            print(f"archive ← {arch}", file=sys.stderr)
    return manifest