#!/usr/bin/env python3
"""無頭 Cursor agent：終端進度＋token 摘要（選題／寫稿共用）。"""
from __future__ import annotations

import os
import sys
import time
from datetime import datetime
from pathlib import Path

_PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_PKG.parents[1] / "system"))
from cron_logs import cron_log_path  # noqa: E402

LOG = Path(os.environ.get("FLASH_AGENT_LOG") or cron_log_path("worldlens_auto_topic.log"))


def log(msg: str) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n"
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line)
    print(msg, flush=True)


def token_brief(usage) -> str:
    if usage is None:
        return "tokens=—"
    inp = int(getattr(usage, "input_tokens", 0) or 0)
    out = int(getattr(usage, "output_tokens", 0) or 0)
    total = int(getattr(usage, "total_tokens", 0) or 0) or (inp + out)
    est = (inp / 1_000_000) * 0.5 + (out / 1_000_000) * 2.5
    return f"tokens in={inp} out={out} total={total}｜牌價估≈${est:.3f}"


def cost_brief(agent_usage) -> str:
    if agent_usage is None:
        return ""
    cost = getattr(agent_usage, "cost", None)
    if cost is not None and getattr(cost, "charged_cents", None):
        cents = float(getattr(cost, "charged_cents", 0) or 0)
        if cents > 0:
            return f"｜SDK charged≈${cents / 100:.4f}"
    return ""


def run_agent_with_progress(agent, prompt: str, *, heartbeat_s: float = 45.0):
    """串流 run 事件＋心跳；回 RunResult。"""
    from cursor_sdk.types import SDKToolUseMessage  # noqa: WPS433

    started = time.monotonic()
    last_hb = started
    tools_seen: set[str] = set()
    run = agent.send(prompt)
    log(
        f"PROGRESS run_id={run.id or '—'} 已送出任務"
        "（composer-2.5 Standard｜關終端≠取消）"
    )
    for _event in run:
        msg = _event.sdk_message
        if isinstance(msg, SDKToolUseMessage):
            name = (msg.name or "tool").strip()
            if msg.status == "running" and name not in tools_seen:
                tools_seen.add(name)
                log(f"PROGRESS → {name}")
            elif msg.status == "error":
                log(f"PROGRESS ! {name} error")
        elif msg is not None and getattr(msg, "type", "") == "usage":
            u = getattr(msg, "usage", None)
            if u is not None:
                log(f"PROGRESS {token_brief(u)}")
        now = time.monotonic()
        if now - last_hb >= heartbeat_s:
            u = run.usage
            extra = f"｜{token_brief(u)}" if u else ""
            log(
                f"HEARTBEAT {int(now - started)}s status={run.status}{extra}"
            )
            last_hb = now
    return run.wait()


def close_agent_with_usage(agent) -> None:
    if agent is None:
        return
    try:
        usage = agent.get_usage()
        log(f"USAGE {token_brief(usage.usage)}{cost_brief(usage)}")
    except Exception as uerr:  # noqa: BLE001
        msg = str(uerr)
        if "feature_unavailable" in msg:
            log(
                "USAGE 略過：Cursor SDK get_usage 未開通此帳號"
                "（非失敗；上方 PROGRESS tokens 仍有效）"
            )
        else:
            log(f"USAGE SKIP: {type(uerr).__name__}: {uerr}")
    try:
        agent.close()
    except Exception:  # noqa: BLE001
        pass