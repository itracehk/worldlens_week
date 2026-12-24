#!/usr/bin/env python3
"""L38｜本機 $0：memo → plate_layout.v1.json → 透明底 plate.png（禁 Vertex／OpenArt）。

用法：
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_local_plates.py --slug <產品ID>
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_local_plates.py --slug <ID> --shot 1
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

_PKG = Path(__file__).resolve().parents[1]
_OUT = (
    Path(os.environ["OUT_ROOT"]).resolve()
    if (os.environ.get("OUT_ROOT") or "").strip()
    else _PKG.parents[2]
)
sys.path.insert(0, str(_PKG))

from flash_shot_pieces import piece_dir  # noqa: E402
from week_plate_layout import save_plate  # noqa: E402
from week_plate_layout_from_memo import layout_from_memo_text  # noqa: E402

_SHOT_DIR = re.compile(r"^shot_(\d+)$")
_MEMO_CHUNK = re.compile(
    r"(^##\s*分鏡\s*(\d+)\s*[｜|][\s\S]*?)(?=^##\s*分鏡\s*\d+\s*[｜|]|\Z)",
    re.M,
)


def _memo_chunk(full_memo: str, shot_id: int) -> str:
    for m in _MEMO_CHUNK.finditer(full_memo or ""):
        if int(m.group(2)) == int(shot_id):
            return m.group(1).strip()
    return ""


def _shot_dirs(slug: str, shot: int | None) -> list[tuple[int, Path]]:
    pieces = _OUT / "goods" / "week" / slug / "deliver" / "shot_pieces"
    if not pieces.is_dir():
        return []
    out: list[tuple[int, Path]] = []
    for d in sorted(pieces.iterdir()):
        if not d.is_dir():
            continue
        m = _SHOT_DIR.match(d.name)
        if not m:
            continue
        sid = int(m.group(1))
        if shot and sid != int(shot):
            continue
        out.append((sid, d))
    return out


def run_slug(slug: str, *, shot: int | None = None) -> int:
    from goods_write_archive import write_text  # noqa: WPS433

    slug = (slug or "").strip()
    goods = _OUT / "goods" / "week" / slug
    if not goods.is_dir():
        print(f"MISS_GOODS: {goods}", file=sys.stderr)
        return 2
    full_memo_p = goods / "deliver" / "storyboard_memo_v14.md"
    full_memo = ""
    if full_memo_p.is_file() and full_memo_p.stat().st_size > 40:
        full_memo = full_memo_p.read_text(encoding="utf-8", errors="replace")

    dirs = _shot_dirs(slug, shot)
    if not dirs:
        print("MISS｜shot_pieces／shot_NN", file=sys.stderr)
        return 2

    ok = 0
    miss = 0
    for sid, d in dirs:
        memo_p = d / "memo.md"
        if memo_p.is_file() and memo_p.stat().st_size > 40:
            text = memo_p.read_text(encoding="utf-8", errors="replace")
        else:
            text = _memo_chunk(full_memo, sid)
        if not text.strip():
            print(f"MISS memo｜shot_{sid:02d}", flush=True)
            miss += 1
            continue
        lay = layout_from_memo_text(text, shot_id=sid)
        if not str(lay.get("title") or "").strip():
            print(f"MISS title｜shot_{sid:02d}", flush=True)
            miss += 1
            continue
        piece = piece_dir(goods, sid)
        piece.mkdir(parents=True, exist_ok=True)
        layout_p = piece / "plate_layout.v1.json"
        plate_p = piece / "plate.png"
        write_text(
            layout_p,
            json.dumps(lay, ensure_ascii=False, indent=2) + "\n",
            note=f"local_plate layout {sid:02d}",
        )
        save_plate(lay, plate_p)
        print(f"OK shot_{sid:02d} local layout+plate transparent → {piece.relative_to(_OUT)}", flush=True)
        ok += 1

    print(
        f"OK flash_local_plates slug={slug} ok={ok} miss={miss} engine=pillow+$0（no vertex｜no openart）",
        flush=True,
    )
    return 0 if ok else 2


def main() -> int:
    ap = argparse.ArgumentParser(description="本機 memo→透明 plate（$0）")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--shot", type=int, default=0, help="單鏡；0＝全鏡")
    args = ap.parse_args()
    shot = int(args.shot) if args.shot and int(args.shot) > 0 else None
    print(f"START flash_local_plates slug={args.slug.strip()} shot={shot or 'all'}", flush=True)
    return run_slug(args.slug.strip(), shot=shot)


if __name__ == "__main__":
    raise SystemExit(main())