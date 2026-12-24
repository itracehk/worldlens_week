#!/usr/bin/env python3
"""**已廢**（2026-11-30）｜候選復活。請手改 catalog stage／lifecycle。"""
from __future__ import annotations

import sys


def main() -> int:
    print(
        "FAIL: flash_topic_revive 已廢（2026-11-30）｜禁候選復活；"
        "請手改 WEEK_CATALOG",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())