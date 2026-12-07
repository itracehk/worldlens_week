#!/usr/bin/env python3
"""刪除已上傳影片（需 youtube 完整 scope）。"""
from __future__ import annotations

import argparse
from pathlib import Path

from _paths import SYSTEM, OPS, OUT  # noqa: E402
from secrets_env import secrets_root  # noqa: E402
SECRETS = secrets_root(OPS)
CLIENT = SECRETS / "client_secret.json"
TOKEN = SECRETS / "token.json"
SCOPES = [
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.upload",
]


def get_service():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    if not CLIENT.exists():
        raise SystemExit(f"缺少 {CLIENT}")

    creds = None
    if TOKEN.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
        except Exception:
            creds = None
    have = set(creds.scopes or []) if creds else set()
    if not creds or not set(SCOPES).issubset(have):
        print("需要重新授權（刪除需 youtube 權限）…", flush=True)
        flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT), SCOPES)
        creds = flow.run_local_server(port=0)
        TOKEN.write_text(creds.to_json(), encoding="utf-8")
        TOKEN.chmod(0o600)
    elif not creds.valid:
        if creds.refresh_token:
            creds.refresh(Request())
            TOKEN.write_text(creds.to_json(), encoding="utf-8")
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT), SCOPES)
            creds = flow.run_local_server(port=0)
            TOKEN.write_text(creds.to_json(), encoding="utf-8")
            TOKEN.chmod(0o600)
    return build("youtube", "v3", credentials=creds)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video-id", action="append", required=True)
    args = ap.parse_args()
    yt = get_service()
    for vid in args.video_id:
        yt.videos().delete(id=vid).execute()
        print(f"DELETED {vid}")


if __name__ == "__main__":
    main()
