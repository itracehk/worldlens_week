#!/usr/bin/env python3
"""產品門牌備份（薄轉發 → entity_backup｜備份根 backup/product/）。

用法不變；正本工人＝`ops/system/entity_backup.py`。
"""
from __future__ import annotations

import argparse
import sys

from _paths import setup  # noqa: E402

setup()

from entity_backup import (  # noqa: E402
    _uid_for_product_code,
    backup_one,
    diff_one,
    iter_scope,
    parse_entity,
    resolve_label,
    restore_one,
    _load_manifest,
)


def _codes_for_arg(product: str) -> list[str]:
    from product_prompt_gate import list_statuses, status_by_code  # noqa: E402

    product = (product or "全部").strip()
    if product in ("全部", "all", "*"):
        return [s["code"] for s in list_statuses() if s.get("online")]
    st = status_by_code().get(product)
    if not st:
        raise SystemExit(f"未知產品：{product}")
    if not st.get("online"):
        raise SystemExit(f"產品軟下線｜{product}｜{st.get('reason')}")
    return [product]


def cmd_backup(args: argparse.Namespace) -> int:
    for code in _codes_for_arg(args.product):
        uid = _uid_for_product_code(code)
        backup_one("product", uid, code, note=args.note or "", force=args.force)
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    rows = _load_manifest()
    if args.product:
        uid = _uid_for_product_code(args.product)
        rows = [
            r
            for r in rows
            if r.get("entity_kind") == "product" and r.get("entity_id") in (uid, args.product)
        ]
    rows.sort(key=lambda r: r.get("backup_id") or "", reverse=True)
    if not rows:
        print("(無備份)")
        return 0
    print("| backup_id | 產品 | sha256 | bytes | 備份檔 | note |")
    print("|---|---|---|---:|---|---|")
    for r in rows[: int(args.limit or 30)]:
        print(
            f"| {r.get('backup_id')} | {r.get('label') or r.get('code')} | "
            f"`{str(r.get('sha256', ''))[:8]}` | {r.get('bytes', '—')} "
            f"| `{r.get('backup_rel')}` | {r.get('note') or '—'} |"
        )
    return 0


def cmd_restore(args: argparse.Namespace) -> int:
    code = (args.product or "").strip()
    uid = _uid_for_product_code(code)
    bid = "" if args.latest or not (args.id or "").strip() else args.id.strip()
    return restore_one(
        "product",
        uid,
        code,
        backup_id=bid,
        dry_run=args.dry_run,
    )


def cmd_diff(args: argparse.Namespace) -> int:
    code = (args.product or "").strip()
    uid = _uid_for_product_code(code)
    return diff_one("product", uid, code)


def main() -> int:
    ap = argparse.ArgumentParser(description="產品門牌 PROMPT 備份／還原")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_b = sub.add_parser("backup")
    p_b.add_argument("--product", default="全部")
    p_b.add_argument("--note", default="")
    p_b.add_argument("--force", action="store_true")
    p_b.set_defaults(func=cmd_backup)

    p_l = sub.add_parser("list")
    p_l.add_argument("--product", default="")
    p_l.add_argument("--limit", type=int, default=30)
    p_l.set_defaults(func=cmd_list)

    p_r = sub.add_parser("restore")
    p_r.add_argument("--product", required=True)
    p_r.add_argument("--id", default="")
    p_r.add_argument("--latest", action="store_true", default=True)
    p_r.add_argument("--dry-run", action="store_true")
    p_r.set_defaults(func=cmd_restore)

    p_d = sub.add_parser("diff")
    p_d.add_argument("--product", required=True)
    p_d.set_defaults(func=cmd_diff)

    args = ap.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())