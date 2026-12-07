#!/usr/bin/env python3
"""產線管理＋HANDOFF 對帳（正本＝產品包 FLASH／WEEK.queue／stage＋cron）。

功能目的（硬｜2026-11-23｜一句）：
  產線管理：工廠健康度，產能情況預測，出貨清單＋寫作定時。
  角色（硬）：**只給 PjM 工廠**（對內進度：機器／槽剩／queue／出貨｜≠PM）→ ops/PIPELINE_STATUS.html｜每次管家寄 PjM。
  對外精簡 `PIPELINE_STATUS.public.html` 已刪（2026-11-26）｜正本＝`reports/PIPELINE_STATUS.html`。
  產品成效／生命週期＝**flash/LIFECYCLE.html**（FLASH 包；口令 O25）；PRODUCT_STATUS 已撤。**不是**產線畫面。
  庫清單正本＝`db_list_print.DB_CANON`（嵌本畫面｜口令「DB一覽」已取消）。

用法：
  python3 ops/system/pipeline_status_print.py              # 刷新→PjM HTML＋HANDOFF＋寄 PjM（預設不打 YT｜用 DB）
  python3 ops/system/pipeline_status_print.py --online     # 可選：只刷台北今天（仍不刷全庫）
  python3 ops/system/pipeline_status_print.py --dry-run    # 仍刷新；不寫 HANDOFF／event／不寄
  python3 ops/system/pipeline_status_print.py --no-online  # 相容｜預設已跳過線上
  python3 ops/system/pipeline_status_print.py --no-sync    # 不對帳不寫 HANDOFF
  python3 ops/system/pipeline_status_print.py --no-event   # 不寫 event／不寄（除錯）
  python3 ops/system/pipeline_status_print.py --no-open    # 仍寫檔＋寄 PjM；不開瀏覽器
  python3 ops/system/pipeline_status_print.py --cron       # Mini 定時：--no-open＋host=Mini＋寄 PjM
  python3 ops/system/pipeline_status_print.py --json

禁：AI 手排；禁掃 runs/*；硬停 crontab≠本表（本表＝軟停檔＋DB）；禁把 WEEK 混進 FLASH queue。
正本：ops/template/WEEK/WEEK_CATALOG.json｜ops/template/WEEK/WEEK_CATALOG.json（經 flash_manifest／產品包）。
軟開≠心跳：Mini出版「開」只看無 .off；真出庫＝event_log host=Mini 的 uploaded／queue_done。
無心跳告警硬：只計「真待產」queue（無 .queue_done／非終態／無 video_id）；幽靈占位不觸發。
硬｜產線管理不刷看／讚／留、不打全庫 YT（快）；全庫線上＝口令「同步線上數據」。
硬｜產線管理定時＝Mini｜每小時 :15（snippet）；禁本機常駐。
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from _paths import SYSTEM, OPS, OUT  # noqa: E402
from _paths import setup
from reports_http_nav import nav_bar, nav_bar_css  # noqa: E402
from reports_layout import (  # noqa: E402
    PIPELINE_STATUS,
    PIPELINE_STATUS_REL,
    PIPELINE_STATUS_SHARE_URL,
)

setup()
from flash_manifest import (  # noqa: E402
    catalog_path,
    effective_youtube,
    load_catalog,
    rel_uri,
    queue_slug_is_stale,
)

RD_CATALOG = OUT / "runs" / "RD_CATALOG.json"
WEEK_CATALOG = OPS / "template" / "WEEK" / "WEEK_CATALOG.json"
HANDOFF = OUT / "runs" / "HANDOFF.md"
EVENTS_JSONL = OUT / "runs" / "event_log" / "events.jsonl"
STATUS_HTML = PIPELINE_STATUS
PIPELINE_STATUS_META = PIPELINE_STATUS.parent / "PIPELINE_STATUS.meta.json"
LOCAL_TZ = ZoneInfo("Asia/Taipei")
EVENT_ID_TS_RE = re.compile(r"^(\d{8}T\d{6})")
MINI_PUBLISH_ACTIONS = frozenset({"uploaded", "queue_done", "queue_failed", "failed"})
MINI_STALE_MIN = 30  # 軟開＋真待產 queue 非空＋距上次 Mini 出庫超過此分鐘 → 告警
EVENT_TAIL_N = 800

# 口令「產線管理」功能目的正本（與 OPS_CATALOG.commands O11.purpose 同步）
PURPOSE = (
    "產線管理：工廠健康度，產能情況預測，"
    "出貨清單＋寫作定時"
)

OPS_DB = OUT / "runs" / "OPS_CATALOG.json"
from secrets_env import secrets_root  # noqa: E402
SECRETS = secrets_root(OPS)
PIPELINE_STATUS_CRON = {
    "host": "當前 OUT",
    "schedule": "15 * * * *（每小時 :15）",
    "script": "ops/cron/mini_pipeline_status_cron.sh",
    "snippet": "ops/cron/MINI_PIPELINE_STATUS_CRONTAB.snippet",
    "on": "ops/cron/MINI_PIPELINE_STATUS.on",
    "off": "ops/cron/MINI_PIPELINE_STATUS.off",
    "marker": "mini_pipeline_status_cron",
}
CURSOR_ACTIVE = SECRETS / "cursor_api_key"
CURSOR_BANKS = {
    "jobs": SECRETS / "cursor_api_key_jobs",
    "waan": SECRETS / "cursor_api_key_waan",
}
CURSOR_WEEKLY_OFF = {
    "jobs": OPS / "cron" / "CURSOR_WEEKLY.jobs.off",
    "waan": OPS / "cron" / "CURSOR_WEEKLY.waan.off",
}


def _weekly_pool_paused(off_path: Path) -> bool:
    """週池燒光旗：有實質內容才＝停；僅「占位」註解檔＝未停（正本＝刷新後刪旗）。"""
    if not off_path.is_file():
        return False
    try:
        lines = off_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return True
    for line in lines:
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s == "off" or "燒光" in s or "停" in s:
            return True
        return True
    return False


def _publish_off_merged_full_auto(host: dict[str, Any]) -> bool:
    """分軌出版 cron 已併入 C01 時 publish.off＝僅對帳，非停產。"""
    hid = str(host.get("host_id") or "").strip()
    if not hid:
        return False
    off = OUT / "ops" / "host" / hid / "publish.off"
    if not off.is_file():
        return False
    try:
        body = off.read_text(encoding="utf-8")
    except OSError:
        return False
    return "併入全自動" in body or "併入 C01" in body

# 角色 × 目的（硬｜產線管理只服務 PjM；產品管理報已撤→見生命週期）
ROLE_PURPOSE = {
    "pjm": {
        "label": "PjM",
        "purpose": "工廠健康度＋產能預測＋出貨清單（運轉／出貨節奏）",
        "lens": "OPS_CONSOLE#ops-pipeline｜機器開關／槽剩／queue／在製／出貨清單；生命週期＝flash/LIFECYCLE.html",
        "file": "reports/OPS_CONSOLE.html",
        "mail": True,
    },
    "investor": {
        "label": "投資人",
        "purpose": "產品回報（成長 KPI／Top）",
        "lens": "flash/LIFECYCLE.html｜PRODUCT_STATUS 已撤；產線管理不產出／不寄此角",
        "file": "ops/template/WEEK/reports/LIFECYCLE.html",
        "mail": False,
    },
}

HANDOFF_SECTION = "## 產線現況"
RUN_RE = re.compile(
    r"(?:runs/)?(\d{4}-\d{2}-\d{2}_[A-Za-z0-9][A-Za-z0-9_-]*)"
)
CLAIM_RE = re.compile(r"(產線現況|產片中|已入隊|入隊｜|queue\s*\[)")
SLOTS_LINE_RE = re.compile(r"^slots\s*=\s*(.+)$", re.M)
WINDOW_LINE_RE = re.compile(r"^window\s*=\s*(.+)$", re.M)
CRON_HM_RE = re.compile(r"^(\d+)\s+(\d+)\s+\*\s+\*\s+\*")
FLASH_WRITE_SCHEDULE_CONF = "ops/cron/FLASH_WRITE_SCHEDULE.conf"
FLASH_WRITE_SNIPPET = {
    "本機寫作": "ops/cron/MBP_CRONTAB.snippet",
    "Mini寫作": "ops/cron/MINI_AUTO_CRONTAB.snippet",
}

# 軟停／開關（相對 OUT；出版線通常只有 .off）
# kind＝writing→讀 .on 的 slots=；publish→固定每10分（snippet）
SWITCHES: list[dict[str, str]] = [
    {
        "line": "本機寫作",
        "kind": "writing",
        "on": "ops/cron/MBP_AUTO_TOPIC.on",
        "off": "ops/cron/MBP_AUTO_TOPIC.off",
        "open_cmd": "開 cron Cron製作一次",
        "close_cmd": "關 cron Cron製作一次",
    },
    {
        "line": "Mini寫作",
        "kind": "writing",
        "on": "ops/cron/MINI_AUTO_TOPIC.on",
        "off": "ops/cron/MINI_AUTO_TOPIC.off",
        "open_cmd": "開 cron Cron製作一次",
        "close_cmd": "關 cron Cron製作一次",
    },
]

TERMINAL = frozenset({"uploaded", "deleted", "skipped"})
ACTIVE_RECENT_N = 12
UPLOADED_RECENT_N = 5
# 出貨窗＝台北日曆近 7 日；畫面預設今天、可翻每日（uploaded_24h 歷史相容＝今日列）
UPLOADED_24H_HOURS = 24  # 僅相容舊欄位；正本＝日曆分頁 ship_days
SHIP_DAY_SPAN = 7  # 今天往回含今天共 N 日
_WEEKDAY_ZH = "一二三四五六日"  # date.weekday() Mon=0 … Sun=6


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


def _fmt_ts_clear(ts: str) -> str:
    """庫戳／上載戳 → 清楚雙時區：2026-11-22 10:40 +0800（UTC 02:40）。"""
    dt = _parse_dt(ts)
    if not dt:
        return (ts or "").strip() or "—"
    local = dt.astimezone(LOCAL_TZ)
    utc = dt.astimezone(timezone.utc)
    return (
        f"{local.strftime('%Y-%m-%d %H:%M')} +0800"
        f"（UTC {utc.strftime('%Y-%m-%d %H:%M')}）"
    )


def _fmt_ts_local_short(ts: str) -> str:
    """表用短戳（台北）：11-21 21:51 +0800。"""
    dt = _parse_dt(ts)
    if not dt:
        return _fmt_ts_short(ts)
    local = dt.astimezone(LOCAL_TZ)
    return local.strftime("%m-%d %H:%M +0800")


def _flash_upload_at(it: dict[str, Any]) -> str:
    """首次／本片上載時間（禁 studio_synced_at／item.updated_at＝同步線上會整批刷新）。"""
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


def _load() -> dict[str, Any]:
    p = catalog_path()
    if not p.is_file():
        raise SystemExit(f"WEEK_CATALOG missing｜正本={rel_uri(p)}")
    data = load_catalog()
    if not isinstance(data.get("items"), dict):
        raise SystemExit("WEEK_CATALOG.items missing")
    if not isinstance(data.get("produce_queue"), list) and not isinstance(
        data.get("queue"), list
    ):
        raise SystemExit("WEEK_CATALOG.produce_queue missing")
    return data


def _switch_state(sw: dict[str, str]) -> tuple[str, str]:
    off_rel = sw.get("off") or ""
    on_rel = sw.get("on") or ""
    off_p = OUT / off_rel if off_rel else None
    on_p = OUT / on_rel if on_rel else None
    off_yes = bool(off_p and off_p.is_file())
    on_yes = bool(on_p and on_p.is_file())
    if off_yes:
        return "停", f"`{off_rel}`"
    if on_rel:
        if on_yes:
            return "開", f"`{on_rel}`"
        return "停", f"無 `{on_rel}`"
    return "開", f"無 `{off_rel}`"


def _parse_slots_from_on(on_rel: str) -> list[str]:
    """讀軟開檔 `slots=HH:MM,...`；無則空。禁掃其他檔。"""
    if not on_rel:
        return []
    path = OUT / on_rel
    if not path.is_file():
        return []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    m = SLOTS_LINE_RE.search(text)
    if not m:
        return []
    raw = m.group(1).strip()
    out: list[str] = []
    for part in raw.split(","):
        s = part.strip()
        if re.fullmatch(r"\d{1,2}:\d{2}", s):
            hh, mm = s.split(":")
            out.append(f"{int(hh):02d}:{mm}")
    return out


def _parse_window_from_on(on_rel: str) -> str:
    if not on_rel:
        return ""
    path = OUT / on_rel
    if not path.is_file():
        return ""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    m = WINDOW_LINE_RE.search(text)
    return (m.group(1).strip() if m else "") or ""


def _parse_slots_from_snippet(snippet_rel: str) -> list[str]:
    """從已寫入的 crontab snippet 抽 HH:MM 槽（禁讀實機 crontab）。"""
    if not snippet_rel:
        return []
    path = OUT / snippet_rel
    if not path.is_file():
        return []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    seen: set[tuple[int, int]] = set()
    out: list[tuple[int, int, str]] = []
    for line in text.splitlines():
        m = CRON_HM_RE.match(line.strip())
        if not m:
            continue
        mm, hh = int(m.group(1)), int(m.group(2))
        key = (hh, mm)
        if key in seen:
            continue
        seen.add(key)
        out.append((hh, mm, f"{hh:02d}:{mm:02d}"))
    out.sort(key=lambda x: (x[0], x[1]))
    return [t[2] for t in out]


def _load_flash_write_schedule_conf() -> dict[str, Any]:
    """正本時窗 ops/cron/FLASH_WRITE_SCHEDULE.conf（禁掃碟）。"""
    script = OUT / "ops" / "cron" / "flash_write_schedule.py"
    if not script.is_file():
        return {"ok": False, "error": "missing flash_write_schedule.py"}
    try:
        r = subprocess.run(
            [sys.executable, str(script), "--print"],
            cwd=str(OUT),
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
    if r.returncode != 0:
        err = (r.stderr or r.stdout or "").strip()[:200]
        return {"ok": False, "error": err or f"rc={r.returncode}"}
    kv: dict[str, str] = {}
    for line in (r.stdout or "").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            kv[k.strip()] = v.strip()
    slots_raw = kv.get("slots") or ""
    slots = [s.strip() for s in slots_raw.split(",") if s.strip()]
    return {
        "ok": True,
        "conf": FLASH_WRITE_SCHEDULE_CONF,
        "label": kv.get("label") or "",
        "window": kv.get("window") or "",
        "slots": slots,
        "slots_n": len(slots),
        "daily_cap": kv.get("daily_cap"),
    }


def _load_flash_write_schedule_for_host(host_id: str) -> dict[str, Any]:
    """各機 HOST_JOBS → flash_write_schedule --print。"""
    hid = (host_id or "").strip()
    if not hid:
        return {"ok": False, "error": "no host_id"}
    script = OUT / "ops" / "cron" / "flash_write_schedule.py"
    if not script.is_file():
        return {"ok": False, "error": "missing flash_write_schedule.py"}
    try:
        r = subprocess.run(
            [
                sys.executable,
                str(script),
                "--out-root",
                str(OUT),
                "--host-id",
                hid,
                "--print",
            ],
            cwd=str(OUT),
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
    if r.returncode != 0:
        err = (r.stderr or r.stdout or "").strip()[:200]
        return {"ok": False, "error": err or f"rc={r.returncode}"}
    kv: dict[str, str] = {}
    for line in (r.stdout or "").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            kv[k.strip()] = v.strip()
    slots_raw = kv.get("slots") or ""
    slots = [s.strip() for s in slots_raw.split(",") if s.strip()]
    conf_rel = f"ops/host/{hid}/HOST_JOBS.conf"
    return {
        "ok": True,
        "conf": conf_rel,
        "label": kv.get("label") or "",
        "window": kv.get("window") or "",
        "slots": slots,
        "slots_n": len(slots),
        "daily_cap": kv.get("daily_cap"),
    }


_HOST_WRITE_ON_RE = re.compile(r"(ops/host/[0-9a-f-]{36}/write\.on)", re.I)


def _host_write_on_rel(host: dict[str, Any]) -> str:
    fw = _host_flash_dict(host, "flash_write")
    basis = str(fw.get("basis") or "")
    m = _HOST_WRITE_ON_RE.search(basis.replace("`", ""))
    if m:
        return m.group(1)
    hid = str(host.get("host_id") or "").strip()
    if hid:
        rel = f"ops/host/{hid}/write.on"
        if (OUT / rel).is_file():
            return rel
    return ""


def _host_write_snippet_rel(host: dict[str, Any]) -> str:
    hid = str(host.get("host_id") or "").strip()
    fam = str(
        _host_flash_write(host).get("family") or _infer_host_slot_family(host) or "mbp"
    ).lower()
    line = _FLASH_WRITE_LINE.get(fam) or ""
    if hid:
        name = "mini_auto.crontab" if fam == "mini" else "mbp_auto.crontab"
        rel = f"ops/host/{hid}/snippets/{name}"
        if (OUT / rel).is_file():
            return rel
    return FLASH_WRITE_SNIPPET.get(line, "")


def _resolve_writing_slots_for_host(
    host: dict[str, Any], sw: dict[str, str]
) -> tuple[list[str], str]:
    """各機正本：ops/host/<id>/write.on → 各機 snippet → HOST_JOBS。"""
    on_rel = _host_write_on_rel(host)
    slots = _parse_slots_from_on(on_rel) if on_rel else []
    source = f"`{on_rel}` slots" if slots else ""
    if not slots:
        snip = _host_write_snippet_rel(host)
        slots = _parse_slots_from_snippet(snip)
        if slots:
            source = f"`{snip}`"
    if not slots:
        hid = str(host.get("host_id") or "").strip()
        if hid:
            conf = _load_flash_write_schedule_for_host(hid)
            if conf.get("ok") and conf.get("slots"):
                slots = list(conf["slots"])
                source = f"`{conf.get('conf') or ''}`"
    if not slots:
        return _resolve_writing_slots(sw)
    win = _parse_window_from_on(on_rel) if on_rel else ""
    if not win:
        hid = str(host.get("host_id") or "").strip()
        if hid:
            conf = _load_flash_write_schedule_for_host(hid)
            win = str(conf.get("label") or conf.get("window") or "")
    meta = win or source or "—"
    return slots, meta


def _overlay_host_writing_slots(
    host: dict[str, Any], base: dict[str, Any], line: str
) -> dict[str, Any]:
    if str(base.get("state") or "") != "開":
        return base
    sw_def = (
        next((s for s in SWITCHES if s.get("line") == line), {})
        if line in _FLASH_WRITE_LINE.values()
        else {}
    )
    slots, schedule_meta = _resolve_writing_slots_for_host(host, sw_def)
    if not slots:
        return base
    past, left = _slot_remain_today(slots)
    in_win = _writing_in_slot_window(slots)
    if not left:
        effective = "盡"
    elif in_win:
        effective = "開"
    else:
        effective = "待"
    return {
        **base,
        "slots": slots,
        "slots_past": past,
        "slots_left": left,
        "slots_left_n": len(left),
        "schedule_meta": schedule_meta,
        "slot_kind": "writing",
        "in_window": in_win,
        "effective": effective,
        "next_slot": left[0] if left else None,
    }


def _resolve_writing_slots(sw: dict[str, str]) -> tuple[list[str], str]:
    """寫作槽：.on → snippet → 設定檔。"""
    line = str(sw.get("line") or "")
    on_rel = str(sw.get("on") or "")
    slots = _parse_slots_from_on(on_rel)
    source = f"`{on_rel}` slots" if slots else ""
    if not slots:
        snip = FLASH_WRITE_SNIPPET.get(line, "")
        slots = _parse_slots_from_snippet(snip)
        if slots:
            source = f"`{snip}`"
    if not slots:
        conf = _load_flash_write_schedule_conf()
        if conf.get("ok"):
            slots = list(conf.get("slots") or [])
            if slots:
                source = f"`{FLASH_WRITE_SCHEDULE_CONF}`"
    win = _parse_window_from_on(on_rel)
    label = win or str((_load_flash_write_schedule_conf().get("label") or ""))
    meta = label or source or "—"
    return slots, meta


def _slot_remain_today(slots: list[str], *, now: datetime | None = None) -> tuple[list[str], list[str]]:
    """依 Asia/Taipei 切今日已過／剩餘（整點槽：<=now＝已過）。"""
    now = now or datetime.now(LOCAL_TZ)
    past: list[str] = []
    left: list[str] = []
    for s in slots:
        try:
            hh, mm = map(int, s.split(":"))
        except ValueError:
            continue
        t = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        (past if t <= now else left).append(s)
    return past, left


def _writing_in_slot_window(
    slots: list[str], *, now: datetime | None = None, grace_min: int = 2
) -> bool:
    """寫作硬槽：僅 slot±grace 內＝在時窗；其餘＝窗外（軟開仍算停產）。"""
    now = now or datetime.now(LOCAL_TZ)
    grace = max(0, int(grace_min))
    for s in slots:
        try:
            hh, mm = map(int, s.split(":"))
        except ValueError:
            continue
        t = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if abs((now - t).total_seconds()) <= grace * 60:
            return True
    return False


def _switch_slot_cell(sw: dict[str, str], state: str) -> dict[str, Any]:
    """開關表 slot 欄＋結構化欄位（event／json）。"""
    kind = sw.get("kind") or ""
    if kind == "publish":
        if state == "開":
            return {
                "slot": "每10分",
                "slots": [],
                "slots_left": [],
                "slots_left_n": None,
                "slot_kind": "publish",
                "in_window": True,
                "effective": "開",
            }
        return {
            "slot": "—",
            "slots": [],
            "slots_left": [],
            "slots_left_n": 0,
            "slot_kind": "publish",
            "in_window": False,
            "effective": "停",
        }
    # writing
    if state != "開":
        return {
            "slot": "—",
            "slots": [],
            "slots_left": [],
            "slots_left_n": 0,
            "slot_kind": "writing",
            "in_window": False,
            "effective": "停",
        }
    slots, schedule_meta = _resolve_writing_slots(sw)
    past: list[str] = []
    if not slots:
        return {
            "slot": f"（無槽｜查 {FLASH_WRITE_SCHEDULE_CONF}）",
            "slots": [],
            "slots_past": [],
            "slots_left": [],
            "slots_left_n": None,
            "schedule_meta": schedule_meta,
            "slot_kind": "writing",
            "in_window": False,
            "effective": "待",  # 軟開但無時窗＝不當真開
        }
    past, left = _slot_remain_today(slots)
    in_win = _writing_in_slot_window(slots)
    all_bit = " ".join(slots)
    head = f"{schedule_meta}｜共{len(slots)}槽"
    if not left:
        slot_txt = f"{head}｜今日已盡｜{all_bit}"
        effective = "盡"
    elif in_win:
        slot_txt = f"{head}｜剩{len(left)}｜{all_bit}"
        effective = "開"
    else:
        nxt = left[0] if left else "—"
        slot_txt = f"{head}｜剩{len(left)}｜下一{nxt}｜{all_bit}"
        effective = "待"  # 軟開＋窗外＝停產
    return {
        "slot": slot_txt,
        "slots": slots,
        "slots_past": past,
        "slots_left": left,
        "slots_left_n": len(left),
        "schedule_meta": schedule_meta,
        "slot_kind": "writing",
        "in_window": in_win,
        "effective": effective,
        "next_slot": left[0] if left else None,
    }


def _handoff_next(text: str | None = None) -> str:
    if text is None:
        if not HANDOFF.is_file():
            return "（無 HANDOFF）"
        text = HANDOFF.read_text(encoding="utf-8")
    m = re.search(r"##\s*下一動[^\n]*\n+(.*?)(?:\n##|\Z)", text, re.S)
    if not m:
        return "見 runs/HANDOFF.md"
    for line in m.group(1).splitlines():
        line = line.strip().lstrip("*").strip()
        if not line:
            continue
        line = re.sub(r"\*+", "", line)
        line = re.sub(r"\s+", " ", line).strip()
        return line[:160]
    return "見 runs/HANDOFF.md"


def _queue_rows(queue: Any) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    if not isinstance(queue, list):
        return [{"run": f"（queue 型別異常：{type(queue).__name__}）", "note": ""}]
    for e in queue:
        if isinstance(e, str):
            rows.append({"run": e, "note": ""})
            continue
        if not isinstance(e, dict):
            rows.append({"run": str(e), "note": ""})
            continue
        run = str(
            e.get("run") or e.get("slug") or e.get("id") or e.get("path") or ""
        ).strip()
        note = str(
            e.get("note")
            or e.get("status")
            or e.get("stage")
            or e.get("product")
            or ""
        ).strip()
        # normalize runs/ prefix away for compare
        run = run.replace("runs/", "").strip().strip("`")
        rows.append({"run": run or json.dumps(e, ensure_ascii=False)[:80], "note": note})
    return rows


def _queue_slugs(rows: list[dict[str, str]]) -> set[str]:
    out: set[str] = set()
    for r in rows:
        m = RUN_RE.search(r.get("run") or "")
        if m:
            out.add(m.group(1))
        elif r.get("run") and not r["run"].startswith("（"):
            out.add(r["run"])
    return out


def _queue_live_rows(
    rows: list[dict[str, str]], items: dict[str, Any]
) -> list[dict[str, str]]:
    """真待產＝可領料；幽靈（.queue_done／uploaded／video_id）不計無心跳／待出庫。"""
    live: list[dict[str, str]] = []
    for r in rows:
        slug = str(r.get("run") or "").strip()
        if not slug or slug.startswith("（"):
            continue
        it = items.get(slug) if isinstance(items.get(slug), dict) else None
        if queue_slug_is_stale(slug, it):
            continue
        live.append(r)
    return live


def _title_from_yt_desc(path: Path) -> str:
    if not path.is_file():
        return ""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    for i, line in enumerate(lines):
        if "標題" in line and i + 1 < len(lines):
            return lines[i + 1].strip()
    return ""


def _item_title(it: dict[str, Any]) -> str:
    yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
    title = str(yt.get("title") or "").strip()
    if title:
        return title
    hist = it.get("upload_history") if isinstance(it.get("upload_history"), list) else []
    for h in reversed(hist):
        if not isinstance(h, dict):
            continue
        t = str(h.get("title") or "").strip()
        if t:
            return t
        rec = h.get("receipt") if isinstance(h.get("receipt"), dict) else {}
        t = str(rec.get("title") or "").strip()
        if t:
            return t
    ybc = it.get("youtube_by_channel")
    if isinstance(ybc, dict):
        for ent in ybc.values():
            if isinstance(ent, dict):
                t = str(ent.get("title") or "").strip()
                if t:
                    return t
    deliv = it.get("deliver") if isinstance(it.get("deliver"), dict) else {}
    td_uri = str(deliv.get("title_desc_uri") or "").strip()
    if td_uri:
        t = _title_from_yt_desc(OUT / td_uri)
        if t:
            return t
    err = str(it.get("last_error") or "").strip()
    return err[:60] if err else ""


def _item_sort_key(it: dict[str, Any]) -> str:
    yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
    hist = it.get("upload_history") if isinstance(it.get("upload_history"), list) else []
    hist_ts = ""
    if hist and isinstance(hist[-1], dict):
        hist_ts = str(hist[-1].get("updated_at") or hist[-1].get("recorded_at") or "")
    return str(
        yt.get("studio_synced_at")
        or hist_ts
        or it.get("updated_at")
        or ""
    )


def _public_at(it: dict[str, Any]) -> str:
    """public 時間＝與 Studio「日期」對齊的上架戳；非 public 空白。

    優先：youtube.published_at（Data API snippet.publishedAt）
    其次：該 video_id 的 recorded_at／receipt.uploaded_at（首次上載）
    禁：studio_synced_at／updated_at（口令「同步線上數據」同步戳會整批頂到最前）
    """
    yt = effective_youtube(it)
    if str(yt.get("privacy") or "").strip() != "public":
        return ""
    pub = str(yt.get("published_at") or "").strip()
    if pub:
        return pub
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
    return ""


def _fmt_ts_short(ts: str) -> str:
    """2026-11-21T11:11:37Z → 2026-11-21 11:11Z（表用）。"""
    s = (ts or "").strip()
    if len(s) >= 16 and s[10] == "T":
        return f"{s[:10]} {s[11:16]}Z" if s.endswith("Z") or "Z" in s[16:] else f"{s[:10]} {s[11:16]}"
    return s or "—"


def _week_public_at(it: dict[str, Any]) -> str:
    """匯報 public 時間：youtube.uploaded_at／privacy_synced_at／item.updated_at。"""
    yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
    if str(yt.get("privacy") or "").strip() != "public":
        # 仍列出上載時間（預設 private 亦算最近上載）
        return str(
            yt.get("uploaded_at") or yt.get("privacy_synced_at") or it.get("updated_at") or ""
        ).strip()
    return str(
        yt.get("uploaded_at")
        or yt.get("privacy_synced_at")
        or it.get("updated_at")
        or ""
    ).strip()


def _load_week() -> dict[str, Any]:
    if not WEEK_CATALOG.is_file():
        return {}
    try:
        wk = json.loads(WEEK_CATALOG.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return wk if isinstance(wk, dict) else {}


def _week_uploaded_rows(
    week: dict[str, Any] | None = None, limit: int = UPLOADED_RECENT_N
) -> tuple[int, list[dict[str, Any]]]:
    """只讀 WEEK_CATALOG；有 video_id 才算上載｜分軌≠ FLASH。"""
    wk = week if isinstance(week, dict) else _load_week()
    items = wk.get("items") if isinstance(wk.get("items"), dict) else {}
    rows: list[dict[str, Any]] = []
    for slug, it in items.items():
        if not isinstance(it, dict):
            continue
        yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
        vid = str(yt.get("video_id") or "").strip()
        if not vid or vid == "—":
            continue
        title = str(yt.get("title") or "").strip() or str(it.get("cross_chat") or "").strip()
        studio = str(yt.get("studio") or yt.get("studio_uri") or "").strip()
        if not studio:
            studio = f"https://studio.youtube.com/video/{vid}/edit"
        stt = yt.get("stats") if isinstance(yt.get("stats"), dict) else {}
        views = stt.get("view_count", stt.get("views"))
        rows.append(
            {
                "product": "匯報",
                "run": str(it.get("run") or slug),
                "title": title,
                "cross_chat": str(it.get("cross_chat") or ""),
                "studio": studio,
                "public_at": _week_public_at(it),
                "upload_at": str(
                    yt.get("uploaded_at") or yt.get("privacy_synced_at") or ""
                ).strip(),
                "privacy": str(yt.get("privacy") or ""),
                "thumb": str(yt.get("thumb_status") or ""),
                "views": views,
                "stage": str(it.get("stage") or "uploaded"),
                "ts": str(
                    yt.get("uploaded_at")
                    or yt.get("privacy_synced_at")
                    or it.get("updated_at")
                    or ""
                ),
            }
        )
    rows.sort(key=lambda r: r.get("ts") or "", reverse=True)
    return len(items), rows[:limit]


def _yt_online_stats(yt: dict[str, Any]) -> dict[str, Any]:
    """統一 flash／week youtube.stats → views／likes／comments／synced_at。"""
    stt = yt.get("stats") if isinstance(yt.get("stats"), dict) else {}
    views = stt.get("view_count", stt.get("views"))
    likes = stt.get("like_count", stt.get("likes"))
    comments = stt.get("comment_count", stt.get("comments"))
    synced = str(stt.get("synced_at") or yt.get("studio_synced_at") or "").strip()
    return {
        "views": views,
        "likes": likes,
        "comments": comments,
        "stats_synced_at": synced,
    }


def _privacy_label(privacy: str) -> str:
    p = (privacy or "").strip().lower()
    mapping = {
        "public": "公開",
        "private": "私人",
        "unlisted": "不公開",
        "deleted": "已刪",
    }
    return mapping.get(p, privacy or "—")


def _as_int(v: Any) -> int | None:
    if v is None or v == "":
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _product_format(product: str) -> str:
    """產品 uid／代號 → 報表列標（系統不建模片型）。"""
    p = (product or "").strip()
    if p in ("flash", "快訊"):
        return "flash"
    if p in ("week", "匯報"):
        return "week"
    return p or "—"


def _row_ship_at(r: dict[str, Any]) -> str:
    """出貨日戳：優先 public_at（Studio 上架），否則 upload_at。

    硬｜upload_at／history recorded_at 可能被批次回填蓋成同步日（曾整批落在 11-20），
    出貨日曆／時間條禁只認 upload_at。
    """
    return str(r.get("public_at") or r.get("upload_at") or "").strip()


def _slug_from_ship_row(r: dict[str, Any]) -> str:
    run = str(r.get("run") or "").strip().replace("\\", "/")
    if run:
        return run.split("/")[-1]
    return ""


def _upload_host_for_row(r: dict[str, Any]) -> str:
    """上載機＋頻道（正本 UPLOAD_CATALOG；舊列可為 —）。"""
    slug = _slug_from_ship_row(r)
    if not slug:
        return "—"
    product = str(r.get("product") or "flash").strip()
    uid = "flash" if product in ("快訊", "flash") else "week"
    try:
        from upload_record import get_episode  # noqa: WPS433

        ep = get_episode(uid, slug)
        by = ep.get("by_channel") if isinstance(ep.get("by_channel"), dict) else {}
        ent: dict[str, Any] | None = None
        vid = str(r.get("video_id") or "").strip()
        if vid:
            for e in by.values():
                if isinstance(e, dict) and str(e.get("video_id") or "").strip() == vid:
                    ent = e
                    break
        if ent is None:
            for e in by.values():
                if isinstance(e, dict) and str(e.get("video_id") or "").strip():
                    ent = e
                    break
        if not ent:
            return "—"
        nick = str(ent.get("host_nickname") or "").strip()
        ch = str(ent.get("channel_label") or ent.get("channel_key") or "").strip()
        parts = [p for p in (nick, ch) if p]
        return "｜".join(parts) if parts else "—"
    except Exception:
        return "—"


def _item_counts_as_studio_ship(it: dict[str, Any]) -> bool:
    """與 Studio 清單對齊：有 video_id＋已上載狀態（stage 誤標仍計入）。"""
    stage = str(it.get("stage") or "")
    if stage in ("deleted", "skipped"):
        return False
    yt = effective_youtube(it)
    vid = str(yt.get("video_id") or "").strip()
    if not vid:
        return False
    if str(yt.get("upload_status") or "") == "uploaded":
        return True
    return stage == "uploaded"


def _uploaded_product_rows(
    flash_items: dict[str, Any],
    week: dict[str, Any],
    *,
    now: datetime | None = None,
    hours: int | None = None,
    day: date | None = None,
) -> list[dict[str, Any]]:
    """已上載產品明細（flash＋匯報長片）。

    day＝台北日曆日（依出貨戳 public＞upload）；hours＝滾動小時（舊）；皆無＝全部。
    上載戳≠庫同步戳；數字＝庫內 youtube.stats。
    硬｜stage 與 Studio 不一致時仍列（video_id＋upload_status）；正本修復＝reconcile_upload_stages。
    """
    now_dt = now or datetime.now(timezone.utc)
    cut = (now_dt - timedelta(hours=hours)) if hours is not None and day is None else None
    rows: list[dict[str, Any]] = []

    def _keep(ship_at: str) -> bool:
        dt = _parse_dt(ship_at)
        if day is not None:
            if not dt:
                return False
            return dt.astimezone(LOCAL_TZ).date() == day
        if cut is not None:
            return bool(dt and dt >= cut)
        return True

    for run, it in flash_items.items():
        if not isinstance(it, dict):
            continue
        if not _item_counts_as_studio_ship(it):
            continue
        upload_at = _flash_upload_at(it)
        public_at = _public_at(it)
        ship_at = public_at or upload_at
        if not _keep(ship_at):
            continue
        yt = effective_youtube(it)
        vid = str(yt.get("video_id") or "").strip()
        studio = str(yt.get("studio_uri") or yt.get("studio") or "").strip()
        watch = str(yt.get("watch_uri") or "").strip()
        if not watch and vid:
            watch = f"https://youtu.be/{vid}"
        if not studio and vid:
            studio = f"https://studio.youtube.com/video/{vid}/edit"
        online = _yt_online_stats(yt)
        privacy = str(yt.get("privacy") or "")
        stage_out = "uploaded"
        if str(it.get("stage") or "") == "failed" and vid:
            stage_out = "uploaded_partial"
        rows.append(
            {
                "product": "flash",
                "format": "flash",
                "run": str(it.get("run") or run),
                "title": _item_title(it),
                "cross_chat": "",
                "video_id": vid,
                "studio": studio,
                "upload_at": upload_at,
                "public_at": public_at,
                "privacy": privacy,
                "privacy_label": _privacy_label(privacy),
                "thumb": str(yt.get("thumb_status") or ""),
                "views": online["views"],
                "likes": online["likes"],
                "comments": online["comments"],
                "stats_synced_at": online["stats_synced_at"],
                "stage": stage_out,
                "upload_host": "",
            }
        )
        rows[-1]["upload_host"] = _upload_host_for_row(rows[-1])

    week_items = week.get("items") if isinstance(week.get("items"), dict) else {}
    for slug, it in week_items.items():
        if not isinstance(it, dict):
            continue
        yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
        vid = str(yt.get("video_id") or "").strip()
        if not vid or vid == "—":
            continue
        upload_at = str(
            yt.get("uploaded_at") or yt.get("privacy_synced_at") or ""
        ).strip()
        public_at = _week_public_at(it)
        ship_at = public_at or upload_at
        if not _keep(ship_at):
            continue
        studio = str(yt.get("studio") or yt.get("studio_uri") or "").strip()
        if not studio:
            studio = f"https://studio.youtube.com/video/{vid}/edit"
        online = _yt_online_stats(yt)
        stage = str(it.get("stage") or "uploaded")
        title = str(yt.get("title") or "").strip() or str(it.get("cross_chat") or "").strip()
        privacy = str(yt.get("privacy") or "")
        rows.append(
            {
                "product": "匯報",
                "format": "week",
                "run": str(it.get("run") or slug),
                "title": title,
                "cross_chat": str(it.get("cross_chat") or ""),
                "video_id": vid,
                "studio": studio,
                "upload_at": upload_at,
                "public_at": public_at,
                "privacy": privacy,
                "privacy_label": _privacy_label(privacy),
                "thumb": str(yt.get("thumb_status") or ""),
                "views": online["views"],
                "likes": online["likes"],
                "comments": online["comments"],
                "stats_synced_at": online["stats_synced_at"],
                "stage": stage,
                "upload_host": "",
            }
        )
        rows[-1]["upload_host"] = _upload_host_for_row(rows[-1])

    rows.sort(key=_row_ship_at, reverse=True)
    return rows


def _ship_day_label(d: date, *, today: date) -> str:
    delta = (today - d).days
    if delta == 0:
        return "今天"
    if delta == 1:
        return "昨天"
    return f"週{_WEEKDAY_ZH[d.weekday()]}"


def _ship_day_pack(
    key: str,
    label: str,
    d: date,
    rows: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "key": key,
        "label": label,
        "date": d.isoformat(),
        "md": d.strftime("%m-%d"),
        "n": len(rows),
        "rows": rows,
    }


def _ship_days_list(ship_days: dict[str, Any]) -> list[dict[str, Any]]:
    """統一取出日列（新＝days[]；舊＝today／yesterday）。"""
    raw = ship_days.get("days")
    if isinstance(raw, list) and raw:
        return [p for p in raw if isinstance(p, dict)]
    out: list[dict[str, Any]] = []
    for k in ("today", "yesterday"):
        p = ship_days.get(k)
        if isinstance(p, dict):
            out.append(p)
    return out


def _build_ship_days(
    flash_items: dict[str, Any],
    week: dict[str, Any],
    *,
    now_local: datetime | None = None,
    span: int = SHIP_DAY_SPAN,
) -> dict[str, Any]:
    """近 N 日（台北｜含今天）；預設頁＝今天 iso。"""
    now_l = now_local or datetime.now(LOCAL_TZ)
    today = now_l.date()
    n_span = max(1, int(span))
    start = today - timedelta(days=n_span - 1)
    # 一次撈窗內列再分桶（禁連掃庫 N 次）
    window_rows = _uploaded_product_rows(
        flash_items, week, hours=n_span * 24 + 12
    )
    by_day: dict[date, list[dict[str, Any]]] = {}
    for r in window_rows:
        dt = _parse_dt(_row_ship_at(r))
        if not dt:
            continue
        d = dt.astimezone(LOCAL_TZ).date()
        if d < start or d > today:
            continue
        by_day.setdefault(d, []).append(r)
    days: list[dict[str, Any]] = []
    for i in range(n_span):
        d = today - timedelta(days=i)
        key = d.isoformat()
        label = _ship_day_label(d, today=today)
        rows = sorted(
            by_day.get(d, []),
            key=_row_ship_at,
            reverse=True,
        )
        days.append(_ship_day_pack(key, label, d, rows))
    today_pack = days[0] if days else _ship_day_pack(today.isoformat(), "今天", today, [])
    yday = today - timedelta(days=1)
    yday_pack = next(
        (p for p in days if p.get("date") == yday.isoformat()),
        _ship_day_pack(yday.isoformat(), "昨天", yday, []),
    )
    return {
        "default": today.isoformat(),
        "tz": "Asia/Taipei",
        "span": n_span,
        "days": days,
        # 相容舊讀取
        "today": {**today_pack, "key": "today"},
        "yesterday": {**yday_pack, "key": "yesterday"},
    }


def _uploaded_24h_rows(
    flash_items: dict[str, Any],
    week: dict[str, Any],
    *,
    now: datetime | None = None,
    hours: int = UPLOADED_24H_HOURS,
) -> list[dict[str, Any]]:
    """相容舊呼叫：改為當日台北日曆出貨（非滾動 hours）。"""
    now_l = (now or datetime.now(timezone.utc)).astimezone(LOCAL_TZ)
    return _uploaded_product_rows(flash_items, week, day=now_l.date())


def _upload_health(
    rows_all: list[dict[str, Any]],
    rows_24h: list[dict[str, Any]],
) -> dict[str, Any]:
    """上載庫健康摘要（給人判斷產線是否健康）。"""
    by_fmt: Counter[str] = Counter()
    by_priv: Counter[str] = Counter()
    public_zero = 0
    public_n = 0
    for r in rows_all:
        fmt = str(r.get("format") or _product_format(str(r.get("product") or "")))
        by_fmt[fmt] += 1
        priv = str(r.get("privacy") or "").strip().lower() or "—"
        by_priv[priv] += 1
        if priv == "public":
            public_n += 1
            v = _as_int(r.get("views"))
            if v is not None and v == 0:
                public_zero += 1
    return {
        "all_n": len(rows_all),
        "h24_n": len(rows_24h),
        "h24_hours": UPLOADED_24H_HOURS,
        "by_format": dict(by_fmt),
        "by_privacy": dict(by_priv),
        "public_n": public_n,
        "public_zero_views": public_zero,
    }


def _switch_map(switches: list[dict[str, str]]) -> dict[str, str]:
    return {s["line"]: s["state"] for s in switches}


def build_truth_bullets(snap: dict[str, Any]) -> list[str]:
    sm = _switch_map(snap["switches"])
    q = snap["queue"]
    if not q:
        q_txt = "空"
    else:
        parts = []
        for r in q[:8]:
            parts.append(r["run"] + (f"（{r['note']}）" if r.get("note") else ""))
        more = f"…+{len(q) - 8}" if len(q) > 8 else ""
        q_txt = "、".join(parts) + more

    active_n = int(snap.get("active_total") or 0)
    if active_n == 0:
        active_txt = "無"
    else:
        top = snap.get("active") or []
        bits = [f"{a['stage']}:{a['run']}" for a in top[:3]]
        extra = f"…共{active_n}" if active_n > 3 else f"共{active_n}"
        active_txt = "；".join(bits) + f"（{extra}）"

    up = (snap.get("uploaded_recent") or [None])[0]
    if up:
        up_txt = f"{up.get('title') or '—'}｜`{up.get('run')}`"
    else:
        up_txt = "—"

    def _slot_short(line: str) -> str:
        for s in snap.get("switches") or []:
            if isinstance(s, dict) and s.get("line") == line:
                n = s.get("slots_left_n")
                left = s.get("slots_left") or []
                if s.get("state") != "開":
                    return ""
                if s.get("slot_kind") == "publish":
                    return "每10分"
                if isinstance(n, int) and left:
                    return f"剩{n}＝{','.join(left)}"
                if isinstance(n, int) and n == 0 and s.get("slots"):
                    return "今日已盡"
                return str(s.get("slot") or "")
        return ""

    mini_w = _slot_short("Mini寫作")
    mbp_w = _slot_short("本機寫作")
    mini_p = _slot_short("Mini出版")
    mbp_p = _slot_short("本機出版")
    fleet_line = _fleet_cron_status_line(snap)
    if fleet_line:
        cron_bits = fleet_line
    else:
        write_bits = f"本機={sm.get('本機寫作', '?')}" + (f"（{mbp_w}）" if mbp_w else "")
        write_bits += f"／Mini={sm.get('Mini寫作', '?')}" + (f"（{mini_w}）" if mini_w else "")
        pub_bits = f"本機={sm.get('本機出版', '?')}" + (f"（{mbp_p}）" if mbp_p else "")
        pub_bits += f"／Mini={sm.get('Mini出版', '?')}" + (f"（{mini_p}）" if mini_p else "")
        cron_bits = f"出版：{pub_bits}｜寫作：{write_bits}"

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return [
        f"- 對帳：{ts}｜正本＝`ops/template/WEEK/WEEK_CATALOG.json`＋軟停檔｜口令「產線管理」",
        f"- 定時：{cron_bits}",
        f"- queue[]：{q_txt}",
        f"- 在製／非終態：{active_txt}",
        f"- 最近上載：{up_txt}",
    ]


def _event_id_dt(ev_id: str) -> datetime | None:
    m = EVENT_ID_TS_RE.match(str(ev_id or ""))
    if not m:
        return None
    try:
        return datetime.strptime(m.group(1), "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _mini_publish_pulse(*, now: datetime | None = None) -> dict[str, Any]:
    """event_log 尾部：Mini 出版心跳（軟開檔≠真跑）。"""
    now = now or datetime.now(timezone.utc)
    out: dict[str, Any] = {
        "last_action": None,
        "last_slug": None,
        "last_at": None,
        "last_note": None,
        "age_min": None,
        "stale": False,
        "warn": "",
        "source": "event_log/events.jsonl 尾",
    }
    if not EVENTS_JSONL.is_file():
        out["warn"] = "缺 event_log｜無法判 Mini 心跳"
        return out
    try:
        lines = EVENTS_JSONL.read_text(encoding="utf-8", errors="replace").splitlines()[
            -EVENT_TAIL_N:
        ]
    except OSError as e:
        out["warn"] = f"讀 event_log 失敗｜{e}"
        return out
    hit: dict[str, Any] | None = None
    for line in reversed(lines):
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(ev, dict):
            continue
        host = str(ev.get("host") or "").strip()
        action = str(ev.get("action") or "").strip()
        if host != "Mini" or action not in MINI_PUBLISH_ACTIONS:
            continue
        hit = ev
        break
    if not hit:
        out["warn"] = f"近 {EVENT_TAIL_N} 筆無 Mini uploaded／queue_done｜疑未出庫或 log 過舊"
        return out
    dt = _event_id_dt(str(hit.get("id") or ""))
    out["last_action"] = str(hit.get("action") or "")
    out["last_slug"] = str(hit.get("slug") or hit.get("run") or "") or None
    out["last_note"] = str(hit.get("note") or "") or None
    if dt:
        out["last_at"] = dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        age = max(0, int((now - dt).total_seconds() // 60))
        out["age_min"] = age
    return out


def _load_rate_card() -> dict[str, Any]:
    if not OPS_DB.is_file():
        return {}
    try:
        data = json.loads(OPS_DB.read_text(encoding="utf-8"))
        rc = (data.get("commands") or {}).get("rate_card") or {}
        return rc if isinstance(rc, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def _sha12(text: str) -> str:
    import hashlib

    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _read_secret_line(path: Path) -> str | None:
    if not path.is_file():
        return None
    try:
        t = path.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return t or None


def _probe_cursor_me(key: str) -> dict[str, Any]:
    try:
        proc = subprocess.run(
            [
                "curl",
                "-sS",
                "-H",
                f"Authorization: Bearer {key}",
                "-H",
                "Accept: application/json",
                "--max-time",
                "15",
                "https://api.cursor.com/v1/me",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return {"ok": False, "error": "curl missing"}
    if proc.returncode != 0:
        return {"ok": False, "error": (proc.stderr or "curl fail")[:120]}
    try:
        data = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError:
        return {"ok": False, "error": "bad json"}
    if not isinstance(data, dict):
        return {"ok": False, "error": "bad body"}
    return {
        "ok": True,
        "apiKeyName": data.get("apiKeyName") or "",
        "userEmail": data.get("userEmail") or "",
        "userId": data.get("userId"),
    }


def _match_cursor_slot(active_key: str) -> str:
    dig = _sha12(active_key)
    for slot, path in CURSOR_BANKS.items():
        bank = _read_secret_line(path)
        if bank and _sha12(bank) == dig:
            return slot
    return "custom"


def _agent_fast_locked(agent_path: Path) -> bool:
    """無頭 agent 是否鎖 composer-2.5 Standard（fast=false）或 env 換模脫 Fast 面。"""
    if not agent_path.is_file():
        return False
    try:
        text = agent_path.read_text(encoding="utf-8")
    except OSError:
        return False
    if "factory_ai_model" not in text:
        return False
    try:
        from factory_ai_model import effective_factory_model, headless_model_safe  # noqa: WPS433

        cfg = effective_factory_model(OUT)
        return headless_model_safe(cfg)
    except Exception:  # noqa: BLE001
        return False


def _build_factory_ai(rc: dict[str, Any]) -> dict[str, Any]:
    """產線寫作 AI 選模＋單價（正本 rate_card.factory_ai；源碼快驗 agent）。"""
    fa = rc.get("factory_ai") if isinstance(rc.get("factory_ai"), dict) else {}
    wh = fa.get("write_headless") if isinstance(fa.get("write_headless"), dict) else {}
    if not wh:
        wh = {
            "model_id": "composer-2.5",
            "variant": "standard",
            "label": "Composer 2.5 Standard",
            "per_1m_tokens_usd": {"input": 0.5, "output": 2.5},
            "fast_variant_per_1m_tokens_usd": {"input": 3, "output": 15},
        }
    agent_rel = str(
        wh.get("agent_source") or "ops/template/WEEK/cron/flash_auto_topic_agent.py"
    )
    agent_path = OUT / agent_rel
    prices = wh.get("per_1m_tokens_usd") if isinstance(wh.get("per_1m_tokens_usd"), dict) else {}
    fast_px = (
        wh.get("fast_variant_per_1m_tokens_usd")
        if isinstance(wh.get("fast_variant_per_1m_tokens_usd"), dict)
        else {}
    )
    try:
        from factory_ai_model import effective_factory_model  # noqa: WPS433

        eff = effective_factory_model(OUT)
        model_id = str(eff.get("model_id") or wh.get("model_id") or "composer-2.5")
        fast_on = bool(eff.get("fast"))
        env_bits = []
        if eff.get("env_model"):
            env_bits.append("model")
        if eff.get("env_fast"):
            env_bits.append("fast")
        env_note = f" env={'+'.join(env_bits)}" if env_bits else ""
    except Exception:  # noqa: BLE001
        model_id = str(wh.get("model_id") or "composer-2.5")
        fast_on = bool(wh.get("fast"))
        env_note = ""
    variant = str(wh.get("variant") or "standard")
    if model_id == "composer-2.5" and fast_on:
        variant = "fast"
    label = str(wh.get("label") or f"{model_id} {variant}".strip())
    variant_short = "Std" if variant.lower() == "standard" else variant
    if model_id == "composer-2.5" and fast_on:
        variant_short = "Fast"
    return {
        "model_id": model_id,
        "variant": variant,
        "label": label,
        "display_short": f"{model_id}·{variant_short}{env_note}",
        "fast_locked_off": _agent_fast_locked(agent_path),
        "agent_source": agent_rel,
        "price_in_usd_m": prices.get("input"),
        "price_out_usd_m": prices.get("output"),
        "fast_price_in_usd_m": fast_px.get("input"),
        "fast_price_out_usd_m": fast_px.get("output"),
        "meter": str(wh.get("meter") or ""),
        "mbp_chat_lock": str(wh.get("mbp_chat_lock") or ""),
    }


def build_fuel_block() -> dict[str, Any]:
    """燃料／費用（正本＝rate_card：寫作 AI 選模＋SDK 訂閱週池＋OpenArt 快照）。

    硬：沒錢／沒額度＝相關段停運；週池無 Admin API → 靠 CURSOR_WEEKLY.<slot>.off。
    顯示：燃料區主卡＝產線 AI 模型（非 Desktop「Cursor chat」）。
    """
    rc = _load_rate_card()
    factory_ai = _build_factory_ai(rc)
    cur = rc.get("cursor") if isinstance(rc.get("cursor"), dict) else {}
    oa = rc.get("openart") if isinstance(rc.get("openart"), dict) else {}
    yt = rc.get("youtube_data_api") if isinstance(rc.get("youtube_data_api"), dict) else {}
    policy = rc.get("factory_fuel") if isinstance(rc.get("factory_fuel"), dict) else {}

    accounts_meta = cur.get("accounts") if isinstance(cur.get("accounts"), dict) else {}
    slots: dict[str, Any] = {}
    for slot, off_path in CURSOR_WEEKLY_OFF.items():
        meta = accounts_meta.get(slot) if isinstance(accounts_meta.get(slot), dict) else {}
        weekly_empty = _weekly_pool_paused(off_path)
        note = ""
        if weekly_empty:
            try:
                note = off_path.read_text(encoding="utf-8").strip().splitlines()[0][:80]
            except OSError:
                note = "週池燒光（旗）"
        slots[slot] = {
            "email": meta.get("email") or "",
            "bank_ok": CURSOR_BANKS[slot].is_file(),
            "weekly_empty": weekly_empty,
            "weekly_off_file": off_path.relative_to(OUT).as_posix() if weekly_empty else None,
            "note": note,
        }

    active_key = _read_secret_line(CURSOR_ACTIVE)
    cursor_probe: dict[str, Any]
    active_slot = None
    if not active_key:
        cursor_probe = {"ok": False, "error": "缺 ops/secrets/cursor_api_key"}
    else:
        active_slot = _match_cursor_slot(active_key)
        cursor_probe = _probe_cursor_me(active_key)
        cursor_probe["slot"] = active_slot
        cursor_probe["sha12"] = _sha12(active_key)

    plans = cur.get("plans_usd_mo") if isinstance(cur.get("plans_usd_mo"), dict) else {}
    portrait = oa.get("portrait_job") if isinstance(oa.get("portrait_job"), dict) else {}
    cr_per = int(portrait.get("credits_per_image") or 30)
    bal_raw = oa.get("balance_snapshot")
    try:
        bal = int(bal_raw) if bal_raw is not None else None
    except (TypeError, ValueError):
        bal = None
    stop_below = int(oa.get("stop_below_credits") or cr_per)
    warn_below = int(oa.get("warn_below_credits") or max(stop_below * 3, stop_below))

    blockers: list[str] = []
    warns: list[str] = []
    if not factory_ai.get("fast_locked_off"):
        warns.append(
            "無頭 agent 未鎖 composer-2.5 Standard（fast=false）｜可能漂 Fast（≈6× 單價）"
        )
    both_empty = all(bool(s.get("weekly_empty")) for s in slots.values()) if slots else False
    active_empty = bool(
        active_slot and slots.get(active_slot, {}).get("weekly_empty")
    )
    if not cursor_probe.get("ok"):
        blockers.append(f"Cursor key 失效｜{cursor_probe.get('error') or '—'}")
    if both_empty:
        blockers.append("Cursor 兩帳週池皆燒光｜寫作無頭停｜等週刷新或加購")
    elif active_empty:
        alt = [k for k, v in slots.items() if k != active_slot and not v.get("weekly_empty")]
        if alt:
            warns.append(
                f"現用 {active_slot} 週池旗＝燒光｜可切 {alt[0]}｜"
                f"`python3 ops/system/cursor_key_switch.py {alt[0]}`"
            )
        else:
            blockers.append(f"現用 {active_slot} 週池燒光且無備援帳")
    for slot, info in slots.items():
        if info.get("weekly_empty") and slot != active_slot:
            note = str(info.get("note") or "").strip()
            # 旗檔常寫「切 X」＝切帳當下指示；現用已是 X → 禁再喊切（通知會錯）
            if active_slot and (
                f"切 {active_slot}" in note or f"切{active_slot}" in note
            ):
                warns.append(
                    f"Cursor {slot} 週池燒光｜已在 {active_slot}｜勿切回"
                )
            elif note and ("燒光" in note or "週池" in note):
                warns.append(f"Cursor {slot}｜{note}")
            else:
                warns.append(f"Cursor {slot} 週池燒光" + (f"｜{note}" if note else ""))

    oa_level = "ok"
    if bal is None:
        warns.append("OpenArt 餘額快照缺｜見 rate_card.openart.balance_snapshot")
        oa_level = "unk"
    elif bal < stop_below:
        blockers.append(f"OpenArt credits={bal}＜{stop_below}｜新人頭停（庫重用仍可）")
        oa_level = "stop"
    elif bal < warn_below:
        warns.append(f"OpenArt credits={bal}＜{warn_below}｜即將不夠新人頭")
        oa_level = "warn"

    if blockers:
        level = "stop"
    elif warns:
        level = "warn"
    else:
        level = "ok"

    portraits_left = (bal // cr_per) if bal is not None and cr_per > 0 else None
    ai_bit = factory_ai.get("display_short") or "—"
    pool_bit = f"週池帳={active_slot or '—'}"
    one = {
        "ok": (
            f"燃料OK｜AI={ai_bit}｜{pool_bit}｜"
            f"OpenArt≈{bal if bal is not None else '—'}cr"
        ),
        "warn": f"燃料告警｜AI={ai_bit}｜" + ("；".join(warns[:2]) or "—"),
        "stop": f"燃料停運｜" + ("；".join(blockers[:2]) or "沒錢／沒額度"),
    }.get(level, "燃料？")

    return {
        "level": level,
        "one_liner": one,
        "blockers": blockers,
        "warns": warns,
        "as_of": rc.get("as_of"),
        "policy": policy,
        "factory_ai": factory_ai,
        "cursor": {
            "active_slot": active_slot,
            "probe": cursor_probe,
            "slots": slots,
            "meter": cur.get("meter") or "",
            "plan_premium_usd_mo": plans.get("Premium"),
            "project_gate": cur.get("project_gate") or "",
            "switch_cmd": "python3 ops/system/cursor_key_switch.py jobs|waan",
        },
        "openart": {
            "plan": oa.get("account_plan") or "",
            "plan_usd_mo": oa.get("plan_list_usd_mo"),
            "plan_credits_mo": oa.get("plan_credits_mo"),
            "credits": bal,
            "credits_as_of": oa.get("balance_as_of") or "",
            "credits_email": oa.get("balance_email") or "",
            "credits_per_portrait": cr_per,
            "portraits_left_est": portraits_left,
            "approx_usd_per_portrait": (portrait.get("approx_usd_from_plan_pool")),
            "level": oa_level,
            "stop_below": stop_below,
            "warn_below": warn_below,
        },
        "youtube": {
            "cash_usd": yt.get("cash_usd", 0),
            "meter": "日桶 quota（insert／thumb）；現金$0但桶盡＝上載停",
            "default_day": yt.get("default_day") or {},
            "per_call_units": yt.get("per_call_units") or {},
        },
        "free_stack": [
            {"id": "Edge TTS", "cash_usd": 0},
            {"id": "ffmpeg", "cash_usd": 0},
            {"id": "SMTP／TG", "cash_usd": 0},
            {"id": "Wiki／Commons", "cash_usd": 0},
        ],
    }


def build_truth_one_liner(snap: dict[str, Any]) -> str:
    """產線現況一句（白話｜寫作＋出版＋待出庫＋在製＋燃料）。"""
    sm = _switch_map(snap["switches"])
    q = snap["queue"]
    if not q:
        q_bit = "待出庫0"
    else:
        q_bit = f"待出庫{len(q)}｜首=`{q[0]['run']}`" + (
            f"…+{len(q) - 1}" if len(q) > 1 else ""
        )
    active_n = int(snap.get("active_total") or 0)
    fuel = snap.get("fuel") if isinstance(snap.get("fuel"), dict) else {}
    fuel_bit = ""
    if fuel:
        lv = str(fuel.get("level") or "")
        if lv == "stop":
            fuel_bit = "｜⚠燃料停運"
        elif lv == "warn":
            fuel_bit = "｜△燃料告警"
    fleet_line = _fleet_cron_status_line(snap)
    if fleet_line:
        cron_part = f"{fleet_line}｜"
    else:
        cron_part = (
            f"寫作本機{sm.get('本機寫作', '?')}／Mini{sm.get('Mini寫作', '?')}｜"
            f"出版本機{sm.get('本機出版', '?')}／Mini{sm.get('Mini出版', '?')}｜"
        )
    base = f"{cron_part}{q_bit}｜在製{active_n}{fuel_bit}"
    pulse = snap.get("mini_publish") or {}
    if pulse.get("stale"):
        age = pulse.get("age_min")
        mini_tags = [
            _host_display_label(h)
            for h in _fleet_hosts(snap)
            if isinstance(h, dict)
            and _host_is_queue_runner(h)
        ]
        pulse_tag = mini_tags[0] if mini_tags else "Mini"
        base += f"｜⚠{pulse_tag}出版無心跳{age}m" if age is not None else f"｜⚠{pulse_tag}出版無心跳"
    return base


def build_snapshot(data: dict[str, Any]) -> dict[str, Any]:
    items = data.get("items") or {}
    stages = Counter()
    active: list[dict[str, str]] = []
    uploaded: list[dict[str, str]] = []
    for run, it in items.items():
        if not isinstance(it, dict):
            continue
        stage = str(it.get("stage") or "?")
        stages[stage] += 1
        title = _item_title(it)
        if stage not in TERMINAL:
            active.append(
                {
                    "stage": stage,
                    "run": str(it.get("run") or run),
                    "title": title,
                    "updated_at": str(it.get("updated_at") or ""),
                }
            )
        elif stage == "uploaded":
            yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
            vid = str(yt.get("video_id") or "").strip()
            studio = str(yt.get("studio_uri") or yt.get("studio") or "").strip()
            if not studio and vid:
                studio = f"https://studio.youtube.com/video/{vid}/edit"
            uploaded.append(
                {
                    "run": str(it.get("run") or run),
                    "title": title,
                    "watch": str(yt.get("watch_uri") or ""),
                    "studio": studio,
                    "public_at": _public_at(it),
                    "privacy": str(yt.get("privacy") or ""),
                    "thumb": str(yt.get("thumb_status") or ""),
                    "ts": _item_sort_key(it),
                }
            )
    active.sort(key=lambda r: r.get("updated_at") or "", reverse=True)
    # 最近上載＝Studio 日期序（public_at＝publishedAt／首次上載）；缺戳排後
    # 禁退 studio_synced_at（ts）：「同步線上數據」同步會污染前 N
    uploaded.sort(key=lambda r: r.get("public_at") or "", reverse=True)

    switches = []
    for sw in SWITCHES:
        state, basis = _switch_state(sw)
        slot_info = _switch_slot_cell(sw, state)
        switches.append(
            {
                "line": sw["line"],
                "state": state,
                "basis": basis,
                "open_cmd": sw["open_cmd"],
                "close_cmd": sw["close_cmd"],
                **slot_info,
            }
        )

    pq = data.get("produce_queue") or data.get("queue") or []
    pub = data.get("publish_queue") or []
    q_rows = _queue_rows(pq)
    q_live = _queue_live_rows(q_rows, items)
    pub_rows = _queue_rows(pub)
    pub_live = _queue_live_rows(pub_rows, items)
    q_stale_n = max(0, len(q_rows) - len(q_live))
    now_utc = datetime.now(timezone.utc)
    now_local = now_utc.astimezone(LOCAL_TZ)
    week = _load_week()
    ship_days = _build_ship_days(items, week, now_local=now_local)
    day_packs = _ship_days_list(ship_days)
    uploaded_today = list((day_packs[0].get("rows") if day_packs else []) or [])
    uploaded_yday = list((day_packs[1].get("rows") if len(day_packs) > 1 else []) or [])
    uploaded_week = [
        r for p in day_packs for r in (p.get("rows") or []) if isinstance(r, dict)
    ]
    # uploaded_24h＝預設頁（今天）；窗＝近一週
    uploaded_24h = uploaded_today
    upload_health = _upload_health(uploaded_week, uploaded_today)
    mini_pub = _mini_publish_pulse(now=now_utc)
    mini_switch = next((s for s in switches if s.get("line") == "Mini出版"), None)
    mini_soft_on = bool(mini_switch and mini_switch.get("state") == "開")
    age = mini_pub.get("age_min")
    # 無心跳告警：只看真待產（幽靈 .queue_done／uploaded 不觸發）
    if mini_soft_on and q_live and (
        age is None or int(age) >= MINI_STALE_MIN or mini_pub.get("warn")
    ):
        mini_pub["stale"] = True
        if not mini_pub.get("warn"):
            mini_pub["warn"] = (
                f"軟開但距上次 Mini 出庫 {age}m≥{MINI_STALE_MIN}m｜"
                f"真待產={len(q_live)}｜疑 launchd／worker 未跑（軟開≠心跳）"
            )
    elif q_stale_n and not q_live:
        mini_pub["stale"] = False
        # 幽靈占位不告警；備註給 PjM 一眼
        if not mini_pub.get("warn"):
            mini_pub["note"] = f"queue 幽靈{q_stale_n}（已 done／uploaded｜不計無心跳）"
    snap = {
        "purpose": PURPOSE,
        "catalog_updated_at": data.get("updated_at"),
        "week_updated_at": week.get("updated_at") if isinstance(week, dict) else None,
        "report_generated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "handoff_next": _handoff_next(),
        "switches": switches,
        "mini_publish": mini_pub,
        "queue": q_live,
        "publish_queue": pub_live,
        "queue_stale_n": q_stale_n,
        "publish_queue_n": len(pub_live),
        "stage_counts": dict(sorted(stages.items(), key=lambda kv: (-kv[1], kv[0]))),
        "active": active[:ACTIVE_RECENT_N],
        "active_total": len(active),
        "uploaded_recent": uploaded[:UPLOADED_RECENT_N],
        "uploaded_24h": uploaded_24h,
        "uploaded_24h_n": len(uploaded_24h),
        "uploaded_24h_hours": UPLOADED_24H_HOURS,
        "uploaded_yesterday_n": len(uploaded_yday),
        "uploaded_week_n": len(uploaded_week),
        "ship_days": ship_days,
        "ship_window": "week7",
        "upload_health": upload_health,
    }
    snap["fuel"] = build_fuel_block()
    snap["write_schedule"] = _load_flash_write_schedule_conf()
    # 當前 OUT crontab（產線管理定時＋後台 job｜主機庫自報）
    try:
        snap["host_crons"] = collect_host_crons()
    except Exception as e:  # noqa: BLE001
        snap["host_crons"] = {
            "checked_at": None,
            "pipeline_status_cron": {
                **PIPELINE_STATUS_CRON,
                "soft": "?",
                "installed": False,
                "one_liner": f"crontab 採集失敗｜{type(e).__name__}: {e}",
            },
            "hosts": [],
            "error": f"{type(e).__name__}: {e}",
        }
    # 機器庫／撞庫：已自產線畫面下架（2026-11-26）｜需檢查＝獨立口令 DB一覽
    snap["truth_one_liner"] = build_truth_one_liner(snap)
    snap["truth_bullets"] = build_truth_bullets(snap)
    snap["forecast"] = build_production_forecast(snap)
    snap["rd_count"] = 0
    week_n, week_up = _week_uploaded_rows(week, UPLOADED_RECENT_N)
    snap["week_count"] = week_n
    snap["week_uploaded_recent"] = week_up
    if RD_CATALOG.is_file():
        try:
            rd = json.loads(RD_CATALOG.read_text(encoding="utf-8"))
            ideas = rd.get("ideas") or {}
            snap["rd_count"] = len(ideas) if isinstance(ideas, dict) else 0
        except Exception:
            snap["rd_count"] = 0
    return snap


def _stage_of(data: dict[str, Any], slug: str) -> str | None:
    items = data.get("items") or {}
    it = items.get(slug)
    if isinstance(it, dict):
        return str(it.get("stage") or "?")
    # also try with/without prefix noise
    for k, v in items.items():
        if k == slug or str((v or {}).get("run") if isinstance(v, dict) else "") == slug:
            if isinstance(v, dict):
                return str(v.get("stage") or "?")
    return None


def audit_handoff(
    text: str, data: dict[str, Any], snap: dict[str, Any]
) -> list[dict[str, str]]:
    """找出 HANDOFF 內與 DB／queue 矛盾的產線宣稱。"""
    issues: list[dict[str, str]] = []
    if not text.strip():
        return [{"kind": "missing", "detail": "無 HANDOFF.md", "line": ""}]

    qset = _queue_slugs(snap["queue"])
    # managed section present?
    if HANDOFF_SECTION not in text:
        issues.append(
            {
                "kind": "missing_section",
                "detail": f"缺 `{HANDOFF_SECTION}`（將由產線管理寫入）",
                "line": "",
            }
        )
    else:
        # 只核對「- queue[]：…」那一行（勿把在製／最近上載的 slug 當入隊）
        m = re.search(
            rf"(^{re.escape(HANDOFF_SECTION)}\s*\n)(.*?)(?=^## |\Z)",
            text,
            re.MULTILINE | re.DOTALL,
        )
        if m:
            body = m.group(2)
            q_line = ""
            for ln in body.splitlines():
                if re.match(r"^\s*-\s*queue\[\]\s*：", ln):
                    q_line = ln
                    break
            if q_line:
                q_empty = bool(re.search(r"queue\[\]\s*：\s*空\b", q_line))
                if q_empty and qset:
                    issues.append(
                        {
                            "kind": "section_stale",
                            "detail": f"產線現況寫 queue 空但 DB queue={len(qset)}",
                            "line": q_line.strip()[:120],
                        }
                    )
                for slug in RUN_RE.findall(q_line):
                    if slug not in qset:
                        st = _stage_of(data, slug) or "?"
                        issues.append(
                            {
                                "kind": "section_stale",
                                "detail": (
                                    f"產線現況 queue 列 `{slug}` 但 queue[] 無｜stage={st}"
                                ),
                                "line": slug,
                            }
                        )
                if (not q_empty) and (not RUN_RE.findall(q_line)) and qset:
                    issues.append(
                        {
                            "kind": "section_stale",
                            "detail": f"產線現況 queue 非空敘述但未列 slug；DB queue={len(qset)}",
                            "line": q_line.strip()[:120],
                        }
                    )
                if (not q_empty) and (not qset) and ("空" not in q_line):
                    issues.append(
                        {
                            "kind": "section_stale",
                            "detail": "產線現況 queue 非空但 DB queue[]＝空",
                            "line": q_line.strip()[:120],
                        }
                    )

    # scan claim lines outside managed section (esp 下一動)
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        # 正本段 bullet／已標「正本＝」的指標行：不當手寫宣稱（指標句由 sync 覆寫）
        if line.startswith("- 對帳："):
            continue
        if "正本＝" in line and "產線現況" in line:
            continue
        if not CLAIM_RE.search(line):
            continue
        plain = re.sub(r"[*`]", "", line)
        slugs = RUN_RE.findall(plain)
        producing = bool(re.search(r"產片中|已入隊|入隊", plain))
        if "產線現況" in plain and producing and not slugs:
            # generic stale narrative without slug — still worth rewrite pointer
            if not qset:
                issues.append(
                    {
                        "kind": "claim_stale",
                        "detail": "宣稱產片／入隊但 queue[]＝空",
                        "line": plain[:120],
                    }
                )
        for slug in slugs:
            st = _stage_of(data, slug)
            if producing:
                if slug not in qset:
                    issues.append(
                        {
                            "kind": "claim_stale",
                            "detail": (
                                f"`{slug}` 宣稱入隊／產片中，但 queue[] 無"
                                + (f"｜DB stage={st}" if st else "｜DB 無此 item")
                            ),
                            "line": plain[:120],
                        }
                    )
                elif st == "uploaded":
                    issues.append(
                        {
                            "kind": "claim_stale",
                            "detail": f"`{slug}` 宣稱產片中但 stage=uploaded",
                            "line": plain[:120],
                        }
                    )
            elif "產線現況" in plain and st == "uploaded" and slug not in qset:
                issues.append(
                    {
                        "kind": "claim_stale",
                        "detail": f"產線現況仍掛已上載 `{slug}`（stage=uploaded）",
                        "line": plain[:120],
                    }
                )
    # dedupe by detail+line
    seen: set[str] = set()
    out: list[dict[str, str]] = []
    for iss in issues:
        key = iss["kind"] + "|" + iss["detail"] + "|" + iss["line"]
        if key in seen:
            continue
        seen.add(key)
        out.append(iss)
    return out


def _replace_section(text: str, bullets: list[str]) -> str:
    body = "\n".join(bullets) + "\n\n（改這段＝再跑口令「產線管理」；勿手寫 queue／產片狀態）\n\n"
    block_re = re.compile(
        rf"(^{re.escape(HANDOFF_SECTION)}\s*\n)(.*?)(?=^## |\Z)",
        re.MULTILINE | re.DOTALL,
    )
    m = block_re.search(text)
    if m:
        return text[: m.start()] + HANDOFF_SECTION + "\n\n" + body + text[m.end() :]
    # insert after 下一動 section if present, else append
    next_re = re.compile(r"(^##\s*下一動[^\n]*\n.*?)(?=^## |\Z)", re.MULTILINE | re.DOTALL)
    m2 = next_re.search(text)
    if m2:
        insert_at = m2.end()
        return (
            text[:insert_at].rstrip()
            + "\n\n"
            + HANDOFF_SECTION
            + "\n\n"
            + body
            + text[insert_at:]
        )
    return text.rstrip() + f"\n\n{HANDOFF_SECTION}\n\n{body}"


def _rewrite_next_claim_lines(text: str, one_liner: str) -> tuple[str, int]:
    """下一動內過期產線宣稱 → 覆寫成正本一句（含粗體首行「已入隊／產片」）。"""
    m = re.search(r"(^##\s*下一動[^\n]*\n)(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    if not m:
        return text, 0
    head, body = m.group(1), m.group(2)
    changed = 0
    new_lines: list[str] = []
    lead_done = False
    for ln in body.splitlines():
        plain = ln.strip()
        prefix = ""
        pm = re.match(r"^(\s*(?:\d+\.|[-*])\s*)", ln)
        if pm:
            prefix = pm.group(1)
        # 已是正本指標句 → 只覆寫成當下 one_liner（勿重複疊）
        if plain and "正本＝`## 產線現況`" in plain:
            want = f"{prefix}產線現況：{one_liner}（正本＝`## 產線現況`）"
            # 去掉錯誤殘留的 *／** 前綴雜訊
            want = re.sub(r"^(\s*)\*{1,2}", r"\1", want)
            if ln.strip() != want.strip():
                new_lines.append(want)
                changed += 1
            else:
                new_lines.append(ln)
            lead_done = True
            continue
        # 指標句／過期入隊／產片宣稱 → 一律改指正本一句
        stale = bool(
            plain
            and (
                (
                    re.search(r"產線現況", plain)
                    and (
                        RUN_RE.search(plain)
                        or re.search(r"產片|入隊", plain)
                        or "正本＝" in plain
                        or "queue[]" in plain
                    )
                )
                or CLAIM_RE.search(plain)
                or re.search(r"MINI\s*出版\s*＝\s*開|出版＝開（每10分）", plain)
            )
        )
        if stale:
            new_lines.append(f"{prefix}產線現況：{one_liner}（正本＝`## 產線現況`）")
            changed += 1
            lead_done = True
        else:
            new_lines.append(ln)
    # 無任何可覆寫行時，若首段空白／無正本句 → 補一句
    if not lead_done and one_liner:
        # 插在第一個非空行前
        inserted = False
        out2: list[str] = []
        for ln in new_lines:
            if not inserted and ln.strip():
                out2.append(f"**產線現況：**{one_liner}（正本＝`## 產線現況`）")
                out2.append("")
                inserted = True
                changed += 1
            out2.append(ln)
        if not inserted:
            out2.append(f"**產線現況：**{one_liner}（正本＝`## 產線現況`）")
            out2.append("")
            changed += 1
        new_lines = out2
    new_body = "\n".join(new_lines).rstrip() + "\n\n"
    return text[: m.start()] + head + new_body + text[m.end() :], changed


def _strip_stale_pipeline_dup_sections(text: str) -> str:
    """刪人手「## 產線現況（…）」旁線段（只留正本 `## 產線現況`）。"""
    return re.sub(
        r"(^##\s*產線現況[（(][^\n]*\n)(.*?)(?=^## |\Z)",
        "",
        text,
        flags=re.MULTILINE | re.DOTALL,
    )


def sync_handoff(
    data: dict[str, Any], snap: dict[str, Any], *, dry_run: bool
) -> dict[str, Any]:
    text = HANDOFF.read_text(encoding="utf-8") if HANDOFF.is_file() else ""
    issues = audit_handoff(text, data, snap)
    bullets = snap["truth_bullets"]
    one = snap["truth_one_liner"]
    if not text.strip():
        return {
            "wrote": False,
            "issues": issues,
            "rewrote_next": 0,
            "detail": "無 HANDOFF — 跳過寫入",
        }

    new_text = _strip_stale_pipeline_dup_sections(text)
    new_text = _replace_section(new_text, bullets)
    new_text, n_next = _rewrite_next_claim_lines(new_text, one)
    changed = new_text != text
    if dry_run:
        return {
            "wrote": False,
            "issues": issues,
            "rewrote_next": n_next if changed else 0,
            "would_write": changed or bool(issues),
            "detail": "dry-run｜未寫檔",
            "truth_one_liner": one,
        }
    if changed:
        HANDOFF.write_text(new_text, encoding="utf-8")
    # re-audit after write for report
    post = audit_handoff(
        new_text if changed else text, data, {**snap, "handoff_next": _handoff_next(new_text)}
    )
    # after sync, claim_stale on rewritten lines should be gone; section ok
    return {
        "wrote": changed,
        "issues_before": issues,
        "issues_after": post,
        "rewrote_next": n_next,
        "detail": "已寫 `runs/HANDOFF.md` ## 產線現況" if changed else "HANDOFF 已與正本一致",
        "truth_one_liner": one,
    }


def _parse_crontab_text(raw: str) -> list[str]:
    lines: list[str] = []
    for ln in (raw or "").splitlines():
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        lines.append(s)
    return lines


def _crontab_via(
    *,
    label: str,
    argv: list[str],
    timeout: int = 12,
) -> dict[str, Any]:
    try:
        r = subprocess.run(
            argv,
            cwd=str(OUT),
            env=os.environ.copy(),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except Exception as e:  # noqa: BLE001
        return {
            "host": label,
            "ok": False,
            "error": f"{type(e).__name__}: {e}",
            "jobs": [],
            "n": 0,
        }
    text = (r.stdout or "").strip()
    err = (r.stderr or "").strip()
    if r.returncode != 0 and not text:
        # crontab -l：無 job 常 rc=1
        if "no crontab" in err.lower() or "no crontab" in text.lower():
            return {"host": label, "ok": True, "jobs": [], "n": 0, "note": "無 crontab"}
        return {
            "host": label,
            "ok": False,
            "error": (err or text or f"rc={r.returncode}")[:240],
            "jobs": [],
            "n": 0,
        }
    jobs = _parse_crontab_text(text)
    return {"host": label, "ok": True, "jobs": jobs, "n": len(jobs)}


def _classify_cron_job(line: str) -> str:
    """粗分定時器用途（畫面只報數｜禁貼 path）。"""
    s = line or ""
    if "mini_pipeline_status_cron" in s:
        return "產線管理"
    if "worldlens_queue_once" in s or "mbp_queue_once" in s:
        return "出版殘留"
    if (
        "flash_auto_full_cron" in s
        or "mini_auto_full_cron" in s
        or "mbp_auto_full_cron" in s
        or "flash_auto_topic" in s
    ):
        return "Cron製作"
    if "week_" in s and "cron" in s:
        return "匯報"
    return "其他"


def _summarize_host_crons(host: dict[str, Any]) -> dict[str, Any]:
    """單機：定時器總數＋分類計數（人眼摘要｜無 path）。"""
    out = {
        "host": host.get("host"),
        "ok": bool(host.get("ok")),
        "error": host.get("error"),
        "timers_n": 0,
        "by_kind": {},
        "kinds_line": "—",
    }
    if not host.get("ok"):
        out["kinds_line"] = str(host.get("error") or "讀取失敗")[:120]
        return out
    jobs = list(host.get("jobs") or [])
    out["timers_n"] = len(jobs)
    if not jobs:
        out["kinds_line"] = "無定時器"
        return out
    counts: Counter[str] = Counter()
    for j in jobs:
        counts[_classify_cron_job(j)] += 1
    # 穩定順序：寫作／出版／產線管理／匯報／其他
    order = ("Cron製作", "出版殘留", "產線管理", "匯報", "其他")
    bits: list[str] = []
    by_kind: dict[str, int] = {}
    for k in order:
        n = int(counts.get(k) or 0)
        if n:
            by_kind[k] = n
            bits.append(f"{k}×{n}")
    for k, n in sorted(counts.items()):
        if k not in by_kind and n:
            by_kind[k] = int(n)
            bits.append(f"{k}×{n}")
    out["by_kind"] = by_kind
    out["kinds_line"] = "｜".join(bits) if bits else "—"
    return out


def collect_host_crons() -> dict[str, Any]:
    """Fleet 正本＝runs/HOST_CATALOG.json（各機 --register）；禁 SSH 掃對端 crontab。

    產線管理定時＝當前 OUT 本機 crontab｜預設每小時 :15。
    """
    from host_registry import build_fleet_view, register_host  # noqa: WPS433

    on_p = OPS / "cron" / "MINI_PIPELINE_STATUS.on"
    off_p = OPS / "cron" / "MINI_PIPELINE_STATUS.off"
    soft = "開" if on_p.is_file() and not off_p.is_file() else (
        "停" if off_p.is_file() else "缺.on"
    )
    try:
        register_host(source="pipeline_status_print")
    except Exception:  # noqa: BLE001
        pass
    fleet = build_fleet_view()
    hosts = list(fleet.get("hosts") or [])
    has_ps = any(
        int((h.get("by_kind") or {}).get("產線管理") or 0) > 0
        for h in hosts
        if isinstance(h, dict) and h.get("alive")
    )
    stale = int(fleet.get("stale_minutes") or 90)
    online = int(fleet.get("hosts_online") or 0)
    in_db = int(fleet.get("hosts_in_db") or 0)
    cron_note = str(fleet.get("cron_note") or "")
    return {
        "checked_at": fleet.get("checked_at")
        or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "timers_total": int(fleet.get("timers_total") or 0),
        "fleet_source": fleet.get("source"),
        "hosts_online": online,
        "hosts_in_db": in_db,
        "stale_minutes": stale,
        "cron_note": cron_note,
        "pipeline_status_cron": {
            **PIPELINE_STATUS_CRON,
            "soft": soft,
            "installed": has_ps,
            "one_liner": (
                f"主機庫｜在線 **{online}** 台｜庫內 {in_db} 筆｜"
                f"逾 {stale}m 未報到＝離線｜cron＝各機自報｜"
                f"產線管理軟停={soft}｜"
                f"{'有主機已裝產線定時' if has_ps else '無在線主機回報產線定時'}"
            ),
        },
        "hosts": hosts,
    }


def refresh_online_stats(*, today_only: bool = True) -> dict[str, Any]:
    """可選｜產線管理 `--online`：只刷台北今天（禁全庫；不重驗封面 CDN）。

    預設口令「產線管理」**不呼叫**（用 DB｜快）。全庫線上＝「同步線上數據」。
    看／讚／留不進產線畫面（投資人另軌）。
    """
    report: dict[str, Any] = {
        "flash": None,
        "week": None,
        "thumbs": "skip",
        "ok": True,
        "today_only": today_only,
    }
    try:
        from flash_online_refresh import refresh as flash_online_refresh  # noqa: WPS433

        print(
            "[pipeline] → online worker（flash｜today_only｜無封面 CDN）",
            flush=True,
        )
        flash_online_refresh(dry_run=False, today_only=today_only)
        report["flash"] = "ok"
    except Exception as e:  # noqa: BLE001
        report["flash"] = f"{type(e).__name__}: {e}"
        report["ok"] = False
        print(f"[pipeline] WARN flash_online: {report['flash']}", flush=True)
    if WEEK_CATALOG.is_file():
        try:
            sys.path.insert(0, str(OPS / "template" / "WEEK"))
            from week_online_refresh import refresh as week_online_refresh  # noqa: WPS433

            print(
                "[pipeline] → online worker（匯報｜today_only）",
                flush=True,
            )
            week_online_refresh(dry_run=False, today_only=today_only)
            report["week"] = "ok"
        except Exception as e:  # noqa: BLE001
            report["week"] = f"{type(e).__name__}: {e}"
            report["ok"] = False
            print(f"[pipeline] WARN week_online: {report['week']}", flush=True)
    else:
        report["week"] = "removed"
        print("[pipeline] SKIP week_online：匯報產品包已移除", flush=True)
    return report


def render_table(
    snap: dict[str, Any],
    sync_report: dict[str, Any] | None = None,
    online_report: dict[str, Any] | None = None,
) -> str:
    flash_upd = _fmt_ts_clear(str(snap.get("catalog_updated_at") or ""))
    week_upd = _fmt_ts_clear(str(snap.get("week_updated_at") or ""))
    gen_at = _fmt_ts_clear(str(snap.get("report_generated_at") or ""))
    if online_report is None:
        online_note = "本輪用 DB（預設不打 YT｜全庫線上＝「同步線上數據」）"
    elif online_report.get("ok"):
        scope = "今天" if online_report.get("today_only") else "全庫"
        online_note = f"本輪已刷線上（{scope}｜無看讚留欄）"
    else:
        online_note = (
            f"本輪線上刷新有警告｜flash={online_report.get('flash')}｜"
            f"week={online_report.get('week')}"
        )
    lines = [
        "產線管理（正本＝產品包 WEEK_CATALOG.queue／items.stage＋cron 軟停檔）",
        f"**數據最後更新**｜flash 庫＝{flash_upd}｜匯報庫＝{week_upd}",
        f"**本表產生**｜{gen_at}｜{online_note}",
        f"產線現況（一句｜寫作／出版＝cron 開停；待出庫＝queue[]；在製＝未終態）："
        f"{snap.get('truth_one_liner') or '—'}",
        f"匯報：{snap.get('week_count', 0)} 筆｜R&D 靈感：{snap.get('rd_count', 0)} 筆",
    ]
    lines.extend(_render_fleet_cron_table(snap))

    mp = snap.get("mini_publish") or {}
    last_at = _fmt_ts_clear(str(mp.get("last_at") or ""))
    age = mp.get("age_min")
    age_bit = f"{age}m" if age is not None else "—"
    slug = mp.get("last_slug") or "—"
    act = mp.get("last_action") or "—"
    warn = str(mp.get("warn") or "").strip()
    lines.extend(
        [
            "",
            "### 出庫心跳（event_log｜出庫機｜軟開≠真跑）",
            f"上次出庫 `{act}`｜`{slug}`｜{last_at}｜距今 {age_bit}"
            + (f"｜⚠ {warn}" if warn else ""),
        ]
    )

    # stdout 精簡機器圖（完整＝HTML｜寫作窗外＝待＝停產）
    def _write_sym(fh: dict[str, Any]) -> str:
        w_line = _host_write_switch_line(fh)
        fw = _host_flash_write(fh)
        if not (fw or _host_has_write_cron_hint(fh)):
            return "—"
        sw = _merge_host_soft(fh, snap, w_line or "", blob=fw or {})
        st = str(sw.get("state") or "?")
        eff = str(sw.get("effective") or st)
        if st == "開" and eff == "待":
            nxt = sw.get("next_slot") or ""
            return f"△待→{nxt}" if nxt else "△待"
        if st == "開" and eff == "盡":
            return "○盡"
        return "●開" if st == "開" else ("○停" if st == "停" else st)

    def _pub_sym(fh: dict[str, Any]) -> str:
        is_runner = _host_is_queue_runner(fh)
        st = _host_pub_state_short(fh, snap)
        if is_runner and (mp.get("stale") or mp.get("warn")) and st == "開":
            return "⚠開"
        return "●開" if st == "開" else ("○停" if st == "停" else st)

    qn = len(snap.get("queue") or [])
    fc = snap.get("forecast") if isinstance(snap.get("forecast"), dict) else {}
    mach_lines: list[str] = []
    fleet_rows = _fleet_hosts(snap)
    has_mini_row = False
    for fh in fleet_rows:
        label = _host_display_label(fh)
        w_line = _host_write_switch_line(fh)
        is_queue = _host_is_queue_runner(fh)
        if is_queue:
            has_mini_row = True
        extra = f"  心跳{age_bit}" if is_queue and age is not None else ""
        w_sym = _write_sym(fh)
        pub_sym = _pub_sym(fh)
        mach_lines.append(
            f"{label}  寫作{w_sym}  出版{pub_sym}{extra}"
        )
    if not mach_lines:
        mach_lines.append("（無 HOST_CATALOG 登記主機）")
    elif qn:
        mach_lines.insert(1, f"          │ queue={qn} →")
    lines.extend(
        [
            "",
            "### 生產機器狀態（圖｜完整見 HTML）",
            "```",
            *mach_lines,
            "```",
            f"預估產出｜{fc.get('one_liner') or '—'}",
            f"（假設｜{fc.get('assumption') or '1寫作slot≈1集'}）",
        ]
    )

    lines.extend(["", "### queue[]（待出庫｜Mini／本機出版領料）", "| run | note |", "|---|---|"])
    q = snap["queue"]
    if not q:
        lines.append("| （空） | — |")
    else:
        for r in q:
            lines.append(f"| `{r['run']}` | {r['note'] or '—'} |")

    lines.extend(
        [
            "",
            f"### 在製／非終態（DB｜最多 {ACTIVE_RECENT_N}；總 {snap['active_total']}）",
            "| stage | run | 題／註 |",
            "|---|---|---|",
        ]
    )
    if not snap["active"]:
        lines.append("| （無） | — | — |")
    else:
        for r in snap["active"]:
            lines.append(
                f"| **{r['stage']}** | `{r['run']}` | {r['title'] or '—'} |"
            )

    lines.extend(["", "### 階段計數（全庫 items）", "| stage | n |", "|---|---|"])
    for stage, n in (snap.get("stage_counts") or {}).items():
        lines.append(f"| {stage} | {n} |")

    ship_days = snap.get("ship_days") if isinstance(snap.get("ship_days"), dict) else {}
    day_packs = _ship_days_list(ship_days)
    summary_bits = [
        f"{p.get('label') or p.get('md')} {p.get('md')}＝{int(p.get('n') or 0)}"
        for p in day_packs
    ]
    lines.extend(
        [
            "",
            "### 出貨（工廠｜近一週每日翻頁｜預設今天）",
            "｜".join(summary_bits) + f"｜畫面＝`{PIPELINE_STATUS_REL}`",
        ]
    )
    for p in day_packs:
        lab = str(p.get("label") or "")
        md = str(p.get("md") or "")
        n = int(p.get("n") or 0)
        rows = list(p.get("rows") or [])
        lines.extend(
            [
                "",
                f"#### {lab} {md}（共 {n}）",
                "| 題 | 上載 | 出貨 |",
                "|---|---|---|",
            ]
        )
        if not rows:
            lines.append("| （無） | — | — |")
        else:
            for r in rows:
                title = _row_display_title(r)
                host = str(r.get("upload_host") or _upload_host_for_row(r))
                up = _fmt_ts_local_short(_row_ship_at(r))
                lines.append(f"| {title} | {host} | {up} |")

    lines.extend(["", "### HANDOFF 對帳"])
    if sync_report is None:
        lines.append("（未跑對帳｜`--no-sync`）")
    else:
        lines.append(sync_report.get("detail") or "—")
        before = sync_report.get("issues_before") or sync_report.get("issues") or []
        if before:
            lines.append("| 問題 | 明細 |")
            lines.append("|---|---|")
            for iss in before:
                lines.append(
                    f"| {iss.get('kind')} | {iss.get('detail')} |"
                )
        else:
            lines.append("對帳前：無不同步")
        after = sync_report.get("issues_after")
        if isinstance(after, list):
            remain = [
                i
                for i in after
                if i.get("kind")
                not in ("missing_section",)  # 寫入前才有
            ]
            if remain:
                lines.append("| 對帳後仍異 | 明細 |")
                lines.append("|---|---|")
                for iss in remain:
                    lines.append(f"| {iss.get('kind')} | {iss.get('detail')} |")
            else:
                lines.append("對帳後：已對齊正本")
        if sync_report.get("rewrote_next"):
            lines.append(f"下一動改寫宣稱行：{sync_report['rewrote_next']}")

    lines.extend(
        [
            "",
            "### 下一動（HANDOFF 首行）",
            snap.get("handoff_next") or "見 runs/HANDOFF.md",
            "",
            "改口令＝`OPS_CATALOG.commands`；開關＝開／停 cron；出庫真相＝`queue[]`；"
            "HANDOFF＝人眼；脈衝＝`event_log` action=`pipeline_status`（硬｜每次管家寄 PjM）。",
        ]
    )
    return "\n".join(lines)


def _row_display_title(r: dict[str, Any]) -> str:
    title = str(r.get("title") or "—").strip() or "—"
    cross = str(r.get("cross_chat") or "").strip()
    if r.get("product") == "匯報" and cross:
        return f"{cross}｜{title}"
    return title


def _switch_by_line(snap: dict[str, Any], line: str) -> dict[str, Any]:
    for s in snap.get("switches") or []:
        if isinstance(s, dict) and s.get("line") == line:
            return s
    return {}


def _lane_chip(state: str, *, stale: bool = False) -> tuple[str, str]:
    """回傳 (css_class, 顯示字)。"""
    st = (state or "?").strip()
    if stale:
        return "lane bad", "開·無心跳"
    if st == "開":
        return "lane on", "開"
    if st == "停":
        return "lane off", "停"
    return "lane unk", st or "?"


def _lane_mark(
    soft: str,
    *,
    effective: str | None = None,
    stale: bool = False,
    next_slot: str | None = None,
) -> tuple[str, str]:
    """緊湊標記：(css, 顯示)。寫作看 effective：待／盡＝停產視覺。"""
    soft_s = (soft or "?").strip()
    eff = (effective or soft_s).strip()
    if stale and soft_s == "開":
        return "mk bad", "⚠停"
    if soft_s == "停" or eff == "停":
        return "mk off", "停"
    if soft_s == "開" and eff == "盡":
        return "mk off", "盡"
    if soft_s == "開" and eff == "待":
        # 軟開＋窗外＝停產；標下一槽
        nxt = (next_slot or "").strip()
        lab = f"待→{nxt}" if nxt else "待"
        return "mk idle", lab
    if soft_s == "開" or eff == "開":
        return "mk on", "開"
    return "mk unk", "?"


def _write_slots_left(sw: dict[str, Any]) -> int:
    """軟開寫作線今日剩餘 slot 數；停／無槽＝0。假設 1 slot ≈ 1 集入庫。"""
    if str(sw.get("state") or "") != "開":
        return 0
    n = sw.get("slots_left_n")
    return int(n) if isinstance(n, int) and n >= 0 else 0


def _writing_slot_cell(sw: dict[str, Any]) -> str:
    if str(sw.get("state") or "") != "開":
        return "—"
    left = int(sw.get("slots_left_n") or 0)
    nxt = sw.get("next_slot") or "—"
    if left:
        meta = str(sw.get("schedule_meta") or "").strip()
        bit = f"剩{left}｜下一{nxt}"
        return f"{bit}｜{meta}" if meta and meta != "—" else bit
    eff = str(sw.get("effective") or "")
    if eff == "待":
        return f"窗外｜下一{nxt}"
    if eff == "盡":
        return "今日槽盡"
    return "—"


def _render_fleet_cron_table(snap: dict[str, Any]) -> list[str]:
    """各機 cron 表（唯一開關真相；舊本機/Mini 四列僅內部 fallback）。"""
    lines = [
        "",
        "### 各機 cron（HOST_CATALOG）",
        "| 主機 | Cron製作 | 今日槽 | 出版殘留 | 依據 |",
        "|---|---|---|---|---|",
    ]
    fleet = _fleet_hosts(snap)
    if not fleet:
        lines.append("| （無登記主機） | — | — | — | `host_registry --register` |")
        return lines
    for fh in fleet:
        if not isinstance(fh, dict):
            continue
        label = _host_display_label(fh)
        w_line = _host_write_switch_line(fh)
        fw = _host_flash_write(fh)
        if fw or _host_has_write_cron_hint(fh):
            wsw = _merge_host_soft(fh, snap, w_line or "", blob=fw or {})
            w_disp = str(wsw.get("effective") or wsw.get("state") or "—")
            w_slot = _writing_slot_cell(wsw)
            w_basis = str(wsw.get("basis") or fw.get("basis") or "—")
        else:
            w_disp = "—"
            w_slot = "—"
            w_basis = "未裝 C01 定時"
        p_line = _host_pub_switch_line(fh)
        fp = _host_flash_publish(fh)
        psw = _merge_host_soft(fh, snap, p_line, blob=fp or {})
        p_disp = _host_pub_state_short(fh, snap)
        p_basis = str(fp.get("basis") or psw.get("basis") or "—")
        lines.append(
            f"| **{label}** | **{w_disp}** | {w_slot} | **{p_disp}** | {w_basis} |"
        )
    return lines


def _active_stage_breakdown(snap: dict[str, Any]) -> Counter[str]:
    active = snap.get("active") or []
    return Counter(
        str(a.get("stage") or "?")
        for a in active
        if isinstance(a, dict)
    )


def _wip_kpi_sub(snap: dict[str, Any]) -> str:
    """在製 KPI 副標（stage 分佈；produced＋空 queue＝已制片未入隊）。"""
    c = _active_stage_breakdown(snap)
    if not c:
        return "無非終態"
    sub = "｜".join(f"{k}×{v}" for k, v in c.most_common(3))
    q_n = len(snap.get("queue") or [])
    if set(c.keys()) == {"produced"} and q_n == 0:
        sub += "｜已制片未入隊"
    return sub


def _ship_today_kpi_sub(n_today: int) -> str:
    return "本日上架" if n_today > 0 else ""


def _forecast_host_detail(fc: dict[str, Any]) -> str:
    """各機寫槽一句（去重複用）。"""
    ol = str(fc.get("one_liner") or "")
    if "（" in ol and "）" in ol:
        return ol.split("（", 1)[1].rsplit("）", 1)[0].strip()
    return ""


def _wip_pipeline_alert_html(snap: dict[str, Any]) -> str:
    """待出庫空但 produced 積壓 → 提醒（心跳≠出貨）。"""
    c = _active_stage_breakdown(snap)
    q_n = len(snap.get("queue") or [])
    prod_n = int(c.get("produced") or 0)
    if prod_n < 1 or q_n > 0:
        return ""
    msg = (
        f"待出庫 0，但 {prod_n} 集 stage=produced（已制片）未入 queue[]｜"
        "出庫 cron 只讀 queue｜今日出貨只計 uploaded"
    )
    return f'<p class="wip-inline meta">⚠ {html.escape(msg)}</p>'


def build_production_forecast(snap: dict[str, Any]) -> dict[str, Any]:
    """產線預估產出（全廠合計｜登記主機彙總寫槽；在庫＝queue＋在製）。

    假設：寫作 1 slot ≈ 1 集入庫；每 host_id 各計一次。
    今日產能上限＝在庫＋剩寫槽（理論上限，非必出貨數）。
    """
    fleet = _fleet_hosts(snap)
    seen_w: set[str] = set()
    bits: list[str] = []
    write_left = 0
    mbp_left = 0
    mini_left = 0
    any_write_open = False

    def _acc_host(fh: dict[str, Any], *, label: str, w_line: str) -> None:
        nonlocal write_left, mbp_left, mini_left, any_write_open
        hid = str(fh.get("host_id") or label)
        if hid in seen_w:
            return
        seen_w.add(hid)
        fw = _host_flash_write(fh)
        if not (fw or _host_has_write_cron_hint(fh)):
            return
        sw = _merge_host_soft(fh, snap, w_line or "", blob=fw or {})
        left = _write_slots_left(sw)
        write_left += left
        fam = str(fw.get("family") or "").lower()
        if fam == "mini" or w_line == "Mini寫作":
            mini_left += left
        else:
            mbp_left += left
        if str(sw.get("state") or "") == "開":
            any_write_open = True
        if left:
            bits.append(f"{label}寫槽剩{left}")

    if fleet:
        for fh in fleet:
            if not isinstance(fh, dict):
                continue
            w_line = _host_write_switch_line(fh) or ""
            _acc_host(fh, label=_host_display_label(fh), w_line=w_line)
    else:
        _acc_host(
            {"flash_write": {"family": "mbp"}},
            label="本機",
            w_line="本機寫作",
        )
        _acc_host(
            {"flash_write": {"family": "mini"}},
            label="Mini",
            w_line="Mini寫作",
        )

    q_n = len(snap.get("queue") or [])
    active_n = int(snap.get("active_total") or 0)
    in_pipe = q_n + active_n
    est_upload = in_pipe + write_left
    if not bits and any_write_open:
        bits.append("寫槽今日已盡")
    elif not bits:
        bits.append("寫作線停")
    detail = "／".join(bits) if bits else "—"
    one = (
        f"預估｜全廠寫槽剩{write_left}"
        f"（{detail}）｜在庫{in_pipe}｜今日產能上限≈{est_upload}"
    )
    return {
        "mbp_write_left": mbp_left,
        "mini_write_left": mini_left,
        "write_slots_left": write_left,
        "in_pipe": in_pipe,
        "queue_n": q_n,
        "active_n": active_n,
        "est_new_intake": write_left,
        "est_upload_today": est_upload,
        "est_capacity_ceiling": est_upload,
        "one_liner": one,
        "assumption": (
            "上限｜在庫＝待出庫+非終態；"
            "1寫作slot≈1集新入庫；產能上限＝在庫+剩寫槽"
        ),
    }


def _fleet_hosts(snap: dict[str, Any]) -> list[dict[str, Any]]:
    hc = snap.get("host_crons") if isinstance(snap.get("host_crons"), dict) else {}
    return [h for h in (hc.get("hosts") or []) if isinstance(h, dict)]


def _host_short_hostname(host: dict[str, Any]) -> str:
    raw = str(host.get("hostname") or "").strip()
    if raw:
        return raw.split(".")[0]
    lab = str(host.get("host") or "").strip()
    if not lab:
        return "?"
    if "(" in lab:
        return lab.split(" (")[0].strip() or "?"
    return lab.split(".")[0]


def _host_jobs_conf_rel(host: dict[str, Any]) -> str:
    hid = str(host.get("host_id") or "").strip()
    if hid:
        per = OUT / "ops" / "host" / hid / "HOST_JOBS.conf"
        if per.is_file():
            return f"ops/host/{hid}/HOST_JOBS.conf"
    if (OUT / "ops" / "cron" / "HOST_JOBS.conf").is_file():
        return "ops/cron/HOST_JOBS.conf"
    return FLASH_WRITE_SCHEDULE_CONF


def _host_display_label(host: dict[str, Any]) -> str:
    """機子框標題＝hostname 短名（禁 暱稱｜hostname 併貼）。"""
    hn = _host_short_hostname(host)
    if hn and hn != "?":
        return hn
    nick = str(host.get("nickname") or host.get("display_name") or "").strip()
    return nick or "?"


def _host_nickname_short(host: dict[str, Any]) -> str:
    return _host_display_label(host)


def _fleet_cron_status_line(snap: dict[str, Any]) -> str | None:
    fleet = _fleet_hosts(snap)
    if not fleet:
        return None
    parts: list[str] = []
    for fh in fleet:
        if not isinstance(fh, dict):
            continue
        label = _host_display_label(fh)
        parts.append(
            f"{label} 寫{_host_write_state_short(fh, snap)} "
            f"出{_host_pub_state_short(fh, snap)}"
        )
    return "｜".join(parts) if parts else None


_FLASH_WRITE_LINE = {"mini": "Mini寫作", "mbp": "本機寫作"}
_FLASH_PUB_LINE = {"mini": "Mini出版", "mbp": "本機出版"}


def _host_flash_dict(host: dict[str, Any], key: str) -> dict[str, Any]:
    raw = host.get(key)
    return raw if isinstance(raw, dict) else {}


def _infer_host_slot_family(host: dict[str, Any]) -> str | None:
    """庫內無 flash 族時：slot／WORLDLENS_HOST／hostname 推斷（禁預設 profile）。"""
    slot = str(host.get("slot") or "").upper()
    wh = str(host.get("worldlens_host") or "").upper()
    if slot == "B" or wh.startswith("MINI"):
        return "mini"
    if slot == "A" or wh == "MBP":
        return "mbp"
    hn = _host_short_hostname(host).lower()
    if hn.startswith("itrace") or "mini" in hn or hn == "llm":
        return "mini"
    return None


def _host_has_write_cron_hint(host: dict[str, Any]) -> bool:
    kinds = host.get("by_kind") if isinstance(host.get("by_kind"), dict) else {}
    if int(kinds.get("Cron製作") or kinds.get("影片寫作") or 0) > 0:
        return True
    src = str(host.get("register_source") or "")
    return (
        "cron_flash_full_auto_on" in src
        or "cron_flash_write_on" in src
        or "cron_flash_produce_on" in src
    )


def _disk_flash_soft_pair(hid: str, on_name: str, off_name: str) -> dict[str, str] | None:
    """各機軟旗（Dropbox）優先於 host-detail 快照。"""
    hdir = OUT / "ops" / "host" / hid
    on_rel = f"ops/host/{hid}/{on_name}"
    off_rel = f"ops/host/{hid}/{off_name}"
    if (hdir / off_name).is_file():
        return {"state": "停", "basis": off_rel}
    if (hdir / on_name).is_file():
        return {"state": "開", "basis": on_rel}
    return None


def _apply_disk_flash_soft(host: dict[str, Any], blob: dict[str, Any], pair: str) -> dict[str, Any]:
    hid = str(host.get("host_id") or "").strip()
    if not hid:
        return blob
    on_f, off_f = pair.split(",")
    hit = _disk_flash_soft_pair(hid, on_f, off_f)
    if hit:
        return {**blob, **hit}
    return blob


def _host_flash_write(host: dict[str, Any]) -> dict[str, Any]:
    fw = _host_flash_dict(host, "flash_write")
    if fw:
        fw = _apply_disk_flash_soft(host, fw, "write.on,write.off")
        return fw
    if not _host_has_write_cron_hint(host):
        hit = _disk_flash_soft_pair(str(host.get("host_id") or "").strip(), "write.on", "write.off")
        if hit:
            fam = _infer_host_slot_family(host) or "mini"
            return {"family": fam, **hit}
        return {}
    fam = _infer_host_slot_family(host)
    if fam:
        base = {"family": fam, "state": None, "inferred": True}
        return _apply_disk_flash_soft(host, base, "write.on,write.off")
    return {}


def _host_flash_publish(host: dict[str, Any]) -> dict[str, Any]:
    fp = _host_flash_dict(host, "flash_publish")
    if fp:
        return _apply_disk_flash_soft(host, fp, "publish.on,publish.off")
    hid = str(host.get("host_id") or "").strip()
    if hid:
        hit = _disk_flash_soft_pair(hid, "publish.on", "publish.off")
        if hit:
            fam = _infer_host_slot_family(host) or "mini"
            return {"family": fam, **hit}
    kinds = host.get("by_kind") if isinstance(host.get("by_kind"), dict) else {}
    legacy = int(kinds.get("出版殘留") or kinds.get("Cron發佈殘留") or 0)
    if legacy <= 0:
        return {}
    fam = _infer_host_slot_family(host)
    if fam:
        base = {"family": fam, "state": None, "inferred": True}
        return _apply_disk_flash_soft(host, base, "publish.on,publish.off")
    return {}


def _host_write_switch_line(host: dict[str, Any]) -> str | None:
    fam = str(_host_flash_write(host).get("family") or "").lower()
    return _FLASH_WRITE_LINE.get(fam)


def _host_pub_switch_line(host: dict[str, Any]) -> str | None:
    fp = _host_flash_publish(host)
    fam = str(fp.get("family") or "").lower()
    inf = _infer_host_slot_family(host)
    if inf and fam != inf:
        fam = inf
    elif not fam:
        fam = inf or ""
    return _FLASH_PUB_LINE.get(fam) if fam else None


def _host_publish_off_on_disk(host: dict[str, Any]) -> bool:
    if _publish_off_merged_full_auto(host):
        return False
    hid = str(host.get("host_id") or "").strip()
    if hid and (OUT / "ops" / "host" / hid / "publish.off").is_file():
        return True
    fam = _infer_host_slot_family(host) or str(
        (_host_flash_dict(host, "flash_publish") or {}).get("family") or ""
    ).lower()
    if fam == "mini" and (OUT / "ops" / "launchd" / "MINI_QUEUE.off").is_file():
        return True
    if fam == "mbp" and (OUT / "ops" / "cron" / "MBP_QUEUE.off").is_file():
        return True
    return False


def _host_is_queue_runner(host: dict[str, Any]) -> bool:
    fp = _host_flash_publish(host)
    marker = str(fp.get("marker") or "")
    fam = str(fp.get("family") or "").lower()
    return marker == "worldlens_queue_once" or fam == "mini"


def _merge_host_soft(
    host: dict[str, Any], snap: dict[str, Any], line: str | None, *, blob: dict[str, Any]
) -> dict[str, Any]:
    """各機正本＝host-detail flash_*；禁再混全域 MBP/MINI 軟停旗當唯一真相。"""
    st = str(blob.get("state") or "停")
    base: dict[str, Any] = {
        "state": st,
        "effective": st,
        "basis": str(blob.get("basis") or ""),
        "slots": [],
        "slots_left_n": 0,
    }
    write_track = (
        line in _FLASH_WRITE_LINE.values()
        if line
        else bool(
            blob.get("marker") or _host_has_write_cron_hint(host) or _host_write_on_rel(host)
        )
    )
    if write_track and st == "開":
        base = _overlay_host_writing_slots(host, base, line or "")
    elif line and line in _FLASH_PUB_LINE.values():
        # 出版：沿用全域 soft 旗當 fallback（各機仍以 blob／publish.off 為主）
        gl = _switch_by_line(snap, line)
        base = {**gl, **base, "state": st, "effective": st}
    return base


def _host_write_state_short(host: dict[str, Any], snap: dict[str, Any]) -> str:
    line = _host_write_switch_line(host)
    fw = _host_flash_write(host)
    sw = _merge_host_soft(host, snap, line, blob=fw)
    st = str(sw.get("state") or "停")
    bk = host.get("by_kind") or {}
    if not line and int(bk.get("Cron製作") or bk.get("影片寫作") or 0) > 0:
        return "開" if st == "開" else "停"
    if not line:
        return "—"
    return st


def _host_pub_state_short(host: dict[str, Any], snap: dict[str, Any]) -> str:
    kinds = host.get("by_kind") if isinstance(host.get("by_kind"), dict) else {}
    if (
        _publish_off_merged_full_auto(host)
        and int(kinds.get("Cron製作") or 0) > 0
    ):
        return _host_write_state_short(host, snap)
    if _host_publish_off_on_disk(host):
        return "停"
    line = _host_pub_switch_line(host)
    fp = _host_flash_publish(host)
    if isinstance(fp, dict) and fp.get("state") == "停":
        return "停"
    sw = _merge_host_soft(host, snap, line, blob=fp)
    if not line and not fp:
        kinds = host.get("by_kind") if isinstance(host.get("by_kind"), dict) else {}
        if int(kinds.get("出版殘留") or kinds.get("Cron發佈殘留") or 0) <= 0:
            return "—"
        return "停"
    return str(sw.get("state") or "停")


def render_machine_board_html(
    snap: dict[str, Any],
    *,
    gen: str = "",
    online_bit: str = "",
    embedded: bool = False,
) -> str:
    """生產機器狀態（手機精簡｜寫作窗外＝停產｜含預估產出）。"""
    mp = snap.get("mini_publish") if isinstance(snap.get("mini_publish"), dict) else {}
    stale = bool(mp.get("stale") or mp.get("warn"))
    age = mp.get("age_min")
    age_bit = f"{age}m" if age is not None else "—"
    warn = html.escape(str(mp.get("warn") or "").strip())
    q = snap.get("queue") or []
    q_n = len(q)
    active_n = int(snap.get("active_total") or 0)
    head = ""
    if q:
        head = html.escape(str(q[0].get("run") or "")[:28])
    ship_days = snap.get("ship_days") if isinstance(snap.get("ship_days"), dict) else {}
    day_packs = _ship_days_list(ship_days)
    n_today = int((day_packs[0].get("n") if day_packs else 0) or snap.get("uploaded_24h_n") or 0)
    gen_esc = html.escape(gen) if gen else html.escape(
        _fmt_ts_clear(str(snap.get("report_generated_at") or ""))
    )
    gen_short = gen_esc.split("（UTC")[0].strip() if gen_esc else "—"
    fc = snap.get("forecast") if isinstance(snap.get("forecast"), dict) else build_production_forecast(snap)
    write_left = int(fc.get("write_slots_left") or 0)
    est_up = int(fc.get("est_upload_today") or 0)
    fc_host = _forecast_host_detail(fc)

    fleet_hosts = _fleet_hosts(snap)
    has_mini = any(
        _host_is_queue_runner(h) for h in fleet_hosts if isinstance(h, dict)
    )
    pulse = f'心跳{html.escape(age_bit)}' + (" ⚠" if stale else "")
    warn_bit = f'｜⚠{warn}' if warn else ""
    pulse_block = ""
    if has_mini:
        pulse_block = (
            f'<div class="pulse{" bad" if stale else ""}">{pulse}{warn_bit}</div>'
        )
    q_cls = " hit" if q_n else ""

    def _kpi_td(
        lab: str, val: Any, *, cls: str = "", sub: str = "", width: str = "25%"
    ) -> str:
        sub_html = f'<div class="ks">{html.escape(sub)}</div>' if sub else ""
        return (
            f'<td class="k{cls}" width="{width}">'
            f'<div class="kl">{html.escape(lab)}</div>'
            f"<b>{html.escape(str(val))}</b>{sub_html}</td>"
        )

    wip_alert = _wip_pipeline_alert_html(snap)
    cap_sub = f"上限≈{est_up}" if est_up else "停產／無槽"
    fc_bits: list[str] = []
    fc_one = str(fc.get("one_liner") or "").strip()
    if fc_one:
        fc_bits.append(html.escape(fc_one))
    if fc_host:
        fc_bits.append(html.escape(fc_host))
    fc_host_html = (
        f'<p class="meta fc-inline">{"｜".join(fc_bits)}</p>' if fc_bits else ""
    )
    pulse_top = ""
    if has_mini and (stale or warn):
        pulse_top = f' <span class="kpi-pulse bad">{pulse}{warn_bit}</span>'
    pulse_meta = ""
    if has_mini and not stale and not warn:
        pulse_meta = f"｜{pulse}"
    kpi_cls = "kpi kpi-flat" if embedded else "kpi"
    kpi_tbl = (
        f'<table class="{kpi_cls}" role="presentation" width="100%" cellspacing="4" cellpadding="0">'
        "<tr>"
        f'{_kpi_td("今日出貨", n_today, sub=_ship_today_kpi_sub(n_today))}'
        f'{_kpi_td("待出庫", q_n, cls=q_cls, sub="queue[]")}'
        f'{_kpi_td("非終態", active_n, sub=_wip_kpi_sub(snap))}'
        f'{_kpi_td("寫槽剩", write_left, sub=cap_sub)}'
        "</tr></table>"
    )
    pulse_tail = pulse_block if has_mini and not stale and not warn else ""
    if embedded:
        kpi_line = (
            f"今日出貨<b>{n_today}</b>"
            f"｜待出庫<b class=\"{'hit' if q_n else ''}\">{q_n}</b>"
            f"｜在製<b>{active_n}</b>"
            f"｜寫槽剩<b>{write_left}</b>"
            f"<span class=\"meta\">（{html.escape(cap_sub)}）</span>"
        )
        fc_line = (
            f'<p class="meta fc-inline">{html.escape(fc_one)}</p>' if fc_one else ""
        )
        return (
            f'<div class="factory-health-compact" aria-label="工廠健康度">'
            f'<div class="factory-h-line"><b>工廠健康度</b>'
            f'<span class="meta">{gen_short}{pulse_top}{pulse_meta}</span></div>'
            f'<p class="factory-kpi-line">{kpi_line}</p>'
            f"{fc_line}"
            f"{wip_alert}"
            f"</div>"
        ).strip()
    inner = f"""
<div class="top section-top">
  <h2 class="section-h">工廠健康度</h2>
  <span class="meta">{gen_short}{pulse_top}</span>
</div>
{kpi_tbl}
{fc_host_html}
{wip_alert}
{pulse_tail}
"""
    return f'<section class="machines" aria-label="工廠健康度">{inner}</section>'


def render_fuel_html(fuel: dict[str, Any]) -> str:
    """PjM｜燃料／費用（沒錢停運）。"""
    level = str(fuel.get("level") or "unk")
    level_lab = {"ok": "燃料OK", "warn": "燃料告警", "stop": "燃料停運"}.get(level, "燃料？")
    ai = fuel.get("factory_ai") if isinstance(fuel.get("factory_ai"), dict) else {}
    cur = fuel.get("cursor") if isinstance(fuel.get("cursor"), dict) else {}
    oa = fuel.get("openart") if isinstance(fuel.get("openart"), dict) else {}
    yt = fuel.get("youtube") if isinstance(fuel.get("youtube"), dict) else {}
    slots = cur.get("slots") if isinstance(cur.get("slots"), dict) else {}

    slot_bits: list[str] = []
    for name in ("jobs", "waan"):
        info = slots.get(name) if isinstance(slots.get(name), dict) else {}
        empty = bool(info.get("weekly_empty"))
        active = name == cur.get("active_slot")
        cls = "fuel-bad" if empty else ("fuel-on" if active else "fuel-idle")
        mark = "現用" if active else ("燒光" if empty else "備")
        slot_bits.append(
            f'<span class="fslot {cls}">{html.escape(name)}·{mark}</span>'
        )
    slots_html = "".join(slot_bits) or '<span class="meta">—</span>'
    ai_lab = html.escape(str(ai.get("label") or "—"))
    ai_in = html.escape(
        str(ai.get("price_in_usd_m") if ai.get("price_in_usd_m") is not None else "—")
    )
    ai_out = html.escape(
        str(ai.get("price_out_usd_m") if ai.get("price_out_usd_m") is not None else "—")
    )
    ai_fast_in = html.escape(
        str(ai.get("fast_price_in_usd_m") if ai.get("fast_price_in_usd_m") is not None else "—")
    )
    ai_fast_out = html.escape(
        str(ai.get("fast_price_out_usd_m") if ai.get("fast_price_out_usd_m") is not None else "—")
    )
    if ai.get("fast_locked_off"):
        lock_html = '<span class="fslot fuel-on">Standard·鎖</span>'
    else:
        lock_html = '<span class="fslot fuel-bad">未鎖Fast</span>'

    blockers = fuel.get("blockers") or []
    warns = fuel.get("warns") or []
    alert_bits: list[str] = []
    for b in blockers[:3]:
        alert_bits.append(f'<div class="falert bad">⛔ {html.escape(str(b))}</div>')
    for w in warns[:3]:
        alert_bits.append(f'<div class="falert warn">⚠ {html.escape(str(w))}</div>')
    alerts_html = "".join(alert_bits)

    cr = oa.get("credits")
    cr_s = html.escape(str(cr) if cr is not None else "—")
    left = oa.get("portraits_left_est")
    left_s = html.escape(str(left) if left is not None else "—")
    api_slot = html.escape(str(cur.get("active_slot") or "—"))
    prem = html.escape(str(cur.get("plan_premium_usd_mo") if cur.get("plan_premium_usd_mo") is not None else "—"))
    oa_plan = html.escape(str(oa.get("plan") or "—"))
    oa_mo = html.escape(str(oa.get("plan_usd_mo") if oa.get("plan_usd_mo") is not None else "—"))
    cr_per = html.escape(str(oa.get("credits_per_portrait") or 30))
    as_of = html.escape(str(fuel.get("as_of") or "—"))
    one = html.escape(str(fuel.get("one_liner") or ""))
    yt_cash = html.escape(str(yt.get("cash_usd", 0)))

    return f"""
<section class="fuel fuel-{html.escape(level)}" aria-label="燃料費用">
<div class="top"><b>燃料／費用</b><span class="meta">{as_of}</span></div>
<div class="fuel-banner {html.escape(level)}">{one}</div>
<div class="fuel-grid">
  <div class="fcard">
    <div class="fk">寫作 AI</div>
    <div class="fv"><b>{ai_lab}</b></div>
    <div class="fslots">{lock_html}</div>
    <div class="fs">≈US${ai_in}/M in｜≈US${ai_out}/M out（Fast≈${ai_fast_in}/${ai_fast_out}）</div>
    <div class="fs">SDK 週池帳 <b>{api_slot}</b>｜Premium≈US${prem}/mo</div>
    <div class="fslots">{slots_html}</div>
  </div>
  <div class="fcard">
    <div class="fk">OpenArt</div>
    <div class="fv"><b>{cr_s}</b> cr</div>
    <div class="fs">≈{left_s} 張新人頭｜{oa_plan} US${oa_mo}/mo</div>
    <div class="fs">{cr_per}cr／張｜庫重用＝$0</div>
  </div>
  <div class="fcard">
    <div class="fk">YouTube／免費棧</div>
    <div class="fv">現金 <b>US${yt_cash}</b></div>
    <div class="fs">上載吃日桶 quota｜桶盡＝停</div>
    <div class="fs">TTS／ffmpeg／SMTP／TG≈$0</div>
  </div>
</div>
{alerts_html}
</section>
"""


def _ship_upload_dt(r: dict[str, Any]) -> datetime | None:
    """出貨戳＝public_at＞upload_at → aware UTC/local 可轉。"""
    return _parse_dt(_row_ship_at(r))


def _slot_to_halfhour_index(slot: str) -> int | None:
    """C01 槽 → 0–47（半小時）；例 14:30→29。"""
    try:
        hh_s, mm_s = slot.strip().split(":", 1)
        hh, mm = int(hh_s), int(mm_s)
    except (ValueError, AttributeError):
        return None
    if not (0 <= hh < 24 and 0 <= mm < 60):
        return None
    half = 1 if mm >= 30 else 0
    return hh * 2 + half


def _halfhour_label(idx: int) -> str:
    hh, half = divmod(int(idx), 2)
    return f"{hh:02d}:{'30' if half else '00'}"


def _expected_c01_slots_by_halfhour(
    snap: dict[str, Any], day_d: date
) -> dict[int, list[str]]:
    """全廠 C01 定時槽 → 半小時格內完整 slot 列表（含 extra_slots 同格多筆）。"""
    by_idx: dict[int, list[str]] = {}
    fleet = _fleet_hosts(snap)

    def _add(slot: str) -> None:
        s = str(slot).strip()
        idx = _slot_to_halfhour_index(s)
        if idx is not None:
            by_idx.setdefault(idx, []).append(s)

    if not fleet:
        conf = snap.get("write_schedule") if isinstance(snap.get("write_schedule"), dict) else {}
        for s in list(conf.get("slots") or []):
            _add(str(s))
    else:
        for fh in fleet:
            if not isinstance(fh, dict):
                continue
            w_line = _host_write_switch_line(fh) or ""
            fw = _host_flash_write(fh)
            if not (fw or _host_has_write_cron_hint(fh)):
                continue
            sw = _merge_host_soft(fh, snap, w_line, blob=fw or {})
            if str(sw.get("state") or "") != "開":
                continue
            slots = list(sw.get("slots") or [])
            if not slots:
                sw_def = next((s for s in SWITCHES if s.get("line") == w_line), {})
                slots, _ = _resolve_writing_slots_for_host(fh, sw_def)
            for s in slots:
                _add(str(s))
    for lst in by_idx.values():
        lst.sort()
    _ = day_d
    return by_idx


def _expected_c01_halfhours(snap: dict[str, Any], day_d: date) -> list[int]:
    """全廠 C01 定時槽 → 48 半小時格預計出貨數（每槽≈1）。"""
    by_idx = _expected_c01_slots_by_halfhour(snap, day_d)
    return [len(by_idx.get(i, [])) for i in range(48)]


# 出貨時間條／C01 定時槽｜4 行 × 6h（每行 12 個半小時格）
_HALF_DAY_ROW_SEG = (
    ("00:00–05:30", ""),
    ("06:00–11:30", "台北"),
    ("12:00–17:30", "台北"),
    ("18:00–23:30", ""),
)
# 槽少＝簡表（chip）；禁占滿屏 48 格
_SLOT_SCHED_COMPACT_MAX = 8
# 出貨清單單行時間條｜2 小時 1 格 × 12
_SHIP_LINE_BUCKETS = 12


def _twohour_bucket_label(bucket: int) -> str:
    h0 = int(bucket) * 2
    h1 = min(24, h0 + 2)
    return f"{h0:02d}:00–{h1:02d}:00"


def _aggregate_ship_halfhours_to_2h(
    actual: list[int],
    exp: list[int],
    expected_slots: dict[int, list[str]] | None,
) -> tuple[list[int], list[int], dict[int, list[str]]]:
    """48 半小時格 → 12 個 2h 桶（出貨貨＋預計槽）。"""
    a12 = [0] * _SHIP_LINE_BUCKETS
    e12 = [0] * _SHIP_LINE_BUCKETS
    s12: dict[int, list[str]] = {}
    for idx in range(48):
        b = idx // 4
        if b >= _SHIP_LINE_BUCKETS:
            continue
        a12[b] += int(actual[idx] or 0)
        e12[b] += int(exp[idx] or 0)
        for s in (expected_slots or {}).get(idx) or []:
            raw = str(s).strip()
            if not raw:
                continue
            lst = s12.setdefault(b, [])
            if raw not in lst:
                lst.append(raw)
    return a12, e12, s12


def _ship_hour_bar_html(
    rows: list[dict[str, Any]],
    *,
    day: date | None = None,
    now: datetime | None = None,
    show_title: bool = True,
    bar_h: int = 28,
    tick_fs: int = 11,
    cell_fs: int = 11,
    expected: list[int] | None = None,
    expected_slots: dict[int, list[str]] | None = None,
    layout: str = "quad",
) -> str:
    """半小時 48 格；綠＝預計 C01 槽｜藍＝已出貨。

    layout=quad｜4 行×6h 半小時格；layout=line｜單行 12 格（2h／出貨清單）。
    硬｜table 橫排（禁 grid 當主佈局）。
    """
    line_mode = layout == "line"
    now_local = (now or datetime.now(timezone.utc)).astimezone(LOCAL_TZ)
    day_d = day or now_local.date()
    is_today = day_d == now_local.date()
    h_px = max(18 if line_mode else 24, int(bar_h))
    actual = [0] * 48
    for r in rows:
        dt = _ship_upload_dt(r)
        if not dt:
            continue
        local = dt.astimezone(LOCAL_TZ)
        if local.date() != day_d:
            continue
        idx = local.hour * 2 + (1 if local.minute >= 30 else 0)
        if 0 <= idx < 48:
            actual[idx] += 1
    exp = list(expected or [0] * 48)
    if len(exp) != 48:
        exp = (exp + [0] * 48)[:48]
    row_cells = 12  # 4 行 × 6 小時 × 半小時 1 格
    if line_mode:
        actual_line, exp_line, slots_line = _aggregate_ship_halfhours_to_2h(
            actual, exp, expected_slots
        )
        n_cols = _SHIP_LINE_BUCKETS
        col_w = f"{100 / n_cols:.4f}%"
        tbl_min = "min-width:0"
        now_bucket = now_local.hour // 2 if is_today else -1
    else:
        actual_line = exp_line = slots_line = None  # type: ignore[assignment]
        n_cols = row_cells
        col_w = f"{100 / n_cols:.4f}%"
        tbl_min = "min-width:300px"
        now_bucket = -1

    def _cell(idx: int, *, bucket: int | None = None) -> str:
        if line_mode and bucket is not None:
            a = actual_line[bucket]
            e = exp_line[bucket]
            slot_list = list(slots_line.get(bucket) or [])
            lab = _twohour_bucket_label(bucket)
            idx_for_ring = bucket
        else:
            a = actual[idx]
            e = exp[idx]
            slot_list = list((expected_slots or {}).get(idx) or [])
            lab = _halfhour_label(idx)
            idx_for_ring = idx
        fs = int(cell_fs)
        cell_h = h_px
        if a <= 0 and e <= 0:
            bg, fg, border = "#d5dee8", "#8a95a3", "#fff"
            title = f"{lab}｜無"
            inner = "&nbsp;"
        elif a > 0:
            bg = "#2f6fed" if a == 1 else "#143d8c"
            fg = "#ffffff"
            border = "#0b2d6e" if a > 1 else "#1a4fad"
            title = f"{lab}｜出貨{a}"
            inner = html.escape(str(a) if a < 10 else "9+")
        else:
            bg, fg, border = "#c8e6d0", "#0d5c36", "#5cb88a"
            if slot_list:
                title = f"{lab}｜預計 " + " ".join(slot_list)
                if line_mode:
                    inner = html.escape(slot_list[0] if len(slot_list) == 1 else str(len(slot_list)))
                    fs = max(7, fs - 2)
                else:
                    fs = max(7, fs - (1 if len(slot_list) > 2 else 0))
                    inner = "<br>".join(html.escape(s) for s in slot_list)
                    cell_h = h_px + max(0, (len(slot_list) - 1) * (fs + 3))
            else:
                title = f"{lab}｜預計{e}"
                inner = html.escape(str(e) if e < 10 else "9+")
        if line_mode and bucket is not None:
            now_hi = is_today and bucket == now_bucket
        else:
            now_hi = (
                is_today
                and idx_for_ring == now_local.hour * 2 + (1 if now_local.minute >= 30 else 0)
            )
        ring = "box-shadow:inset 0 0 0 2px #143;" if now_hi else ""
        return (
            f'<td class="ship-cell" title="{html.escape(title)}" '
            f'style="width:{col_w};height:{cell_h}px;background:{bg};color:{fg};'
            f'text-align:center;vertical-align:middle;font-size:{fs}px;font-weight:800;'
            f'line-height:1.08;padding:1px 0;border:1px solid {border};{ring}">'
            f"{inner}</td>"
        )

    def _tick_row(start: int) -> str:
        tds: list[str] = []
        t_fs = max(9, int(tick_fs))
        t_fs_min = max(8, t_fs - 2)
        for j in range(row_cells):
            idx = start + j
            hh = idx // 2
            on_half = idx % 2 == 1
            now_hi = (
                is_today
                and idx == now_local.hour * 2 + (1 if now_local.minute >= 30 else 0)
            )
            now_w = "font-weight:800;color:#143;" if now_hi else ""
            if on_half:
                lab = (
                    f'<span class="tick-half" style="font-size:{t_fs_min}px;'
                    f"color:#6a7580;{now_w}\">{hh:02d}:30</span>"
                )
            else:
                major = hh % 2 == 0
                wt = "font-weight:800;" if major else "font-weight:600;"
                col = "#143" if major else "#3a4654"
                if now_hi:
                    col = "#143"
                lab = (
                    f'<span class="tick-hour" style="font-size:{t_fs}px;'
                    f'color:{col};{wt}{now_w}">{hh:02d}:00</span>'
                )
            tds.append(
                f'<td class="ship-tick-cell" style="width:{col_w};text-align:center;'
                f'line-height:1.15;padding:3px 0 0;white-space:nowrap;overflow:hidden;">'
                f"{lab}</td>"
            )
        return "".join(tds)

    def _tick_row_line() -> str:
        tds: list[str] = []
        t_fs = max(9, int(tick_fs))
        for bucket in range(_SHIP_LINE_BUCKETS):
            hh = bucket * 2
            now_hi = is_today and bucket == now_bucket
            now_w = "font-weight:800;color:#143;" if now_hi else ""
            lab = (
                f'<span class="tick-hour" style="font-size:{t_fs}px;color:#5a6672;{now_w}">'
                f"{hh:02d}</span>"
            )
            tds.append(
                f'<td class="ship-tick-cell" style="width:{col_w};text-align:center;'
                f'line-height:1;padding:1px 0 0;overflow:hidden;">{lab}</td>'
            )
        return "".join(tds)

    def _six_hour_block(start: int, span: str, hint: str) -> str:
        cells = "".join(_cell(i) for i in range(start, start + row_cells))
        hint_bit = f'<span class="meta">{html.escape(hint)}</span>' if hint else ""
        ticks_cls = " ship-ticks-top" if start == 0 else ""
        mb = "margin-bottom:4px" if start >= 36 else ""
        return (
            f'<div class="ship-half-block">'
            f'<div class="ship-row-tag"><b>{html.escape(span)}</b>{hint_bit}</div>'
            f'<table class="ship-bar" role="presentation" width="100%" cellspacing="0" '
            f'cellpadding="0" border="0" style="width:100%;{tbl_min};border-collapse:collapse;'
            f'table-layout:fixed;background:#c5d0dc;border-radius:8px 8px 0 0;">'
            f"<tr>{cells}</tr></table>"
            f'<table class="ship-ticks{ticks_cls}" role="presentation" width="100%" '
            f'cellspacing="0" cellpadding="0" border="0" style="width:100%;{tbl_min};'
            f"border-collapse:collapse;table-layout:fixed;margin-top:1px;{mb}\">"
            f"<tr>{_tick_row(start)}</tr></table></div>"
        )

    if line_mode:
        cells_line = "".join(_cell(0, bucket=b) for b in range(_SHIP_LINE_BUCKETS))
        row_blocks = (
            f'<table class="ship-bar ship-bar-single ship-bar-2h" role="presentation" width="100%" '
            f'cellspacing="0" cellpadding="0" border="0" style="width:100%;{tbl_min};'
            f"border-collapse:collapse;table-layout:fixed;background:#c5d0dc;"
            f'border-radius:6px 6px 0 0;"><tr>{cells_line}</tr></table>'
            f'<table class="ship-ticks ship-ticks-compact ship-ticks-2h" role="presentation" width="100%" '
            f'cellspacing="0" cellpadding="0" border="0" style="width:100%;{tbl_min};'
            f'border-collapse:collapse;table-layout:fixed;margin-top:1px;">'
            f"<tr>{_tick_row_line()}</tr></table>"
        )
    else:
        row_blocks = "".join(
            _six_hour_block(i * row_cells, span, hint)
            for i, (span, hint) in enumerate(_HALF_DAY_ROW_SEG)
        )
    if line_mode:
        lit = sum(1 for i in range(_SHIP_LINE_BUCKETS) if actual_line[i] > 0)
        total = sum(actual_line)
        exp_n = sum(exp_line)
    else:
        lit = sum(1 for i in range(48) if actual[i] > 0)
        total = sum(actual)
        exp_n = sum(exp)
    day_lab = day_d.strftime("%m-%d")
    top = ""
    if show_title:
        top = (
            f'<div class="ship-bar-top"><b>出貨時間條</b>'
            f'<span class="meta">{html.escape(day_lab)}｜'
            f'4×6h｜半小時格｜預計槽{exp_n}｜已出{total}（亮{lit}格）｜'
            f'<span class="ship-leg ship-leg-exp">綠</span>=預計 '
            f'<span class="ship-leg ship-leg-out">藍</span>=實出</span></div>'
        )
    leg = ""
    if not show_title:
        leg = (
            '<div class="ship-bar-leg meta">'
            '<span class="ship-leg ship-leg-exp">綠</span>預計 '
            '<span class="ship-leg ship-leg-out">藍</span>已出'
            f"｜預{exp_n}／出{total}"
            f'{"" if line_mode else "｜灰=無"}</div>'
        )
    wrap_cls = (
        "ship-bar-wrap ship-bar-48 ship-bar-1row ship-bar-12"
        if line_mode
        else "ship-bar-wrap ship-bar-48"
    )
    return f"""
<div class="{wrap_cls}" aria-label="出貨時間條{html.escape(day_lab)}">
{top}{leg}
{row_blocks}
</div>
"""


def _thumb_ship_badge(thumb: str) -> str:
    """出貨表：僅真待修顯「封面待」；禁露 api_set_studio_check 等內部碼。"""
    t = (thumb or "").strip().lower()
    if t in (
        "human_pass",
        "verified",
        "user_done",
        "api_set",
        "api_set_studio_check",
        "api_set_cdn_fail",
    ):
        return ""
    if t.startswith("api_set"):
        return ""
    if t in ("pending_cover", "pending_after_auto_cdn", "pending") or "fail" in t:
        return ' <span class="thumb-warn">封面待</span>'
    return ""


def _ship_list_rows_html(rows: list[dict[str, Any]], *, empty_lab: str) -> str:
    listed = sorted(rows, key=_row_ship_at, reverse=True)
    lines: list[str] = []
    for r in listed:
        title = _row_display_title(r)
        up = _fmt_ts_local_short(_row_ship_at(r))
        up_s = up.replace(" +0800", "")
        if " " in up_s and up_s.count("-") >= 2:
            parts = up_s.split(" ")
            date_bit = parts[-2] if len(parts) >= 2 else up_s
            time_bit = parts[-1] if len(parts) >= 2 else ""
            if date_bit.count("-") >= 2:
                md = "-".join(date_bit.split("-")[-2:])
            else:
                md = date_bit
            up_s = f"{md} {time_bit}".strip()
        studio_raw = str(r.get("studio") or "").strip()
        title_h = html.escape(title)
        if studio_raw.startswith("http"):
            title_h = (
                f'<a href="{html.escape(studio_raw)}" target="_blank" rel="noopener">'
                f"{title_h}</a>"
            )
        priv = str(r.get("privacy") or "").strip().lower()
        priv_bit = (
            "" if (not priv or priv == "public") else f' <span class="mute">{html.escape(priv)}</span>'
        )
        ship_raw = _row_ship_at(r)
        host_lab = html.escape(str(r.get("upload_host") or _upload_host_for_row(r)))
        thumb_bit = _thumb_ship_badge(str(r.get("thumb") or ""))
        lines.append(
            f'<tr data-title="{html.escape(title, quote=True)}" '
            f'data-ship="{html.escape(ship_raw, quote=True)}">'
            f'<td class="t">{title_h}{priv_bit}{thumb_bit}</td>'
            f'<td class="h">{host_lab}</td>'
            f'<td class="u">{html.escape(up_s)}</td>'
            f"</tr>"
        )
    return (
        "".join(lines)
        or f'<tr><td colspan="3" class="meta">{html.escape(empty_lab)}</td></tr>'
    )


def _slot_chip_class(
    slot: str, all_slots: list[str], *, now: datetime | None = None
) -> str:
    """past｜next｜future。"""
    now = now or datetime.now(LOCAL_TZ)
    _past, left = _slot_remain_today(all_slots, now=now)
    if slot in _past and slot not in left:
        return "past"
    if left and slot == left[0]:
        return "next"
    return "future"


def _slots_by_halfhour(slots: list[str]) -> dict[int, list[str]]:
    out: dict[int, list[str]] = {}
    for raw in slots:
        s = str(raw).strip()
        idx = _slot_to_halfhour_index(s)
        if idx is not None:
            out.setdefault(idx, []).append(s)
    for lst in out.values():
        lst.sort()
    return out


def _lane_class_for_slots(slots_in: list[str], all_slots: list[str], *, now: datetime) -> str:
    states = [_slot_chip_class(s, all_slots, now=now) for s in slots_in]
    if any(st == "next" for st in states):
        return "next"
    if states and all(st == "past" for st in states):
        return "past"
    return "future"


def _slot_chips_html(slots: list[str], *, now: datetime | None = None) -> str:
    """C01 槽少｜水平 chip（已過／待跑／下一）。"""
    now_local = (now or datetime.now(LOCAL_TZ)).astimezone(LOCAL_TZ)
    uniq = sorted(
        {str(s).strip() for s in slots if str(s).strip()},
        key=lambda s: _slot_to_halfhour_index(s) if _slot_to_halfhour_index(s) is not None else 999,
    )
    chips: list[str] = []
    for s in uniq:
        st = _slot_chip_class(s, slots, now=now_local)
        chips.append(
            f'<span class="slot-chip {st}" title="{html.escape(s)}">{html.escape(s)}</span>'
        )
    if not chips:
        return '<div class="slot-empty meta">無槽</div>'
    return (
        '<div class="slot-chips-2row" aria-label="Cron製作槽（簡表）">'
        f'<div class="slot-chips">{"".join(chips)}</div></div>'
    )


def _slot_bar_html_48(slots: list[str], *, now: datetime | None = None) -> str:
    """C01 生產槽｜4×6h 半小時 48 格；與出貨時間條同版型。"""
    now_local = (now or datetime.now(LOCAL_TZ)).astimezone(LOCAL_TZ)
    is_today = now_local.date() == datetime.now(LOCAL_TZ).date()
    by_idx = _slots_by_halfhour(slots)
    row_cells = 12
    col_w = f"{100 / row_cells:.4f}%"
    h_px = 38
    cell_fs = 10
    tick_fs = 11
    tbl_min = "min-width:300px"

    def _cell(idx: int) -> str:
        slot_list = list(by_idx.get(idx) or [])
        lab = _halfhour_label(idx)
        now_hi = (
            is_today
            and idx == now_local.hour * 2 + (1 if now_local.minute >= 30 else 0)
        )
        ring = "box-shadow:inset 0 0 0 2px #143;" if now_hi else ""
        if not slot_list:
            return (
                f'<td class="ship-cell slot-cell-empty" title="{html.escape(lab)}｜無槽" '
                f'style="width:{col_w};height:{h_px}px;background:#d5dee8;color:#8a95a3;'
                f'text-align:center;vertical-align:middle;font-size:{cell_fs}px;padding:0;'
                f'border:1px solid #fff;{ring}">&nbsp;</td>'
            )
        st = _lane_class_for_slots(slot_list, slots, now=now_local)
        fs = max(7, cell_fs - (1 if len(slot_list) > 2 else 0))
        cell_h = h_px + max(0, (len(slot_list) - 1) * (fs + 3))
        if st == "next":
            bg, fg, border = "#2f6fed", "#ffffff", "#1a4fad"
        elif st == "past":
            bg, fg, border = "#eef1f4", "#8a95a3", "#d5dee8"
        else:
            bg, fg, border = "#c8e6d0", "#0d5c36", "#5cb88a"
        inner = "<br>".join(html.escape(s) for s in slot_list)
        title = f"{lab}｜" + " ".join(slot_list)
        return (
            f'<td class="ship-cell slot-cell-{st}" title="{html.escape(title)}" '
            f'style="width:{col_w};height:{cell_h}px;background:{bg};color:{fg};'
            f'text-align:center;vertical-align:middle;font-size:{fs}px;font-weight:800;'
            f'line-height:1.08;padding:1px 0;border:1px solid {border};{ring}">{inner}</td>'
        )

    def _tick_row(start: int) -> str:
        tds: list[str] = []
        t_fs = max(9, int(tick_fs))
        t_fs_min = max(8, t_fs - 2)
        for j in range(row_cells):
            idx = start + j
            hh = idx // 2
            on_half = idx % 2 == 1
            now_hi = (
                is_today
                and idx == now_local.hour * 2 + (1 if now_local.minute >= 30 else 0)
            )
            now_w = "font-weight:800;color:#143;" if now_hi else ""
            if on_half:
                lab = (
                    f'<span class="tick-half" style="font-size:{t_fs_min}px;'
                    f"color:#6a7580;{now_w}\">{hh:02d}:30</span>"
                )
            else:
                major = hh % 2 == 0
                wt = "font-weight:800;" if major else "font-weight:600;"
                col = "#143" if major else "#3a4654"
                if now_hi:
                    col = "#143"
                lab = (
                    f'<span class="tick-hour" style="font-size:{t_fs}px;'
                    f'color:{col};{wt}{now_w}">{hh:02d}:00</span>'
                )
            tds.append(
                f'<td class="ship-tick-cell" style="width:{col_w};text-align:center;'
                f'line-height:1.15;padding:3px 0 0;white-space:nowrap;overflow:hidden;">'
                f"{lab}</td>"
            )
        return "".join(tds)

    def _six_hour_block(start: int, span: str, hint: str) -> str:
        cells = "".join(_cell(i) for i in range(start, start + row_cells))
        hint_bit = f'<span class="meta">{html.escape(hint)}</span>' if hint else ""
        ticks_cls = " ship-ticks-top" if start == 0 else ""
        mb = "margin-bottom:4px" if start >= 36 else ""
        return (
            f'<div class="ship-half-block">'
            f'<div class="ship-row-tag"><b>{html.escape(span)}</b>{hint_bit}</div>'
            f'<table class="ship-bar" role="presentation" width="100%" cellspacing="0" '
            f'cellpadding="0" border="0" style="width:100%;{tbl_min};border-collapse:collapse;'
            f'table-layout:fixed;background:#c5d0dc;border-radius:8px 8px 0 0;">'
            f"<tr>{cells}</tr></table>"
            f'<table class="ship-ticks{ticks_cls}" role="presentation" width="100%" '
            f'cellspacing="0" cellpadding="0" border="0" style="width:100%;{tbl_min};'
            f"border-collapse:collapse;table-layout:fixed;margin-top:1px;{mb}\">"
            f"<tr>{_tick_row(start)}</tr></table></div>"
        )

    blocks = "".join(
        _six_hour_block(i * row_cells, span, hint)
        for i, (span, hint) in enumerate(_HALF_DAY_ROW_SEG)
    )
    return (
        f'<div class="ship-bar-wrap slot-bar-48 ship-bar-48" aria-label="C01寫作槽">'
        f"{blocks}</div>"
    )


def render_factory_panel_html(
    snap: dict[str, Any], *, gen: str = "", online_bit: str = ""
) -> str:
    """工廠健康度＋各機定時｜單區少框。"""
    kpi = render_machine_board_html(snap, gen=gen, online_bit=online_bit, embedded=True)
    sched = render_production_schedule_html(snap, embedded=True)
    return (
        '<section class="factory-panel" aria-label="工廠健康度與各機定時">'
        f"{kpi}"
        f'<div class="factory-sched-block">{sched}</div>'
        "</section>"
    )


def render_production_schedule_html(
    snap: dict[str, Any], *, embedded: bool = False, lifecycle_embed: bool = False
) -> str:
    """影片寫作：今日具體生產時刻（台北）。"""
    conf = snap.get("write_schedule") if isinstance(snap.get("write_schedule"), dict) else {}
    conf_lab = html.escape(str(conf.get("label") or conf.get("window") or ""))
    conf_path = html.escape(str(conf.get("conf") or FLASH_WRITE_SCHEDULE_CONF))
    now = datetime.now(LOCAL_TZ)

    def _sched_st(sw: dict[str, Any], *, kind: str) -> str:
        state = str(sw.get("state") or "停")
        eff = str(sw.get("effective") or state)
        use = eff if kind in ("寫", "製") else state
        if kind in ("寫", "製") and state == "開" and eff not in ("開", "停"):
            use = eff
        cls = "ok" if state == "開" and eff == "開" else (
            "bad" if state == "停" else "idle"
        )
        if lifecycle_embed and kind in ("寫", "製"):
            label = "Cron製作"
            disp = html.escape(use)
            return (
                f'<span class="sched-st {cls}" title="{html.escape(label)}">'
                f"{html.escape(label)}·{disp}</span>"
            )
        if lifecycle_embed and kind == "發":
            label = "Cron發佈"
            disp = "開" if state == "開" else "停"
            return (
                f'<span class="sched-st {cls}" title="{html.escape(label)}">'
                f"{html.escape(label)}·{html.escape(disp)}</span>"
            )
        return (
            f'<span class="sched-st {cls}">'
            f'{html.escape(kind)}{html.escape(use)}</span>'
        )

    def _publish_block_host(fh: dict[str, Any]) -> str:
        kinds = fh.get("by_kind") if isinstance(fh.get("by_kind"), dict) else {}
        legacy = int(kinds.get("出版殘留") or kinds.get("Cron發佈殘留") or 0)
        if legacy > 0:
            p_line = _host_pub_switch_line(fh)
            fp = _host_flash_publish(fh)
            ps = _merge_host_soft(fh, snap, p_line, blob=fp or {})
            st = _sched_st(ps, kind="殘")
            return (
                f'<div class="host-pub" aria-label="出版殘留 cron">'
                f'<span class="host-pub-lab">出版殘留</span>{st}'
                f'<span class="meta">禁分軌｜請關全自動後卸 queue cron</span></div>'
            )
        return ""

    def _writing_lane_sw(sw: dict[str, Any]) -> str:
        state = str(sw.get("state") or "停")
        slots = list(sw.get("slots") or [])
        eff = str(sw.get("effective") or state)
        meta = html.escape(str(sw.get("schedule_meta") or ""))
        plan_only = False
        if not slots and conf.get("ok") and conf.get("slots"):
            slots = list(conf.get("slots") or [])
            plan_only = True
            meta = html.escape(
                f"{conf.get('conf') or FLASH_WRITE_SCHEDULE_CONF}（計畫）"
            )
        left = list(sw.get("slots_left") or []) if not plan_only else _slot_remain_today(
            slots, now=now
        )[1]
        nxt = html.escape(str(sw.get("next_slot") or (left[0] if left else "—")))
        badges = _sched_st(sw, kind="製")
        if not slots:
            return (
                f'<span class="sched-h-inline">{badges}'
                f'<span class="meta">無槽｜{meta or conf_path}</span></span>'
            )
        left_n = int(sw.get("slots_left_n") or len(left))
        compact = len(slots) <= _SLOT_SCHED_COMPACT_MAX
        head = (
            f'<span class="sched-h-inline">{badges}'
            f'<span class="meta">剩{left_n}｜下{nxt}</span></span>'
        )
        if compact and lifecycle_embed:
            return (
                f'<div class="lc-host-write">'
                f'<div class="lc-host-write-line">{badges}'
                f'<span class="meta">剩{left_n}｜下場{nxt}</span></div>'
                f"{_slot_chips_html(slots, now=now)}"
                f"</div>"
            )
        if compact:
            return f'{head}<span class="host-sched-chips">{_slot_chips_html(slots, now=now)}</span>'
        meta_line = f'<span class="meta sched-meta">{meta}｜4×6h</span>' if meta else ""
        return (
            f'<div class="host-sched-wide">{head}{meta_line}'
            f"{_slot_bar_html_48(slots, now=now)}</div>"
        )

    def _publish_lane_host(fh: dict[str, Any]) -> str:
        hid = str(fh.get("host_id") or "").strip()
        on_disk = bool(
            hid
            and (
                (OUT / "ops" / "host" / hid / "publish.on").is_file()
                or (OUT / "ops" / "host" / hid / "publish.off").is_file()
            )
        )
        legacy = _publish_block_host(fh) if not on_disk else ""
        if legacy:
            return legacy
        fp = _host_flash_publish(fh)
        p_line = _host_pub_switch_line(fh)
        if not p_line and not fp:
            return ""
        sw = _merge_host_soft(fh, snap, p_line, blob=fp or {})
        st = _sched_st(sw, kind="發")
        if lifecycle_embed:
            return f'<span class="lc-pub-wrap">{st}</span>'
        return (
            f'<div class="host-pub" aria-label="Cron發佈">'
            f'<span class="host-pub-lab">Cron發佈</span>{st}</div>'
        )

    def _host_card(fh: dict[str, Any]) -> str:
        label = html.escape(_host_display_label(fh))
        pub = _publish_lane_host(fh)
        w_line = _host_write_switch_line(fh)
        kinds = fh.get("by_kind") if isinstance(fh.get("by_kind"), dict) else {}
        if w_line:
            sw = _merge_host_soft(fh, snap, w_line, blob=_host_flash_write(fh))
            write = _writing_lane_sw(sw)
        elif _host_has_write_cron_hint(fh):
            w_line = _host_write_switch_line(fh)
            if w_line:
                sw = _merge_host_soft(fh, snap, w_line, blob=_host_flash_write(fh))
                write = _writing_lane_sw(sw)
            else:
                write = (
                    '<div class="meta">本機有寫作 cron｜庫待同步｜'
                    "請在本機再跑一次「開 Cron製作」A02</div>"
                )
        else:
            write = '<div class="meta">未開 Cron製作（口令 A02）</div>'
        body = write if write.startswith("<div") else f'<span class="host-sched-detail">{write}</span>'
        if lifecycle_embed:
            pub_bit = f'<span class="lc-host-pub">{pub}</span>' if pub else ""
            return (
                f'<div class="host-sched-row lc-host-row">'
                f'<div class="lc-host-top">'
                f'<b class="host-sched-name">{label}</b>'
                f"{pub_bit}"
                f"</div>"
                f'<div class="lc-host-detail">{body}</div>'
                f"</div>"
            )
        pub_bit = f'<span class="host-pub-inline">{pub}</span>' if pub else ""
        return (
            f'<div class="host-sched-row">'
            f'<b class="host-sched-name">{label}</b>'
            f"{pub_bit}"
            f'<div class="host-sched-main">{body}</div>'
            f"</div>"
        )

    host_cards: list[str] = []
    fleet_rows = _fleet_hosts(snap)
    for fh in fleet_rows:
        if not isinstance(fh, dict):
            continue
        host_cards.append(_host_card(fh))
    empty = (
        '<div class="meta">無登記主機｜各機 '
        "各機先跑對應「開 cron」口令</div>"
        if not host_cards
        else ""
    )
    grid = f'<div class="host-sched-grid">{"".join(host_cards)}{empty}</div>'
    if embedded:
        meta = (
            "製作時槽｜灰＝已過 · 綠＝待跑 · 藍＝下一場"
            if lifecycle_embed
            else f"C01｜灰過｜綠待｜藍下一｜≤{_SLOT_SCHED_COMPACT_MAX}槽簡表"
        )
        sched_hint = (
            '<div class="factory-sched-head">'
            '<span class="factory-sched-title">各機定時</span>'
            f'<span class="meta">{html.escape(meta)}</span>'
            "</div>"
        )
        return sched_hint + grid
    return f"""
<section class="prod-sched" aria-label="各機生產定時">
<div class="top section-top"><h2 class="section-h">各機定時</h2><span class="meta">HOST_CATALOG｜C01</span></div>
{grid}
</section>
"""


def render_host_crons_html(host_crons: dict[str, Any]) -> str:
    """PjM｜定時器 dashboard（大數字＋分類卡｜禁貼 path）。"""
    ps = host_crons.get("pipeline_status_cron") if isinstance(host_crons, dict) else {}
    if not isinstance(ps, dict):
        ps = {}
    soft = str(ps.get("soft") or "—")
    installed = bool(ps.get("installed"))
    ps_host = html.escape(str(ps.get("host") or "當前 OUT"))
    ps_sched = html.escape(str(ps.get("schedule") or "每小時 :15"))
    total = int(host_crons.get("timers_total") or 0) if isinstance(host_crons, dict) else 0
    checked = html.escape(
        _fmt_ts_clear(str(host_crons.get("checked_at") or ""))
        if isinstance(host_crons, dict)
        else "—"
    )
    # 合併各主機 by_kind
    merged: Counter[str] = Counter()
    host_cards: list[str] = []
    for host in (host_crons.get("hosts") if isinstance(host_crons, dict) else []) or []:
        if not isinstance(host, dict):
            continue
        name = html.escape(str(host.get("host") or "?"))
        if not host.get("ok"):
            sub = str(host.get("kinds_line") or "讀取失敗")
            if host.get("stale") and host.get("age_min") is not None:
                sub = f"離線 {host.get('age_min')}m｜{sub}"
            host_cards.append(
                f'<div class="tcard bad"><div class="tl">{name}</div>'
                f'<div class="tv">!</div>'
                f'<div class="ts">{html.escape(sub)}</div></div>'
            )
            continue
        n = int(host.get("timers_n") or 0)
        kinds = host.get("by_kind") if isinstance(host.get("by_kind"), dict) else {}
        for k, v in kinds.items():
            merged[str(k)] += int(v or 0)
        chip_bits = []
        for k, v in kinds.items():
            chip_bits.append(
                f'<span class="tchip">{html.escape(str(k))} {int(v)}</span>'
            )
        chips = "".join(chip_bits) or '<span class="tchip mute">無</span>'
        cls = "ok" if n and host.get("alive", True) else "idle"
        age = host.get("age_min")
        ip = html.escape(str(host.get("ip_primary") or "—"))
        hid = html.escape(str(host.get("host_id") or "")[:8])
        meta = f'<div class="ts mute">{ip}｜{hid}｜{int(age) if age is not None else "—"}m</div>'
        host_cards.append(
            f'<div class="tcard {cls}"><div class="tl">{name}</div>'
            f'<div class="tv">{n}</div>'
            f'<div class="tchips">{chips}</div>{meta}</div>'
        )
    kind_order = ("Cron製作", "出版殘留", "產線管理", "匯報", "其他")
    kind_cards: list[str] = []
    for k in kind_order:
        n = int(merged.get(k) or 0)
        if not n and k == "其他":
            continue
        if not n and k not in ("Cron製作", "出版殘留", "產線管理"):
            continue
        # 主三類即使 0 也顯示，方便一眼
        show_zero = k in ("Cron製作", "出版殘留", "產線管理")
        if n == 0 and not show_zero:
            continue
        cls = "ok" if n else "idle"
        if k == "產線管理":
            cls = "ok" if (n and installed and soft == "開") else (
                "bad" if soft == "開" and not installed else "idle"
            )
        kind_cards.append(
            f'<div class="tcard kind {cls}"><div class="tl">{html.escape(k)}</div>'
            f'<div class="tv">{n}</div></div>'
        )
    for k, n in sorted(merged.items()):
        if k in kind_order:
            continue
        kind_cards.append(
            f'<div class="tcard kind idle"><div class="tl">{html.escape(k)}</div>'
            f'<div class="tv">{int(n)}</div></div>'
        )
    soft_cls = "ok" if soft == "開" and installed else ("bad" if soft == "開" else "idle")
    return f"""
<section class="host-crons" aria-label="後台定時器 dashboard">
<div class="top"><b>後台定時器</b><span class="meta">{checked}</span></div>
<table class="cron-kpi" role="presentation" width="100%" cellspacing="4" cellpadding="0"><tr>
<td class="k" width="34%"><div class="kl">合計定時器</div><b>{total}</b></td>
<td class="k {soft_cls}" width="33%"><div class="kl">產線管理畫面</div><b>{ps_host}</b>
<div class="ks">{ps_sched}</div>
<div class="ks">軟停{html.escape(soft)}｜{"已裝" if installed else "未裝"}</div></td>
<td class="k" width="33%"><div class="kl">機台</div><b>{len(host_cards)}</b>
<div class="ks">HOST_CATALOG 登記</div></td>
</tr></table>
<div class="cron-sec">按機</div>
<div class="tgrid">{"".join(host_cards) or '<div class="mute">無</div>'}</div>
<div class="cron-sec">按用途</div>
<div class="tgrid kinds">{"".join(kind_cards) or '<div class="mute">無</div>'}</div>
</section>
"""


def render_product_health_html(
    ship_days: dict[str, Any],
    *,
    snap: dict[str, Any] | None = None,
    online_report: dict[str, Any] | None = None,
) -> str:
    """PjM 工廠｜近一週出貨：日翻頁＋時間條＋清單（禁看讚留）。"""
    day_packs = _ship_days_list(ship_days)
    default_key = str(
        ship_days.get("default")
        or (day_packs[0].get("date") if day_packs else "")
        or ""
    )
    week_n = sum(int(p.get("n") or 0) for p in day_packs)
    tab_bits: list[str] = []
    pane_bits: list[str] = []
    title_th = (
        '<th scope="col">'
        '<button type="button" class="ph-sort" data-sort="title" data-type="str" '
        'title="依題名排序">題</button></th>'
    )
    host_th = '<th class="h-head" scope="col">上載</th>'
    ship_th = (
        '<th class="u-head" scope="col">'
        '<button type="button" class="ph-sort" data-sort="ship" data-type="str" '
        'title="依出貨時間排序">出貨</button></th>'
    )
    for i, pack in enumerate(day_packs):
        key = str(pack.get("date") or pack.get("key") or f"d{i}")
        lab = str(pack.get("label") or "")
        md = str(pack.get("md") or "")
        n = int(pack.get("n") or 0)
        on = key == default_key or (i == 0 and not default_key)
        day_d = None
        if pack.get("date"):
            try:
                day_d = date.fromisoformat(str(pack.get("date")))
            except ValueError:
                day_d = None
        exp_slots = (
            _expected_c01_slots_by_halfhour(snap, day_d)
            if (snap and day_d)
            else None
        )
        exp = (
            [len(exp_slots.get(i, [])) for i in range(48)]
            if exp_slots is not None
            else (
                _expected_c01_halfhours(snap, day_d)
                if (snap and day_d)
                else None
            )
        )
        bar = _ship_hour_bar_html(
            list(pack.get("rows") or []),
            day=day_d,
            show_title=False,
            bar_h=20,
            tick_fs=9,
            cell_fs=9,
            expected=exp,
            expected_slots=exp_slots,
            layout="line",
        )
        body = _ship_list_rows_html(
            list(pack.get("rows") or []),
            empty_lab=f"{lab or md}無出貨",
        )
        tab_bits.append(
            f'<button type="button" class="day-tab{" on" if on else ""}" '
            f'data-day="{html.escape(key)}" role="tab" '
            f'aria-selected="{"true" if on else "false"}">'
            f"{html.escape(lab)} {html.escape(md)} · {n}</button>"
        )
        pane_bits.append(
            f'<div class="day-pane{" on" if on else ""}" data-day="{html.escape(key)}" '
            f'role="tabpanel"{"" if on else " hidden"}>'
            f"{bar}"
            f'<div class="ph-day-lab">{html.escape(lab)} {html.escape(md)}｜共{n}</div>'
            f'<table class="ph-list" role="table">'
            f"<thead><tr>{title_th}{host_th}{ship_th}</tr></thead>"
            f"<tbody>{body}</tbody></table></div>"
        )
    _ = online_report
    day_pager = f"""
<div class="day-pager" role="tablist" aria-label="出貨日翻頁近一週">
{"".join(tab_bits)}
</div>
{"".join(pane_bits)}
"""
    return f"""
<section class="product-health compact" aria-label="出貨清單近一週">
<div class="top section-top"><h2 class="section-h">出貨清單</h2><span class="meta">近一週｜單行12格｜2h綠=預計｜藍=已出｜週{week_n}</span></div>
<div class="ship-block ship-with-list">
{day_pager}
</div>
</section>
"""


def _status_page_css_public_boost() -> str:
    """戶外手機｜公開精簡版加字級／觸控（不影響對內全量）。"""
    return """
body{padding:14px;font-size:23px;line-height:1.5}
.meta{font-size:19px}
.top{font-size:24px;margin:0 0 10px}
.machines,.product-health{max-width:100%;padding:14px;margin:0 auto 14px;border-radius:14px}
@media (min-width:700px){
  .machines,.product-health,footer{max-width:720px}
}
@media (min-width:1000px){
  .machines,.product-health,footer{max-width:880px}
}
.product-health.compact{padding:12px;margin:0 auto 12px}
.product-health.compact .top{font-size:22px}
.product-health.compact .meta{font-size:18px}
.kpi td.k{padding:5px 3px;border-radius:7px}
.kpi .kl{font-size:12px;margin:0 0 2px}
.kpi b{font-size:22px}
.fc-label{font-size:22px;margin:6px 0 6px}
.forecast{font-size:22px;gap:8px 14px;padding:12px 12px;border-radius:10px}
.forecast b{font-size:28px}
.fc-note{font-size:19px;margin:0 0 10px}
.ship-bar-top{font-size:20px;margin:0 0 8px}
.ship-bar-top b{font-size:22px}
.day-tab{padding:5px 7px;font-size:13px;min-width:3.6rem;border-radius:7px}
.ship-bar td{height:56px!important}
.ship-ticks td{font-size:17px;padding:4px 0 0}
.ph-day-lab{font-size:18px;margin:0 0 6px}
.ph-list{font-size:20px}
.ph-list th{font-size:17px;padding:0 4px 6px}
.ph-list td{padding:8px 4px}
.ph-list .t{font-size:20px;line-height:1.35}
.ph-list .vl{font-size:17px;width:5.4rem}
.ph-list .h{font-size:15px;line-height:1.3;color:#3a4654;white-space:normal;
  overflow-wrap:anywhere;word-break:break-word}
.ph-list .u{font-size:17px;width:8.75rem;padding-right:10px}
.u-head{width:8.75rem;padding-right:10px}
.ph-sort{padding:6px 8px;font-size:17px;min-width:2rem;border-radius:6px}
footer{font-size:18px;max-width:100%;padding:10px 12px}
""".strip()


def _status_page_css() -> str:
    return """
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;text-size-adjust:100%}
html,body{max-width:100%;overflow-x:hidden}
body{margin:0;padding:8px;padding-left:max(8px,env(safe-area-inset-left));
padding-right:max(8px,env(safe-area-inset-right));color:#122;background:#e8edf2;width:100%;
font:17px/1.4 -apple-system,BlinkMacSystemFont,"PingFang TC","Noto Sans TC",sans-serif}
.meta{color:#3a4654;font-size:14px;font-weight:500;overflow-wrap:anywhere;word-break:break-word}
/* 報告總標（口令產線管理）｜工廠健康度等＝區塊 */
.report-head{margin:0 auto 8px;width:100%;max-width:100%;padding:2px 4px 2px}
.report-h1{margin:0 0 2px;font-size:22px;font-weight:800;color:#122;line-height:1.25}
.report-lede{margin:0;font-size:14px}
/* 手機／郵件：標題與戳上下排（禁黏成「標題2026…」）；寬螢幕再橫排 */
.top{display:block;margin:0 0 5px;font-size:18px;line-height:1.28}
.top > b,.top > .section-h{display:block;margin:0;font-size:17px;font-weight:800;line-height:1.25}
.top > .meta{display:block;margin-top:1px;font-size:0.82em}
.machines,.product-health,.fuel,.db-inv,.host-crons{background:#fff;border:1px solid #c5d0dc;border-radius:10px;
padding:8px 10px;margin:0 auto 8px;width:100%;max-width:100%;min-width:0;
box-shadow:0 1px 0 rgba(18,34,51,.04);overflow-x:hidden}
.factory-panel{background:#fff;border:1px solid #c5d0dc;border-radius:8px;padding:8px 10px;
margin:0 auto 8px;width:100%;max-width:100%;box-shadow:0 1px 0 rgba(18,34,51,.04)}
.factory-panel{padding:6px 9px}
.factory-panel .top{margin-bottom:4px}
.factory-health-compact{margin:0 0 2px}
.factory-health-compact .factory-h-line{display:flex;flex-wrap:wrap;align-items:baseline;
gap:4px 8px;margin:0 0 1px;line-height:1.3}
.factory-health-compact .factory-h-line b{font-size:14px;font-weight:800;color:#143}
.factory-health-compact .factory-h-line .meta{font-size:12px}
.factory-kpi-line{margin:0 0 2px;font-size:14px;line-height:1.32;color:#1a2a3a}
.factory-kpi-line b{font-weight:800;color:#143;margin:0 1px}
.factory-kpi-line b.hit{color:#8f1c10}
.factory-kpi-line .meta{font-size:12px;margin-left:2px}
.factory-health-compact .fc-inline{margin:0 0 2px;font-size:12px;line-height:1.3}
.factory-health-compact .wip-inline{margin:0 0 2px;font-size:12px}
.factory-health-compact .pulse{display:inline;font-size:12px;margin:0 0 0 6px}
.factory-sched-block{border-top:1px solid #e8edf2;margin-top:4px;padding-top:3px}
.factory-sched-head{margin:0 0 2px}
.factory-sched-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 8px;margin:0 0 4px}
.factory-sched-title{font-size:15px;font-weight:800;color:#143}
.kpi-flat td.k{background:transparent;border:0;border-right:1px solid #e8edf2;border-radius:0;padding:2px 1px}
.kpi-flat td.k:last-child{border-right:0}
.kpi-flat{border-spacing:0;width:100%}
.fc-inline{margin:2px 0 4px;line-height:1.35}
.wip-inline{margin:2px 0 3px;color:#6e4800;font-weight:600}
.host-sched-grid{display:flex;flex-direction:column;gap:0}
.host-sched-row{display:flex;flex-wrap:wrap;align-items:center;gap:3px 6px;padding:2px 0;
border-bottom:1px solid #eef1f4;line-height:1.3}
.host-sched-row:last-child{border-bottom:0;padding-bottom:0}
.host-sched-name{font-size:14px;font-weight:800;color:#143;flex:0 0 auto;min-width:4.5rem}
.host-sched-main{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;flex:1 1 auto;min-width:0}
.host-sched-detail{font-size:13px;color:#3a4654}
.host-sched-chips{display:inline-flex;flex-wrap:wrap;align-items:center;gap:4px;min-width:0}
.host-sched-row .host-pub{display:inline-flex;flex-wrap:wrap;gap:4px;align-items:center;padding:0;margin:0;
background:transparent;border:0}
.sched-h-inline{display:inline-flex;flex-wrap:wrap;align-items:center;gap:4px 6px}
.host-sched-wide{width:100%;margin-top:2px}
.host-sched-wide .sched-meta{display:block;margin:2px 0}
.pulse{margin:4px 0 0;font-size:14px}
/* 底下燃料／庫／出貨清單＝次要｜縮小 */
.fuel,.db-inv,.product-health.compact{padding:6px 9px;margin:0 auto 6px;border-radius:8px}
.fuel .top,.db-inv .top,.product-health.compact .top{font-size:16px;margin:0 0 3px}
.fuel .meta,.db-inv .meta,.product-health.compact .meta{font-size:13px}
table{max-width:100%}
.db-banner{font-size:15px;font-weight:700;padding:5px 7px;border-radius:6px;margin:0 0 6px}
.db-banner.ok{background:#d9f0e1;color:#145a28}
.db-banner.bad{background:#f5d4cf;color:#8f1c10}
.db-iss{width:100%;border-collapse:collapse;font-size:15px;margin:0 0 6px}
.db-iss td{padding:3px 3px;border-bottom:1px solid #e3e8ee;vertical-align:top}
.db-iss .k{width:5.5rem;color:#8f1c10;font-weight:700;white-space:nowrap}
.db-cards{display:grid;grid-template-columns:1fr 1fr;gap:4px}
.db-card{background:#f3f6f9;border:1px solid #d5dee8;border-radius:6px;padding:5px 6px;min-width:0}
.db-card.miss{border-color:#e2a59a;background:#fcefed}
.db-name{font-size:15px;font-weight:700;color:#143;margin:0 0 1px;line-height:1.2;
overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.db-cur{font-size:15px;color:#1a2a3a;line-height:1.3;font-variant-numeric:tabular-nums;
white-space:normal;word-break:break-word}
.db-empty{font-size:15px;color:#3a4654}
.fuel-banner{font-size:16px;font-weight:700;padding:5px 7px;border-radius:6px;margin:0 0 6px}
.fuel-banner.ok{background:#d9f0e1;color:#145a28}
.fuel-banner.warn{background:#f8e7c2;color:#6e4800}
.fuel-banner.stop{background:#f5d4cf;color:#8f1c10}
.fuel-grid{display:grid;grid-template-columns:1fr 1fr;gap:4px;margin:0 0 4px}
.fuel-grid .fcard:last-child{grid-column:1/-1}
.fcard{background:#f3f6f9;border:1px solid #d5dee8;border-radius:6px;padding:6px 7px;min-width:0}
.fk{font-size:15px;color:#3a4654;font-weight:700;margin:0 0 1px}
.fv{font-size:17px;color:#143}
.fv b{font-size:19px}
.fs{font-size:15px;color:#2a3848;margin-top:1px;line-height:1.35;word-break:break-word}
.fslots{display:flex;flex-wrap:wrap;gap:3px;margin:3px 0}
.fslot{font-size:15px;font-weight:700;border-radius:999px;padding:1px 6px}
.fslot.fuel-on{background:#d9f0e1;color:#145a28}
.fslot.fuel-bad{background:#f5d4cf;color:#8f1c10}
.fslot.fuel-idle{background:#e2e6eb;color:#3a4654}
.falert{font-size:15px;padding:4px 6px;border-radius:5px;margin:0 0 3px;line-height:1.35}
.falert.bad{background:#f5d4cf;color:#8f1c10}
.falert.warn{background:#f8e7c2;color:#6e4800}
.fuel code{font-size:14px;background:#e8edf2;padding:1px 3px;border-radius:3px;word-break:break-all}
.prod-sched{padding:6px 9px 7px;margin:0 0 6px;background:#fff;border:1px solid #d5dee8;border-radius:8px}
.prod-sched .top{font-size:16px;margin:0 0 4px;display:flex;flex-wrap:wrap;gap:4px;align-items:baseline}
.prod-sched .slot-bar-48{margin:4px 0 0;width:100%;max-width:100%}
.prod-sched .slot-bar-48 .ship-row-tag{font-size:12px;font-weight:700;color:#5a6672;margin:6px 0 2px}
.prod-sched .slot-bar-48 .ship-row-tag b{color:#143;font-size:13px}
.host-sched-card{background:#f8fafc;border:1px solid #c5d0dc;border-radius:8px;padding:7px 8px;min-width:0}
.host-sched-h{font-size:15px;font-weight:800;margin:0 0 4px;color:#143}
.host-pub{display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:6px 8px;margin:0 0 8px;
  background:#eef3f8;border:1px solid #d5dee8;border-radius:8px}
.factory-panel .sched-lane{border:0;background:transparent;padding:0;margin:0}
.factory-panel .compact-slots{border:0;background:transparent;padding:0}
.host-pub-lab{font-size:14px;font-weight:700;color:#3a4654}
.host-write-block{margin:0;padding:6px 0 0;border-top:1px solid #d5dee8}
.host-write-h{font-size:15px;font-weight:700;color:#2a3848;margin:0 0 2px}
.host-write-hint{margin:0 0 5px;font-size:12px}
.sched-lane{background:#f3f6f9;border:1px solid #d5dee8;border-radius:8px;padding:8px 7px;min-width:0;width:100%}
.sched-lane.compact-slots{padding:6px 8px}
.sched-lane.compact-slots .sched-h{margin:0 0 3px}
.sched-lane.compact-slots .sched-meta{margin:0 0 4px}
.sched-lane-inner{background:#fff;margin:0}
.sched-h{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:0 0 4px}
.sched-st{font-size:14px;font-weight:800;border-radius:999px;padding:1px 7px}
.sched-st.ok{background:#d9f0e1;color:#145a28}
.sched-st.idle{background:#e8edf2;color:#3a4654}
.sched-st.bad{background:#e2e6eb;color:#5a6470}
.sched-meta{margin:0 0 5px}
.slot-chips-2row{width:100%;margin:2px 0 0}
.slot-row-tag{font-size:12px;font-weight:700;color:#5a6672;margin:5px 0 2px}
.slot-row-tag b{color:#143;font-size:13px}
.slot-chips{display:flex;flex-wrap:wrap;gap:6px;width:100%;padding:0 0 2px;align-items:center}
.slot-chip{flex:0 0 auto;font-size:14px;font-weight:700;border-radius:8px;padding:4px 10px;white-space:nowrap;
  border:1px solid #c5d0dc;background:#fff;color:#143}
.slot-empty{font-size:12px;padding:2px 0}
.slot-chip.past{opacity:.45;background:#eef1f4}
.slot-chip.next{background:#d9e8f8;border-color:#6a9fd4;color:#0b3d6e}
.slot-chip.future{background:#fff}
.slots-mini{font-size:14px;margin-top:2px;line-height:1.35}
.host-crons{padding:6px 9px;margin:0 0 6px;border-radius:8px}
.host-crons .top{font-size:16px;margin:0 0 3px}
.host-crons .meta{font-size:13px;line-height:1.35}
.cron-kpi{width:100%;border-collapse:separate;border-spacing:5px;margin:0 0 10px}
.cron-kpi td.k{background:#f3f6f9;border:1px solid #d5dee8;border-radius:6px;padding:6px 5px;
text-align:center;vertical-align:middle}
.cron-kpi td.ok{background:#d9f0e1;border-color:#9fc5ab}
.cron-kpi td.idle{background:#e2e6eb}
.cron-kpi td.bad{background:#f5d4cf;border-color:#e2a59a}
.cron-kpi .kl{display:block;font-size:15px;color:#3a4654;font-weight:600;margin:0 0 2px}
.cron-kpi b{display:block;font-size:22px;color:#143;line-height:1.1;font-weight:800}
.cron-kpi .ks{font-size:15px;color:#2a3848;margin-top:3px;line-height:1.3}
.cron-sec{font-size:16px;font-weight:700;color:#3a4654;margin:2px 0 5px}
.tgrid{display:grid;grid-template-columns:1fr 1fr;gap:7px;margin:0 0 10px}
.tgrid.kinds{grid-template-columns:1fr 1fr 1fr}
.tcard{background:#f3f6f9;border:1px solid #d5dee8;border-radius:8px;padding:10px 9px;text-align:center;min-width:0}
.tcard.ok{background:#e7f3eb;border-color:#9fc5ab}
.tcard.idle{background:#eef1f4}
.tcard.bad{background:#fcefed;border-color:#e2a59a}
.tcard .tl{font-size:15px;font-weight:700;color:#3a4654;margin:0 0 2px}
.tcard .tv{font-size:30px;font-weight:800;color:#143;line-height:1.05}
.tcard .ts{font-size:13px;color:#8f1c10;margin-top:3px;line-height:1.3;
overflow-wrap:anywhere;word-break:break-word;text-align:left}
.tchips{display:flex;flex-wrap:wrap;gap:4px;justify-content:center;margin-top:6px}
.tchip{font-size:14px;font-weight:700;background:#fff;border:1px solid #c5d0dc;border-radius:999px;
padding:1px 6px;color:#143}
.tchip.mute{color:#3a4654;font-weight:500}
@media (max-width:520px){
  .tgrid,.tgrid.kinds{grid-template-columns:1fr 1fr}
}
.kpi{width:100%;max-width:100%;border-collapse:separate;border-spacing:3px;margin:0 0 6px;
table-layout:fixed}
.kpi td.k{background:#f3f6f9;border:1px solid #d5dee8;border-radius:6px;padding:3px 2px;
text-align:center;vertical-align:middle;width:25%!important}
.kpi td.empty{background:transparent;border:0;padding:0}
.kpi .kl{display:block;font-size:11px;color:#3a4654;font-weight:600;line-height:1.1;margin:0 0 1px}
.kpi .ks{display:block;font-size:9px;color:#6e4800;font-weight:600;line-height:1.2;margin-top:1px;
word-break:break-word;overflow-wrap:anywhere}
.kpi b{display:block;font-size:16px;color:#143;line-height:1.05;font-weight:700}
.kpi .hit b{color:#8f1c10}
.wip-alert{font-size:15px;font-weight:600;color:#6e4800;background:#f8e7c2;border:1px solid #e0c078;border-radius:8px;padding:6px 8px;margin:0 0 8px;line-height:1.4}
.fc-label{font-size:16px;font-weight:700;color:#143;margin:1px 0 3px}
.forecast{display:flex;flex-wrap:wrap;gap:4px 10px;font-size:15px;color:#143;
background:#e7f3eb;border:1px solid #9fc5ab;border-radius:6px;padding:5px 8px;margin:0 0 3px}
.forecast b{font-size:18px}
.fc-host{margin:2px 0 5px;font-size:13px;color:#3a4654}
.kpi-pulse.bad{color:#a33;font-weight:700}
.board{width:100%;border-collapse:separate;border-spacing:4px 0;table-layout:fixed}
.board td{vertical-align:middle;padding:8px 6px;border-radius:8px}
.host{background:#f3f6f9;border:1px solid #d5dee8;width:50%;text-align:center}
.hn{font-weight:700;font-size:20px;margin:0 0 4px}
.hl{display:flex;justify-content:center;gap:5px;flex-wrap:wrap}
.mk{display:inline-block;font-size:18px;font-weight:700;border-radius:6px;padding:3px 7px}
.mk.on{background:#d9f0e1;color:#145a28}
.mk.off{background:#e2e6eb;color:#3a4654}
.mk.bad{background:#f5d4cf;color:#8f1c10}
.mk.idle{background:#f8e7c2;color:#6e4800}
.mk.unk{background:#f8e7c2;color:#6e4800}
.slots{font-size:18px;margin-top:5px;color:#143}
.slots b{font-size:22px}
.note{font-size:16px;color:#6e4800;margin-top:4px;font-weight:600}
.flow{width:8%;padding:4px 0!important;text-align:center;color:#3a4654;background:transparent}
.flow .fa{font-size:22px;font-weight:700;line-height:1}
.flow.hot{color:#243d55}
.flow.warn{color:#8f1c10}
.qh{font-size:15px;font-weight:700;color:#2a3848;margin:2px auto 0}
.pulse{font-size:17px;color:#2a3848;margin:6px 0 0}
.pulse.bad{color:#8f1c10;font-weight:600}
.next{font-size:17px;color:#143;margin:8px 0 0;padding:8px 9px;background:#e8eef5;border-radius:8px;
line-height:1.45;white-space:normal;word-break:break-word}
.next b{display:inline-block;margin-bottom:2px}
.status{font-size:22px;font-weight:700;margin:0 0 8px;padding:8px 10px;border-radius:8px}
.status.ok{background:#d9f0e1;color:#145a28}
.status.idle{background:#f8e7c2;color:#6e4800}
.status.off{background:#e2e6eb;color:#3a4654}
.status.bad{background:#f5d4cf;color:#8f1c10}

.ship-block{margin:4px 0 0;width:100%}
.ship-bar-1row{margin:0 0 3px}
.ship-bar-12{max-width:100%}
.ship-bar-12 .ship-bar td{height:22px!important;font-size:10px!important}
.ship-bar-12 .ship-ticks-compact td{font-size:10px;padding:1px 0 0;line-height:1.05}
.ship-bar-1row .ship-bar-leg{margin:0 0 2px;font-size:12px;line-height:1.25}
.ship-bar-wrap{margin:0;width:100%;max-width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch}
.ship-bar-top{font-size:18px;margin:0 0 6px;line-height:1.35}
.ship-bar-top b{display:block;font-size:20px;color:#143}
.ship-bar-top .meta{display:block;margin-top:2px;font-size:0.85em}
@media (min-width:700px){
  .ship-bar-top b{display:inline;margin-right:8px}
  .ship-bar-top .meta{display:inline;margin-top:0;font-size:inherit}
}
.day-pager{display:flex;gap:4px;margin:0 0 4px;flex-wrap:nowrap;overflow-x:auto;
-webkit-overflow-scrolling:touch;scrollbar-width:thin;padding:0 2px 6px 0;width:100%;
max-width:100%;align-items:stretch;overscroll-behavior-x:contain}
.day-tab{appearance:none;-webkit-appearance:none;border:1px solid #c5d0dc;background:#f3f6f9;
color:#2a3848;border-radius:5px;padding:3px 5px;font-size:12px;font-weight:700;cursor:pointer;
font-family:inherit;line-height:1.15;flex:0 0 auto;min-width:3.6rem;white-space:nowrap;text-align:center}
.day-tab.on{background:#143d8c;border-color:#143d8c;color:#fff}
@media (min-width:700px){
  .day-pager{flex-wrap:nowrap;overflow-x:auto;padding-bottom:2px}
  .day-tab{flex:1 1 0;min-width:0;max-width:none;font-size:13px;padding:5px 4px}
}
@media (min-width:1000px){
  .day-tab{flex:1 1 0;padding:5px 6px;font-size:14px}
}
.board{max-width:100%}
.host .hn,.host .hl,.host .slots,.host .note{overflow-wrap:anywhere;word-break:break-word}
.day-pane{display:none;width:100%}
.day-pane.on{display:block}
.ship-bar,.ship-ticks{width:100%!important;max-width:100%;border-collapse:collapse;table-layout:fixed}
.ship-bar td{height:30px;padding:0;border:1px solid #fff}
.ship-bar-48 .ship-bar td{height:26px}
.ship-bar-leg{margin:0 0 6px;font-size:14px}
.ship-half-block{display:block;width:100%;max-width:100%;margin:0 0 10px}
.ship-row-tag{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:baseline;margin:8px 0 4px;font-size:15px;color:#143;width:100%}
.ship-row-tag b{font-size:16px}
.ship-row-tag .meta{font-size:13px;color:#5a6672}
.ship-tick-cell{font-family:ui-monospace,Menlo,Consolas,monospace}
.ship-ticks-top{margin-bottom:10px}
.ship-leg{display:inline-block;width:0.9em;height:0.9em;border-radius:3px;vertical-align:middle;margin:0 2px}
.ship-leg-exp{background:#c8e6d0;border:1px solid #5cb88a}
.ship-leg-out{background:#2f6fed;border:1px solid #1a4fad}
.ship-ticks td{padding:3px 0 0;font-size:15px;line-height:1.1;text-align:center}
.ph-day-lab{font-size:13px;font-weight:700;color:#3a4654;margin:2px 0 2px}
.ph-list{width:100%;border-collapse:collapse;font-size:14px;table-layout:fixed}
.ph-list th{text-align:left;font-size:12px;color:#3a4654;font-weight:700;padding:0 2px 2px}
.ph-list th:nth-child(2){text-align:left}
.ph-list th:nth-child(3){text-align:right}
.ph-list td{padding:2px 2px;vertical-align:middle;border-bottom:1px solid #e8edf2}
.ph-list .t{white-space:normal;overflow-wrap:anywhere;word-break:break-word;line-height:1.22;
max-width:none;font-weight:500;padding-right:4px}
.ph-list .t a{color:#143;text-decoration:none;font-weight:600;font-size:14px;line-height:1.25}
.ph-list .vl{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums;
color:#3a4654;font-size:14px;font-weight:600;width:4.6rem}
/* 8.75rem 含 padding｜塞得下 11-23 18:11；禁 12ch+padding 被 border-box 吃掉 */
.ph-list .h{text-align:left;font-size:12px;line-height:1.25;color:#3a4654;
  white-space:normal;overflow-wrap:anywhere;word-break:break-word}
.ph-list .u{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums;
color:#2a3848;font-size:12px;font-weight:600;width:7.5rem;min-width:7.5rem;
padding-left:6px;padding-right:8px}
.ph-list .mute{color:#6e4800;font-size:14px;font-weight:700}
.ph-list .thumb-warn{color:#9a3412;font-size:11px;font-weight:600;margin-left:4px;vertical-align:baseline}
.vl-head{width:4.6rem}
.u-head{width:8.75rem;min-width:8.75rem;text-align:right;padding-left:6px;padding-right:8px}
.vl-sorts{display:inline-flex;gap:2px;justify-content:flex-end;width:100%}
.ph-sort{appearance:none;-webkit-appearance:none;border:1px solid #c5d0dc;background:#f3f6f9;
color:#2a3848;border-radius:4px;padding:1px 5px;font-size:14px;font-weight:700;cursor:pointer;
font-family:inherit;line-height:1.2;min-width:1.35rem}
.ph-sort.on{background:#143d8c;border-color:#143d8c;color:#fff}
.ph-sort.on.asc::after{content:"↑";margin-left:1px}
.ph-sort.on.desc::after{content:"↓";margin-left:1px}
footer{font-size:16px;color:#3a4654;margin:8px auto 0;width:100%;max-width:100%;line-height:1.4;
padding:8px 10px;background:#dfe6ee;border-radius:8px}
@media (max-width:420px){
  .fuel-grid,.db-cards{grid-template-columns:1fr}
  .fuel-grid .fcard:last-child{grid-column:auto}
}
/* 桌面／寬螢幕（面板跟 body 同寬；手機仍全寬） */
@media (min-width:700px){
  body{padding:12px 16px;font-size:17px}
  .top{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap}
  .top > b,.top > .meta{display:unset;margin-top:0}
  .top > .meta{font-size:inherit}
  .machines,.product-health,.fuel,.db-inv,.host-crons,.factory-panel,footer{max-width:100%}
  .kpi b{font-size:17px}
  .kpi .kl{font-size:12px}
  .forecast{font-size:15px}
  .forecast b{font-size:18px}
  .ph-list{font-size:14px}
  .ph-list .vl{font-size:12px;width:4.8rem}
  .ph-list .u{font-size:12px;width:7.75rem;min-width:7.75rem}
  .u-head{width:7.75rem;min-width:7.75rem}
  .day-tab{font-size:12px;padding:3px 5px}
}
@media (min-width:1000px){
  body{padding:14px 22px}
  .machines,.product-health,.fuel,.db-inv,.host-crons,.factory-panel,footer{max-width:100%}
  .fuel-grid{grid-template-columns:1fr 1fr 1fr;gap:8px}
  .fuel-grid .fcard:last-child{grid-column:auto}
  .db-cards{grid-template-columns:1fr 1fr 1fr;gap:8px}
  .kpi b{font-size:18px}
  .fc-label{font-size:17px}
  .ph-list{font-size:14px}
  .ph-list td{padding:3px 3px}
  .ship-bar-48:not(.ship-bar-1row) .ship-bar td{height:26px}
}
""".strip()


def _soft_page_refresh_js() -> str:
    """共用軟刷新：抓本頁 HTML 換掉非 script 節點｜禁 location.reload。"""
    return """
<script>
(function(){
  if (window.wlSoftPageRefresh) return;
  window.wlSoftPageRefresh = function(opts){
    opts = opts || {};
    var url = opts.url || (location.href.split('#')[0]);
    var hash = location.hash || '';
    var sep = url.indexOf('?') >= 0 ? '&' : '?';
    return fetch(url + sep + '_=' + Date.now(), {cache: 'no-store'})
      .then(function(r){
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.text();
      })
      .then(function(html){
        var doc = new DOMParser().parseFromString(html, 'text/html');
        if (!doc.body) return false;
        var gen = doc.body.getAttribute('data-pipeline-generated') || '';
        if (gen) document.body.setAttribute('data-pipeline-generated', gen);
        var scripts = [];
        Array.prototype.forEach.call(document.body.children, function(el){
          if (el.tagName === 'SCRIPT') scripts.push(el);
          else el.remove();
        });
        var anchor = scripts[0] || null;
        Array.prototype.forEach.call(doc.body.children, function(el){
          if (el.tagName === 'SCRIPT') return;
          var node = document.importNode(el, true);
          if (anchor) document.body.insertBefore(node, anchor);
          else document.body.appendChild(node);
        });
        if (hash) {
          var id = hash.replace(/^#/, '');
          var target = id && document.getElementById(id);
          if (target) {
            try { target.scrollIntoView(); } catch (e) {}
          }
        }
        if (typeof window.__wlAfterSoftRefresh === 'function') {
          try { window.__wlAfterSoftRefresh(doc); } catch (e2) {}
        }
        return true;
      });
  };
})();
</script>
""".strip()


def _pipeline_live_sync_js(*, lifecycle_embed: bool = False) -> str:
    """對內產線管理｜輪詢 meta.json；版本變則軟刷新（禁 location.reload）。"""
    if lifecycle_embed:
        return (
            "<!-- O25 產線嵌入：禁定時 location.reload（試聽看片）｜"
            "產線更新靠生命週期側車 pullData -->"
        )
    return f"""
{_soft_page_refresh_js()}
<script>
(function(){{
  var host = document.getElementById('ops-pipeline')
    || document.getElementById('lc-pipeline')
    || document.body;
  if (!host) return;
  var cur = document.body.getAttribute('data-pipeline-generated')
    || host.getAttribute('data-pipeline-generated')
    || '';
  var metaUrl = 'PIPELINE_STATUS.meta.json';
  var iv = 30000;
  var busy = false;
  function soft(){{
    if (busy || typeof window.wlSoftPageRefresh !== 'function') return;
    busy = true;
    window.wlSoftPageRefresh().then(function(ok){{
      if (ok) {{
        cur = document.body.getAttribute('data-pipeline-generated') || cur;
      }}
    }}).catch(function(){{}}).then(function(){{ busy = false; }});
  }}
  function poll(){{
    if (document.visibilityState !== 'visible') return;
    fetch(metaUrl + '?_=' + Date.now(), {{cache: 'no-store'}})
      .then(function(r){{ return r.ok ? r.json() : null; }})
      .then(function(j){{
        if (!j || !j.generated_at) return;
        if (cur && j.generated_at !== cur) soft();
        else if (!cur) cur = j.generated_at;
      }}).catch(function(){{}});
  }}
  setInterval(poll, iv);
  document.addEventListener('visibilitychange', function(){{
    if (document.visibilityState === 'visible') poll();
  }});
}})();
</script>
""".strip()


def _public_freshness_js() -> str:
    """Home Screen／Safari：bfcache 與過舊 → 軟刷新（禁 location.reload）。"""
    return f"""
{_soft_page_refresh_js()}
<script>
(function(){{
  var KEY='wl_ship_board_at';
  var MAX=3*60*1000;
  var busy=false;
  function stamp(){{ try{{ localStorage.setItem(KEY, String(Date.now())); }}catch(e){{}} }}
  function soft(){{
    if (busy || typeof window.wlSoftPageRefresh !== 'function') return;
    busy = true;
    stamp();
    window.wlSoftPageRefresh().catch(function(){{}}).then(function(){{ busy = false; }});
  }}
  function maybeSoft(){{
    try{{
      var t=Number(localStorage.getItem(KEY)||0);
      var now=Date.now();
      if(t && (now-t)>=MAX){{ soft(); return; }}
      if(!t) stamp();
    }}catch(e){{}}
  }}
  document.addEventListener('visibilitychange', function(){{
    if(document.visibilityState==='visible') maybeSoft();
  }});
  window.addEventListener('pageshow', function(e){{
    if(e.persisted) soft();
  }});
  maybeSoft();
}})();
</script>
""".strip()


def _day_pager_js() -> str:
    """日翻頁＋題／出貨排序（事件委派｜軟刷新後仍可用）。"""
    return """
<script>
(function(){
  function showDay(day){
    document.querySelectorAll('.day-tab').forEach(function(btn){
      var on = btn.getAttribute('data-day') === day;
      btn.classList.toggle('on', on);
      btn.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    document.querySelectorAll('.day-pane').forEach(function(pane){
      var on = pane.getAttribute('data-day') === day;
      pane.classList.toggle('on', on);
      if(on){ pane.removeAttribute('hidden'); }
      else { pane.setAttribute('hidden',''); }
    });
  }
  function sortVal(tr, key, typ){
    var raw = tr.getAttribute('data-' + key);
    if(raw === null || raw === ''){
      return typ === 'num' ? -1 : '';
    }
    if(typ === 'num'){
      var n = Number(raw);
      return isNaN(n) ? -1 : n;
    }
    return String(raw);
  }
  function sortTable(table, key, typ, dir){
    var tb = table.tBodies[0];
    if(!tb) return;
    var rows = Array.prototype.slice.call(tb.rows);
    rows.sort(function(a, b){
      var av = sortVal(a, key, typ), bv = sortVal(b, key, typ);
      var cmp = 0;
      if(typ === 'num'){
        cmp = av === bv ? 0 : (av < bv ? -1 : 1);
      } else {
        cmp = String(av).localeCompare(String(bv), 'zh-Hant');
      }
      return dir === 'asc' ? cmp : -cmp;
    });
    rows.forEach(function(tr){ tb.appendChild(tr); });
  }
  if (!window.__wlDayPagerDelegated) {
    document.addEventListener('click', function(ev){
      var tab = ev.target.closest && ev.target.closest('.day-tab');
      if (tab) {
        showDay(tab.getAttribute('data-day') || 'today');
        return;
      }
      var btn = ev.target.closest && ev.target.closest('.ph-list .ph-sort');
      if (!btn) return;
      var table = btn.closest('table');
      if(!table) return;
      var key = btn.getAttribute('data-sort') || 'ship';
      var typ = btn.getAttribute('data-type') || 'str';
      var same = btn.classList.contains('on');
      var dir = (same && btn.classList.contains('desc')) ? 'asc' : 'desc';
      table.querySelectorAll('.ph-sort').forEach(function(b){
        b.classList.remove('on', 'asc', 'desc');
      });
      btn.classList.add('on', dir);
      sortTable(table, key, typ, dir);
    });
    window.__wlDayPagerDelegated = true;
  }
})();
</script>
""".strip()


def _ensure_ship_days(snap: dict[str, Any]) -> dict[str, Any]:
    ship_days = snap.get("ship_days") if isinstance(snap.get("ship_days"), dict) else {}
    if ship_days and _ship_days_list(ship_days):
        return ship_days
    rows = snap.get("uploaded_24h") or []
    now_l = datetime.now(LOCAL_TZ)
    today = now_l.date()
    pack = _ship_day_pack(today.isoformat(), "今天", today, list(rows))
    return {
        "default": today.isoformat(),
        "span": 1,
        "days": [pack],
        "today": {**pack, "key": "today"},
    }


def render_public_board_html(
    snap: dict[str, Any],
    *,
    gen: str = "",
) -> str:
    """對外精簡板：KPI 數字＋產能一句＋出貨時間條（禁主機／心跳／slug）。"""
    q_n = len(snap.get("queue") or [])
    active_n = int(snap.get("active_total") or 0)
    ship_days = _ensure_ship_days(snap)
    day_packs = _ship_days_list(ship_days)
    default_key = str(ship_days.get("default") or (day_packs[0].get("key") if day_packs else "") or "")
    if day_packs and day_packs[0].get("date"):
        default_key = str(day_packs[0].get("date") or day_packs[0].get("key") or default_key)
    n_today = int((day_packs[0].get("n") if day_packs else 0) or snap.get("uploaded_24h_n") or 0)
    week_n = int(snap.get("uploaded_week_n") or sum(int(p.get("n") or 0) for p in day_packs))
    gen_esc = html.escape(gen) if gen else html.escape(
        _fmt_ts_clear(str(snap.get("report_generated_at") or ""))
    )
    gen_short = gen_esc.split("（UTC")[0].strip() if gen_esc else "—"
    fc = snap.get("forecast") if isinstance(snap.get("forecast"), dict) else build_production_forecast(snap)
    write_left = int(fc.get("write_slots_left") or 0)
    est_up = int(fc.get("est_upload_today") or 0)
    q_cls = " hit" if q_n else ""
    tab_bits: list[str] = []
    pane_bits: list[str] = []
    for i, pack in enumerate(day_packs):
        key = str(pack.get("date") or pack.get("key") or f"d{i}")
        lab = str(pack.get("label") or "")
        md = str(pack.get("md") or "")
        n = int(pack.get("n") or 0)
        on = key == default_key or (i == 0 and not default_key)
        day_d = None
        if pack.get("date"):
            try:
                day_d = date.fromisoformat(str(pack.get("date")))
            except ValueError:
                day_d = None
        exp_slots = (
            _expected_c01_slots_by_halfhour(snap, day_d)
            if (snap and day_d)
            else None
        )
        exp = (
            [len(exp_slots.get(i, [])) for i in range(48)]
            if exp_slots is not None
            else (
                _expected_c01_halfhours(snap, day_d)
                if (snap and day_d)
                else None
            )
        )
        bar = _ship_hour_bar_html(
            list(pack.get("rows") or []),
            day=day_d,
            show_title=False,
            bar_h=30,
            tick_fs=13,
            cell_fs=12,
            expected=exp,
            expected_slots=exp_slots,
        )
        tab_bits.append(
            f'<button type="button" class="day-tab{" on" if on else ""}" '
            f'data-day="{html.escape(key)}" role="tab" '
            f'aria-selected="{"true" if on else "false"}">'
            f"{html.escape(lab)} {html.escape(md)} · {n}</button>"
        )
        pane_bits.append(
            f'<div class="day-pane{" on" if on else ""}" data-day="{html.escape(key)}" '
            f'role="tabpanel"{"" if on else " hidden"}>{bar}</div>'
        )
    day_pager = f"""
<div class="day-pager" role="tablist" aria-label="出貨日翻頁近一週">
{"".join(tab_bits)}
</div>
{"".join(pane_bits)}
"""

    def _kpi_td(
        lab: str, val: Any, *, cls: str = "", sub: str = "", width: str = "25%"
    ) -> str:
        sub_html = f'<div class="ks">{html.escape(sub)}</div>' if sub else ""
        return (
            f'<td class="k{cls}" width="{width}">'
            f'<div class="kl">{html.escape(lab)}</div>'
            f"<b>{html.escape(str(val))}</b>{sub_html}</td>"
        )

    cap_sub = f"上限≈{est_up}" if est_up else "—"
    kpi_tbl = (
        '<table class="kpi" role="presentation" width="100%" cellspacing="4" cellpadding="0">'
        "<tr>"
        f'{_kpi_td("今日出貨", n_today, sub=_ship_today_kpi_sub(n_today), width="25%")}'
        f'{_kpi_td("待出庫", q_n, cls=q_cls, sub="queue[]", width="25%")}'
        f'{_kpi_td("非終態", active_n, sub=_wip_kpi_sub(snap), width="25%")}'
        f'{_kpi_td("寫槽剩", write_left, sub=cap_sub, width="25%")}'
        "</tr></table>"
    )
    return f"""
<section class="machines public-board" aria-label="出貨看板">
<div class="top">
  <b>出貨看板</b>
  <span class="meta">{gen_short}｜公開精簡版</span>
</div>
{kpi_tbl}
<div class="ship-block">
<div class="ship-bar-top"><b>出貨時間條</b><span class="meta">近一週｜預設今天｜每日翻頁｜週合計{week_n}</span></div>
{day_pager}
</div>
</section>
"""


PIPELINE_UI_MERGED = False  # 硬｜產線獨立 PIPELINE_STATUS；生命週期在FLASH 包（2026-11-30）


def write_pipeline_meta(snap: dict[str, Any]) -> None:
    gen_raw = str(snap.get("report_generated_at") or "").strip()
    meta = {
        "schema": "worldlens.pipeline_status.meta/v1",
        "generated_at": gen_raw,
        "html": "reports/OPS_CONSOLE.html",
        "merged_into": "reports/OPS_CONSOLE.html#ops-pipeline",
    }
    PIPELINE_STATUS_META.write_text(
        json.dumps(meta, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )


def _lifecycle_pipeline_embed_css() -> str:
    """O25 嵌入｜各機定時樣式子集（禁整頁 _status_page_css）。"""
    return """
.lc-pipeline-sched{margin-top:6px;padding-top:6px;border-top:1px solid #e0e6ec}
.lc-pipeline-sched .factory-sched-head{margin:0 0 4px}
.lc-pipeline-sched .factory-sched-title{font-size:13px;font-weight:800;color:#143}
.lc-pipeline-sched .host-sched-grid{display:flex;flex-direction:column;gap:0}
.lc-pipeline-sched .host-sched-row.lc-host-row{display:block;padding:8px 0 10px;
border-bottom:1px solid #e4e9ef;line-height:1.4}
.lc-pipeline-sched .host-sched-row.lc-host-row:last-child{border-bottom:0;padding-bottom:4px}
.lc-pipeline-sched .lc-host-top{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;margin:0 0 6px}
.lc-pipeline-sched .lc-host-pub,.lc-pipeline-sched .lc-pub-wrap{display:inline-flex;align-items:center;gap:6px}
.lc-pipeline-sched .lc-pub-lab{font-size:12px;font-weight:700;color:#3a4654}
.lc-pipeline-sched .lc-host-pub .sched-st{margin:0}
.lc-pipeline-sched .lc-host-detail,.lc-pipeline-sched .lc-host-write{width:100%}
.lc-pipeline-sched .lc-host-write-line{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:0 0 6px}
.lc-pipeline-sched .host-sched-name{font-size:14px;font-weight:800;color:#143}
.lc-pipeline-sched .host-sched-main{flex:1 1 auto;min-width:0;font-size:12px}
.lc-pipeline-sched .slot-chips-2row{width:100%;margin:0}
.lc-pipeline-sched .slot-chips{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.lc-pipeline-sched .slot-chip{display:inline-block;font-size:13px;font-weight:700;border-radius:8px;
padding:4px 12px;border:1px solid #c5d0dc;background:#fff;white-space:nowrap;line-height:1.25}
.lc-pipeline-sched .slot-chip.past{opacity:.5;background:#eef1f4}
.lc-pipeline-sched .slot-chip.next{background:#d9e8f8;border-color:#6a9fd4;color:#0b3d6e}
.lc-pipeline-sched .slot-chip.future{background:#e8f5ec;border-color:#9ed4ad;color:#145a28}
.lc-pipeline-sched .sched-st{font-size:12px;font-weight:800;border-radius:999px;padding:1px 7px}
.lc-pipeline-sched .sched-st.ok{background:#d9f0e1;color:#145a28}
.lc-pipeline-sched .sched-st.idle{background:#e8edf2;color:#3a4654}
.lc-pipeline-sched .sched-st.bad{background:#e2e6eb;color:#5a6470}
.lc-pipeline-sched .host-pub{display:inline-flex;flex-wrap:wrap;gap:4px;align-items:center;margin-right:6px}
.lc-pipeline-sched .host-pub-lab{font-size:12px;font-weight:700;color:#3a4654}
.lc-pipeline-sched .sched-h-inline{display:inline-flex;flex-wrap:wrap;align-items:center;gap:4px}
.lc-pipeline-sched .host-sched-chips{display:inline-flex;flex-wrap:wrap;gap:3px}
.lc-pipeline-sched .meta{font-size:11px;color:#5a6672}
""".strip()


def render_lifecycle_rhythm_strip(snap: dict[str, Any]) -> str:
    """O25 嵌入嵌入｜節奏一條（戰略日 cap）；各機定時見同區 sched。"""
    ship_days = snap.get("ship_days") if isinstance(snap.get("ship_days"), dict) else {}
    day_packs = _ship_days_list(ship_days)
    n_today = int((day_packs[0].get("n") if day_packs else 0) or 0)
    pub_q = snap.get("publish_queue")
    pq_n = len(pub_q) if isinstance(pub_q, list) else 0
    conf = snap.get("write_schedule") if isinstance(snap.get("write_schedule"), dict) else {}
    try:
        daily_cap = int(conf.get("daily_cap") or 2)
    except (TypeError, ValueError):
        daily_cap = 2
    fc = snap.get("forecast") if isinstance(snap.get("forecast"), dict) else {}
    write_left = int(fc.get("write_slots_left") or 0)
    pq_note = "待發佈" if pq_n else "空"
    return (
        '<p class="lc-rhythm meta">'
        f'<b>節奏</b>｜戰略日≤<b>{daily_cap}</b>槽出貨'
        f"｜今日已出<b>{n_today}</b>"
        f"｜發佈隊<b>{pq_n}</b>（{html.escape(pq_note)}）"
        f"｜製作槽剩<b>{write_left}</b></p>"
    )


def render_lifecycle_embed_html(
    snap: dict[str, Any], *, online_report: dict[str, Any] | None = None
) -> str:
    """產線區｜嵌入 O25：節奏條＋各機定時（禁重複出貨 list／全頁工廠）。"""
    _ = online_report
    gen = _fmt_ts_clear(str(snap.get("report_generated_at") or ""))
    gen_raw = str(snap.get("report_generated_at") or "").strip()
    gen_attr = html.escape(gen_raw, quote=True)
    rhythm = render_lifecycle_rhythm_strip(snap)
    sched = render_production_schedule_html(snap, embedded=True, lifecycle_embed=True)
    return (
        f'<section id="lc-pipeline" class="lc-pipeline" aria-label="出貨節奏" '
        f'data-pipeline-generated="{gen_attr}">'
        "<style>"
        ".lc-pipeline{margin:14px 0 8px;padding:8px 10px;background:#fbfbfb;"
        "border:1px solid #d8dee6;border-radius:10px}"
        ".lc-pipeline .lc-pipe-lede{margin:0 0 4px;font-size:12px;color:#555}"
        ".lc-pipeline .lc-rhythm{margin:0;line-height:1.35}"
        f"{_lifecycle_pipeline_embed_css()}"
        "</style>"
        f'<p class="meta lc-pipe-lede"><b>出貨節奏</b>｜集數見上表「製造」欄｜'
        f"{html.escape(gen)}</p>"
        f"{rhythm}"
        f'<div class="lc-pipeline-sched">{sched}</div>'
        f"{_pipeline_live_sync_js(lifecycle_embed=True)}"
        "</section>"
    )


def write_pipeline_redirect_html(*, path: Path | None = None) -> Path:
    out = path or STATUS_HTML
    body = (
        "<!DOCTYPE html>\n"
        '<html lang="zh-Hant"><head>\n'
        '<meta charset="utf-8"/>\n'
        '<meta http-equiv="refresh" content="0;url=PIPELINE_STATUS.html"/>\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1"/>\n'
        "<title>產線管理</title>\n"
        "</head><body>\n"
        '<p><a href="PIPELINE_STATUS.html">產線管理</a>（<code>PIPELINE_STATUS.html</code>）。</p>\n'
        "</body></html>\n"
    )
    out.write_text(body, encoding="utf-8")
    return out


def _refresh_lifecycle_page_after_pipeline() -> None:
    try:
        sys.path.insert(0, str(OUT / "ops" / "template" / "FLASH"))
        from flash_lifecycle_print import build_report, write_lifecycle_artifacts  # noqa: WPS433

        write_lifecycle_artifacts(build_report(), quiet=True)
        print("[pipeline] lifecycle 已刷新（O25）", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[pipeline] WARN lifecycle refresh: {type(exc).__name__}: {exc}", flush=True)


def write_status_html(
    snap: dict[str, Any],
    *,
    sync_report: dict[str, Any] | None = None,
    online_report: dict[str, Any] | None = None,
    path: Path | None = None,
    public_url: str | None = None,
) -> Path:
    """寫 PjM 對內全量 ops/PIPELINE_STATUS.html（信／本機）。"""
    out = path or STATUS_HTML
    gen = _fmt_ts_clear(str(snap.get("report_generated_at") or ""))
    ship_days = _ensure_ship_days(snap)
    online_bit = "已刷新" if online_report and online_report.get("ok") else (
        "跳過" if online_report is None else "有警告"
    )
    machine_board = render_factory_panel_html(snap, gen=gen, online_bit=online_bit)
    product_health = render_product_health_html(
        ship_days, snap=snap, online_report=online_report
    )
    gen_raw = str(snap.get("report_generated_at") or "").strip()
    gen_attr = html.escape(gen_raw, quote=True)
    # 對內全量：頁腳可提示有戶外精簡版，但不貼密鑰 URL（URL 只上公開檔）
    foot = ""
    if (public_url or "").strip():
        foot = '<footer class="pub">戶外＝公開精簡版（本機鏡像）</footer>'
    else:
        foot = (
            '<footer class="pub">戶外閱讀＝Dropbox 分享本檔｜'
            "信內附連結｜Cloudflare Pages 已廢</footer>"
        )
    css = _status_page_css()
    report_head = f"""
<header class="report-head" aria-label="產線管理報告">
  <h1 class="report-h1">產線管理</h1>
  <p class="meta report-lede">含工廠健康度、各機定時、出貨清單｜PjM 對內</p>
</header>
{nav_bar(anchor="ops_console")}
"""
    body = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>產線管理｜PjM</title>
<style>
{css}
{nav_bar_css()}
</style>
</head>
<body data-pipeline-generated="{gen_attr}">
{report_head}
{machine_board}
{product_health}
{foot}
{_day_pager_js()}
{_pipeline_live_sync_js()}
</body>
</html>
"""
    out.write_text(body, encoding="utf-8")
    write_pipeline_meta(snap)
    return out


def write_status_html_public(
    snap: dict[str, Any],
    *,
    online_report: dict[str, Any] | None = None,
    path: Path | None = None,
    public_url: str | None = None,
) -> Path:
    """寫對外精簡 ops/PIPELINE_STATUS.public.html（僅 publish／Pages）。"""
    raise RuntimeError("已廢｜PIPELINE_STATUS.public.html 刪除")
    out = path or STATUS_HTML  # pragma: no cover
    gen = _fmt_ts_clear(str(snap.get("report_generated_at") or ""))
    ship_days = _ensure_ship_days(snap)
    board = render_public_board_html(snap, gen=gen)
    product_health = render_product_health_html(
        ship_days, snap=snap, online_report=online_report
    )
    foot = (
        '<footer class="pub">戶外＝Dropbox 分享此精簡檔｜'
        "禁燃料／機器細項／庫／內部路徑</footer>"
    )
    css = _status_page_css() + "\n" + _status_page_css_public_boost()
    body = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"/>
<meta name="robots" content="noindex,nofollow"/>
<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate"/>
<meta http-equiv="Pragma" content="no-cache"/>
<meta name="apple-mobile-web-app-capable" content="yes"/>
<meta name="apple-mobile-web-app-title" content="出貨看板"/>
<title>出貨看板</title>
<style>
{css}
</style>
</head>
<body>
{board}
{product_health}
{foot}
{_day_pager_js()}
{_public_freshness_js()}
</body>
</html>
"""
    out.write_text(body, encoding="utf-8")
    return out


def open_status_html(path: Path | None = None, *, lan: bool = False) -> None:
    """reports-http + Opera（8765｜禁編輯器內開）。"""
    target = path or STATUS_HTML
    from reports_local_http import open_report_in_browser  # noqa: WPS433

    open_report_in_browser(
        "PIPELINE_STATUS.html",
        lan=lan,
        prefer_http=lan,
        fallback=target,
        log_label="pipeline",
    )


def emit_pipeline_event(
    snap: dict[str, Any],
    *,
    dry_run: bool,
    html_path: Path | None = None,
    host: str = "MBP",
    public_url: str | None = None,
    publish_report: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """產線現況脈衝 → event_log（kind=ops→pjm｜notify=true｜硬每次待寄）。"""
    if dry_run:
        return {"skipped": True, "reason": "dry-run"}
    from _paths import setup; setup()

    active = snap.get("active") or []
    head = active[0] if active else None
    slug = (head or {}).get("run") if isinstance(head, dict) else None
    fc = snap.get("forecast") if isinstance(snap.get("forecast"), dict) else {}
    try:
        html_rel = (
            html_path.relative_to(OUT).as_posix()
            if html_path is not None
            else PIPELINE_STATUS_REL
        )
    except ValueError:
        html_rel = str(html_path) if html_path else PIPELINE_STATUS_REL
    payload = {
        "one_liner": snap.get("truth_one_liner"),
        "purpose": PURPOSE,
        "html_path": html_rel,
        "public_url": (public_url or "").strip() or None,
        "publish": publish_report,
        "forecast": {
            "write_slots_left": fc.get("write_slots_left"),
            "est_new_intake": fc.get("est_new_intake"),
            "est_upload_today": fc.get("est_upload_today"),
            "one_liner": fc.get("one_liner"),
        },
        "fuel": {
            "level": (snap.get("fuel") or {}).get("level")
            if isinstance(snap.get("fuel"), dict)
            else None,
            "one_liner": (snap.get("fuel") or {}).get("one_liner")
            if isinstance(snap.get("fuel"), dict)
            else None,
            "ai_model": (
                ((snap.get("fuel") or {}).get("factory_ai") or {}).get("display_short")
                if isinstance(snap.get("fuel"), dict)
                else None
            ),
            "cursor_slot": ((snap.get("fuel") or {}).get("cursor") or {}).get("active_slot")
            if isinstance(snap.get("fuel"), dict)
            else None,
            "openart_credits": ((snap.get("fuel") or {}).get("openart") or {}).get("credits")
            if isinstance(snap.get("fuel"), dict)
            else None,
            "blockers": (snap.get("fuel") or {}).get("blockers")
            if isinstance(snap.get("fuel"), dict)
            else [],
        },
        "queue": snap.get("queue") or [],
        "queue_len": len(snap.get("queue") or []),
        "switches": {
            s["line"]: {
                "state": s.get("state"),
                "effective": s.get("effective"),
                "slot": s.get("slot"),
                "slots": s.get("slots") or [],
                "slots_left": s.get("slots_left") or [],
                "slots_left_n": s.get("slots_left_n"),
            }
            for s in (snap.get("switches") or [])
            if isinstance(s, dict)
        },
        "active_total": snap.get("active_total"),
        "active_head": head,
        "stage_counts": snap.get("stage_counts") or {},
        "rd_count": snap.get("rd_count"),
        "catalog_updated_at": snap.get("catalog_updated_at"),
    }
    note = (str(fc.get("one_liner") or "") or str(snap.get("truth_one_liner") or PURPOSE))[:160]
    host_bit = (host or "MBP").strip() or "MBP"
    if host_bit.lower() in ("mini", "min"):
        host_bit = "Mini"
    from catalog_report_emit import emit as record_emit  # noqa: WPS433

    return record_emit(
        host=host_bit,
        action="pipeline_status",
        slug=slug,
        note=note,
        payload=payload,
        notify=True,
        refresh=False,
    )


def steward_send_pipeline(event_id: str, *, dry_run: bool) -> dict[str, Any]:
    """硬：外寄唯 notify_steward --send --event-id（禁直 SMTP）。"""
    if dry_run:
        return {"skipped": True, "reason": "dry-run"}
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


def main() -> int:
    ap = argparse.ArgumentParser(description="Print + sync production-line status")
    ap.add_argument("--json", action="store_true")
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="對帳但不寫 HANDOFF／不寫 event／不寄（線上刷新仍跑，除非 --no-online）",
    )
    ap.add_argument(
        "--no-sync",
        action="store_true",
        help="只列一覽；不對帳不寫 HANDOFF",
    )
    ap.add_argument(
        "--no-event",
        action="store_true",
        help="不寫 event_log／不寄 PjM（除錯）",
    )
    ap.add_argument(
        "--online",
        action="store_true",
        help="可選：只刷台北今天線上（仍不打全庫／不刷封面；預設用 DB）",
    )
    ap.add_argument(
        "--no-online",
        action="store_true",
        help="相容｜預設已跳過線上（用 DB）",
    )
    ap.add_argument(
        "--no-html",
        action="store_true",
        help="相容舊旗標＝--no-open（仍寫 HTML 供寄信）",
    )
    ap.add_argument(
        "--no-open",
        action="store_true",
        help="仍寫 HTML＋寄 PjM；不開系統瀏覽器",
    )
    ap.add_argument(
        "--cron",
        action="store_true",
        help="Mini 定時：--no-open；host=Mini；管家寄 PjM（不推 Pages）",
    )
    ap.add_argument(
        "--lan",
        action="store_true",
        help="外開時 8765 監聽 0.0.0.0（他機同網段可讀報表）",
    )
    args = ap.parse_args()
    cron_mode = bool(args.cron)
    if cron_mode:
        args.no_open = True
    event_host = "Mini" if cron_mode else "MBP"
    online_report: dict[str, Any] | None = None
    # 硬｜預設不打 YT（慢＝全庫 list）；要今天線上才 --online；全庫＝「同步線上數據」
    if bool(args.online) and not bool(args.no_online):
        online_report = refresh_online_stats(today_only=True)
    try:
        sys.path.insert(0, str(OUT / "ops" / "template" / "FLASH"))
        from flash_manifest import reconcile_thumb_ship_labels  # noqa: WPS433

        tr = reconcile_thumb_ship_labels()
        if tr.get("n"):
            print(
                f"[pipeline] thumb reconcile｜{tr.get('n')} 筆",
                flush=True,
            )
    except Exception as te:  # noqa: BLE001
        print(f"[pipeline] WARN thumb reconcile: {type(te).__name__}: {te}", flush=True)
    data = _load()
    snap = build_snapshot(data)
    sync_report: dict[str, Any] | None = None
    if not args.no_sync:
        sync_report = sync_handoff(data, snap, dry_run=args.dry_run)
        if sync_report.get("wrote"):
            snap["handoff_next"] = _handoff_next()
    # 硬｜畫面併入生命週期；本檔＝跳轉 stub＋meta（cron／信仍跑工人）
    if PIPELINE_UI_MERGED:
        html_path = write_pipeline_redirect_html()
        write_pipeline_meta(snap)
        if not args.json and not args.dry_run:
            _refresh_lifecycle_page_after_pipeline()
    else:
        from ops_console_print import refresh_ops_console  # noqa: WPS433

        html_path = refresh_ops_console(
            snap=snap,
            online_report=online_report,
            public_url=PIPELINE_STATUS_SHARE_URL,
            quiet=True,
        )
    publish_report: dict[str, Any] | None = {
        "ok": True,
        "skipped": True,
        "pages_retired": True,
        "note": "Cloudflare Pages 已下線（2026-11-24）",
    }
    public_url = PIPELINE_STATUS_SHARE_URL
    skip_open = bool(args.no_open or args.no_html or args.json)
    event_report: dict[str, Any] | None = None
    steward_report: dict[str, Any] | None = None
    if not args.no_event:
        if not args.dry_run:
            try:
                from ops_fire_alert import log_stale_queue_locks  # noqa: WPS433

                log_stale_queue_locks(host=event_host)
            except Exception as fe:  # noqa: BLE001
                print(f"[pipeline_status] WARN queue_lock scan: {type(fe).__name__}: {fe}", flush=True)
        event_report = emit_pipeline_event(
            snap,
            dry_run=args.dry_run,
            html_path=html_path,
            host=event_host,
            public_url=public_url or None,
            publish_report=publish_report,
        )
        if sync_report is not None and isinstance(event_report, dict):
            sync_report["event_id"] = event_report.get("id")
            sync_report["event"] = (
                "已寫 event_log pipeline_status｜待管家寄 PjM"
                if event_report.get("id")
                else (event_report.get("reason") or "event skip")
            )
        eid = (event_report or {}).get("id") if isinstance(event_report, dict) else None
        if eid:
            steward_report = steward_send_pipeline(str(eid), dry_run=args.dry_run)
            if sync_report is not None:
                sync_report["steward"] = steward_report
                if steward_report.get("ok"):
                    sync_report["event"] = f"已寄 PjM｜id={eid}"
                elif not steward_report.get("skipped"):
                    sync_report["event"] = (
                        f"寄 PjM 失敗｜{steward_report.get('error') or '—'}"
                    )
    if args.json:
        out = dict(snap)
        out["online_refresh"] = online_report
        out["sync"] = sync_report
        out["event"] = event_report
        out["steward"] = steward_report
        out["publish"] = publish_report
        out["public_url"] = public_url or None
        out["html"] = str(html_path) if html_path else None
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    if not skip_open:
        open_status_html(html_path, lan=bool(args.lan))
    text = render_table(snap, sync_report, online_report=online_report)
    if html_path is not None:
        try:
            html_rel = html_path.relative_to(OUT).as_posix()
        except ValueError:
            html_rel = str(html_path)
        open_bit = "未開瀏覽器" if skip_open else "已開 Opera（8765）"
        text += (
            f"\n\n### 畫面\n"
            f"**PjM** `{html_rel}`（{open_bit}｜每次寄）｜"
            f"產品／生命週期＝`ops/template/WEEK/reports/LIFECYCLE.html`（產品管理已撤｜非本口令）｜"
            f"今天出貨 {snap.get('uploaded_24h_n', 0)}｜"
            f"近一週出貨 {snap.get('uploaded_week_n', 0)}"
        )
        if public_url:
            text += f"\n戶外 URL｜{public_url}"
        elif publish_report and publish_report.get("dest"):
            text += f"\n密鑰頁｜`{publish_report.get('dest')}`"
        elif publish_report and not publish_report.get("ok"):
            text += f"\n密鑰頁｜跳過／失敗｜{publish_report.get('error') or '—'}"
    if event_report and event_report.get("id"):
        text += f"\n\n### event_log\n`{event_report.get('id')}`｜{snap.get('truth_one_liner')}"
        if steward_report and steward_report.get("ok"):
            text += f"\n### PjM 通知\n已寄｜{steward_report.get('detail') or 'ok'}"
        elif steward_report and steward_report.get("skipped"):
            text += f"\n### PjM 通知\n（跳過｜{steward_report.get('reason')}）"
        elif steward_report:
            text += f"\n### PjM 通知\n失敗｜{steward_report.get('error') or '—'}"
    elif event_report and event_report.get("skipped"):
        text += f"\n\n### event_log\n（跳過｜{event_report.get('reason')}）"
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
