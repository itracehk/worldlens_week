#!/usr/bin/env python3
"""調整 WEEK_CATALOG.queue[] 順序（禁手改 JSON）。

用法：
  python3 ops/template/WEEK/queue_bump.py --head runs/2026-11-24_celeb-huang-ceo-reinstate
  python3 ops/template/WEEK/queue_bump.py --tail <slug>
  python3 ops/template/WEEK/queue_bump.py --slug <slug> --after <other_slug>
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
sys.path.insert(0, str(PKG))


def _slug_arg(raw: str) -> str:
    s = (raw or "").strip().replace("\\", "/")
    if s.startswith("runs/"):
        s = Path(s).name
    return s


def reorder(slug: str, *, head: bool = False, tail: bool = False, after: str = "") -> list[str]:
    from flash_manifest import load_catalog, save_catalog

    slug = _slug_arg(slug)
    cat = load_catalog()
    q = [str(x) for x in (cat.get("produce_queue") or cat.get("queue") or []) if str(x)]
    rest = [s for s in q if s != slug]
    if slug not in q:
        rest = rest + [slug]
    if head:
        new_q = [slug] + [s for s in rest if s != slug]
    elif tail:
        new_q = rest + [slug]
    elif after:
        after = _slug_arg(after)
        new_q = []
        placed = False
        for s in rest:
            new_q.append(s)
            if s == after and not placed:
                new_q.append(slug)
                placed = True
        if not placed:
            new_q = [slug] + rest
        elif slug not in new_q:
            new_q.append(slug)
    else:
        raise SystemExit("指定 --head、--tail 或 --after")
    cat["produce_queue"] = new_q
    cat["queue"] = new_q
    save_catalog(cat)
    return new_q


def main() -> int:
    ap = argparse.ArgumentParser(description="queue[] 排序")
    ap.add_argument("--slug", help="要移動的 slug（或 positional）")
    ap.add_argument("slug_pos", nargs="?", help="slug")
    ap.add_argument("--head", action="store_true", help="排到隊首")
    ap.add_argument("--tail", action="store_true", help="排到隊尾")
    ap.add_argument("--after", default="", help="插在指定 slug 之後")
    args = ap.parse_args()
    raw = args.slug or args.slug_pos or ""
    if not raw:
        ap.error("需要 slug")
    q = reorder(raw, head=args.head, tail=args.tail, after=args.after)
    print(f"OK queue_bump: head={q[0] if q else '—'} len={len(q)}")
    print("\n".join(q))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())