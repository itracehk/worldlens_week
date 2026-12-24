#!/usr/bin/env python3
"""配產品ID（slot）供無頭選題／W01｜多機並行：先配號再傳 WEEK_RUN_SLUG。

用法：
  python3 ops/template/WEEK/flash_run_slug_allocate.py
  python3 ops/template/WEEK/flash_run_slug_allocate.py --slug <已配號>  # 接力／核對
"""
from __future__ import annotations

import argparse
import re
import secrets
import sys
from datetime import datetime
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OUT / "ops" / "system"))

from flash_manifest import get_item, load_catalog, patch_item  # noqa: E402

_SLUG_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_[a-zA-Z0-9_-]+$")


def _valid_slug(slug: str) -> bool:
    return bool(_SLUG_RE.match((slug or "").strip()))


def _host_tag() -> str:
    try:
        from host_registry import host_identity  # noqa: WPS433

        h = str(
            host_identity().get("nickname")
            or host_identity().get("hostname")
            or "host"
        )
    except Exception:  # noqa: BLE001
        h = "host"
    h = re.sub(r"[^a-z0-9]+", "", h.lower())[:8] or "host"
    return h


def _new_slug() -> str:
    day = datetime.now().strftime("%Y-%m-%d")
    tag = _host_tag()
    for _ in range(12):
        tok = secrets.token_hex(3)
        slug = f"{day}_celeb-slot-{tag}-{tok}"
        items = load_catalog().get("items") if isinstance(load_catalog().get("items"), dict) else {}
        if slug not in items:
            return slug
    return f"{day}_celeb-slot-{tag}-{secrets.token_hex(4)}"


def reserve_slot(slug: str, *, note: str = "") -> str:
    slug = slug.strip()
    if not slug:
        raise ValueError("slug 空")
    pl0 = (get_item(slug).get("lifecycle") or {}).get("topic_payload") or {}
    if isinstance(pl0, dict) and pl0.get("k01_at"):
        return slug
    run = OUT / "goods" / "week" / slug
    run.mkdir(parents=True, exist_ok=True)
    (run / "README.md").write_text(
        "\n".join(
            [
                "# 匯報產品（K00 完整樹）",
                "",
                f"- 產品ID：`{slug}`",
                f"- 部件正本在 run 目錄；可手改任一檔後 M02／Studio 發佈（`WEEK_RUN_SLUG` 不變）",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    item = get_item(slug)
    lc = item.setdefault("lifecycle", {})
    if isinstance(lc, dict):
        lc["cur_no"] = 1
        lc["cur_key"] = "topic"
        pl = lc.setdefault("topic_payload", {})
        if isinstance(pl, dict) and not pl.get("slot_reserved_at"):
            pl["slot_reserved_at"] = datetime.now().astimezone().isoformat()
            if note:
                pl["slot_note"] = note.strip()
    patch_item(
        slug,
        stage="draft",
        product_code="匯報",
        lifecycle=lc if isinstance(lc, dict) else {},
        topic_note=(note or "slot_reserve").strip(),
    )
    try:
        from catalog_report_emit import emit as report_emit  # noqa: WPS433
        from host_registry import host_identity  # noqa: WPS433

        ident = host_identity()
        h = str(ident.get("nickname") or ident.get("hostname") or "MBP")
        report_emit(
            host=h,
            action="slot_reserve",
            slug=slug,
            note=note or "flash_run_slug_allocate",
            refresh=False,
        )
    except Exception:  # noqa: BLE001
        pass
    return slug


def main() -> int:
    ap = argparse.ArgumentParser(description="配 WEEK_RUN_SLUG（產品ID slot）")
    ap.add_argument("--slug", default="", help="沿用／核對已配號")
    ap.add_argument("--note", default="", help="多機備註（主機名等）")
    args = ap.parse_args()
    slug = (args.slug or "").strip() or _new_slug()
    if not _valid_slug(slug):
        print(f"FAIL: 非法產品ID（len={len(slug)}）", file=sys.stderr)
        return 2
    try:
        reserve_slot(slug, note=args.note)
    except ValueError as err:
        print(f"FAIL: {err}", file=sys.stderr)
        return 2
    print(slug, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())