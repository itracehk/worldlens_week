#!/usr/bin/env python3
"""K01 快訊選題入庫：產品 slug + WEEK_CATALOG.lifecycle（狀態表）。

硬（2026-11-28）：**廢** `ops/TOPIC_CANDIDATES.md`；每題題＝庫內一筆 `items[slug]`，
態值見 `lifecycle`；列表＝口令 O25。

用法：
  python3 ops/template/WEEK/flash_topic_register.py \\
    --studio-title "戴蒙 Dimon｜倫敦與金權塔" \\
    --library-slug jamie-dimon \\
    --gate-check "門檻自檢｜①過｜②過｜③過｜④過｜⑥降權（…）" \\
    --vs-public "近窗無戴蒙 public｜可過"
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
sys.path.insert(0, str(PKG))

from flash_manifest import apply_topic_k01, load_catalog  # noqa: E402
from flash_part_archive import archive_part  # noqa: E402
from flash_product_scaffold import ensure_product_scaffold  # noqa: E402
from flash_run_readme import compose_readme_fields, write_run_readme  # noqa: E402

GOODS = OUT / "goods" / "flash"
PORTRAITS = OUT / "ops" / "assets" / "portraits"

_BEAT_ROMAN: dict[str, str] = {
    "倫敦": "london",
    "金權塔": "tower",
    "金權": "wealth",
    "董事席": "board-seat",
    "晶片": "chips",
    "套現": "sell-down",
    "實體廠": "ohio-factory",
    "搜尋": "search",
    "對話門": "dialogue",
    "身價": "valuation",
    "回購席": "tender",
}


def _resolve_library_slug(studio_title: str) -> str | None:
    head = studio_title.split("｜")[0]
    tokens = re.findall(r"[A-Za-z][A-Za-z-]*", head)
    en_hint = tokens[-1].lower() if tokens else ""
    if not PORTRAITS.is_dir():
        return None
    for d in sorted(PORTRAITS.iterdir()):
        if not d.is_dir():
            continue
        meta = d / "META.md"
        if not meta.is_file():
            continue
        body = meta.read_text(encoding="utf-8", errors="replace")
        if en_hint and (en_hint in d.name or en_hint in body.lower()):
            return d.name
        first = head.split()[0] if head else ""
        if first and first in body:
            return d.name
    return None


def _beats_slug(beats: str) -> str:
    if beats in _BEAT_ROMAN:
        return _BEAT_ROMAN[beats]
    parts: list[str] = []
    for seg in re.split(r"[與与／/]+", beats.strip()):
        seg = seg.strip()
        if seg in _BEAT_ROMAN:
            parts.append(_BEAT_ROMAN[seg])
    if parts:
        return "-".join(parts[:3])
    letters = re.sub(r"[^a-zA-Z0-9]+", "-", beats).strip("-").lower()
    return letters[:24] if letters else "topic"


def _propose_slug(studio_title: str, day: str, library_slug: str | None) -> str:
    parts = [p.strip() for p in studio_title.split("｜")]
    head = parts[0]
    beats = parts[1] if len(parts) > 1 else "topic"
    en = re.findall(r"[A-Za-z][a-z]*", head)
    person = (en[-1] if en else (library_slug or "celeb").split("-")[-1]).lower()
    tail = _beats_slug(beats)
    base = f"{day}_celeb-{person}-{tail}"
    cat = load_catalog()
    items = cat.get("items") if isinstance(cat.get("items"), dict) else {}
    if base not in items:
        return base
    for n in range(2, 9):
        cand = f"{base}-r{n}"
        if cand not in items:
            return cand
    return f"{base}-r9"


def _scaffold(
    run_slug: str,
    *,
    studio_title: str,
    library_slug: str | None,
    knife_summary: str = "",
    vs_public: str = "",
    source: str = "",
    redo_topic: bool = False,
) -> Path:
    run = GOODS / run_slug
    if redo_topic:
        archive_part(run_slug, "topic", note="redo K01")
    ensure_product_scaffold(
        run,
        run_slug,
        studio_title=studio_title,
        library_slug=library_slug,
        force_placeholders=False,
    )
    fields = compose_readme_fields(
        slug=run_slug,
        studio_title=studio_title,
        library_slug=library_slug,
        knife_summary=knife_summary,
        vs_public=vs_public,
        source=source,
    )
    write_run_readme(run, fields)
    topic = run / "topic" / "CURRENT.md"
    if not topic.is_file() or redo_topic:
        body = (
            f"# 快訊選題｜產品ID={run_slug}\n"
            f"大標：{studio_title}\n"
        )
        if knife_summary:
            body += f"\n刀摘要：{knife_summary}\n"
        if vs_public:
            body += f"vs public：{vs_public}\n"
        if source:
            body += f"\n來源：{source}\n"
        topic.parent.mkdir(parents=True, exist_ok=True)
        topic.write_text(body, encoding="utf-8")
    return run


def register_topic_product(
    *,
    studio_title: str,
    slug: str | None = None,
    day: str | None = None,
    library_slug: str | None = None,
    gate_check: str = "",
    vs_public: str = "",
    hooks: list[str] | None = None,
    risks: str = "",
    knife_summary: str = "",
    topic_brief: str = "",
    note: str = "",
) -> str:
    studio_title = studio_title.strip()
    if not studio_title:
        raise ValueError("studio_title 必填")
    if vs_public.strip():
        from topic_vs_public import validate_vs_public_text  # noqa: WPS433

        ok, msg = validate_vs_public_text(vs_public)
        if not ok:
            raise ValueError(msg)
    day = (day or datetime.now().strftime("%Y-%m-%d")).strip()
    lib = (library_slug or "").strip() or _resolve_library_slug(studio_title)
    run_slug = (slug or "").strip() or _propose_slug(studio_title, day, lib)
    from flash_manifest import episode_run_dir  # noqa: WPS433

    redo_topic = episode_run_dir(run_slug).is_dir()
    apply_topic_k01(
        run_slug,
        studio_title=studio_title,
        gate_check=gate_check,
        vs_public=vs_public,
        hooks=hooks,
        risks=risks,
        knife_summary=knife_summary,
        topic_brief=topic_brief,
        library_slug=lib,
        note=note,
    )
    _scaffold(
        run_slug,
        studio_title=studio_title,
        library_slug=lib,
        knife_summary=knife_summary,
        vs_public=vs_public,
        source=topic_brief,
        redo_topic=redo_topic,
    )
    return run_slug


def main() -> None:
    ap = argparse.ArgumentParser(description="K01→WEEK_CATALOG.lifecycle（廢 TOPIC_CANDIDATES）")
    ap.add_argument("--studio-title", required=True, help="名｜雙拍（無日期）")
    ap.add_argument("--slug", default="", help="可選；預設自動生成")
    ap.add_argument("--day", default="", help="YYYY-MM-DD（預設今日）")
    ap.add_argument("--library-slug", default="")
    ap.add_argument("--gate-check", default="")
    ap.add_argument("--vs-public", default="")
    ap.add_argument("--hook", action="append", default=[], dest="hooks")
    ap.add_argument("--risks", default="")
    ap.add_argument("--knife-summary", default="", help="刀摘要（一行，對齊選題表）")
    ap.add_argument("--brief", default="", dest="topic_brief", help="人物／來源／刀齡等多行")
    ap.add_argument("--note", default="")
    args = ap.parse_args()
    try:
        slug = register_topic_product(
            studio_title=args.studio_title,
            slug=args.slug or None,
            day=args.day or None,
            library_slug=args.library_slug or None,
            gate_check=args.gate_check,
            vs_public=args.vs_public,
            hooks=args.hooks or None,
            risks=args.risks,
            knife_summary=args.knife_summary,
            topic_brief=args.topic_brief,
            note=args.note,
        )
    except ValueError as e:
        print(f"FAIL: {e}", file=sys.stderr)
        sys.exit(2)
    print(f"OK topic_register: slug={slug}", flush=True)


if __name__ == "__main__":
    main()