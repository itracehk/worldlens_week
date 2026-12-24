#!/usr/bin/env python3
"""頻道訂閱／YPP／受眾特徵工人（粗活｜禁叫 AI 逐步查 Studio）。

Data API channels.list(mine) → subscriberCount／viewCount／videoCount。
YPP：Data API **無**正式欄位；改試 YouTube Analytics estimatedRevenue
（有數列＝至少曾／可讀收益；403／無授權＝未開或 token 看不到）。
受眾：Analytics country／ageGroup／gender（近 28 日｜對齊 Studio 受眾特徵）。

寫入 WEEK_CATALOG.channel.youtube_live（管家 register_channel 會保留）。

用法：
  python3 ops/system/channel_status_refresh.py
  python3 ops/system/channel_status_refresh.py --dry-run
"""
from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

from _paths import SYSTEM, OPS, OUT  # noqa: E402
from secrets_env import secrets_root  # noqa: E402
SECRETS = secrets_root(OPS)
TOKEN_UPLOAD = SECRETS / "token.json"
TOKEN_ANALYTICS = SECRETS / "token_analytics.json"
_AUTH_HINT = (
    "請重授權 Analytics："
    "python3 ops/system/youtube_analytics.py --auth"
    "（需 youtube.readonly + yt-analytics.readonly；勿用 upload token）"
)
_READONLY = "https://www.googleapis.com/auth/youtube.readonly"
_last_token_diag: str | None = None

from _paths import setup; setup()
from flash_manifest import load_catalog, save_catalog  # noqa: E402


def _creds(path: Path, need_scopes: list[str] | None = None):
    global _last_token_diag
    if not path.is_file():
        if path == TOKEN_ANALYTICS:
            _last_token_diag = f"缺 {path.name}｜{_AUTH_HINT}"
        return None
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
    except ImportError as e:
        print(f"[channel] skip：缺套件（{e}）", flush=True)
        return None
    try:
        creds = Credentials.from_authorized_user_file(str(path))
        if need_scopes and not set(need_scopes).issubset(set(creds.scopes or [])):
            if path == TOKEN_UPLOAD:
                _last_token_diag = (
                    f"{path.name} 僅 upload 權限｜channels.list 需 {_AUTH_HINT}"
                )
            else:
                _last_token_diag = f"{path.name} scope 不足"
            return None
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            path.write_text(creds.to_json(), encoding="utf-8")
            path.chmod(0o600)
        if creds.valid:
            return creds
        _last_token_diag = f"{path.name} 無效"
        return None
    except Exception as e:
        msg = f"{path.name}：{type(e).__name__}: {e}"
        print(f"[channel] token {msg}", flush=True)
        if "invalid_grant" in str(e).lower():
            _last_token_diag = f"Analytics token 失效｜{_AUTH_HINT}"
        else:
            _last_token_diag = msg
        return None


def _yt_service():
    from googleapiclient.discovery import build

    # 硬：頻道／訂閱＝analytics token（含 youtube.readonly）；禁 fallback upload-only
    creds = _creds(TOKEN_ANALYTICS, [_READONLY])
    if creds is None:
        return None, None
    return build("youtube", "v3", credentials=creds), TOKEN_ANALYTICS.name


def _channel_error_message(live: dict | None = None) -> str:
    if isinstance(live, dict) and live.get("error"):
        return str(live["error"])
    if _last_token_diag:
        return _last_token_diag
    return f"channels.list 失敗｜{_AUTH_HINT}"


def _ya_service():
    from googleapiclient.discovery import build

    scopes = ["https://www.googleapis.com/auth/yt-analytics.readonly"]
    creds = _creds(TOKEN_ANALYTICS, scopes)
    if creds is None:
        return None
    return build("youtubeAnalytics", "v2", credentials=creds)


def fetch_channel_live() -> dict:
    yt, tok = _yt_service()
    if yt is None:
        return {
            "ok": False,
            "error": _channel_error_message(),
        }
    try:
        resp = (
            yt.channels()
            .list(mine=True, part="snippet,statistics,status,contentDetails")
            .execute()
        )
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}", "token": tok}
    items = resp.get("items") or []
    if not items:
        return {"ok": False, "error": "channels.list 無 mine 結果", "token": tok}
    it = items[0]
    sn = it.get("snippet") or {}
    st = it.get("statistics") or {}
    status = it.get("status") or {}

    def _i(key: str) -> int | None:
        raw = st.get(key)
        if raw is None or raw == "":
            return None
        try:
            return int(raw)
        except (TypeError, ValueError):
            return None

    return {
        "ok": True,
        "token": tok,
        "channel_id": it.get("id"),
        "title": sn.get("title"),
        "custom_url": sn.get("customUrl"),
        "published_at": sn.get("publishedAt"),
        "subscriber_count": _i("subscriberCount"),
        "hidden_subscriber_count": bool(st.get("hiddenSubscriberCount")),
        "view_count": _i("viewCount"),
        "video_count": _i("videoCount"),
        "privacy_status": status.get("privacyStatus"),
        "is_linked": status.get("isLinked"),
        "made_for_kids": status.get("madeForKids"),
        "long_uploads_status": status.get("longUploadsStatus"),
    }


# Studio「受眾特徵」常見國碼（其餘顯示 ISO）
_COUNTRY_ZH = {
    "TW": "台灣",
    "US": "美國",
    "HK": "香港",
    "SG": "新加坡",
    "MY": "馬來西亞",
    "CA": "加拿大",
    "CN": "中國",
    "JP": "日本",
    "GB": "英國",
    "AU": "澳洲",
    "KR": "韓國",
    "DE": "德國",
    "FR": "法國",
    "VN": "越南",
    "TH": "泰國",
    "PH": "菲律賓",
    "ID": "印尼",
    "IN": "印度",
    "MO": "澳門",
    "NZ": "紐西蘭",
}
_AGE_ZH = {
    "age13-17": "13–17 歲",
    "age18-24": "18–24 歲",
    "age25-34": "25–34 歲",
    "age35-44": "35–44 歲",
    "age45-54": "45–54 歲",
    "age55-64": "55–64 歲",
    "age65-": "65 歲以上",
}
_GENDER_ZH = {
    "female": "女性",
    "male": "男性",
    "userSpecified": "由使用者指定",
}
_DEVICE_ZH = {
    "MOBILE": "手機",
    "TABLET": "平板",
    "DESKTOP": "桌面",
    "TV": "電視",
    "GAME_CONSOLE": "遊戲機",
    "UNKNOWN": "未知",
}
_TRAFFIC_ZH = {
    "SHORTS": "Shorts 餵",
    "YT_SEARCH": "搜尋",
    "YT_CHANNEL": "頻道頁",
    "YT_OTHER_PAGE": "站內其他",
    "NO_LINK_OTHER": "無連結／其他",
    "SUBSCRIBER": "訂閱通知",
    "EXT_URL": "站外連結",
    "RELATED_VIDEO": "相關影片",
    "PLAYLIST": "播放清單",
    "NOTIFICATION": "通知",
    "END_SCREEN": "結束畫面",
    "HASHTAGS": "Hashtag",
}
_SUB_ZH = {
    "SUBSCRIBED": "已訂閱",
    "UNSUBSCRIBED": "未訂閱",
}


def fetch_audience(*, window_days: int = 28, top_countries: int = 5) -> dict:
    """頻道受眾特徵（對齊 Studio 成效洞察→受眾｜近 N 日）。

    country＝views→占比；ageGroup／gender＝viewerPercentage。
    """
    ya = _ya_service()
    if ya is None:
        return {
            "ok": False,
            "error": "缺 token_analytics.json（yt-analytics.readonly）",
            "window_days": window_days,
        }
    end = date.today()
    start = end - timedelta(days=max(1, int(window_days)))
    start_s, end_s = start.isoformat(), end.isoformat()
    out: dict = {
        "ok": True,
        "window_days": window_days,
        "start": start_s,
        "end": end_s,
        "countries": [],
        "age_groups": [],
        "genders": [],
    }

    def _query(dimensions: str, metrics: str, *, sort: str | None = None, max_results: int = 25):
        kw: dict = {
            "ids": "channel==MINE",
            "startDate": start_s,
            "endDate": end_s,
            "metrics": metrics,
            "dimensions": dimensions,
            "maxResults": max_results,
        }
        if sort:
            kw["sort"] = sort
        return ya.reports().query(**kw).execute()

    try:
        # 分母＝同期頻道總觀看（含無地區標註）；對齊 Studio 熱門地區占比
        total_r = (
            ya.reports()
            .query(
                ids="channel==MINE",
                startDate=start_s,
                endDate=end_s,
                metrics="views",
            )
            .execute()
        )
        total_rows = total_r.get("rows") or [[0]]
        total = float((total_rows[0] or [0])[0] or 0)
        r = _query("country", "views", sort="-views", max_results=25)
        rows = r.get("rows") or []
        attributed = sum(float(row[1] or 0) for row in rows if len(row) >= 2)
        if total <= 0:
            total = attributed
        countries = []
        for row in rows:
            if len(row) < 2:
                continue
            code = str(row[0] or "").strip().upper()
            views = float(row[1] or 0)
            pct = round(100.0 * views / total, 1) if total > 0 else 0.0
            countries.append(
                {
                    "code": code,
                    "label": _COUNTRY_ZH.get(code, code),
                    "views": int(views),
                    "pct": pct,
                }
            )
        out["countries"] = countries[: max(1, int(top_countries))]
        out["country_views_total"] = int(total)
        out["country_views_attributed"] = int(attributed)
    except Exception as e:
        out["ok"] = False
        out["country_error"] = f"{type(e).__name__}: {e}"[:300]

    try:
        r = _query("ageGroup", "viewerPercentage", sort="-viewerPercentage")
        ages = []
        for row in r.get("rows") or []:
            if len(row) < 2:
                continue
            key = str(row[0] or "").strip()
            pct = round(float(row[1] or 0), 1)
            ages.append({"code": key, "label": _AGE_ZH.get(key, key), "pct": pct})
        # 固定年齡序（與 Studio 同）
        order = list(_AGE_ZH.keys())
        ages.sort(key=lambda a: order.index(a["code"]) if a["code"] in order else 99)
        # 補 0% 缺列，畫面才對得上 Studio
        have = {a["code"] for a in ages}
        for key in order:
            if key not in have:
                ages.append({"code": key, "label": _AGE_ZH[key], "pct": 0.0})
        ages.sort(key=lambda a: order.index(a["code"]) if a["code"] in order else 99)
        out["age_groups"] = ages
    except Exception as e:
        out["ok"] = False
        out["age_error"] = f"{type(e).__name__}: {e}"[:300]

    try:
        r = _query("gender", "viewerPercentage", sort="-viewerPercentage")
        genders = []
        for row in r.get("rows") or []:
            if len(row) < 2:
                continue
            key = str(row[0] or "").strip()
            pct = round(float(row[1] or 0), 1)
            genders.append(
                {"code": key, "label": _GENDER_ZH.get(key, key), "pct": pct}
            )
        g_order = list(_GENDER_ZH.keys())
        have = {g["code"] for g in genders}
        for key in g_order:
            if key not in have:
                genders.append({"code": key, "label": _GENDER_ZH[key], "pct": 0.0})
        genders.sort(key=lambda g: g_order.index(g["code"]) if g["code"] in g_order else 99)
        out["genders"] = genders
    except Exception as e:
        out["ok"] = False
        out["gender_error"] = f"{type(e).__name__}: {e}"[:300]

    def _views_share(
        dimensions: str,
        label_map: dict[str, str],
        *,
        top_n: int = 5,
        total_views: float | None = None,
    ) -> list[dict]:
        r = _query(dimensions, "views", sort="-views", max_results=25)
        rows = r.get("rows") or []
        denom = float(total_views or 0)
        if denom <= 0:
            denom = sum(float(row[1] or 0) for row in rows if len(row) >= 2)
        items: list[dict] = []
        for row in rows:
            if len(row) < 2:
                continue
            code = str(row[0] or "").strip()
            views = float(row[1] or 0)
            if views <= 0:
                continue
            pct = round(100.0 * views / denom, 1) if denom > 0 else 0.0
            items.append(
                {
                    "code": code,
                    "label": label_map.get(code, code),
                    "views": int(views),
                    "pct": pct,
                }
            )
        return items[: max(1, int(top_n))]

    period_total = float(out.get("country_views_total") or 0)
    try:
        out["devices"] = _views_share(
            "deviceType", _DEVICE_ZH, top_n=4, total_views=period_total
        )
    except Exception as e:
        out["device_error"] = f"{type(e).__name__}: {e}"[:300]
        out["devices"] = []

    try:
        out["traffic"] = _views_share(
            "insightTrafficSourceType", _TRAFFIC_ZH, top_n=5, total_views=period_total
        )
    except Exception as e:
        out["traffic_error"] = f"{type(e).__name__}: {e}"[:300]
        out["traffic"] = []

    try:
        out["subscribed"] = _views_share(
            "subscribedStatus", _SUB_ZH, top_n=2, total_views=period_total
        )
    except Exception as e:
        out["subscribed_error"] = f"{type(e).__name__}: {e}"[:300]
        out["subscribed"] = []

    if not out.get("countries") and not out.get("age_groups") and not out.get("genders"):
        out["ok"] = False
        if "error" not in out:
            out["error"] = "Analytics 受眾無列（樣本不足或權限）"
    return out


def probe_ypp() -> dict:
    """試探收益指標；非正式 YPP API。"""
    ya = _ya_service()
    if ya is None:
        return {
            "status": "unknown",
            "reason": "缺 token_analytics.json（yt-analytics.readonly）",
            "estimated_revenue_usd": None,
        }
    end = date.today()
    start = end - timedelta(days=28)
    try:
        r = (
            ya.reports()
            .query(
                ids="channel==MINE",
                startDate=start.isoformat(),
                endDate=end.isoformat(),
                metrics="estimatedRevenue,estimatedAdRevenue,monetizedPlaybacks",
            )
            .execute()
        )
    except Exception as e:
        msg = f"{type(e).__name__}: {e}"
        low = msg.lower()
        if any(
            x in low
            for x in (
                "monetiz",
                "forbidden",
                "403",
                "not enabled",
                "insufficient",
                "permission",
            )
        ):
            return {
                "status": "likely_not_ypp_or_no_access",
                "reason": msg[:300],
                "estimated_revenue_usd": None,
                "window_days": 28,
            }
        return {
            "status": "unknown",
            "reason": msg[:300],
            "estimated_revenue_usd": None,
            "window_days": 28,
        }

    rows = r.get("rows") or []
    headers = r.get("columnHeaders") or []
    names = [h.get("name") for h in headers]
    if not rows:
        return {
            "status": "ypp_readable_but_zero_or_empty",
            "reason": "Analytics 可查收益指標但 28 日無列／空",
            "estimated_revenue_usd": 0.0,
            "window_days": 28,
            "metrics": names,
        }
    row = rows[0]
    data = {names[i]: row[i] for i in range(min(len(names), len(row)))}
    rev = data.get("estimatedRevenue")
    try:
        rev_f = float(rev) if rev is not None else None
    except (TypeError, ValueError):
        rev_f = None
    return {
        "status": "ypp_metrics_readable",
        "reason": "Analytics estimatedRevenue 可讀（通常已入 YPP／有收益權限）",
        "estimated_revenue_usd": rev_f,
        "estimated_ad_revenue_usd": _f(data.get("estimatedAdRevenue")),
        "monetized_playbacks": _f(data.get("monetizedPlaybacks")),
        "window_days": 28,
        "metrics": names,
    }


def _f(v):
    if v is None:
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def ypp_gate_note(subs: int | None) -> dict:
    """公開門檻備註（非正式審核結果）。"""
    # Shorts 常見：1000 訂閱 + 90 天 1000 萬 Shorts 觀看
    return {
        "classic_or_shorts_subs_threshold": 1000,
        "shorts_views_90d_threshold": 10_000_000,
        "subscriber_count": subs,
        "subs_gap": None if subs is None else max(0, 1000 - subs),
        "note": "門檻以 YouTube 當時官方為準；本工人不代替 Studio 申請狀態",
    }


def refresh(*, dry_run: bool = False, emit_report: bool = False) -> dict:
    """即時拉訂閱／頻道統計寫入 FLASH.channel.youtube_live。

    硬：數字正本＝YouTube Data API（本機當下）；禁靠 Dropbox 衝突副本／舊庫。
    emit_report＝False 給管家／投資人寄前（避免再觸發全景寫庫競態）。
    """
    live = fetch_channel_live()
    ch_err = _channel_error_message(live if not live.get("ok") else None)
    ypp = (
        probe_ypp()
        if live.get("ok")
        else {
            "status": "skipped",
            "reason": ch_err,
            "estimated_revenue_usd": None,
        }
    )
    audience = fetch_audience() if live.get("ok") else {
        "ok": False,
        "error": ch_err,
        "window_days": 28,
    }
    gate = ypp_gate_note(live.get("subscriber_count") if live.get("ok") else None)

    from datetime import datetime, timezone

    payload = {
        "synced_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "channel": live,
        "ypp_probe": ypp,
        "ypp_gate": gate,
        "audience": audience,
    }

    print("[channel] ——— 訂閱／頻道 ———", flush=True)
    if live.get("ok"):
        print(
            f"  title={live.get('title')} id={live.get('channel_id')} "
            f"url={live.get('custom_url')}",
            flush=True,
        )
        print(
            f"  subscribers={live.get('subscriber_count')} "
            f"hidden={live.get('hidden_subscriber_count')} "
            f"views={live.get('view_count')} videos={live.get('video_count')}",
            flush=True,
        )
    else:
        print(f"  FAIL {live.get('error')}", flush=True)

    print("[channel] ——— YPP 試探 ———", flush=True)
    print(f"  status={ypp.get('status')}", flush=True)
    print(f"  reason={ypp.get('reason')}", flush=True)
    if ypp.get("estimated_revenue_usd") is not None:
        print(
            f"  estimatedRevenue_28d_usd={ypp.get('estimated_revenue_usd')}",
            flush=True,
        )
    print(
        f"  subs_gap_to_1000={gate.get('subs_gap')} "
        f"(threshold_subs={gate.get('classic_or_shorts_subs_threshold')})",
        flush=True,
    )

    print("[channel] ——— 受眾特徵（近28日）———", flush=True)
    if audience.get("ok"):
        top_c = "／".join(
            f"{c.get('label')} {c.get('pct')}%"
            for c in (audience.get("countries") or [])[:3]
        ) or "—"
        top_a = max(
            (audience.get("age_groups") or []) or [{"pct": 0}],
            key=lambda a: float(a.get("pct") or 0),
        )
        if float(top_a.get("pct") or 0) <= 0:
            top_a = None
        top_g = next(
            (
                g
                for g in sorted(
                    audience.get("genders") or [],
                    key=lambda x: float(x.get("pct") or 0),
                    reverse=True,
                )
            ),
            None,
        )
        print(f"  countries={top_c}", flush=True)
        if top_a:
            print(f"  age_top={top_a.get('label')} {top_a.get('pct')}%", flush=True)
        if top_g:
            print(f"  gender_top={top_g.get('label')} {top_g.get('pct')}%", flush=True)
    else:
        print(
            f"  FAIL {audience.get('error') or audience.get('country_error') or audience.get('age_error') or audience.get('gender_error')}",
            flush=True,
        )

    out = {
        "ok": bool(live.get("ok")),
        "subscriber_count": live.get("subscriber_count"),
        "view_count": live.get("view_count"),
        "video_count": live.get("video_count"),
        "synced_at": payload["synced_at"],
        "ypp_status": ypp.get("status"),
        "audience_ok": bool(audience.get("ok")),
    }
    if dry_run:
        print("[channel] dry-run：不寫庫", flush=True)
        return out

    cat = load_catalog()
    ch = dict(cat.get("channel") or {})
    ch["youtube_live"] = payload
    cat["channel"] = ch
    save_catalog(cat)
    print("[channel] 已寫 WEEK_CATALOG.channel.youtube_live（API 即時）", flush=True)

    if emit_report:
        try:
            from catalog_report_emit import emit  # type: ignore

            emit(
                host="MBP",
                action="channel_status",
                slug="channel",
                note=(
                    f"subs={live.get('subscriber_count')} "
                    f"ypp={ypp.get('status')} "
                    f"views_ch={live.get('view_count')}"
                ),
            )
        except Exception as e:
            print(f"[channel] emit skip：{type(e).__name__}: {e}", flush=True)

    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="頻道訂閱／YPP 試探工人")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument(
        "--emit",
        action="store_true",
        help="寫庫後 emit 報表（CLI 可選；管家／投資人寄前勿開）",
    )
    args = ap.parse_args()
    out = refresh(dry_run=bool(args.dry_run), emit_report=bool(args.emit))
    return 0 if out.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
