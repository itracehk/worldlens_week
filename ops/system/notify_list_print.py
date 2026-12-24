#!/usr/bin/env python3
"""通知一覽（正本＝roles.kind_owner／action_kind｜精簡 2026-11-26）。

用法：python3 ops/system/notify_list_print.py
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from _paths import SYSTEM, OPS, OUT  # noqa: E402
from _paths import setup; setup()

KIND_CARD: dict[str, dict[str, str]] = {
    "portrait": {
        "when": "portrait_intake→emit→log",
        "worker": "log-only",
        "content": "credits 記 log",
    },
    "product": {
        "when": "口令產品管理",
        "worker": "product_list_print",
        "content": "生命週期報（product_status 歷史）",
    },
    "upload": {
        "when": "uploaded｜public→內建寄 PM",
        "worker": "notify_upload",
        "content": "主旨 PM｜上載OK",
    },
    "ops": {
        "when": "產線管理→emit",
        "worker": "pipeline_status_print",
        "content": "PIPELINE＋寄 PjM（TG）",
    },
}

MANUAL_ROWS: list[dict[str, str]] = []


def _recipient_cell(items: dict[str, Any], role: str) -> str:
    meta = items.get(role) if isinstance(items.get(role), dict) else {}
    emails = meta.get("emails") or []
    n = len(emails) if isinstance(emails, list) else 0
    ch = meta.get("channels") or []
    ch_txt = "＋".join(str(x) for x in ch) if ch else "—"
    return f"**{role}**｜收件{n}｜{ch_txt}"


def _load_roles() -> dict[str, Any]:
    from product_owners import (  # noqa: WPS433
        _ACTION_KIND_SEED,
        _KIND_OWNER_SEED,
        load_roles_block,
    )

    block = load_roles_block(persist_if_seed=False)
    ko = dict(block.get("kind_owner") or _KIND_OWNER_SEED)
    ak = dict(block.get("action_kind") or _ACTION_KIND_SEED)
    return {
        "block": block,
        "kind_owner": ko,
        "action_kind": ak,
        "items": block.get("items") or {},
    }


def build_rows(data: dict[str, Any]) -> list[dict[str, str]]:
    ko = data["kind_owner"]
    ak = data["action_kind"]
    items = data["items"]
    kind_actions: dict[str, list[str]] = {}
    for action, kind in sorted(ak.items()):
        kind_actions.setdefault(str(kind), []).append(str(action))
    rows: list[dict[str, str]] = []
    for kind in sorted(ko.keys()):
        role = str(ko.get(kind) or "—")
        card = KIND_CARD.get(kind) or {}
        acts = kind_actions.get(kind) or []
        act_txt = "／".join(acts) if acts else "—"
        when = card.get("when") or "—"
        if acts:
            when = f"{when}｜action={act_txt}"
        rows.append(
            {
                "kind": kind,
                "to": _recipient_cell(items, role) if role != "—" else "—",
                "when": when,
                "worker": card.get("worker") or "—",
                "content": card.get("content") or "—",
                "actions": act_txt,
            }
        )
    return rows


def render_table(data: dict[str, Any]) -> str:
    rows = build_rows(data)
    lines = [
        "通知一覽（精簡｜roles=pm+pjm）",
        "",
        "已廢不併入：topic／narration／intake／scrap／admin／producer／uploader／client／cio／cto",
        "",
        "| kind | 發給誰 | 何時觸發 | 工人 | 內容 |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| **{r['kind']}** | {r['to']} | {r['when']} | `{r['worker']}` | {r['content']} |"
        )
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    data = _load_roles()
    if args.json:
        print(json.dumps({"kinds": build_rows(data)}, ensure_ascii=False, indent=2))
        return 0
    print(render_table(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())