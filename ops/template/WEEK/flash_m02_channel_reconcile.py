#!/usr/bin/env python3
"""M02 頻道校正：依 YouTube oembed 對齊 WEEK_CATALOG＋UPLOAD_CATALOG 上載頻道。

用法：
  python3 ops/template/WEEK/flash_m02_channel_reconcile.py --slug <slug>
  python3 ops/template/WEEK/flash_m02_channel_reconcile.py --slug <slug> --dry-run
  python3 ops/template/WEEK/flash_m02_channel_reconcile.py --slug <slug> --channel dahang_kuaixun
  python3 ops/template/WEEK/flash_m02_channel_reconcile.py --scan-uploaded --dry-run
"""
from __future__ import annotations

import argparse
import json
import ssl
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
OPS = PKG.parents[1]
OUT = PKG.parents[2]
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OPS / "system"))

from channel_registry import (  # noqa: E402
    channel_key_for_ops_author,
    channel_ops_label,
    channel_ref_to_key,
    get_channel,
    stamp_item_channel_fields,
)
from flash_manifest import (  # noqa: E402
    effective_youtube,
    get_item,
    load_catalog,
    save_catalog,
    upsert_item,
)
from product_run_paths import run_dir  # noqa: E402


def _youtube_oembed_author(video_id: str) -> str:
    vid = (video_id or "").strip()
    if not vid:
        return ""
    url = (
        "https://www.youtube.com/oembed?url="
        + urllib.parse.quote(f"https://youtu.be/{vid}", safe="")
        + "&format=json"
    )
    try:
        try:
            import certifi

            ctx = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            ctx = ssl.create_default_context()
        with urllib.request.urlopen(url, timeout=8, context=ctx) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        return str(data.get("author_name") or "").strip()
    except Exception as ex:
        print(f"WARN oembed {vid}: {type(ex).__name__}: {ex}", flush=True)
        return ""


def _stored_channel_key(item: dict[str, Any], vid: str) -> str:
    ybc = item.get("youtube_by_channel")
    if isinstance(ybc, dict):
        for ck, ent in ybc.items():
            if isinstance(ent, dict) and str(ent.get("video_id") or "").strip() == vid:
                return str(ck).strip()
        for ck, ent in ybc.items():
            if isinstance(ent, dict) and str(ent.get("video_id") or "").strip():
                return str(ck).strip()
    for field in ("channel_key", "publish_channel_id"):
        v = str(item.get(field) or "").strip()
        if v:
            return v
    return ""


def _patch_upload_receipt(run: Path, wrong_ck: str, want_ck: str, vid: str, uc: str) -> None:
    deliver = run / "deliver"
    if not deliver.is_dir():
        return
    wrong = deliver / f"yt_upload_result.{wrong_ck}.txt"
    right = deliver / f"yt_upload_result.{want_ck}.txt"
    body = ""
    if wrong.is_file():
        body = wrong.read_text(encoding="utf-8", errors="replace")
        if wrong != right:
            wrong.unlink(missing_ok=True)
    elif right.is_file():
        body = right.read_text(encoding="utf-8", errors="replace")
    lines = [ln for ln in body.splitlines() if not ln.startswith("channel_key=")]
    lines.append(f"channel_key={want_ck}")
    if uc:
        lines = [ln for ln in lines if not ln.startswith("channel_id=")]
        lines.append(f"channel_id={uc}")
    if not any(ln.startswith("video_id=") for ln in lines):
        lines.insert(0, f"video_id={vid}")
    right.write_text("\n".join(lines) + "\n", encoding="utf-8")


def reconcile_slug(
    slug: str,
    *,
    want_key: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    slug = slug.strip()
    item = get_item(slug)
    if not item:
        raise SystemExit(f"未知 slug：{slug!r}")
    yt = effective_youtube(item)
    vid = str(yt.get("video_id") or "").strip()
    if not vid:
        raise SystemExit(f"未上載（無 video_id）：{slug}")
    have_key = _stored_channel_key(item, vid)
    author = _youtube_oembed_author(vid)
    if want_key:
        want_key = channel_ref_to_key(want_key)
    elif author:
        want_key = channel_key_for_ops_author(author)
        if not want_key:
            raise SystemExit(
                f"oembed 頻道 {author!r} 未對上 CHANNEL_CATALOG（請 --channel 指定鍵）"
            )
    else:
        raise SystemExit("oembed 失敗且未給 --channel")

    rec = get_channel(want_key)
    uc = str(rec.get("youtube_channel_id") or "").strip()
    slot = str(rec.get("slot") or "").strip()
    want_label = channel_ops_label(want_key)
    have_label = channel_ops_label(have_key) if have_key else ""

    report = {
        "slug": slug,
        "video_id": vid,
        "have_key": have_key,
        "have_label": have_label,
        "want_key": want_key,
        "want_label": want_label,
        "oembed_author": author,
        "dry_run": dry_run,
    }
    if have_key == want_key and str(item.get("channel_id") or "") == uc:
        report["status"] = "ok"
        return report

    if dry_run:
        report["status"] = "would_fix"
        return report

    ybc = item.get("youtube_by_channel")
    if not isinstance(ybc, dict):
        ybc = {}
    ent: dict[str, Any] | None = None
    if have_key and have_key in ybc and isinstance(ybc.get(have_key), dict):
        ent = dict(ybc.pop(have_key))
    if ent is None:
        for ck, raw in list(ybc.items()):
            if isinstance(raw, dict) and str(raw.get("video_id") or "").strip() == vid:
                ent = dict(ybc.pop(ck))
                break
    if ent is None:
        ent = dict(yt)
    ent["product_code"] = str(item.get("product_code") or "快訊").strip() or "快訊"
    ent["channel_key"] = want_key
    ent["channel_id"] = uc
    ybc[want_key] = ent
    item["youtube_by_channel"] = ybc
    item["channel_keys"] = [want_key]
    stamp_item_channel_fields(
        item,
        channel_key=want_key,
        youtube_channel_id=uc,
        secrets_slot=slot or None,
    )
    for h in item.get("upload_history") or []:
        if not isinstance(h, dict):
            continue
        if str(h.get("video_id") or "").strip() != vid:
            continue
        h["channel_key"] = want_key
        h["channel_id"] = uc
        recp = h.get("receipt") if isinstance(h.get("receipt"), dict) else {}
        recp["channel_key"] = want_key
        recp["channel_id"] = uc
        h["receipt"] = recp

    cat = load_catalog()
    cat.setdefault("items", {})[slug] = item
    save_catalog(cat)
    upsert_item(slug, item, enqueue=False)

    try:
        from upload_record import load_db, save_db, _slug_key, _enrich_channel_ent  # noqa: WPS433

        data = load_db()
        recs = data.setdefault("records", {})
        ep_key = _slug_key("flash", slug)
        ep = recs.get(ep_key)
        if not isinstance(ep, dict):
            ep = {
                "product_uid": "week",
                "product_label": "快訊",
                "slug": slug,
                "by_channel": {},
            }
        by = ep.get("by_channel")
        if not isinstance(by, dict):
            by = {}
        if have_key and have_key != want_key:
            by.pop(have_key, None)
        by[want_key] = _enrich_channel_ent(
            {
                "channel_key": want_key,
                "channel_id": uc,
                "video_id": vid,
                "privacy": yt.get("privacy"),
                "title": yt.get("title"),
                "source": "m02_channel_reconcile",
            },
            want_key,
        )
        ep["by_channel"] = by
        recs[ep_key] = ep
        save_db(data)
    except Exception as ex:
        print(f"WARN UPLOAD_CATALOG: {type(ex).__name__}: {ex}", flush=True)

    run = run_dir(slug)
    if have_key and have_key != want_key:
        _patch_upload_receipt(run, have_key, want_key, vid, uc)

    report["status"] = "fixed"
    return report


def _scan_slugs_with_video() -> list[str]:
    items = load_catalog().get("items") or {}
    out: list[str] = []
    for slug, it in items.items():
        if not isinstance(it, dict):
            continue
        if str(effective_youtube(it).get("video_id") or "").strip():
            out.append(str(slug))
    out.sort(reverse=True)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="M02 頻道校正（oembed→庫）")
    ap.add_argument("--slug", help="單集 slug")
    ap.add_argument("--channel", help="強制目標頻道鍵（略過 oembed 解析）")
    ap.add_argument("--scan-uploaded", action="store_true", help="掃全部已上載（逐集 oembed）")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-emit", action="store_true")
    args = ap.parse_args()

    slugs: list[str] = []
    if args.scan_uploaded:
        slugs = _scan_slugs_with_video()
    elif args.slug:
        slugs = [args.slug.strip()]
    else:
        ap.error("須 --slug 或 --scan-uploaded")

    fixed = 0
    skipped = 0
    for slug in slugs:
        try:
            rep = reconcile_slug(
                slug, want_key=args.channel, dry_run=bool(args.dry_run)
            )
        except SystemExit as e:
            print(f"SKIP {slug}: {e}", file=sys.stderr)
            continue
        st = rep.get("status")
        print(
            f"{st:10} {slug} vid={rep.get('video_id')} "
            f"{rep.get('have_label') or rep.get('have_key')!r} → "
            f"{rep.get('want_label') or rep.get('want_key')!r} "
            f"(oembed={rep.get('oembed_author')!r})",
            flush=True,
        )
        if st == "fixed":
            fixed += 1
            if not args.no_emit and not args.dry_run:
                from catalog_report_emit import emit as report_emit  # noqa: WPS433

                note = (
                    f"M02頻道校正 {rep.get('have_key')}→{rep.get('want_key')} "
                    f"vid={rep.get('video_id')}"
                )
                report_emit(
                    host="MBP",
                    action="channel_reconcile",
                    slug=slug,
                    note=note[:480],
                )
        elif st == "ok":
            skipped += 1

    print(f"done fixed={fixed} ok={skipped} total={len(slugs)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())