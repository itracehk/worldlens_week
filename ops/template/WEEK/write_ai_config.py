#!/usr/bin/env python3
"""寫作／製圖 AI 供應商設定｜正本 write_ai.config.json。

寫作段（topic／narration／storyboard）＝cursor_sdk｜vertex｜other
製圖段（plates／L38）＝local｜openart｜vertex（**不**繼承寫作 provider＝cursor_sdk）
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
CONFIG_NAME = "write_ai.config.json"
CONFIG_PATH = PKG / CONFIG_NAME
ALLOWED_PROVIDERS = ("cursor_sdk", "local", "vertex", "openart", "other")
WRITE_PROVIDERS = ("cursor_sdk", "vertex", "other")
PLATE_PROVIDERS = ("local", "openart", "vertex")
ALLOWED_STAGES = ("topic", "narration", "storyboard", "plates")
WRITE_STAGES = ("topic", "narration", "storyboard")


def out_root() -> Path:
    override = (os.environ.get("OUT_ROOT") or "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return PKG.parents[2]


def config_path() -> Path:
    return out_root() / "ops" / "template" / "WEEK" / CONFIG_NAME


def default_config() -> dict[str, Any]:
    return {
        "schema": "worldlens.write_ai.config/v1",
        "provider": "vertex",
        "stages": {
            "topic": None,
            "narration": None,
            "storyboard": None,
            "plates": None,
        },
        "providers": {
            "cursor_sdk": {
                "id": "cursor_sdk",
                "label": "Cursor SDK",
                "enabled": True,
                "meter": "Cursor 週池 tokens",
            },
            "vertex": {
                "id": "vertex",
                "label": "Vertex AI",
                "enabled": True,
                "meter": "GCP Vertex（不進 Cursor 週池）",
                "secrets_rel": "ops/secrets/vertex",
            },
            "openart": {
                "id": "openart",
                "label": "OpenArt",
                "enabled": True,
                "meter": "OpenArt credits",
            },
            "other": {
                "id": "other",
                "label": "其他 AI",
                "enabled": False,
                "meter": "未接｜預留",
            },
        },
    }


def load_write_ai_config() -> dict[str, Any]:
    path = config_path()
    base = default_config()
    if not path.is_file():
        return base
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return base
    if not isinstance(raw, dict):
        return base
    out = dict(base)
    out.update({k: raw[k] for k in raw if k != "providers"})
    prov_in = raw.get("providers") if isinstance(raw.get("providers"), dict) else {}
    merged_prov = dict(base["providers"])
    for pid, meta in prov_in.items():
        if not isinstance(meta, dict):
            continue
        cur = dict(merged_prov.get(pid) or {"id": pid})
        cur.update(meta)
        merged_prov[str(pid)] = cur
    out["providers"] = merged_prov
    stages = out.get("stages") if isinstance(out.get("stages"), dict) else {}
    out["stages"] = {
        "topic": stages.get("topic"),
        "narration": stages.get("narration"),
        "storyboard": stages.get("storyboard"),
        "plates": stages.get("plates"),
    }
    return out


def _enabled_or_fallback(
    pid: str,
    cfg: dict[str, Any],
    *,
    allowed: tuple[str, ...],
    fallbacks: tuple[str, ...],
) -> str:
    if pid not in allowed:
        pid = fallbacks[0]
    prov = (cfg.get("providers") or {}).get(pid) or {}
    if prov.get("enabled") is False:
        for fb in fallbacks:
            meta = (cfg.get("providers") or {}).get(fb) or {}
            if meta.get("enabled") is not False and fb in allowed:
                return fb
        return fallbacks[0]
    return pid


def provider_for_stage(stage: str, cfg: dict[str, Any] | None = None) -> str:
    c = cfg or load_write_ai_config()
    st = (stage or "").strip().lower()
    if st == "plates":
        return provider_for_plates(c)
    stages = c.get("stages") if isinstance(c.get("stages"), dict) else {}
    override = stages.get(st)
    if isinstance(override, str) and override.strip():
        pid = override.strip()
    else:
        pid = str(c.get("provider") or "cursor_sdk").strip()
    return _enabled_or_fallback(
        pid, c, allowed=WRITE_PROVIDERS, fallbacks=("cursor_sdk", "vertex")
    )


def provider_for_plates(cfg: dict[str, Any] | None = None) -> str:
    """L38 製圖｜local／openart／vertex；stages.plates 優先；否則預設 local（$0）。"""
    c = cfg or load_write_ai_config()
    stages = c.get("stages") if isinstance(c.get("stages"), dict) else {}
    override = stages.get("plates")
    if isinstance(override, str) and override.strip():
        pid = override.strip()
    else:
        # 禁繼承寫作 cursor_sdk；全域若恰為 openart／vertex 才沿用
        global_p = str(c.get("provider") or "").strip()
        pid = global_p if global_p in PLATE_PROVIDERS else "local"
    return _enabled_or_fallback(
        pid, c, allowed=PLATE_PROVIDERS, fallbacks=("local", "vertex", "openart")
    )


def public_write_ai_state(cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    c = cfg or load_write_ai_config()
    providers = []
    for pid in ALLOWED_PROVIDERS:
        meta = (c.get("providers") or {}).get(pid) or {}
        providers.append(
            {
                "id": pid,
                "label": str(meta.get("label") or pid),
                "enabled": bool(meta.get("enabled", pid != "other")),
                "meter": str(meta.get("meter") or ""),
            }
        )
    active = str(c.get("provider") or "cursor_sdk")
    return {
        "schema": "worldlens.write_ai.state/v1",
        "provider": active,
        "stages": {
            "topic": provider_for_stage("topic", c),
            "narration": provider_for_stage("narration", c),
            "storyboard": provider_for_stage("storyboard", c),
            "plates": provider_for_plates(c),
        },
        "providers": providers,
        "config_rel": "ops/template/WEEK/write_ai.config.json",
    }


def save_write_ai_provider(
    provider: str,
    *,
    stage: str | None = None,
    note: str = "",
) -> dict[str, Any]:
    pid = (provider or "").strip()
    if pid not in ALLOWED_PROVIDERS:
        raise ValueError(f"bad_provider:{pid}")
    cfg = load_write_ai_config()
    prov = (cfg.get("providers") or {}).get(pid) or {}
    if prov.get("enabled") is False:
        raise ValueError(f"provider_disabled:{pid}")

    st = (stage or "").strip().lower()
    if st:
        if st not in ALLOWED_STAGES:
            raise ValueError(f"bad_stage:{st}")
        if st == "plates" and pid not in PLATE_PROVIDERS:
            raise ValueError(f"plates_provider_must_be_local_openart_or_vertex:{pid}")
        if st in WRITE_STAGES and pid not in WRITE_PROVIDERS:
            raise ValueError(f"write_provider_invalid_for_{st}:{pid}")
        stages = dict(cfg.get("stages") or {})
        stages[st] = pid
        cfg["stages"] = stages
    else:
        # Maker 總開關｜一次寫齊寫作三段（禁只改 topic）
        if pid not in WRITE_PROVIDERS:
            raise ValueError(f"global_provider_write_only:{pid}｜plates 請 --stage plates")
        cfg["provider"] = pid
        old_plates = (cfg.get("stages") or {}).get("plates")
        # 顯式寫入三段＝同 provider（null 繼承易被誤讀成「只改選題」）
        plates_val = old_plates
        if pid == "vertex":
            # 選 Vertex＝寫作＋製圖都走 GCP（仍可用製圖鈕改回 openart）
            plates_val = "vertex"
        elif isinstance(old_plates, str) and old_plates.strip() in PLATE_PROVIDERS:
            plates_val = old_plates.strip()
        else:
            plates_val = "vertex"
        cfg["stages"] = {
            "topic": pid,
            "narration": pid,
            "storyboard": pid,
            "plates": plates_val,
        }

    cfg["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if note:
        cfg["last_note"] = note[:200]
    path = config_path()
    path.write_text(
        json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return public_write_ai_state(cfg)


def out_root_prefix() -> str:
    return 'OUT_ROOT="$(pwd -L)"'


def cli_topic(slug: str) -> str:
    s = slug.strip()
    return (
        f'{out_root_prefix()} python3 ops/template/WEEK/cron/flash_write_ai_run.py '
        f"--stage topic --slug {s} --emit"
    )


def cli_narration(slug: str) -> str:
    s = slug.strip()
    return (
        f'{out_root_prefix()} python3 ops/template/WEEK/cron/flash_write_ai_run.py '
        f"--stage narration --slug {s} --emit"
    )


def cli_storyboard(slug: str, *, export: bool = False) -> str:
    """P05 整檔；拆鏡另口令 L36（flash_shot_pieces --export）。"""
    s = slug.strip()
    if export:
        return (
            f'{out_root_prefix()} python3 ops/template/WEEK/cron/flash_write_ai_run.py '
            f"--stage storyboard --slug {s}"
        )
    return (
        f'{out_root_prefix()} python3 ops/template/WEEK/cron/flash_write_ai_run.py '
        f"--stage storyboard --slug {s} --no-export"
    )


def cli_plates(slug: str, shot: int | None = None) -> str:
    """L38｜依 write_ai.config stages.plates 分派 OpenArt／Vertex。"""
    s = slug.strip()
    extra = f" --shot {int(shot)}" if shot and int(shot) > 0 else ""
    return (
        f'{out_root_prefix()} python3 ops/template/WEEK/cron/flash_plates_run.py '
        f"--slug {s}{extra}"
    )


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="write_ai.config 讀／寫")
    ap.add_argument("--json", action="store_true", help="印 public state")
    ap.add_argument(
        "--set-provider",
        default="",
        help="cursor_sdk｜vertex｜openart｜other（openart 僅 --stage plates）",
    )
    ap.add_argument(
        "--stage",
        default="",
        help="可選 topic｜narration｜storyboard｜plates 單段覆寫",
    )
    ap.add_argument("--note", default="")
    args = ap.parse_args()
    if args.set_provider:
        state = save_write_ai_provider(
            args.set_provider, stage=args.stage or None, note=args.note
        )
        print(json.dumps(state, ensure_ascii=False, indent=2))
        return 0
    print(json.dumps(public_write_ai_state(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
