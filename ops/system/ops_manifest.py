#!/usr/bin/env python3
"""項目／運維管理庫（正本｜2026-11-21）。

路徑：runs/OPS_CATALOG.json
內容：commands（口令表）／roles／mail_lists（roles 鏡像）
≠ flash全包 ops/template/WEEK/WEEK_CATALOG.json
≠ 匯報全包 ops/template/WEEK/WEEK_CATALOG.json｜≠ R&D 靈感臨時 runs/RD_CATALOG.json
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from _paths import SYSTEM, OPS, OUT  # noqa: E402
RUNS = OUT / "runs"
OPS_CATALOG_NAME = "OPS_CATALOG.json"
SCHEMA = "worldlens.ops_catalog.v1"
PROD_CATALOG = OPS / "products" / "FLASH" / "WEEK_CATALOG.json"


def ops_catalog_path() -> Path:
    return RUNS / OPS_CATALOG_NAME


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def empty_ops_catalog() -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "updated_at": _now(),
        "purpose": "項目／運維管理｜口令／角色／通知收件｜與產線 PRODUCT_CATALOG 解耦",
        "commands": {},
        "roles": {},
        "mail_lists": {
            "client": [],
            "investor": [],
            "admin": [],
            "pm": [],
        },
        "docs": {
            "product_catalog": "ops/template/WEEK/WEEK_CATALOG.json",
            "week_catalog": "ops/template/WEEK/WEEK_CATALOG.json",
            "rd_catalog": "runs/RD_CATALOG.json",
            "product_sheet": "docs/PRODUCT_SHEET.md",
            "command_menu": "ops/COMMAND_MENU.md",
        },
    }


def load_ops_catalog() -> dict[str, Any]:
    p = ops_catalog_path()
    if not p.is_file():
        return empty_ops_catalog()
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return empty_ops_catalog()
    base = empty_ops_catalog()
    base["updated_at"] = data.get("updated_at") or base["updated_at"]
    base["purpose"] = data.get("purpose") or base["purpose"]
    for key in ("commands", "roles", "docs"):
        if isinstance(data.get(key), dict):
            base[key] = data[key]
    ml = data.get("mail_lists")
    if isinstance(ml, dict):
        from flash_manifest import normalize_mail_lists  # noqa: WPS433

        base["mail_lists"] = normalize_mail_lists(ml)
    return base


def save_ops_catalog(data: dict[str, Any]) -> Path:
    existing: dict[str, Any] = {}
    p = ops_catalog_path()
    if p.is_file():
        try:
            existing = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            existing = {}
    data = dict(data)
    for key in ("commands", "roles", "docs"):
        if key not in data or not data.get(key):
            if isinstance(existing.get(key), dict) and existing[key]:
                data[key] = existing[key]
    if "mail_lists" not in data or not data.get("mail_lists"):
        if isinstance(existing.get("mail_lists"), dict) and existing["mail_lists"]:
            data["mail_lists"] = existing["mail_lists"]
    if "mail_lists" in data:
        from flash_manifest import normalize_mail_lists  # noqa: WPS433

        data["mail_lists"] = normalize_mail_lists(data.get("mail_lists"))
    data["schema"] = SCHEMA
    data["updated_at"] = _now()
    data["purpose"] = data.get("purpose") or empty_ops_catalog()["purpose"]
    RUNS.mkdir(parents=True, exist_ok=True)
    p.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return p


def get_commands() -> dict[str, Any]:
    cmds = load_ops_catalog().get("commands")
    return cmds if isinstance(cmds, dict) else {}


def save_commands(cmds: dict[str, Any]) -> Path:
    cat = load_ops_catalog()
    cat["commands"] = cmds
    return save_ops_catalog(cat)


def migrate_from_product_catalog(*, force: bool = False) -> dict[str, Any]:
    """一次性：自 PRODUCT_CATALOG 抽出 commands／roles／mail_lists → OPS_CATALOG。

    之後自產線庫刪除這三塊（避免雙正本）。
    """
    report: dict[str, Any] = {"moved": [], "skipped": [], "stripped_prod": False}
    if not PROD_CATALOG.is_file():
        report["error"] = "missing PRODUCT_CATALOG"
        return report

    prod = json.loads(PROD_CATALOG.read_text(encoding="utf-8"))
    ops = load_ops_catalog()
    moved_any = False

    for key in ("commands", "roles", "mail_lists"):
        src = prod.get(key)
        dst = ops.get(key)
        has_src = isinstance(src, dict) and bool(src)
        has_dst = isinstance(dst, dict) and bool(dst)
        if has_src and (force or not has_dst or key == "mail_lists"):
            # mail_lists：有 src 就搬；commands/roles：dst 空或 force 才搬
            if key in ("commands", "roles") and has_dst and not force:
                # merge: prefer non-empty dst; still strip prod
                report["skipped"].append(f"{key}: ops already set")
            else:
                ops[key] = src
                report["moved"].append(key)
                moved_any = True
        elif not has_src:
            report["skipped"].append(f"{key}: no src")
        else:
            report["skipped"].append(f"{key}: kept ops")

    if moved_any or force or any(
        isinstance(prod.get(k), dict) and prod.get(k) for k in ("commands", "roles", "mail_lists")
    ):
        save_ops_catalog(ops)
        # strip from product
        changed = False
        for key in ("commands", "roles", "mail_lists"):
            if key in prod:
                prod.pop(key, None)
                changed = True
        if changed:
            # write product without going through save_catalog preserve of commands
            from flash_manifest import SCHEMA as PROD_SCHEMA  # noqa: WPS433

            prod["schema"] = PROD_SCHEMA
            prod["updated_at"] = _now()
            docs = prod.setdefault("docs", {})
            if isinstance(docs, dict):
                docs["ops_catalog"] = "runs/OPS_CATALOG.json"
                docs["machine_db"] = "ops/template/WEEK/WEEK_CATALOG.json"
                docs["week_catalog"] = "ops/template/WEEK/WEEK_CATALOG.json"
            PROD_CATALOG.write_text(
                json.dumps(prod, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            report["stripped_prod"] = True

    return report


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="OPS_CATALOG load/migrate")
    ap.add_argument("--migrate", action="store_true", help="從 PRODUCT_CATALOG 抽出管理欄")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.migrate:
        rep = migrate_from_product_catalog(force=args.force)
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0
    cat = load_ops_catalog()
    if args.json:
        print(json.dumps(cat, ensure_ascii=False, indent=2))
    else:
        print(
            f"OPS_CATALOG｜commands={'ok' if cat.get('commands') else '空'}｜"
            f"roles={'ok' if (cat.get('roles') or {}).get('items') else '空'}｜"
            f"upd={cat.get('updated_at')}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
