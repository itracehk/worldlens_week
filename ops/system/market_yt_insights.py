#!/usr/bin/env python3
"""市場研究｜YouTube Analytics 洞察專庫（Studio 成效洞察之 API 可及部分）。

正本：`runs/MARKET_YT_INSIGHTS.json`（與產線／MARKET_YT_PERFORMANCE 分離）
畫面：`reports/MARKET_YT_INSIGHTS.html`

涵蓋（近 28／90 日可選）：
  頻道：受眾地區／年齡／性別／裝置／流量來源／訂閱狀態、日觀看趨勢、收益試探
  逐片：views、觀看分鐘、平均時長、讚留言、訂閱增減（Analytics，非僅 Data API）

**無法**經公開 API 完整複製 Studio 者：部分留存曲線、部分 Shorts 獨占卡片、
即時實驗台 — 仍須開 Studio。

授權：`secrets/token_analytics.json`（yt-analytics.readonly + youtube.readonly）
  python3 ops/system/youtube_analytics.py --auth

用法：
  python3 ops/system/market_yt_insights.py
  python3 ops/system/market_yt_insights.py --window 90
  python3 ops/system/market_yt_insights.py --dry-run
"""
from __future__ import annotations

import argparse
import html
import json
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from _paths import OUT  # noqa: E402
from reports_layout import REPORTS, rel  # noqa: E402

INSIGHTS_DB = OUT / "runs" / "MARKET_YT_INSIGHTS.json"
INSIGHTS_HTML = REPORTS / "MARKET_YT_INSIGHTS.html"
INSIGHTS_HTML_REL = rel("MARKET_YT_INSIGHTS.html")
PERFORMANCE_DB = OUT / "runs" / "MARKET_YT_PERFORMANCE.json"
DEFAULT_WINDOWS = (28, 90)
WEEK_MIN_DURATION_SEC = 180


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_insights_db() -> dict[str, Any]:
    if not INSIGHTS_DB.is_file():
        return {
            "schema": "worldlens.market_yt_insights/v1",
            "purpose": "市場研究｜YouTube Analytics 洞察",
            "updated_at": None,
            "windows": {},
            "limitations": _limitations_blurb(),
        }
    data = json.loads(INSIGHTS_DB.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def save_insights_db(data: dict[str, Any]) -> None:
    INSIGHTS_DB.parent.mkdir(parents=True, exist_ok=True)
    data["updated_at"] = _now()
    data["limitations"] = _limitations_blurb()
    INSIGHTS_DB.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _limitations_blurb() -> str:
    return (
        "API≠Studio 全量：留存曲線、封面 A/B、部分 Shorts 專欄、版權主张等可能僅 Studio。"
        "本庫＝Analytics API reports.query 可拉取之維度。"
    )


def _ya_service():
    from channel_status_refresh import _ya_service as _ya  # noqa: WPS433

    return _ya()


def _date_window(days: int) -> tuple[str, str]:
    end = date.today()
    start = end - timedelta(days=max(1, int(days)))
    return start.isoformat(), end.isoformat()


def _fetch_daily_views(ya: Any, start_s: str, end_s: str) -> list[dict[str, Any]]:
    r = (
        ya.reports()
        .query(
            ids="channel==MINE",
            startDate=start_s,
            endDate=end_s,
            metrics="views,estimatedMinutesWatched",
            dimensions="day",
            sort="day",
            maxResults=366,
        )
        .execute()
    )
    out: list[dict[str, Any]] = []
    for row in r.get("rows") or []:
        if len(row) < 3:
            continue
        out.append(
            {
                "day": str(row[0]),
                "views": int(float(row[1] or 0)),
                "minutes_watched": round(float(row[2] or 0), 1),
            }
        )
    return out


def _fetch_videos_analytics(
    ya: Any, start_s: str, end_s: str, *, max_results: int = 200
) -> list[dict[str, Any]]:
    metrics = (
        "views,estimatedMinutesWatched,averageViewDuration,"
        "likes,comments,shares,subscribersGained,subscribersLost"
    )
    r = (
        ya.reports()
        .query(
            ids="channel==MINE",
            startDate=start_s,
            endDate=end_s,
            metrics=metrics,
            dimensions="video",
            sort="-views",
            maxResults=max(1, min(int(max_results), 200)),
        )
        .execute()
    )
    headers = [h.get("name") for h in (r.get("columnHeaders") or [])]
    rows_out: list[dict[str, Any]] = []
    for row in r.get("rows") or []:
        if len(row) < 2:
            continue
        vid = str(row[0] or "").strip()
        data = {headers[i]: row[i] for i in range(min(len(headers), len(row)))}
        rows_out.append(
            {
                "video_id": vid,
                "views": _num(data.get("views")),
                "minutes_watched": _num(data.get("estimatedMinutesWatched")),
                "avg_view_duration_sec": _num(data.get("averageViewDuration")),
                "likes": _num(data.get("likes")),
                "comments": _num(data.get("comments")),
                "shares": _num(data.get("shares")),
                "subscribers_gained": _num(data.get("subscribersGained")),
                "subscribers_lost": _num(data.get("subscribersLost")),
                "studio_uri": f"https://studio.youtube.com/video/{vid}/analytics/tab-overview/period-default",
            }
        )
    return rows_out


def _num(v: Any) -> int | float | None:
    if v is None or v == "":
        return None
    try:
        f = float(v)
        return int(f) if f == int(f) else round(f, 2)
    except (TypeError, ValueError):
        return None


def _performance_title_map() -> dict[str, dict[str, str]]:
    """video_id → {title, watch_uri}（市場成效庫；給人看標題）。"""
    out: dict[str, dict[str, str]] = {}
    if not PERFORMANCE_DB.is_file():
        return out
    try:
        data = json.loads(PERFORMANCE_DB.read_text(encoding="utf-8"))
    except Exception:
        return out
    videos = data.get("videos") if isinstance(data.get("videos"), dict) else {}
    for vid, row in videos.items():
        if not isinstance(row, dict):
            continue
        title = str(row.get("title") or "").strip()
        watch = str(row.get("watch_uri") or f"https://youtu.be/{vid}").strip()
        if title:
            out[str(vid)] = {"title": title, "watch_uri": watch}
    return out


def _enrich_videos_human(videos: list[dict[str, Any]]) -> None:
    titles = _performance_title_map()
    for row in videos:
        if not isinstance(row, dict):
            continue
        vid = str(row.get("video_id") or "").strip()
        meta = titles.get(vid) or {}
        row["title"] = meta.get("title") or row.get("title") or ""
        row["watch_uri"] = meta.get("watch_uri") or f"https://youtu.be/{vid}"
        if not row["title"]:
            row["title"] = f"（標題未同步｜先跑市場成效）"


def _fetch_search_terms_channel(ya: Any, start_s: str, end_s: str) -> list[dict[str, Any]]:
    """頻道層搜尋詞（無短片拆份）。"""
    try:
        r = (
            ya.reports()
            .query(
                ids="channel==MINE",
                startDate=start_s,
                endDate=end_s,
                metrics="views",
                dimensions="insightTrafficSourceDetail",
                filters="insightTrafficSourceType==YT_SEARCH",
                sort="-views",
                maxResults=25,
            )
            .execute()
        )
    except Exception:
        return []
    out: list[dict[str, Any]] = []
    for row in r.get("rows") or []:
        if len(row) < 2:
            continue
        term = str(row[0] or "").strip()
        if not term or term.lower() in {"not provided", "other"}:
            continue
        out.append({"term": term, "views": int(float(row[1] or 0))})
    return out


def _search_terms_one_video(
    ya: Any, start_s: str, end_s: str, video_id: str, *, max_results: int = 12
) -> list[dict[str, Any]]:
    try:
        r = (
            ya.reports()
            .query(
                ids="channel==MINE",
                startDate=start_s,
                endDate=end_s,
                metrics="views",
                dimensions="insightTrafficSourceDetail",
                filters=f"video=={video_id};insightTrafficSourceType==YT_SEARCH",
                sort="-views",
                maxResults=max(1, min(int(max_results), 25)),
            )
            .execute()
        )
    except Exception:
        return []
    rows: list[dict[str, Any]] = []
    for row in r.get("rows") or []:
        if len(row) < 2:
            continue
        term = str(row[0] or "").strip()
        if not term or term.lower() in {"not provided", "other"}:
            continue
        rows.append({"term": term, "views": int(float(row[1] or 0))})
    return rows


def _fetch_search_video_links(
    ya: Any,
    start_s: str,
    end_s: str,
    video_ids: list[str],
    *,
    top_videos: int = 28,
    per_video_terms: int = 10,
) -> dict[str, Any]:
    """搜尋流量：逐支熱門片拉詞再彙總（Analytics 禁 video×detail 雙維）。"""
    titles = _performance_title_map()
    ids = [str(v).strip() for v in video_ids if str(v).strip()][: max(1, int(top_videos))]
    if not ids:
        ch = _fetch_search_terms_channel(ya, start_s, end_s)
        return {
            "ok": True,
            "mode": "channel_only",
            "by_term": [{"term": t["term"], "views": t["views"], "videos": []} for t in ch],
            "by_video": {},
            "note": "無短片 id；僅頻道層搜尋詞",
        }
    by_term_raw: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_video: dict[str, list[dict[str, Any]]] = {}
    term_views: Counter[str] = Counter()
    errors = 0
    for vid in ids:
        terms = _search_terms_one_video(
            ya, start_s, end_s, vid, max_results=per_video_terms
        )
        if not terms:
            continue
        meta = titles.get(vid) or {}
        title = str(meta.get("title") or "").strip() or "（標題未同步）"
        watch = str(meta.get("watch_uri") or f"https://youtu.be/{vid}")
        by_video[vid] = terms
        for t in terms:
            term = str(t.get("term") or "")
            views = int(t.get("views") or 0)
            term_views[term] += views
            by_term_raw[term].append(
                {
                    "video_id": vid,
                    "title": title,
                    "watch_uri": watch,
                    "views": views,
                }
            )
    if not by_video and not by_term_raw:
        ch = _fetch_search_terms_channel(ya, start_s, end_s)
        return {
            "ok": True,
            "mode": "channel_only",
            "by_term": [{"term": t["term"], "views": t["views"], "videos": []} for t in ch],
            "by_video": {},
            "note": "逐片無列（樣本／隱私）；僅頻道層",
            "errors": errors,
        }
    by_term: list[dict[str, Any]] = []
    for term, vids in sorted(
        by_term_raw.items(),
        key=lambda kv: term_views[kv[0]],
        reverse=True,
    ):
        vids_sorted = sorted(vids, key=lambda x: int(x.get("views") or 0), reverse=True)
        by_term.append(
            {
                "term": term,
                "views": int(term_views[term]),
                "videos": vids_sorted[:8],
            }
        )
    return {
        "ok": True,
        "mode": "per_video",
        "by_term": by_term[:30],
        "by_video": by_video,
    }


def _enrich_search_link_titles(search_links: dict[str, Any]) -> None:
    if not isinstance(search_links, dict) or not search_links.get("ok"):
        return
    titles = _performance_title_map()
    for block in search_links.get("by_term") or []:
        if not isinstance(block, dict):
            continue
        for hv in block.get("videos") or []:
            if not isinstance(hv, dict):
                continue
            vid = str(hv.get("video_id") or "")
            meta = titles.get(vid) or {}
            if meta.get("title"):
                hv["title"] = meta["title"]
                hv["watch_uri"] = meta.get("watch_uri") or hv.get("watch_uri")


def _empty_video_analytics_row(vid: str) -> dict[str, Any]:
    return {
        "video_id": vid,
        "views": 0,
        "minutes_watched": 0,
        "avg_view_duration_sec": None,
        "likes": None,
        "comments": None,
        "shares": None,
        "subscribers_gained": None,
        "subscribers_lost": None,
        "studio_uri": f"https://studio.youtube.com/video/{vid}/analytics/tab-overview/period-default",
    }


def _filter_search_links_to_videos(
    search_links: dict[str, Any], allowed: frozenset[str]
) -> None:
    if not isinstance(search_links, dict) or not search_links.get("ok"):
        return
    by_video = search_links.get("by_video")
    if isinstance(by_video, dict):
        search_links["by_video"] = {
            k: v for k, v in by_video.items() if str(k) in allowed
        }
    by_term = search_links.get("by_term")
    if not isinstance(by_term, list):
        return
    kept: list[dict[str, Any]] = []
    for block in by_term:
        if not isinstance(block, dict):
            continue
        vids_in = [
            hv
            for hv in (block.get("videos") or [])
            if isinstance(hv, dict) and str(hv.get("video_id") or "") in allowed
        ]
        if not vids_in:
            continue
        nb = dict(block)
        nb["videos"] = vids_in
        kept.append(nb)
    search_links["by_term"] = kept


def _merge_week_longform_videos(
    videos_an: list[dict[str, Any]], allowed: frozenset[str]
) -> list[dict[str, Any]]:
    """Analytics 列 + 成效庫 id（視窗內 0 觀看亦保留）。"""
    by_id = {
        str(v.get("video_id") or "").strip(): v
        for v in videos_an
        if isinstance(v, dict) and str(v.get("video_id") or "").strip()
    }
    merged: list[dict[str, Any]] = []
    for vid in allowed:
        row = by_id.get(vid)
        merged.append(row if isinstance(row, dict) else _empty_video_analytics_row(vid))
    return sorted(merged, key=lambda x: int((x or {}).get("views") or 0), reverse=True)


def _attach_video_search_terms(
    videos: list[dict[str, Any]], by_video: dict[str, Any]
) -> None:
    if not isinstance(by_video, dict):
        return
    for row in videos:
        if not isinstance(row, dict):
            continue
        vid = str(row.get("video_id") or "").strip()
        row["search_terms"] = list(by_video.get(vid) or [])


def sync_market_insights(
    *,
    windows: tuple[int, ...] = DEFAULT_WINDOWS,
    dry_run: bool = False,
    include_shorts: bool = False,
) -> dict[str, Any]:
    from channel_status_refresh import (  # noqa: WPS433
        fetch_audience,
        fetch_channel_live,
        probe_ypp,
    )
    from market_yt_performance import (  # noqa: WPS433
        _is_week_out_market,
        performance_longform_video_ids,
    )

    stats: dict[str, Any] = {"ok": False, "windows": {}, "dry_run": dry_run}
    week_scope = _is_week_out_market() and not include_shorts
    allowed: frozenset[str] | None = None
    if week_scope:
        allowed = performance_longform_video_ids()
        if not allowed:
            print(
                "[insights] WARN：week 匯報長片口徑但成效庫無 video_id；"
                "請先 python3 ops/system/market_yt_performance.py",
                flush=True,
            )
    ya = _ya_service()
    if ya is None:
        stats["error"] = "no_analytics_token"
        print("[insights] skip：缺 token_analytics（yt-analytics.readonly）", flush=True)
        return stats

    ch_live = fetch_channel_live()
    payload = load_insights_db()
    payload["schema"] = "worldlens.market_yt_insights/v1"
    payload["purpose"] = "市場研究｜YouTube Analytics 洞察（禁混產線）"
    payload["sync"] = {
        **(payload.get("sync") if isinstance(payload.get("sync"), dict) else {}),
        "last_run": _now(),
        "api": "youtubeAnalytics.reports.query",
    }
    payload["channel_live"] = ch_live if ch_live.get("ok") else {"ok": False, "error": ch_live.get("error")}
    payload["ypp_probe"] = probe_ypp()
    if week_scope:
        payload["scope"] = {
            "week_longform_only": True,
            "min_duration_sec": WEEK_MIN_DURATION_SEC,
            "allowed_video_n": len(allowed) if allowed else 0,
            "source": "runs/MARKET_YT_PERFORMANCE.json",
        }
    else:
        payload["scope"] = {"week_longform_only": False}

    win_pack: dict[str, Any] = {}
    for days in windows:
        key = f"{int(days)}d"
        start_s, end_s = _date_window(days)
        aud = fetch_audience(window_days=days)
        videos_an = _fetch_videos_analytics(ya, start_s, end_s)
        dropped_shorts = 0
        if week_scope and allowed:
            api_ids = {
                str(v.get("video_id") or "").strip()
                for v in videos_an
                if isinstance(v, dict) and str(v.get("video_id") or "").strip()
            }
            dropped_shorts = len(api_ids - set(allowed))
            videos_an = _merge_week_longform_videos(videos_an, allowed)
        v_ids = [
            str(v.get("video_id") or "")
            for v in sorted(
                videos_an,
                key=lambda x: int((x or {}).get("views") or 0),
                reverse=True,
            )
        ]
        search_links = _fetch_search_video_links(ya, start_s, end_s, v_ids)
        if week_scope and allowed:
            _filter_search_links_to_videos(search_links, allowed)
        pack: dict[str, Any] = {
            "start": start_s,
            "end": end_s,
            "audience": aud,
            "daily": _fetch_daily_views(ya, start_s, end_s),
            "videos": videos_an,
            "search_links": search_links,
            "search_terms": list(search_links.get("by_term") or []) if search_links.get("ok") else [],
        }
        _enrich_videos_human(pack["videos"])
        _enrich_search_link_titles(search_links)
        _attach_video_search_terms(pack["videos"], search_links.get("by_video") or {})
        win_pack[key] = pack
        stats["windows"][key] = {
            "videos_n": len(pack["videos"]),
            "daily_n": len(pack["daily"]),
            "audience_ok": bool(aud.get("ok")),
            "shorts_dropped": dropped_shorts if week_scope else 0,
        }
        extra = f" shorts_dropped={dropped_shorts}" if week_scope else ""
        print(
            f"[insights] {key} videos={len(pack['videos'])} daily={len(pack['daily'])} "
            f"audience_ok={int(bool(aud.get('ok')))}{extra}",
            flush=True,
        )

    payload["windows"] = win_pack

    if not dry_run:
        save_insights_db(payload)
        write_insights_html(payload)
    stats["ok"] = True
    return stats


def write_insights_html(db: dict[str, Any] | None = None) -> Path:
    data = db if isinstance(db, dict) else load_insights_db()
    updated = str(data.get("updated_at") or "—")
    wins = data.get("windows") if isinstance(data.get("windows"), dict) else {}
    primary = wins.get("28d") or wins.get("90d") or {}
    aud = primary.get("audience") if isinstance(primary.get("audience"), dict) else {}

    def _esc(s: Any) -> str:
        return html.escape(str(s) if s is not None else "")

    def _bar_rows(items: list[dict], *, val_key: str = "pct", label_key: str = "label") -> str:
        bits: list[str] = []
        for it in items[:8]:
            if not isinstance(it, dict):
                continue
            lab = _esc(it.get(label_key))
            val = it.get(val_key, it.get("views", 0))
            pct = float(val) if val_key == "pct" else 0.0
            if val_key != "pct" and isinstance(val, (int, float)):
                lab = f"{lab} ({int(val)})"
            width = min(100.0, max(0.0, pct if val_key == "pct" else 0))
            if val_key == "views":
                width = 50.0
            bits.append(
                f"<div class='bar'><span class='lb'>{lab}</span>"
                f"<span class='tr'><i style='width:{width}%'></i></span>"
                f"<span class='nm'>{_esc(val)}{'%' if val_key == 'pct' else ''}</span></div>"
            )
        return "".join(bits) or "<p class='meta'>無列</p>"

    vids = primary.get("videos") if isinstance(primary.get("videos"), list) else []
    sl_primary = primary.get("search_links") if isinstance(primary.get("search_links"), dict) else {}
    if sl_primary.get("ok") and not any(
        isinstance(v, dict) and v.get("search_terms") for v in vids
    ):
        _attach_video_search_terms(vids, sl_primary.get("by_video") or {})
    _enrich_videos_human([v for v in vids if isinstance(v, dict)])
    titles = _performance_title_map()
    for block in (sl_primary.get("by_term") or []) if sl_primary.get("ok") else []:
        if not isinstance(block, dict):
            continue
        for hv in block.get("videos") or []:
            if not isinstance(hv, dict):
                continue
            vid = str(hv.get("video_id") or "")
            meta = titles.get(vid) or {}
            if meta.get("title"):
                hv["title"] = meta["title"]
                hv["watch_uri"] = meta.get("watch_uri") or hv.get("watch_uri")
    vids = sorted(vids, key=lambda x: int((x or {}).get("views") or 0), reverse=True)[:40]
    trs: list[str] = []
    for i, v in enumerate(vids, 1):
        if not isinstance(v, dict):
            continue
        title = _esc(v.get("title") or "（無標題）")
        watch = _esc(v.get("watch_uri") or "")
        stu = _esc(v.get("studio_uri") or "")
        vid = _esc(v.get("video_id") or "")
        title_cell = (
            f'<a class="vt" href="{watch}" target="_blank" rel="noopener">{title}</a>'
            f'<span class="vid-meta">'
            f'<a href="{stu}" target="_blank" rel="noopener">洞察</a>'
            f" · <span class=\"mono\" title=\"{vid}\">{vid[:11]}…</span></span>"
        )
        st_rows = v.get("search_terms") if isinstance(v.get("search_terms"), list) else []
        if st_rows:
            search_cell = "<br>".join(
                f"{_esc(s.get('term'))} <span class='meta'>({_esc(s.get('views'))})</span>"
                for s in st_rows[:4]
                if isinstance(s, dict)
            )
        else:
            search_cell = "<span class='meta'>—</span>"
        trs.append(
            "<tr>"
            f"<td class='n'>{i}</td><td class='v'><b>{_esc(v.get('views'))}</b></td>"
            f"<td class='t'>{title_cell}</td>"
            f"<td class='sch'>{search_cell}</td>"
            f"<td class='m'>{_esc(v.get('minutes_watched'))}</td>"
            f"<td class='m'>{_esc(v.get('subscribers_gained'))}</td>"
            "</tr>"
        )

    sl = primary.get("search_links") if isinstance(primary.get("search_links"), dict) else {}
    by_term = sl.get("by_term") if sl.get("ok") else (primary.get("search_terms") or [])
    search_tbl_rows: list[str] = []
    for block in (by_term or [])[:20]:
        if not isinstance(block, dict):
            continue
        term = _esc(block.get("term"))
        tv = _esc(block.get("views"))
        vids = block.get("videos") if isinstance(block.get("videos"), list) else []
        if vids:
            vid_bits = []
            for hv in vids[:5]:
                if not isinstance(hv, dict):
                    continue
                vt = _esc(hv.get("title") or "（無標題）")
                vw = _esc(hv.get("watch_uri") or "")
                vv = _esc(hv.get("views"))
                vid_bits.append(
                    f'<a href="{vw}" target="_blank" rel="noopener">{vt}</a>'
                    f" <span class='meta'>({vv})</span>"
                )
            vcell = "<br>".join(vid_bits)
        else:
            vcell = "<span class='meta'>—</span>"
        search_tbl_rows.append(
            f"<tr><td class='sch-term'><b>{term}</b></td>"
            f"<td class='v'>{tv}</td><td class='sch-vids'>{vcell}</td></tr>"
        )
    search_section = (
        "<table class='search-map'><thead><tr>"
        "<th>搜尋詞</th><th>觀看</th><th>帶量短片</th>"
        "</tr></thead><tbody>"
        + (
            "".join(search_tbl_rows)
            if search_tbl_rows
            else "<tr><td colspan='3' class='meta'>無列（樣本不足或未同步）</td></tr>"
        )
        + "</tbody></table>"
    )
    note = sl.get("note") if isinstance(sl, dict) else ""
    if note:
        search_section = f"<p class='meta'>{_esc(note)}</p>" + search_section

    scope = data.get("scope") if isinstance(data.get("scope"), dict) else {}
    scope_note = ""
    if scope.get("week_longform_only"):
        scope_note = (
            f"<p class='meta'>逐片／搜尋詞口徑：<b>匯報長片 only</b>（與 MARKET_YT_PERFORMANCE 同 "
            f"{scope.get('allowed_video_n', 0)} 支｜&gt;{scope.get('min_duration_sec', WEEK_MIN_DURATION_SEC)}s"
            f"）｜受眾區塊仍為全頻道 Analytics。</p>"
        )
    per_video_h2 = (
        "逐片（視窗內 Analytics｜匯報長片｜前 40）"
        if scope.get("week_longform_only")
        else "逐片（視窗內 Analytics｜前 40）"
    )
    search_h2 = (
        "搜尋詞 ↔ 匯報長片（YouTube 搜尋流量）"
        if scope.get("week_longform_only")
        else "搜尋詞 ↔ 短片（YouTube 搜尋流量）"
    )

    body = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>市場研究｜YouTube 頻道洞察</title>
<style>
body{{font-family:system-ui,sans-serif;margin:16px;max-width:980px;color:#142;line-height:1.45}}
h1{{font-size:1.3rem}} h2{{font-size:1.05rem;margin:1.2rem 0 .4rem}}
.meta{{color:#5a6672;font-size:14px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}
@media(max-width:720px){{.grid{{grid-template-columns:1fr}}}}
.note{{font-size:13px;background:#f4f7fa;border:1px solid #dde4ec;border-radius:8px;padding:10px;margin:12px 0}}
.bar{{display:grid;grid-template-columns:5.5em 1fr 3em;gap:6px;align-items:center;font-size:13px;margin:4px 0}}
.bar .tr{{background:#e8edf2;height:8px;border-radius:4px;overflow:hidden}}
.bar .tr i{{display:block;height:100%;background:#4a8fd4}}
table{{width:100%;border-collapse:collapse;font-size:13px}}
th,td{{border-bottom:1px solid #e6ecf2;padding:6px;text-align:left;vertical-align:top}}
td.t .vt{{font-weight:600;color:#143}}
td.t .vid-meta{{display:block;font-size:11px;color:#5a6672;margin-top:4px}}
td.t .mono{{font-family:ui-monospace,Menlo,monospace}}
td.n{{width:2em;color:#5a6672}} td.v{{width:4em}} td.m{{white-space:nowrap;color:#3a4654}}
td.sch{{font-size:12px;line-height:1.35;max-width:14em}}
table.search-map{{margin:8px 0 16px}} td.sch-vids a{{font-weight:600;color:#143}}
</style>
</head>
<body>
<h1>市場研究｜YouTube 頻道洞察（Analytics API）</h1>
<p class="meta">專庫 <code>runs/MARKET_YT_INSIGHTS.json</code>｜更新 {_esc(updated)}｜
逐片累計成效另見 <a href="MARKET_YT_PERFORMANCE.html">MARKET_YT_PERFORMANCE</a></p>
<p class="note">{_esc(data.get('limitations'))}</p>
{scope_note}
<h2>受眾（{ _esc(primary.get('start')) }～{ _esc(primary.get('end')) }）</h2>
<div class="grid">
<section><h3>地區</h3>{_bar_rows(aud.get('countries') or [], val_key='pct')}</section>
<section><h3>流量來源</h3>{_bar_rows(aud.get('traffic') or [], val_key='pct')}</section>
<section><h3>裝置</h3>{_bar_rows(aud.get('devices') or [], val_key='pct')}</section>
<section><h3>年齡</h3>{_bar_rows(aud.get('age_groups') or [], val_key='pct')}</section>
</div>
<h2>{search_h2}</h2>
<p class="meta">同一搜尋詞可能對多支片帶量；各片主要搜尋詞見下表。</p>
{search_section}
<h2>{per_video_h2}</h2>
<table><thead><tr><th>#</th><th>觀看</th><th>標題</th><th>主要搜尋詞</th><th>分鐘</th><th>+訂</th></tr></thead>
<tbody>{"".join(trs) if trs else "<tr><td colspan='6' class='meta'>無列</td></tr>"}</tbody></table>
"""
    try:
        from reports_http_pages import reports_http_page_tail  # noqa: WPS433

        body += reports_http_page_tail()
    except Exception:  # noqa: BLE001
        pass
    body += "\n</body>\n</html>\n"
    REPORTS.mkdir(parents=True, exist_ok=True)
    INSIGHTS_HTML.write_text(body, encoding="utf-8")
    return INSIGHTS_HTML


def main() -> int:
    ap = argparse.ArgumentParser(description="市場研究 YouTube Analytics 洞察")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument(
        "--window",
        type=int,
        action="append",
        default=[],
        help="日窗（可重複，預設 28+90）",
    )
    ap.add_argument("--html-only", action="store_true")
    ap.add_argument(
        "--include-shorts",
        action="store_true",
        help="week OUT 預設只列匯報長片（成效庫 id）；本旗標恢復全頻道 Analytics 列",
    )
    args = ap.parse_args()
    if args.html_only:
        write_insights_html()
        print(f"OK {INSIGHTS_HTML_REL}", flush=True)
        return 0
    wins = tuple(args.window) if args.window else DEFAULT_WINDOWS
    sync_market_insights(
        windows=wins,
        dry_run=bool(args.dry_run),
        include_shorts=bool(args.include_shorts),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())