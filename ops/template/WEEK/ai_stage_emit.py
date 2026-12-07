#!/usr/bin/env python3
"""AI 燒腦段收尾工人（選題／寫稿｜2026-11-19｜log 閘門 2026-11-21）。

硬：Agent 燒 token 做「選題」或「寫文稿」→ **立刻**本工人 emit。
禁只寫 TOPIC／narration 檔卻不報。

硬｜通知閘門：
  - 本工人 **只** emit → `event_log`（保留 kind／role）
  - **narration**：另寫庫 `narration_archive` 副本（每寫一稿必留；**禁**自動寄 PM 文稿信）
  - 外寄唯口令「管家出信」→ `notify_steward --send --event-id …`
  - **禁**在此直接寄 PM；**禁**主動叫管家

用法：
  K01：`flash_topic_register --studio-title …` → `ai_stage_emit --stage topic --slug …`
  （廢 `TOPIC_CANDIDATES.md`；正本＝`WEEK_CATALOG.items[].lifecycle`）
  K02 快訊選題過：**已廢**（禁 --lock）
  python3 ops/ai_stage_emit.py --stage topic --slug 2026-11-19_celeb-… \\
    --note "鎖 #1｜刀：…"
  python3 ops/ai_stage_emit.py --stage narration --slug 2026-11-19_celeb-… \\
    --note "narration_v2_hormone.txt｜約Ns"
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
OPS = PKG.parents[1]
OUT = PKG.parents[2]
import sys
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OPS / "system"))
sys.path.insert(0, str(OPS))
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OPS))

STAGE_ACTION = {
    "topic": "topic_candidates",
    "narration": "narration_write",
}


def main() -> None:
    ap = argparse.ArgumentParser(description="選題／寫稿燒 token 後必 emit→log")
    ap.add_argument(
        "--stage",
        required=True,
        choices=tuple(STAGE_ACTION),
        help="topic＝選題鎖題；narration＝寫文稿",
    )
    ap.add_argument("--slug", default="", help="集 slug（K01/K02 必填）")
    ap.add_argument("--studio-title", default="", help="K01 僅 register 用（或先跑 flash_topic_register）")
    ap.add_argument(
        "--lock",
        action="store_true",
        help="已廢｜K02 鎖題",
    )
    ap.add_argument("--note", default="", help="刀／檔名／字數等可追蹤摘要")
    ap.add_argument(
        "--no-refresh",
        action="store_true",
        help="只寫 log／CHANGES，不重寫分眾 HTML",
    )
    ap.add_argument(
        "--dispatch",
        action="store_true",
        help="已廢｜禁主動出信（只登記；要寄＝管家出信）",
    )
    # 舊旗標相容（預設已不寄）
    ap.add_argument(
        "--no-pm-mail",
        action="store_true",
        help="相容舊名（可忽略；預設不寄）",
    )
    ap.add_argument(
        "--no-dispatch",
        action="store_true",
        help="相容舊名（可忽略；預設不寄）",
    )
    args = ap.parse_args()

    from catalog_report_emit import emit as report_emit  # noqa: WPS433

    slug = (args.slug or "").strip() or None
    note = (args.note or "").strip()
    if not note:
        note = f"ai_stage={args.stage}"
    if args.stage == "topic":
        if args.lock:
            print(
                "FAIL: K02 快訊選題過已廢｜禁鎖題／禁寄選題 PM；"
                "K00 即完整產品｜要通知 PM 請「管家出信」旁路",
                file=sys.stderr,
            )
            sys.exit(2)
        else:
            action = "topic_candidates"
            if not slug:
                st = (args.studio_title or "").strip()
                if st:
                    from flash_topic_register import register_topic_product  # noqa: WPS433

                    slug = register_topic_product(studio_title=st, note=note)
                else:
                    print(
                        "FAIL: K01 須先有 slug（flash_topic_register --studio-title …）",
                        file=sys.stderr,
                    )
                    sys.exit(2)
    else:
        action = STAGE_ACTION[args.stage]
        if not slug:
            print("FAIL: narration 須 --slug（產品ID）", file=sys.stderr)
            sys.exit(2)
        from flash_manifest import apply_narration_write_snapshot  # noqa: WPS433

        apply_narration_write_snapshot(slug, note=note)
    _ = args.no_pm_mail
    _ = args.no_dispatch
    report_emit(
        host="MBP",
        action=action,
        slug=slug,
        note=note,
        refresh=not args.no_refresh,
        dispatch=bool(args.dispatch),
    )
    print(
        f"OK ai_stage_emit: {action}｜slug={slug or '—'}｜note={note[:120]}"
        f"｜via event_log",
        flush=True,
    )


if __name__ == "__main__":
    main()
