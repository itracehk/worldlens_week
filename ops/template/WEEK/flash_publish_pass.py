#!/usr/bin/env python3
"""（相容）快訊成片就緒檢查｜publish_queue 已廢（2026-11-30）。

用法：
  python3 ops/template/WEEK/flash_publish_pass.py --slug goods/week/<slug>

等同 enqueue_publish：只驗 M02 就緒，不入隊。發佈＝口令 快訊發佈／run_episode --upload-only。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
OPS = PKG.parents[1]
for p in (PKG, OPS, OPS / "system"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from flash_manifest import enqueue_publish, sync_deliver_uris  # noqa: E402


def _norm_slug(raw: str) -> str:
    s = (raw or "").strip().replace("\\", "/")
    for prefix in ("goods/week/", "flash/"):
        if s.startswith(prefix):
            s = s[len(prefix) :]
    return s.strip("/")


def main() -> int:
    ap = argparse.ArgumentParser(description="快訊成片就緒｜無隊列")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--note", default="", help="（忽略）")
    ap.add_argument("--skip-enqueue", action="store_true", help="（相容）")
    args = ap.parse_args()
    slug = _norm_slug(args.slug)
    if not slug:
        raise SystemExit("缺 slug")
    sync_deliver_uris(slug)
    return enqueue_publish(slug)


if __name__ == "__main__":
    raise SystemExit(main())