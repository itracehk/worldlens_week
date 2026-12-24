#!/usr/bin/env python3
"""上載紀錄庫（正本 runs/UPLOAD_CATALOG.json）。

產品鍵＝**product_uid**（flash｜week；改名不改 uid）。

用法：
  python3 ops/system/upload_record.py --has --product flash --slug <slug> --channel dahang_kuaixun
  python3 ops/system/upload_record.py --query --product flash --need A --have B
  python3 ops/system/upload_record.py --import-flash --dry-run
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from _paths import OPS, OUT  # noqa: E402
from channel_registry import (  # noqa: E402
    channel_meta_for_key,
    channel_ref_to_key,
    load_catalog,
    youtube_channel_page_url,
)
from product_registry import product_label, resolve_product_uid  # noqa: E402

UPLOAD_DB = OUT / "runs" / "UPLOAD_CATALOG.json"
FLASH_DB = OPS / "template" / "FLASH" / "WEEK_CATALOG.json"
SCHEMA = "worldlens.upload_catalog.v3.2"


def _enrich_channel_ent(ent: dict[str, Any], channel_key: str) -> dict[str, Any]:
    out = dict(ent)
    try:
        meta = channel_meta_for_key(channel_key)
    except SystemExit:
        meta = {}
    uc = str(out.get("channel_id") or meta.get("channel_id") or "").strip() or None
    if uc:
        out["channel_id"] = uc
    if meta.get("channel_label") and not out.get("channel_label"):
        out["channel_label"] = meta["channel_label"]
    url = out.get("channel_url") or youtube_channel_page_url(uc) or meta.get("channel_url")
    if url:
        out["channel_url"] = url
    ck = str(out.get("channel_key") or meta.get("channel_key") or channel_key)
    out["channel_key"] = ck
    return out


def _upload_host() -> dict[str, str]:
    from host_registry import host_identity  # noqa: WPS433

    return host_identity()


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _slug_key(product_uid: str, slug: str) -> str:
    p = re.sub(r"[^\w.-]+", "_", (product_uid or "").strip().lower())
    s = re.sub(r"[^\w.-]+", "_", (slug or "").strip())
    return f"{p}/{s}"


def _migrate_db(data: dict[str, Any]) -> dict[str, Any]:
    """v1/v2 中文 product_code → product_uid 鍵。"""
    recs = data.get("records")
    if not isinstance(recs, dict):
        return data
    new_recs: dict[str, Any] = {}
    for key, ep in recs.items():
        if not isinstance(ep, dict):
            continue
        slug = str(ep.get("slug") or "").strip()
        if not slug and "/" in key:
            slug = key.split("/", 1)[1]
        raw_p = (
            str(ep.get("product_uid") or "").strip()
            or str(ep.get("product_code") or "").strip()
            or (key.split("/", 1)[0] if "/" in key else "")
        )
        try:
            uid = resolve_product_uid(raw_p)
        except SystemExit:
            uid = re.sub(r"[^\w.-]+", "_", raw_p).lower() or "unknown"
        ep = dict(ep)
        ep["product_uid"] = uid
        ep["product_label"] = product_label(uid)
        ep.pop("product_code", None)
        ep["slug"] = slug
        new_recs[_slug_key(uid, slug)] = ep
    data["records"] = new_recs
    for ep in new_recs.values():
        by = ep.get("by_channel")
        if isinstance(by, dict):
            ep["by_channel"] = {
                ck: _enrich_channel_ent(ent, ck)
                for ck, ent in by.items()
                if isinstance(ent, dict)
            }
    data["schema"] = SCHEMA
    data["canon"] = (
        "鍵＝product_uid/slug｜欄＝host_id,host_nickname,host_mac,channel_id,channel_url,channel_label,video_id,uploaded_at"
    )
    return data


def load_db(*, migrate: bool = True) -> dict[str, Any]:
    if not UPLOAD_DB.is_file():
        return {
            "schema": SCHEMA,
            "updated_at": _now(),
            "purpose": "上載紀錄庫",
            "canon": (
                "鍵＝product_uid/slug｜欄＝host_id,host_nickname,host_mac,channel_id,channel_url,channel_label,video_id,uploaded_at"
            ),
            "records": {},
        }
    data = json.loads(UPLOAD_DB.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit("UPLOAD_CATALOG 須為 object")
    if not isinstance(data.get("records"), dict):
        data["records"] = {}
    if migrate and str(data.get("schema") or "") != SCHEMA:
        data = _migrate_db(data)
        save_db(data)
    return data


def save_db(data: dict[str, Any]) -> None:
    from production_survive import db_optional  # noqa: WPS433

    data = dict(data)
    data["schema"] = SCHEMA
    data["updated_at"] = _now()
    try:
        UPLOAD_DB.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        tmp = UPLOAD_DB.with_suffix(".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(UPLOAD_DB)
    except OSError as ex:
        if db_optional():
            print(f"WARN save_db UPLOAD_CATALOG: {type(ex).__name__}: {ex}", file=sys.stderr, flush=True)
            return
        raise


def get_episode(product_ref: str, slug: str) -> dict[str, Any]:
    uid = resolve_product_uid(product_ref)
    data = load_db()
    key = _slug_key(uid, slug)
    raw = data.get("records", {}).get(key)
    if isinstance(raw, dict):
        return raw
    return {
        "product_uid": uid,
        "product_label": product_label(uid),
        "slug": slug,
        "by_channel": {},
    }


def channel_has_upload(
    product_ref: str,
    slug: str,
    channel_ref: str,
) -> bool:
    cat = load_catalog()
    ck = channel_ref_to_key(channel_ref, data=cat)
    ep = get_episode(product_ref, slug)
    by = ep.get("by_channel")
    if not isinstance(by, dict):
        return False
    ent = by.get(ck)
    return isinstance(ent, dict) and bool(str(ent.get("video_id") or "").strip())


def record_channel_upload(
    *,
    product_ref: str,
    slug: str,
    channel_key: str,
    channel_id: str | None,
    video_id: str,
    privacy: str | None = None,
    title: str | None = None,
    uploaded_at: str | None = None,
) -> None:
    uid = resolve_product_uid(product_ref)
    cat = load_catalog()
    ck = channel_ref_to_key(channel_key, data=cat)
    data = load_db()
    key = _slug_key(uid, slug)
    recs = data.setdefault("records", {})
    ep = recs.get(key)
    if not isinstance(ep, dict):
        ep = {
            "product_uid": uid,
            "product_label": product_label(uid),
            "slug": slug,
            "by_channel": {},
        }
    by = ep.get("by_channel")
    if not isinstance(by, dict):
        by = {}
    when = (uploaded_at or "").strip() or _now()
    host = _upload_host()
    ent: dict[str, Any] = {
            "channel_key": ck,
            "channel_id": channel_id,
            "video_id": video_id,
            "host_id": host["host_id"],
            "host_nickname": host["host_nickname"],
            "uploaded_at": when,
            "privacy": privacy,
            "title": title,
            "recorded_at": _now(),
        }
    if host.get("host_mac"):
        ent["host_mac"] = host["host_mac"]
    by[ck] = _enrich_channel_ent(ent, ck)
    ep["by_channel"] = by
    ep["updated_at"] = _now()
    recs[key] = ep
    save_db(data)


def query_slugs(
    *,
    product_ref: str,
    need_channel: str,
    have_channel: str | None = None,
) -> list[str]:
    uid = resolve_product_uid(product_ref)
    cat = load_catalog()
    need_ck = channel_ref_to_key(need_channel, data=cat)
    have_ck = channel_ref_to_key(have_channel, data=cat) if have_channel else None
    data = load_db()
    out: list[str] = []
    for raw in (data.get("records") or {}).values():
        if not isinstance(raw, dict):
            continue
        if str(raw.get("product_uid") or "") != uid:
            continue
        slug = str(raw.get("slug") or "").strip()
        if not slug:
            continue
        by = raw.get("by_channel")
        if not isinstance(by, dict):
            continue
        if not isinstance(by.get(need_ck), dict) or not by[need_ck].get("video_id"):
            if have_ck:
                ent = by.get(have_ck)
                if not isinstance(ent, dict) or not ent.get("video_id"):
                    continue
            out.append(slug)
    out.sort()
    return out


def import_from_flash(*, dry_run: bool = False) -> int:
    if not FLASH_DB.is_file():
        print("無 WEEK_CATALOG", file=sys.stderr)
        return 1
    flash = json.loads(FLASH_DB.read_text(encoding="utf-8"))
    items = flash.get("items")
    if not isinstance(items, dict):
        return 0
    data = load_db()
    recs = data.setdefault("records", {})
    n = 0
    for slug, item in items.items():
        if not isinstance(item, dict):
            continue
        pcode = str(item.get("product_code") or "flash").strip() or "flash"
        uid = resolve_product_uid(pcode)
        key = _slug_key(uid, str(slug))
        by: dict[str, Any] = {}
        ybc = item.get("youtube_by_channel")
        if isinstance(ybc, dict):
            for ck, ent in ybc.items():
                if isinstance(ent, dict) and ent.get("video_id"):
                    ck_s = str(ck)
                    by[ck_s] = _enrich_channel_ent(
                        {
                            "channel_key": ck_s,
                            "channel_id": ent.get("channel_id"),
                            "video_id": ent.get("video_id"),
                            "privacy": ent.get("privacy"),
                            "title": ent.get("title"),
                            "uploaded_at": ent.get("studio_synced_at") or _now(),
                            "recorded_at": ent.get("studio_synced_at") or _now(),
                            "source": "import_flash",
                        },
                        ck_s,
                    )
        if not by:
            ck = str(item.get("channel_key") or item.get("publish_channel_id") or "").strip()
            yt = item.get("youtube") if isinstance(item.get("youtube"), dict) else {}
            vid = str(yt.get("video_id") or "").strip()
            if ck and vid:
                by[ck] = _enrich_channel_ent(
                    {
                        "channel_key": ck,
                        "channel_id": item.get("channel_id") or item.get("publish_youtube_channel_id"),
                        "video_id": vid,
                        "privacy": yt.get("privacy"),
                        "title": yt.get("title"),
                        "uploaded_at": yt.get("studio_synced_at") or _now(),
                        "recorded_at": yt.get("studio_synced_at") or _now(),
                        "source": "import_flash_primary",
                    },
                    ck,
                )
        if not by:
            continue
        ep = {
            "product_uid": uid,
            "product_label": product_label(uid),
            "slug": str(slug),
            "by_channel": by,
            "updated_at": _now(),
        }
        if dry_run:
            print(f"import {key} channels={list(by)}")
        else:
            recs[key] = ep
        n += 1
    if not dry_run and n:
        save_db(data)
    print(f"{'dry-run ' if dry_run else ''}import n={n}")
    return 0


def _cli() -> int:
    ap = argparse.ArgumentParser(description="上載紀錄庫（product_uid）")
    ap.add_argument("--has", action="store_true")
    ap.add_argument("--product", default="flash", help="product_uid（例 flash）或舊中文名")
    ap.add_argument("--slug", default="")
    ap.add_argument("--channel", default="")
    ap.add_argument("--query", action="store_true", help="列缺某頻道、可有另一頻道")
    ap.add_argument("--need", default="", help="缺此頻道（A|B|鍵）")
    ap.add_argument("--have", default="", help="須已有此頻道")
    ap.add_argument("--import-flash", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--get", action="store_true", help="列單集各頻道上載紀錄")
    args = ap.parse_args()
    if args.import_flash:
        return import_from_flash(dry_run=args.dry_run)
    if args.get:
        slug = args.slug.strip()
        if not slug:
            raise SystemExit("--get 需 --slug")
        ep = get_episode(args.product.strip(), slug)
        print(json.dumps(ep.get("by_channel") or {}, ensure_ascii=False, indent=2))
        return 0
    if args.query:
        slugs = query_slugs(
            product_ref=args.product.strip(),
            need_channel=args.need.strip(),
            have_channel=args.have.strip() or None,
        )
        uid = resolve_product_uid(args.product.strip())
        print(
            f"n={len(slugs)} product_uid={uid} need={args.need} have={args.have or '—'}"
        )
        for s in slugs:
            print(s)
        return 0
    if args.has:
        slug = args.slug.strip()
        ch = args.channel.strip()
        if not slug or not ch:
            raise SystemExit("--has 需 --slug --channel")
        ok = channel_has_upload(args.product.strip(), slug, ch)
        print("yes" if ok else "no")
        return 0 if ok else 1
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())