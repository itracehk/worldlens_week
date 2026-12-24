#!/usr/bin/env python3
"""頻道 OAuth 對帳／重授權（A 小秘書｜B 國際視野）。

只讀對帳（不傳片、不貼 token）：
  python3 ops/system/youtube_channel_oauth.py --audit
  python3 ops/system/youtube_channel_oauth.py --audit --channel A

重授權上載 token（會開瀏覽器；先登入正確 Gmail）：
  python3 ops/system/youtube_channel_oauth.py --auth --channel A
  python3 ops/system/youtube_channel_oauth.py --auth --channel B

正本 Gmail／UC：runs/CHANNEL_CATALOG.json｜目錄 channel_registry.secrets_dir_for_channel
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import ssl
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from _paths import OPS, OUT  # noqa: E402
from channel_registry import (  # noqa: E402
    _channels,
    channel_ref_to_key,
    get_channel,
    load_catalog,
    secrets_path_for_publish,
    youtube_channel_page_url,
)

UPLOAD_SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def _now_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _gmail_chooser_url(gmail: str) -> str:
    em = (gmail or "").strip()
    if not em:
        return "https://accounts.google.com/"
    return (
        "https://accounts.google.com/AccountChooser?Email="
        + urllib.parse.quote(em, safe="")
    )


def _studio_url(rec: dict) -> str:
    uc = str(rec.get("youtube_channel_id") or "").strip()
    if uc:
        return f"https://studio.youtube.com/channel/{uc}/videos"
    return "https://studio.youtube.com/"


def _cloud_links() -> tuple[str, str]:
    return (
        "https://console.cloud.google.com/apis/credentials",
        "https://console.cloud.google.com/auth/audience",
    )


def _token_file_digest(path: Path) -> str | None:
    if not path.is_file():
        return None
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    return hashlib.sha256(raw).hexdigest()[:16]


def _oauth_email_from_access_token(access_token: str) -> tuple[str, str]:
    """(email, error) tokeninfo；不印 token 本身。"""
    tok = (access_token or "").strip()
    if not tok:
        return "", "無 access_token"
    url = (
        "https://oauth2.googleapis.com/tokeninfo?access_token="
        + urllib.parse.quote(tok, safe="")
    )
    try:
        try:
            import certifi

            ctx = ssl.create_default_context(cafile=certifi.where())
        except ImportError:
            ctx = ssl.create_default_context()
        with urllib.request.urlopen(url, timeout=15, context=ctx) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as ex:  # noqa: BLE001
        return "", f"tokeninfo {type(ex).__name__}: {ex}"
    if not isinstance(data, dict):
        return "", "tokeninfo 非 object"
    err = str(data.get("error_description") or data.get("error") or "").strip()
    if err:
        return "", err
    em = str(data.get("email") or "").strip()
    return em, ""


def _refresh_upload_token(sec: Path) -> tuple[object | None, str]:
    token = sec / "token.json"
    client = sec / "client_secret.json"
    if not client.is_file():
        return None, f"缺 {client.name}"
    if not token.is_file():
        return None, "缺 token.json（請 --auth --channel …）"
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
    except ImportError:
        return None, "缺 google-auth（pip3 install google-auth）"
    try:
        creds = Credentials.from_authorized_user_file(str(token), UPLOAD_SCOPES)
    except Exception as ex:  # noqa: BLE001
        return None, f"token 壞檔 {type(ex).__name__}"
    try:
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
        elif not creds.valid:
            return None, "token 無效且無法 refresh"
    except Exception as ex:  # noqa: BLE001
        return None, f"refresh {type(ex).__name__}: {ex}"
    return creds, ""


def audit_channel(ref: str) -> dict[str, object]:
    cat = load_catalog()
    key = channel_ref_to_key(ref, data=cat)
    rec = get_channel(key, data=cat)
    sec = secrets_path_for_publish(rec)
    try:
        srel = sec.relative_to(OUT)
    except ValueError:
        srel = sec
    reg_gmail = str(rec.get("gmail") or "").strip()
    want_uc = str(rec.get("youtube_channel_id") or "").strip()
    slot = str(rec.get("slot") or rec.get("id") or "")
    handle = str(rec.get("studio_handle_legacy") or rec.get("handle") or "").strip()

    lines = [
        f"=== {ref} → {key}（{rec.get('label') or key}）===",
        f"登錄 Gmail：{reg_gmail or '（未填）'}",
        f"期望 UC：{want_uc or '（未登錄）'}",
        f"secrets：{srel}/",
    ]
    if handle:
        lines.append(f"Studio handle（參考）：{handle}")

    client = sec / "client_secret.json"
    token = sec / "token.json"
    lines.append(f"client_secret.json：{'OK' if client.is_file() else 'MISSING'}")
    lines.append(f"token.json：{'OK' if token.is_file() else 'MISSING'}")

    creds, terr = _refresh_upload_token(sec)
    if terr:
        lines.append(f"token 狀態：FAIL｜{terr}")
    else:
        lines.append("token 狀態：refresh OK")
        assert creds is not None
        em, ierr = _oauth_email_from_access_token(str(creds.token or ""))
        if ierr:
            lines.append(f"OAuth 實登入帳：未知｜{ierr}")
        else:
            if em:
                lines.append(f"OAuth 實登入帳：{em}")
            else:
                lines.append(
                    "OAuth 實登入帳：upload scope 不帶 email｜"
                    "請 --auth 時看清瀏覽器帳號，上載後看 log「上載歸屬 UC=」"
                )
            if reg_gmail and em and reg_gmail.lower() != em.lower():
                lines.append(
                    f"⚠ MISMATCH｜登錄 Gmail ≠ token 帳號（易誤上別頻道）"
                )
            elif reg_gmail and em:
                lines.append("✓ Gmail 與登錄一致")

    lines.extend(
        [
            "",
            "連結（重授權前先看）：",
            f"- 選帳登入：{_gmail_chooser_url(reg_gmail)}",
            f"- Studio 本頻道：{_studio_url(rec)}",
        ]
    )
    cred_url, aud_url = _cloud_links()
    lines.append(f"- Cloud 憑證：{cred_url}")
    lines.append(f"- OAuth 測試使用者：{aud_url}")

    return {
        "ref": ref,
        "channel_key": key,
        "ok": terr == "" and bool(creds),
        "token_digest": _token_file_digest(token),
        "lines": lines,
    }


def run_auth(ref: str) -> int:
    cat = load_catalog()
    key = channel_ref_to_key(ref, data=cat)
    rec = get_channel(key, data=cat)
    sec = secrets_path_for_publish(rec)
    sec.mkdir(parents=True, exist_ok=True)
    client = sec / "client_secret.json"
    token = sec / "token.json"
    reg_gmail = str(rec.get("gmail") or "").strip()

    if not client.is_file():
        raise SystemExit(f"缺 {client} — 請先放 client_secret.json")

    print("【頻道 OAuth 重授權】", flush=True)
    print(f"頻道鍵 {key}｜{rec.get('label')}", flush=True)
    print(f"目錄 {sec.relative_to(OUT) if sec.is_relative_to(OUT) else sec}", flush=True)
    print(f"必用 Gmail：{reg_gmail or '（見 CHANNEL_CATALOG）'}", flush=True)
    print("", flush=True)
    print(f"1) 無痕開啟選帳：{_gmail_chooser_url(reg_gmail)}", flush=True)
    print(f"2) 確認 Studio：{_studio_url(rec)}", flush=True)
    cred_url, aud_url = _cloud_links()
    print(f"3) 測試使用者須含此 Gmail：{aud_url}", flush=True)
    print("", flush=True)

    if token.is_file():
        bak = sec / f"token.json.bak.{_now_stamp()}"
        shutil.copy2(token, bak)
        print(f"已備份舊 token → {bak.name}", flush=True)

    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError as ex:
        raise SystemExit(
            "需要: pip3 install --user google-auth-oauthlib google-api-python-client"
        ) from ex

    flow = InstalledAppFlow.from_client_secrets_file(str(client), UPLOAD_SCOPES)
    print("即將開瀏覽器 OAuth…（請選「{0}」那個 Google 帳）".format(reg_gmail or key), flush=True)
    creds = flow.run_local_server(port=0)
    token.write_text(creds.to_json(), encoding="utf-8")
    print(f"已寫入 {token.relative_to(OUT) if token.is_relative_to(OUT) else token}", flush=True)
    print("", flush=True)
    rep = audit_channel(ref)
    for line in rep["lines"]:
        print(line)
    try:
        from catalog_report_emit import emit as report_emit  # noqa: WPS433
        from host_registry import host_identity  # noqa: WPS433

        ident = host_identity()
        h = str(ident.get("nickname") or ident.get("hostname") or "MBP")
        report_emit(
            host=h,
            action="channel_oauth_auth",
            slug=key,
            note=f"ref={ref}",
            refresh=False,
        )
    except Exception:
        pass
    return 0


def _default_refs() -> list[str]:
    refs: list[str] = []
    for slot in ("A", "B"):
        try:
            channel_ref_to_key(slot)
            refs.append(slot)
        except SystemExit:
            continue
    if refs:
        return refs
    return sorted(_channels(load_catalog()).keys())


def main() -> int:
    ap = argparse.ArgumentParser(description="頻道 OAuth 對帳／重授權（不傳片）")
    ap.add_argument("--audit", action="store_true", help="對帳 token 帳號 vs 登錄 Gmail")
    ap.add_argument("--auth", action="store_true", help="重做上載 OAuth（開瀏覽器）")
    ap.add_argument("--channel", default="", help="A｜B｜xiaomishu｜dahang_kuaixun")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.auth and args.audit:
        raise SystemExit("勿同時 --auth 與 --audit")
    if not args.auth and not args.audit:
        args.audit = True

    ref = (args.channel or "").strip()
    refs = [ref] if ref else _default_refs()

    if args.auth:
        if not ref:
            raise SystemExit("重授權須 --channel A 或 B")
        return run_auth(ref)

    reports: list[dict[str, object]] = []
    digests: dict[str, str] = {}
    failed = False
    for r in refs:
        rep = audit_channel(r)
        reports.append(rep)
        dg = rep.get("token_digest")
        if isinstance(dg, str) and dg:
            if dg in digests.values():
                failed = True
                rep_lines = list(rep["lines"])
                rep_lines.append("⚠ token 檔與另一槽 digest 相同（可能複製貼錯）")
                rep["lines"] = rep_lines
            digests[str(rep.get("channel_key") or r)] = dg
        if not rep.get("ok"):
            failed = True
        for line in rep["lines"]:
            if "MISMATCH" in line or "digest 相同" in line:
                failed = True

    if args.json:
        print(json.dumps(reports, ensure_ascii=False, indent=2))
        return 2 if failed else 0

    for rep in reports:
        for line in rep["lines"]:
            print(line)
        print("")
    if failed:
        print("FAIL｜頻道 OAuth 對帳未通過（見 MISMATCH／MISSING）", flush=True)
        return 2
    print("OK｜頻道 OAuth 對帳", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())