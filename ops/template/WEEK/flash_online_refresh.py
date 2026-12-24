#!/usr/bin/env python3
"""快訊線上刷新（產品前綴 flash_｜粗活｜禁叫 AI 逐步查）。

正名入口：ops/flash_online_refresh.py
只讀 ops/template/WEEK/WEEK_CATALOG.json（舊 PRODUCT＝別名）裡已有 video_id → YouTube Data API
videos.list(part=snippet,status,statistics) → 回寫
privacy／title／published_at／studio_synced_at／stats（view／like／comment）。
寫庫＝記憶體套用後 **整批一次** save（禁逐集 patch；降 Dropbox 衝突）。

另：refresh_pending_thumbs＝對 uploaded＋封面待修 拉 CDN maxres
對照本機 deliver/thumb.jpg（同 flash_youtube_upload.verify_cdn_thumb）；
OK→verified（並改 yt_upload_result.txt）；仍失敗＝保留原 status。

缺 secrets／API 失敗＝軟略過（印原因），不開瀏覽器重授權。
**讀狀態**用 `token_analytics.json`（youtube.readonly）；勿塞進 upload-only `token.json`。
API 失敗／不完整／空回包＝禁推斷 deleted。
一次「新標 deleted」過多（>max(3, 15%)）＝熔斷，整批不寫刪（防誤殺全庫）。
封面重驗不需 OAuth（只打 ytimg CDN）。

用法：
  python3 ops/flash_online_refresh.py           # 口令「同步線上數據」內建；也可單跑
  python3 ops/flash_online_refresh.py --dry-run # 只印差，不寫庫
  python3 ops/flash_online_refresh.py --thumbs-only
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

LOCAL_TZ = ZoneInfo("Asia/Taipei")
_SLUG_DAY_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_")

PKG = Path(__file__).resolve().parent  # ops/template/WEEK
OPS = PKG.parents[1]
OUT = PKG.parents[2]
import sys
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OPS / "system"))
sys.path.insert(0, str(OPS))
RUNS = OUT / "runs"
from secrets_env import secrets_root  # noqa: E402
SECRETS = secrets_root(OPS)
CLIENT = SECRETS / "client_secret.json"
TOKEN_UPLOAD = SECRETS / "token.json"
TOKEN_ANALYTICS = SECRETS / "token_analytics.json"
# 舊名相容（main 缺檔檢查）
TOKEN = TOKEN_UPLOAD
SCOPE_READONLY = "https://www.googleapis.com/auth/youtube.readonly"

sys.path.insert(0, str(OPS))
from ensure_yt_python import ensure_yt_python  # noqa: E402

# 與 catalog_steward 封面待修／youtube_upload 結案狀態對齊
_THUMB_OK = frozenset(
    {"verified", "human_pass", "user_done", "api_set", "api_set_studio_check", "—", ""}
)

sys.path.insert(0, str(OPS))
from flash_manifest import (  # noqa: E402
    apply_studio_to_item,
    empty_item,
    load_catalog,
    save_catalog,
)


def _thumb_needs_recheck(th: str) -> bool:
    t = (th or "").strip()
    if not t or t in _THUMB_OK:
        return False
    return ("fail" in t) or ("check" in t) or t.startswith("api_")


def _patch_yt_meta_thumb(run: Path, thumb_st: str) -> None:
    meta = run / "deliver" / "yt_upload_result.txt"
    if not meta.is_file():
        return
    lines = [
        ln
        for ln in meta.read_text(encoding="utf-8").splitlines()
        if not ln.startswith("thumb=")
    ]
    lines.append(f"thumb={thumb_st}")
    meta.write_text("\n".join(lines) + "\n", encoding="utf-8")


def refresh_pending_thumbs(*, dry_run: bool = False) -> dict[str, int]:
    """CDN 重驗 uploaded 待修封面；回傳 checked／verified／still／skip。整批一次寫庫。"""
    from flash_youtube_upload import verify_cdn_thumb  # noqa: WPS433

    stats = {"checked": 0, "verified": 0, "still": 0, "skip": 0}
    cat = load_catalog()
    dirty = False
    for slug, it in list((cat.get("items") or {}).items()):
        if not isinstance(it, dict):
            continue
        if (it.get("stage") or "") != "uploaded":
            continue
        yt = it.get("youtube") or {}
        th = (yt.get("thumb_status") or "").strip()
        if not _thumb_needs_recheck(th):
            continue
        vid = (yt.get("video_id") or "").strip()
        local = RUNS / slug / "deliver" / "thumb.jpg"
        if not vid or vid == "—" or not local.is_file():
            stats["skip"] += 1
            print(
                f"[thumb] skip｜{slug}｜status={th or '—'}｜"
                f"vid={'ok' if vid and vid != '—' else '缺'}｜"
                f"local={'ok' if local.is_file() else '缺'}",
                flush=True,
            )
            continue
        stats["checked"] += 1
        print(f"[thumb] check｜{slug}｜{vid}｜was={th}", flush=True)
        ok = verify_cdn_thumb(vid, local, waits=(0, 5, 12))
        if ok:
            stats["verified"] += 1
            print(f"[thumb] verified｜{slug}", flush=True)
            if dry_run:
                continue
            apply_studio_to_item(
                it,
                video_id=vid,
                thumb_status="verified",
                upload_status="uploaded",
                stage=None,  # 不改 stage
            )
            cat.setdefault("items", {})[slug] = it
            dirty = True
            _patch_yt_meta_thumb(RUNS / slug, "verified")
        else:
            stats["still"] += 1
            print(f"[thumb] still｜{slug}｜{th}", flush=True)
    if dirty and not dry_run:
        # save_catalog 內建 prune_stale_queue（勿把 uploaded／.queue_done 幽靈寫回 queue[]）
        save_catalog(cat)
        print("[thumb] wrote WEEK_CATALOG batch=1", flush=True)
    print(
        f"[thumb] checked={stats['checked']} verified={stats['verified']} "
        f"still={stats['still']} skip={stats['skip']}",
        flush=True,
    )
    return stats


def _creds(path: Path, need_scopes: list[str] | None = None):
    """非互動讀 token；缺檔／scope 不足／無效 → None。"""
    if not path.is_file():
        return None
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
    except ImportError as e:
        print(f"[online] skip：缺套件（{e}）", flush=True)
        return None
    try:
        creds = Credentials.from_authorized_user_file(str(path))
        if need_scopes and not set(need_scopes).issubset(set(creds.scopes or [])):
            print(
                f"[online] skip：{path.name} scopes 不足（需 {need_scopes}；"
                f"有 {list(creds.scopes or [])}）",
                flush=True,
            )
            return None
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            path.write_text(creds.to_json(), encoding="utf-8")
            path.chmod(0o600)
        return creds if creds.valid else None
    except Exception as e:
        print(f"[online] token {path.name}：{type(e).__name__}: {e}", flush=True)
        return None


def _yt_service():
    """videos.list 需 readonly；優先 analytics token（勿弄壞 upload-only）。"""
    try:
        from googleapiclient.discovery import build
    except ImportError as e:
        print(f"[online] skip：缺套件（{e}）", flush=True)
        return None

    for path, scopes in (
        (TOKEN_ANALYTICS, [SCOPE_READONLY]),
        # upload token 若意外含 readonly 也可；純 youtube.upload 會被擋掉
        (TOKEN_UPLOAD, [SCOPE_READONLY]),
    ):
        creds = _creds(path, scopes)
        if creds is None:
            continue
        print(f"[online] token＝{path.name}", flush=True)
        return build("youtube", "v3", credentials=creds)

    print(
        "[online] skip：缺可用 youtube.readonly "
        "（跑 python3 ops/youtube_analytics.py --auth → token_analytics.json）",
        flush=True,
    )
    return None


def _parse_day(raw: str) -> date | None:
    s = (raw or "").strip()
    if not s:
        return None
    try:
        if s.endswith("Z"):
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        else:
            dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(LOCAL_TZ).date()


def _item_ship_day(slug: str, it: dict) -> date | None:
    """台北日曆出貨日：published_at／uploaded_at／slug 前綴。"""
    yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
    for key in ("published_at", "uploaded_at"):
        d = _parse_day(str(yt.get(key) or ""))
        if d:
            return d
    rec = it.get("receipt") if isinstance(it.get("receipt"), dict) else {}
    d = _parse_day(str(rec.get("uploaded_at") or ""))
    if d:
        return d
    m = _SLUG_DAY_RE.match(str(slug or ""))
    if m:
        try:
            return date.fromisoformat(m.group(1))
        except ValueError:
            return None
    return None


def _vid_to_slugs(cat: dict, *, ship_days: frozenset[date] | None = None) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for slug, it in (cat.get("items") or {}).items():
        if not isinstance(it, dict):
            continue
        if ship_days is not None:
            day = _item_ship_day(str(slug), it)
            if day not in ship_days:
                continue
        vid = ((it.get("youtube") or {}).get("video_id") or "").strip()
        if not vid or vid == "—":
            continue
        out.setdefault(vid, []).append(slug)
    return out


def refresh(
    *,
    dry_run: bool = False,
    today_only: bool = False,
    ship_days: frozenset[date] | None = None,
) -> dict[str, int]:
    """回傳計數：queried／changed／missing／same。

    today_only＝只打台北「今天」出貨（產線管理加速｜其餘用 DB）。
    ship_days＝指定台北出貨日集合（產品管理今昨窗等）。
    """
    if today_only and ship_days is None:
        ship_days = frozenset({datetime.now(LOCAL_TZ).date()})
    stats = {"queried": 0, "changed": 0, "same": 0, "deleted": 0, "skipped": 0}
    cat = load_catalog()
    mapping = _vid_to_slugs(cat, ship_days=ship_days)
    if ship_days is not None:
        days_s = ",".join(sorted(d.isoformat() for d in ship_days))
        print(f"[online] ship_days｜台北{days_s}｜ids={len(mapping)}", flush=True)
    if not mapping:
        scope = f"ship_days={','.join(sorted(d.isoformat() for d in ship_days))}" if ship_days else "全庫"
        print(f"[online] 無 video_id 可查（{scope}）", flush=True)
        return stats

    yt = _yt_service()
    if yt is None:
        stats["skipped"] = len(mapping)
        return stats

    ids = list(mapping.keys())
    live: dict[str, dict] = {}
    api_complete = True
    for i in range(0, len(ids), 50):
        chunk = ids[i : i + 50]
        try:
            resp = (
                yt.videos()
                .list(part="snippet,status,statistics", id=",".join(chunk))
                .execute()
            )
        except Exception as e:
            print(f"[online] API 失敗：{type(e).__name__}: {e}", flush=True)
            print("[online] 中止：不推斷 deleted（避免誤殺）", flush=True)
            stats["skipped"] = len(ids) - len(live)
            api_complete = False
            break
        for it in resp.get("items") or []:
            vid = it.get("id") or ""
            priv = ((it.get("status") or {}).get("privacyStatus") or "").strip()
            snip = it.get("snippet") or {}
            title = (snip.get("title") or "").strip() or None
            # Studio「日期」正本＝publishedAt（非 studio_synced_at）
            published_at = (snip.get("publishedAt") or "").strip() or None
            st = it.get("statistics") or {}

            def _i(key: str) -> int | None:
                raw = st.get(key)
                if raw is None or raw == "":
                    return None
                try:
                    return int(raw)
                except (TypeError, ValueError):
                    return None

            live[vid] = {
                "privacy": priv or None,
                "title": title,
                "published_at": published_at,
                "stats": {
                    "view_count": _i("viewCount"),
                    "like_count": _i("likeCount"),
                    "comment_count": _i("commentCount"),
                    "source": "data_api",
                },
            }

    found = set(live.keys())
    missing = [vid for vid in ids if vid not in found]

    # 記憶體對帳（禁逐集 load／save；寫庫＝整批一次）
    work = load_catalog()
    items = work.setdefault("items", {})

    def _item(slug: str) -> dict:
        raw = items.get(slug)
        if isinstance(raw, dict):
            return raw
        return empty_item(slug)

    # —— 誤殺熔斷（硬）——
    # 只統計「庫內尚非 deleted、這次卻要改成 deleted」＝真正會傷庫的量
    would_new_delete = 0
    for vid in missing:
        for slug in mapping[vid]:
            cur = ((_item(slug).get("youtube") or {}).get("privacy") or "").strip()
            if cur != "deleted":
                would_new_delete += 1
                break
    # 門檻：絕對 >3 或佔總 id >15%（取較大）
    delete_cap = max(3, int(len(ids) * 0.15 + 0.999))
    allow_deleted = True
    if not api_complete:
        allow_deleted = False
        print("[online] 熔斷：API 不完整 → 禁寫 deleted", flush=True)
    elif not found and ids:
        # 成功 HTTP 但整批空 items＝幾乎必為授權／API 異常，不是全頻道刪光
        allow_deleted = False
        print(
            f"[online] 熔斷：回包 0/{len(ids)} → 禁寫 deleted（疑 scopes／API）",
            flush=True,
        )
    elif would_new_delete > delete_cap:
        allow_deleted = False
        print(
            f"[online] 熔斷：擬新標 deleted={would_new_delete}＞門檻{delete_cap} "
            f"（id={len(ids)}）→ 整批不寫刪；請人工核對 Studio",
            flush=True,
        )

    dirty = False
    for vid, slugs in mapping.items():
        if vid not in found:
            if not allow_deleted:
                stats["skipped"] += 1
                continue
            # 完整成功回包仍無此 id＝Studio 已刪（或錯 id）
            stats["queried"] += 1
            stats["deleted"] += 1
            print(f"[online] deleted｜{vid}｜{','.join(slugs)}", flush=True)
            for slug in slugs:
                item = _item(slug)
                cur = ((item.get("youtube") or {}).get("privacy") or "").strip()
                if cur != "deleted":
                    stats["changed"] += 1
                    print(
                        f"[online] {slug}｜{vid}｜{cur or '—'}→deleted",
                        flush=True,
                    )
                else:
                    stats["same"] += 1
                if dry_run:
                    continue
                apply_studio_to_item(
                    item,
                    video_id=vid,
                    privacy="deleted",
                    upload_status="deleted",
                    stage="deleted",
                    stats={
                        "view_count": None,
                        "like_count": None,
                        "comment_count": None,
                        "source": "deleted",
                    },
                )
                items[slug] = item
                dirty = True
            continue
        stats["queried"] += 1
        info = live[vid]
        for slug in slugs:
            item = _item(slug)
            cur = ((item.get("youtube") or {}).get("privacy") or "").strip()
            cur_stage = (item.get("stage") or "").strip()
            new_priv = info.get("privacy") or ""
            st_info = info.get("stats") or {}
            views = st_info.get("view_count")
            # 誤標 deleted 後線上仍在 → 恢復 uploaded
            restore = cur_stage == "deleted" or cur == "deleted"
            if cur != new_priv or restore:
                stats["changed"] += 1
                print(
                    f"[online] {slug}｜{vid}｜{cur or '—'}→{new_priv or '—'}｜"
                    f"views={views if views is not None else '—'}"
                    f"{'｜restore' if restore else ''}",
                    flush=True,
                )
            else:
                stats["same"] += 1
                print(
                    f"[online] {slug}｜{vid}｜views={views if views is not None else '—'}",
                    flush=True,
                )
            if dry_run:
                continue
            apply_studio_to_item(
                item,
                video_id=vid,
                privacy=new_priv or None,
                title=info.get("title"),
                upload_status="uploaded",
                stage="uploaded" if restore else None,
                stats=st_info,
                published_at=info.get("published_at"),
            )
            items[slug] = item
            dirty = True
    if dirty and not dry_run:
        # save_catalog 內建 prune_stale_queue（勿把 uploaded／.queue_done 幽靈寫回 queue[]）
        save_catalog(work)
        print("[online] wrote WEEK_CATALOG batch=1", flush=True)
    print(
        f"[online] queried={stats['queried']} changed={stats['changed']} "
        f"same={stats['same']} deleted={stats['deleted']} skipped={stats['skipped']} "
        f"allow_deleted={int(allow_deleted)}",
        flush=True,
    )
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description="線上 Studio 刷新工人")
    ap.add_argument("--dry-run", action="store_true", help="只印差，不寫庫")
    ap.add_argument(
        "--today",
        action="store_true",
        help="只刷台北今天出貨（其餘沿用 DB｜產線管理加速）",
    )
    ap.add_argument(
        "--thumbs-only",
        action="store_true",
        help="只跑封面 CDN 重驗（不打 Data API）",
    )
    args = ap.parse_args()
    if args.thumbs_only:
        refresh_pending_thumbs(dry_run=args.dry_run)
        return
    ensure_yt_python(label="online", fatal=False)
    if not CLIENT.is_file() and not TOKEN_ANALYTICS.is_file() and not TOKEN_UPLOAD.is_file():
        print(
            f"[online] skip：缺 secrets（放 {SECRETS.relative_to(OPS.parent)}）",
            flush=True,
        )
    else:
        refresh(dry_run=args.dry_run, today_only=bool(args.today))
    if not args.today:
        refresh_pending_thumbs(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
