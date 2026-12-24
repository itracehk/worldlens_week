#!/usr/bin/env python3
"""無頭寫作 AI 選模：OPS_CATALOG rate_card + 環境變數覆寫（硬｜2026-11-30）。

環境變數（皆可選）：
  WORLDLENS_FACTORY_MODEL_ID  — 覆寫 model id（預設 rate_card.factory_ai.write_headless.model_id）
  WORLDLENS_FACTORY_FAST      — 1|true|on 開 Fast（僅 composer-2.5 variant；預設關）
  WORLDLENS_FACTORY_API_KEY   — 覆寫 SDK 金鑰（優先於 CURSOR_API_KEY／secrets 檔）

正本單價／敘述：runs/OPS_CATALOG.json → commands.rate_card.factory_ai.write_headless
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from _paths import OUT

CATALOG_PATH = OUT / "runs" / "OPS_CATALOG.json"
AGENT_REL = "ops/template/WEEK/cron/flash_auto_topic_agent.py"

ENV_MODEL = "WORLDLENS_FACTORY_MODEL_ID"
ENV_FAST = "WORLDLENS_FACTORY_FAST"
ENV_API_KEY = "WORLDLENS_FACTORY_API_KEY"


def _parse_bool(raw: str, *, default: bool) -> bool:
    v = (raw or "").strip().lower()
    if not v:
        return default
    if v in ("1", "true", "yes", "on"):
        return True
    if v in ("0", "false", "no", "off"):
        return False
    return default


def load_write_headless_catalog(out: Path | None = None) -> dict[str, Any]:
    root = out or OUT
    path = root / "runs" / "OPS_CATALOG.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    rc = data.get("commands", {}).get("rate_card") if isinstance(data.get("commands"), dict) else {}
    if not isinstance(rc, dict):
        rc = data.get("rate_card") if isinstance(data.get("rate_card"), dict) else {}
    fa = rc.get("factory_ai") if isinstance(rc.get("factory_ai"), dict) else {}
    wh = fa.get("write_headless") if isinstance(fa.get("write_headless"), dict) else {}
    return wh


def effective_factory_model(out: Path | None = None) -> dict[str, Any]:
    """合併庫預設與環境變數；回傳生效的 model_id／fast／來源標記。"""
    wh = load_write_headless_catalog(out)
    model_id = (os.environ.get(ENV_MODEL) or "").strip() or str(wh.get("model_id") or "composer-2.5")
    fast_default = bool(wh.get("fast")) if "fast" in wh else False
    fast = _parse_bool(os.environ.get(ENV_FAST, ""), default=fast_default)
    env_model = bool((os.environ.get(ENV_MODEL) or "").strip())
    env_fast = bool((os.environ.get(ENV_FAST) or "").strip())
    return {
        "model_id": model_id,
        "fast": fast,
        "label": str(wh.get("label") or model_id),
        "env_model": env_model,
        "env_fast": env_fast,
        "agent_source": str(wh.get("agent_source") or AGENT_REL),
    }


def factory_api_key_from_env() -> str:
    return (os.environ.get(ENV_API_KEY) or "").strip()


def model_log_line(cfg: dict[str, Any]) -> str:
    mid = cfg.get("model_id") or "?"
    if mid == "composer-2.5":
        return f"model={mid} fast={'on' if cfg.get('fast') else 'off'}"
    src = "env" if cfg.get("env_model") else "catalog"
    return f"model={mid} src={src}"


def build_model_selection(cfg: dict[str, Any], *, ModelSelection: Any, ModelParameterValue: Any) -> Any:
    """組 Cursor SDK ModelSelection；composer-2.5 必帶 fast param（禁裸字串預設 Fast）。"""
    model_id = str(cfg.get("model_id") or "composer-2.5")
    fast = bool(cfg.get("fast"))
    if model_id == "composer-2.5":
        return ModelSelection(
            id="composer-2.5",
            params=(ModelParameterValue(id="fast", value="true" if fast else "false"),),
        )
    params: tuple[Any, ...] = ()
    if fast and model_id.startswith("composer"):
        params = (ModelParameterValue(id="fast", value="true"),)
    if params:
        return ModelSelection(id=model_id, params=params)
    return ModelSelection(id=model_id)


def headless_model_safe(cfg: dict[str, Any] | None = None) -> bool:
    """產線燃料區：composer-2.5 須 fast=false；其他 model 視為已脫離 Fast 漏洞面。"""
    c = cfg or effective_factory_model()
    mid = str(c.get("model_id") or "")
    if mid == "composer-2.5":
        return not bool(c.get("fast"))
    return True


def verify_headless_model_lock(out: Path | None = None) -> tuple[bool, str]:
    """給 verify_composer_standard.sh 用：源碼須走 factory_ai_model，且生效配置安全。"""
    root = out or OUT
    agent = root / AGENT_REL
    if not agent.is_file():
        return False, f"FAIL_SRC: 缺 {AGENT_REL}"
    try:
        text = agent.read_text(encoding="utf-8")
    except OSError as err:
        return False, f"FAIL_SRC: 讀 agent：{err}"
    if "factory_ai_model" not in text or "build_model_selection" not in text:
        return False, "FAIL_SRC: agent 未經 factory_ai_model（Fast 漏洞風險）"
    cfg = effective_factory_model(root)
    line = model_log_line(cfg)
    if not headless_model_safe(cfg):
        return (
            False,
            f"FAIL_CFG: {line}｜composer-2.5 禁 Fast（改 {ENV_FAST}=0 或換 model）",
        )
    if cfg.get("env_model") or cfg.get("env_fast"):
        return True, f"OK_CFG: {line}（env 覆寫）"
    return True, f"OK_CFG: {line}（catalog 預設）"


if __name__ == "__main__":
    import sys

    ok, msg = verify_headless_model_lock()
    print(msg)
    cfg = effective_factory_model()
    print(
        "effective:",
        json.dumps({k: cfg[k] for k in ("model_id", "fast", "env_model", "env_fast")}, ensure_ascii=False),
    )
    raise SystemExit(0 if ok else 1)