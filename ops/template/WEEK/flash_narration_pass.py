#!/usr/bin/env python3
"""（廢 K04 閘 2026-11-30）僅備份講稿；不寫 .narration_pass。

用法：
  python3 ops/template/WEEK/flash_narration_pass.py --slug goods/week/<slug>
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
for p in (PKG, PKG.parents[1], PKG.parents[1] / "system"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from flash_part_archive import archive_part  # noqa: E402


def _norm_slug(raw: str) -> str:
    s = (raw or "").strip().replace("\\", "/")
    for prefix in ("goods/week/", "flash/"):
        if s.startswith(prefix):
            s = s[len(prefix) :]
    return s.strip("/")


def main() -> int:
    ap = argparse.ArgumentParser(description="講稿備份（重做前）")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--note", default="narration_redo")
    args = ap.parse_args()
    slug = _norm_slug(args.slug)
    r = archive_part(slug, "narration", note=args.note)
    print(
        f"OK narration_redo slug={slug}｜無【過】｜可再跑 K03 寫稿",
        flush=True,
    )
    return 0 if r.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())