#!/usr/bin/env python3
"""
YouTube Analytics（與上傳 token 分離，避免 invalid_scope）。

第一次：
  python3 ops/youtube_analytics.py --auth
會開瀏覽器授權 yt-analytics.readonly，寫入 ops/secrets/token_analytics.json

之後拉報表：
  python3 ops/youtube_analytics.py --start 2026-11-13 --end 2026-11-14
  python3 ops/youtube_analytics.py --search-terms --start 2026-11-01 --end 2026-11-16
  python3 ops/youtube_analytics.py --traffic --start 2026-11-01 --end 2026-11-16
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from _paths import SYSTEM, OPS, OUT  # noqa: E402
from secrets_env import secrets_root  # noqa: E402
SECRETS = secrets_root(OPS)
CLIENT = SECRETS / "client_secret.json"
# 獨立檔：勿寫進 token.json（upload-only）
TOKEN = SECRETS / "token_analytics.json"
SCOPES = [
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def get_creds(force_auth: bool = False):
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        raise SystemExit(
            "需要: pip3 install --user google-api-python-client google-auth-oauthlib google-auth-httplib2"
        )

    if not CLIENT.exists():
        raise SystemExit(f"缺少 {CLIENT} — 見 ops/YOUTUBE_AUTH.md")

    creds = None
    if TOKEN.exists() and not force_auth:
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
        except Exception:
            creds = None

    need = force_auth or not creds or not set(SCOPES).issubset(set(creds.scopes or []))
    if need:
        print("開瀏覽器授權 Analytics（yt-analytics.readonly + youtube.readonly）…", flush=True)
        flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT), SCOPES)
        creds = flow.run_local_server(port=0, open_browser=True)
        SECRETS.mkdir(parents=True, exist_ok=True)
        TOKEN.write_text(creds.to_json(), encoding="utf-8")
        TOKEN.chmod(0o600)
        print(f"已寫入 {TOKEN}（與 upload token 分離）", flush=True)
    elif not creds.valid:
        if creds.refresh_token:
            creds.refresh(Request())
            TOKEN.write_text(creds.to_json(), encoding="utf-8")
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT), SCOPES)
            creds = flow.run_local_server(port=0, open_browser=True)
            TOKEN.write_text(creds.to_json(), encoding="utf-8")
            TOKEN.chmod(0o600)
    return creds


def get_services(force_auth: bool = False):
    from googleapiclient.discovery import build

    creds = get_creds(force_auth=force_auth)
    yt = build("youtube", "v3", credentials=creds)
    ya = build("youtubeAnalytics", "v2", credentials=creds)
    return yt, ya


def video_titles(yt, ids: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for i in range(0, len(ids), 50):
        chunk = ids[i : i + 50]
        r = yt.videos().list(part="snippet", id=",".join(chunk)).execute()
        for it in r.get("items") or []:
            out[it["id"]] = (it["snippet"].get("title") or "")[:60]
    return out


def report(ya, start: str, end: str, metrics: str) -> list[list]:
    r = (
        ya.reports()
        .query(
            ids="channel==MINE",
            startDate=start,
            endDate=end,
            metrics=metrics,
            dimensions="video",
            sort="-views",
            maxResults=50,
        )
        .execute()
    )
    return r.get("rows") or []


def report_traffic(ya, start: str, end: str) -> list[list]:
    r = (
        ya.reports()
        .query(
            ids="channel==MINE",
            startDate=start,
            endDate=end,
            metrics="views,estimatedMinutesWatched",
            dimensions="insightTrafficSourceType",
            sort="-views",
            maxResults=25,
        )
        .execute()
    )
    return r.get("rows") or []


def report_search_terms(ya, start: str, end: str, video_id: str | None = None) -> list[list]:
    """本頻道（或單片）YouTube 搜索詞 → 觀看。小頻道常無列。"""
    filt = "insightTrafficSourceType==YT_SEARCH"
    if video_id:
        filt = f"video=={video_id};{filt}"
    r = (
        ya.reports()
        .query(
            ids="channel==MINE",
            startDate=start,
            endDate=end,
            metrics="views,estimatedMinutesWatched",
            dimensions="insightTrafficSourceDetail",
            filters=filt,
            sort="-views",
            maxResults=25,
        )
        .execute()
    )
    return r.get("rows") or []


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--auth", action="store_true", help="只做／重做 OAuth")
    ap.add_argument("--start", default="2026-11-13")
    ap.add_argument("--end", default="2026-11-14")
    ap.add_argument("--traffic", action="store_true", help="流量來源類型")
    ap.add_argument(
        "--search-terms",
        action="store_true",
        help="本頻道 YT 搜索詞（進你片的詞，非全網熱搜）",
    )
    ap.add_argument("--video", default="", help="可選：只查單一 video_id 的搜索詞")
    args = ap.parse_args()

    if args.auth:
        get_creds(force_auth=True)
        print("AUTH OK", flush=True)
        return

    yt, ya = get_services()

    if args.traffic:
        rows = report_traffic(ya, args.start, args.end)
        print(f"range {args.start} → {args.end} | traffic sources", flush=True)
        print("---", flush=True)
        for row in rows:
            print(f"{row[0]}\tviews={row[1]}\tmins={row[2]}", flush=True)
        if not rows:
            print("(無列)", flush=True)
        return

    if args.search_terms:
        vid = args.video.strip() or None
        try:
            rows = report_search_terms(ya, args.start, args.end, video_id=vid)
        except Exception as e:
            raise SystemExit(f"搜索詞查詢失敗: {e}")
        scope = f"video={vid}" if vid else "channel"
        print(f"range {args.start} → {args.end} | YT_SEARCH terms ({scope})", flush=True)
        print("---", flush=True)
        for row in rows:
            print(f"{row[0]}\tviews={row[1]}\tmins={row[2]}", flush=True)
        if not rows:
            print("(無列：尚無搜索進站，或日期太新／樣本不足)", flush=True)
        return

    # 基礎指標（多數頻道可用）
    base = "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage"
    # 曝光／CTR 對部分頻道／Shorts 可能 400，分開試
    extra = "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,impressions,impressionClickThroughRate"

    rows = None
    used = base
    for m in (extra, base):
        try:
            rows = report(ya, args.start, args.end, m)
            used = m
            break
        except Exception as e:
            print(f"metrics skip ({m.split(',')[-1]}…): {e}", flush=True)
    if rows is None:
        raise SystemExit("Analytics 查詢失敗（檢查 Cloud Console 是否已啟用 YouTube Analytics API）")

    ids = [r[0] for r in rows]
    titles = video_titles(yt, ids) if ids else {}
    cols = used.split(",")
    print(f"range {args.start} → {args.end} | metrics: {used}", flush=True)
    print("---", flush=True)
    for row in rows:
        vid = row[0]
        vals = row[1:]
        bits = " | ".join(f"{c}={v}" for c, v in zip(cols, vals))
        print(f"{vid}\t{titles.get(vid, '')}\t{bits}", flush=True)
    if not rows:
        print("(無列：日期太新或尚無 Analytics 資料)", flush=True)


if __name__ == "__main__":
    main()
