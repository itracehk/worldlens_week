#!/usr/bin/env python3
"""機殼轉發｜正本＝ops/template/WEEK/cron/flash_auto_topic_agent.py"""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

_REAL = Path(__file__).resolve().parent.parent / "template" / "FLASH" / "cron" / "flash_auto_topic_agent.py"
sys.argv[0] = str(_REAL)
runpy.run_path(str(_REAL), run_name="__main__")
