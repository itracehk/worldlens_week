#!/usr/bin/env python3
"""OPS 系統路徑引導：system＋產品包進 sys.path。"""
from __future__ import annotations

import sys
from pathlib import Path

SYSTEM = Path(__file__).resolve().parent
OPS = SYSTEM.parent
OUT = OPS.parent


def setup() -> tuple[Path, Path, Path]:
    for p in (
        SYSTEM,
        OPS / "template" / "FLASH",
        OPS / "template" / "WEEK",
        OPS / "template" / "PORTABLE",
        OPS,
    ):
        s = str(p)
        if p.is_dir() and s not in sys.path:
            sys.path.insert(0, s)
    return SYSTEM, OPS, OUT


SYSTEM, OPS, OUT = setup()
