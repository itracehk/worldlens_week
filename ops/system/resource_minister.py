#!/usr/bin/env python3
"""【資源大臣】— 全工序資源登記（免費／花錢｜2026-11-28）。

正本：`runs/OPS_CATALOG.json` → `commands.rate_card.resource_minister`
鏡像：`catalog_report_emit` 收尾自動 `mirror_from_emit`（白名單 action）
手動：`register --pick …`

用法：
  python3 ops/system/resource_minister.py register --pick K05 --slug <ep>
  python3 ops/system/resource_minister.py status --last 40
  python3 ops/system/resource_minister.py backfill --from-changes --from-catalog
  python3 ops/system/resource_minister.py report --write   # 8765 + Opera 外開 HTML
  python3 ops/system/resource_minister.py report --write --lan  # 區網可訪問
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from zoneinfo import ZoneInfo

    _TPE = ZoneInfo("Asia/Taipei")
except ImportError:
    _TPE = None  # type: ignore[misc, assignment]

from _paths import OUT, SYSTEM, setup
from reports_http_nav import nav_bar, nav_bar_css  # noqa: E402

setup()

CATALOG = OUT / "runs" / "OPS_CATALOG.json"
CHANGES = OUT / "reports" / "CHANGES.jsonl"
LEDGER_DIR = OUT / "runs" / "resource_minister"
LEDGER = LEDGER_DIR / "ledger.jsonl"
REPORT_MD = OUT / "reports" / "RESOURCE_MINISTER.md"
REPORT_HTML = OUT / "reports" / "RESOURCE_MINISTER.html"
MINISTER_UI_MERGED = False  # 硬｜獨立 reports/RESOURCE_MINISTER.html（OPS｜2026-11-30）
REPORT_JSON = OUT / "runs" / "resource_minister" / "dashboard.json"
DEPENDENCY_JSON = OUT / "runs" / "resource_minister" / "dependency.json"
FLASH_CAT = OUT / "ops" / "template" / "FLASH" / "WEEK_CATALOG.json"
WEEK_CAT = OUT / "ops" / "template" / "WEEK" / "WEEK_CATALOG.json"

# flash 主鏈（估下游爆炸半徑；K05／K06 同階互斥）
PRODUCTION_PATH = ("K01", "K02", "K03", "K05", "K06", "M01", "M10", "M02", "M03")
PICK_ORDER = {p: i * 10 for i, p in enumerate(PRODUCTION_PATH)}

RESOURCE_CRISIS: dict[str, dict[str, Any]] = {
    "cursor": {
        "risk": 5,
        "label": "寫作核心",
        "if_down": "選題／寫稿／無頭入庫全停｜Mini 寫作段死亡",
        "substitute": "無（須 Composer Standard）",
    },
    "token": {
        "risk": 5,
        "label": "寫作核心",
        "if_down": "同 cursor｜LLM 輸出斷",
        "substitute": "無",
    },
    "edge_tts": {
        "risk": 5,
        "label": "製片核心",
        "if_down": "無音檔→錄像／入隊／發佈鏈全停",
        "substitute": "無雲端 TTS 備援",
    },
    "ffmpeg": {
        "risk": 5,
        "label": "製片核心",
        "if_down": "無竖片→佇列不消化",
        "substitute": "無",
    },
    "youtube_upload": {
        "risk": 4,
        "label": "發佈閘",
        "if_down": "片做好上不了線｜queue 堆積",
        "substitute": "手動 Studio（非 cron）",
    },
    "youtube_other": {
        "risk": 3,
        "label": "發佈選配",
        "if_down": "封面 API／清單類卡",
        "substitute": "跳 M03／人工",
    },
    "quota": {
        "risk": 4,
        "label": "API 配額",
        "if_down": "上載／縮圖日桶耗盡→發佈停",
        "substitute": "隔日桶／降頻",
    },
    "google_api": {
        "risk": 4,
        "label": "OAuth／Google",
        "if_down": "YT OAuth／token 失效→發佈／sync 停",
        "substitute": "重授權（人工）",
    },
    "openart": {
        "risk": 2,
        "label": "備資源花錢",
        "if_down": "僅 **新人頭** 路徑停",
        "substitute": "K05 庫頭／commons",
    },
    "credit": {
        "risk": 2,
        "label": "備資源花錢",
        "if_down": "同 openart",
        "substitute": "K05",
    },
    "wiki": {
        "risk": 3,
        "label": "公開備資源",
        "if_down": "K05 掛庫／百科失敗→備資源段卡",
        "substitute": "commons／庫頭",
    },
    "commons": {
        "risk": 3,
        "label": "公開備資源",
        "if_down": "肖像來源斷→K05 卡",
        "substitute": "wiki／庫頭",
    },
    "portrait_library": {
        "risk": 3,
        "label": "公開備資源",
        "if_down": "無庫頭→多數集無法 $0 備圖",
        "substitute": "K06 OpenArt（花錢）",
    },
    "smtp": {
        "risk": 1,
        "label": "通知",
        "if_down": "PM／客戶信沉默｜**產線可續**",
        "substitute": "tg／event_log",
    },
    "tg": {
        "risk": 1,
        "label": "通知",
        "if_down": "TG 通知停｜**產線可續**",
        "substitute": "smtp／event_log",
    },
}

RISK_LABEL = {5: "致命", 4: "高", 3: "中", 2: "低", 1: "邊緣"}

# 稅表未單列鍵→實際工序（依賴半徑用）
RESOURCE_PICK_ALIAS: dict[str, list[str]] = {
    "google_api": ["M02", "M03", "L07"],
    "quota": ["M02", "M03", "L07"],
    "youtube_api": ["M02", "M03", "L07"],
}

EVENTS = OUT / "runs" / "event_log" / "events.jsonl"

# 與 `ops_fire_alert.classify_event` 對齊
FIRE_CATEGORY_RESOURCES: dict[str, list[str]] = {
    "youtube_api": ["quota", "google_api", "youtube_other", "youtube_upload"],
    "queue_blocked": ["quota", "youtube_other", "youtube_upload"],
    "agent_fail": ["cursor", "token"],
    "openart_credits": ["openart", "credit"],
    "queue_stuck": [],
    "intake_blocked": ["openart", "portrait_library"],
    "produce_blocked": ["ffmpeg", "edge_tts"],
}

FIRE_SRC_RESOURCES: dict[str, list[str]] = {
    "thumb_failed": ["youtube_other", "quota", "google_api"],
    "upload_failed": ["youtube_upload", "quota", "google_api"],
    "queue_failed": ["quota", "youtube_other"],
    "agent_fail": ["cursor", "token"],
    "produce_failed": ["ffmpeg", "edge_tts"],
    "intake_blocked": ["openart", "credit"],
    "failed": ["ffmpeg", "edge_tts"],
    "mark_failed": ["ffmpeg"],
}

FIRE_NOTE_CATEGORY_RE = re.compile("\u706b\u8b66\uFF5C([^\uFF5C]+)")
FIRE_SRC_RE = re.compile(r"src=([a-z_]+)")

FAIL_ACTIONS = frozenset(
    {
        "thumb_failed",
        "upload_failed",
        "queue_failed",
        "agent_fail",
        "produce_failed",
        "intake_blocked",
        "failed",
        "mark_failed",
    }
)

ALIASES = {
    "影片備公開資源": "K05",
    "影片備自製資源": "K06",
    "影片選題": "K01",
    "影片選題過": "K02",
    "影片寫文稿": "K03",
    "影片錄音": "M01",
    "影片錄像": "M10",
    "影片發佈": "M02",
    "影片上載": "M02",
    "影片上封面": "M03",
    "匯報發佈": "L07",
    "匯報錄音": "L05",
    "匯報錄像": "L06",
}

# emit action → (pick, cmd, extra_free, extra_paid, skip_openart)
MIRROR_PLAIN: dict[str, tuple[str, str, list[str], list[str], bool]] = {
    "topic_candidates": ("K01", "影片選題", ["smtp"], ["cursor", "token"], False),
    "topic_lock": ("K02", "影片選題過", ["smtp", "tg"], ["cursor", "token"], False),
    "narration_write": ("K03", "影片寫文稿", [], ["cursor", "token"], False),
    "topic_rule_miss": ("K01", "影片選題", [], ["cursor", "token"], False),
    "portrait_intake": ("K06", "影片備自製資源", ["smtp"], ["openart", "credit"], False),
    "intake_enqueue": ("K06", "影片備自製資源", ["smtp"], [], True),
    "intake_blocked": ("K06", "影片備自製資源", [], [], True),
    "uploaded": ("M02", "影片發佈", ["tg"], ["youtube_upload", "quota"], False),
    "upload_failed": ("M02", "影片發佈", [], ["youtube_upload", "quota"], False),
    "week_upload": ("L07", "匯報發佈", ["tg"], ["youtube_upload", "quota"], False),
    "thumb_only": ("M03", "影片上封面", [], ["youtube_other", "quota"], False),
    "thumb_applied": ("M03", "影片上封面", [], ["youtube_other", "quota"], False),
    "notify_client_public": ("M02", "發放客戶通知", ["smtp", "tg"], [], False),
}

MIRROR_ACTIONS = frozenset(MIRROR_PLAIN.keys()) | {"produced"}


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _tpe_today_ymd() -> str:
    now = datetime.now(_TPE or timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=_TPE or timezone.utc)
    local = now.astimezone(_TPE) if _TPE else now
    return local.date().isoformat()


def _at_to_tpe_ymd(at: str) -> str | None:
    s = (at or "").strip()
    if not s:
        return None
    try:
        if s.endswith("Z"):
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        else:
            dt = datetime.fromisoformat(s)
    except ValueError:
        if len(s) >= 10 and s[4] == "-" and s[7] == "-":
            return s[:10]
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    local = dt.astimezone(_TPE) if _TPE else dt
    return local.date().isoformat()


def filter_ledger_today(rows: list[dict], *, day_ymd: str | None = None) -> list[dict]:
    ymd = day_ymd or _tpe_today_ymd()
    out: list[dict] = []
    for r in rows:
        if _at_to_tpe_ymd(str(r.get("at") or "")) == ymd:
            out.append(r)
    return out


def build_minister_ui(*, today_only: bool = True) -> tuple[dict[str, Any], dict[str, Any]]:
    """OPS／生命週期嵌入用｜預設僅今日（台北）。"""
    all_rows = load_ledger()
    ymd = _tpe_today_ymd()
    rows = filter_ledger_today(all_rows, day_ymd=ymd) if today_only else all_rows
    agg = aggregate_by_resource(rows, skip_estimates=today_only)
    if today_only:
        agg["scope"] = "today"
        agg["scope_ymd"] = ymd
        agg["scope_label"] = f"今日 {ymd}（台北）"
    dep = compute_dependency(
        agg,
        rows,
        fire_day_ymd=ymd if today_only else None,
    )
    return agg, dep


def _load_taxonomy() -> dict:
    default = {
        "minister_label": "資源大臣",
        "free": {
            "wiki": "Wiki／百科",
            "commons": "Commons 下載",
            "edge_tts": "曉伊語音（Edge TTS）",
            "ffmpeg": "ffmpeg 本機",
            "portrait_library": "庫頭下載／重用",
            "smtp": "SMTP",
            "tg": "Telegram 通知",
        },
        "paid": {
            "token": "LLM tokens（含 Cursor 池）",
            "cursor": "Cursor 訂閱／Composer",
            "credit": "點數／credits（含 OpenArt）",
            "openart": "OpenArt credits",
            "quota": "泛用 API quota",
            "youtube_upload": "YouTube Upload 日桶",
            "youtube_other": "YT Data API other 日桶",
            "google_api": "Google API（OAuth／清單／縮圖等）",
        },
    }
    if not CATALOG.is_file():
        return default
    try:
        data = json.loads(CATALOG.read_text(encoding="utf-8"))
        rm = (data.get("commands") or {}).get("rate_card", {}).get("resource_minister")
        if isinstance(rm, dict):
            merged = {**default, **{k: v for k, v in rm.items() if k in ("minister_label", "free", "paid")}}
            if isinstance(rm.get("free"), dict):
                merged["free"] = {**default["free"], **rm["free"]}
            if isinstance(rm.get("paid"), dict):
                merged["paid"] = {**default["paid"], **rm["paid"]}
            return merged
    except (json.JSONDecodeError, OSError):
        pass
    return default


def _stage_from_catalog(pick: str) -> dict[str, list[str]] | None:
    if not CATALOG.is_file():
        return None
    try:
        data = json.loads(CATALOG.read_text(encoding="utf-8"))
        sd = (
            (data.get("commands") or {})
            .get("rate_card", {})
            .get("resource_minister", {})
            .get("stage_default", {})
        )
        row = sd.get(pick)
        if isinstance(row, dict):
            return {
                "free": list(row.get("free") or []),
                "paid": list(row.get("paid") or []),
            }
    except (json.JSONDecodeError, OSError):
        pass
    return None


def _host() -> str:
    return (os.environ.get("WORLDLENS_HOST") or "MBP").strip() or "MBP"


def _merge_lists(base: list[str], extra: list[str]) -> list[str]:
    out: list[str] = []
    for x in base + extra:
        t = (x or "").strip()
        if t and t not in out:
            out.append(t)
    return out


def _parse_openart_credits(note: str) -> int:
    m = re.search(r"credits≈(\d+)", note or "")
    return int(m.group(1)) if m else 0


def _product_from_slug(slug: str | None) -> str:
    s = (slug or "").lower()
    if s.startswith("week_") or s.startswith("rd_") or "/week_" in s:
        return "匯報"
    return "flash"


def _ensure_ledger_dir() -> None:
    LEDGER_DIR.mkdir(parents=True, exist_ok=True)


def _ledger_key_set() -> set[str]:
    keys: set[str] = set()
    if not LEDGER.is_file():
        return keys
    for line in LEDGER.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        k = (row.get("ledger_key") or "").strip()
        if k:
            keys.add(k)
    return keys


def append_ledger(
    *,
    ledger_key: str,
    source: str,
    at: str | None,
    host: str | None,
    slug: str | None,
    payload: dict[str, Any],
    disposition: str | None = None,
    extra: dict[str, Any] | None = None,
) -> bool:
    """獨立帳本 append（去重 ledger_key）。"""
    k = (ledger_key or "").strip()
    if not k:
        return False
    known = _ledger_key_set()
    if k in known:
        return False
    _ensure_ledger_dir()
    row: dict[str, Any] = {
        "ledger_key": k,
        "source": (source or "")[:40],
        "at": at or _now_iso(),
        "host": host or _host(),
        "slug": slug,
        "disposition": disposition,
        "payload": payload,
    }
    if extra:
        row.update(extra)
    with LEDGER.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return True


def disposition_label(*, product: str, item: dict[str, Any] | None) -> str:
    if not item:
        return "未知"
    stage = (item.get("stage") or "").strip().lower()
    yt = item.get("youtube") if isinstance(item.get("youtube"), dict) else {}
    priv = (yt.get("privacy") or yt.get("upload_status") or "").strip().lower()
    if stage == "deleted" or priv == "deleted":
        return "下架"
    if stage in {"failed", "skipped", "blocked"}:
        return "作廢"
    if stage == "uploaded":
        if priv == "public":
            return "在線"
        if priv in {"", "private", "unlisted"}:
            return "已上載"
        return "已上載"
    if stage in {"draft", "queued", "producing", "produced", "uploading"}:
        return "製作中"
    return stage or "未知"


def _mirror_plan(action: str, note: str) -> tuple[str, str, list[str], list[str], bool, dict[str, Any]] | None:
    act = (action or "").strip()
    if not act or act == "resource_register":
        return None
    pick, cmd, ef, ep, skip_oa = "", "", [], [], True
    amounts: dict[str, Any] = {}
    if act in MIRROR_PLAIN:
        pick, cmd, ef, ep, skip_oa = MIRROR_PLAIN[act]
    elif act == "produced":
        if "stage=audio" in (note or ""):
            pick, cmd = "M01", "影片錄音"
        else:
            pick, cmd = "M10", "影片錄像"
        ef, ep, skip_oa = [], [], True
    else:
        return None
    if act == "portrait_intake":
        c = _parse_openart_credits(note)
        if c > 0:
            amounts["openart_credits"] = c
        else:
            skip_oa = True
    if act == "intake_enqueue":
        skip_oa = True
    return pick, cmd, ef, ep, skip_oa, amounts


def _build_payload(
    *,
    pick: str,
    slug: str | None,
    product: str,
    cmd: str,
    note: str,
    extra_free: list[str] | None,
    extra_paid: list[str] | None,
    amounts: dict | None,
    skip_openart: bool,
) -> dict[str, Any]:
    pick = (pick or "").strip().upper()
    if pick == "K06" and skip_openart:
        base = _stage_from_catalog("K06_reuse") or _stage_from_catalog("K06")
    else:
        base = _stage_from_catalog(pick)
    if not base:
        base = {"paid": [], "free": []}

    paid = _merge_lists(base.get("paid") or [], extra_paid or [])
    free = _merge_lists(base.get("free") or [], extra_free or [])
    if skip_openart:
        paid = [p for p in paid if p not in ("openart", "credit")]

    tier = "mixed"
    if paid and not free:
        tier = "paid"
    elif free and not paid:
        tier = "free"

    tax = _load_taxonomy()
    return {
        "minister": tax.get("minister_label", "資源大臣"),
        "product": product,
        "pick": pick,
        "cmd": cmd or "",
        "tier": tier,
        "paid": paid,
        "free": free,
        "amounts": amounts or {},
        "mirror_note": (note or "")[:240],
    }


def register(
    *,
    pick: str,
    slug: str | None = None,
    product: str | None = None,
    cmd: str | None = None,
    note: str = "",
    extra_free: list[str] | None = None,
    extra_paid: list[str] | None = None,
    amounts: dict | None = None,
    skip_openart: bool = False,
) -> dict:
    """登記一工序（對外 CLI／工人直接呼叫）。"""
    prod = product or _product_from_slug(slug)
    payload = _build_payload(
        pick=pick,
        slug=slug,
        product=prod,
        cmd=cmd or "",
        note=note,
        extra_free=extra_free,
        extra_paid=extra_paid,
        amounts=amounts,
        skip_openart=skip_openart,
    )
    note_bits = [f"資源大臣｜{payload['pick']}｜{payload['tier']}"]
    if note:
        note_bits.append(note[:200])

    from catalog_report_emit import emit as report_emit  # noqa: WPS433

    os.environ["WORLDLENS_SKIP_RESOURCE_MIRROR"] = "1"
    event: dict[str, Any] = {}
    try:
        event = report_emit(
            host=_host(),
            action="resource_register",
            slug=slug,
            note="｜".join(note_bits),
            payload=payload,
            refresh=False,
        )
    finally:
        os.environ.pop("WORLDLENS_SKIP_RESOURCE_MIRROR", None)
    eid = str(event.get("event_id") or event.get("id") or "").strip()
    lk = f"chg_reg:{eid}:{payload['pick']}" if eid else f"live:{_now_iso()}:{payload['pick']}"
    append_ledger(
        ledger_key=lk,
        source="live_register",
        at=event.get("at"),
        host=event.get("host") or _host(),
        slug=slug,
        payload=payload,
        disposition=None,
    )
    return payload


def mirror_from_emit(
    *,
    action: str,
    slug: str | None,
    note: str,
    host: str | None = None,
) -> dict | None:
    """catalog_report_emit 收尾鏡像（禁遞迴）。"""
    act = (action or "").strip()
    if not act or act == "resource_register":
        return None
    if os.environ.get("WORLDLENS_SKIP_RESOURCE_MIRROR") == "1":
        return None

    plan = _mirror_plan(act, note)
    if not plan:
        return None
    pick, cmd, ef, ep, skip_oa, amounts = plan

    prod = _product_from_slug(slug)
    return register(
        pick=pick,
        slug=slug,
        product=prod,
        cmd=cmd,
        note=f"mirror:{act}｜{note[:160]}",
        extra_free=ef,
        extra_paid=ep,
        amounts=amounts or None,
        skip_openart=skip_oa,
    )


def load_ledger() -> list[dict]:
    if not LEDGER.is_file():
        return []
    rows: list[dict] = []
    for line in LEDGER.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def _load_catalog_items() -> list[tuple[str, str, dict[str, Any]]]:
    out: list[tuple[str, str, dict[str, Any]]] = []
    if FLASH_CAT.is_file():
        try:
            data = json.loads(FLASH_CAT.read_text(encoding="utf-8"))
            items = data.get("items") if isinstance(data.get("items"), dict) else {}
            for slug, item in items.items():
                if isinstance(item, dict):
                    out.append(("flash", slug, item))
        except (json.JSONDecodeError, OSError):
            pass
    if WEEK_CAT.is_file():
        try:
            data = json.loads(WEEK_CAT.read_text(encoding="utf-8"))
            items = data.get("items") if isinstance(data.get("items"), dict) else {}
            for slug, item in items.items():
                if isinstance(item, dict):
                    out.append(("匯報", slug, item))
        except (json.JSONDecodeError, OSError):
            pass
    return out


def _slug_pick_keys(rows: list[dict]) -> set[tuple[str | None, str]]:
    keys: set[tuple[str | None, str]] = set()
    for r in rows:
        payload = r.get("payload") if isinstance(r.get("payload"), dict) else {}
        pick = (payload.get("pick") or "").strip().upper()
        slug = (r.get("slug") or "").strip() or None
        if pick:
            keys.add((slug, pick))
    return keys


def backfill_from_changes(*, dry_run: bool = False) -> dict[str, int]:
    stats = Counter()
    if not CHANGES.is_file():
        return dict(stats)
    known = _ledger_key_set()
    catalog_disp: dict[str, str] = {
        slug: disposition_label(product=prod, item=it)
        for prod, slug, it in _load_catalog_items()
    }
    for line in CHANGES.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        action = (row.get("action") or "").strip()
        slug = (row.get("slug") or "").strip() or None
        eid = str(row.get("event_id") or row.get("id") or "").strip()
        at = row.get("at") or ""
        host = row.get("host") or _host()
        note = row.get("note") or ""

        if action == "resource_register":
            after = row.get("after") if isinstance(row.get("after"), dict) else {}
            if not after.get("pick"):
                continue
            lk = f"chg_reg:{eid or at}:{after.get('pick')}"
            if lk in known:
                stats["skip_dup"] += 1
                continue
            if dry_run:
                stats["would_register"] += 1
                continue
            if append_ledger(
                ledger_key=lk,
                source="changes_register",
                at=at,
                host=host,
                slug=slug,
                payload=after,
                disposition=catalog_disp.get(slug or "", None),
            ):
                known.add(lk)
                stats["register"] += 1
            continue

        if action not in MIRROR_ACTIONS:
            continue
        plan = _mirror_plan(action, note)
        if not plan:
            continue
        pick, cmd, ef, ep, skip_oa, amounts = plan
        prod = _product_from_slug(slug)
        payload = _build_payload(
            pick=pick,
            slug=slug,
            product=prod,
            cmd=cmd,
            note=f"backfill:{action}｜{note[:160]}",
            extra_free=ef,
            extra_paid=ep,
            amounts=amounts or None,
            skip_openart=skip_oa,
        )
        lk = f"chg_mir:{eid or at}:{action}"
        if lk in known:
            stats["skip_dup"] += 1
            continue
        if dry_run:
            stats["would_mirror"] += 1
            continue
        if append_ledger(
            ledger_key=lk,
            source="changes_mirror",
            at=at,
            host=host,
            slug=slug,
            payload=payload,
            disposition=catalog_disp.get(slug or "", None),
            extra={"mirror_action": action},
        ):
            known.add(lk)
            stats["mirror"] += 1
    return dict(stats)


def backfill_from_catalog(*, dry_run: bool = False) -> dict[str, int]:
    """庫態補洞：K05／製片工序（CHANGES 未 mirror 者）。"""
    stats = Counter()
    ledger_rows = load_ledger()
    have = _slug_pick_keys(ledger_rows)

    for product, slug, item in _load_catalog_items():
        disp = disposition_label(product=product, item=item)
        narr = item.get("narration_uri")
        portrait = item.get("portrait") if isinstance(item.get("portrait"), dict) else {}
        deliver = item.get("deliver") if isinstance(item.get("deliver"), dict) else {}
        yt = item.get("youtube") if isinstance(item.get("youtube"), dict) else {}
        plans: list[tuple[str, str]] = []

        oa = portrait.get("openart_history_id") or portrait.get("openart_resource_id")
        if portrait.get("file_uri") or portrait.get("library_slug"):
            if oa:
                plans.append(("K06", "影片備自製資源"))
            else:
                plans.append(("K05", "影片備公開資源"))
        if narr:
            plans.append(("M01", "影片錄音"))
        if deliver.get("vertical_uri") or deliver.get("thumb_uri"):
            plans.append(("M10", "影片錄像"))
        if yt.get("video_id") or item.get("upload_history"):
            pick = "L07" if product == "匯報" else "M02"
            cmd = "匯報發佈" if product == "匯報" else "影片發佈"
            plans.append((pick, cmd))
        if deliver.get("thumb_uri") and yt.get("thumb_status"):
            plans.append(("M03", "影片上封面"))

        for pick, cmd in plans:
            if (slug, pick) in have:
                stats["skip_have"] += 1
                continue
            skip_oa = pick == "K06" and not oa
            amounts: dict[str, Any] = {}
            if pick == "K06" and oa:
                amounts["openart_credits"] = 30
            payload = _build_payload(
                pick=pick,
                slug=slug,
                product=product,
                cmd=cmd,
                note=f"catalog_infer｜{disp}",
                extra_free=None,
                extra_paid=None,
                amounts=amounts or None,
                skip_openart=skip_oa,
            )
            lk = f"cat:{slug}:{pick}"
            if dry_run:
                stats["would_infer"] += 1
                have.add((slug, pick))
                continue
            if append_ledger(
                ledger_key=lk,
                source="catalog_infer",
                at=item.get("updated_at") or _now_iso(),
                host=_host(),
                slug=slug,
                payload=payload,
                disposition=disp,
            ):
                stats["infer"] += 1
                have.add((slug, pick))
    return dict(stats)


OPENART_DEFAULT_CREDITS = 30


def _iter_emit_rows() -> list[dict[str, Any]]:
    """event_log + CHANGES 去重（估用量）。"""
    seen: set[str] = set()
    rows: list[dict[str, Any]] = []
    for path in (EVENTS, CHANGES):
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            eid = str(ev.get("id") or ev.get("event_id") or "").strip()
            key = eid or f"{ev.get('at','')}:{ev.get('action')}:{ev.get('slug')}"
            if key in seen:
                continue
            seen.add(key)
            rows.append(ev)
    return rows


def _catalog_facts() -> dict[str, int]:
    facts = {
        "narration_eps": 0,
        "vertical_eps": 0,
        "youtube_eps": 0,
        "library_portrait_eps": 0,
        "openart_portrait_catalog": 0,
    }
    for _prod, _slug, item in _load_catalog_items():
        if item.get("narration_uri"):
            facts["narration_eps"] += 1
        deliver = item.get("deliver") if isinstance(item.get("deliver"), dict) else {}
        if deliver.get("vertical_uri"):
            facts["vertical_eps"] += 1
        yt = item.get("youtube") if isinstance(item.get("youtube"), dict) else {}
        if yt.get("video_id"):
            facts["youtube_eps"] += 1
        portrait = item.get("portrait") if isinstance(item.get("portrait"), dict) else {}
        if portrait.get("openart_history_id") or portrait.get("openart_resource_id"):
            facts["openart_portrait_catalog"] += 1
        elif portrait.get("library_slug") or portrait.get("file_uri"):
            facts["library_portrait_eps"] += 1
    return facts


def compute_usage_estimates() -> dict[str, dict[str, Any]]:
    """依實際產出／事件 DB 估用量（非僅工序登記）。"""
    facts = _catalog_facts()
    emit_rows = _iter_emit_rows()

    credits_sum = 0
    openart_heads: set[str] = set()
    portrait_library_heads: set[str] = set()

    for ev in emit_rows:
        act = (ev.get("action") or "").strip()
        note = ev.get("note") or ""
        if act == "portrait_intake":
            m = re.search(r"credits≈(\d+)", note)
            credits = int(m.group(1)) if m else 0
            lm = re.search(r"library=([^\s]+)", note)
            hm = re.search(r"historyId=([^\s]+)", note)
            rm = re.search(r"resourceId=([^\s]+)", note)
            hid = (hm.group(1) if hm else "").strip()
            rid = (rm.group(1) if rm else "").strip()
            lib = lm.group(1).strip() if lm else ""
            pending = (not hid and not rid) or "pending" in f"{hid} {rid}".lower()
            if credits > 0:
                credits_sum += credits
                if lib:
                    openart_heads.add(lib)
            elif lib and not pending:
                credits_sum += OPENART_DEFAULT_CREDITS
                openart_heads.add(lib)
            elif lib:
                portrait_library_heads.add(lib)

    slugs_write: set[str] = set()
    slugs_narration: set[str] = set()
    smtp_n = 0
    tg_n = 0
    yt_upload_n = 0
    yt_thumb_n = 0

    for ev in emit_rows:
        act = (ev.get("action") or "").strip()
        slug = (ev.get("slug") or "").strip() or None
        note = ev.get("note") or ""
        if act in ("topic_candidates", "topic_lock", "topic_rule_miss", "narration_write"):
            if slug:
                slugs_write.add(slug)
            if act == "narration_write" and slug:
                slugs_narration.add(slug)
        if act in ("topic_candidates", "topic_lock", "narration_write", "intake_enqueue", "portrait_intake"):
            smtp_n += 1
        if act in ("uploaded", "week_upload", "topic_lock", "notify_client_public"):
            tg_n += 1
        if act == "uploaded":
            yt_upload_n += 1
        if act in ("thumb_failed", "thumb_only", "thumb_applied"):
            yt_thumb_n += 1

    head_n = len(openart_heads)
    if not credits_sum and head_n:
        credits_sum = head_n * OPENART_DEFAULT_CREDITS

    write_eps = len(slugs_write) or facts["narration_eps"]
    narr_eps = len(slugs_narration) or facts["narration_eps"]

    out: dict[str, dict[str, Any]] = {
        "openart": {
            "amount": credits_sum,
            "unit": "credits",
            "label": f"≈{credits_sum} credits｜{head_n} 顆新頭",
            "method": "portrait_intake credits≈／historyId 非 pending",
        },
        "credit": {
            "amount": credits_sum,
            "unit": "credits",
            "label": f"≈{credits_sum} credits",
            "method": "同 openart",
        },
        "edge_tts": {
            "amount": narr_eps,
            "unit": "集",
            "label": f"≈{narr_eps} 集配音",
            "method": "narration_write slug ∪ 庫 narration_uri",
        },
        "ffmpeg": {
            "amount": facts["vertical_eps"],
            "unit": "支",
            "label": f"≈{facts['vertical_eps']} 支出片",
            "method": "FLASH 庫 deliver.vertical_uri",
        },
        "portrait_library": {
            "amount": facts["library_portrait_eps"],
            "unit": "集",
            "label": f"≈{facts['library_portrait_eps']} 集庫頭｜{len(portrait_library_heads)} 庫 slug",
            "method": "庫 portrait 無 OpenArt id",
        },
        "wiki": {
            "amount": facts["library_portrait_eps"],
            "unit": "集",
            "label": f"≈{facts['library_portrait_eps']} 集 $0 備圖",
            "method": "K05 路徑｜庫頭為主",
        },
        "commons": {
            "amount": facts["library_portrait_eps"],
            "unit": "集",
            "label": f"≈{facts['library_portrait_eps']} 集",
            "method": "併入 K05 庫頭口徑",
        },
        "youtube_upload": {
            "amount": facts["youtube_eps"],
            "unit": "支",
            "label": f"≈{facts['youtube_eps']} 支上載｜emit uploaded×{yt_upload_n}",
            "method": "庫 video_id ∪ 上載事件",
        },
        "youtube_other": {
            "amount": yt_thumb_n,
            "unit": "次",
            "label": f"≈{yt_thumb_n} 次封面 API",
            "method": "thumb_* 事件",
        },
        "quota": {
            "amount": yt_upload_n + yt_thumb_n,
            "unit": "次",
            "label": f"≈{yt_upload_n + yt_thumb_n} 次 API 粗估",
            "method": "uploaded + thumb 事件",
        },
        "google_api": {
            "amount": facts["youtube_eps"] + yt_thumb_n,
            "unit": "次",
            "label": f"≈{facts['youtube_eps'] + yt_thumb_n} 次 YT 粗估",
            "method": "上載支數 + 封面 API",
        },
        "cursor": {
            "amount": write_eps,
            "unit": "集",
            "label": f"≈{write_eps} 集寫作",
            "method": "topic_lock｜rule_miss｜narration slug 去重",
        },
        "token": {
            "amount": write_eps,
            "unit": "集",
            "label": f"≈{write_eps} 集 LLM",
            "method": "同寫作集數（非 token 絕對值）",
        },
        "smtp": {
            "amount": smtp_n,
            "unit": "次",
            "label": f"≈{smtp_n} 次 SMTP",
            "method": "選題／文稿／入隊相關 emit",
        },
        "tg": {
            "amount": tg_n,
            "unit": "次",
            "label": f"≈{tg_n} 次 TG",
            "method": "上載／選題鎖 emit",
        },
    }
    yt_api = facts["youtube_eps"] + yt_thumb_n
    out["youtube_api"] = {
        "amount": yt_api,
        "unit": "次",
        "label": f"≈{facts['youtube_eps']} 上載 + {yt_thumb_n} 封面 API",
        "method": "合併 upload + thumb",
    }
    return out


def merge_estimates_into_agg(agg: dict[str, Any], estimates: dict[str, dict[str, Any]]) -> None:
    for block in ("free", "paid"):
        for row in agg.get(block) or []:
            if not isinstance(row, dict):
                continue
            est = estimates.get(str(row.get("key") or ""))
            if not est:
                continue
            row["estimate"] = est
            row["amount_sum"] = int(est.get("amount") or 0)
    yt = agg.get("youtube_api")
    if isinstance(yt, dict) and estimates.get("youtube_api"):
        est = estimates["youtube_api"]
        yt["estimate"] = est
        yt["amount_sum"] = int(est.get("amount") or 0)


def _resolve_disposition(
    r: dict, cat_items: dict[str, tuple[str, dict[str, Any]]]
) -> str:
    slug = (r.get("slug") or "").strip()
    disp = r.get("disposition")
    if not disp and slug and slug in cat_items:
        p0, it0 = cat_items[slug]
        disp = disposition_label(product=p0, item=it0)
    return (disp or "未知").strip()


def aggregate_by_resource(rows: list[dict], *, skip_estimates: bool = False) -> dict[str, Any]:
    """依資源鍵彙總（非逐 slug）。"""
    tax = _load_taxonomy()
    cat_items = {slug: (prod, it) for prod, slug, it in _load_catalog_items()}
    free_labels: dict[str, str] = dict(tax.get("free") or {})
    paid_labels: dict[str, str] = dict(tax.get("paid") or {})

    raw: dict[str, dict[str, Any]] = {}

    def touch(key: str, *, slug: str | None, disp: str, amount: int = 0) -> None:
        k = (key or "").strip()
        if not k:
            return
        if k not in raw:
            raw[k] = {
                "key": k,
                "events": 0,
                "slugs": set(),
                "disp": Counter(),
                "amount_sum": 0,
            }
        raw[k]["events"] += 1
        if slug:
            raw[k]["slugs"].add(slug)
            raw[k]["disp"][disp] += 1
        if amount:
            raw[k]["amount_sum"] += amount

    slug_disp_seen: dict[str, str] = {}
    for r in rows:
        payload = r.get("payload") if isinstance(r.get("payload"), dict) else {}
        slug = (r.get("slug") or "").strip() or None
        disp = _resolve_disposition(r, cat_items)
        if slug:
            slug_disp_seen[slug] = disp
        amounts = payload.get("amounts") if isinstance(payload.get("amounts"), dict) else {}
        oa = int(amounts.get("openart_credits") or 0)
        for k in payload.get("free") or []:
            touch(str(k), slug=slug, disp=disp)
        for k in payload.get("paid") or []:
            extra = oa if k in ("openart", "credit") else 0
            touch(str(k), slug=slug, disp=disp, amount=extra)

    def row_dict(key: str, label: str, tier: str) -> dict[str, Any]:
        st = raw.get(key) or {
            "events": 0,
            "slugs": set(),
            "disp": Counter(),
            "amount_sum": 0,
        }
        return {
            "key": key,
            "label": label,
            "tier": tier,
            "events": st["events"],
            "slug_count": len(st["slugs"]),
            "disposition": dict(st["disp"]),
            "amount_sum": st["amount_sum"],
        }

    yt_upload = raw.get("youtube_upload") or {"events": 0, "slugs": set(), "disp": Counter()}
    yt_other = raw.get("youtube_other") or {"events": 0, "slugs": set(), "disp": Counter()}
    yt_slugs = set(yt_upload.get("slugs") or set()) | set(yt_other.get("slugs") or set())
    yt_disp = Counter(yt_upload.get("disp") or Counter())
    yt_disp.update(yt_other.get("disp") or Counter())
    yt_events = int(yt_upload.get("events") or 0) + int(yt_other.get("events") or 0)

    free_rows = [row_dict(k, free_labels.get(k, k), "free") for k in free_labels]
    paid_rows = [row_dict(k, paid_labels.get(k, k), "paid") for k in paid_labels]
    ga_row = next((r for r in paid_rows if r["key"] == "google_api"), None)
    if ga_row and ga_row["events"] == 0 and yt_events > 0:
        ga_row["events"] = yt_events
        ga_row["slug_count"] = len(yt_slugs)
        ga_row["disposition"] = dict(yt_disp)
        ga_row["label"] = "Google API（YT／OAuth｜推定＝YouTube 工序）"
    free_rows.sort(key=lambda x: (-x["events"], x["key"]))
    paid_rows.sort(key=lambda x: (-x["events"], x["key"]))

    youtube_api = {
        "key": "youtube_api",
        "label": "YouTube API（upload＋other）",
        "tier": "paid",
        "events": yt_events,
        "slug_count": len(yt_slugs),
        "disposition": dict(yt_disp),
        "amount_sum": 0,
        "keys": ["youtube_upload", "youtube_other"],
    }

    agg_out: dict[str, Any] = {
        "updated_at": _now_iso(),
        "ledger_rows": len(rows),
        "unique_slugs": len(slug_disp_seen),
        "slug_disposition": dict(Counter(slug_disp_seen.values())),
        "free": free_rows,
        "paid": paid_rows,
        "youtube_api": youtube_api,
        "labels": {"free": free_labels, "paid": paid_labels},
    }
    if not skip_estimates:
        estimates = compute_usage_estimates()
        merge_estimates_into_agg(agg_out, estimates)
        agg_out["usage_estimates"] = estimates
    return agg_out


def _load_stage_defaults_all() -> dict[str, dict[str, list[str]]]:
    if not CATALOG.is_file():
        return {}
    try:
        data = json.loads(CATALOG.read_text(encoding="utf-8"))
        sd = (
            (data.get("commands") or {})
            .get("rate_card", {})
            .get("resource_minister", {})
            .get("stage_default", {})
        )
    except (json.JSONDecodeError, OSError):
        return {}
    out: dict[str, dict[str, list[str]]] = {}
    for pick, row in sd.items():
        if not isinstance(row, dict):
            continue
        pk = str(pick).strip().upper()
        out[pk] = {
            "free": [str(x) for x in (row.get("free") or [])],
            "paid": [str(x) for x in (row.get("paid") or [])],
        }
    return out


def _static_resource_picks() -> dict[str, list[str]]:
    m: dict[str, set[str]] = defaultdict(set)
    for pick, row in _load_stage_defaults_all().items():
        for k in row.get("free") or []:
            m[k].add(pick)
        for k in row.get("paid") or []:
            m[k].add(pick)
    return {k: sorted(v, key=lambda p: PICK_ORDER.get(p, 999)) for k, v in m.items()}


def _observed_resource_picks(rows: list[dict]) -> dict[str, Counter[str]]:
    m: dict[str, Counter[str]] = defaultdict(Counter)
    for r in rows:
        payload = r.get("payload") if isinstance(r.get("payload"), dict) else {}
        pick = (payload.get("pick") or "").strip().upper()
        if not pick:
            continue
        for k in (payload.get("free") or []) + (payload.get("paid") or []):
            m[str(k)][pick] += 1
    return dict(m)


def _resource_row_lookup(agg: dict[str, Any]) -> dict[str, dict[str, Any]]:
    lookup: dict[str, dict[str, Any]] = {}
    for block in ("free", "paid"):
        for row in agg.get(block) or []:
            if isinstance(row, dict) and row.get("key"):
                lookup[str(row["key"])] = row
    yt = agg.get("youtube_api")
    if isinstance(yt, dict) and yt.get("key"):
        lookup["youtube_api"] = yt
        for sub in yt.get("keys") or []:
            if sub in lookup.get(sub, {}):
                pass
            base = lookup.get(str(sub))
            if base:
                lookup[str(sub)] = base
    return lookup


def _parse_fire_category_label(note: str) -> str:
    m = FIRE_NOTE_CATEGORY_RE.search(note or "")
    if not m:
        return ""
    raw = m.group(1).strip()
    low = raw.lower()
    if "youtube" in low or "api配額" in low or "配額" in raw:
        return "youtube_api"
    if "佇列" in raw or "queue" in low:
        return "queue_blocked"
    if "無頭" in raw or "agent" in low:
        return "agent_fail"
    return raw


def _resources_for_fire_event(
    *,
    category: str,
    src: str,
    note: str,
    action: str = "",
) -> list[str]:
    keys: list[str] = []
    for k in FIRE_CATEGORY_RESOURCES.get(category, []):
        if k not in keys:
            keys.append(k)
    for k in FIRE_SRC_RESOURCES.get(src, []):
        if k not in keys:
            keys.append(k)
    for k in FIRE_SRC_RESOURCES.get(action, []):
        if k not in keys:
            keys.append(k)
    if not keys:
        try:
            from ops_fire_alert import classify_event  # noqa: WPS433

            cat = classify_event(src or action or "fire_alarm", note, None)
            if cat:
                for k in FIRE_CATEGORY_RESOURCES.get(cat, []):
                    if k not in keys:
                        keys.append(k)
        except Exception:  # noqa: BLE001
            pass
    return keys


def aggregate_fire_from_events(
    *, fire_day_ymd: str | None = None
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """掃 event_log：火警報告＋失敗源事件 → 資源鍵歸因。"""
    summary: dict[str, Any] = {
        "fire_alarms": 0,
        "fail_events": 0,
        "categories": Counter(),
        "sources": Counter(),
        "event_log": str(EVENTS.relative_to(OUT)) if EVENTS.is_file() else None,
    }
    by_res: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "fire_alarm": 0,
            "fail_events": 0,
            "last_fire_at": None,
            "last_note": "",
            "categories": Counter(),
            "sources": Counter(),
        }
    )
    if not EVENTS.is_file():
        return {}, summary

    from ops_fire_alert import classify_event  # noqa: WPS433

    for line in EVENTS.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        act = (ev.get("action") or "").strip()
        note = (ev.get("note") or "").strip()
        payload = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}

        at = str(ev.get("at") or "")
        if fire_day_ymd and _at_to_tpe_ymd(at) != fire_day_ymd:
            continue

        if act == "fire_alarm":
            summary["fire_alarms"] += 1
            cat = _parse_fire_category_label(note)
            if cat:
                summary["categories"][cat] += 1
            src_m = FIRE_SRC_RE.search(note)
            src = src_m.group(1) if src_m else ""
            if src:
                summary["sources"][src] += 1
            keys = _resources_for_fire_event(category=cat, src=src, note=note)
            for k in keys:
                row = by_res[k]
                row["fire_alarm"] += 1
                if cat:
                    row["categories"][cat] += 1
                if src:
                    row["sources"][src] += 1
                if at and (not row["last_fire_at"] or at > row["last_fire_at"]):
                    row["last_fire_at"] = at
                    row["last_note"] = note[:160]
            continue

        cat = classify_event(act, note, payload)
        if act not in FAIL_ACTIONS and not cat:
            continue
        summary["fail_events"] += 1
        if cat:
            summary["categories"][str(cat)] += 1
        keys = _resources_for_fire_event(category=str(cat or ""), src=act, note=note, action=act)
        for k in keys:
            by_res[k]["fail_events"] += 1
            if act:
                by_res[k]["sources"][act] += 1

    for row in by_res.values():
        row["categories"] = dict(row["categories"])
        row["sources"] = dict(row["sources"])
    summary["categories"] = dict(summary["categories"])
    summary["sources"] = dict(summary["sources"])
    return dict(by_res), summary


def compute_dependency(
    agg: dict[str, Any],
    rows: list[dict],
    *,
    fire_day_ymd: str | None = None,
) -> dict[str, Any]:
    """單點風險｜門牌工序＋帳本滲透＋event_log 火警實證。"""
    fire_by_res, fire_summary = aggregate_fire_from_events(fire_day_ymd=fire_day_ymd)
    tax = _load_taxonomy()
    labels = {**dict(tax.get("free") or {}), **dict(tax.get("paid") or {})}
    labels["youtube_api"] = "YouTube API（upload＋other）"
    total_slugs = max(1, int(agg.get("unique_slugs") or 1))
    static = _static_resource_picks()
    observed = _observed_resource_picks(rows)
    lookup = _resource_row_lookup(agg)
    all_keys = set(labels) | set(static) | set(observed) | set(lookup)
    if lookup.get("youtube_api", {}).get("events"):
        all_keys.add("youtube_api")

    items: list[dict[str, Any]] = []
    for key in sorted(all_keys):
        if key in ("youtube_upload", "youtube_other"):
            continue
        if key == "youtube_api":
            meta = {
                "risk": 4,
                "label": "發佈閘",
                "if_down": "上載／縮圖 API 全停",
                "substitute": "手動 Studio／隔日桶",
            }
        else:
            meta = RESOURCE_CRISIS.get(
                key,
                {
                    "risk": 2,
                    "label": "其他",
                    "if_down": "視工序而定",
                    "substitute": "—",
                },
            )
        picks_static = static.get(key, [])
        picks_obs = observed.get(key, Counter())
        picks_obs_list = [p for p, _ in picks_obs.most_common()]
        picks_use = RESOURCE_PICK_ALIAS.get(key) or picks_static or picks_obs_list

        earliest = min((PICK_ORDER.get(p, 999) for p in picks_use), default=999)
        downstream = [p for p in PRODUCTION_PATH if PICK_ORDER.get(p, 0) > earliest]
        if earliest == 999:
            downstream = []

        stat = lookup.get(key) or {}
        slug_count = int(stat.get("slug_count") or 0)
        penetration = round(100.0 * slug_count / total_slugs, 1)

        fire = fire_by_res.get(key) or {}
        fire_n = int(fire.get("fire_alarm") or 0)
        fail_n = int(fire.get("fail_events") or 0)

        risk = int(meta.get("risk") or 2)
        if penetration >= 85 and risk >= 4:
            risk = 5
        elif penetration >= 60 and risk >= 3:
            risk = min(5, risk + 1)
        if fire_n >= 2:
            risk = min(5, risk + 1)
        elif fire_n >= 1 and risk >= 3:
            risk = min(5, risk + 1)

        if_down = meta.get("if_down", "")
        if fire_n:
            if_down = f"{if_down}｜火警×{fire_n}"

        dep_score = round(
            risk * 20
            + len(downstream) * 3
            + penetration * 0.5
            + len(picks_use) * 2
            + fire_n * 18
            + fail_n * 4,
            1,
        )

        items.append(
            {
                "key": key,
                "label": labels.get(key, key),
                "risk": risk,
                "risk_label": RISK_LABEL.get(risk, "中"),
                "scope": meta.get("label", ""),
                "if_down": if_down,
                "substitute": meta.get("substitute", "—"),
                "picks_design": picks_static,
                "picks_observed": picks_obs_list,
                "downstream_picks": downstream,
                "downstream_count": len(downstream),
                "slug_count": slug_count,
                "penetration_pct": penetration,
                "dependency_score": dep_score,
                "fire_alarm_count": fire_n,
                "fail_event_count": fail_n,
                "fire_last_at": fire.get("last_fire_at"),
                "fire_sources": fire.get("sources") or {},
            }
        )

    items.sort(
        key=lambda x: (
            -(x.get("fire_alarm_count") or 0),
            -x.get("dependency_score", 0),
            -x.get("penetration_pct", 0),
        )
    )

    tier5 = [x["key"] for x in items if x["risk"] >= 5]
    tier4 = [x["key"] for x in items if x["risk"] == 4]
    fire_ranked = sorted(
        [
            {
                "key": k,
                "fire_alarm": v.get("fire_alarm"),
                "fail_events": v.get("fail_events"),
                "last_fire_at": v.get("last_fire_at"),
                "sources": v.get("sources"),
            }
            for k, v in fire_by_res.items()
            if v.get("fire_alarm") or v.get("fail_events")
        ],
        key=lambda r: (-(r.get("fire_alarm") or 0), -(r.get("fail_events") or 0)),
    )

    return {
        "updated_at": _now_iso(),
        "unique_slugs": total_slugs,
        "production_path": list(PRODUCTION_PATH),
        "spof_fatal": tier5,
        "spof_high": tier4,
        "items": items,
        "fire_summary": fire_summary,
        "fire_by_resource": fire_by_res,
        "fire_ranked": fire_ranked,
    }


def _md_dependency_table(dep: dict[str, Any]) -> list[str]:
    fs = dep.get("fire_summary") if isinstance(dep.get("fire_summary"), dict) else {}
    cats = fs.get("categories") or {}
    srcs = fs.get("sources") or {}
    cat_s = "、".join(f"{k}×{v}" for k, v in sorted(cats.items(), key=lambda x: -x[1])) or "—"
    src_s = "、".join(f"{k}×{v}" for k, v in sorted(srcs.items(), key=lambda x: -x[1])) or "—"
    lines = [
        "## 資源依賴度｜單點風險",
        "",
        "主鏈：`" + " → ".join(dep.get("production_path") or []) + "`",
        "",
        f"- **event_log 火警：** {fs.get('fire_alarms', 0)} 筆｜失敗源 {fs.get('fail_events', 0)} 筆",
        f"- **火警類型：** {cat_s}",
        f"- **失敗 src：** {src_s}",
        "",
        f"- **致命單點（門牌＋滲透＋火警）：** {', '.join(dep.get('spof_fatal') or []) or '—'}",
        f"- **高風險：** {', '.join(dep.get('spof_high') or []) or '—'}",
        "",
        "| 風險 | 資源 | 火警 | 失敗 | 欠缺時 | 工序 | 下游 | 滲透 | 退路 |",
        "|---:|---|---:|---:|---|---|---:|---:|---|",
    ]
    for row in dep.get("items") or []:
        picks = ",".join(row.get("picks_design") or row.get("picks_observed") or []) or "—"
        lines.append(
            f"| **{row.get('risk_label')}** | {row.get('label')} | "
            f"{row.get('fire_alarm_count', 0)} | {row.get('fail_event_count', 0)} | "
            f"{row.get('if_down')} | {picks} | {row.get('downstream_count', 0)} | "
            f"{row.get('penetration_pct', 0)}% | {row.get('substitute')} |"
        )
    lines += [
        "",
        "### 解讀",
        "",
        "- **火警／失敗** 來自 `runs/event_log/events.jsonl`＋`ops_fire_alert` 分類（與實際 PjM 通知同源）",
        "- **下游工序數**：主鏈越靠前卡住，後段工序越難跑",
        "- **滲透率**＝資源大臣帳本｜**風險**＝門牌＋滲透＋火警加權",
        "",
    ]
    if dep.get("fire_ranked"):
        lines += ["### 火警實證 Top（資源）", ""]
        for r in dep.get("fire_ranked") or []:
            lines.append(
                f"- `{r.get('key')}`｜火警 {r.get('fire_alarm', 0)}｜失敗 {r.get('fail_events', 0)}"
                f"｜最近 {r.get('last_fire_at') or '—'}"
            )
        lines.append("")
    return lines


def _md_resource_table(rows: list[dict], *, title: str) -> list[str]:
    lines = [
        f"## {title}",
        "",
        "| 資源 | 工序次數 | 涉及集數 | 估計用量 | 在線 | 下架 | 作廢 | 未知 |",
        "|---|---:|---:|---|---:|---:|---:|---:|",
    ]
    for row in rows:
        d = row.get("disposition") if isinstance(row.get("disposition"), dict) else {}
        est = row.get("estimate") if isinstance(row.get("estimate"), dict) else {}
        amt_s = est.get("label") or (str(row.get("amount_sum")) if row.get("amount_sum") else "—")
        lines.append(
            f"| {row.get('label')} | {row.get('events', 0)} | {row.get('slug_count', 0)} | {amt_s} | "
            f"{d.get('在線', 0)} | {d.get('下架', 0)} | {d.get('作廢', 0)} | {d.get('未知', 0)} |"
        )
    return lines


def render_lifecycle_embed_html(*, rows: list[dict] | None = None) -> str:
    """O25 底部極簡資源帳｜完整 dashboard 見口令讀資源帳／.md。"""
    if rows is None:
        agg, dep = build_minister_ui(today_only=True)
    else:
        agg = aggregate_by_resource(rows, skip_estimates=True)
        ymd = _tpe_today_ymd()
        agg["scope"] = "today"
        agg["scope_ymd"] = ymd
        agg["scope_label"] = f"今日 {ymd}（台北）"
        dep = compute_dependency(agg, rows, fire_day_ymd=ymd)
    free_top = _top_resource_rows(agg.get("free") or [], max_rows=5)
    paid_rows = list(agg.get("paid") or [])
    yt = agg.get("youtube_api")
    if isinstance(yt, dict) and int(yt.get("events") or 0) > 0:
        paid_rows = [r for r in paid_rows if r.get("key") not in ("youtube_upload", "youtube_other")]
        paid_rows.append(yt)
    paid_top = _top_resource_rows(paid_rows, max_rows=5)
    fatal = dep.get("spof_fatal") or []
    high = dep.get("spof_high") or []
    risk_bits: list[str] = []
    if fatal:
        risk_bits.append("致命：" + "、".join(fatal[:3]))
    if high:
        risk_bits.append("高：" + "、".join(high[:3]))
    risk_line = html.escape("｜".join(risk_bits) if risk_bits else "—")

    def _lis(items: list[dict]) -> str:
        if not items:
            return '<li class="rm-mute">—</li>'
        out: list[str] = []
        for row in items:
            lab = html.escape(str(row.get("label") or row.get("key") or "?"))
            ev = int(row.get("events") or 0)
            est = row.get("estimate") if isinstance(row.get("estimate"), dict) else {}
            extra = ""
            if est.get("label"):
                extra = f' <span class="rm-sub">{html.escape(str(est["label"]))}</span>'
            out.append(f'<li><span class="rm-n">{lab}</span><b>{ev}</b>{extra}</li>')
        return "".join(out)

    scope = html.escape(str(agg.get("scope_label") or f"今日 {_tpe_today_ymd()}（台北）"))
    return (
        '<section id="lc-minister" class="lc-minister" aria-label="資源大臣">'
        "<style>"
        ".lc-minister{margin:12px 0 20px;padding:10px 12px;background:#f8faf9;"
        "border:1px solid #d5e0d9;border-radius:10px;font-size:12px;line-height:1.4}"
        ".lc-minister h2{font-size:14px;margin:0 0 6px}"
        ".lc-minister .rm-meta{color:#666;margin:0 0 8px}"
        ".lc-minister .rm-cols{display:grid;grid-template-columns:1fr 1fr;gap:10px}"
        "@media(max-width:640px){.lc-minister .rm-cols{grid-template-columns:1fr}}"
        ".lc-minister ul{list-style:none;margin:0;padding:0}"
        ".lc-minister li{display:flex;justify-content:space-between;gap:6px;"
        "padding:2px 0;border-bottom:1px solid #eef2ef}"
        ".lc-minister .rm-n{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}"
        ".lc-minister b{font-variant-numeric:tabular-nums;color:#143}"
        ".lc-minister .rm-sub{display:block;font-size:10px;color:#888;font-weight:400}"
        ".lc-minister .rm-free h3{color:#2e7d52;font-size:12px;margin:0 0 4px}"
        ".lc-minister .rm-paid h3{color:#b52a20;font-size:12px;margin:0 0 4px}"
        ".lc-minister .rm-risk{margin:8px 0 0;color:#555;font-size:11px}"
        "</style>"
        "<h2>資源大臣</h2>"
        f'<p class="rm-meta">{scope}｜工序 {agg.get("ledger_rows", 0)} 筆｜'
        f'{agg.get("unique_slugs", 0)} 集｜'
        "全帳→<b>讀資源帳</b></p>"
        '<div class="rm-cols">'
        f'<div class="rm-free"><h3>免費 Top</h3><ul>{_lis(free_top)}</ul></div>'
        f'<div class="rm-paid"><h3>花錢 Top</h3><ul>{_lis(paid_top)}</ul></div>'
        "</div>"
        f'<p class="rm-risk">單點風險｜{risk_line}</p>'
        "</section>"
    )


def write_minister_redirect_html(*, path: Path | None = None) -> Path:
    out = path or REPORT_HTML
    body = (
        "<!DOCTYPE html>\n"
        '<html lang="zh-Hant"><head>\n'
        '<meta charset="utf-8"/>\n'
        '<meta http-equiv="refresh" content="0;url=OPS_CONSOLE.html#ops-minister"/>\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1"/>\n'
        "<title>資源大臣（已併入生命週期）</title>\n"
        "</head><body>\n"
        '<p>資源 dashboard 見 <a href="OPS_CONSOLE.html#ops-minister">'
        "OPS 控制台</a>（資源大臣區）。</p>\n"
        "</body></html>\n"
    )
    out.write_text(body, encoding="utf-8")
    return out


def _refresh_lifecycle_page_after_minister() -> None:
    try:
        sys.path.insert(0, str(OUT / "ops" / "template" / "FLASH"))
        from flash_lifecycle_print import build_report, write_lifecycle_artifacts  # noqa: WPS433

        write_lifecycle_artifacts(build_report(), quiet=True)
        print("[minister] lifecycle 已刷新（含資源區）", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[minister] WARN lifecycle refresh: {type(exc).__name__}: {exc}", flush=True)


def _top_resource_rows(rows: list[dict], *, max_rows: int = 6) -> list[dict]:
    active = [r for r in rows if int(r.get("events") or 0) > 0]
    active.sort(key=lambda x: (-int(x.get("events") or 0), str(x.get("key") or "")))
    return active[:max_rows]


def _html_bar_chart(
    rows: list[dict],
    heading: str,
    fill_class: str,
    *,
    compact: bool = False,
    empty_hint: str = "—",
) -> str:
    max_ev = max((r.get("events") or 0 for r in rows), default=0) or 1
    parts = [
        f'<h3 class="rm-h3">{html.escape(heading)}</h3>',
        '<div class="bar-chart">',
    ]
    if not compact:
        parts.insert(
            1,
            '<p class="chart-legend">橫軸＝工序次數｜灰字＝實際估計用量（庫＋event_log）</p>',
        )
    if not rows:
        parts.append(f'<p class="chart-legend">{html.escape(empty_hint)}</p>')
    for row in rows:
        ev = int(row.get("events") or 0)
        slugs = int(row.get("slug_count") or 0)
        pct = round(100.0 * ev / max_ev, 1) if max_ev else 0
        est = row.get("estimate") if isinstance(row.get("estimate"), dict) else {}
        amt_html = ""
        if est.get("label"):
            amt_html = f'<span class="amt-tag">{html.escape(str(est["label"]))}</span>'
        elif row.get("amount_sum"):
            amt_html = f'<span class="amt-tag">≈{row.get("amount_sum")}</span>'
        label = row.get("label") or row.get("key") or "?"
        parts.append(
            f'<div class="bar-row">'
            f'<div class="bar-label" title="{html.escape(str(label))}">{html.escape(str(label))}</div>'
            f'<div class="bar-mid">'
            f'<div class="bar-track"><div class="bar-fill {fill_class}" style="width:{pct}%"></div></div>'
            f"</div>"
            f'<div class="bar-nums"><span class="bar-val">{ev}</span>'
            f'<span class="bar-sub">({slugs}集)</span>{amt_html}</div>'
            f"</div>"
        )
    parts.append("</div>")
    return "".join(parts)


def _minister_section_css() -> str:
    p = "#ops-minister"
    return f"""
{p}{{margin:.75rem 0 1.25rem;padding:.55rem .65rem .75rem;background:#fff;color:#122;
border-radius:10px;border:1px solid #c5d0dc;box-shadow:0 1px 0 rgba(18,34,51,.04)}}
{p} .ops-sec-h{{font-size:.95rem;margin:.35rem 0 .25rem;color:#143}}
{p} .rm-h3{{font-size:.82rem;margin:.35rem 0 .2rem;font-weight:800;color:#143}}
{p} .meta{{color:#3a4654;font-size:.72rem;margin:0 0 .35rem;line-height:1.3}}
{p} .chart-legend{{color:#5a6672;font-size:.72rem;margin-bottom:.35rem}}
{p} .bar-chart{{display:flex;flex-direction:column;gap:.28rem;margin-bottom:.45rem}}
{p} .bar-row{{display:grid;grid-template-columns:7.5rem 1fr auto;gap:.35rem .45rem;align-items:center}}
{p} .bar-label{{font-size:.7rem;color:#3a4654;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
{p} .bar-track{{height:12px;background:#eef2f6;border-radius:4px;overflow:hidden;border:1px solid #d5dee8}}
{p} .bar-fill{{height:100%;border-radius:3px;min-width:2px}}
{p} .bar-fill.free{{background:linear-gradient(90deg,#2e7d52,#5dcea0)}}
{p} .bar-fill.paid{{background:linear-gradient(90deg,#c43a2f,#e88a82)}}
{p} .bar-nums{{text-align:right;min-width:4.8rem;font-variant-numeric:tabular-nums;line-height:1.15}}
{p} .bar-val{{font-weight:800;font-size:.78rem;margin-right:.2rem;color:#143}}
{p} .bar-sub{{font-size:.66rem;color:#5a6672}}
{p} .amt-tag{{display:block;font-size:.62rem;color:#145a28;margin-top:0;line-height:1.2}}
{p} .paid .amt-tag{{color:#8f1c10}}
{p} .free .rm-h3{{color:#145a28}} {p} .paid .rm-h3{{color:#8f1c10}}
{p} .charts{{display:grid;grid-template-columns:1fr;gap:.55rem;margin-bottom:.45rem}}
@media (min-width:720px){{{p} .charts{{grid-template-columns:1fr 1fr;gap:.65rem}}}}
{p} .risk h2{{font-size:.82rem;margin:.45rem 0 .25rem;font-weight:800;color:#143}}
{p} .risk .meta{{font-size:.68rem;margin-bottom:.3rem}}
{p} .table-scroll{{overflow-x:auto;-webkit-overflow-scrolling:touch;margin:.25rem 0 .35rem}}
{p} .risk-table{{width:100%;table-layout:fixed;border-collapse:collapse;font-size:.7rem}}
{p} .risk-table .c-risk{{width:2.4rem}}
{p} .risk-table .c-res{{width:7.25rem}}
{p} .risk-table .c-num{{width:2.1rem;text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
{p} .risk-table .c-pen{{width:2.85rem;text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
{p} .risk-table .c-impact{{width:auto;overflow-wrap:anywhere;word-break:break-word;line-height:1.35}}
{p} .risk-table th{{color:#3a4654;font-weight:700;background:#f3f6f9}}
{p} .risk-table th,.risk-table td{{border-bottom:1px solid #e8edf2;padding:.22rem .35rem;vertical-align:top}}
{p} .risk-table th.c-num,.risk-table th.c-pen{{text-align:right}}
{p} .risk-table .c-sub{{font-size:.62rem;color:#5a6672;margin-top:.1rem}}
{p} .fatal{{color:#8f1c10;font-weight:700}} {p} .high{{color:#6e4800;font-weight:700}}
""".strip()


def render_minister_section_html(agg: dict[str, Any], dep: dict[str, Any] | None) -> str:
    compact = agg.get("scope") == "today"
    free_rows = _top_resource_rows(agg.get("free") or [], max_rows=6)
    paid_rows = list(agg.get("paid") or [])
    yt = agg.get("youtube_api")
    if isinstance(yt, dict) and int(yt.get("events") or 0) > 0:
        paid_rows = [r for r in paid_rows if r.get("key") not in ("youtube_upload", "youtube_other")]
        paid_rows.append(yt)
    paid_rows = _top_resource_rows(paid_rows, max_rows=6)
    scope_txt = html.escape(
        str(agg.get("scope_label") or f"今日 {_tpe_today_ymd()}（台北）")
    )
    meta = (
        f"{scope_txt}｜工序 {agg.get('ledger_rows', 0)} 筆｜"
        f"{agg.get('unique_slugs', 0)} 集｜僅列有量 Top"
    )
    if not compact:
        meta = (
            f"更新 {html.escape(str(agg.get('updated_at') or '—'))}｜帳本 "
            f"{agg.get('ledger_rows', 0)} 筆工序｜{agg.get('unique_slugs', 0)} 集｜條長＝工序次數"
        )
    empty_hint = "今日尚無登記" if compact else "—"
    return (
        f'<section id="ops-minister" aria-label="資源大臣">'
        f"<style>{_minister_section_css()}</style>"
        '<h2 class="ops-sec-h">資源大臣</h2>'
        f'<p class="meta">{meta}</p>'
        '<div class="charts">'
        f'<section class="free">{_html_bar_chart(free_rows, "免費", "free", compact=True, empty_hint=empty_hint)}</section>'
        f'<section class="paid">{_html_bar_chart(paid_rows, "花錢", "paid", compact=True, empty_hint=empty_hint)}</section>'
        "</div>"
        f"{_html_dependency_block(dep, compact=compact, agg=agg)}"
        "</section>"
    )


def _write_dashboard_html(agg: dict[str, Any], dest: Path, dep: dict[str, Any] | None = None) -> None:
    """獨立頁已廢｜正本＝OPS_CONSOLE（工人 ops_console_print）。"""
    write_minister_redirect_html(path=dest)


def _short_if_down(text: str) -> str:
    s = (text or "").strip()
    for sep in ("｜火警×", "｜火警"):
        if sep in s:
            s = s.split(sep, 1)[0].strip()
    return s[:72] + ("…" if len(s) > 72 else "")


def _html_dependency_block(
    dep: dict[str, Any] | None,
    *,
    compact: bool = False,
    agg: dict[str, Any] | None = None,
) -> str:
    if not dep:
        return ""
    fatal = dep.get("spof_fatal") or []
    high = dep.get("spof_high") or []
    lookup = _resource_row_lookup(agg) if (compact and agg) else {}
    items = list(dep.get("items") or [])
    if compact:
        hot: list[dict[str, Any]] = []
        for row in items:
            key = str(row.get("key") or "")
            ev_today = int((lookup.get(key) or {}).get("events") or 0)
            fire_n = int(row.get("fire_alarm_count") or 0)
            if fire_n <= 0 and ev_today <= 0 and int(row.get("risk") or 0) < 4:
                continue
            hot.append({**row, "events_today": ev_today})
        hot.sort(
            key=lambda x: (
                -(x.get("fire_alarm_count") or 0),
                -(x.get("events_today") or 0),
                -(x.get("risk") or 0),
            )
        )
        items = hot[:5]
        if not items and (fatal or high):
            items = [r for r in (dep.get("items") or []) if int(r.get("risk") or 0) >= 4][:3]

    rows_html = []
    for row in items[:12 if not compact else 5]:
        rl = row.get("risk_label") or ""
        cls = "fatal" if row.get("risk", 0) >= 5 else ("high" if row.get("risk") == 4 else "")
        impact = _short_if_down(str(row.get("if_down") or ""))
        sub = row.get("substitute") or "—"
        picks = ",".join(row.get("picks_design") or row.get("picks_observed") or []) or "—"
        title = html.escape(
            f"工序：{picks}｜下游：{row.get('downstream_count')}｜退路：{sub}｜"
            f"{row.get('if_down') or ''}"
        )
        lab = html.escape(str(row.get("label") or ""))
        if compact:
            ev_td = int(row.get("events_today") or (lookup.get(str(row.get("key") or "")) or {}).get("events") or 0)
            rows_html.append(
                f"<tr>"
                f"<td class='c-risk {cls}'>{html.escape(rl)}</td>"
                f"<td class='c-res'>{lab}</td>"
                f"<td class='c-num'>{row.get('fire_alarm_count', 0)}</td>"
                f"<td class='c-num'>{ev_td}</td>"
                f"<td class='c-impact' title=\"{title}\">{html.escape(impact)}</td>"
                f"</tr>"
            )
        else:
            rows_html.append(
                f"<tr>"
                f"<td class='c-risk {cls}'>{html.escape(rl)}</td>"
                f"<td class='c-res'>{lab}</td>"
                f"<td class='c-num'>{row.get('fire_alarm_count', 0)}</td>"
                f"<td class='c-num'>{row.get('fail_event_count', 0)}</td>"
                f"<td class='c-num'>{row.get('downstream_count', 0)}</td>"
                f"<td class='c-pen'>{row.get('penetration_pct', 0)}%</td>"
                f"<td class='c-impact' title=\"{title}\">{html.escape(impact)}"
                f"<div class='c-sub'>退路：{html.escape(str(sub))}</div></td>"
                f"</tr>"
            )
    fs = (dep.get("fire_summary") or {}) if dep else {}
    fire_n = int(fs.get("fire_alarms") or 0)
    if compact:
        risk_bits = []
        if fatal:
            risk_bits.append("致命：" + "、".join(fatal[:4]))
        if high:
            risk_bits.append("高：" + "、".join(high[:4]))
        if fire_n:
            risk_bits.append(f"今日火警 {fire_n}")
        hint = "｜".join(risk_bits) if risk_bits else "今日無火警｜只看有量或高風險"
        if not rows_html:
            return (
                f'<section class="risk"><h2>今日重點</h2>'
                f'<p class="meta">{html.escape(hint)}</p></section>'
            )
        return f"""<section class="risk">
<h2>今日重點</h2>
<p class="meta">{html.escape(hint)}</p>
<div class="table-scroll">
<table class="risk-table">
<thead><tr>
<th class="c-risk">風險</th><th class="c-res">資源</th><th class="c-num">火警</th>
<th class="c-num">工序</th><th class="c-impact">欠缺時</th>
</tr></thead>
<tbody>{''.join(rows_html)}</tbody>
</table></div></section>"""
    fire_meta = f"｜event_log 火警 {fire_n}"
    return f"""<section class="risk">
<h2>單點風險（火警實證）{fire_meta}</h2>
<p class="meta">致命：{', '.join(fatal) or '—'}｜高：{', '.join(high) or '—'}</p>
<div class="table-scroll">
<table class="risk-table">
<thead><tr>
<th class="c-risk">風險</th><th class="c-res">資源</th><th class="c-num">火警</th><th class="c-num">失敗</th>
<th class="c-num">下游</th><th class="c-pen">滲透</th><th class="c-impact">欠缺時｜退路（懸停見工序）</th>
</tr></thead>
<tbody>{''.join(rows_html)}</tbody>
</table></div></section>"""


def report_write(
    *, path: Path | None = None, write_html: bool = True, write_json: bool = True
) -> Path:
    rows = load_ledger()
    dest = path or REPORT_MD
    agg = aggregate_by_resource(rows)
    dep = compute_dependency(agg, rows)

    lines = [
        "# 資源大臣 Dashboard｜按資源彙總",
        "",
        f"- **更新：** {agg['updated_at']}",
        f"- **帳本：** `runs/resource_minister/ledger.jsonl`（{agg['ledger_rows']} 筆工序登記）",
        f"- **涵蓋集數：** {agg['unique_slugs']}（在線 {agg['slug_disposition'].get('在線', 0)}｜"
        f"下架 {agg['slug_disposition'].get('下架', 0)}｜"
        f"作廢 {agg['slug_disposition'].get('作廢', 0)}｜"
        f"未知 {agg['slug_disposition'].get('未知', 0)}）",
        "- **讀法：** 條長＝工序次數；估計用量＝庫態＋event_log（OpenArt＝新頭 credits≈）",
        f"- **HTML：** [`reports/OPS_CONSOLE.html#ops-minister`](OPS_CONSOLE.html#ops-minister)",
        "",
    ]
    lines += _md_dependency_table(dep)
    lines += _md_resource_table(agg["free"], title="免費資源｜用量")
    lines += ["", ""]

    paid_show = list(agg["paid"])
    yt = agg.get("youtube_api")
    if isinstance(yt, dict):
        paid_show = [r for r in paid_show if r.get("key") not in ("youtube_upload", "youtube_other")]
        if yt.get("events", 0) > 0:
            paid_show.append(yt)
    lines += _md_resource_table(paid_show, title="花錢資源｜用量")
    lines += [
        "",
        "## 口徑",
        "",
        "- 同一集多道工序會重複計入各資源（例如選題＋寫稿皆計 cursor／token）",
        "- `youtube_upload` 與 `youtube_other` 於上表合併為 **YouTube API** 列",
        "- **估計口徑：** 見 `runs/resource_minister/dashboard.json` → `usage_estimates`",
        "- 未逐 slug 列帳；要追單集請用 O22 `status --last`",
        "",
    ]

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")

    if write_json:
        _ensure_ledger_dir()
        jrows: dict[str, Any] = {**agg}
        for block in ("free", "paid"):
            jrows[block] = [
                {**r, "slugs": None} for r in jrows.get(block) or []
            ]
        REPORT_JSON.write_text(
            json.dumps(jrows, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        DEPENDENCY_JSON.write_text(
            json.dumps(dep, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    if write_html:
        from ops_console_print import refresh_ops_console  # noqa: WPS433

        ui_agg, ui_dep = build_minister_ui(today_only=True)
        refresh_ops_console(minister_agg=ui_agg, minister_dep=ui_dep, quiet=True)
        write_minister_redirect_html()
    return dest


def open_report_html(
    path: Path | None = None,
    *,
    browser: str = "Opera",
    lan: bool = False,
) -> Path:
    """reports-http + Opera 外開（與菜單／O25 同埠｜禁編輯器內開）。"""
    target = (path or REPORT_HTML).resolve()
    if not target.is_file():
        raise FileNotFoundError(target)
    from reports_local_http import open_report_in_browser  # noqa: WPS433

    page = "OPS_CONSOLE.html#ops-minister"
    from reports_layout import OPS_CONSOLE  # noqa: WPS433

    open_report_in_browser(
        page,
        browser=browser,
        lan=lan,
        prefer_http=lan,
        fallback=OPS_CONSOLE if OPS_CONSOLE.is_file() else target,
        log_label="resource",
    )
    return target


def status(*, last: int = 25) -> list[dict]:
    rows = load_ledger()
    if rows:
        return rows[-max(1, last) :]
    if not CHANGES.is_file():
        return []
    lines = CHANGES.read_text(encoding="utf-8", errors="replace").splitlines()
    out: list[dict] = []
    for line in reversed(lines):
        if len(out) >= last:
            break
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if row.get("action") == "resource_register":
            out.append(row)
    return list(reversed(out))


def print_status(rows: list[dict]) -> None:
    if not rows:
        print("資源大臣：帳本尚空｜可跑 backfill --from-changes --from-catalog")
        return
    tax = _load_taxonomy()
    print(f"資源大臣｜近 {len(rows)} 筆｜帳本={LEDGER.relative_to(OUT)}")
    print(f"  免費鍵：{','.join(tax.get('free', {}).keys())}")
    for r in rows:
        payload = r.get("payload") if isinstance(r.get("payload"), dict) else {}
        if not payload and isinstance(r.get("after"), dict):
            payload = r["after"]
        slug = r.get("slug") or "—"
        pick = payload.get("pick") or "?"
        tier = payload.get("tier") or "?"
        disp = r.get("disposition") or "—"
        paid = ",".join(payload.get("paid") or []) or "—"
        free = ",".join(payload.get("free") or []) or "—"
        print(
            f"  {r.get('at','')}｜{pick}｜{slug}｜{disp}｜{tier}｜花:{paid}｜免:{free}"
        )


def main() -> None:
    ap = argparse.ArgumentParser(description="資源大臣：工序資源登記／查帳")
    sub = ap.add_subparsers(dest="sub", required=True)

    reg = sub.add_parser("register", help="登記資源使用")
    reg.add_argument("--pick", required=True, help="工序代號 K05/M01…")
    reg.add_argument("--slug", default="", help="集 slug")
    reg.add_argument("--product", default="")
    reg.add_argument("--cmd", default="")
    reg.add_argument("--note", default="")
    reg.add_argument("--openart-credits", type=int, default=0)
    reg.add_argument("--no-openart", action="store_true")

    st = sub.add_parser("status", help="列近筆登記")
    st.add_argument("--last", type=int, default=30)

    bf = sub.add_parser("backfill", help="補登歷史（寫獨立帳本；不重複 CHANGES）")
    bf.add_argument("--from-changes", action="store_true", help="掃 CHANGES 鏡像")
    bf.add_argument("--from-catalog", action="store_true", help="依 FLASH／WEEK 庫補洞")
    bf.add_argument("--dry-run", action="store_true")

    rp = sub.add_parser("report", help="寫資源報表 MD/HTML")
    rp.add_argument("--write", action="store_true", help="輸出 reports/RESOURCE_MINISTER.md/.html")
    rp.add_argument(
        "--no-open",
        action="store_true",
        help="不開瀏覽器（預設 report --write 會用 Opera 外開 HTML）",
    )
    rp.add_argument(
        "--lan",
        action="store_true",
        help="外開時 8765 監聽 0.0.0.0（他機同網段可讀報表）",
    )

    args = ap.parse_args()
    if args.sub == "register":
        pick = args.pick.strip()
        if pick in ALIASES:
            pick = ALIASES[pick]
        else:
            pick = pick.upper()
        amounts = {}
        if args.openart_credits > 0:
            amounts["openart_credits"] = args.openart_credits
        payload = register(
            pick=pick,
            slug=(args.slug or "").strip() or None,
            product=(args.product or "").strip() or None,
            cmd=(args.cmd or "").strip() or None,
            note=args.note,
            amounts=amounts or None,
            skip_openart=args.no_openart
            or (pick == "K06" and args.openart_credits == 0),
        )
        print(json.dumps(payload, ensure_ascii=False))
        return
    if args.sub == "status":
        print_status(status(last=max(1, args.last)))
        return
    if args.sub == "backfill":
        if not args.from_changes and not args.from_catalog:
            print("請指定 --from-changes 和／或 --from-catalog", file=sys.stderr)
            sys.exit(2)
        merged: dict[str, int] = Counter()
        if args.from_changes:
            for k, v in backfill_from_changes(dry_run=args.dry_run).items():
                merged[k] = merged.get(k, 0) + v
        if args.from_catalog:
            for k, v in backfill_from_catalog(dry_run=args.dry_run).items():
                merged[k] = merged.get(k, 0) + v
        print(json.dumps(merged, ensure_ascii=False))
        return
    if args.sub == "report":
        if not args.write:
            print("請加 --write", file=sys.stderr)
            sys.exit(2)
        out = report_write()
        open_bit = "未開瀏覽器"
        if not args.no_open:
            try:
                open_report_html(lan=bool(args.lan))
                open_bit = "已開 Opera（8765）"
            except OSError as e:
                open_bit = f"開瀏覽器失敗｜{type(e).__name__}"
        print(
            f"資源大臣報表→{out.relative_to(OUT)}"
            f"｜HTML→{REPORT_HTML.relative_to(OUT)}"
            f"｜{open_bit}"
            f"｜工序={len(load_ledger())}"
        )
        return


if __name__ == "__main__":
    main()