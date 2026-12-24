#!/usr/bin/env python3
"""從 OPS_CATALOG.roles 出角色列表（正本＝項目管理庫｜禁 AI 手排）。

用法：
  python3 ops/role_list_print.py          # stdout 純文字表（口令「角色列表」）
  python3 ops/role_list_print.py --json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from _paths import SYSTEM, OPS, OUT  # noqa: E402
from _paths import setup; setup()


def load_roles_block() -> dict[str, Any]:
    from ops_manifest import load_ops_catalog  # noqa: WPS433

    data = load_ops_catalog()
    block = data.get("roles")
    if not isinstance(block, dict):
        raise SystemExit("OPS_CATALOG.roles missing｜先 ops_manifest.py --migrate")
    items = block.get("items")
    if not isinstance(items, dict) or not items:
        raise SystemExit("OPS_CATALOG.roles.items empty")
    return block


def _lens_card(text: str, limit: int = 28) -> str:
    s = " ".join(str(text or "").split())
    if len(s) <= limit:
        return s
    cut = s[:limit]
    for sep in ("｜", "：", "／", "、", "；"):
        i = cut.rfind(sep)
        if i >= 10:
            return cut[:i] + "…"
    return cut.rstrip() + "…"


def render_table(block: dict[str, Any]) -> str:
    items = block.get("items") or {}
    required = set(block.get("required") or [])
    lines = [
        "角色列表（正本＝OPS_CATALOG.roles）",
        "",
        "| 角色 | 標籤 | 通知 | 收件 | 視角 |",
        "|---|---|---|---|---|",
    ]
    # stable-ish: required first, then alpha
    keys = sorted(items.keys(), key=lambda r: (0 if r in required else 1, r))
    for rid in keys:
        meta = items.get(rid)
        if not isinstance(meta, dict):
            continue
        label = str(meta.get("label") or "").strip() or rid
        notify = meta.get("notify") or []
        if isinstance(notify, list):
            n_txt = "／".join(str(x) for x in notify) if notify else "—"
        else:
            n_txt = str(notify)
        emails = meta.get("emails") or []
        n_mail = len(emails) if isinstance(emails, list) else 0
        mail_txt = f"{n_mail}" if n_mail else "空"
        if rid in required and n_mail == 0:
            mail_txt = "空⚠"
        lens = _lens_card(str(meta.get("lens") or meta.get("blurb") or ""))
        flag = "*" if rid in required else ""
        lines.append(
            f"| **{rid}**{flag} | {label} | {n_txt} | {mail_txt} | {lens} |"
        )
    lines.append("")
    lines.append(
        "*＝required（producer／uploader／pm 禁空）。角色定位窄；同一 email 可掛多角。"
        "admin＝可選管理者包（無產線逐步）。收件＝筆數。改收件＝`--mail-list`。"
    )
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Print roles from OPS_CATALOG")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    block = load_roles_block()
    if args.json:
        # 不傾倒 emails 全文到 stdout（口令預設表）
        slim = {
            "schema": block.get("schema"),
            "required": block.get("required"),
            "items": {
                rid: {
                    "label": (meta or {}).get("label"),
                    "notify": (meta or {}).get("notify"),
                    "channels": (meta or {}).get("channels"),
                    "read": (meta or {}).get("read"),
                    "lens": (meta or {}).get("lens"),
                    "emails_n": len((meta or {}).get("emails") or [])
                    if isinstance((meta or {}).get("emails"), list)
                    else 0,
                }
                for rid, meta in (block.get("items") or {}).items()
                if isinstance(meta, dict)
            },
        }
        print(json.dumps(slim, ensure_ascii=False, indent=2))
        return 0
    print(render_table(block))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
