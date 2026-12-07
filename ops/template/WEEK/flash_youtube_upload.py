#!/usr/bin/env python3
"""
快訊上載工人（產品前綴 flash_｜DB＝WEEK_CATALOG）。

正名入口：ops/flash_youtube_upload.py（本檔＝同工人／相容舊呼叫）。
數據：ops/template/WEEK/WEEK_CATALOG.json（舊名 PRODUCT_CATALOG＝symlink 過渡）
索引：ops/template/WEEK/WEEK_UPLOAD_ID_INDEX.txt（舊名 UPLOAD_ID_INDEX＝symlink）
≠ 匯報 week_youtube_upload／WEEK_CATALOG。

把 deliver/yt_upload.mp4 上傳到 YouTube。
預設 privacy=public（2026-11-17｜可自動公開）。

硬｜重發閘門：preflight 擋本機 video_id＋線上 public 同 ID／同標題
（油價重複上架血淚）。CDN 驗圖＝軟警告；人眼／Studio 為準。

口令（硬｜2026-11-14／17｜封面 2026-11-28）：
「快訊發佈」（舊名上載）＝傳片 public → **略過** API 上封面（省 quota；YT 自動抽幀）。
「快訊上封面」＝只設封面 → --thumb-only（禁止傳片）；或 M09 批量對齊。
舊鏈：傳片後立刻 API 蓋 thumb 須 `--with-thumb`（或相容 `--full`）。
播放清單／Podcast 自動掛片：**已廢**（Studio 手動）。
勿在 videos.insert 當下設縮圖（insert 與 thumbnails.set 分兩步；中間不等 CDN）。
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

PKG = Path(__file__).resolve().parent
OPS = PKG.parents[1]
OUT = PKG.parents[2]
import sys
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OPS / "system"))
sys.path.insert(0, str(OPS))
from secrets_env import secrets_root  # noqa: E402

sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OPS))

_SECRETS: Path | None = None
_PUBLISH_REC: dict | None = None
# 勿擅自加 scope：舊 refresh token 會 invalid_scope
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
CDN_THUMB_URL = "https://i.ytimg.com/vi/{vid}/maxresdefault.jpg"


def _secrets_dir() -> Path:
    if _SECRETS is not None:
        return _SECRETS
    return secrets_root(OPS)


def bind_publish_rec(rec: dict) -> dict:
    """綁定單一頻道 secrets（逐個發，禁並行）。"""
    global _SECRETS, _PUBLISH_REC
    from channel_registry import format_publish_banner, secrets_path_for_publish  # noqa: WPS433

    print(format_publish_banner(rec), flush=True)
    _PUBLISH_REC = rec
    sec = secrets_path_for_publish(rec)
    _SECRETS = sec
    want = str(rec.get("youtube_channel_id") or "").strip()
    try:
        sec_rel = sec.relative_to(OUT)
    except ValueError:
        sec_rel = sec
    print(f"OAuth 目錄＝{sec_rel}｜期望 UC＝{want or '（未登錄）'}", flush=True)
    return rec


def _emit_report(action: str, slug: str, note: str = "") -> None:
    """上載／封面分開登記 event_log（經紀錄工人）。"""
    try:
        from catalog_report_emit import emit as report_emit  # noqa: WPS433
        from host_registry import host_identity  # noqa: WPS433

        ident = host_identity()
        h = str(ident.get("nickname") or ident.get("hostname") or "MBP")
        report_emit(host=h, action=action, slug=slug, note=note, refresh=False)
    except Exception as ex:  # noqa: BLE001
        print(f"WARN report_emit {action}: {type(ex).__name__}: {ex}", flush=True)


def channel_already_uploaded(slug: str, channel_key: str, *, product_code: str = "快訊") -> bool:
    """上載紀錄庫：該 target 已有則 SKIP。"""
    from upload_record import channel_has_upload  # noqa: WPS433

    return channel_has_upload(product_code, slug, channel_key)


def resolve_upload_targets(
    slug: str,
    *,
    override_channels: list[str] | None = None,
) -> list[dict]:
    from channel_registry import resolve_for_flash_targets  # noqa: WPS433

    targets = resolve_for_flash_targets(slug, override_channels=override_channels)
    # 硬：逐個發｜槽序 A→B；目標＝CHANNEL_CATALOG.upload_config
    order = {"A": 0, "B": 1}

    def sort_key(rec: dict) -> tuple[int, str]:
        slot = str(rec.get("slot") or "Z")
        return (order.get(slot, 9), str(rec.get("id") or ""))

    return sorted(targets, key=sort_key)


def parse_yt_meta(run: Path) -> tuple[str, str, list[str]]:
    from keep_markup import strip_keep_markup

    path = run / "deliver" / "yt_title_desc.txt"
    title, desc = "國際視野", ""
    tags = ["國際視野"]
    if not path.exists():
        return title, desc, tags
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if "標題" in line and i + 1 < len(lines):
            title = lines[i + 1].strip()[:95]
        if line.strip().startswith("【說明】"):
            rest = "\n".join(lines[i + 1 :]).strip()
            # 說明／標籤分節：【標籤】整段禁進 description（只進 API tags）
            tag_parts = re.split(r"\n【標籤】\s*\n?", rest, maxsplit=1)
            body = tag_parts[0].strip()
            # 相容舊檔：無【標籤】頭、直接接 #hashtag 行
            if len(tag_parts) == 1:
                hash_parts = re.split(r"\n(?=#)", body, maxsplit=1)
                body = hash_parts[0].strip()
                if len(hash_parts) > 1:
                    tag_parts = [body, hash_parts[1]]
            desc, _ = strip_keep_markup(body)
            if len(tag_parts) > 1:
                raw = tag_parts[1].replace("#", " ").replace(",", " ")
                tags = [t.strip().lstrip("#") for t in raw.split() if t.strip()]
                tags = [t for t in tags if t and t not in ("【標籤】",)]
    return title, desc, tags[:15]


def get_service():
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError:
        sys.stderr.write(
            "需要: pip3 install --user google-api-python-client google-auth-oauthlib google-auth-httplib2\n"
            "授權步驟見 ops/YOUTUBE_AUTH.md\n"
        )
        raise SystemExit(1)

    secrets = _secrets_dir()
    client = secrets / "client_secret.json"
    token = secrets / "token.json"
    if not client.exists():
        raise SystemExit(f"缺少 {client} — 見 ops/YOUTUBE_AUTH.md")

    creds = None
    if token.exists():
        creds = Credentials.from_authorized_user_file(str(token), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(client), SCOPES)
            creds = flow.run_local_server(port=0)
        secrets.mkdir(parents=True, exist_ok=True)
        token.write_text(creds.to_json(), encoding="utf-8")
        token.chmod(0o600)
    return build("youtube", "v3", credentials=creds)


def _fetch_video_channel_id(youtube, video_id: str) -> str:
    """insert 回傳缺 snippet.channelId 時補查（上載已成功、仍須寫庫）。"""
    vid = (video_id or "").strip()
    if not vid:
        return ""
    try:
        resp = youtube.videos().list(part="snippet", id=vid).execute()
        items = resp.get("items") if isinstance(resp, dict) else None
        if isinstance(items, list) and items:
            sn = items[0].get("snippet") if isinstance(items[0], dict) else {}
            return str((sn or {}).get("channelId") or "").strip()
    except Exception as ex:  # noqa: BLE001
        print(f"WARN videos.list channelId: {type(ex).__name__}: {ex}", flush=True)
    return ""


def upload(
    run: Path,
    privacy: str,
    video: Path | None,
    mvp: bool = False,
    force_reupload: bool = False,
    *,
    skip_thumb: bool = True,
) -> str:
    del mvp  # 舊旗標保留 CLI 相容，不再擋 public
    if privacy not in ("private", "unlisted", "public"):
        raise SystemExit("privacy 只能是 private／unlisted／public")

    from flash_video_spec import resolve_deliver_mp4  # noqa: WPS433

    mp4 = resolve_deliver_mp4(run, video)
    if mp4 is None:
        raise SystemExit(f"找不到影片: {run / 'deliver'}/yt_upload.mp4（先跑 make_yt_video.py）")

    # 上傳前檢查流程（擋壞檔／超時長／去重）— 見 ops/preflight_upload.py
    from preflight_upload import preflight

    pub = _PUBLISH_REC or {}
    slot = pub.get("slot")
    ch_key = pub.get("id")
    preflight(
        run,
        mp4,
        force_reupload=force_reupload,
        secrets_slot=slot,
        channel_key=ch_key,
    )

    title, desc, tags = parse_yt_meta(run)
    body = {
        "snippet": {
            "title": title,
            "description": desc,
            "tags": tags,
            "categoryId": "25",  # News & Politics；可再調
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }

    from googleapiclient.http import MediaFileUpload

    youtube = get_service()
    media = MediaFileUpload(str(mp4), mimetype="video/mp4", resumable=True)
    try:
        req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
        print(f"uploading {mp4.name} as {privacy} …", flush=True)
        resp = None
        while resp is None:
            status, resp = req.next_chunk()
            if status:
                print(f"  {int(status.progress() * 100)}%", flush=True)
    except Exception as e:  # noqa: BLE001
        _emit_report(
            "upload_failed",
            run.name,
            f"videos.insert {type(e).__name__}: {e}"[:480],
        )
        raise
    vid = resp["id"]
    snippet = resp.get("snippet") if isinstance(resp, dict) else {}
    actual_uc = str((snippet or {}).get("channelId") or "").strip()
    if not actual_uc:
        actual_uc = _fetch_video_channel_id(youtube, vid)
    expected_uc = str(pub.get("youtube_channel_id") or "").strip()
    if expected_uc and actual_uc and actual_uc != expected_uc:
        _emit_report(
            "upload_failed",
            run.name,
            f"channel_mismatch want={expected_uc} got={actual_uc} key={ch_key}"[:480],
        )
        raise SystemExit(
            "頻道錯誤｜CLI 綁定 "
            f"{ch_key}（期望 UC {expected_uc}），但 OAuth 實際上載到 UC {actual_uc}。"
            f"請用 { _secrets_dir() } 登入正確 Google 帳號重授權 token.json"
            "（見 ops/system/docs/CHANNEL_SETUP.md §A／B）。"
        )
    stamp_uc = actual_uc or expected_uc
    if not actual_uc and expected_uc:
        print(
            f"WARN insert 未回 channelId；以期望 UC 寫庫｜{expected_uc}（鍵 {ch_key}）",
            flush=True,
        )
    elif actual_uc:
        print(f"上載歸屬 UC={actual_uc}（鍵 {ch_key}）", flush=True)
    url = f"https://studio.youtube.com/video/{vid}/edit"
    from preflight_upload import write_upload_result  # noqa: WPS433

    receipt_body = (
        f"video_id={vid}\nprivacy={privacy}\nstudio={url}\nwatch=https://youtu.be/{vid}\n"
        + (f"channel_id={stamp_uc}\n" if stamp_uc else "")
        + (f"channel_key={ch_key}\n" if ch_key else "")
    )
    meta_out = write_upload_result(
        run, receipt_body, channel_key=ch_key or None, note="youtube_upload"
    )
    # 中央去重索引＋產品總表 Studio 狀態（禁另掃 runs/*/deliver）
    title = ""
    try:
        td = run / "deliver" / "yt_title_desc.txt"
        if td.is_file():
            lines = td.read_text(encoding="utf-8", errors="replace").splitlines()
            for i, line in enumerate(lines):
                if "標題" in line and i + 1 < len(lines):
                    title = lines[i + 1].strip().replace("\t", " ")
                    break
        idx = PKG / "WEEK_UPLOAD_ID_INDEX.txt"
        if not idx.is_file():
            idx.write_text(
                "# video_id\\tslug\\ttitle｜快訊上載追加；preflight 只讀此檔（正本＝本檔）\n",
                encoding="utf-8",
            )
        with idx.open("a", encoding="utf-8") as f:
            f.write(f"{vid}\t{run.name}\t{title}\n")
    except OSError as e:
        print(f"WARN WEEK_UPLOAD_ID_INDEX append: {e}", flush=True)
    if skip_thumb:
        print(
            "片子已上；略過 API 上封面（口令「快訊上封面」／M09 或 --with-thumb）",
            flush=True,
        )
        thumb_key = "deferred"
        thumb_st = "deferred"
    else:
        print("片子已上；接著一步上本機封面…", flush=True)
        thumb_key = "pending_cover"
        thumb_st = "pending_cover"
    from preflight_upload import write_upload_result as _rewrite_upload_result  # noqa: WPS433

    _rewrite_upload_result(
        run,
        meta_out.read_text(encoding="utf-8") + f"thumb={thumb_key}\n",
        channel_key=ch_key or None,
        note="youtube_upload_thumb",
    )
    try:
        from flash_manifest import record_studio  # noqa: WPS433

        pub = _PUBLISH_REC or {}
        record_studio(
            run.name,
            video_id=vid,
            privacy=privacy,
            thumb_status=thumb_st,
            title=title or None,
            upload_status="uploaded",
            stage="uploaded",
            publish_channel_id=pub.get("id"),
            publish_youtube_channel_id=stamp_uc or pub.get("youtube_channel_id"),
            publish_secrets_slot=pub.get("slot"),
            for_channel_key=pub.get("id"),
            primary_youtube=True,
        )
    except Exception as e:
        print(f"WARN WEEK_CATALOG studio: {type(e).__name__}: {e}", flush=True)
    uc_note = f" uc={stamp_uc}" if stamp_uc else ""
    if not actual_uc and stamp_uc:
        uc_note += " channelId=backfill"
    _emit_report(
        "uploaded",
        run.name,
        f"privacy={privacy} video_id={vid}{uc_note}",
    )
    print(f"DONE id={vid} studio={url}")
    return vid


def _resolve_video_id(run: Path, targets: list[dict], explicit: str | None) -> str:
    vid = (explicit or "").strip()
    if vid:
        return vid
    from preflight_upload import read_upload_result_kv, upload_result_path  # noqa: WPS433

    # 事實權：goods/upload 收據 →（相容）頻道檔 → DB
    vid = (read_upload_result_kv(run).get("video_id") or "").strip()
    if not vid:
        meta = upload_result_path(run, (targets[0] if targets else {}).get("id"))
        if meta.is_file():
            for line in meta.read_text(encoding="utf-8").splitlines():
                if line.startswith("video_id="):
                    vid = line.split("=", 1)[1].strip()
                    break
    if not vid:
        from flash_manifest import get_item  # noqa: WPS433

        item = get_item(run.name) or {}
        vid = ((item.get("youtube") or {}).get("video_id") or "").strip()
    if not vid:
        raise SystemExit("無 video_id（傳 --video-id 或確認 goods/…/upload/yt_upload_result.txt）")
    return vid


META_SCOPES = [
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.upload",
]


def get_service_meta() -> object:
    """改標題須比 upload 更寬 scope；用目前綁定頻道 secrets（slot B／A）。"""
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError:
        raise SystemExit("需要 google-api-python-client google-auth-oauthlib")

    secrets = _secrets_dir()
    client = secrets / "client_secret.json"
    token = secrets / "token.json"
    if not client.exists():
        raise SystemExit(f"缺少 {client}")
    import json as _json

    creds = None
    file_scopes: set[str] = set()
    if token.exists():
        try:
            file_scopes = set(_json.loads(token.read_text(encoding="utf-8")).get("scopes") or [])
            creds = Credentials.from_authorized_user_file(str(token), META_SCOPES)
        except Exception:
            creds = None
    have = file_scopes or set(creds.scopes or []) if creds else set()
    need = set(META_SCOPES)
    if not creds or not need.issubset(have):
        print("需要重新授權（快訊 meta｜須 youtube＋youtube.upload）…", flush=True)
        flow = InstalledAppFlow.from_client_secrets_file(str(client), META_SCOPES)
        creds = flow.run_local_server(port=0)
        secrets.mkdir(parents=True, exist_ok=True)
        token.write_text(creds.to_json(), encoding="utf-8")
        token.chmod(0o600)
    elif not creds.valid:
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            token.write_text(creds.to_json(), encoding="utf-8")
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(client), META_SCOPES)
            creds = flow.run_local_server(port=0)
            token.write_text(creds.to_json(), encoding="utf-8")
            token.chmod(0o600)
    return build("youtube", "v3", credentials=creds)


def update_snippet(run: Path, video_id: str) -> str:
    """已上載片：只改 Studio 標題／說明／tags（不重傳）。"""
    from title_layout import is_internal_placeholder_title  # noqa: WPS433

    title, desc, tags = parse_yt_meta(run)
    youtube = get_service_meta()
    existing = (
        youtube.videos().list(part="snippet", id=video_id).execute().get("items") or []
    )
    if not existing:
        raise SystemExit(f"YouTube 找不到 id={video_id}")
    sn = dict(existing[0].get("snippet") or {})
    online_title = str(sn.get("title") or "").strip()
    if is_internal_placeholder_title(title):
        if online_title and not is_internal_placeholder_title(online_title):
            print(
                f"WARN 本機【標題】為產線占位，保留線上標題不覆寫：{online_title}",
                flush=True,
            )
            title = online_title
        else:
            raise SystemExit(
                f"禁止上傳產線占位標題：{title}\n"
                f"請先改 {run / 'deliver' / 'yt_title_desc.txt'} 或 README，"
                f"或線上改好後再跑 meta（護欄已擋誤寫）。"
            )
    sn["title"] = title
    sn["description"] = desc
    sn["tags"] = tags
    youtube.videos().update(part="snippet", body={"id": video_id, "snippet": sn}).execute()
    print(f"Studio 標題已更新：{title}", flush=True)
    try:
        from flash_manifest import record_studio  # noqa: WPS433

        pub = _PUBLISH_REC or {}
        record_studio(
            run.name,
            video_id=video_id,
            title=title,
            stage="uploaded",
            publish_channel_id=pub.get("id"),
            publish_youtube_channel_id=pub.get("youtube_channel_id"),
            publish_secrets_slot=pub.get("slot"),
            for_channel_key=pub.get("id"),
            primary_youtube=True,
        )
    except Exception as e:
        print(f"WARN WEEK_CATALOG meta: {type(e).__name__}: {e}", flush=True)
    return title


def _thumb_http_reason(err: BaseException) -> tuple[int, str]:
    """HttpError → (status, reason)。"""
    status = 0
    reason = ""
    resp = getattr(err, "resp", None)
    if resp is not None:
        status = int(getattr(resp, "status", 0) or 0)
    content = getattr(err, "content", None)
    if content:
        try:
            import json

            errs = json.loads(content.decode()).get("error", {}).get("errors") or []
            if errs:
                reason = str(errs[0].get("reason") or "")
        except Exception:
            pass
    if not reason and "uploadRateLimitExceeded" in str(err):
        reason = "uploadRateLimitExceeded"
    return status, reason


def set_thumbnail(youtube, video_id: str, image: Path) -> None:
    from googleapiclient.http import MediaFileUpload

    try:
        from googleapiclient.errors import HttpError
    except ImportError:
        HttpError = Exception  # type: ignore[misc, assignment]

    mime = "image/jpeg" if image.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
    # 短時上傳頻率限流（非日配額）→ 長等重試
    max_attempts = max(1, int(os.environ.get("THUMB_SET_MAX_ATTEMPTS", "6")))
    rate_waits = (45, 60, 90, 120, 180, 240)
    for attempt in range(max_attempts):
        media = MediaFileUpload(str(image), mimetype=mime, resumable=False)
        try:
            youtube.thumbnails().set(videoId=video_id, media_body=media).execute()
            if attempt:
                print(f"thumbnail set {image.name} → {video_id}（重試 {attempt} 成功）", flush=True)
            else:
                print(f"thumbnail set {image.name} → {video_id}", flush=True)
            return
        except HttpError as e:
            status, reason = _thumb_http_reason(e)
            retriable = status == 429 or reason == "uploadRateLimitExceeded"
            if retriable and attempt < max_attempts - 1:
                wait = rate_waits[min(attempt, len(rate_waits) - 1)]
                print(
                    f"封面 API 節流 {status}/{reason}｜等 {wait}s 再試"
                    f"（{attempt + 1}/{max_attempts}）…",
                    flush=True,
                )
                time.sleep(wait)
                continue
            raise


def fetch_cdn_thumb_image(video_id: str):
    """拉 maxresdefault；失敗回 None。macOS SSL 常失敗 → curl 備援。"""
    from PIL import Image

    url = CDN_THUMB_URL.format(vid=video_id)
    try:
        path, _ = urllib.request.urlretrieve(url)
        return Image.open(path).convert("RGB")
    except Exception as e:
        try:
            tmp = Path(tempfile.mkstemp(suffix=".jpg")[1])
            subprocess.run(
                ["curl", "-sL", "-o", str(tmp), url],
                check=True,
                timeout=60,
            )
            return Image.open(tmp).convert("RGB")
        except Exception as e2:
            print(f"CDN fetch fail: {e}|curl:{e2}", flush=True)
            return None


def wait_auto_thumb_cdn(
    video_id: str,
    waits: tuple[int, ...] = (0, 3, 5, 8, 12, 20, 30),
) -> bool:
    """
    上載後先等 Studio 自動抽幀封面上 CDN（非占位圖）。
    就緒後再「上封面」，避免與自動縮圖處理競態（庫克／接班戰／合併）。
    """
    print("上載：測 Studio 自動封面 CDN…", flush=True)
    last_reason = "no fetch"
    for i, sec in enumerate(waits):
        if sec:
            time.sleep(sec)
        live = fetch_cdn_thumb_image(video_id)
        if live is None:
            last_reason = "fetch fail"
            continue
        w, h = live.size
        if w <= 200 and h <= 120:
            last_reason = f"placeholder {w}x{h}"
            print(f"  尚無自動封面（{last_reason}）…", flush=True)
            continue
        print(f"自動封面 CDN 就緒 {w}x{h}（再上本機大字封面）", flush=True)
        return True
    print(f"自動封面 CDN 超時（{last_reason}）— 仍嘗試上封面", flush=True)
    return False


def verify_cdn_thumb(video_id: str, local: Path, waits: tuple[int, ...] = (3, 8, 15)) -> bool:
    """拉 maxresdefault 與本機 thumb 比；占位／差太多 → False。API OK ≠ 縮圖 OK。"""
    try:
        from PIL import Image
        import numpy as np
    except ImportError:
        print("CDN verify skip: 需要 Pillow／numpy", flush=True)
        return False

    local_im = Image.open(local).convert("RGB")
    last_reason = "no fetch"
    for i, sec in enumerate(waits):
        if i:
            time.sleep(sec)
        live = fetch_cdn_thumb_image(video_id)
        if live is None:
            last_reason = "fetch fail"
            continue
        w, h = live.size
        if w <= 200 and h <= 120:
            last_reason = f"placeholder {w}x{h}"
            continue
        if w > h:
            cw = max(1, int(h * 9 / 16))
            x0 = (w - cw) // 2
            crop = live.crop((x0, 0, x0 + cw, h)).resize(local_im.size)
        else:
            crop = live.resize(local_im.size)
        mad = float(
            np.mean(
                np.abs(
                    np.asarray(crop, dtype=np.float32)
                    - np.asarray(local_im, dtype=np.float32)
                )
            )
        )
        # JPEG／letterbox 重壓通常 <15；歌詞幀 vs 大字封面會遠高
        if mad <= 25.0:
            print(f"CDN verify OK mad={mad:.1f} {w}x{h}", flush=True)
            return True
        last_reason = f"mad={mad:.1f} {w}x{h}"
    print(f"CDN verify FAIL ({last_reason}) — Studio 縮圖欄請對本機大字封面", flush=True)
    return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument(
        "--privacy",
        choices=["private", "unlisted", "public"],
        default="public",
        help="預設 public（2026-11-17）；測流可用 private／unlisted",
    )
    ap.add_argument(
        "--mvp",
        action="store_true",
        help="舊旗標（相容；不再擋 public）",
    )
    ap.add_argument("--video", type=Path, default=None)
    ap.add_argument(
        "--force-reupload",
        action="store_true",
        help="用戶明確要求重傳時才開；否則已有 video_id 會被 preflight 擋住",
    )
    ap.add_argument(
        "--channel",
        default="",
        help="覆寫頻道：登錄鍵／A／B；多頻道＝逗號分隔（例 dahang_kuaixun,xiaomishu）；省略＝upload_config.targets",
    )
    ap.add_argument(
        "--thumb-only",
        action="store_true",
        help="口令「上封面」：只上封面／Studio 縮圖，不傳片子",
    )
    ap.add_argument(
        "--meta-only",
        action="store_true",
        help="已上載片：只改 Studio【標題】／說明（讀 deliver/yt_title_desc.txt）",
    )
    ap.add_argument(
        "--studio-refresh",
        action="store_true",
        help="已上載片：改標題說明＋重上 thumb.jpg（不重傳片）",
    )
    ap.add_argument(
        "--with-thumb",
        action="store_true",
        help="上載後接 API 上本機 thumb（舊鏈；出版預設略過）",
    )
    ap.add_argument(
        "--full",
        action="store_true",
        help="相容舊 CLI；等同 --with-thumb（傳片＋直接上封面）",
    )
    ap.add_argument(
        "--thumb",
        type=Path,
        default=None,
        help="縮圖路徑；預設 deliver/thumb.jpg（可指 Studio 下載的 Concept PNG）",
    )
    ap.add_argument(
        "--video-id",
        type=str,
        default=None,
        help="--thumb-only 時可直接指定 video_id（否則讀 yt_upload_result.txt）",
    )
    args = ap.parse_args()

    global _SECRETS, _PUBLISH_REC
    _SECRETS = None
    _PUBLISH_REC = None

    slug = args.run.name
    ch_override = (args.channel or "").strip()
    override_list: list[str] | None = None
    if ch_override:
        override_list = [
            p.strip() for p in re.split(r"[,;]+", ch_override) if p.strip()
        ]
        print(f"CLI 覆寫頻道＝{override_list}", flush=True)
    targets = resolve_upload_targets(
        slug,
        override_channels=override_list,
    )
    if args.thumb_only and args.full:
        raise SystemExit("勿同時 --thumb-only 與 --full")
    if sum(bool(x) for x in (args.thumb_only, args.meta_only, args.studio_refresh)) > 1:
        raise SystemExit("--thumb-only／--meta-only／--studio-refresh 擇一")

    def resolve_thumb() -> Path:
        thumb = args.thumb or (args.run / "deliver" / "thumb.jpg")
        if not thumb.is_file():
            raise SystemExit(f"缺少縮圖: {thumb}")
        if thumb.suffix.lower() in (".jpg", ".jpeg"):
            return thumb
        import subprocess

        out = args.run / "deliver" / "thumb.jpg"
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(thumb), "-q:v", "2", str(out)],
            check=True,
            capture_output=True,
        )
        return out

    def apply_cover(vid: str, *, primary_youtube: bool) -> None:
        slug = args.run.name
        use = resolve_thumb()
        try:
            set_thumbnail(get_service(), vid, use)
        except Exception as e:  # noqa: BLE001
            _emit_report(
                "thumb_failed",
                slug,
                f"video_id={vid} {type(e).__name__}: {e}"[:480],
            )
            raise
        thumb_st = "api_set"
        from preflight_upload import (  # noqa: WPS433
            read_upload_result_kv,
            write_upload_result,
        )

        pub = _PUBLISH_REC or {}
        kv = read_upload_result_kv(args.run)
        if kv.get("video_id"):
            lines = [f"{k}={v}" for k, v in kv.items() if k != "thumb"]
            lines.append(f"thumb={thumb_st}")
            write_upload_result(
                args.run,
                "\n".join(lines) + "\n",
                channel_key=pub.get("id"),
                note="thumb_uploaded",
            )
        try:
            from flash_manifest import record_studio  # noqa: WPS433

            pub = _PUBLISH_REC or {}
            record_studio(
                args.run.name,
                video_id=vid,
                privacy=args.privacy,
                thumb_status=thumb_st,
                upload_status="uploaded",
                stage="uploaded",
                publish_channel_id=pub.get("id"),
                publish_youtube_channel_id=pub.get("youtube_channel_id"),
                publish_secrets_slot=pub.get("slot"),
                for_channel_key=pub.get("id"),
                primary_youtube=primary_youtube,
            )
        except Exception as e:
            print(f"WARN WEEK_CATALOG thumb: {type(e).__name__}: {e}", flush=True)
        _emit_report("thumb_uploaded", slug, f"video_id={vid} thumb=api_set")
        print("上封面完成（thumbnails.set）", flush=True)

    total = len(targets)

    if args.meta_only or args.studio_refresh:
        bind_publish_rec(targets[0])
        vid = _resolve_video_id(args.run, targets, args.video_id)
        update_snippet(args.run, vid)
        if args.meta_only:
            return
        apply_cover(vid, primary_youtube=True)
        return

    if args.thumb_only:
        if total != 1 and not args.video_id:
            raise SystemExit("上封面多頻道配置請傳 --video-id")
        bind_publish_rec(targets[0])
        vid = (args.video_id or "").strip()
        if not vid:
            from preflight_upload import upload_result_path  # noqa: WPS433

            meta = upload_result_path(args.run, targets[0].get("id"))
            if not meta.is_file():
                raise SystemExit(f"缺少 {meta}（或傳 --video-id）")
            for line in meta.read_text(encoding="utf-8").splitlines():
                if line.startswith("video_id="):
                    vid = line.split("=", 1)[1].strip()
        if not vid:
            raise SystemExit("無 video_id")
        apply_cover(vid, primary_youtube=True)
        return

    if args.full:
        print("注意：--full ＝傳片＋API 上封面（舊鏈）", flush=True)

    with_thumb = bool(args.with_thumb or args.full)

    last_vid = ""
    done = 0
    for i, rec in enumerate(targets):
        n = i + 1
        ck = str(rec.get("id") or "")
        if not args.force_reupload and channel_already_uploaded(slug, ck):
            print(f"SKIP 頻道 {n}/{total} {ck}（已有上載紀錄）", flush=True)
            continue
        print(f"── 頻道 {n}/{total}（逐個發，非群發）──", flush=True)
        bind_publish_rec(rec)
        done += 1
        vid = upload(
            args.run,
            args.privacy,
            args.video,
            mvp=args.mvp,
            force_reupload=args.force_reupload,
            skip_thumb=not with_thumb,
        )
        if with_thumb:
            apply_cover(vid, primary_youtube=(n == total))
        print(f"頻道 {rec.get('id')} 完成 id={vid}", flush=True)
        last_vid = vid

    print(f"全部頻道發布完成（{total}）最後 id={last_vid}", flush=True)
    if last_vid:
        try:
            from flash_g01_docs import push_after_upload  # noqa: WPS433

            push_after_upload(args.run, video_id=last_vid)
        except Exception as exc:  # noqa: BLE001 — G01 不得擋上載
            print(f"[G01] skip｜{type(exc).__name__}: {exc}", flush=True)
    # 通知閘門：不上載工人直接寄角色。uploader／client 由 emit→event_log→notify_dispatch。
    # （uploaded emit 在 run_episode／queue 收尾；此處禁旁路 notify_upload）
    _ = args.privacy  # privacy 隨 catalog emit payload；勿在此直寄


if __name__ == "__main__":
    main()
