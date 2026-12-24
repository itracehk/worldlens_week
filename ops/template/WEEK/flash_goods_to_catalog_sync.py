#!/usr/bin/env python3
"""單向 goods/week/* → WEEK_CATALOG（O25【同步 goods→DB】）。"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
GOODS_WEEK = OUT / "goods" / "week"
_SKIP_DIR = frozenset({"template", ".ds_store"})
_SLUG_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_")


def list_goods_run_slugs() -> list[str]:
    if not GOODS_WEEK.is_dir():
        return []
    out: list[str] = []
    for p in sorted(GOODS_WEEK.iterdir(), reverse=True):
        if not p.is_dir() or p.name.lower() in _SKIP_DIR:
            continue
        if p.name.startswith("."):
            continue
        if not _SLUG_RE.match(p.name):
            continue
        out.append(p.name)
    return out


def sync_all_goods_to_db() -> dict:
    sys.path.insert(0, str(PKG))
    from flash_manifest import sync_item_from_run  # noqa: WPS433

    slugs = list_goods_run_slugs()
    ok: list[str] = []
    errs: list[dict[str, str]] = []
    n = len(slugs)
    print(f"[goods→DB] start n={n}", flush=True)
    for i, slug in enumerate(slugs, start=1):
        run = GOODS_WEEK / slug
        try:
            print(f"[goods→DB] {i}/{n} {slug}", flush=True)
            sync_item_from_run(slug, run)
            ok.append(slug)
        except Exception as exc:  # noqa: BLE001
            errs.append({"slug": slug, "error": f"{type(exc).__name__}: {exc}"[:240]})
    subprocess.run(
        [sys.executable, str(PKG / "flash_lifecycle_print.py")],
        cwd=OUT,
        check=False,
    )
    print(
        f"OK sync_all_goods_to_db n={len(ok)} errs={len(errs)}",
        flush=True,
    )
    return {
        "n": len(ok),
        "slugs": ok[:80],
        "errors": errs[:20],
    }


def main() -> int:
    r = sync_all_goods_to_db()
    print(f"sync_all_goods_to_db n={r['n']}", flush=True)
    return 0 if not r.get("errors") else 1


if __name__ == "__main__":
    raise SystemExit(main())