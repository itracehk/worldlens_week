#!/usr/bin/env python3
"""火警工人（硬｜2026-11-27｜只此一處叫管家）。

正本流程：
  1) 各工人收尾 → **catalog_report_emit.emit**（紀錄工人｜全系統唯一）登記事件 DB
  2) append_event 結尾 → **after_event_logged**（本檔）
  3) **classify**（`classify_event`）→ 依 action／note／payload 判是否火警＋category
  4) 若火警 → 再登一筆 action=fire_alarm + **立即** notify_steward 寄 PjM

硬｜火警不重入（2026-11-27）：
  - 火警本身也是一筆事件（`fire_alarm`）；**禁**火警再觸發火警（無限鏈）。
  - 衍生 `fire_alarm` 必 `append_event(..., skip_fire_dispatch=True)`，不走第二輪 `after_event_logged`。
  - 若經紀錄工人登入 `fire_alarm`：`after_event_logged` 只 steward，**不** classify、不衍生子事件。
  - 「必然」＝不重入火警逻辑；**非** 寫入 DB／管家寄信 100% 成功（失敗只 WARN，不再生火警）。

硬｜同一 slug 時間窗去重（2026-11-27）：
  - 有 slug 的即時火警：窗內只 **第一筆** 衍生 `fire_alarm`＋寄 PjM；後續只 WARN（來源事件仍入 DB）。
  - 窗長＝`FIRE_SLUG_DEDUP_MIN`（預設 15）；`0`＝關閉去重。
  - **無 slug**／`pipeline_status` 週期脈衝：不受本規則（脈衝仍用 edge 指紋）。

**禁**各產線工人直接 import 本檔（除 event_log 掛鉤與本檔自呼）。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from _paths import OUT, SYSTEM, setup  # noqa: E402

setup()

_FIRE_ACTION = "fire_alarm"
_EDGE_STATE = OUT / "runs" / "event_log" / "fire_alert_edge.state.json"
_QUEUE_LOCK_STALE_MIN = int(os.environ.get("FIRE_QUEUE_LOCK_STALE_MIN", "45"))
_SLUG_DEDUP_MIN = int(os.environ.get("FIRE_SLUG_DEDUP_MIN", "15"))

_ACTION_CATEGORY: dict[str, str] = {
    "queue_failed": "queue_blocked",
    "failed": "queue_blocked",
    "upload_failed": "queue_blocked",
    "produce_failed": "queue_blocked",
    "mark_failed": "queue_blocked",
    "thumb_failed": "youtube_api",
    "agent_fail": "agent_fail",
    "queue_lock_stale": "queue_stuck",
    "intake_blocked": "intake_blocked",
}

_QUOTA_RE = re.compile(
    r"quotaexceeded|youtube\.quota|quota\s+exceeded|exceeded\s+your.*quota",
    re.I,
)
_RATE_RE = re.compile(
    r"\b429\b|rate\s*limit|rateLimitExceeded|userRateLimitExceeded",
    re.I,
)
_THUMB_UPLOAD_RATE_RE = re.compile(
    r"uploadRateLimitExceeded|uploaded too many thumbnails",
    re.I,
)
_OPENART_EXHAUST_RE = re.compile(
    r"insufficient\s+credit|not\s+affordable|lack\s+of\s+credits|"
    r"lack\s+credits|upgradeurl|餘額不足|用尽|用完|credit.?s?\s*[=:]\s*0\b|"
    r"portrait_missing|openart.*(?:credit|額度|餘額|affordable|upgrade)",
    re.I,
)


def thumb_failed_is_upload_rate_limit(note: str) -> bool:
    """短時封面節流（非 quota）→ 批次可重試，勿逐支火警。"""
    return bool(_THUMB_UPLOAD_RATE_RE.search(note or ""))


def youtube_api_is_critical(err: BaseException | str) -> bool:
    s = str(err)
    compact = s.replace("_", "").replace(" ", "")
    if _QUOTA_RE.search(compact) or _QUOTA_RE.search(s):
        return True
    if _RATE_RE.search(s):
        return True
    if isinstance(err, BaseException):
        name = type(err).__name__
        if name in ("HttpError", "HttpAccessTokenRefreshError"):
            if "403" in s and "quota" in s.lower():
                return True
    return False


def openart_is_exhausted(err: BaseException | str) -> bool:
    return bool(_OPENART_EXHAUST_RE.search(str(err)))


def _edge_state_load() -> dict[str, Any]:
    if not _EDGE_STATE.is_file():
        return {}
    try:
        raw = json.loads(_EDGE_STATE.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except json.JSONDecodeError:
        return {}


def _edge_state_save(data: dict[str, Any]) -> None:
    data["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _EDGE_STATE.parent.mkdir(parents=True, exist_ok=True)
    _EDGE_STATE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _edge_allowed(bucket: str, fingerprint: str) -> bool:
    """僅 pipeline_status 週期脈衝用；即時失敗事件不經本函式。"""
    fp = (fingerprint or "")[:300]
    data = _edge_state_load()
    if data.get(bucket) == fp:
        return False
    data[bucket] = fp
    _edge_state_save(data)
    return True


def _slug_fire_dedup_blocked(slug: str) -> str | None:
    """窗內已有火警則回傳 prior fire_id；否則 None（可響）。"""
    slug = (slug or "").strip()
    if not slug or _SLUG_DEDUP_MIN <= 0:
        return None
    data = _edge_state_load()
    bucket = data.get("slug_fire")
    if not isinstance(bucket, dict):
        return None
    prev = bucket.get(slug)
    if not isinstance(prev, dict):
        return None
    try:
        prev_at = datetime.fromisoformat(str(prev.get("at") or "").replace("Z", "+00:00"))
        if prev_at.tzinfo is None:
            prev_at = prev_at.replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        return None
    age_s = (datetime.now(timezone.utc) - prev_at).total_seconds()
    if age_s < _SLUG_DEDUP_MIN * 60:
        return str(prev.get("id") or "") or "?"
    return None


def _slug_fire_dedup_record(slug: str, fire_id: str) -> None:
    slug = (slug or "").strip()
    if not slug or not fire_id:
        return
    data = _edge_state_load()
    bucket = data.get("slug_fire")
    if not isinstance(bucket, dict):
        bucket = {}
    bucket[slug] = {
        "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "id": fire_id,
    }
    data["slug_fire"] = bucket
    _edge_state_save(data)


def classify_event(
    action: str,
    note: str,
    payload: dict[str, Any] | None = None,
) -> str | None:
    """回傳火警 category；非火警回 None。"""
    act = (action or "").strip()
    if act == _FIRE_ACTION:
        return None
    note_s = (note or "").strip()
    if act == "thumb_failed" and thumb_failed_is_upload_rate_limit(note_s):
        return None
    if act in _ACTION_CATEGORY:
        return _ACTION_CATEGORY[act]
    if youtube_api_is_critical(note_s):
        return "youtube_api"
    if openart_is_exhausted(note_s):
        return "openart_credits"
    pl = payload if isinstance(payload, dict) else {}
    if act == "pipeline_status":
        mp = pl.get("mini_publish") if isinstance(pl.get("mini_publish"), dict) else {}
        warn = str(mp.get("warn") or "")
        if mp.get("stale") and warn:
            return "queue_stuck"
        fuel = pl.get("fuel") if isinstance(pl.get("fuel"), dict) else {}
        for b in fuel.get("blockers") or []:
            bs = str(b).strip()
            if not bs:
                continue
            if "OpenArt" in bs:
                return "openart_credits"
            if "Cursor" in bs or "週池" in bs:
                return "agent_fail"
            return "produce_blocked"
    if "無心跳" in note_s or ".queue_lock" in note_s:
        return "queue_stuck"
    if act == "preflight_online_gate" and youtube_api_is_critical(note_s):
        return "youtube_api"
    return None


def _steward_send(event_id: str) -> None:
    if not event_id:
        return
    try:
        subprocess.run(
            [
                sys.executable,
                str(SYSTEM / "notify_steward.py"),
                "--send",
                "--event-id",
                event_id,
            ],
            cwd=str(OUT),
            timeout=180,
            check=False,
        )
    except Exception as e:  # noqa: BLE001
        print(f"[fire_alert] WARN steward: {type(e).__name__}: {e}", flush=True)


def after_event_logged(ev: dict[str, Any]) -> None:
    """event_log 登記後唯一入口：火警則 fire_alarm 子事件 + 管家寄 PjM。"""
    action = str(ev.get("action") or "")
    if action == _FIRE_ACTION:
        if ev.get("notify"):
            _steward_send(str(ev.get("id") or ""))
        return

    note = str(ev.get("note") or "")
    payload = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    cat = classify_event(action, note, payload)
    if not cat:
        return

    if action == "pipeline_status":
        fp = f"{cat}:{note[:200]}"
        if not _edge_allowed(f"pipeline:{cat}", fp):
            return

    ref = str(ev.get("id") or "")
    slug = ev.get("slug")
    slug_s = (str(slug).strip() or None) if slug else None
    if slug_s:
        prior = _slug_fire_dedup_blocked(slug_s)
        if prior:
            print(
                f"[fire_alert] dedup skip slug={slug_s}←{action}｜ref={ref}"
                f"｜prior_fire={prior}｜window={_SLUG_DEDUP_MIN}m",
                flush=True,
            )
            return
    host = str(ev.get("host") or "host")
    cat_zh = {
        "queue_blocked": "佇列阻塞",
        "youtube_api": "YouTube API配額",
        "agent_fail": "無頭寫作",
        "openart_credits": "OpenArt",
        "queue_stuck": "佇列鎖",
        "intake_blocked": "入庫",
        "produce_blocked": "產線",
    }.get(cat, cat)
    flatten = "quota" in note.lower() or "配額" in note
    hint = "｜疑封面 API" if flatten and "upload" in note else ""
    fire_note = (
        f"火警｜{cat_zh}｜src={action}{hint}｜ref={ref}｜{note[:340]}"
    )

    from event_log import append_event  # noqa: WPS433

    fire_ev = append_event(
        host=host,
        action=_FIRE_ACTION,
        slug=slug_s,
        note=fire_note,
        notify=True,
        skip_fire_dispatch=True,
    )
    fire_id = str(fire_ev.get("id") or "")
    print(f"[fire_alert] {cat}←{action}｜fire_id={fire_id}｜ref={ref}", flush=True)
    if slug_s:
        _slug_fire_dedup_record(slug_s, fire_id)
    _steward_send(fire_id)


def scan_stale_queue_locks(*, out_root: Path | None = None) -> list[tuple[str, str]]:
    """queue[] 內 .queue_lock 逾時 → [(slug, detail)]（由產線脈衝登記事件，不直響）。"""
    root = (out_root or OUT).resolve()
    flash_ops = root / "ops" / "template" / "FLASH"
    if str(flash_ops) not in sys.path:
        sys.path.insert(0, str(flash_ops))
    try:
        from flash_manifest import load_catalog  # noqa: WPS433
    except Exception:
        return []
    import time as _time

    queue = list(load_catalog().get("queue") or [])
    now = _time.time()
    hits: list[tuple[str, str]] = []
    for slug in queue:
        if not isinstance(slug, str):
            continue
        lock = root / "goods" / "flash" / slug / ".queue_lock"
        if not lock.is_file():
            continue
        age_min = (now - lock.stat().st_mtime) / 60.0
        if age_min < _QUEUE_LOCK_STALE_MIN:
            continue
        try:
            body = lock.read_text(encoding="utf-8", errors="replace").strip()[:120]
        except OSError:
            body = "?"
        hits.append((slug, f".queue_lock {age_min:.0f}m≥{_QUEUE_LOCK_STALE_MIN}m｜{body}"))
    return hits


def log_stale_queue_locks(*, host: str) -> int:
    """產線管理：每把鎖各登一筆 queue_lock_stale（走紀錄工人→火警）。"""
    from catalog_report_emit import emit as record_emit  # noqa: WPS433

    n = 0
    for slug, detail in scan_stale_queue_locks():
        record_emit(
            host=host,
            action="queue_lock_stale",
            slug=slug,
            note=detail,
            refresh=False,
            notify=False,
        )
        n += 1
    return n