#!/usr/bin/env python3
"""外寄閘門（硬｜2026-11-21）：只有發信管家可打開。

硬：
  - **發信必經管家** `notify_steward.py --send --event-id …`（口令「管家出信」｜禁工人主動叫）
  - **禁** AI 直寄／設本閘／跑 mail_* 當入口
  - **禁** 產線工人（emit／queue／upload／mail_*）直 SMTP；mail_* 只給 dispatch 內建用
  - 唯 `notify_steward` 開 `steward_send_context` 後，`notify_dispatch` 才可外寄
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator

_ENV = "WORLDENS_MAIL_STEWARD_OK"


def send_allowed() -> bool:
    v = (os.environ.get(_ENV) or "").strip().lower()
    return v in ("1", "true", "yes", "on")


def require_send_allowed(*, who: str = "mail") -> None:
    if send_allowed():
        return
    raise RuntimeError(
        f"{who}：拒寄｜只有發信管家可外寄"
        f"（python3 ops/system/notify_steward.py --send --event-id <id>）"
    )


@contextmanager
def steward_send_context() -> Iterator[None]:
    """發信管家進入出信區段時使用。"""
    prev = os.environ.get(_ENV)
    os.environ[_ENV] = "1"
    try:
        yield
    finally:
        if prev is None:
            os.environ.pop(_ENV, None)
        else:
            os.environ[_ENV] = prev
