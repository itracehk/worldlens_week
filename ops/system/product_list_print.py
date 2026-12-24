#!/usr/bin/env python3
"""【已撤｜2026-11-29】產品管理報告｜見 ops/PRODUCT_STATUS.off。

原關注：
  產品開發＝門牌／文件包／工人／DB 齊備度（在線／軟下線）
  成效＝各線庫 youtube.stats（**預設只讀 DB**）｜線上刷＝**同步線上數據**（管家）或本工人 `--online`
  日窗＝**最近 7 天 public**（台北日曆日｜出貨戳＝upload_history｜禁僅信 published_at）
  按人名＝**近4週**（週一～日｜中文名｜剔刪除／下架）
  受眾＝頻道 youtube_live.audience（地區／年齡／性別／裝置／流量／訂閱｜近28日）
  目標對象畫像＝設計（CONTENT_DIRECTION）× 實際（audience）固定卡

≠ 產線管理（工廠／cron／queue）｜產品成效＝本報表（reports/PRODUCT_STATUS.html）
受眾＝「同步線上數據」／channel_status；本庫累計成效仍用 DB。

硬｜口令「產品管理」＝**每次必**寫 PRODUCT_STATUS.html（Opera＋寄 PM）＋event_log＋管家寄 PM（失敗 exit 1）。

用法：
  python3 ops/system/product_list_print.py          # DB 成效＋HTML＋Opera＋寄 PM（$0 YT API）
  python3 ops/system/product_list_print.py --online # 另刷近7日出貨 videos.list（吃配額）
  python3 ops/system/product_list_print.py --no-open
  python3 ops/system/product_list_print.py --no-steward-send  # 除錯｜禁常態
  python3 ops/system/product_list_print.py --json
  python3 ops/system/product_list_print.py --online-only
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from _paths import OPS, OUT, SYSTEM  # noqa: E402
from reports_http_nav import nav_bar, nav_bar_css  # noqa: E402
from reports_layout import (  # noqa: E402
    PRODUCT_STATUS,
    PRODUCT_STATUS_REL,
    PRODUCT_STATUS_SHARE_URL,
)
from _paths import setup

setup()

CATALOG = OPS / "template" / "FLASH" / "WEEK_CATALOG.json"
STATUS_HTML = PRODUCT_STATUS
PRODUCT_STATUS_OFF = OUT / "ops" / "PRODUCT_STATUS.off"
LOCAL_TZ = ZoneInfo("Asia/Taipei")
PURPOSE = "產品管理：產品開發＋成效＋受眾（近7天 public＋近4週按人名＋目標畫像＋地區／年齡／性別｜DB｜剔刪除／下架）"
# 日窗鍵序（台北日曆｜只 public）
DAY_ROLLING_N = 7
DAY_WINDOWS = tuple(f"d{i}" for i in range(DAY_ROLLING_N))


def _day_window_label(offset: int, target: date) -> str:
    if offset == 0:
        return "今天 public"
    if offset == 1:
        return "昨天 public"
    return f"{target.strftime('%m-%d')} public"


def _rollup_day_windows(windows: dict[str, Any], *, n: int = DAY_ROLLING_N) -> dict[str, int]:
    total_n = total_views = total_likes = total_zero = 0
    for i in range(n):
        w = windows.get(f"d{i}") or {}
        total_n += int(w.get("n") or 0)
        total_views += int(w.get("views") or 0)
        total_likes += int(w.get("likes") or 0)
        total_zero += int(w.get("zero_n") or 0)
    return {
        "n": total_n,
        "views": total_views,
        "likes": total_likes,
        "zero_n": total_zero,
        "avg_views": round(total_views / total_n, 1) if total_n else 0,
    }
EFFECT_NOTE_DB = (
    "數字＝庫內 stats｜未本輪打 YT｜要最新 Views→口令「同步線上數據」或 --online"
    "｜日窗＝最近7天 public"
)
EFFECT_NOTE_ONLINE = "數字＝本輪近7日出貨線上刷＋庫｜日窗＝最近7天 public"

# 按人名週窗（週一起｜不含跨窗｜近4週）
NAME_ROLLING_W = 4
NAME_WINDOWS = tuple(f"w{i}" for i in range(NAME_ROLLING_W))
NAME_WEEK_SHORT = ("本週", "上一週", "上2週", "上3週")


def _name_week_label(offset: int) -> str:
    if offset < len(NAME_WEEK_SHORT):
        return NAME_WEEK_SHORT[offset]
    return f"上{offset}週"
# 目標對象（設計正本＝docs/CONTENT_DIRECTION.md｜禁進口播）
TARGET_PERSONA = {
    "canon": "docs/CONTENT_DIRECTION.md",
    "who": "普通大眾／偏被帳單與上班工具卡住的路人——非老闆、非分析師、非內行",
    "need": "體面國際腔講王者皮底下錢／權／色；情緒＝羨慕＋妒＋恨；收穫＝理解→學習→利用",
    "scene": "Shorts 情緒安慰場（非專業分析台）",
    "not": "真專業資訊優勢／投行課／小報標題黨",
}
_ZH_NAME_RE = re.compile(r"^([\u4e00-\u9fff·．.、]+)")
_META_TITLE_RE = re.compile(r"^#\s*([^\｜|/#]+)")
_META_ALIAS_RE = re.compile(r"別名[：:＊*\s]*[*＊]*\s*([^\｜|/]+)")


def load_product_codes() -> dict[str, Any]:
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    pc = data.get("product_codes")
    if not isinstance(pc, dict):
        raise SystemExit("WEEK_CATALOG.product_codes missing")
    items = pc.get("items")
    if not isinstance(items, list) or not items:
        raise SystemExit("WEEK_CATALOG.product_codes.items empty")
    return pc


def _short_audience_error(err: str) -> str:
    s = (err or "").strip()
    low = s.lower()
    if "invalid_grant" in low:
        return "Analytics token 失效｜請 youtube_analytics.py --auth"
    if "insufficient" in low and ("scope" in low or "permission" in low):
        return "OAuth 權限不足｜需 youtube.readonly（Analytics 授權）"
    if "channel list 失敗" in s:
        return "頻道 API 失敗｜先 Analytics 授權再「同步線上數據」"
    if s.startswith("HttpError"):
        if "403" in s:
            return "YouTube channels.list 403｜Analytics token 權限不足或失效"
        return "YouTube API 錯誤｜見同步線上數據 log"
    return s[:200] if len(s) > 200 else s


def load_audience() -> dict[str, Any]:
    """讀 FLASH.channel.youtube_live.audience（同步線上數據／channel_status 寫入）。"""
    try:
        data = json.loads(CATALOG.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"ok": False, "error": "WEEK_CATALOG 讀取失敗"}
    ch = data.get("channel") if isinstance(data.get("channel"), dict) else {}
    live = ch.get("youtube_live") if isinstance(ch.get("youtube_live"), dict) else {}
    aud = live.get("audience") if isinstance(live.get("audience"), dict) else None
    if not aud:
        return {
            "ok": False,
            "error": "尚無受眾｜請跑「同步線上數據」",
            "synced_at": live.get("synced_at"),
        }
    out = dict(aud)
    out.setdefault("synced_at", live.get("synced_at"))
    if not out.get("ok"):
        ch = live.get("channel") if isinstance(live.get("channel"), dict) else {}
        ch_err = str(ch.get("error") or "").strip()
        err = str(out.get("error") or "").strip()
        if ch_err and err in ("channel list 失敗", "channels.list 失敗"):
            out["error"] = ch_err
        elif ch_err and not err:
            out["error"] = ch_err
        out["error"] = _short_audience_error(str(out.get("error") or ""))
    return out


def _top_bits(items: list[dict[str, Any]] | None, *, n: int = 3, min_pct: float = 0.0) -> str:
    kept = [
        it
        for it in (items or [])
        if float(it.get("pct") or 0) > min_pct
    ]
    if not kept:
        return "—"
    return "／".join(
        f"{it.get('label')} {float(it.get('pct') or 0):.1f}%" for it in kept[:n]
    )


def build_persona(aud: dict[str, Any] | None) -> dict[str, Any]:
    """目標對象固定卡：設計（CONTENT_DIRECTION）× 實際（youtube_live.audience）。"""
    target = dict(TARGET_PERSONA)
    aud = aud if isinstance(aud, dict) else {}
    actual: dict[str, Any] = {
        "ok": bool(aud.get("ok")),
        "window_days": aud.get("window_days") or 28,
        "start": aud.get("start"),
        "end": aud.get("end"),
        "synced_at": aud.get("synced_at"),
        "geo": _top_bits(aud.get("countries"), n=3),
        "age": _top_bits(aud.get("age_groups"), n=3),
        "gender": _top_bits(aud.get("genders"), n=2),
        "device": _top_bits(aud.get("devices"), n=2),
        "traffic": _top_bits(aud.get("traffic"), n=2),
        "subscribed": _top_bits(aud.get("subscribed"), n=2),
        "error": aud.get("error"),
    }
    if not actual["ok"]:
        err_l = str(actual.get("error") or "").lower()
        if "invalid_grant" in err_l or "token_analytics" in err_l or "analytics token" in err_l:
            align = (
                "Analytics OAuth 失效｜本機 "
                "`python3 ops/system/youtube_analytics.py --auth` "
                "→「同步線上數據」→「產品管理」"
            )
        elif (
            "insufficient" in err_l
            or "upload 僅" in err_l
            or "403" in err_l
            or "readonly" in err_l
            or "oauth" in err_l
        ):
            align = (
                "受眾需 youtube.readonly｜勿用 upload token｜"
                "`youtube_analytics.py --auth` 後再同步"
            )
        else:
            align = "實際受眾尚未入庫｜跑「同步線上數據」後再對齊"
    else:
        age55 = sum(
            float(a.get("pct") or 0)
            for a in (aud.get("age_groups") or [])
            if str(a.get("code") or "") in ("age55-64", "age65-")
        )
        unsub = next(
            (
                float(s.get("pct") or 0)
                for s in (aud.get("subscribed") or [])
                if str(s.get("code") or "").upper() == "UNSUBSCRIBED"
            ),
            None,
        )
        shorts = next(
            (
                float(t.get("pct") or 0)
                for t in (aud.get("traffic") or [])
                if str(t.get("code") or "").upper() == "SHORTS"
            ),
            None,
        )
        bits = ["設計＝普通人路人視角"]
        bits.append("現況＝華語偏年長" if age55 >= 50 else "現況＝年齡層尚分散")
        if unsub is not None and unsub >= 80:
            bits.append("幾乎未訂閱")
        if shorts is not None and shorts >= 70:
            bits.append("Shorts 餵為主")
        bits.append("情緒向仍對得上；若要拉 25–44 須另開成長實驗")
        align = "；".join(bits)
    return {"target": target, "actual": actual, "align": align}


def _abs(raw: str | None) -> Path | None:
    raw = (raw or "").strip()
    if not raw:
        return None
    p = Path(raw)
    return p if p.is_absolute() else (OUT / p)


def _rel(p: Path | None) -> str:
    if p is None:
        return "—"
    try:
        return p.relative_to(OUT).as_posix()
    except ValueError:
        return str(p)


def _iter_catalog_items(db_path: Path | None) -> list[tuple[str, dict[str, Any]]]:
    if db_path is None or not db_path.is_file():
        return []
    try:
        data = json.loads(db_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    raw = data.get("items")
    if isinstance(raw, dict):
        return [(str(k), v) for k, v in raw.items() if isinstance(v, dict)]
    if isinstance(raw, list):
        out: list[tuple[str, dict[str, Any]]] = []
        for v in raw:
            if isinstance(v, dict):
                out.append((str(v.get("run") or ""), v))
        return out
    return []


def _parse_dt(ts: str) -> datetime | None:
    s = (ts or "").strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _fmt_ship(ts: str) -> str:
    dt = _parse_dt(ts)
    if not dt:
        return (ts or "—")[:16] or "—"
    return dt.astimezone(LOCAL_TZ).strftime("%m-%d %H:%M +0800")


def _n(v: Any) -> int:
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def _stats_of(item: dict[str, Any]) -> dict[str, int]:
    yt = item.get("youtube") if isinstance(item.get("youtube"), dict) else {}
    st = yt.get("stats") if isinstance(yt.get("stats"), dict) else {}
    views = st.get("view_count")
    if views is None:
        views = st.get("views")
    likes = st.get("like_count")
    if likes is None:
        likes = st.get("likes")
    comments = st.get("comment_count")
    if comments is None:
        comments = st.get("comments")
    return {
        "views": _n(views),
        "likes": _n(likes),
        "comments": _n(comments),
    }


def _flash_upload_at(it: dict[str, Any]) -> str:
    """首次／本片上載時間（禁 studio_synced_at／item.updated_at）。"""
    yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
    vid = str(yt.get("video_id") or "").strip()
    hist = it.get("upload_history") if isinstance(it.get("upload_history"), list) else []
    row: dict[str, Any] | None = None
    for h in hist:
        if isinstance(h, dict) and (not vid or str(h.get("video_id") or "").strip() == vid):
            row = h
            break
    if row is None and hist and isinstance(hist[-1], dict):
        row = hist[-1]
    if row:
        rec = row.get("receipt") if isinstance(row.get("receipt"), dict) else {}
        ts = str(row.get("recorded_at") or rec.get("uploaded_at") or "").strip()
        if ts:
            return ts
    return str(yt.get("published_at") or yt.get("uploaded_at") or "").strip()


def _public_at(it: dict[str, Any]) -> str:
    """public 上架戳；非 public 空白。禁同步戳。"""
    yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
    if str(yt.get("privacy") or "").strip().lower() != "public":
        return ""
    pub = str(yt.get("published_at") or "").strip()
    if pub:
        return pub
    return _flash_upload_at(it)


def _week_ship_at(it: dict[str, Any]) -> str:
    yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
    return str(
        yt.get("uploaded_at")
        or yt.get("published_at")
        or yt.get("privacy_synced_at")
        or ""
    ).strip()


def _ship_at(it: dict[str, Any], *, kind: str) -> str:
    if kind == "week":
        return _week_ship_at(it) or _flash_upload_at(it)
    # 日窗／7日日圖＝實際上載日（upload_history）；禁僅信 studio published_at（可早於本輪出貨）
    up = _flash_upload_at(it)
    if up:
        return up
    return _public_at(it)


def _title_of(it: dict[str, Any]) -> str:
    yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
    t = str(yt.get("title") or "").strip()
    if t:
        return t
    return str(it.get("cross_chat") or it.get("run") or "—").strip() or "—"


def _watch_of(it: dict[str, Any]) -> str:
    yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
    w = str(yt.get("watch_uri") or yt.get("watch") or "").strip()
    if w:
        return w
    vid = str(yt.get("video_id") or "").strip()
    return f"https://youtu.be/{vid}" if vid else ""


def _stage_of(item: dict[str, Any]) -> str:
    st = str(item.get("stage") or "").strip()
    if st:
        return st
    status = str(item.get("status") or "").strip()
    if "已上載" in status or "uploaded" in status.lower():
        return "uploaded"
    yt = item.get("youtube") if isinstance(item.get("youtube"), dict) else {}
    if yt.get("video_id"):
        return "uploaded"
    return status or "—"


def _privacy_of(item: dict[str, Any]) -> str:
    yt = item.get("youtube") if isinstance(item.get("youtube"), dict) else {}
    return str(yt.get("privacy") or "").strip().lower()


def _ship_kind(code: str, item: dict[str, Any]) -> str:
    if code == "匯報" or str(item.get("prefix") or "") == "week":
        return "week"
    return "flash"


def _is_removed(it: dict[str, Any]) -> bool:
    """刪除／下架／略過＝剔除成效統計（硬｜2026-11-23）。"""
    st = _stage_of(it).lower()
    if st in ("deleted", "skipped") or st.startswith("deleted"):
        return True
    yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
    up = str(yt.get("upload_status") or "").strip().lower()
    if up in ("deleted", "rejected", "failed", "removed"):
        return True
    # Studio 已刪：有時仍留 video_id 但 privacy 空＋stats 全空且 stage=deleted 已蓋
    return False


def _is_shipped(it: dict[str, Any]) -> bool:
    if _is_removed(it):
        return False
    yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
    st = _stage_of(it)
    return bool(yt.get("video_id")) or st == "uploaded" or st.startswith("匯報｜已上載")


def _person_key(it: dict[str, Any], title: str) -> str:
    """分組鍵：portrait.library_slug＞標題｜前段。"""
    por = it.get("portrait") if isinstance(it.get("portrait"), dict) else {}
    slug = str(por.get("library_slug") or por.get("slug") or "").strip()
    if slug:
        return slug
    head = (title or "").split("｜")[0].strip()
    return head or "—"


@lru_cache(maxsize=256)
def _zh_from_portrait_meta(slug: str) -> str:
    """ops/assets/portraits/<slug>/META.md → 中文名。"""
    if not slug or slug == "—":
        return ""
    meta = OUT / "resources" / "portraits" / slug / "META.md"
    if not meta.is_file():
        return ""
    try:
        text = meta.read_text(encoding="utf-8")
    except OSError:
        return ""
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        m = _META_TITLE_RE.match(s)
        if m:
            name = m.group(1).strip()
            if _ZH_NAME_RE.match(name):
                return _ZH_NAME_RE.match(name).group(1)  # type: ignore[union-attr]
        m2 = _META_ALIAS_RE.search(s)
        if m2:
            alias = m2.group(1).strip().strip("*＊")
            if _ZH_NAME_RE.match(alias):
                return _ZH_NAME_RE.match(alias).group(1)  # type: ignore[union-attr]
        break
    return ""


def _zh_from_title(title: str) -> str:
    """標題前段中文名（例「黃仁勳 Huang｜…」「桑德爾·皮查的一週」）。"""
    head = (title or "").split("｜")[0].strip()
    if not head:
        return ""
    head = re.sub(r"的一週$", "", head).strip()
    # 「中文 Latin」→ 中文
    parts = head.split(None, 1)
    if parts and _ZH_NAME_RE.match(parts[0]):
        return _ZH_NAME_RE.match(parts[0]).group(1)  # type: ignore[union-attr]
    m = _ZH_NAME_RE.match(head)
    return m.group(1) if m else ""


def _person_label(it: dict[str, Any], title: str, key: str) -> str:
    """畫面顯示＝中文名（標題＞META＞slug／前段）。"""
    zh = _zh_from_title(title)
    if zh:
        return zh
    zh = _zh_from_portrait_meta(key)
    if zh:
        return zh
    return key or "—"


def _local_ship_date(ship_at: str) -> date | None:
    dt = _parse_dt(ship_at)
    if not dt:
        return None
    return dt.astimezone(LOCAL_TZ).date()


def _week_monday(d: date) -> date:
    """台北週一為週首。"""
    return d - timedelta(days=d.weekday())


def _episode_row(
    code: str,
    run: str,
    it: dict[str, Any],
    *,
    kind: str,
) -> dict[str, Any] | None:
    if not _is_shipped(it):
        return None
    ship = _ship_at(it, kind=kind)
    if not ship:
        return None
    sc = _stats_of(it)
    yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
    title = _title_of(it)
    key = _person_key(it, title)
    return {
        "product": code,
        "run": str(it.get("run") or run),
        "title": title,
        "person": key,
        "person_label": _person_label(it, title, key),
        "ship_at": ship,
        "ship_label": _fmt_ship(ship),
        "privacy": _privacy_of(it),
        "video_id": str(yt.get("video_id") or "").strip(),
        "watch": _watch_of(it),
        "views": sc["views"],
        "likes": sc["likes"],
        "comments": sc["comments"],
    }


def _by_name_pack(
    rows: list[dict[str, Any]],
    *,
    key: str,
    start: datetime,
    end: datetime,
) -> dict[str, Any]:
    """按人名累積（本週／上一週）｜中文名顯示｜判臉生 vs 名氣；已剔除刪除／下架。"""
    kept = []
    for r in rows:
        dt = _parse_dt(str(r.get("ship_at") or ""))
        if dt and start <= dt < end:
            kept.append(r)
    by: dict[str, dict[str, Any]] = {}
    for r in kept:
        pkey = str(r.get("person") or "—")
        b = by.setdefault(
            pkey,
            {
                "person": pkey,
                "person_label": str(r.get("person_label") or pkey),
                "n": 0,
                "views": 0,
                "likes": 0,
                "zero_n": 0,
                "titles": [],
            },
        )
        lab = str(r.get("person_label") or "").strip()
        if lab and lab != pkey:
            b["person_label"] = lab
        b["n"] += 1
        b["views"] += int(r.get("views") or 0)
        b["likes"] += int(r.get("likes") or 0)
        if int(r.get("views") or 0) == 0:
            b["zero_n"] += 1
        if len(b["titles"]) < 3:
            b["titles"].append(str(r.get("title") or ""))
    people = []
    for b in by.values():
        n = int(b["n"] or 0)
        views = int(b["views"] or 0)
        zero_n = int(b["zero_n"] or 0)
        people.append(
            {
                **b,
                "avg_views": round(views / n, 1) if n else 0,
                "zero_rate": round(100.0 * zero_n / n, 0) if n else 0,
            }
        )
    people.sort(key=lambda x: (float(x.get("avg_views") or 0), int(x.get("views") or 0)), reverse=True)
    return {
        "key": key,
        "label": key,
        "start": start.astimezone(LOCAL_TZ).strftime("%Y-%m-%d"),
        "end_excl": end.astimezone(LOCAL_TZ).strftime("%Y-%m-%d"),
        "n": len(kept),
        "people_n": len(people),
        "people": people,
    }


def _day_pack(
    rows: list[dict[str, Any]],
    *,
    key: str,
    target: date,
) -> dict[str, Any]:
    """日曆日 public 全列（含 0 觀看｜禁只留 Top Views 裁掉）。

    排序＝出貨新→舊；另附 zero_rows。只計 privacy=public。
    """
    kept: list[dict[str, Any]] = []
    for r in rows:
        if str(r.get("privacy") or "").strip().lower() != "public":
            continue
        d = _local_ship_date(str(r.get("ship_at") or ""))
        if d == target:
            kept.append(r)
    kept.sort(
        key=lambda x: (str(x.get("ship_at") or ""), str(x.get("run") or "")),
        reverse=True,
    )
    views = sum(int(r.get("views") or 0) for r in kept)
    likes = sum(int(r.get("likes") or 0) for r in kept)
    zero_rows = [r for r in kept if int(r.get("views") or 0) == 0]
    return {
        "key": key,
        "label": key,
        "date": target.strftime("%Y-%m-%d"),
        "n": len(kept),
        "views": views,
        "likes": likes,
        "zero_n": len(zero_rows),
        "avg_views": round(views / len(kept), 1) if kept else 0,
        "rows": kept,
        "zero_rows": zero_rows,
        "all_n": len(kept),
    }


def _empty_day_windows() -> dict[str, Any]:
    today = datetime.now(LOCAL_TZ).date()
    out: dict[str, Any] = {}
    for i in range(DAY_ROLLING_N):
        key = f"d{i}"
        target = today - timedelta(days=i)
        out[key] = {
            "key": key,
            "label": _day_window_label(i, target),
            "date": target.strftime("%Y-%m-%d"),
            "n": 0,
            "views": 0,
            "likes": 0,
            "zero_n": 0,
            "avg_views": 0,
            "rows": [],
            "zero_rows": [],
            "all_n": 0,
        }
    out["today"] = out["d0"]
    out["yesterday"] = out["d1"]
    return out


def _build_day_windows(rows: list[dict[str, Any]], *, now: datetime) -> dict[str, Any]:
    local_today = now.astimezone(LOCAL_TZ).date()
    out: dict[str, Any] = {}
    for i in range(DAY_ROLLING_N):
        key = f"d{i}"
        target = local_today - timedelta(days=i)
        pack = _day_pack(rows, key=key, target=target)
        pack["label"] = _day_window_label(i, target)
        out[key] = pack
    out["today"] = out["d0"]
    out["yesterday"] = out["d1"]
    return out


def _build_name_windows(rows: list[dict[str, Any]], *, now: datetime) -> dict[str, Any]:
    local_now = now.astimezone(LOCAL_TZ)
    this_mon = _week_monday(local_now.date())
    this_start = datetime.combine(this_mon, time.min, tzinfo=LOCAL_TZ)
    out: dict[str, Any] = {}
    for i in range(NAME_ROLLING_W):
        key = f"w{i}"
        start = this_start - timedelta(days=7 * i)
        end = start + timedelta(days=7)
        pack = _by_name_pack(rows, key=key, start=start, end=end)
        pack["label"] = _name_week_label(i)
        out[key] = pack
    out["this_week"] = out["w0"]
    out["last_week"] = out["w1"]
    return out


def build_dev(item: dict[str, Any], gate: dict[str, Any]) -> dict[str, Any]:
    """產品開發：門牌／包／工人／DB 齊備。"""
    workers = item.get("workers") if isinstance(item.get("workers"), dict) else {}
    worker_rows: list[dict[str, Any]] = []
    ok_n = 0
    for name, uri in workers.items():
        p = _abs(str(uri or ""))
        exists = bool(p and p.is_file())
        if exists:
            ok_n += 1
        worker_rows.append(
            {
                "name": str(name),
                "uri": _rel(p) if p else str(uri or "—"),
                "ok": exists,
            }
        )
    db_p = _abs(str(item.get("db") or "")) if item.get("db") else None
    db_needed = item.get("db") is not None
    db_ok = (not db_needed) or bool(db_p and db_p.is_file())
    online = bool(gate.get("online"))
    reason = str(gate.get("reason") or "")
    if online:
        pkg_ok = prompt_ok = True
    else:
        pkg_ok = reason not in ("缺文件包", "未登記 prompt_pkg／prompt")
        prompt_ok = reason not in (
            "缺門牌",
            "未登記 prompt",
            "未登記 prompt_pkg／prompt",
        )

    checks = [
        {"id": "pkg", "label": "文件包", "ok": pkg_ok},
        {"id": "prompt", "label": "門牌", "ok": prompt_ok},
        {"id": "db", "label": "產線 DB", "ok": db_ok, "na": not db_needed},
        {
            "id": "workers",
            "label": f"工人 {ok_n}/{len(worker_rows)}",
            "ok": (ok_n == len(worker_rows)) if worker_rows else (not db_needed),
            "na": not worker_rows and not db_needed,
        },
    ]
    done = sum(1 for c in checks if c.get("ok") or c.get("na"))
    total = len(checks)
    maturity = str(item.get("status") or "").strip()
    if not maturity:
        if online and done == total:
            maturity = "線上可跑"
        elif online:
            maturity = "在線（缺件）"
        else:
            maturity = "軟下線"
    return {
        "online": online,
        "status": gate.get("status") or ("在線" if online else "軟下線"),
        "reason": gate.get("reason") or "",
        "maturity": maturity,
        "checks": checks,
        "workers": worker_rows,
        "workers_ok": ok_n,
        "workers_n": len(worker_rows),
        "db": _rel(db_p) if db_p else ("—" if not db_needed else str(item.get("db"))),
        "db_ok": db_ok,
        "prompt_pkg": gate.get("prompt_pkg") or item.get("prompt_pkg") or "—",
        "prompt": gate.get("prompt") or item.get("prompt") or "—",
        "completed_at": item.get("completed_at") or "",
        "score": f"{done}/{total}",
    }


def build_effect(
    code: str,
    item: dict[str, Any],
    *,
    now: datetime,
    effect_note: str = EFFECT_NOTE_DB,
) -> dict[str, Any]:
    """成效：累計＋最近 7 天 public（只讀 DB）。"""
    db_p = _abs(str(item.get("db") or "")) if item.get("db") else None
    if item.get("db") is None:
        return {
            "applicable": False,
            "note": "無產線 DB（非單集產品）",
            "items_n": 0,
            "uploaded_n": 0,
            "public_n": 0,
            "private_n": 0,
            "views": 0,
            "likes": 0,
            "comments": 0,
            "zero_view_n": 0,
            "removed_n": 0,
            "stages": {},
            "db_stamp": "",
            "windows": _empty_day_windows(),
            "episodes": [],
        }
    pairs = _iter_catalog_items(db_p)
    kind = _ship_kind(code, item)
    stages: dict[str, int] = {}
    uploaded = public = private = zero_view = removed = 0
    views = likes = comments = 0
    episodes: list[dict[str, Any]] = []
    for run, it in pairs:
        st = _stage_of(it)
        stages[st] = stages.get(st, 0) + 1
        if _is_removed(it):
            removed += 1
            continue  # 成效剔除刪除／下架
        shipped = _is_shipped(it)
        if shipped:
            uploaded += 1
        priv = _privacy_of(it)
        if priv == "public":
            public += 1
        elif priv in ("private", "unlisted"):
            private += 1
        sc = _stats_of(it)
        views += sc["views"]
        likes += sc["likes"]
        comments += sc["comments"]
        if shipped and sc["views"] == 0:
            zero_view += 1
        row = _episode_row(code, run, it, kind=kind)
        if row:
            episodes.append(row)
    windows = _build_day_windows(episodes, now=now)
    db_stamp = ""
    if db_p and db_p.is_file():
        try:
            meta = json.loads(db_p.read_text(encoding="utf-8"))
            db_stamp = str(meta.get("updated_at") or "")
        except (OSError, json.JSONDecodeError):
            db_stamp = ""
    return {
        "applicable": True,
        "note": effect_note,
        "items_n": len(pairs),
        "uploaded_n": uploaded,
        "public_n": public,
        "private_n": private,
        "views": views,
        "likes": likes,
        "comments": comments,
        "zero_view_n": zero_view,
        "removed_n": removed,
        "stages": stages,
        "db_stamp": db_stamp,
        "windows": windows,
        "episodes": episodes,
    }


def build_snapshot(
    *, online_only: bool = False, effect_note: str = EFFECT_NOTE_DB
) -> dict[str, Any]:
    from product_prompt_gate import list_statuses  # noqa: WPS433

    pc = load_product_codes()
    statuses = list_statuses()
    now = datetime.now(timezone.utc)
    products: list[dict[str, Any]] = []
    all_eps: list[dict[str, Any]] = []
    for st in statuses:
        item = st.get("item") if isinstance(st.get("item"), dict) else {}
        online = bool(st.get("online"))
        if online_only and not online:
            continue
        code = str(st.get("code") or item.get("code") or "").strip()
        if not code:
            continue
        effect = build_effect(code, item, now=now, effect_note=effect_note)
        products.append(
            {
                "code": code,
                "summary": str(item.get("summary") or item.get("do") or "").strip(),
                "cross_chat": str(item.get("cross_chat") or "").strip(),
                "scope": str(item.get("scope") or "").strip(),
                "prefix": str(item.get("prefix") or "").strip(),
                "dev": build_dev(item, st),
                "effect": effect,
            }
        )
        all_eps.extend(effect.get("episodes") or [])

    windows = _build_day_windows(all_eps, now=now)
    roll7 = _rollup_day_windows(windows)
    by_name = _build_name_windows(all_eps, now=now)
    online_n = sum(1 for p in products if p["dev"]["online"])
    views = sum(int(p["effect"].get("views") or 0) for p in products)
    likes = sum(int(p["effect"].get("likes") or 0) for p in products)
    uploaded = sum(int(p["effect"].get("uploaded_n") or 0) for p in products)
    removed = sum(int(p["effect"].get("removed_n") or 0) for p in products)
    local_now = now.astimezone(LOCAL_TZ).strftime("%Y-%m-%d %H:%M +0800")
    audience = load_audience()
    persona = build_persona(audience)
    stats_mode = "online" if effect_note == EFFECT_NOTE_ONLINE else "db"
    kpi = {
        "online_n": online_n,
        "product_n": len(products),
        "views": views,
        "likes": likes,
        "uploaded_n": uploaded,
        "removed_n": removed,
        "today_n": windows["today"]["n"],
        "today_views": windows["today"]["views"],
        "yesterday_n": windows["yesterday"]["n"],
        "yesterday_views": windows["yesterday"]["views"],
        "last7_n": roll7["n"],
        "last7_views": roll7["views"],
        "last7_zero_n": roll7["zero_n"],
    }
    return {
        "purpose": PURPOSE,
        "updated_at": local_now,
        "canon": pc.get("canon"),
        "pc_updated_at": pc.get("updated_at"),
        "products": products,
        "windows": windows,
        "by_name": by_name,
        "audience": audience,
        "persona": persona,
        "data_meta": build_data_meta(
            stats_mode=stats_mode, audience=audience, kpi=kpi
        ),
        "stats_mode": stats_mode,
        "effect_note": effect_note,
        "kpi": kpi,
    }


def refresh_effect_window_online(*, dry_run: bool = False) -> dict[str, Any]:
    """台北今天＋昨天出貨：flash＋匯報 videos.list 回寫 stats（成效 24h／48h 窗）。"""
    local_today = datetime.now(LOCAL_TZ).date()
    ship_days = frozenset(
        local_today - timedelta(days=i) for i in range(DAY_ROLLING_N)
    )
    report: dict[str, Any] = {"ship_days": sorted(d.isoformat() for d in ship_days)}
    flash_pkg = OPS / "products" / "FLASH"
    week_pkg = OPS / "products" / "WEEK"
    try:
        if str(flash_pkg) not in sys.path:
            sys.path.insert(0, str(flash_pkg))
        from flash_online_refresh import refresh as flash_refresh  # noqa: WPS433

        report["flash"] = flash_refresh(dry_run=dry_run, ship_days=ship_days)
    except Exception as e:  # noqa: BLE001
        report["flash"] = {"error": f"{type(e).__name__}: {e}"}
    try:
        if str(week_pkg) not in sys.path:
            sys.path.insert(0, str(week_pkg))
        from week_online_refresh import refresh as week_refresh  # noqa: WPS433

        report["week"] = week_refresh(dry_run=dry_run, ship_days=ship_days)
    except Exception as e:  # noqa: BLE001
        report["week"] = {"error": f"{type(e).__name__}: {e}"}
    fl = report.get("flash") if isinstance(report.get("flash"), dict) else {}
    print(
        f"[product_list] online｜近{DAY_ROLLING_N}日出貨｜queried={int(fl.get('queried') or 0)}"
        f"｜changed={int(fl.get('changed') or 0)}",
        flush=True,
    )
    return report


def _persona_text(persona: dict[str, Any] | None) -> list[str]:
    p = persona if isinstance(persona, dict) else {}
    t = p.get("target") if isinstance(p.get("target"), dict) else dict(TARGET_PERSONA)
    a = p.get("actual") if isinstance(p.get("actual"), dict) else {}
    lines = [
        "**目標對象畫像**｜設計 × 實際（固定卡）",
        f"  設計｜誰：{t.get('who')}",
        f"  設計｜要：{t.get('need')}",
        f"  設計｜場：{t.get('scene')}",
    ]
    if a.get("ok"):
        lines.append(
            f"  實際｜地：{a.get('geo')}｜齡：{a.get('age')}｜性：{a.get('gender')}"
        )
        lines.append(
            f"  實際｜機：{a.get('device')}｜流：{a.get('traffic')}｜訂：{a.get('subscribed')}"
        )
    else:
        lines.append(f"  實際｜{a.get('error') or '尚無受眾'}")
    lines.append(f"  對齊：{p.get('align') or '—'}")
    lines.append("")
    return lines


def build_data_meta(
    *,
    stats_mode: str,
    audience: dict[str, Any],
    kpi: dict[str, Any],
) -> dict[str, Any]:
    """畫面數據新鮮度（報表／成效 stats／受眾）。"""
    catalog_updated = ""
    latest_stats: datetime | None = None
    stats_rows = 0
    try:
        data = json.loads(CATALOG.read_text(encoding="utf-8"))
        catalog_updated = str(data.get("updated_at") or "")
        items = data.get("items") if isinstance(data.get("items"), dict) else {}
        for it in items.values():
            if not isinstance(it, dict):
                continue
            yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
            st = yt.get("stats") if isinstance(yt.get("stats"), dict) else {}
            raw = str(st.get("synced_at") or "").strip()
            if not raw:
                continue
            stats_rows += 1
            dt = _parse_dt(raw)
            if dt and (latest_stats is None or dt > latest_stats):
                latest_stats = dt
    except (OSError, json.JSONDecodeError):
        pass
    aud_sync = str((audience or {}).get("synced_at") or "").strip()
    today_n = int(kpi.get("today_n") or 0)
    today_v = int(kpi.get("today_views") or 0)
    stale_views = stats_mode != "online" and today_n > 0 and today_v == 0
    warn = ""
    if stats_mode != "online":
        warn = (
            "成效 Views 來自庫內 stats｜未本輪打 YT｜"
            "要最新數字→口令「同步線上數據」或本工人 --online"
        )
    if stale_views:
        warn = (
            f"今日已上架 {today_n} 集，庫內 Views 仍為 0（尚未同步）｜"
            "請先「同步線上數據」再開產品管理"
        )
    latest_stats_label = "—"
    if latest_stats:
        latest_stats_label = latest_stats.astimezone(LOCAL_TZ).strftime(
            "%Y-%m-%d %H:%M +0800"
        )
    return {
        "catalog_updated_at": catalog_updated,
        "views_stats_synced_at": latest_stats_label,
        "views_stats_synced_iso": latest_stats.isoformat() if latest_stats else "",
        "views_stats_rows_n": stats_rows,
        "audience_synced_at": aud_sync or "—",
        "stats_mode": stats_mode,
        "stale_views_hint": stale_views,
        "warn": warn,
    }


def _fmt_meta_stamp(raw: str) -> str:
    s = (raw or "").strip()
    if not s or s == "—":
        return "—"
    dt = _parse_dt(s)
    if dt:
        return dt.astimezone(LOCAL_TZ).strftime("%Y-%m-%d %H:%M +0800")
    return s[:19] if len(s) > 19 else s


def _stats_source_text(snap: dict[str, Any]) -> str:
    note = str(snap.get("effect_note") or "").strip()
    if note:
        return note
    if snap.get("stats_mode") == "online":
        return EFFECT_NOTE_ONLINE
    return EFFECT_NOTE_DB


def _stats_source_html(snap: dict[str, Any]) -> str:
    meta = snap.get("data_meta") if isinstance(snap.get("data_meta"), dict) else {}
    report_at = html.escape(str(snap.get("updated_at") or "—"))
    cat_at = html.escape(_fmt_meta_stamp(str(meta.get("catalog_updated_at") or "")))
    views_at = html.escape(str(meta.get("views_stats_synced_at") or "—"))
    aud_at = html.escape(_fmt_meta_stamp(str(meta.get("audience_synced_at") or "")))
    mode = snap.get("stats_mode")
    mode_lab = "本輪線上刷" if mode == "online" else "僅讀庫"
    extra = "" if mode == "online" else " stats-db"
    warn = str(meta.get("warn") or "").strip()
    warn_bit = ""
    if warn:
        warn_bit = f'<div class="data-warn">{html.escape(warn)}</div>'
    rows_n = int(meta.get("views_stats_rows_n") or 0)
    return f"""<h2 class="visually-hidden">數據新鮮度</h2>
<div class="data-banner{extra}" role="note" aria-label="數據更新時間">
<div class="data-row"><span><b>報表產生</b> {report_at}</span>
<span><b>成效來源</b> {html.escape(mode_lab)}</span></div>
<div class="data-row"><span><b>FLASH 庫戳</b> {cat_at}</span>
<span><b>Views 最近同步</b> {views_at}（{rows_n} 集有 stats）</span>
<span><b>受眾 Analytics</b> {aud_at}</span></div>
{warn_bit}
</div>"""


def _audience_text(aud: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    if not aud or not aud.get("ok"):
        err = (aud or {}).get("error") or "尚無受眾"
        lines.append(f"**受眾特徵**｜{err}")
        lines.append("")
        return lines
    win = aud.get("window_days") or 28
    rng = ""
    if aud.get("start") and aud.get("end"):
        rng = f"（{aud.get('start')}～{aud.get('end')}）"
    lines.append(f"**受眾特徵**｜近 {win} 日{rng}｜頻道級（對齊 Studio）")
    countries = aud.get("countries") or []
    if countries:
        bits = "｜".join(
            f"{c.get('label')} {c.get('pct')}%" for c in countries[:5]
        )
        lines.append(f"  熱門地區：{bits}")
    ages = [a for a in (aud.get("age_groups") or []) if float(a.get("pct") or 0) > 0]
    if ages:
        bits = "｜".join(f"{a.get('label')} {a.get('pct')}%" for a in ages)
        lines.append(f"  年齡：{bits}")
    genders = [g for g in (aud.get("genders") or []) if float(g.get("pct") or 0) > 0]
    if genders:
        bits = "｜".join(f"{g.get('label')} {g.get('pct')}%" for g in genders)
        lines.append(f"  性別：{bits}")
    lines.append("")
    return lines


def render_table(snap: dict[str, Any]) -> str:
    lines = [
        f"產品管理（開發＋成效＋受眾｜最近 {DAY_ROLLING_N} 天 public＋近 {NAME_ROLLING_W} 週按人名）",
        "",
        f"戳：{snap.get('updated_at')}",
        f"成效來源：{_stats_source_text(snap)}",
        "",
    ]
    lines.extend(_persona_text(snap.get("persona") or {}))
    lines.extend(_audience_text(snap.get("audience") or {}))
    for key in DAY_WINDOWS:
        w = (snap.get("windows") or {}).get(key) or {}
        lab = w.get("label") or key
        lines.append(
            f"**{lab}**（{w.get('date', '—')}）｜上架 {w.get('n', 0)}｜"
            f"Views {int(w.get('views') or 0):,}｜讚 {int(w.get('likes') or 0):,}｜"
            f"均視 {w.get('avg_views', 0)}｜0觀看 {w.get('zero_n', 0)}"
        )
        for i, r in enumerate(w.get("rows") or [], 1):
            zmark = "｜⚠0觀看" if int(r.get("views") or 0) == 0 else ""
            lines.append(
                f"  {i}. [{r.get('product')}] {r.get('title')}｜"
                f"Views {int(r.get('views') or 0):,}｜讚 {int(r.get('likes') or 0)}｜"
                f"{r.get('ship_label')}{zmark}"
            )
        zeros = w.get("zero_rows") or []
        if zeros:
            lines.append(f"  —— 0觀看 {len(zeros)} 集 ——")
            for r in zeros:
                lines.append(
                    f"  · [{r.get('product')}] {r.get('title')}｜{r.get('ship_label')}"
                )
        lines.append("")
    for key in NAME_WINDOWS:
        bn = (snap.get("by_name") or {}).get(key) or {}
        lab = bn.get("label") or key
        rng = ""
        if bn.get("start") and bn.get("end_excl"):
            rng = f"（{bn.get('start')}～{bn.get('end_excl')} 不含末日）"
        lines.append(
            f"**按人名｜{lab}**{rng}｜集 {bn.get('n', 0)}｜人 {bn.get('people_n', 0)}"
        )
        for i, pers in enumerate((bn.get("people") or [])[:15], 1):
            name = pers.get("person_label") or pers.get("person")
            lines.append(
                f"  {i}. {name}｜n={pers.get('n')}｜"
                f"Views {int(pers.get('views') or 0):,}｜均視 {pers.get('avg_views')}｜"
                f"0觀看 {pers.get('zero_n')}（{int(pers.get('zero_rate') or 0)}%）"
            )
        lines.append("")
    lines.extend(
        [
            "| 代號 | 開發 | 齊備 | 今天上架 | 今天 Views | 累計上架 | 累計 Views |",
            "|---|---|---|---|---|---|---|",
        ]
    )
    for p in snap.get("products") or []:
        dev = p.get("dev") or {}
        ef = p.get("effect") or {}
        wt = (ef.get("windows") or {}).get("today") or {}
        if ef.get("applicable"):
            lines.append(
                f"| **{p.get('code')}** | {dev.get('status')} | `{dev.get('score')}` | "
                f"{wt.get('n', 0)} | {int(wt.get('views') or 0):,} | "
                f"{ef.get('uploaded_n', 0)} | {int(ef.get('views') or 0):,} |"
            )
        else:
            lines.append(
                f"| **{p.get('code')}** | {dev.get('status')} | `{dev.get('score')}` | "
                f"— | — | — | — |"
            )
    lines.append("")
    return "\n".join(lines)


def _css() -> str:
    return """
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;text-size-adjust:100%}
html,body{max-width:100%;overflow-x:hidden}
body{margin:0;padding:10px;color:#122;background:#e8edf2;width:100%;
font:20px/1.45 -apple-system,BlinkMacSystemFont,"PingFang TC","Noto Sans TC",sans-serif}
.meta{color:#3a4654;font-size:17px;font-weight:500}
.top{display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin:0 0 8px;font-size:21px;
flex-wrap:wrap}
.purpose{font-size:16px;color:#2a3848;background:#e8eef5;border-radius:8px;padding:8px 10px;margin:0 0 10px;
line-height:1.4}
.purpose.stats-db{color:#1a3050;background:#e4ecf8;border:1px solid #9db7d8;font-weight:600}
.visually-hidden{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;
clip:rect(0,0,0,0);white-space:nowrap;border:0}
.data-banner{font-size:15px;color:#1a3050;background:#e4ecf8;border:1px solid #9db7d8;border-radius:10px;
padding:10px 12px;margin:0 0 10px;line-height:1.45}
.data-banner.stats-db{background:#eef4ff}
.data-row{display:flex;flex-wrap:wrap;gap:6px 18px;margin:0 0 4px}
.data-row:last-child{margin-bottom:0}
.data-row b{color:#143;font-weight:900}
.data-warn{margin-top:8px;padding:8px 10px;border-radius:8px;background:#fcefed;border:1px solid #e2a59a;
color:#8f1c10;font-weight:800;font-size:14px}
.sec-compact{padding:10px 12px}
.sec{background:#fff;border:1px solid #c5d0dc;border-radius:12px;padding:12px;margin:0 0 12px;
box-shadow:0 1px 0 rgba(18,34,51,.04)}
.kpi{width:100%;border-collapse:separate;border-spacing:4px;margin:0 0 6px}
.kpi td.k{background:#f3f6f9;border:1px solid #d5dee8;border-radius:6px;padding:8px 4px;
text-align:center;vertical-align:middle}
.kpi td.ok{background:#d9f0e1;border-color:#9fc5ab}
.kpi td.hot{background:#e7f0fb;border-color:#9db7d8}
.kpi .kl{display:block;font-size:14px;color:#3a4654;font-weight:600;line-height:1.15;margin:0 0 2px}
.kpi b{display:block;font-size:24px;color:#143;line-height:1.1;font-weight:800}
.wgrid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:0 0 8px}
@media (max-width:640px){.wgrid{grid-template-columns:1fr}}
.cal-stack{margin:0 0 4px;width:100%}
.cal-deck{display:flex;flex-wrap:nowrap;gap:0;padding:10px 8px 22px;overflow-x:auto;
-webkit-overflow-scrolling:touch;scrollbar-width:thin;align-items:flex-end;overscroll-behavior-x:contain}
.cal-chip{appearance:none;-webkit-appearance:none;flex:0 0 clamp(7.2rem,40vw,10.5rem);
margin-left:-20px;position:relative;z-index:calc(12 - var(--i,0));
background:#fff;border:2px solid #c5d0dc;border-radius:12px;padding:10px 8px 12px;
box-shadow:0 6px 18px rgba(18,34,51,.14);cursor:pointer;font-family:inherit;text-align:center;
line-height:1.25;transition:transform .16s ease,border-color .16s,box-shadow .16s}
.cal-chip:first-child{margin-left:0}
.cal-chip .cl{font-size:15px;font-weight:800;color:#143;margin:0 0 2px}
.cal-chip .cd{font-size:13px;color:#3a4654;font-weight:600;margin:0 0 6px}
.cal-chip .cs{font-size:12px;color:#2a3848;font-weight:600}
.cal-chip .cs b{font-size:15px;color:#143;font-weight:800}
.cal-chip.dash-chip{flex:0 0 clamp(5.4rem,44vw,7.6rem);padding:12px 8px 14px;margin-left:-14px;
border-radius:14px;border-width:2px}
.cal-chip.dash-chip .cl{font-size:14px}
.cal-chip.dash-chip .cd{font-size:13px;margin-bottom:4px}
.cal-chip.dash-chip .cv{font-size:clamp(22px,6.5vw,28px);font-weight:900;color:#143;line-height:1.05;
font-variant-numeric:tabular-nums;margin:2px 0 6px}
.cal-chip.dash-chip .cn{font-size:14px;font-weight:700;color:#3a4654;margin:0}
.cal-chip.dash-chip .cn b{font-size:17px;color:#143}
.cal-chip.dash-chip .cdelta{margin-top:6px;min-height:1.25em}
.cal-chip.dash-chip .trend-bar{height:10px;background:#dfe6ee;border-radius:999px;margin:0 2px 6px;
overflow:hidden}
.cal-chip.dash-chip .trend-bar .fill{height:100%;background:linear-gradient(90deg,#5b8def,#143d8c);
border-radius:999px;min-width:2px}
.cal-deck.dash-deck{padding:8px 6px 20px}
.day-rollup{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:0 0 14px}
@media (min-width:520px){.day-rollup{grid-template-columns:repeat(4,1fr)}}
.roll-cell{background:#f3f6f9;border:2px solid #d5dee8;border-radius:14px;padding:12px 10px;text-align:center}
.roll-cell.accent{border-color:#143d8c;background:linear-gradient(180deg,#eef4ff 0%,#fff 70%)}
.roll-cell .rl{font-size:15px;font-weight:800;color:#3a4654;line-height:1.2}
.roll-cell .rv{font-size:clamp(26px,7.5vw,34px);font-weight:900;color:#143;line-height:1.1;
font-variant-numeric:tabular-nums;margin:4px 0}
.roll-cell .rm{font-size:14px;font-weight:600;color:#2a3848;line-height:1.3}
.roll-cell .rm b{font-size:17px;color:#143;font-weight:900}
.delta{display:inline-block;font-size:14px;font-weight:800;padding:3px 8px;border-radius:8px;
line-height:1.2;white-space:nowrap}
.delta.up{background:#d9f0e1;color:#145a28}
.delta.down{background:#f5d4cf;color:#8f1c10}
.delta.flat{background:#e2e6eb;color:#3a4654}
.dash-kpi{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:10px 0 0}
.dash-kpi .dk{background:#fff;border:2px solid #d5dee8;border-radius:14px;padding:14px 10px;text-align:center}
.dash-kpi .dk.hot{border-color:#9db7d8;background:#e7f0fb}
.dash-kpi .kl{display:block;font-size:16px;font-weight:800;color:#3a4654;margin:0}
.dash-kpi b{display:block;font-size:clamp(28px,8vw,38px);font-weight:900;color:#143;line-height:1.08;
font-variant-numeric:tabular-nums;margin-top:6px}
.wcard.dash-detail{border-radius:14px;padding:14px;margin-top:8px}
.wcard.dash-detail h3{font-size:20px;margin-bottom:4px}
.day-chart-wrap{background:#f3f6f9;border:2px solid #d5dee8;border-radius:16px;padding:12px 10px 10px;
margin:0 0 12px;width:100%}
.chart-hd{display:flex;justify-content:space-between;align-items:center;gap:8px;margin:0 0 6px;flex-wrap:wrap}
.chart-hd b{font-size:19px;font-weight:900;color:#143}
.chart-leg{font-size:15px;font-weight:800;color:#3a4654;display:inline-flex;align-items:center;gap:12px}
.chart-leg i{display:inline-block;width:16px;height:16px;border-radius:4px;margin-right:2px;vertical-align:middle}
.lg-v{background:#5b8def}
.lg-n{background:#e67e22}
.day-chart{display:block;width:100%;height:auto;min-height:200px;touch-action:manipulation}
.day-chart .ax{font-size:12px;fill:#3a4654;font-weight:800;font-family:inherit}
.day-chart .axd{font-size:14px;fill:#2a3848;font-weight:900;font-family:inherit}
.day-chart .axt{font-size:13px;fill:#143d8c;font-weight:900;font-family:inherit}
.day-chart .cv{font-size:12px;fill:#143;font-weight:900;font-family:inherit}
.day-chart .cn{font-size:11px;fill:#a85d12;font-weight:900;font-family:inherit}
.day-chart .ax-line{stroke:#9db7d8;stroke-width:1.5}
.chart-note{font-size:14px;font-weight:600;color:#3a4654;margin:6px 2px 0;line-height:1.35}
.chart-foot{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:2px;margin:0 0 4px;
text-align:center;align-items:end}
.chart-foot .chart-col{min-width:0;padding:0 1px}
.chart-foot .cval{font-size:12px;font-weight:900;line-height:1.25;font-variant-numeric:tabular-nums}
.chart-foot .cval.v{color:#143d8c}
.chart-foot .cval.n{color:#a85d12;font-size:11px}
.chart-foot .cdate{font-size:11px;font-weight:800;color:#3a4654;margin-top:2px}
.chart-foot .today{color:#143d8c;font-weight:900}
.aud-compact{display:grid;grid-template-columns:1fr 1fr;gap:8px 12px}
@media (max-width:640px){.aud-compact{grid-template-columns:1fr}}
.aud-block{background:#fff;border:1px solid #d5dee8;border-radius:8px;padding:8px 10px}
.aud-block h4{margin:0 0 4px;font-size:14px;font-weight:900;color:#143}
.name-matrix-wrap{margin:0;width:100%;overflow-x:auto}
.slist.name-matrix{font-size:14px}
.slist.name-matrix .name-week-hd td{background:#e7f0fb;border-bottom:1px solid #9db7d8;
padding:6px 8px;font-size:14px;color:#143}
.slist.name-matrix .name-empty td{padding:4px 8px}
.aud-chart-sub{margin:0 0 14px}
.aud-chart-sub:last-of-type{margin-bottom:0}
.aud-chart-sub .sub-hd{font-size:17px;font-weight:900;color:#143;margin:0 0 6px}
.aud-chart{display:block;width:100%;height:auto;min-height:140px}
.day-static{width:100%}
.cal-chip.on{z-index:30;border-color:#143d8c;background:linear-gradient(180deg,#eef4ff 0%,#fff 55%);
transform:translateY(-8px) scale(1.05);box-shadow:0 10px 24px rgba(20,61,140,.22)}
.cal-chip:not(.on):hover{transform:translateY(-3px);z-index:25}
.cal-body{position:relative;margin-top:-6px}
.cal-pane{display:none;width:100%}
.cal-pane.on{display:block;animation:calIn .2s ease}
@keyframes calIn{from{opacity:.5;transform:translateY(6px)}to{opacity:1;transform:none}}
.cal-pane .wcard{margin:0}
.cal-pane .wcard h3:first-child{margin-top:0}
.wcard{background:#f3f6f9;border:1px solid #d5dee8;border-radius:10px;padding:10px}
.wcard h3{margin:0 0 6px;font-size:18px;color:#143}
.slist{width:100%;border-collapse:collapse;font-size:15px;margin:6px 0 0}
.slist th{text-align:left;color:#3a4654;font-size:13px;padding:2px 4px;border-bottom:1px solid #d5dee8}
.slist th.sortable{cursor:pointer;user-select:none;white-space:nowrap}
.slist th.sortable:hover{color:#0b57d0}
.slist th.sortable::after{content:" ↕";font-size:11px;opacity:.45;font-weight:600}
.slist th.sortable.asc::after{content:" ↑";opacity:.9;color:#0b57d0}
.slist th.sortable.desc::after{content:" ↓";opacity:.9;color:#0b57d0}
.slist th.idx{cursor:default}
.slist td{padding:5px 4px;border-bottom:1px solid #e3e8ee;vertical-align:top}
.slist .t{font-weight:600;color:#143;line-height:1.3}
.slist .v{font-variant-numeric:tabular-nums;font-weight:800;text-align:right;white-space:nowrap}
.slist .z{color:#8f1c10}
.slist tr.zero{background:#fcefed}
.slist a{color:#0b57d0;text-decoration:none;font-weight:700}
.zero-box{margin:8px 0 0;padding:8px;background:#fcefed;border:1px solid #e2a59a;border-radius:8px}
.zero-box h4{margin:0 0 4px;font-size:15px;color:#8f1c10}
.pcard{background:#fff;border:1px solid #c5d0dc;border-radius:12px;padding:12px;margin:0 0 12px}
.pcard.off{opacity:.92;border-color:#e2a59a;background:#fdf6f5}
.phd{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap;margin:0 0 6px}
.phd b{font-size:22px;color:#143}
.pill{display:inline-block;font-size:14px;font-weight:700;border-radius:999px;padding:2px 8px;margin-left:4px}
.pill.ok{background:#d9f0e1;color:#145a28}
.pill.bad{background:#f5d4cf;color:#8f1c10}
.pill.mute{background:#e2e6eb;color:#3a4654}
.sum{font-size:16px;color:#2a3848;margin:0 0 10px;line-height:1.4}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:10px}
@media (max-width:640px){.cols{grid-template-columns:1fr}}
.box{background:#f3f6f9;border:1px solid #d5dee8;border-radius:8px;padding:10px}
.box h3{margin:0 0 6px;font-size:16px;color:#3a4654}
.chk{font-size:15px;margin:3px 0;line-height:1.35}
.chk .y{color:#145a28;font-weight:700}
.chk .n{color:#8f1c10;font-weight:700}
.chk .z{color:#3a4654}
.efgrid{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.ef{background:#fff;border:1px solid #d5dee8;border-radius:6px;padding:6px 7px;text-align:center}
.ef .l{font-size:13px;color:#3a4654;font-weight:600}
.ef .v{font-size:20px;font-weight:800;color:#143;line-height:1.1}
.note{font-size:14px;color:#3a4654;margin:6px 0 0;line-height:1.35}
.agrid{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px}
@media (max-width:720px){.agrid{grid-template-columns:1fr}}
.abar{display:grid;grid-template-columns:minmax(4.5em,auto) 1fr minmax(3.2em,auto);gap:6px;align-items:center;margin:4px 0}
.abar .al{font-size:14px;color:#2a3848;font-weight:600;white-space:nowrap}
.abar .av{font-size:14px;font-weight:800;color:#143;text-align:right;font-variant-numeric:tabular-nums}
.abar .track{height:10px;background:#dfe6ee;border-radius:999px;overflow:hidden}
.abar .fill{height:100%;background:#3b82f6;border-radius:999px;min-width:0}
.persona{display:grid;grid-template-columns:1fr 1fr;gap:10px}
@media (max-width:720px){.persona{grid-template-columns:1fr}}
.persona .wcard h3{display:flex;justify-content:space-between;align-items:baseline;gap:6px}
.persona .tag{font-size:12px;font-weight:700;color:#3a4654;background:#e2e6eb;border-radius:999px;padding:1px 7px}
.persona ul{margin:0;padding:0 0 0 1.1em;font-size:15px;color:#2a3848;line-height:1.45}
.persona li{margin:4px 0}
.align{margin:10px 0 0;padding:10px 12px;background:#eef5ff;border:1px solid #9db7d8;border-radius:8px;
font-size:15px;color:#143;line-height:1.4;font-weight:600}
footer{font-size:15px;color:#3a4654;padding:8px 4px 16px;line-height:1.4}
code{font-size:13px;background:#e8edf2;padding:1px 4px;border-radius:3px;word-break:break-all}
""".strip() + "\n" + nav_bar_css()


def _sort_js() -> str:
    """表頭點選排序（上架表／按人名表｜重編 #）。"""
    return r"""
(function () {
  function cellVal(td) {
    if (!td) return { kind: "text", v: "" };
    var kind = td.getAttribute("data-kind") || "text";
    var raw = td.getAttribute("data-sv");
    if (raw == null) raw = (td.textContent || "").trim();
    if (kind === "num") {
      var n = parseFloat(String(raw).replace(/,/g, ""));
      return { kind: "num", v: isFinite(n) ? n : 0 };
    }
    return { kind: "text", v: String(raw) };
  }
  function cmp(a, b, dir) {
    var mul = dir === "asc" ? 1 : -1;
    if (a.kind === "num" && b.kind === "num") {
      if (a.v === b.v) return 0;
      return a.v < b.v ? -mul : mul;
    }
    if (a.v === b.v) return 0;
    return a.v < b.v ? -mul : mul;
  }
  function renumber(tbody) {
    var rows = tbody.querySelectorAll("tr");
    for (var i = 0; i < rows.length; i++) {
      var idx = rows[i].querySelector("td.idx");
      if (idx) idx.textContent = String(i + 1);
    }
  }
  function sortTable(table, col, dir) {
    var tbody = table.tBodies[0];
    if (!tbody) return;
    var rows = Array.prototype.slice.call(tbody.rows);
    rows.sort(function (ra, rb) {
      return cmp(cellVal(ra.cells[col]), cellVal(rb.cells[col]), dir);
    });
    for (var i = 0; i < rows.length; i++) tbody.appendChild(rows[i]);
    renumber(tbody);
  }
  document.querySelectorAll("table.slist.sortable").forEach(function (table) {
    table.querySelectorAll("th.sortable").forEach(function (th) {
      th.addEventListener("click", function () {
        var col = parseInt(th.getAttribute("data-col") || "0", 10);
        var cur = th.classList.contains("asc")
          ? "asc"
          : th.classList.contains("desc")
            ? "desc"
            : "";
        var next = cur === "desc" ? "asc" : "desc";
        table.querySelectorAll("th.sortable").forEach(function (h) {
          h.classList.remove("asc", "desc");
        });
        th.classList.add(next);
        sortTable(table, col, next);
      });
    });
  });
})();
""".strip()


def _chk_html(c: dict[str, Any]) -> str:
    lab = html.escape(str(c.get("label") or ""))
    if c.get("na"):
        return f'<div class="chk"><span class="z">–</span> {lab}（不適用）</div>'
    if c.get("ok"):
        return f'<div class="chk"><span class="y">✓</span> {lab}</div>'
    return f'<div class="chk"><span class="n">✗</span> {lab}</div>'


def _ship_rows_html(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return '<div class="note">此窗無上架</div>'
    body: list[str] = []
    for i, r in enumerate(rows, 1):
        title = html.escape(str(r.get("title") or "—"))
        watch = str(r.get("watch") or "").strip()
        title_html = (
            f'<a href="{html.escape(watch)}" target="_blank" rel="noopener">{title}</a>'
            if watch
            else title
        )
        views = int(r.get("views") or 0)
        likes = int(r.get("likes") or 0)
        ship = str(r.get("ship_at") or "")
        vcls = " v z" if views == 0 else " v"
        tr_cls = ' class="zero"' if views == 0 else ""
        body.append(
            f"<tr{tr_cls}>"
            f'<td class="idx">{i}</td>'
            f'<td data-sv="{html.escape(ship)}" data-kind="text">'
            f'<div class="t">{title_html}</div>'
            f'<div class="note">{html.escape(str(r.get("product") or ""))}｜'
            f'{html.escape(str(r.get("ship_label") or "—"))}｜'
            f'{html.escape(str(r.get("privacy") or "—"))}</div></td>'
            f'<td class="{vcls}" data-sv="{views}" data-kind="num">{views:,}</td>'
            f'<td class="v" data-sv="{likes}" data-kind="num">{likes}</td>'
            f"</tr>"
        )
    return (
        '<table class="slist sortable" role="table"><thead><tr>'
        '<th class="idx">#</th>'
        '<th class="sortable desc" data-col="1" data-default="desc">題（可排｜含 0 觀看）</th>'
        '<th class="sortable" data-col="2">Views</th>'
        '<th class="sortable" data-col="3">讚</th>'
        "</tr></thead><tbody>"
        + "".join(body)
        + "</tbody></table>"
    )


def _zero_box_html(zeros: list[dict[str, Any]]) -> str:
    if not zeros:
        return ""
    items = "".join(
        f'<div class="note">· {html.escape(str(r.get("title") or "—"))}｜'
        f'{html.escape(str(r.get("ship_label") or "—"))}</div>'
        for r in zeros
    )
    return (
        f'<div class="zero-box"><h4>0 觀看 {len(zeros)} 集（須盯）</h4>{items}</div>'
    )


def _view_delta_badge(curr: int, prev: int | None) -> str:
    if prev is None:
        return ""
    if prev == 0 and curr == 0:
        txt, cls = "→", "flat"
    elif prev == 0:
        txt, cls = "↑新", "up"
    else:
        pct = (curr - prev) / prev * 100.0
        if abs(pct) < 0.5:
            txt, cls = "→", "flat"
        elif pct > 0:
            txt, cls = f"↑{pct:.0f}%", "up"
        else:
            txt, cls = f"↓{abs(pct):.0f}%", "down"
    return f'<span class="delta {cls}">{html.escape(txt)}</span>'


def _day_rollup_html(windows: dict[str, Any]) -> str:
    """上架效果頂部摘要｜環比＋7日均視。"""
    w0 = windows.get("d0") or {}
    w1 = windows.get("d1") or {}
    today_v = int(w0.get("views") or 0)
    yest_v = int(w1.get("views") or 0)
    today_n = int(w0.get("n") or 0)
    yest_n = int(w1.get("n") or 0)
    total_v = 0
    total_n = 0
    for key in DAY_WINDOWS:
        w = windows.get(key) or {}
        total_v += int(w.get("views") or 0)
        total_n += int(w.get("n") or 0)
    avg7 = round(total_v / total_n, 1) if total_n else 0
    v_delta = _view_delta_badge(today_v, yest_v)
    n_delta = _view_delta_badge(today_n, yest_n)
    return f"""
<div class="day-rollup" aria-label="成效摘要">
<div class="roll-cell accent">
<div class="rl">今天 Views</div>
<div class="rv">{today_v:,}</div>
<div class="rm">{v_delta or '<span class="delta flat">—</span>'}</div>
</div>
<div class="roll-cell">
<div class="rl">昨天 Views</div>
<div class="rv">{yest_v:,}</div>
</div>
<div class="roll-cell">
<div class="rl">近7天 Views</div>
<div class="rv">{total_v:,}</div>
<div class="rm">上架 <b>{total_n}</b></div>
</div>
<div class="roll-cell">
<div class="rl">近7天均視</div>
<div class="rv">{avg7}</div>
<div class="rm">今天上架 <b>{today_n}</b> {n_delta}</div>
</div>
</div>
"""


def _chart_md_label(date_str: str) -> str:
    raw = (date_str or "").strip()
    if len(raw) >= 10:
        return raw[5:].replace("-", "/")
    return raw or "—"


def _day_chart_html(windows: dict[str, Any]) -> str:
    """近7日 SVG 柱狀＋折線（左舊→右今｜Views 藍／上架 橙）。"""
    keys_chrono = list(reversed(DAY_WINDOWS))
    days: list[dict[str, Any]] = []
    for k in keys_chrono:
        w = windows.get(k) or {}
        days.append(
            {
                "key": k,
                "md": _chart_md_label(str(w.get("date") or "")),
                "views": int(w.get("views") or 0),
                "n": int(w.get("n") or 0),
            }
        )
    max_v = max((d["views"] for d in days), default=0) or 1
    max_n = max((d["n"] for d in days), default=0) or 1
    w_box, h_box = 400, 200
    pl, pr, pt, pb = 46, 14, 24, 18
    pw, ph = w_box - pl - pr, h_box - pt - pb
    n_slots = len(days) or 1
    slot = pw / n_slots
    svg: list[str] = [
        '<figure class="day-chart-wrap" aria-label="近7天上架成效圖">',
        '<div class="chart-hd"><b>7日趨勢圖</b>'
        '<span class="chart-leg"><i class="lg-v" aria-hidden="true"></i>Views '
        '<i class="lg-n" aria-hidden="true"></i>上架</span></div>',
        f'<svg class="day-chart" viewBox="0 0 {w_box} {h_box}" role="img" '
        f'preserveAspectRatio="xMidYMid meet">',
        "<title>近7天 Views 與上架數</title>",
        f'<line class="ax-line" x1="{pl}" y1="{pt + ph}" x2="{pl + pw}" y2="{pt + ph}"/>',
        f'<text class="ax" x="{pl - 8}" y="{pt + ph + 1}" text-anchor="end">0</text>',
        f'<text class="ax" x="{pl - 8}" y="{pt + 6}" text-anchor="end">{max_v:,}</text>',
    ]
    line_pts: list[str] = []
    for i, d in enumerate(days):
        cx = pl + slot * (i + 0.5)
        vh = (d["views"] / max_v) * ph
        nh = (d["n"] / max_n) * (ph * 0.42)
        bw_v = slot * 0.3
        bw_n = slot * 0.16
        bx_v = cx - bw_v - 2
        bx_n = cx + 2
        y_v = pt + ph - vh
        y_n = pt + ph - nh
        is_today = d["key"] == "d0"
        fill_v = "#143d8c" if is_today else "#5b8def"
        svg.append(
            f'<rect class="chart-bar-v" x="{bx_v:.2f}" y="{y_v:.2f}" '
            f'width="{bw_v:.2f}" height="{max(vh, 0):.2f}" rx="5" fill="{fill_v}"/>'
        )
        svg.append(
            f'<rect class="chart-bar-n" x="{bx_n:.2f}" y="{y_n:.2f}" '
            f'width="{bw_n:.2f}" height="{max(nh, 0):.2f}" rx="4" fill="#e67e22" opacity="0.9"/>'
        )
        line_pts.append(f"{cx - bw_v / 2:.2f},{y_v:.2f}")
    if len(line_pts) >= 2:
        svg.append(
            '<polyline class="chart-line" points="'
            + " ".join(line_pts)
            + '" fill="none" stroke="#0b57d0" stroke-width="2.5" '
            'stroke-linecap="round" stroke-linejoin="round" opacity="0.45"/>'
        )
    svg.append("</svg>")
    foot_cols: list[str] = []
    for d in days:
        is_today = d["key"] == "d0"
        vlab = f'{d["views"]:,}' if d["views"] else "—"
        nlab = str(d["n"]) if d["n"] else "—"
        today_bit = ' <span class="today">今</span>' if is_today else ""
        foot_cols.append(
            f'<div class="chart-col">'
            f'<div class="cval v">{html.escape(vlab)}</div>'
            f'<div class="cval n">{html.escape(nlab)}</div>'
            f'<div class="cdate">{html.escape(d["md"])}{today_bit}</div>'
            f"</div>"
        )
    svg.append(f'<div class="chart-foot" aria-hidden="false">{"".join(foot_cols)}</div>')
    svg.append(
        '<p class="chart-note">左→右＝舊→今｜日＝台北實際上載日｜'
        "藍柱＝當日上架集累積 Views（庫）｜折線＝Views 走勢</p>"
    )
    svg.append("</figure>")
    return "\n".join(svg)


def _window_card_html(w: dict[str, Any], *, episodes: bool = True) -> str:
    lab = html.escape(str(w.get("label") or ""))
    date_bit = html.escape(str(w.get("date") or ""))
    ep_bit = ""
    if episodes:
        ep_bit = _ship_rows_html(list(w.get("rows") or [])) + _zero_box_html(
            list(w.get("zero_rows") or [])
        )
    return f"""
<div class="wcard dash-detail">
<h3>{lab}</h3>
<div class="note">{date_bit}</div>
<div class="dash-kpi" role="group" aria-label="單日 KPI">
<div class="dk hot"><span class="kl">上架</span><b>{int(w.get("n") or 0)}</b></div>
<div class="dk hot"><span class="kl">Views</span><b>{int(w.get("views") or 0):,}</b></div>
<div class="dk"><span class="kl">均視</span><b>{w.get("avg_views") or 0}</b></div>
<div class="dk"><span class="kl">0觀看</span><b>{int(w.get("zero_n") or 0)}</b></div>
</div>
{ep_bit}
</div>
"""


def _day_cal_html(windows: dict[str, Any], *, episodes: bool = True) -> str:
    """近7日｜僅 7日趨勢圖（無上方摘要卡／無今日細項）。"""
    del episodes  # 全景細項改由他區；上架效果＝圖為主
    return f'<div class="day-static" aria-label="近7日趨勢圖">{_day_chart_html(windows)}</div>'


def _by_name_row_html(p: dict[str, Any], *, week_key: str) -> str:
    zr = int(p.get("zero_rate") or 0)
    zcls = " z" if zr >= 50 else ""
    name = str(p.get("person_label") or p.get("person") or "—")
    n = int(p.get("n") or 0)
    views = int(p.get("views") or 0)
    avg = float(p.get("avg_views") or 0)
    zero_n = int(p.get("zero_n") or 0)
    return (
        f"<tr data-week=\"{html.escape(week_key)}\">"
        f'<td class="t" data-sv="{html.escape(name)}" data-kind="text">{html.escape(name)}</td>'
        f'<td class="v" data-sv="{n}" data-kind="num">{n}</td>'
        f'<td class="v" data-sv="{views}" data-kind="num">{views:,}</td>'
        f'<td class="v" data-sv="{avg}" data-kind="num">{avg}</td>'
        f'<td class="v{zcls}" data-sv="{zero_n}" data-kind="num">{zero_n}（{zr}%）</td>'
        f"</tr>"
    )


def _by_name_matrix_html(by_name: dict[str, Any]) -> str:
    """近4週｜單表直列（免週卡切換）。"""
    body: list[str] = []
    for i, key in enumerate(NAME_WINDOWS):
        bn = by_name.get(key) or {"label": _name_week_label(i), "people": []}
        lab = html.escape(str(bn.get("label") or _name_week_label(i)))
        rng = ""
        if bn.get("start") and bn.get("end_excl"):
            rng = html.escape(f"{bn['start']}～{bn['end_excl']}")
        n_ep = int(bn.get("n") or 0)
        n_p = int(bn.get("people_n") or 0)
        body.append(
            f'<tr class="name-week-hd"><td colspan="5">'
            f"<b>{lab}</b>｜{rng or '—'}｜集 {n_ep}｜人 {n_p}"
            f"</td></tr>"
        )
        people = list(bn.get("people") or [])
        if not people:
            body.append(
                f'<tr class="name-empty"><td colspan="5" class="note">無資料</td></tr>'
            )
            continue
        for p in people:
            body.append(_by_name_row_html(p, week_key=key))
    return f"""
<div class="name-matrix-wrap" aria-label="近4週按人名成效總表">
<table class="slist sortable name-matrix" role="table"><thead><tr>
<th class="sortable" data-col="0">人</th>
<th class="sortable" data-col="1">集</th>
<th class="sortable" data-col="2">Views</th>
<th class="sortable desc" data-col="3" data-default="desc">均視</th>
<th class="sortable" data-col="4">0觀看</th>
</tr></thead><tbody>{"".join(body)}</tbody></table>
</div>
"""


def _cal_pager_js() -> str:
    return ""


def _pct_bar_rows(items: list[dict[str, Any]], *, show_zero: bool = False) -> str:
    rows: list[str] = []
    for it in items:
        pct = float(it.get("pct") or 0)
        if not show_zero and pct <= 0:
            continue
        lab = html.escape(str(it.get("label") or it.get("code") or "—"))
        width = max(0.0, min(100.0, pct))
        rows.append(
            f'<div class="abar">'
            f'<span class="al">{lab}</span>'
            f'<div class="track" aria-hidden="true">'
            f'<div class="fill" style="width:{width:.1f}%"></div></div>'
            f'<span class="av">{pct:.1f}%</span>'
            f"</div>"
        )
    return "".join(rows) or '<div class="note">無資料</div>'


def _short_chart_label(text: str, max_len: int = 6) -> str:
    s = (text or "—").strip()
    if len(s) <= max_len:
        return s
    return s[: max_len - 1] + "…"


def _audience_vbar_svg(
    title: str,
    items: list[dict[str, Any]],
    *,
    bar_fill: str = "#5b8def",
    bar_top: str = "#143d8c",
    limit: int = 6,
    show_zero: bool = False,
) -> str:
    """單維度受眾柱狀圖（風格對齊 7日趨勢圖｜% 刻度 0–100）。"""
    rows: list[tuple[str, str, float]] = []
    for it in items:
        pct = float(it.get("pct") or 0)
        if pct <= 0 and not show_zero:
            continue
        full = str(it.get("label") or it.get("code") or "—")
        rows.append((full, _short_chart_label(full), pct))
    rows.sort(key=lambda x: x[2], reverse=True)
    rows = rows[:limit]
    if not rows:
        return (
            f'<div class="aud-chart-sub"><div class="sub-hd">{html.escape(title)}</div>'
            f'<div class="note">無資料</div></div>'
        )
    top_pct = max(p for *_, p in rows)
    w_box, h_box = 400, 168
    pl, pr, pt, pb = 36, 12, 20, 42
    pw, ph = w_box - pl - pr, h_box - pt - pb
    n_slots = len(rows)
    slot = pw / n_slots
    parts = [
        f'<div class="aud-chart-sub" aria-label="{html.escape(title)}">',
        f'<div class="sub-hd">{html.escape(title)}</div>',
        f'<svg class="day-chart aud-chart" viewBox="0 0 {w_box} {h_box}" role="img" '
        f'preserveAspectRatio="xMidYMid meet">',
        f"<title>{html.escape(title)}</title>",
        f'<line class="ax-line" x1="{pl}" y1="{pt + ph}" x2="{pl + pw}" y2="{pt + ph}"/>',
        f'<text class="ax" x="{pl - 6}" y="{pt + ph + 1}" text-anchor="end">0%</text>',
        f'<text class="ax" x="{pl - 6}" y="{pt + 6}" text-anchor="end">100%</text>',
    ]
    for i, (full, short, pct) in enumerate(rows):
        cx = pl + slot * (i + 0.5)
        bh = (pct / 100.0) * ph
        bw = slot * 0.52
        bx = cx - bw / 2
        y = pt + ph - bh
        fill = bar_top if pct >= top_pct and pct > 0 else bar_fill
        parts.append(
            f'<g aria-label="{html.escape(full)} {pct:.1f}%">'
            f'<rect x="{bx:.2f}" y="{y:.2f}" width="{bw:.2f}" height="{max(bh, 0):.2f}" '
            f'rx="5" fill="{fill}"/>'
            f'<text class="cv" x="{cx:.2f}" y="{max(y - 5, pt + 10):.2f}" '
            f'text-anchor="middle">{pct:.1f}%</text>'
            f'<text class="axd" x="{cx:.2f}" y="{pt + ph + 16}" text-anchor="middle">'
            f"{html.escape(short)}</text>"
            f"</g>"
        )
    parts.append("</svg></div>")
    return "\n".join(parts)


def _persona_html(persona: dict[str, Any] | None) -> str:
    p = persona if isinstance(persona, dict) else {}
    t = p.get("target") if isinstance(p.get("target"), dict) else dict(TARGET_PERSONA)
    a = p.get("actual") if isinstance(p.get("actual"), dict) else {}
    canon = html.escape(str(t.get("canon") or "docs/CONTENT_DIRECTION.md"))
    who = html.escape(str(t.get("who") or "—"))
    need = html.escape(str(t.get("need") or "—"))
    scene = html.escape(str(t.get("scene") or "—"))
    not_bit = html.escape(str(t.get("not") or "—"))
    align = html.escape(str(p.get("align") or "—"))
    if a.get("ok"):
        win = int(a.get("window_days") or 28)
        actual_body = f"""
<ul>
<li><b>地</b>：{html.escape(str(a.get("geo") or "—"))}</li>
<li><b>齡</b>：{html.escape(str(a.get("age") or "—"))}</li>
<li><b>性</b>：{html.escape(str(a.get("gender") or "—"))}</li>
<li><b>機</b>：{html.escape(str(a.get("device") or "—"))}</li>
<li><b>流</b>：{html.escape(str(a.get("traffic") or "—"))}</li>
<li><b>訂</b>：{html.escape(str(a.get("subscribed") or "—"))}</li>
</ul>
<div class="note">近 {win} 日｜庫戳 {html.escape(str(a.get("synced_at") or "—"))}</div>
"""
    else:
        actual_body = (
            f'<div class="note">{html.escape(str(a.get("error") or "尚無受眾｜請跑「同步線上數據」"))}</div>'
        )
    return f"""
<section class="sec" aria-label="目標對象畫像">
<div class="top"><b>目標對象畫像</b><span class="meta">設計 × 實際｜固定卡｜正本 <code>{canon}</code></span></div>
<div class="persona">
<div class="wcard">
<h3>設計<span class="tag">目標</span></h3>
<ul>
<li><b>誰</b>：{who}</li>
<li><b>要</b>：{need}</li>
<li><b>場</b>：{scene}</li>
<li><b>禁</b>：{not_bit}</li>
</ul>
</div>
<div class="wcard">
<h3>實際<span class="tag">Analytics</span></h3>
{actual_body}
</div>
</div>
<div class="align">對齊：{align}</div>
</section>
"""


def _audience_block(title: str, items: list[dict[str, Any]], *, limit: int = 5) -> str:
    rows = sorted(items, key=lambda x: float(x.get("pct") or 0), reverse=True)[:limit]
    if not rows:
        return ""
    return (
        f'<div class="aud-block"><h4>{html.escape(title)}</h4>'
        f"{_pct_bar_rows(rows, show_zero=True)}</div>"
    )


def _audience_html(aud: dict[str, Any]) -> str:
    if not aud or not aud.get("ok"):
        err = html.escape(str((aud or {}).get("error") or "尚無受眾｜請跑「同步線上數據」"))
        return f"""
<section class="sec sec-compact" aria-label="受眾特徵">
<div class="top"><b>受眾特徵</b><span class="meta">頻道級｜對齊 Studio</span></div>
<div class="note">{err}</div>
</section>
"""
    win = int(aud.get("window_days") or 28)
    rng = ""
    if aud.get("start") and aud.get("end"):
        rng = f"{html.escape(str(aud['start']))}～{html.escape(str(aud['end']))}"
    sync = html.escape(_fmt_meta_stamp(str(aud.get("synced_at") or "")))
    blocks = [
        _audience_block("地區", list(aud.get("countries") or []), limit=5),
        _audience_block("年齡", list(aud.get("age_groups") or []), limit=6),
        _audience_block("性別", list(aud.get("genders") or []), limit=3),
        _audience_block("裝置", list(aud.get("devices") or []), limit=4),
        _audience_block("流量", list(aud.get("traffic") or []), limit=4),
        _audience_block("訂閱", list(aud.get("subscribed") or []), limit=3),
    ]
    body = "".join(b for b in blocks if b) or '<div class="note">無資料</div>'
    return f"""
<section class="sec sec-compact" aria-label="受眾特徵">
<div class="top"><b>受眾特徵</b><span class="meta">近 {win} 日｜{rng or "—"}｜Analytics 同步 {sync}</span></div>
<div class="aud-compact">{body}</div>
<p class="chart-note">橫條＝占比％｜來源＝YouTube Analytics（口令「同步線上數據」）</p>
</section>
"""


def _by_name_html(bn: dict[str, Any]) -> str:
    lab = html.escape(str(bn.get("label") or ""))
    people = list(bn.get("people") or [])
    rng = ""
    if bn.get("start") and bn.get("end_excl"):
        rng = f"{html.escape(str(bn['start']))}～{html.escape(str(bn['end_excl']))}（不含末日）"
    if not people:
        return (
            f'<div class="wcard"><h3>按人名｜{lab}</h3>'
            f'<div class="note">{rng or "無區間"}</div>'
            f'<div class="note">無資料</div></div>'
        )
    body = []
    for i, p in enumerate(people[:20], 1):
        zr = int(p.get("zero_rate") or 0)
        zcls = " z" if zr >= 50 else ""
        name = str(p.get("person_label") or p.get("person") or "—")
        n = int(p.get("n") or 0)
        views = int(p.get("views") or 0)
        avg = float(p.get("avg_views") or 0)
        zero_n = int(p.get("zero_n") or 0)
        body.append(
            f"<tr>"
            f'<td class="idx">{i}</td>'
            f'<td class="t" data-sv="{html.escape(name)}" data-kind="text">{html.escape(name)}</td>'
            f'<td class="v" data-sv="{n}" data-kind="num">{n}</td>'
            f'<td class="v" data-sv="{views}" data-kind="num">{views:,}</td>'
            f'<td class="v" data-sv="{avg}" data-kind="num">{avg}</td>'
            f'<td class="v{zcls}" data-sv="{zero_n}" data-kind="num">{zero_n}（{zr}%）</td>'
            f"</tr>"
        )
    return f"""
<div class="wcard">
<h3>按人名｜{lab}</h3>
<div class="note">{rng}｜集 {int(bn.get("n") or 0)}｜人 {int(bn.get("people_n") or 0)}｜預設均視高→低｜點表頭排序</div>
<table class="slist sortable" role="table"><thead><tr>
<th class="idx">#</th>
<th class="sortable" data-col="1">人</th>
<th class="sortable" data-col="2">集</th>
<th class="sortable" data-col="3">Views</th>
<th class="sortable desc" data-col="4" data-default="desc">均視</th>
<th class="sortable" data-col="5">0觀看</th>
</tr></thead><tbody>{"".join(body)}</tbody></table>
</div>
"""


def render_html(snap: dict[str, Any]) -> str:
    windows = snap.get("windows") or {}
    day_cal = _day_cal_html(windows)
    by_name = snap.get("by_name") or {}
    name_cal = _by_name_matrix_html(by_name)
    cards: list[str] = []
    for p in snap.get("products") or []:
        dev = p.get("dev") or {}
        ef = p.get("effect") or {}
        online = bool(dev.get("online"))
        pill = (
            '<span class="pill ok">在線</span>'
            if online
            else '<span class="pill bad">軟下線</span>'
        )
        if not online and dev.get("reason"):
            pill += f'<span class="pill mute">{html.escape(str(dev["reason"]))}</span>'
        checks = "".join(_chk_html(c) for c in (dev.get("checks") or []))
        win = ef.get("windows") or {}
        r7 = _rollup_day_windows(win)
        if ef.get("applicable"):
            ef_body = f"""
<div class="efgrid">
<div class="ef"><div class="l">近7天上架</div><div class="v">{int(r7.get("n") or 0)}</div></div>
<div class="ef"><div class="l">近7天 Views</div><div class="v">{int(r7.get("views") or 0):,}</div></div>
<div class="ef"><div class="l">近7天 0觀看</div><div class="v">{int(r7.get("zero_n") or 0)}</div></div>
<div class="ef"><div class="l">累計上架</div><div class="v">{int(ef.get("uploaded_n") or 0)}</div></div>
<div class="ef"><div class="l">累計 Views</div><div class="v">{int(ef.get("views") or 0):,}</div></div>
</div>
"""
        else:
            ef_body = f'<div class="note">{html.escape(str(ef.get("note") or "—"))}</div>'
        cards.append(
            f"""
<section class="pcard{" off" if not online else ""}" aria-label="{html.escape(str(p.get("code")))}">
<div class="phd"><b>{html.escape(str(p.get("code")))}</b><span>{pill}</span></div>
<div class="sum">{html.escape(str(p.get("summary") or "—"))}｜成熟度 {html.escape(str(dev.get("maturity") or "—"))}</div>
<div class="cols">
<div class="box"><h3>產品開發｜齊備 {html.escape(str(dev.get("score") or "—"))}</h3>
{checks}
</div>
<div class="box"><h3>成效｜近7天＋累計</h3>
{ef_body}
</div>
</div>
</section>
"""
        )

    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>產品管理</title>
<style>
{_css()}
</style>
</head>
<body>
{nav_bar(anchor="ops_console")}
<header class="top"><b>產品管理</b><span class="meta">{html.escape(str(snap.get("updated_at") or ""))}</span></header>
{_stats_source_html(snap)}
{_persona_html(snap.get("persona") or {})}
{_audience_html(snap.get("audience") or {})}
<section class="sec" aria-label="日窗成效">
<div class="top"><b>上架效果</b><span class="meta">7日趨勢圖｜藍Views・橙上架｜{"線上刷" if snap.get("stats_mode") == "online" else "庫內 stats（刷 Views→口令「同步線上數據」）"}</span></div>
{day_cal}
</section>
<section class="sec" aria-label="按人名近4週">
<div class="top"><b>按人名成效</b><span class="meta">近4週同屏｜中文名｜點表頭排序</span></div>
{name_cal}
</section>
{"".join(cards)}
<script>
{_sort_js()}
{_cal_pager_js()}
</script>
</body>
</html>
"""


def render_html_pm(snap: dict[str, Any]) -> str:
    """寄 PM 簡化版：無目標畫像／按人名；上架效果僅日彙總。"""
    windows = snap.get("windows") or {}
    day_cal = _day_cal_html(windows, episodes=False)
    cards: list[str] = []
    for p in snap.get("products") or []:
        dev = p.get("dev") or {}
        ef = p.get("effect") or {}
        online = bool(dev.get("online"))
        pill = (
            '<span class="pill ok">在線</span>'
            if online
            else '<span class="pill bad">軟下線</span>'
        )
        if not online and dev.get("reason"):
            pill += f'<span class="pill mute">{html.escape(str(dev["reason"]))}</span>'
        checks = "".join(_chk_html(c) for c in (dev.get("checks") or []))
        win = ef.get("windows") or {}
        r7 = _rollup_day_windows(win)
        if ef.get("applicable"):
            ef_body = f"""
<div class="efgrid">
<div class="ef"><div class="l">近7天上架</div><div class="v">{int(r7.get("n") or 0)}</div></div>
<div class="ef"><div class="l">近7天 Views</div><div class="v">{int(r7.get("views") or 0):,}</div></div>
<div class="ef"><div class="l">近7天 0觀看</div><div class="v">{int(r7.get("zero_n") or 0)}</div></div>
<div class="ef"><div class="l">累計上架</div><div class="v">{int(ef.get("uploaded_n") or 0)}</div></div>
<div class="ef"><div class="l">累計 Views</div><div class="v">{int(ef.get("views") or 0):,}</div></div>
</div>
"""
        else:
            ef_body = f'<div class="note">{html.escape(str(ef.get("note") or "—"))}</div>'
        cards.append(
            f"""
<section class="pcard{" off" if not online else ""}" aria-label="{html.escape(str(p.get("code")))}">
<div class="phd"><b>{html.escape(str(p.get("code")))}</b><span>{pill}</span></div>
<div class="sum">{html.escape(str(p.get("summary") or "—"))}｜成熟度 {html.escape(str(dev.get("maturity") or "—"))}</div>
<div class="cols">
<div class="box"><h3>產品開發｜齊備 {html.escape(str(dev.get("score") or "—"))}</h3>
{checks}
</div>
<div class="box"><h3>成效｜近7天＋累計</h3>
{ef_body}
</div>
</div>
</section>
"""
        )
    stats_src = "線上刷" if snap.get("stats_mode") == "online" else "庫內 stats（刷 Views→口令「同步線上數據」）"
    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>產品管理（通知）</title>
<style>
{_css()}
</style>
</head>
<body>
<header class="top"><b>產品管理</b><span class="meta">通知簡版｜{html.escape(str(snap.get("updated_at") or ""))}</span></header>
{_stats_source_html(snap)}
{_audience_html(snap.get("audience") or {})}
<section class="sec" aria-label="日窗成效">
<div class="top"><b>上架效果</b><span class="meta">7日趨勢圖｜藍Views・橙上架｜{stats_src}</span></div>
{day_cal}
</section>
{"".join(cards)}
<script>
{_cal_pager_js()}
</script>
</body>
</html>
"""


def write_status_html(snap: dict[str, Any]) -> Path:
    STATUS_HTML.write_text(render_html(snap), encoding="utf-8")
    return STATUS_HTML


def open_status_html(path: Path | None = None, *, lan: bool = False) -> None:
    """reports-http + Opera（8765｜禁編輯器內開）。"""
    target = path or STATUS_HTML
    from reports_local_http import open_report_in_browser  # noqa: WPS433

    open_report_in_browser(
        "PRODUCT_STATUS.html",
        lan=lan,
        prefer_http=lan,
        fallback=target,
        log_label="product",
    )


def emit_product_event(
    snap: dict[str, Any],
    *,
    html_path: Path | None = None,
    host: str = "MBP",
) -> dict[str, Any]:
    """產品管理 → 紀錄工人（kind=product→pm｜notify=true｜經管家寄）。"""
    from catalog_report_emit import emit as record_emit  # noqa: WPS433

    try:
        html_rel = (
            html_path.relative_to(OUT).as_posix()
            if html_path is not None
            else PRODUCT_STATUS_REL
        )
    except ValueError:
        html_rel = str(html_path) if html_path else PRODUCT_STATUS_REL
    kpi = snap.get("kpi") or {}
    note = (
        f"產品管理｜近7天上架 {int(kpi.get('last7_n') or 0)}｜"
        f"Views {int(kpi.get('last7_views') or 0)}｜"
        f"今天 {int(kpi.get('today_n') or 0)}"
    )[:160]
    payload = {
        "one_liner": note,
        "html_path": html_rel,
        "public_url": PRODUCT_STATUS_SHARE_URL,
        "kpi": {
            "today_n": kpi.get("today_n"),
            "today_views": kpi.get("today_views"),
            "last7_n": kpi.get("last7_n"),
            "last7_views": kpi.get("last7_views"),
            "yesterday_n": kpi.get("yesterday_n"),
            "yesterday_views": kpi.get("yesterday_views"),
            "online_n": kpi.get("online_n"),
            "product_n": kpi.get("product_n"),
            "removed_n": kpi.get("removed_n"),
        },
        "updated_at": snap.get("updated_at"),
    }
    host_bit = (host or "MBP").strip() or "MBP"
    if host_bit.lower() in ("mini", "min"):
        host_bit = "Mini"
    rec = record_emit(
        host=host_bit,
        action="product_status",
        note=note,
        payload=payload,
        notify=True,
        refresh=False,
    )
    return {"id": rec.get("event_id"), **rec}


def steward_send_product(event_id: str) -> dict[str, Any]:
    """硬：外寄唯 notify_steward --send --event-id（禁直 SMTP）。"""
    eid = (event_id or "").strip()
    if not eid:
        return {"ok": False, "error": "無 event_id"}
    try:
        r = subprocess.run(
            [
                sys.executable,
                str(SYSTEM / "notify_steward.py"),
                "--send",
                "--event-id",
                eid,
            ],
            cwd=str(OUT),
            env=os.environ.copy(),
            capture_output=True,
            text=True,
            timeout=180,
        )
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
    tail = (r.stdout or "").strip().splitlines()[-2:] or []
    if r.returncode == 0:
        return {"ok": True, "event_id": eid, "detail": "｜".join(tail)}
    err = (r.stderr or r.stdout or "").strip()[:240]
    return {"ok": False, "event_id": eid, "error": f"rc={r.returncode}｜{err}"}


def _retired_exit_code() -> int | None:
    if not PRODUCT_STATUS_OFF.is_file():
        return None
    # 硬：有 .off 禁寫報／寄 PM（退出 2）
    try:
        body = PRODUCT_STATUS_OFF.read_text(encoding="utf-8")
    except OSError:
        body = ""
    note = next(
        (
            ln.strip().lstrip("#").strip()
            for ln in body.splitlines()
            if ln.strip() and not ln.strip().startswith("# 禁")
        ),
        "產品管理已撤",
    )
    print(f"OFF: {note}", file=sys.stderr)
    print(
        "替代：python3 ops/template/WEEK/flash_lifecycle_print.py --open｜"
        "同步線上數據",
        file=sys.stderr,
    )
    return 2


def main() -> int:
    retired = _retired_exit_code()
    if retired is not None:
        return retired
    ap = argparse.ArgumentParser(
        description=f"產品管理｜成效＋受眾｜最近 {DAY_ROLLING_N} 天 public＋近 {NAME_ROLLING_W} 週按人名"
    )
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--online-only", action="store_true", help="只列在線（有門牌檔）")
    ap.add_argument("--no-open", action="store_true", help="只寫 HTML 不開瀏覽器")
    ap.add_argument("--no-html", action="store_true", help="只 stdout／json（不寫畫面）")
    ap.add_argument(
        "--online",
        action="store_true",
        help="本輪另刷近7日出貨 videos.list（吃配額）｜常態用「同步線上數據」",
    )
    ap.add_argument(
        "--no-online",
        action="store_true",
        help="相容｜預設已不打 YT",
    )
    ap.add_argument(
        "--steward-send",
        action="store_true",
        help="相容｜預設已寄 PM",
    )
    ap.add_argument(
        "--no-steward-send",
        action="store_true",
        help="除錯用｜禁常態（預設每次寄 PM）",
    )
    ap.add_argument(
        "--lan",
        action="store_true",
        help="外開時 8765 監聽 0.0.0.0（他機同網段可讀報表）",
    )
    args = ap.parse_args()
    steward_send = not args.no_steward_send
    do_online = bool(args.online) and not args.no_online
    effect_note = EFFECT_NOTE_ONLINE if do_online else EFFECT_NOTE_DB
    if do_online:
        refresh_effect_window_online()
    else:
        print(
            "[product_list] stats=DB｜未打 YT API｜要刷 Views→「同步線上數據」或 --online",
            flush=True,
        )
    snap = build_snapshot(online_only=args.online_only, effect_note=effect_note)
    html_path: Path | None = None
    show_html = not args.no_html and not args.json
    if show_html or steward_send:
        html_path = write_status_html(snap)
    send_bit = ""
    mail_fail = False
    if steward_send:
        if html_path is None:
            html_path = write_status_html(snap)
        ev = emit_product_event(snap, html_path=html_path)
        eid = str(ev.get("id") or "")
        if not eid:
            mail_fail = True
            send_bit = "｜寄 PM 失敗｜無 event_id"
            print("[product_list] ERROR steward-send｜無 event_id", flush=True)
        else:
            sent = steward_send_product(eid)
            if sent.get("ok"):
                send_bit = f"｜已寄 PM event={eid}"
            else:
                mail_fail = True
                send_bit = f"｜寄 PM 失敗｜{sent.get('error') or sent}"
                print(f"[product_list] ERROR steward-send｜{sent}", flush=True)
    if args.json:
        out = dict(snap)
        for p in out.get("products") or []:
            if isinstance(p, dict) and isinstance(p.get("effect"), dict):
                p["effect"].pop("episodes", None)
        if html_path is not None:
            try:
                out["html"] = html_path.relative_to(OUT).as_posix()
            except ValueError:
                out["html"] = str(html_path)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 1 if mail_fail else 0
    if show_html and not args.no_open and html_path is not None:
        open_status_html(html_path, lan=bool(args.lan))
    text = render_table(snap)
    if html_path is not None:
        try:
            rel = html_path.relative_to(OUT).as_posix()
        except ValueError:
            rel = str(html_path)
        open_bit = "未開瀏覽器" if args.no_open else "已開 Opera（8765）"
        if steward_send:
            mail_bit = send_bit or "｜寄 PM 未執行"
        else:
            mail_bit = "｜未寄信"
        text += (
            f"\n\n### 畫面\n**產品管理** `{rel}`（{open_bit}｜"
            f"{mail_bit.lstrip('｜') if mail_bit else '未寄'}）"
        )
    elif steward_send and send_bit:
        text += f"\n\n### 寄信\n{send_bit.lstrip('｜')}"
    print(text)
    return 1 if mail_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
