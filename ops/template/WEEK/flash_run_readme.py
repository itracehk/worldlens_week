#!/usr/bin/env python3
"""快訊 run/README.md 正本（Chat／K01／無頭 auto 同一版型）。

工人：`python3 ops/template/WEEK/flash_run_readme.py --slug … [--merge]`
寫稿後可 `--narration-rel audio/narration_v2_hormone.txt` 補講稿行。

版型對齊無頭 auto FULL 產物筆記（例 goods/week/…_musk…/README.md）。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
# 本 OUT 活躍根＝goods/week（禁誤寫 goods/flash）
GOODS = OUT / "goods" / "week"
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OUT / "ops"))

from portrait_gate import portrait_label_from_library  # noqa: E402
from product_run_paths import run_dir as _product_run_dir  # noqa: E402

_BULLET_RE = re.compile(r"^-\s+([^：`]+)：(?:`([^`]+)`|(.+))\s*$")
_PORTRAIT_LABEL_RE = re.compile(r"貼簽：`([^`]+)`")


def _h1_from_studio(studio_title: str) -> str:
    parts = [p.strip() for p in studio_title.split("｜") if p.strip()]
    if len(parts) >= 2:
        return f"{parts[0]}｜{parts[1]}"
    return parts[0] if parts else studio_title.strip()


def parse_readme_bullets(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in text.splitlines():
        m = _BULLET_RE.match(line.strip())
        if not m:
            continue
        key = m.group(1).strip()
        val = (m.group(2) if m.group(2) is not None else (m.group(3) or "")).strip()
        out[key] = val
    return out


def compose_readme_fields(
    *,
    slug: str,
    studio_title: str,
    library_slug: str | None = None,
    portrait_label: str | None = None,
    source: str = "",
    knife_summary: str = "",
    vs_public: str = "",
    narration_rel: str = "",
    status: str = "",
    include_catalog_meta: bool = True,
) -> dict[str, str]:
    """回傳有序欄位（空值仍可選擇略過）。"""
    h1 = _h1_from_studio(studio_title)
    lib = (library_slug or "").strip()
    label = (portrait_label or "").strip() or (
        portrait_label_from_library(lib) if lib else ""
    )
    fields: dict[str, str] = {"_h1": h1}
    fields["產品ID"] = slug
    fields["標題"] = studio_title.strip()
    if source.strip():
        fields["來源"] = source.strip()
    if knife_summary.strip():
        fields["刀一句"] = knife_summary.strip()
    if vs_public.strip():
        fields["vs public"] = vs_public.strip()
    if label:
        fields["貼簽"] = label
    narr = (narration_rel or "").strip()
    if narr:
        fields["講稿"] = narr
    if lib:
        fields["肖像"] = f"重用 `{lib}`"
    if include_catalog_meta:
        fields["狀態表"] = f'WEEK_CATALOG.items["{slug}"]（部件格）'
        fields["追蹤"] = "口令 **快訊產品列表** O25"
    if status.strip():
        fields["狀態"] = status.strip()
    return fields


def render_readme(fields: dict[str, str]) -> str:
    h1 = fields.get("_h1") or "快訊"
    lines = [f"# {h1}", ""]
    order = (
        "產品ID",
        "標題",
        "來源",
        "刀一句",
        "vs public",
        "貼簽",
        "講稿",
        "肖像",
        "狀態表",
        "追蹤",
        "狀態",
    )
    for key in order:
        val = fields.get(key, "").strip()
        if not val:
            continue
        if key in ("產品ID", "標題", "貼簽", "講稿"):
            lines.append(f"- {key}：`{val}`")
        else:
            lines.append(f"- {key}：{val}")
    return "\n".join(lines) + "\n"


def merge_fields(
    existing: dict[str, str], new: dict[str, str], *, overwrite: bool = True
) -> dict[str, str]:
    out = dict(existing)
    out["_h1"] = new.get("_h1") or out.get("_h1", "")
    for k, v in new.items():
        if k == "_h1":
            continue
        if not (v or "").strip():
            continue
        if overwrite or k not in out or not out[k].strip():
            out[k] = v.strip()
    return out


def write_run_readme(
    run: Path,
    fields: dict[str, str],
    *,
    merge: bool = False,
) -> None:
    run.mkdir(parents=True, exist_ok=True)
    readme = run / "README.md"
    merged = dict(fields)
    if merge and readme.is_file():
        old = parse_readme_bullets(
            readme.read_text(encoding="utf-8", errors="replace")
        )
        if old:
            merged = merge_fields({**old, "_h1": fields.get("_h1", "")}, fields)
    readme.write_text(render_readme(merged), encoding="utf-8")


def sync_from_catalog(slug: str, **extra: Any) -> dict[str, str]:
    from flash_manifest import get_item, studio_title_from_run  # noqa: WPS433

    item = get_item(slug) or {}
    lc = item.get("lifecycle") if isinstance(item.get("lifecycle"), dict) else {}
    pl = lc.get("topic_payload") if isinstance(lc.get("topic_payload"), dict) else {}
    run = _product_run_dir(slug, item)
    # goods＞DB：優先部件大標
    studio = (
        studio_title_from_run(run)
        or str(pl.get("studio_title") or item.get("title") or slug)
    ).strip().replace("`", "")
    lib = str(
        pl.get("library_slug") or item.get("library_slug") or ""
    ).strip()
    if not lib:
        slug_txt = run / "assets" / "portrait_library_slug.txt"
        if slug_txt.is_file():
            lib = slug_txt.read_text(encoding="utf-8").splitlines()[0].strip()
    lib = lib or None
    narr = ""
    if (run / "audio" / "narration_v2_hormone.txt").is_file():
        narr = "audio/narration_v2_hormone.txt"
    return compose_readme_fields(
        slug=slug,
        studio_title=studio,
        library_slug=lib,
        knife_summary=str(pl.get("knife_summary") or ""),
        vs_public=str(pl.get("vs_public") or ""),
        source=str(extra.get("source") or pl.get("topic_brief") or ""),
        narration_rel=str(extra.get("narration_rel") or narr),
        status=str(extra.get("status") or ""),
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="寫入／合併 goods/week/<slug>/README.md")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--studio-title", default="")
    ap.add_argument("--library-slug", default="")
    ap.add_argument("--knife-summary", default="")
    ap.add_argument("--vs-public", default="")
    ap.add_argument("--source", default="")
    ap.add_argument("--narration-rel", default="")
    ap.add_argument("--status", default="")
    ap.add_argument(
        "--merge",
        action="store_true",
        help="合併既有 README（不覆蓋已有刀／vs 等非空欄）",
    )
    ap.add_argument(
        "--from-catalog",
        action="store_true",
        help="刀／vs／標題等從 WEEK_CATALOG.lifecycle 補齊",
    )
    args = ap.parse_args()
    slug = args.slug.strip()
    run = _product_run_dir(slug)
    if args.from_catalog or not args.studio_title:
        fields = sync_from_catalog(
            slug,
            source=args.source,
            narration_rel=args.narration_rel,
            status=args.status,
        )
        if args.studio_title.strip():
            fields["標題"] = args.studio_title.strip()
            fields["_h1"] = _h1_from_studio(args.studio_title)
    else:
        fields = compose_readme_fields(
            slug=slug,
            studio_title=args.studio_title,
            library_slug=args.library_slug or None,
            knife_summary=args.knife_summary,
            vs_public=args.vs_public,
            source=args.source,
            narration_rel=args.narration_rel,
            status=args.status,
        )
    write_run_readme(run, fields, merge=args.merge)
    print(f"OK run_readme: {run / 'README.md'}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())