#!/usr/bin/env python3
"""YouTube 上載史（含 deleted）｜**跨機共享正本**（G01 GitHub goods_text）。

硬｜2026-12-13：
- **機與機只共享本檔樹**｜`upload/upload_history.json`＋`upload/deleted/<video_id>.txt`＋`yt_upload_result*.txt`
- **`WEEK_CATALOG` 不當傳輸**｜各機本地索引；可選 `--apply-local-catalog` 只刷新本機 Maker
- 寫入共享：`mirror_upload_history_to_goods`／`write_upload_share_from_goods`（優先讀 goods 收據，庫僅輔助編譯）
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
GOODS_WEEK = OUT / "goods" / "week"

SCHEMA = "worldlens.upload_history/v1"
HISTORY_JSON = "upload/upload_history.json"
DELETED_DIR = "upload/deleted"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _rel_goods(path: str | None) -> str | None:
    if not path:
        return None
    s = str(path).strip().replace("\\", "/")
    if not s:
        return None
    low = s.casefold()
    idx = low.find("goods/week/")
    if idx >= 0:
        return s[idx:]
    return s


def _strip_history(entries: list[Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for row in entries:
        if not isinstance(row, dict):
            continue
        c = json.loads(json.dumps(row, ensure_ascii=False, default=str))
        for key in ("result_archive_uri",):
            if c.get(key):
                c[key] = _rel_goods(str(c[key]))
        rec = c.get("receipt")
        if isinstance(rec, dict):
            c["receipt"] = dict(rec)
        out.append(c)
    return out


def _parse_kv_file(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def _row_from_kv(kv: dict[str, str], *, default_status: str = "uploaded") -> dict[str, Any]:
    vid = str(kv.get("video_id") or "").strip()
    priv = str(kv.get("privacy") or default_status).strip()
    us = str(kv.get("upload_status") or default_status).strip()
    title = str(kv.get("title") or "").strip()
    row: dict[str, Any] = {
        "video_id": vid,
        "privacy": priv,
        "upload_status": us,
        "title": title or None,
        "watch_uri": kv.get("watch") or (f"https://youtu.be/{vid}" if vid else None),
        "studio_uri": kv.get("studio")
        or (f"https://studio.youtube.com/video/{vid}/edit" if vid else None),
        "channel_key": kv.get("channel_key") or None,
        "channel_id": kv.get("channel_id") or None,
        "product_code": kv.get("product_code") or None,
        "receipt": dict(kv),
    }
    if priv == "deleted" or us == "deleted":
        row["deleted_at"] = kv.get("deleted_at") or None
        row["reason"] = kv.get("delete_reason") or kv.get("reason") or None
    return row


def _payload_from_goods_files(run: Path, slug: str) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    """僅讀 goods/upload｜不依庫（跨機 pull 後用）。"""
    sys.path.insert(0, str(PKG))
    from preflight_upload import read_upload_result_kv  # noqa: WPS433

    by_vid: dict[str, dict[str, Any]] = {}
    deleted_dir = run / DELETED_DIR
    if deleted_dir.is_dir():
        for p in sorted(deleted_dir.glob("*.txt")):
            kv = _parse_kv_file(p)
            vid = str(kv.get("video_id") or p.stem).strip()
            if not vid:
                continue
            by_vid[vid] = _row_from_kv(kv, default_status="deleted")

    active_kv = read_upload_result_kv(run)
    yt: dict[str, Any] = {}
    ybc: dict[str, Any] = {}
    if active_kv.get("video_id"):
        vid = str(active_kv["video_id"]).strip()
        row = _row_from_kv(active_kv)
        by_vid[vid] = row
        yt = {
            "video_id": vid,
            "watch_uri": row.get("watch_uri"),
            "studio_uri": row.get("studio_uri"),
            "privacy": row.get("privacy"),
            "upload_status": row.get("upload_status"),
            "title": row.get("title"),
            "studio_synced_at": active_kv.get("synced_at") or active_kv.get("mirror_at"),
        }
        ck = str(active_kv.get("channel_key") or "").strip()
        if ck:
            ybc[ck] = {
                "channel_key": ck,
                "channel_id": active_kv.get("channel_id"),
                "video_id": vid,
                "watch_uri": row.get("watch_uri"),
                "studio_uri": row.get("studio_uri"),
                "privacy": row.get("privacy"),
                "upload_status": row.get("upload_status"),
                "title": row.get("title"),
                "product_code": active_kv.get("product_code"),
            }

    existing = load_upload_history_goods(run)
    if isinstance(existing, dict):
        for row in existing.get("upload_history") or []:
            if not isinstance(row, dict):
                continue
            vid = str(row.get("video_id") or "").strip()
            if vid and vid not in by_vid:
                by_vid[vid] = row
        if not yt and isinstance(existing.get("youtube"), dict):
            yt = dict(existing["youtube"])
        if not ybc and isinstance(existing.get("youtube_by_channel"), dict):
            ybc = dict(existing["youtube_by_channel"])

    hist = sorted(by_vid.values(), key=lambda r: str(r.get("recorded_at") or r.get("deleted_at") or ""))
    return hist, yt, ybc


def write_upload_share_from_goods(slug: str, *, note: str = "goods_share") -> Path | None:
    """goods/upload 收據 → upload_history.json（跨機 push 用；不讀庫）。"""
    sys.path.insert(0, str(PKG))
    from flash_manifest import episode_run_dir  # noqa: WPS433
    from goods_write_archive import prepare_replace, write_text  # noqa: WPS433

    run = episode_run_dir(slug)
    if not run.is_dir():
        print(f"MISS write_upload_share_from_goods slug={slug}", flush=True)
        return None
    hist, yt, ybc = _payload_from_goods_files(run, slug)
    payload = {
        "schema": SCHEMA,
        "slug": slug,
        "updated_at": _now(),
        "note": note[:200],
        "share_source": "goods_only",
        "youtube": yt,
        "youtube_by_channel": ybc,
        "upload_history": _strip_history(hist),
    }
    dest = run / HISTORY_JSON
    arch = prepare_replace(dest, note=note)
    if arch:
        print(f"archive ← {arch}", flush=True)
    write_text(dest, json.dumps(payload, ensure_ascii=False, indent=2) + "\n", note=note)
    print(f"OK write_upload_share_from_goods -> goods/week/{slug}/{HISTORY_JSON}", flush=True)
    return dest


def _history_entry_body(row: dict[str, Any]) -> str:
    rec = row.get("receipt") if isinstance(row.get("receipt"), dict) else {}
    vid = str(row.get("video_id") or rec.get("video_id") or "").strip()
    lines = [
        f"video_id={vid}",
        f"privacy={row.get('privacy') or rec.get('privacy') or ''}",
        f"upload_status={row.get('upload_status') or rec.get('upload_status') or ''}",
        f"studio={row.get('studio_uri') or rec.get('studio') or ''}",
        f"watch={row.get('watch_uri') or rec.get('watch') or ''}",
        f"title={row.get('title') or rec.get('title') or ''}",
        f"uploaded_at={rec.get('uploaded_at') or row.get('recorded_at') or ''}",
        f"channel_key={row.get('channel_key') or ''}",
        f"channel_id={row.get('channel_id') or ''}",
        f"product_code={row.get('product_code') or ''}",
    ]
    if str(row.get("privacy") or rec.get("privacy") or "").strip() == "deleted":
        lines.append(f"deleted_at={row.get('deleted_at') or rec.get('deleted_at') or ''}")
        lines.append(
            f"delete_reason={row.get('reason') or rec.get('delete_reason') or ''}"
        )
    lines.append(f"mirror_at={_now()}")
    lines.append("source=upload_history_goods_mirror")
    return "\n".join(lines) + "\n"


def mirror_upload_history_to_goods(
    slug: str,
    *,
    item: dict[str, Any] | None = None,
    note: str = "mirror_upload_history",
) -> Path | None:
    """編譯共享檔 → goods/upload_history.json（push G01）；庫僅輔助，可 goods-only。"""
    sys.path.insert(0, str(PKG))
    from flash_manifest import episode_run_dir, get_item  # noqa: WPS433
    from goods_write_archive import prepare_replace, write_text  # noqa: WPS433

    it = item if item is not None else get_item(slug) or {}
    run = episode_run_dir(slug, it if isinstance(it, dict) else None)
    if not run.is_dir():
        print(f"MISS run dir slug={slug}", flush=True)
        return None

    hist = _strip_history(list((it or {}).get("upload_history") or []))
    yt = (it or {}).get("youtube") if isinstance((it or {}).get("youtube"), dict) else {}
    ybc = (
        (it or {}).get("youtube_by_channel")
        if isinstance((it or {}).get("youtube_by_channel"), dict)
        else {}
    )
    if not hist:
        hist, yt_g, ybc_g = _payload_from_goods_files(run, slug)
        if hist:
            if not yt:
                yt = yt_g
            if not ybc:
                ybc = ybc_g
    payload = {
        "schema": SCHEMA,
        "slug": slug,
        "updated_at": _now(),
        "note": note[:200],
        "youtube": dict(yt),
        "youtube_by_channel": dict(ybc),
        "upload_history": hist,
    }
    dest = run / HISTORY_JSON
    arch = prepare_replace(dest, note=note)
    if arch:
        print(f"archive ← {arch}", flush=True)
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    write_text(dest, text, note=note)

    deleted_dir = run / DELETED_DIR
    deleted_dir.mkdir(parents=True, exist_ok=True)
    for row in hist:
        if not isinstance(row, dict):
            continue
        priv = str(row.get("privacy") or "").strip()
        us = str(row.get("upload_status") or "").strip()
        if priv != "deleted" and us != "deleted":
            continue
        vid = str(row.get("video_id") or "").strip()
        if not vid:
            continue
        dpath = deleted_dir / f"{vid}.txt"
        body = _history_entry_body(row)
        arch_d = prepare_replace(dpath, note=f"deleted {vid}")
        if arch_d:
            print(f"archive ← {arch_d}", flush=True)
        write_text(dpath, body, note=f"deleted {vid}")

    rel = f"goods/week/{slug}/{HISTORY_JSON}"
    print(f"OK mirror_upload_history_to_goods -> {rel} n={len(hist)}", flush=True)
    return dest


def load_upload_history_goods(run: Path) -> dict[str, Any] | None:
    p = run / HISTORY_JSON
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8", errors="replace"))
    except (json.JSONDecodeError, OSError):
        return None
    if not isinstance(data, dict):
        return None
    if str(data.get("schema") or "") != SCHEMA:
        return None
    return data


def apply_upload_history_from_goods(
    slug: str,
    run: Path,
    item: dict[str, Any],
) -> dict[str, Any]:
    """goods upload_history.json → item（僅上載欄；有檔才蓋）。"""
    data = load_upload_history_goods(run)
    if not data:
        return item
    item = dict(item)
    hist = data.get("upload_history")
    if isinstance(hist, list) and hist:
        item["upload_history"] = hist
    yt = data.get("youtube")
    if isinstance(yt, dict) and yt.get("video_id"):
        item["youtube"] = {**(item.get("youtube") or {}), **yt}
    ybc = data.get("youtube_by_channel")
    if isinstance(ybc, dict) and ybc:
        item["youtube_by_channel"] = ybc
    return item


def apply_goods_upload_history_to_catalog(slug: str) -> dict[str, Any]:
    """可選：本機 WEEK_CATALOG 跟上傳正本（**非**跨機傳輸）。"""
    sys.path.insert(0, str(PKG))
    from flash_manifest import episode_run_dir, get_item, upsert_item  # noqa: WPS433

    run = episode_run_dir(slug)
    if not run.is_dir():
        raise SystemExit(f"MISS run {slug}")
    item = apply_upload_history_from_goods(slug, run, get_item(slug))
    return upsert_item(slug, item, enqueue=False)


def refresh_local_catalog_all_upload_history() -> int:
    """G01 pull 後可選：各 slug 僅本機刷新上載欄。"""
    n = 0
    if not GOODS_WEEK.is_dir():
        return 0
    for p in sorted(GOODS_WEEK.iterdir()):
        if not p.is_dir():
            continue
        hist = p / HISTORY_JSON
        if not hist.is_file():
            continue
        try:
            apply_goods_upload_history_to_catalog(p.name)
            n += 1
        except SystemExit:
            continue
    print(f"OK refresh_local_catalog_all_upload_history n={n}", flush=True)
    return n


def main() -> int:
    ap = argparse.ArgumentParser(description="upload_history｜G01 跨機共享")
    ap.add_argument("--slug", default="")
    ap.add_argument(
        "--mirror-from-catalog",
        action="store_true",
        help="（可選）併用本機庫編譯 upload_history.json",
    )
    ap.add_argument(
        "--goods-only",
        action="store_true",
        help="只讀 goods/upload 收據寫 upload_history.json（跨機 push 推薦）",
    )
    ap.add_argument(
        "--apply-local-catalog",
        action="store_true",
        help="可選｜本機 WEEK_CATALOG 跟上傳欄（非跨機）",
    )
    ap.add_argument(
        "--refresh-local-catalog-all",
        action="store_true",
        help="可選｜全部有 upload_history.json 的 slug 刷新本機庫",
    )
    args = ap.parse_args()
    if args.refresh_local_catalog_all:
        refresh_local_catalog_all_upload_history()
        return 0
    slug = (args.slug or "").strip()
    if not slug:
        ap.error("需要 --slug（或 --refresh-local-catalog-all）")
    if args.apply_local_catalog:
        apply_goods_upload_history_to_catalog(slug)
        print(f"OK apply_local_catalog slug={slug}", flush=True)
        return 0
    if args.goods_only:
        write_upload_share_from_goods(slug)
        return 0
    mirror_upload_history_to_goods(slug, note="cli_mirror_from_catalog")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())