#!/usr/bin/env python3
"""
YouTube 留言掃（與 upload／analytics token 分離）。

commentThreads 需 youtube.force-ssl；readonly／upload 不夠。

第一次：
  python3 ops/youtube_comments.py --auth
→ 開瀏覽器允許 force-ssl，寫入 ops/secrets/token_comments.json

掃頻道近期片留言：
  python3 ops/youtube_comments.py
  python3 ops/youtube_comments.py --max-videos 20 --per-video 50
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from _paths import SYSTEM, OPS, OUT  # noqa: E402
from secrets_env import secrets_root  # noqa: E402
SECRETS = secrets_root(OPS)
CLIENT = SECRETS / "client_secret.json"
TOKEN = SECRETS / "token_comments.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.force-ssl"]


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
        print("開瀏覽器授權留言（youtube.force-ssl）…", flush=True)
        flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT), SCOPES)
        creds = flow.run_local_server(port=0, open_browser=True)
        SECRETS.mkdir(parents=True, exist_ok=True)
        TOKEN.write_text(creds.to_json(), encoding="utf-8")
        TOKEN.chmod(0o600)
        print(f"已寫入 {TOKEN}（與 upload／analytics 分離）", flush=True)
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


def get_yt(force_auth: bool = False):
    from googleapiclient.discovery import build

    return build("youtube", "v3", credentials=get_creds(force_auth=force_auth))




def comment_count(yt, video_ids: list[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for i in range(0, len(video_ids), 50):
        chunk = video_ids[i : i + 50]
        r = yt.videos().list(part="statistics", id=",".join(chunk)).execute()
        for it in r.get("items") or []:
            out[it["id"]] = int((it.get("statistics") or {}).get("commentCount") or 0)
    return out


def fetch_threads(yt, video_id: str, per_video: int) -> list[dict]:
    rows: list[dict] = []
    page = None
    while len(rows) < per_video:
        r = (
            yt.commentThreads()
            .list(
                part="snippet",
                videoId=video_id,
                maxResults=min(100, per_video - len(rows)),
                order="time",
                textFormat="plainText",
                pageToken=page,
            )
            .execute()
        )
        for it in r.get("items") or []:
            top = (it.get("snippet") or {}).get("topLevelComment", {}).get("snippet", {})
            rows.append(
                {
                    "author": top.get("authorDisplayName") or "",
                    "text": (top.get("textDisplay") or "").replace("\n", " ").strip(),
                    "likes": int(top.get("likeCount") or 0),
                    "replies": int((it.get("snippet") or {}).get("totalReplyCount") or 0),
                    "published": top.get("publishedAt") or "",
                }
            )
            if len(rows) >= per_video:
                break
        page = r.get("nextPageToken")
        if not page:
            break
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--auth", action="store_true", help="只做／重做 OAuth")
    ap.add_argument("--max-videos", type=int, default=12)
    ap.add_argument("--per-video", type=int, default=50)
    ap.add_argument("--video", action="append", help="只掃指定 video_id（可多次）")
    args = ap.parse_args()

    if args.auth:
        get_creds(force_auth=True)
        print("AUTH OK", flush=True)
        return

    yt = get_yt()
    if args.video:
        videos = [(vid, vid) for vid in args.video]
        # 補標題
        r = yt.videos().list(part="snippet", id=",".join(args.video)).execute()
        titles = {it["id"]: (it["snippet"].get("title") or "")[:60] for it in r.get("items") or []}
        videos = [(vid, titles.get(vid, vid)) for vid, _ in videos]
    else:
        raise SystemExit(
            "禁 playlistItems 掃頻道清單（已廢）。請用 --video VIDEO_ID（可多次）。"
        )

    counts = comment_count(yt, [v for v, _ in videos])
    total_comments = 0
    print(f"videos={len(videos)} | per_video≤{args.per_video}", flush=True)
    print("---", flush=True)
    for vid, title in videos:
        n = counts.get(vid, 0)
        print(f"\n[{n} comments] {vid}  {title}", flush=True)
        if n == 0:
            continue
        try:
            threads = fetch_threads(yt, vid, args.per_video)
        except Exception as e:
            print(f"  ERROR: {e}", flush=True)
            continue
        total_comments += len(threads)
        for t in threads:
            print(
                f"  · @{t['author']} | ♥{t['likes']} | ↩{t['replies']} | {t['published']}\n"
                f"    {t['text']}",
                flush=True,
            )
    print("---", flush=True)
    print(f"fetched_top_level={total_comments}", flush=True)


if __name__ == "__main__":
    main()
