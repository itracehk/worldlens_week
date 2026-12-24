#!/usr/bin/env python3
"""主機原子對帳：只讀本機 host_id／hostname／legacy 槽顯示。不讀 CHANNEL／產品庫。"""
from __future__ import annotations

import argparse
import os
import socket
import sys
from pathlib import Path

from host_local_store import path_host_id, path_host_nickname  # noqa: E402

_SLOTS = frozenset({"A", "B"})
_ALIASES = {"a": "A", "b": "B", "dev": "A", "prod": "B", "mbp": "A", "mini": "B"}


def normalize_slot(raw: str) -> str | None:
    s = (raw or "").strip()
    if not s:
        return None
    u = s.upper()
    if u in _SLOTS:
        return u
    return _ALIASES.get(s.lower())


def infer_host_slot() -> tuple[str, str] | None:
    """僅 O20／人眼 legacy 顯示；禁用於 secrets／上載路由。"""
    wh = (os.environ.get("WORLDLENS_HOST") or "").strip().upper()
    if wh in ("MINI", "MINI_2014", "B", "PROD"):
        return "B", "env:WORLDLENS_HOST"
    if wh in ("MBP", "A", "DEV"):
        return "A", "env:WORLDLENS_HOST"
    try:
        hn = socket.gethostname().lower()
    except OSError:
        hn = ""
    if "mini" in hn or hn in ("llm",) or hn.startswith("itrace-mm"):
        return "B", f"推斷｜hostname→B（{hn or '?'}）"
    if hn:
        return "A", f"推斷｜hostname→A（{hn}）"
    return None


def print_host_self_check() -> int:
    wh = (os.environ.get("WORLDLENS_HOST") or "").strip().upper() or "（未設）"
    try:
        hn = socket.gethostname()
    except OSError:
        hn = "?"
    fp_id = path_host_id()
    host_id = fp_id.read_text(encoding="utf-8").strip() if fp_id.is_file() else ""
    fp_nick = path_host_nickname()
    nick = fp_nick.read_text(encoding="utf-8").strip() if fp_nick.is_file() else ""
    slot = infer_host_slot()
    slot_s = f"{slot[0]}｜{slot[1]}" if slot else "（未推斷）"

    print("主機原子｜只管本機（不讀頻道／產品庫）")
    print(f"  hostname={hn}")
    print(f"  WORLDLENS_HOST={wh}  # 可選；cron 見 ops/cron/_host_out_env.sh")
    print(f"  legacy 槽顯示={slot_s}  # 非環境切換")
    if host_id:
        print(f"  host_id={host_id}")
        if nick:
            print(f"  nickname={nick}")
    else:
        print("  host_id=（未登記）→ python3 ops/system/host_registry.py --register")
    print("  定時正本=ops/host/<host_id>/HOST_JOBS.conf")
    print("  頻道對帳=口令 O19（頻道原子）；全景=產線管理")
    return 0 if host_id else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="主機原子本機對帳")
    ap.add_argument(
        "--parallel",
        action="store_true",
        help="印本機 host 狀態（舊名本機並行；不呼叫 channel_registry）",
    )
    args = ap.parse_args()
    if not args.parallel:
        ap.print_help()
        return 0
    return print_host_self_check()


if __name__ == "__main__":
    raise SystemExit(main())