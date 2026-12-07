#!/usr/bin/env python3
"""**已廢**（2026-11-30）｜講稿作廢。請手改 audio 或覆寫 narration。"""
from __future__ import annotations

import sys


def main() -> int:
    print(
        "FAIL: flash_narration_discard 已廢（2026-11-30）｜禁作廢講稿工人；"
        "請手改 runs/…/audio",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())