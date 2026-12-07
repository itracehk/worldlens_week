#!/usr/bin/env python3
"""DEPRECATED 2026-11-26 — 概念作廢。

正本：runs/CHANNEL_CATALOG.json｜upload_config｜runs/UPLOAD_CATALOG.json
狀態：python3 ops/system/channel_registry.py --check
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from _paths import OPS, OUT  # noqa: E402

_MSG = (
    "dep_env 已廢｜請用 channel_registry --check、upload_config、UPLOAD_CATALOG。\n"
)


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    print(_MSG, file=sys.stderr, end="")
    cmd = [sys.executable, str(OPS / "system" / "channel_registry.py"), "--check"]
    return subprocess.call(cmd, cwd=str(OUT))


if __name__ == "__main__":
    raise SystemExit(main())