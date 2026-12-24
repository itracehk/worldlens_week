#!/usr/bin/env python3
"""事件 log DB（append-only｜2026-11-21）。

正本目錄：`runs/event_log/`
  - `events.jsonl`     事件（只能追加，禁改舊行）
  - `deliveries.jsonl` 出信結果（只能追加；不回寫 events）
  - `cursor.json`      出信工人游標（可变狀態，≠ log 本體）

硬：
  - **事件 DB 寫入正本**＝`catalog_report_emit.emit`（紀錄工人｜全系統）；本檔 `append_event`＝儲存層（僅紀錄工人／火警子事件／`--append` 除錯）
  - **全部通知路由** → 只 insert 本 log（保留 kind／role／channels／payload）
  - 產線 **預設不寄 email**；要寄時才 `notify_dispatch` 從 DB 取出待寄筆發送
  - **例外硬：** 全部產品上載 privacy=public → `catalog_report_emit` 內建管家寄 PM
  - `notify=true`＝待寄候選（白名單 kind）；`false`＝純備查
  - 禁 UPDATE／刪改 events／deliveries 舊列；工人禁直寄角色

用法：
  python3 ops/event_log.py --append --host MBP --action topic_lock --slug … --note …
  python3 ops/event_log.py --tail 20
  python3 ops/event_log.py --pending   # 列可寄／可重發（notify=true 近筆｜無佇列）
  python3 ops/event_log.py --show-cursor
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from _paths import SYSTEM, OPS, OUT  # noqa: E402
LOG_DIR = OUT / "runs" / "event_log"
EVENTS = LOG_DIR / "events.jsonl"
DELIVERIES = LOG_DIR / "deliveries.jsonl"
CURSOR = LOG_DIR / "cursor.json"

# 仍入 log、但預設不發 email 的 action（雜訊）
NO_NOTIFY_ACTIONS = frozenset(
    {
        "queue_done",
        "update",  # 管家「同步線上數據」→ 只備查
        "update_offline",
        "product_prompt_backup",
        "product_prompt_restore",
        "product_prompt_diff",
        "entity_backup",
        "entity_restore",
        "entity_diff",
        # pipeline_status＝產線管理｜硬每次 notify=true→管家寄 PjM（工人顯式帶）
    }
)

# email 白名單（kind）：不在此＝只 log 不寄（解決信箱太亂）
# portrait／ops／報表類 → 查 log，不逐筆信
NOTIFY_KINDS = frozenset(
    {
        "upload",
        "product",
        "ops",
    }
)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _ensure_dir() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)


def _slug_bit(slug: str | None) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "", (slug or "")[:40])
    return s or "noslug"


def new_event_id(*, host: str, action: str, slug: str | None) -> str:
    # 可排序＋夠獨特；不用改舊列
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    ms = f"{int(time.time() * 1000) % 1000:03d}"
    h = re.sub(r"[^a-zA-Z0-9_-]+", "", (host or "host"))[:16] or "host"
    a = re.sub(r"[^a-zA-Z0-9_-]+", "", (action or "act"))[:32] or "act"
    return f"{ts}{ms}_{h}_{a}_{_slug_bit(slug)}"


def _lock_append(path: Path, line: str) -> None:
    """追加一行；盡量用 flock（macOS／Linux）。"""
    _ensure_dir()
    raw = (line.rstrip("\n") + "\n").encode("utf-8")
    with path.open("a", encoding="utf-8") as f:
        try:
            import fcntl  # type: ignore

            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            f.write(raw.decode("utf-8"))
            f.flush()
            os.fsync(f.fileno())
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        except Exception:
            f.write(raw.decode("utf-8"))
            f.flush()


def resolve_kind_role(action: str) -> tuple[str, str]:
    from _paths import setup; setup()
    from product_owners import owner_for_action  # noqa: WPS433

    kind, role = owner_for_action(action)
    if kind == "retired":
        return "log", ""
    return kind, role


def _role_channels(role: str) -> list[str]:
    try:
        from product_owners import load_roles_block  # noqa: WPS433

        items = (load_roles_block(persist_if_seed=False).get("items") or {})
        meta = items.get(role) if isinstance(items.get(role), dict) else {}
        ch = meta.get("channels") or []
        return [str(x) for x in ch] if isinstance(ch, list) else []
    except Exception:
        return []


def snapshot_for_slug(slug: str | None) -> dict[str, Any]:
    """通知用快照（寫入 event.payload；出信優先讀此）。"""
    if not slug:
        return {}
    try:
        from catalog_report_emit import _slug_snapshot  # noqa: WPS433

        return _slug_snapshot(slug)
    except Exception as e:  # noqa: BLE001
        return {"snapshot_error": f"{type(e).__name__}: {e}"}


def delivered_ok_ids() -> set[str]:
    """已有 status=ok 的 event_id（出信成功過）。"""
    out: set[str] = set()
    if not DELIVERIES.is_file():
        return out
    with DELIVERIES.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict) and row.get("status") == "ok" and row.get("event_id"):
                out.add(str(row["event_id"]))
    return out


def append_event(
    *,
    host: str,
    action: str,
    slug: str | None = None,
    note: str = "",
    payload: dict[str, Any] | None = None,
    notify: bool | None = None,
    event_id: str | None = None,
    skip_fire_dispatch: bool = False,
) -> dict[str, Any]:
    """Insert-only：追加一筆（含通知路由）；預設不寄信。"""
    host = (host or "").strip() or "unknown"
    action = (action or "").strip()
    if not action:
        raise ValueError("action required")
    slug_s = (slug or "").strip() or None
    note_s = (note or "").strip()

    try:
        kind, role = resolve_kind_role(action)
    except Exception as e:  # noqa: BLE001
        kind, role = "ops", "pjm"
        note_s = (note_s + f"｜owner_map:{type(e).__name__}").strip("｜")

    channels = _role_channels(role)
    if notify is None:
        do_notify = (
            action not in NO_NOTIFY_ACTIONS and kind in NOTIFY_KINDS
        )
    else:
        do_notify = bool(notify)

    snap = payload if isinstance(payload, dict) else snapshot_for_slug(slug_s)
    eid = event_id or new_event_id(host=host, action=action, slug=slug_s)
    # 路由資訊完整保留（之後出信才用）
    route = {
        "kind": kind,
        "role": role,
        "channels": channels or ["email"],
        "email_candidate": do_notify,
    }
    event: dict[str, Any] = {
        "id": eid,
        "at": _now(),
        "host": host,
        "action": action,
        "kind": kind,
        "role": role,
        "channels": route["channels"],
        "route": route,
        "slug": slug_s,
        "note": note_s or None,
        "notify": do_notify,
        "payload": snap or {},
    }
    _lock_append(EVENTS, json.dumps(event, ensure_ascii=False))
    print(
        f"[event_log] +{eid}｜{host}/{action}→{kind}/{role}"
        f"{'｜'+slug_s if slug_s else ''}｜pending={do_notify}",
        file=sys.stderr,
        flush=True,
    )
    if not skip_fire_dispatch:
        try:
            from ops_fire_alert import after_event_logged  # noqa: WPS433

            after_event_logged(event)
        except Exception as fe:  # noqa: BLE001
            print(
                f"[event_log] WARN fire_dispatch: {type(fe).__name__}: {fe}",
                file=sys.stderr,
                flush=True,
            )
    return event


def list_pending(*, limit: int = 50) -> list[dict[str, Any]]:
    """可寄清單（非佇列｜2026-11-22）：notify=true 近筆，供管家指定 --event-id。

    硬：不依 delivery 過濾（可重發）；禁當「待寄批次」一次清空。
    """
    buf: list[dict[str, Any]] = []
    for ev in iter_events(after_id=None):
        if not ev.get("notify"):
            continue
        eid = str(ev.get("id") or "")
        if not eid:
            continue
        buf.append(ev)
    n = max(1, int(limit))
    return buf[-n:]


def append_delivery(
    *,
    event_id: str,
    role: str,
    kind: str,
    channel: str,
    status: str,
    detail: str = "",
) -> dict[str, Any]:
    """Insert-only：出信結果（不回寫 events）。"""
    row = {
        "at": _now(),
        "event_id": event_id,
        "role": role,
        "kind": kind,
        "channel": channel,
        "status": status,
        "detail": (detail or "")[:500] or None,
    }
    _lock_append(DELIVERIES, json.dumps(row, ensure_ascii=False))
    return row


def iter_events(*, after_id: str | None = None) -> Iterator[dict[str, Any]]:
    """依檔案順序讀 events；after_id 之後才 yield（該 id 本身不 yield）。"""
    if not EVENTS.is_file():
        return
    seen = after_id is None
    with EVENTS.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(ev, dict):
                continue
            eid = str(ev.get("id") or "")
            if not seen:
                if eid == after_id:
                    seen = True
                continue
            yield ev


def load_cursor() -> dict[str, Any]:
    if not CURSOR.is_file():
        return {"last_event_id": None, "updated_at": None}
    try:
        data = json.loads(CURSOR.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {"last_event_id": None}
    except json.JSONDecodeError:
        return {"last_event_id": None, "updated_at": None}


def save_cursor(last_event_id: str | None) -> None:
    """游標可改（≠ log）。"""
    _ensure_dir()
    CURSOR.write_text(
        json.dumps(
            {"last_event_id": last_event_id, "updated_at": _now()},
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def tail_events(n: int = 20) -> list[dict[str, Any]]:
    if not EVENTS.is_file():
        return []
    lines = EVENTS.read_text(encoding="utf-8", errors="replace").splitlines()
    out: list[dict[str, Any]] = []
    for line in lines[-max(1, n) :]:
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(ev, dict):
            out.append(ev)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="event_log append-only DB")
    ap.add_argument("--append", action="store_true")
    ap.add_argument("--host", default="MBP")
    ap.add_argument("--action", default="")
    ap.add_argument("--slug", default="")
    ap.add_argument("--note", default="")
    ap.add_argument("--no-notify", action="store_true", help="入 log 但不算出信候選")
    ap.add_argument("--tail", type=int, default=0)
    ap.add_argument(
        "--pending",
        action="store_true",
        help="列可寄／可重發（notify=true 近筆｜無 pending 佇列）",
    )
    ap.add_argument("--pending-limit", type=int, default=50)
    ap.add_argument("--show-cursor", action="store_true")
    args = ap.parse_args()

    if args.show_cursor:
        print(json.dumps(load_cursor(), ensure_ascii=False, indent=2))
        return 0
    if args.pending:
        rows = list_pending(limit=args.pending_limit)
        print(
            f"可寄 n={len(rows)}（須指定 id："
            f"python3 ops/notify_steward.py --send --event-id <id>）"
        )
        for ev in rows:
            print(
                f"| {ev.get('id')} | {ev.get('kind')}→{ev.get('role')} | "
                f"{ev.get('action')} | {ev.get('slug') or '—'} |"
            )
        return 0
    if args.tail:
        for ev in tail_events(args.tail):
            print(json.dumps(ev, ensure_ascii=False))
        return 0
    if args.append:
        if not args.action.strip():
            raise SystemExit("--action required with --append")
        sys.path.insert(0, str(SYSTEM))
        from catalog_report_emit import emit as record_emit  # noqa: WPS433

        rec = record_emit(
            host=args.host,
            action=args.action.strip(),
            slug=args.slug.strip() or None,
            note=args.note,
            refresh=False,
            notify=False if args.no_notify else None,
        )
        eid = rec.get("event_id") or (rec.get("after") or {}).get("event_id")
        print(
            json.dumps(
                {"id": eid, "via": "catalog_report_emit", "action": args.action.strip()},
                ensure_ascii=False,
            )
        )
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
