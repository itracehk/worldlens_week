#!/usr/bin/env python3
"""讀 MINI_PIPELINE_STATUS_SCHEDULE.conf → 重寫產線管理 snippet。"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from cron_conf_util import load_kv_conf

CONF_NAME = "MINI_PIPELINE_STATUS_SCHEDULE.conf"
DEFAULT_MINUTE = 15


def _validate_hour_field(h: str) -> str:
    h = (h or "*").strip()
    if h == "*":
        return h
    if not re.fullmatch(r"[\d*,\-/]+", h):
        raise ValueError(f"cron_hour 非法（得 {h!r}）")
    return h


def load_schedule(root: Path) -> tuple[int, str]:
    kv = load_kv_conf(root / "ops" / "cron" / CONF_NAME)
    raw = kv.get("minute_of_hour") or str(DEFAULT_MINUTE)
    try:
        minute = int(raw)
    except ValueError as e:
        raise ValueError(f"minute_of_hour 須整數（得 {raw!r}）") from e
    if not (0 <= minute <= 59):
        raise ValueError(f"minute_of_hour 須 0–59（得 {minute}）")
    hour = _validate_hour_field(kv.get("cron_hour") or "*")
    return minute, hour


def apply_snippet(root: Path, minute: int, hour: str) -> None:
    cron_expr = f"{minute} {hour} * * *"
    snip = root / "ops" / "cron" / "MINI_PIPELINE_STATUS_CRONTAB.snippet"
    head = f"""# Worldlens｜產線管理定時（當前 OUT）｜{cron_expr}
# 正本時刻：ops/cron/{CONF_NAME}
# 入口：ops/cron/mini_pipeline_status_cron.sh
# 軟停：ops/cron/MINI_PIPELINE_STATUS.off；開＝cron_mini_pipeline_on.sh
#
"""
    line = (
        f"{cron_expr} /bin/bash -lc '__OUT_LINK__/ops/cron/mini_pipeline_status_cron.sh'"
    )
    snip.write_text(head + line + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=f"產線管理 cron（{CONF_NAME}）")
    ap.add_argument("--out-root", type=Path, default=None)
    ap.add_argument("--apply-snippets", action="store_true")
    ap.add_argument("--print", action="store_true")
    args = ap.parse_args()
    root = args.out_root or Path(__file__).resolve().parent.parent.parent
    try:
        minute, hour = load_schedule(root)
    except ValueError as e:
        print(f"ERR: {e}", file=sys.stderr)
        return 2
    if args.apply_snippets:
        apply_snippet(root, minute, hour)
    if args.print or not args.apply_snippets:
        print(f"conf=ops/cron/{CONF_NAME}")
        print(f"minute_of_hour={minute}")
        print(f"cron_hour={hour}")
        print(f"expr={minute} {hour} * * *")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())