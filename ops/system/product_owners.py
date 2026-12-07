#!/usr/bin/env python3
"""角色正本（硬｜2026-11-26 精簡）｜roles＝登錄＋收件一體。

**正本** `runs/OPS_CATALOG.json` → `roles`
  - 現役角色：**pm**、**pjm** のみ
  - 刪除角不併入他角；對應 notify kind／action 已廢

用法：
  python3 ops/flash_manifest.py --mail-list --role pm --add a@b.com
  python3 ops/product_owners.py --sync
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from _paths import SYSTEM, OPS, OUT  # noqa: E402
from _paths import setup; setup()

_SEED: dict[str, dict[str, Any]] = {
    "pm": {
        "label": "產品",
        "required": True,
        "notify": ["portrait", "upload", "product"],
        "channels": ["email"],
        "read": [],
        "blurb": "產品審；生命週期報（產品管理已撤）",
        "lens": "肖像 credits；上載OK＝封面／Studio／看片；產品管理報表；禁管家盤點",
        "emails": [],
    },
    "pjm": {
        "label": "項目",
        "required": False,
        "notify": ["ops"],
        "channels": ["email", "telegram"],
        "read": [],
        "blurb": "產線進度；口令產線管理（PIPELINE_STATUS）",
        "lens": "進度：下一動／卡點／queue／機器槽剩一眼；禁口播全文／Studio",
        "emails": [],
    },
}

_KIND_OWNER_SEED = {
    "portrait": "pm",
    "product": "pm",
    "upload": "pm",
    "ops": "pjm",
}

# 已廢 action（有 emit 仍寫 log；不寄、不映射角色）
_RETIRED_ACTIONS = frozenset(
    {
        "produced",
        "client_public",
        "client_hot48",
        "eng_fail",
        "integrity",
        "arch_alert",
        "health",
        "topic_lock",
        "narration_write",
        "intake_enqueue",
        "intake_blocked",
        "queue_failed",
        "failed",
        "mark_failed",
        "portrait_gate_fail",
        "produce_failed",
        "upload_failed",
        "thumb_failed",
        "thumb_uploaded",
    }
)

_ACTION_KIND_SEED: dict[str, str] = {
    "uploaded": "upload",
    "week_upload": "upload",
    "thumb_uploaded": "upload",
    "portrait_intake": "portrait",
    "pipeline_status": "ops",
    "product_status": "product",
    "fire_alarm": "ops",
    "agent_fail": "ops",
    "preflight_online_gate": "ops",
    "queue_lock_stale": "ops",
    "youtube_quota": "ops",
    "youtube_api_blocked": "ops",
    "product_prompt_backup": "ops",
    "product_prompt_restore": "ops",
    "product_prompt_diff": "ops",
    "entity_backup": "ops",
    "entity_restore": "ops",
    "entity_diff": "ops",
}

_CHANNEL_ROLE_SEED = {"webhook": "ops"}

SCRAP_ACTIONS = frozenset()  # 已廢｜scrap 通知刪除

DEDICATED_PRODUCT_KINDS = frozenset()  # 已廢｜topic／narration／intake／scrap 

MAIL_ROLE_IDS = ("pm",)
ALL_ROLE_IDS = tuple(_SEED.keys())


class OwnerVacantError(RuntimeError):
    """必填負責人名單空缺。"""


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _norm_emails(raw: Any) -> list[str]:
    if not raw:
        return []
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, Iterable):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for addr in raw:
        if not addr:
            continue
        addr = str(addr).strip()
        if not addr or "@" not in addr:
            continue
        low = addr.lower()
        if low in seen:
            continue
        seen.add(low)
        out.append(addr)
    return out


def _role_meta_from_items(items: dict[str, Any]) -> list[tuple[str, str, str]]:
    order = ("pm", "pjm")
    blurbs = {
        "pm": "產品審＋口令產品管理",
        "pjm": "口令產線管理",
    }
    rows: list[tuple[str, str, str]] = []
    for rid in order:
        it = items.get(rid) or {}
        label = str(it.get("label") or rid.upper())
        rows.append((rid.upper() if rid == "pm" else "PjM", label, blurbs.get(rid, "")))
    return rows


def mail_lists_from_roles(items: dict[str, Any]) -> dict[str, list[str]]:
    out = {k: [] for k in MAIL_ROLE_IDS}
    for rid in MAIL_ROLE_IDS:
        out[rid] = _norm_emails((items.get(rid) or {}).get("emails"))
    return out


def load_roles_block(*, persist_if_seed: bool = True) -> dict[str, Any]:
    from ops_manifest import load_ops_catalog as load_catalog, save_ops_catalog as save_catalog  # noqa: WPS433

    cat = load_catalog()
    block = cat.get("roles") if isinstance(cat.get("roles"), dict) else {}
    items = block.get("items") if isinstance(block.get("items"), dict) else {}
    ml_legacy = cat.get("mail_lists") if isinstance(cat.get("mail_lists"), dict) else {}

    if not items:
        items = {k: dict(v) for k, v in _SEED.items()}
        for rid in MAIL_ROLE_IDS:
            legacy = _norm_emails(ml_legacy.get(rid))
            if legacy:
                items[rid]["emails"] = legacy
        block = {
            "schema": "roles_v2",
            "updated_at": _now(),
            "canon": "OPS_CATALOG.roles（精簡｜pm+pjm）",
            "required": ["pm"],
            "role_meta": [list(t) for t in _role_meta_from_items(items)],
            "kind_owner": dict(_KIND_OWNER_SEED),
            "channel_role": dict(_CHANNEL_ROLE_SEED),
            "items": items,
        }
        if persist_if_seed:
            cat["roles"] = block
            cat["mail_lists"] = mail_lists_from_roles(items)
            save_catalog(cat)
        return block

    changed = False
    # 只保留現役角
    for rid in list(items.keys()):
        if rid not in _SEED:
            del items[rid]
            changed = True
    for rid, seed in _SEED.items():
        if rid not in items or not isinstance(items[rid], dict):
            items[rid] = dict(seed)
            changed = True
            continue
        it = items[rid]
        for field in ("label", "required", "notify", "channels", "read", "blurb", "lens"):
            if field not in it:
                it[field] = seed.get(field)
                changed = True
            elif field in ("lens", "blurb", "notify") and seed.get(field) is not None:
                if it.get(field) != seed.get(field):
                    it[field] = seed.get(field)
                    changed = True
        for field in ("telegram",):
            if field in seed and field not in it:
                it[field] = seed[field]
                changed = True

    ko = dict(block.get("kind_owner") or {})
    for k, v in _KIND_OWNER_SEED.items():
        if ko.get(k) != v:
            ko[k] = v
            changed = True
    for k in list(ko.keys()):
        if k not in _KIND_OWNER_SEED:
            del ko[k]
            changed = True
    block["kind_owner"] = ko
    block.setdefault("channel_role", dict(_CHANNEL_ROLE_SEED))
    for k, v in _CHANNEL_ROLE_SEED.items():
        block["channel_role"][k] = v
    for k in list(block["channel_role"].keys()):
        if k not in _CHANNEL_ROLE_SEED:
            del block["channel_role"][k]
            changed = True

    ak = dict(block.get("action_kind") or {})
    for k, v in _ACTION_KIND_SEED.items():
        if ak.get(k) != v:
            ak[k] = v
            changed = True
    for k in list(ak.keys()):
        if k not in _ACTION_KIND_SEED:
            del ak[k]
            changed = True
    block["action_kind"] = ak
    block["items"] = items
    block["required"] = ["pm"]
    block["role_meta"] = [list(t) for t in _role_meta_from_items(items)]
    block["canon"] = "OPS_CATALOG.roles（精簡｜pm+pjm）"

    if persist_if_seed and changed:
        block["updated_at"] = _now()
        cat["roles"] = block
        cat["mail_lists"] = mail_lists_from_roles(items)
        save_catalog(cat)
    return block


def get_roles() -> dict[str, dict[str, Any]]:
    return dict((load_roles_block().get("items") or {}))


def _refresh_module_exports() -> None:
    global ROLES, REQUIRED_ROLES, ROLE_META, KIND_OWNER, CHANNEL_ROLE
    block = load_roles_block(persist_if_seed=True)
    items = block.get("items") or {}
    ROLES = items
    REQUIRED_ROLES = tuple(block.get("required") or [])
    ROLE_META = tuple(
        (str(a), str(b), str(c)) for a, b, c in (block.get("role_meta") or [])
    )
    KIND_OWNER = dict(block.get("kind_owner") or _KIND_OWNER_SEED)
    CHANNEL_ROLE = dict(block.get("channel_role") or _CHANNEL_ROLE_SEED)


ROLES: dict[str, dict[str, Any]] = {}
REQUIRED_ROLES: tuple[str, ...] = ()
ROLE_META: tuple = ()
KIND_OWNER: dict[str, str] = dict(_KIND_OWNER_SEED)
CHANNEL_ROLE: dict[str, str] = dict(_CHANNEL_ROLE_SEED)


def role_summary_rows() -> list[tuple[str, str, str, str]]:
    rows = []
    for rid, meta in get_roles().items():
        ch = "+".join(meta.get("channels") or ["—"])
        n = len(_norm_emails(meta.get("emails")))
        rows.append(
            (rid, str(meta.get("label") or rid), f"{ch}|mail={n}", str(meta.get("blurb") or ""))
        )
    return rows


def sync_roles_to_db() -> dict[str, Any]:
    block = load_roles_block(persist_if_seed=True)
    _refresh_module_exports()
    try:
        ensure_owners(persist=True)
    except OwnerVacantError as e:
        print(f"[product_owners] WARN {e}", flush=True)
    block = load_roles_block(persist_if_seed=True)
    print(
        f"[product_owners] sync ok｜roles={len(block.get('items') or {})}｜"
        f"required={block.get('required')}",
        flush=True,
    )
    return block


def ensure_owners(*, persist: bool = True, sync_roles: bool = True) -> dict[str, list[str]]:
    block = load_roles_block(persist_if_seed=persist)
    items = block.get("items") or {}
    pm = _norm_emails((items.get("pm") or {}).get("emails"))
    changed = False
    if not pm:
        raise OwnerVacantError(
            "roles.pm emails 不可空｜"
            "python3 ops/flash_manifest.py --mail-list --role pm --add you@…"
        )
    for rid in MAIL_ROLE_IDS:
        items.setdefault(rid, dict(_SEED.get(rid) or {"emails": []}))
        items[rid]["emails"] = _norm_emails(items[rid].get("emails"))

    mirror = mail_lists_from_roles(items)
    if persist and (changed or sync_roles):
        block = dict(block)
        block["items"] = items
        block["required"] = ["pm"]
        block["role_meta"] = [list(t) for t in _role_meta_from_items(items)]
        block["updated_at"] = _now()
        from ops_manifest import load_ops_catalog as load_catalog, save_ops_catalog as save_catalog  # noqa: WPS433

        cat = load_catalog()
        cat["roles"] = block
        cat["mail_lists"] = mirror
        save_catalog(cat)
    return mirror


def action_kind(action: str) -> str:
    a = (action or "").strip()
    if a in _RETIRED_ACTIONS:
        return "retired"
    block = load_roles_block()
    ak = block.get("action_kind") if isinstance(block.get("action_kind"), dict) else {}
    kind = ak.get(a) or _ACTION_KIND_SEED.get(a) or "ops"
    return str(kind)


def owner_role_for(kind: str) -> str:
    k = (kind or "").strip().lower()
    if k in ("retired", ""):
        raise ValueError(f"通知 kind 已廢或不寄：{kind}")
    role = (load_roles_block().get("kind_owner") or KIND_OWNER).get(k)
    if not role:
        role = _KIND_OWNER_SEED.get(k)
    if not role:
        raise ValueError(f"通知 kind 無角色：{kind}｜請寫入 roles.kind_owner")
    items = get_roles()
    meta = items.get(role)
    if not isinstance(meta, dict) or not meta.get("label"):
        raise OwnerVacantError(f"roles.{role} 缺定義｜kind={kind}")
    if not str(meta.get("lens") or "").strip():
        raise OwnerVacantError(f"roles.{role} 缺 lens｜kind={kind}")
    return str(role)


def role_subject_tag(role: str) -> str:
    rid = (role or "").strip().lower()
    fixed = {"pm": "PM", "pjm": "PjM"}
    if rid in fixed:
        return fixed[rid]
    meta = get_roles().get(rid) or {}
    return str(meta.get("label") or rid).upper()


def owner_for_action(action: str) -> tuple[str, str]:
    kind = action_kind(action)
    if kind == "retired":
        return kind, ""
    return kind, owner_role_for(kind)


def recipients_for(kind: str) -> list[str]:
    role = owner_role_for(kind)
    meta = get_roles().get(role) or {}
    return _norm_emails(meta.get("emails"))


def role_lens(role: str) -> str:
    meta = get_roles().get((role or "").strip().lower()) or {}
    return str(meta.get("lens") or "")


def channel_role_for(channel: str) -> str:
    ch = (channel or "").strip().lower()
    cr = load_roles_block().get("channel_role") or CHANNEL_ROLE
    return str(cr.get(ch) or "ops")


def forbid_vacate(role: str, next_list: list[str]) -> None:
    items = get_roles()
    if not items.get(role, {}).get("required"):
        return
    addrs = [str(x).strip() for x in next_list if str(x).strip()]
    if not addrs:
        raise OwnerVacantError(f"禁止清空 roles.{role}.emails｜負責人不可空缺")


def set_role_emails(
    role: str,
    emails: list[str],
    *,
    replace: bool = False,
    remove: bool = False,
) -> dict[str, list[str]]:
    if role not in ALL_ROLE_IDS:
        raise ValueError(f"unknown role: {role}｜可選 {', '.join(ALL_ROLE_IDS)}")
    from ops_manifest import load_ops_catalog as load_catalog, save_ops_catalog as save_catalog  # noqa: WPS433

    block = load_roles_block(persist_if_seed=True)
    items = block.get("items") or {}
    it = dict(items.get(role) or _SEED.get(role) or {"emails": []})
    seed = _SEED.get(role) or {}
    for field in ("label", "required", "notify", "channels", "read", "blurb", "lens"):
        if field not in it and field in seed:
            it[field] = seed[field]
    cur = _norm_emails(it.get("emails"))
    incoming = _norm_emails(emails)
    if replace:
        forbid_vacate(role, incoming)
        cur = incoming
    elif remove:
        drop = {e.lower() for e in incoming}
        nxt = [e for e in cur if e.lower() not in drop]
        forbid_vacate(role, nxt)
        cur = nxt
    else:
        seen = {e.lower() for e in cur}
        for e in incoming:
            if e.lower() not in seen:
                cur.append(e)
                seen.add(e.lower())
        forbid_vacate(role, cur)
    it["emails"] = cur
    items[role] = it
    block["items"] = items
    block["updated_at"] = _now()
    mirror = mail_lists_from_roles(items)
    cat = load_catalog()
    cat["roles"] = block
    cat["mail_lists"] = mirror
    save_catalog(cat)
    _refresh_module_exports()
    return mirror


try:
    _refresh_module_exports()
except Exception as _e:  # noqa: BLE001
    ROLES = {k: dict(v) for k, v in _SEED.items()}
    REQUIRED_ROLES = ("pm",)
    ROLE_META = tuple(_role_meta_from_items(ROLES))
    print(f"[product_owners] WARN bootstrap: {type(_e).__name__}: {_e}", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="角色 DB 同步")
    ap.add_argument("--sync", action="store_true")
    ap.add_argument("--show", action="store_true")
    args = ap.parse_args()
    if args.sync or not args.show:
        sync_roles_to_db()
    if args.show or args.sync:
        print(json.dumps(load_roles_block(persist_if_seed=False), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())