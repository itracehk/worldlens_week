#!/usr/bin/env python3
"""（廢 2026-11-30）製程【過】閘已取消；部件就緒＝檔案非 PLACEHOLDER。

保留 CLI 相容舊口令／o25-exec；不再寫 .audio_pass 等薄章。
重做請先：python3 ops/template/WEEK/flash_part_archive.py --slug … --part …
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
for p in (PKG, PKG.parents[1], PKG.parents[1] / "system"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))


def _norm_slug(raw: str) -> str:
    s = (raw or "").strip().replace("\\", "/")
    for prefix in ("goods/week/", "flash/"):
        if s.startswith(prefix):
            s = s[len(prefix) :]
    return s.strip("/")


def main() -> int:
    ap = argparse.ArgumentParser(description="（廢）製片過閘｜no-op")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--stage", default="")
    ap.add_argument("--note", default="")
    args = ap.parse_args()
    slug = _norm_slug(args.slug)
    print(
        f"OK flash_produce_pass retired slug={slug} stage={args.stage or '—'} "
        f"｜無【過】｜重做先 flash_part_archive",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())