#!/usr/bin/env python3
"""vs public 正本：僅已上載 public；廢/skipped/未上載禁入比刀欄。"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
sys.path.insert(0, str(PKG))

from flash_manifest import effective_youtube, get_item, load_catalog, patch_item  # noqa: E402

_SLUG_IN_TEXT = re.compile(r"20\d{2}-\d{2}-\d{2}_celeb-[a-z0-9-]+")
_NON_PUBLIC_STAGES = frozenset({"skipped", "failed", "blocked", "draft", "queued"})


def item_counts_as_public(item: dict[str, Any]) -> bool:
    stage = str(item.get("stage") or "").lower()
    if stage in _NON_PUBLIC_STAGES:
        return False
    eff = effective_youtube(item)
    priv = str(eff.get("privacy") or "").lower()
    vid = str(eff.get("video_id") or "").strip()
    return priv == "public" and bool(vid)


def item_library_slug(item: dict[str, Any]) -> str:
    por = item.get("portrait") if isinstance(item.get("portrait"), dict) else {}
    return str(por.get("library_slug") or "").strip()


def slugs_mentioned(text: str) -> list[str]:
    return list(dict.fromkeys(_SLUG_IN_TEXT.findall(text or "")))


def validate_vs_public_text(text: str) -> tuple[bool, str]:
    text = (text or "").strip()
    if not text:
        return True, "未填 vs_public"
    bad: list[str] = []
    for s in slugs_mentioned(text):
        it = get_item(s) or {}
        if not it:
            continue
        if not item_counts_as_public(it):
            st = it.get("stage") or "—"
            bad.append(f"{s}({st})")
    if bad:
        return (
            False,
            "vs public 引用非 YouTube public：" + "、".join(bad) + "｜廢/skipped/未上載禁入欄",
        )
    return True, "vs_public slug OK"


def _parse_ts(raw: str | None) -> datetime | None:
    if not raw or not str(raw).strip():
        return None
    s = str(raw).strip().replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        return None


def recent_public_refs(
    library_slug: str,
    *,
    window_hours: int = 72,
    exclude_slug: str | None = None,
) -> list[dict[str, Any]]:
    lib = (library_slug or "").strip()
    if not lib:
        return []
    cat = load_catalog()
    items = cat.get("items") if isinstance(cat.get("items"), dict) else {}
    now = datetime.now(timezone.utc)
    cut = now - timedelta(hours=max(1, int(window_hours)))
    rows: list[tuple[datetime, dict[str, Any]]] = []
    for slug, it in items.items():
        if exclude_slug and slug == exclude_slug:
            continue
        if not isinstance(it, dict):
            continue
        if item_library_slug(it) != lib:
            continue
        if not item_counts_as_public(it):
            continue
        eff = effective_youtube(it)
        ts = _parse_ts(eff.get("published_at")) or _parse_ts(it.get("updated_at"))
        if ts and ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        if ts and ts < cut:
            continue
        title = str(eff.get("title") or it.get("title") or slug).strip()
        rows.append((ts or datetime.min.replace(tzinfo=timezone.utc), {"slug": slug, "title": title}))
    rows.sort(key=lambda x: x[0], reverse=True)
    return [r[1] for r in rows]


def format_vs_public_line(
    library_slug: str,
    *,
    verdict: str = "可過",
    note: str = "",
    exclude_slug: str | None = None,
    max_refs: int = 2,
    window_hours: int = 72,
) -> str:
    refs = recent_public_refs(
        library_slug, exclude_slug=exclude_slug, window_hours=window_hours
    )
    bits: list[str] = []
    for r in refs[: max(1, int(max_refs))]:
        short = r["title"].split("｜")[1] if "｜" in r["title"] else r["title"]
        if len(short) > 20:
            short = short[:20]
        bits.append(f"近作「{short}」{r['slug']}")
    if note.strip():
        bits.append(note.strip())
    bits.append(verdict)
    return "vs public：" + "｜".join(bits)


def repair_topic_vs_public(
    slug: str,
    *,
    verdict: str = "可過",
    note: str = "",
) -> str:
    item = get_item(slug) or {}
    lc = item.get("lifecycle") if isinstance(item.get("lifecycle"), dict) else {}
    pl = lc.get("topic_payload") if isinstance(lc.get("topic_payload"), dict) else {}
    lib = item_library_slug(item)
    if not lib:
        por = item.get("portrait") if isinstance(item.get("portrait"), dict) else {}
        lib = str(por.get("library_slug") or "").strip()
    line = format_vs_public_line(lib, verdict=verdict, note=note, exclude_slug=slug)
    pl = dict(pl)
    pl["vs_public"] = line
    risk_titles = []
    for r in recent_public_refs(lib, exclude_slug=slug)[:3]:
        t = r["title"]
        if "｜" in t:
            risk_titles.append(t.split("｜")[1][:16])
    if risk_titles:
        pl["risks"] = f"vs public：近作「{'」「'.join(risk_titles)}」｜{note or '新刀'}｜{verdict}"
    lc = dict(lc)
    lc["topic_payload"] = pl
    patch_item(slug, lifecycle=lc)
    return line


def main() -> int:
    ap = argparse.ArgumentParser(description="vs public 校驗／重修")
    ap.add_argument("--slug", default="", help="重修該候選 vs_public")
    ap.add_argument("--library-slug", default="", help="列出同人近 public")
    ap.add_argument("--validate", default="", help="校驗一段 vs public 文字")
    ap.add_argument("--note", default="新刀")
    ap.add_argument("--verdict", default="可過")
    args = ap.parse_args()
    if args.validate:
        ok, msg = validate_vs_public_text(args.validate)
        print(msg, flush=True)
        return 0 if ok else 1
    if args.library_slug:
        for r in recent_public_refs(args.library_slug):
            print(f"{r['slug']}\t{r['title']}", flush=True)
        return 0
    if args.slug:
        line = repair_topic_vs_public(args.slug, verdict=args.verdict, note=args.note)
        print(f"OK repair vs_public: {args.slug}\n{line}", flush=True)
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())