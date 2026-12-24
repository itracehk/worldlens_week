#!/usr/bin/env python3
"""Cron 日誌路徑（正本 OUT/cronlogs/）。"""
from __future__ import annotations

from pathlib import Path

from _paths import OUT  # noqa: E402


def cron_log_path(name: str) -> Path:
    d = OUT / "cronlogs"
    d.mkdir(parents=True, exist_ok=True)
    return d / name


def cron_log_shell_ref(name: str) -> str:
    """crontab 用：$OUT_ROOT/cronlogs/…"""
    return f'"$OUT_ROOT/cronlogs/{name}"'