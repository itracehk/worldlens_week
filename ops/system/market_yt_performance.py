#!/usr/bin/env python3
"""市場研究｜YouTube 成效專庫（硬｜與產線分離）。

正本：`runs/MARKET_YT_PERFORMANCE.json`
畫面：`reports/MARKET_YT_PERFORMANCE.html`（市場／研究用）
衍生：`runs/PUBLIC_VIEWS_BY_PERSON.md`（按人加總）

產線庫（FLASH_CATALOG）只保留工序／上架狀態；**不**再寫 `youtube.stats`（預設
`WORLDLENS_MARKET_STATS_SEPARATE=1`）。

用法：
  python3 ops/system/market_yt_performance.py           # 同步 API → 專庫＋HTML
  python3 ops/system/market_yt_performance.py --dry-run
  python3 ops/system/market_yt_performance.py --html-only  # 只重畫面（讀現庫）
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from _paths import OUT  # noqa: E402
from reports_layout import REPORTS, rel  # noqa: E402

MARKET_DB = OUT / "runs" / "MARKET_YT_PERFORMANCE.json"
MARKET_HTML = REPORTS / "MARKET_YT_PERFORMANCE.html"
MARKET_HTML_REL = rel("MARKET_YT_PERFORMANCE.html")
WEEK_PKG = OUT / "ops" / "template" / "WEEK"
WEEK_DB = WEEK_PKG / "WEEK_CATALOG.json"
FLASH_DB = WEEK_DB  # week OUT：產線正本＝WEEK_CATALOG
FLASH_PKG = WEEK_PKG
WEEK_MIN_DURATION_SEC = 180  # 匯報長片｜禁混入快訊 Shorts（<180s）
_ISO_DUR = re.compile(
    r"^PT(?:(?P<h>\d+)H)?(?:(?P<m>\d+)M)?(?:(?P<s>\d+(?:\.\d+)?)S)?$"
)


def _is_week_out_market() -> bool:
    return WEEK_DB.is_file()


def _parse_yt_duration_seconds(iso: str | None) -> int | None:
    raw = (iso or "").strip().upper()
    if not raw.startswith("PT"):
        return None
    m = _ISO_DUR.match(raw)
    if not m:
        return None
    h = int(m.group("h") or 0)
    mi = int(m.group("m") or 0)
    s = float(m.group("s") or 0)
    total = int(h * 3600 + mi * 60 + round(s))
    return total if total > 0 else None


def _load_week_items() -> dict[str, Any]:
    if not WEEK_DB.is_file():
        return {}
    try:
        data = json.loads(WEEK_DB.read_text(encoding="utf-8"))
        items = data.get("items")
        return items if isinstance(items, dict) else {}
    except Exception:
        return {}


def _item_is_week_longform(it: dict[str, Any]) -> bool:
    """匯報長片部件（庫標記）｜非僅 YT 同步快訊空殼。"""
    deliver = it.get("deliver") if isinstance(it.get("deliver"), dict) else {}
    td = str(deliver.get("title_desc_uri") or "")
    if "week_yt_title_desc" in td:
        return True
    vuri = str(deliver.get("video_uri") or deliver.get("vertical_uri") or "")
    if "/goods/week/" in vuri and "shot_pieces" in vuri:
        return True
    if str(it.get("product_code") or "").strip() == "快訊":
        return False
    return False


def _slug_week_longform(slug: str, items: dict[str, Any]) -> bool:
    it = items.get(slug)
    return isinstance(it, dict) and _item_is_week_longform(it)


def _refs_week_longform(refs: list[dict[str, str]], items: dict[str, Any]) -> bool:
    return any(_slug_week_longform(str(r.get("slug") or ""), items) for r in refs)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_market_db() -> dict[str, Any]:
    if not MARKET_DB.is_file():
        return {
            "schema": "worldlens.market_yt_performance/v1",
            "purpose": "市場研究專庫",
            "updated_at": None,
            "sync": {},
            "channel_snapshot": {},
            "rollup": {},
            "videos": {},
        }
    data = json.loads(MARKET_DB.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def save_market_db(data: dict[str, Any]) -> None:
    MARKET_DB.parent.mkdir(parents=True, exist_ok=True)
    data["updated_at"] = _now()
    MARKET_DB.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def performance_longform_video_ids() -> frozenset[str]:
    """市場成效專庫內 video_id（week OUT 已濾 Shorts）。"""
    videos = load_market_db().get("videos")
    if not isinstance(videos, dict):
        return frozenset()
    return frozenset(str(k).strip() for k in videos if str(k).strip())


def _int_stat(raw: Any) -> int | None:
    if raw is None or raw == "":
        return None
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


def _index_production_videos() -> dict[str, list[dict[str, str]]]:
    """只讀產線庫｜video_id → [{product, slug}]（市場庫的交叉引用，不擁有工序）。"""
    mapping: dict[str, list[dict[str, str]]] = {}

    def _add(product: str, slug: str, yt: dict[str, Any]) -> None:
        vid = str(yt.get("video_id") or "").strip()
        if not vid or vid == "—":
            return
        mapping.setdefault(vid, []).append({"product": product, "slug": slug})

    items = _load_week_items()
    for slug, it in items.items():
        if not isinstance(it, dict):
            continue
        yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
        _add("week", str(slug), yt)
        for h in it.get("upload_history") or []:
            if not isinstance(h, dict):
                continue
            hid = str(h.get("video_id") or "").strip()
            if not hid or hid == "—":
                continue
            mapping.setdefault(hid, []).append(
                {"product": "week", "slug": str(slug)}
            )

    return mapping


def _channel_snapshot_from_flash() -> dict[str, Any]:
    if not WEEK_DB.is_file():
        return {}
    try:
        flash = json.loads(WEEK_DB.read_text(encoding="utf-8"))
    except Exception:
        return {}
    ch = flash.get("channel") if isinstance(flash.get("channel"), dict) else {}
    live = ch.get("youtube_live") if isinstance(ch.get("youtube_live"), dict) else {}
    inner = live.get("channel") if isinstance(live.get("channel"), dict) else {}
    out = {
        "synced_at": live.get("synced_at"),
        "subscriber_count": inner.get("subscriber_count"),
        "view_count": inner.get("view_count"),
        "video_count": inner.get("video_count"),
    }
    return {k: v for k, v in out.items() if v is not None}


def sync_market_performance(
    *, dry_run: bool = False, include_shorts: bool = False
) -> dict[str, Any]:
    """Data API 拉統計 → 只寫市場專庫。"""
    stats: dict[str, Any] = {
        "ok": False,
        "queried": 0,
        "written": 0,
        "dry_run": dry_run,
    }
    week_out = _is_week_out_market() and not include_shorts
    catalog_items = _load_week_items()
    mapping = _index_production_videos()
    if not mapping:
        hint = "匯報長片（week_yt_title_desc／>180s）" if week_out else "產線庫"
        print(f"[market] 無 video_id 可索引（{hint}）", flush=True)
        stats["ok"] = True
        return stats

    if str(FLASH_PKG) not in sys.path:
        sys.path.insert(0, str(FLASH_PKG))
    from flash_online_refresh import _yt_service  # noqa: WPS433

    yt = _yt_service()
    if yt is None:
        print("[market] skip：無法建立 YouTube 服務（缺 token／client）", flush=True)
        stats["error"] = "no_yt_service"
        return stats

    ids = list(mapping.keys())
    live: dict[str, dict[str, Any]] = {}
    for i in range(0, len(ids), 50):
        chunk = ids[i : i + 50]
        try:
            resp = (
                yt.videos()
                .list(
                    part="snippet,status,statistics,contentDetails",
                    id=",".join(chunk),
                )
                .execute()
            )
        except Exception as e:  # noqa: BLE001
            print(f"[market] API 失敗：{type(e).__name__}: {e}", flush=True)
            stats["error"] = str(e)
            return stats
        for it in resp.get("items") or []:
            vid = str(it.get("id") or "").strip()
            if not vid:
                continue
            priv = ((it.get("status") or {}).get("privacyStatus") or "").strip()
            snip = it.get("snippet") or {}
            title = (snip.get("title") or "").strip()
            published_at = (snip.get("publishedAt") or "").strip() or None
            st = it.get("statistics") or {}
            cd = it.get("contentDetails") or {}
            dur_sec = _parse_yt_duration_seconds(str(cd.get("duration") or ""))
            live[vid] = {
                "title": title,
                "privacy": priv or None,
                "published_at": published_at,
                "duration_sec": dur_sec,
                "stats": {
                    "view_count": _int_stat(st.get("viewCount")),
                    "like_count": _int_stat(st.get("likeCount")),
                    "comment_count": _int_stat(st.get("commentCount")),
                    "source": "data_api",
                },
            }
        stats["queried"] += len(chunk)

    synced_at = _now()
    videos: dict[str, Any] = {}
    total_views = 0
    public_n = 0
    skipped_shorts = 0
    for vid, refs in mapping.items():
        info = live.get(vid)
        if not info:
            continue
        dur_sec = info.get("duration_sec")
        if week_out:
            if dur_sec is not None and dur_sec <= WEEK_MIN_DURATION_SEC:
                skipped_shorts += 1
                continue
            if dur_sec is None and not _refs_week_longform(refs, catalog_items):
                skipped_shorts += 1
                continue
        st = info.get("stats") or {}
        vc = int(st.get("view_count") or 0)
        total_views += vc
        if str(info.get("privacy") or "").lower() == "public":
            public_n += 1
        videos[vid] = {
            "video_id": vid,
            "title": info.get("title") or "",
            "privacy": info.get("privacy"),
            "published_at": info.get("published_at"),
            "duration_sec": dur_sec,
            "watch_uri": f"https://youtu.be/{vid}",
            "studio_uri": f"https://studio.youtube.com/video/{vid}/analytics",
            "stats": st,
            "stats_synced_at": synced_at,
            "refs": refs,
        }
        stats["written"] += 1

    payload = load_market_db()
    payload["schema"] = "worldlens.market_yt_performance/v1"
    if week_out:
        payload["purpose"] = (
            "市場研究專庫｜匯報長片（>180s）｜week OUT 禁列入快訊 Shorts｜"
            "refs→WEEK_CATALOG slug"
        )
    else:
        payload["purpose"] = (
            "市場研究專庫｜YouTube 逐片成效｜禁混產線工序｜"
            "refs 只指向產線 slug"
        )
    payload["audience"] = "市場研究｜PM｜對外可讀 reports 鏡像"
    payload["sync"] = {
        **(payload.get("sync") if isinstance(payload.get("sync"), dict) else {}),
        "last_run": synced_at,
        "api": "videos.list(statistics)",
    }
    payload["channel_snapshot"] = _channel_snapshot_from_flash()
    payload["rollup"] = {
        "video_n": len(videos),
        "public_n": public_n,
        "total_views": total_views,
        "stats_synced_at": synced_at,
        **(
            {
                "week_min_duration_sec": WEEK_MIN_DURATION_SEC,
                "shorts_skipped": skipped_shorts,
            }
            if week_out
            else {}
        ),
    }
    payload["videos"] = videos

    if not dry_run:
        save_market_db(payload)
        write_market_html(payload)
    stats["ok"] = True
    stats["rollup"] = payload["rollup"]
    extra = f" shorts_skipped={skipped_shorts}" if week_out else ""
    print(
        f"[market] videos={len(videos)} public={public_n} views={total_views}{extra} "
        f"dry_run={int(dry_run)}",
        flush=True,
    )
    return stats


def iter_public_video_rows(db: dict[str, Any]) -> list[dict[str, Any]]:
    """市場研究用列（public only）。"""
    videos = db.get("videos") if isinstance(db.get("videos"), dict) else {}
    rows: list[dict[str, Any]] = []
    for vid, row in videos.items():
        if not isinstance(row, dict):
            continue
        if str(row.get("privacy") or "").lower() != "public":
            continue
        refs = row.get("refs") if isinstance(row.get("refs"), list) else []
        slug = ""
        product = "flash"
        if refs and isinstance(refs[0], dict):
            slug = str(refs[0].get("slug") or "")
            product = str(refs[0].get("product") or "flash")
        st = row.get("stats") if isinstance(row.get("stats"), dict) else {}
        try:
            views = int(st.get("view_count") or 0)
        except (TypeError, ValueError):
            views = 0
        rows.append(
            {
                "video_id": vid,
                "title": str(row.get("title") or ""),
                "views": views,
                "likes": st.get("like_count"),
                "comments": st.get("comment_count"),
                "published_at": row.get("published_at"),
                "studio_uri": row.get("studio_uri"),
                "watch_uri": row.get("watch_uri"),
                "slug": slug,
                "product": product,
                "stats_synced_at": row.get("stats_synced_at"),
            }
        )
    return rows


def write_market_html(db: dict[str, Any] | None = None) -> Path:
    data = db if isinstance(db, dict) else load_market_db()
    rollup = data.get("rollup") if isinstance(data.get("rollup"), dict) else {}
    ch = data.get("channel_snapshot") if isinstance(data.get("channel_snapshot"), dict) else {}
    updated = str(data.get("updated_at") or rollup.get("stats_synced_at") or "—")
    rows = iter_public_video_rows(data)
    rows.sort(key=lambda r: (r["views"], r["video_id"]))
    rows_desc = sorted(rows, key=lambda r: (-r["views"], r["video_id"]))

    def _esc(s: Any) -> str:
        return html.escape(str(s) if s is not None else "")

    trs: list[str] = []
    for i, r in enumerate(rows_desc, start=1):
        title = _esc(r["title"])
        stu = _esc(r.get("studio_uri") or "")
        watch = _esc(r.get("watch_uri") or "")
        vid = _esc(r.get("video_id") or "")
        trs.append(
            "<tr>"
            f"<td class='n'>{i}</td>"
            f"<td class='v'><b>{r['views']}</b></td>"
            f"<td class='t'><a class='vt' href='{watch}' target='_blank' rel='noopener'>{title}</a>"
            f'<span class="vid-meta">'
            f'<a class="stu" href="{stu}" target="_blank" rel="noopener">洞察</a>'
            f' · <span class="mono" title="{vid}">{vid[:11]}…</span></span></td>'
            f"<td class='m'>{_esc(r.get('likes', '—'))}／{_esc(r.get('comments', '—'))}</td>"
            f"<td class='d'>{_esc((r.get('published_at') or '')[:10])}</td>"
            "</tr>"
        )

    sub = ch.get("subscriber_count", "—")
    ch_views = ch.get("view_count", "—")
    skipped = rollup.get("shorts_skipped")
    scope_note = ""
    if rollup.get("week_min_duration_sec"):
        scope_note = (
            f"<br/>口徑：匯報長片（YouTube &gt;{rollup.get('week_min_duration_sec')}s"
            f"｜或庫內 week_yt_title_desc）｜略過 Shorts"
            f"{(' ×' + str(skipped)) if skipped is not None else ''}。"
        )
    body = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>市場研究｜YouTube 成效</title>
<style>
body{{font-family:system-ui,-apple-system,sans-serif;margin:16px;max-width:960px;color:#142;line-height:1.45}}
h1{{font-size:1.35rem;margin:0 0 8px}}
.meta{{color:#5a6672;font-size:14px;margin:0 0 14px}}
.kpi{{display:flex;flex-wrap:wrap;gap:10px 18px;margin:0 0 16px;font-size:15px}}
.kpi b{{font-size:1.1rem}}
.note{{font-size:13px;color:#3a4654;background:#f4f7fa;border:1px solid #dde4ec;border-radius:8px;padding:10px 12px;margin:0 0 14px}}
table{{width:100%;border-collapse:collapse;font-size:14px}}
th,td{{border-bottom:1px solid #e6ecf2;padding:8px 6px;text-align:left;vertical-align:top}}
th{{font-size:12px;color:#5a6672;font-weight:700}}
td.n{{width:2.5em;color:#5a6672}}
td.v{{width:4.5em;white-space:nowrap}}
td.m{{width:5em;white-space:nowrap;color:#5a6672}}
td.d{{width:6.5em;white-space:nowrap;color:#5a6672}}
td.t .vt{{font-weight:600;color:#143}}
td.t .vid-meta{{display:block;font-size:11px;color:#5a6672;margin-top:4px}}
td.t .mono{{font-family:ui-monospace,Menlo,monospace}}
a.stu{{color:#1a5fb4}}
</style>
</head>
<body>
<h1>市場研究｜YouTube 逐片成效</h1>
<p class="meta">專庫 <code>runs/MARKET_YT_PERFORMANCE.json</code>｜更新 {_esc(updated)}｜
<a href="MARKET_YT_PERFORMANCE.html">本頁</a>｜產線報表見 OPS／week Maker（無成效欄）</p>
<div class="kpi">
<span>public <b>{rollup.get('public_n', len(rows))}</b></span>
<span>總 views <b>{rollup.get('total_views', sum(r['views'] for r in rows))}</b></span>
<span>訂閱 <b>{_esc(sub)}</b></span>
<span>頻道累計觀看 <b>{_esc(ch_views)}</b></span>
</div>
<p class="note">用途：市場研究排名、刪弱留強、題材對照。數據來自 YouTube Data API（非完整 Studio 洞察）。{scope_note}
刷新：口令「同步線上數據」或 <code>python3 ops/system/market_yt_performance.py</code>。
頻道洞察（受眾／流量／搜尋詞）：<a href="MARKET_YT_INSIGHTS.html">MARKET_YT_INSIGHTS</a>。
快訊 Shorts 成效：在 <code>worldlens_flash</code> 市場報表。按人加總：<code>runs/PUBLIC_VIEWS_BY_PERSON.md</code>。</p>
<table>
<thead><tr>
<th>#</th><th>觀看</th><th>標題</th><th>讚／留言</th><th>上架日</th>
</tr></thead>
<tbody>
{"".join(trs) if trs else "<tr><td colspan='5' class='meta'>尚無 public 成效（先同步）</td></tr>"}
</tbody>
</table>
"""
    try:
        from reports_http_pages import reports_http_page_tail  # noqa: WPS433

        body += reports_http_page_tail()
    except Exception:  # noqa: BLE001
        pass
    body += "\n</body>\n</html>\n"
    REPORTS.mkdir(parents=True, exist_ok=True)
    MARKET_HTML.write_text(body, encoding="utf-8")
    return MARKET_HTML


def main() -> int:
    ap = argparse.ArgumentParser(description="市場研究 YouTube 成效專庫")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--html-only", action="store_true", help="只重生 HTML（讀現庫）")
    ap.add_argument(
        "--include-shorts",
        action="store_true",
        help="week OUT 也列入 ≤180s（預設只匯報長片）",
    )
    args = ap.parse_args()
    if args.html_only:
        write_market_html()
        print(f"OK {MARKET_HTML_REL}", flush=True)
        return 0
    sync_market_performance(
        dry_run=bool(args.dry_run),
        include_shorts=bool(args.include_shorts),
    )
    if not args.dry_run:
        try:
            from public_views_by_person_print import main as pv_main  # noqa: WPS433

            pv_main()
        except Exception as e:  # noqa: BLE001
            print(f"[market] WARN public_views: {type(e).__name__}: {e}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())