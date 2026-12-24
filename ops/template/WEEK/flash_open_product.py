#!/usr/bin/env python3
"""匯報開產品：產品ID + goods/week 全套部件（出生即完整體；可直達 M02；不燒 token）。"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OUT / "ops" / "system"))

from flash_manifest import get_item, patch_item  # noqa: E402
from flash_product_scaffold import ensure_product_scaffold  # noqa: E402
from flash_run_slug_allocate import _new_slug, _valid_slug, reserve_slot  # noqa: E402
from title_layout import default_flash_studio_title  # noqa: E402


def open_product(*, slug: str = "", note: str = "") -> tuple[str, Path]:
    sid = (slug or "").strip() or _new_slug()
    if not _valid_slug(sid):
        raise ValueError(f"非法產品ID：{sid!r}")
    reserve_slot(sid, note=note or "flash_open_product")
    studio_title = default_flash_studio_title(sid)
    run = OUT / "goods" / "week" / sid
    ensure_product_scaffold(
        run,
        sid,
        studio_title=studio_title,
        force_placeholders=True,
    )
    item = get_item(sid)
    lc = item.get("lifecycle") if isinstance(item.get("lifecycle"), dict) else {}
    pl = lc.get("topic_payload") if isinstance(lc.get("topic_payload"), dict) else {}
    if not isinstance(pl, dict):
        pl = {}
    pl["studio_title"] = studio_title
    patch_item(
        sid,
        title=studio_title,
        product_code="匯報",
        lifecycle={"topic_payload": pl},
    )
    return sid, run


def main() -> int:
    ap = argparse.ArgumentParser(description="匯報開產品（ID＋目錄＋全套部件）")
    ap.add_argument("--slug", default="", help="指定產品ID（預設自動配號）")
    ap.add_argument("--note", default="", help="event 備註")
    args = ap.parse_args()
    try:
        sid, run = open_product(slug=args.slug, note=args.note)
    except ValueError as err:
        print(f"FAIL: {err}", file=sys.stderr)
        return 2
    from flash_shot_pieces import out_rel  # noqa: WPS433

    print(sid, flush=True)
    print(f"run={out_rel(run)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())