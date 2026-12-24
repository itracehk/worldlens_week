#!/usr/bin/env python3
"""L38 製圖｜依 write_ai.config stages.plates 分派 OpenArt 或 Vertex。

  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_plates_run.py \\
    --slug <產品ID> [--shot N] [--provider openart|vertex]

- local → flash_local_plates（memo → layout → 透明 plate.png｜$0）
- vertex → flash_vertex_plates（layout JSON → Pillow plate.png）
- openart → 各鏡 openart.md｜flash_storyboard_openart --doc（禁代 split）
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

_PKG = Path(__file__).resolve().parents[1]
_OUT = (
    Path(os.environ["OUT_ROOT"]).resolve()
    if (os.environ.get("OUT_ROOT") or "").strip()
    else _PKG.parents[2]
)
sys.path.insert(0, str(_PKG))

from write_ai_config import provider_for_plates  # noqa: E402

_SHOT_DIR = re.compile(r"^shot_(\d+)$")


def _run(cmd: list[str]) -> int:
    e = os.environ.copy()
    e["OUT_ROOT"] = str(_OUT)
    print("RUN:", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, cwd=str(_OUT), env=e)
    return int(r.returncode)


def _openart_docs(slug: str, shot: int | None) -> list[Path]:
    pieces = _OUT / "goods" / "week" / slug / "deliver" / "shot_pieces"
    docs: list[Path] = []
    if pieces.is_dir():
        dirs = sorted(pieces.glob("shot_*"))
        for d in dirs:
            if not d.is_dir():
                continue
            m = _SHOT_DIR.match(d.name)
            if not m:
                continue
            sid = int(m.group(1))
            if shot and sid != int(shot):
                continue
            p = d / "openart.md"
            if p.is_file() and p.stat().st_size >= 40:
                docs.append(p)
    if docs:
        return docs
    # 旁路 batches
    batch_dir = (
        _OUT / "goods" / "week" / slug / "deliver" / "storyboard_openart_batches"
    )
    if not batch_dir.is_dir():
        return []
    for p in sorted(batch_dir.glob("*.md")):
        if p.name.upper().startswith("README") or p.name.startswith("."):
            continue
        if p.stat().st_size < 40:
            continue
        if shot and shot > 0:
            # batch_NN.md 或檔名含鏡號
            if f"{int(shot):02d}" not in p.stem and f"_{int(shot)}" not in p.stem:
                continue
        docs.append(p)
    return docs


def run_local(slug: str, shot: int | None) -> int:
    cmd = [
        sys.executable,
        str(_PKG / "cron" / "flash_local_plates.py"),
        "--slug",
        slug,
    ]
    if shot and int(shot) > 0:
        cmd.extend(["--shot", str(int(shot))])
    return _run(cmd)


def run_vertex(slug: str, shot: int | None) -> int:
    cmd = [
        sys.executable,
        str(_PKG / "cron" / "flash_vertex_plates.py"),
        "--slug",
        slug,
    ]
    if shot and int(shot) > 0:
        cmd.extend(["--shot", str(int(shot))])
    return _run(cmd)


def run_openart(slug: str, shot: int | None) -> int:
    docs = _openart_docs(slug, shot)
    if not docs:
        hint = (
            f"shot_{int(shot):02d}/openart.md"
            if shot and int(shot) > 0
            else "shot_pieces/shot_NN/openart.md"
        )
        print(
            f"MISS_OPENART_DOC: 缺 {hint}｜先 flash_storyboard_split（禁本工人代跑）",
            file=sys.stderr,
        )
        return 3
    oa = str(_PKG / "flash_storyboard_openart.py")
    for doc in docs:
        rel = doc.relative_to(_OUT).as_posix()
        rc = _run([sys.executable, oa, "--doc", rel])
        if rc != 0:
            return rc
    print(f"OK openart plates docs={len(docs)} slug={slug}", flush=True)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="L38 製圖分派｜local／OpenArt／Vertex")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--shot", type=int, default=0, help="單鏡；0＝全鏡")
    ap.add_argument(
        "--provider",
        default="",
        help="覆寫設定檔（local｜openart｜vertex）",
    )
    args = ap.parse_args()
    slug = args.slug.strip()
    if not slug:
        print("FAIL: 需要 --slug", file=sys.stderr)
        return 2
    shot = int(args.shot) if args.shot and int(args.shot) > 0 else None
    provider = (args.provider or "").strip() or provider_for_plates()
    print(
        f"START flash_plates_run provider={provider} slug={slug} "
        f"shot={shot or 'all'}",
        flush=True,
    )
    if provider == "local":
        return run_local(slug, shot)
    if provider == "vertex":
        return run_vertex(slug, shot)
    if provider == "openart":
        return run_openart(slug, shot)
    print(f"FAIL: plates provider={provider} 未接（准 local｜openart｜vertex）", file=sys.stderr)
    return 5


if __name__ == "__main__":
    raise SystemExit(main())
