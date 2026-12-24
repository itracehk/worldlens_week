#!/usr/bin/env python3
"""已上片 public 時鬆開逐鏡 mp3／mp4 重製｜旗標在影片根 deliver/。

- remake.on：允許覆寫 M01／M10／M11 鏈（O25 製片 workshop）
- remake.off：鎖回（刪 remake.on）

用法：
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_video_remake.py \\
    --run goods/week/<slug> --on
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_video_remake.py \\
    --run goods/week/<slug> --off
"""
from __future__ import annotations

import argparse
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]

REMAKE_ON = "remake.on"
REMAKE_OFF = "remake.off"


def video_deliver_root(run: Path) -> Path:
    """影片交付根（yt_upload／shot mp4／phase1_keywords_shots）。"""
    return run.resolve() / "deliver"


def remake_on_path(run: Path) -> Path:
    return video_deliver_root(run) / REMAKE_ON


def remake_off_path(run: Path) -> Path:
    return video_deliver_root(run) / REMAKE_OFF


def is_remake_mode(run: Path) -> bool:
    run = run.resolve()
    if not run.is_dir():
        return False
    on_p = remake_on_path(run)
    off_p = remake_off_path(run)
    if off_p.is_file():
        return False
    return on_p.is_file()


def set_remake_on(run: Path, *, note: str = "O25 重製") -> Path:
    run = run.resolve()
    root = video_deliver_root(run)
    root.mkdir(parents=True, exist_ok=True)
    off_p = remake_off_path(run)
    if off_p.is_file():
        off_p.unlink()
    on_p = remake_on_path(run)
    on_p.write_text(f"{note.strip()}\n", encoding="utf-8")
    return on_p


def set_remake_off(run: Path, *, note: str = "O25 鎖") -> Path:
    run = run.resolve()
    root = video_deliver_root(run)
    root.mkdir(parents=True, exist_ok=True)
    on_p = remake_on_path(run)
    if on_p.is_file():
        on_p.unlink()
    off_p = remake_off_path(run)
    off_p.write_text(f"{note.strip()}\n", encoding="utf-8")
    return off_p


def main() -> int:
    ap = argparse.ArgumentParser(description="deliver/ remake.on｜remake.off")
    ap.add_argument("--run", type=Path, required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--on", action="store_true", help="寫 deliver/remake.on")
    g.add_argument("--off", action="store_true", help="寫 deliver/remake.off")
    ap.add_argument("--note", default="", help="旗標內一行備註")
    args = ap.parse_args()
    run = args.run
    if not run.is_absolute():
        run = OUT / run
    if not run.is_dir():
        raise SystemExit(f"MISS run {run}")
    note = (args.note or "").strip() or ("remake on" if args.on else "remake off")
    if args.on:
        p = set_remake_on(run, note=note)
    else:
        p = set_remake_off(run, note=note)
    from flash_shot_pieces import out_rel  # noqa: WPS433

    print(f"wrote {out_rel(p)} remake_mode={is_remake_mode(run)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())