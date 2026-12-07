#!/usr/bin/env python3
"""**已廢**（2026-11-30）｜在製候選廢止。請 K00 開產品或手改 catalog／run。"""
from __future__ import annotations

import sys


def main() -> int:
    print(
        "FAIL: flash_topic_discard 已廢（2026-11-30）｜禁候選廢；"
        "請手改產品樹或刪 run 目錄",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())