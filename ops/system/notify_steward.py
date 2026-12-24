#!/usr/bin/env python3
"""發信管家（硬｜2026-11-22｜唯一外寄入口）。

流程：
  產線動作 → `event_log`（只 insert｜保留 kind／role／channels）
  → **本管家** 才准外寄 → `notify_dispatch`（讀 log 發角色）

硬｜2026-11-22：
  - 人說「做完某事→給某人通知」＝工人完工 → 登記事件 → 管家寄**剛登記 id**
  - 預設產線**只登記**；未點名通知＝不寄
  - 管家只寄明確 `--event-id`（可多筆／可重發）；禁裸 `--send`／禁 pending 批次
  - 叫法：口令「管家出信」或本輪明確通知時 emit `--steward-send`（只轉剛登記 id）

禁：mail_*／notify_dispatch 單獨當出信入口；禁無 event-id 清佇列。

用法：
  python3 ops/notify_steward.py                 # 同 --list：列近筆可寄 id
  python3 ops/notify_steward.py --list          # 列 notify=true 近筆（可重發）
  python3 ops/notify_steward.py --send --event-id <id> [<id>…]
  python3 ops/notify_steward.py --send --event-id <id> --dry-run
  python3 ops/notify_steward.py --send --event-id <id> --mute
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from _paths import SYSTEM, OPS, OUT  # noqa: E402
from _paths import setup; setup()

from event_log import list_pending  # noqa: E402
from mail_gate import steward_send_context  # noqa: E402


def show_list(*, limit: int = 100) -> int:
    rows = list_pending(limit=limit)
    print(f"發信管家｜可寄／可重發 n={len(rows)}（正本＝runs/event_log｜非佇列）")
    if not rows:
        print("（近筆無 notify=true｜產線只寫 log；要寄須 --send --event-id）")
        return 0
    print("| id | kind→role | channels | action | slug |")
    print("|---|---|---|---|---|")
    for ev in rows:
        ch = ev.get("channels") or (ev.get("route") or {}).get("channels") or []
        ch_s = "＋".join(str(x) for x in ch) if isinstance(ch, list) else str(ch)
        print(
            f"| `{ev.get('id')}` | **{ev.get('kind')}**→{ev.get('role')} | "
            f"{ch_s or '—'} | {ev.get('action')} | {ev.get('slug') or '—'} |"
        )
    print("")
    print(
        "出信（必帶 id｜可重發）："
        "`python3 ops/notify_steward.py --send --event-id <id>`"
    )
    return len(rows)


def send(
    *,
    event_ids: list[str],
    dry_run: bool = False,
    mute: bool = False,
) -> int:
    from notify_dispatch import process_events  # noqa: WPS433

    ids = [x.strip() for x in event_ids if (x or "").strip()]
    if not ids:
        print(
            "[notify_steward] 拒｜出信必須明確 --event-id"
            "（禁裸 --send／禁 pending 批次）",
            flush=True,
        )
        return 2
    print(
        f"[notify_steward] 開閘出信｜ids={len(ids)}"
        f"{'｜dry-run' if dry_run else ''}"
        f"{'｜mute' if mute else ''}",
        flush=True,
    )
    with steward_send_context():
        return process_events(
            event_ids=ids,
            dry_run=dry_run,
            mute=mute,
            allow_send=True,
            allow_resend=True,
        )


def main() -> int:
    ap = argparse.ArgumentParser(
        description="發信管家｜唯一外寄入口（須明確 event-id｜可重發）"
    )
    ap.add_argument(
        "--list",
        action="store_true",
        help="列近筆可寄／可重發 id（同預設／舊 --pending）",
    )
    ap.add_argument(
        "--pending",
        action="store_true",
        help="舊名＝--list（無佇列；只列可指定的 id）",
    )
    ap.add_argument(
        "--send",
        action="store_true",
        help="外寄｜硬：必須同時給 --event-id",
    )
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--mute", action="store_true", help="走流程但不寄")
    ap.add_argument(
        "--event-id",
        action="append",
        default=[],
        help="要寄的 event id（可重複本旗標多筆；可重發）",
    )
    ap.add_argument("--pending-limit", type=int, default=100)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.send:
        # 亦接受逗號分隔單旗：--event-id a,b
        raw: list[str] = []
        for item in args.event_id or []:
            raw.extend(p for p in str(item).split(",") if p.strip())
        rc_or_n = send(
            event_ids=raw,
            dry_run=args.dry_run,
            mute=args.mute,
        )
        if rc_or_n == 2 and not raw:
            return 2
        print(f"[notify_steward] done｜processed={rc_or_n}", flush=True)
        return 0 if rc_or_n >= 0 else 1

    # 預設／--list／--pending：只列，不寄
    if args.json:
        rows = list_pending(limit=args.pending_limit)
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0
    show_list(limit=args.pending_limit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
