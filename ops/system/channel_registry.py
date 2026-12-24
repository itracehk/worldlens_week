#!/usr/bin/env python3
"""頻道原子：登錄與發布解析（正本＝runs/CHANNEL_CATALOG.json）。

只管 channel_key／OAuth／upload_config；**不讀 host**。legacy A|B＝鍵別名，非環境切換。

用法（OUT 根）：
  python3 ops/system/channel_registry.py
  python3 ops/system/channel_registry.py --resolve --product flash --slug <slug>
  python3 ops/system/channel_registry.py --json
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from _paths import OPS, OUT  # noqa: E402
from host_env import normalize_slot  # noqa: E402

CHANNEL_DB = OUT / "runs" / "CHANNEL_CATALOG.json"
FLASH_DB = OPS / "template" / "FLASH" / "WEEK_CATALOG.json"
WEEK_DB = OPS / "template" / "WEEK" / "WEEK_CATALOG.json"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _empty_channel_catalog() -> dict[str, Any]:
    return {
        "schema": "worldlens.channel_catalog/v0-survive",
        "updated_at": _now(),
        "channels": {},
        "upload_config": {"products": {}},
        "product_defaults": {},
    }


def load_catalog(*, create: bool = False) -> dict[str, Any]:
    from production_survive import db_optional  # noqa: WPS433

    if not CHANNEL_DB.is_file():
        if db_optional():
            return _empty_channel_catalog()
        if not create:
            raise SystemExit(f"缺 {CHANNEL_DB.relative_to(OUT)}")
        raise SystemExit("CHANNEL_CATALOG 不存在")
    try:
        data = json.loads(CHANNEL_DB.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        if db_optional():
            print(f"WARN CHANNEL_CATALOG 壞檔→空：{e}", file=sys.stderr, flush=True)
            return _empty_channel_catalog()
        raise SystemExit(f"CHANNEL_CATALOG 壞檔：{e}") from e
    if not isinstance(data, dict):
        if db_optional():
            return _empty_channel_catalog()
        raise SystemExit("CHANNEL_CATALOG 須為 object")
    return data


def _channels(data: dict[str, Any]) -> dict[str, Any]:
    ch = data.get("channels")
    if not isinstance(ch, dict):
        return {}
    return ch


def channel_ref_to_key(ref: str, *, data: dict[str, Any] | None = None) -> str:
    """上載指定頻道：A｜B｜登錄鍵｜YouTube UC（UC…）。"""
    raw = (ref or "").strip()
    if not raw:
        raise SystemExit("channel 不可為空")
    if raw.startswith("UC") and len(raw) >= 10:
        cat = data if data is not None else load_catalog()
        for key, ch in _channels(cat).items():
            if not isinstance(ch, dict):
                continue
            if str(ch.get("youtube_channel_id") or "").strip() == raw:
                return key
        raise SystemExit(f"未知 YouTube channel_id={raw!r}（CHANNEL_CATALOG 尚無此 UC）")
    slot = normalize_slot(raw)
    if slot:
        ch = channel_for_slot(slot, data=data or load_catalog())
        if not ch:
            raise SystemExit(f"槽 {slot} 無對應頻道（CHANNEL_CATALOG）")
        return str(ch["id"])
    cat = data if data is not None else load_catalog()
    if raw in _channels(cat):
        return raw
    from production_survive import channel_keys_on_disk, db_optional  # noqa: WPS433

    if db_optional() and raw in channel_keys_on_disk():
        return raw
    for key, ch in _channels(cat).items():
        if isinstance(ch, dict) and raw in (
            str(ch.get("label") or ""),
            str(ch.get("handle") or ""),
        ):
            return key
    raise SystemExit(
        f"未知 channel={raw!r}（可用 A｜B｜xiaomishu｜dahang_kuaixun）"
    )


def youtube_channel_page_url(youtube_channel_id: str | None) -> str | None:
    """YouTube 頻道標準網址（定錨＝UC…）。"""
    uc = (youtube_channel_id or "").strip()
    if uc.startswith("UC") and len(uc) >= 10:
        return f"https://www.youtube.com/channel/{uc}"
    return None


def channel_meta_for_key(channel_ref: str, *, data: dict[str, Any] | None = None) -> dict[str, Any]:
    """登錄鍵 → UC／人眼 label／標準網址。"""
    cat = data if data is not None else load_catalog()
    key = channel_ref_to_key(channel_ref, data=cat)
    ch = _channels(cat).get(key)
    if not isinstance(ch, dict):
        return {"channel_key": key, "channel_id": None, "channel_label": None, "channel_url": None}
    uc = str(ch.get("youtube_channel_id") or "").strip() or None
    return {
        "channel_key": key,
        "channel_id": uc,
        "channel_label": str(ch.get("label") or "").strip() or None,
        "channel_url": youtube_channel_page_url(uc),
    }


def channel_ops_label(channel_ref: str, *, data: dict[str, Any] | None = None) -> str:
    """O25 ⑨營運格：對外頻道名（Studio handle 優先，例 大亨快訊）。"""
    cat = data if data is not None else load_catalog()
    key = channel_ref_to_key(channel_ref, data=cat)
    ch = _channels(cat).get(key)
    if not isinstance(ch, dict):
        return str(key).strip()
    leg = str(ch.get("studio_handle_legacy") or ch.get("handle") or "").strip().lstrip("@")
    if leg:
        return leg
    disp = str(ch.get("studio_display_name") or ch.get("label") or key).strip()
    return disp or key


def channel_key_for_youtube_uc(
    youtube_uc: str, *, data: dict[str, Any] | None = None
) -> str:
    """YouTube UC… → 登錄鍵（無則空）。"""
    uc = (youtube_uc or "").strip()
    if not uc:
        return ""
    cat = data if data is not None else load_catalog()
    for key, ch in _channels(cat).items():
        if isinstance(ch, dict) and str(ch.get("youtube_channel_id") or "").strip() == uc:
            return str(key)
    return ""


def channel_key_for_ops_author(
    author_name: str, *, data: dict[str, Any] | None = None
) -> str:
    """YouTube oembed author_name（例 大亨快訊）→ 登錄鍵。"""
    name = (author_name or "").strip()
    if not name:
        return ""
    cat = data if data is not None else load_catalog()
    for key in _channels(cat):
        if channel_ops_label(key, data=cat) == name:
            return str(key)
        ch = _channels(cat).get(key)
        if isinstance(ch, dict) and str(ch.get("label") or "").strip() == name:
            return str(key)
    return ""


def get_channel(channel_id: str, *, data: dict[str, Any] | None = None) -> dict[str, Any]:
    """channel_id＝登錄鍵（例 dahang_kuaixun），非 YouTube UC…。"""
    cat = data if data is not None else load_catalog()
    key = channel_ref_to_key(channel_id, data=cat) if channel_id else ""
    ch = _channels(cat).get(key)
    if not isinstance(ch, dict):
        from production_survive import channel_keys_on_disk, db_optional  # noqa: WPS433

        if db_optional() and key in channel_keys_on_disk():
            ch = {"label": key, "youtube_channel_id": None, "slot": None}
        else:
            raise SystemExit(f"未知頻道鍵：{key!r}（見 CHANNEL_CATALOG.channels）")
    slot_raw = normalize_slot(str(ch.get("slot") or ""))
    rec = dict(ch)
    rec["id"] = key
    rec["slot"] = slot_raw
    rec["secrets_dir"] = str(secrets_dir_for_channel(key, OPS).relative_to(OUT))
    uc = str(rec.get("youtube_channel_id") or "").strip()
    rec["youtube_channel_url"] = youtube_channel_page_url(uc)
    rec["label"] = str(rec.get("label") or key)
    return rec


def secrets_dir_for_channel(channel_key: str, ops: Path | None = None) -> Path:
    """頻道 plugin OAuth：ops/secrets/channels/<channel_key>/（非 OUT_ENV 選槽）。"""
    from production_survive import db_optional, secrets_dir_for_key  # noqa: WPS433

    ops_p = ops or OPS
    raw = (channel_key or "").strip()
    found = secrets_dir_for_key(raw)
    if found is not None:
        return found
    cat = load_catalog() if (CHANNEL_DB.is_file() or not db_optional()) else _empty_channel_catalog()
    key = channel_ref_to_key(channel_key, data=cat)
    primary = ops_p / "secrets" / "channels" / key
    if primary.is_dir():
        return primary
    ch = _channels(load_catalog()).get(key)
    if isinstance(ch, dict):
        suri = str(ch.get("secrets_uri") or "").strip().lstrip("/")
        if suri:
            from_uri = OUT / suri
            if from_uri.is_dir():
                return from_uri
        slot = normalize_slot(str(ch.get("slot") or ""))
        if slot:
            legacy = ops_p / "secrets" / slot
            if legacy.is_dir():
                return legacy
    return primary


def default_channel_key_for_secrets(*, product_code: str = "flash") -> str:
    """非上載情境之預設 secrets 目錄：只讀本庫 upload_config，不用 hostname。"""
    targets = upload_config_targets(product_code)
    if targets:
        return targets[0]
    from production_survive import channel_keys_on_disk, db_optional  # noqa: WPS433

    cat = load_catalog()
    keys = sorted(k for k in _channels(cat) if isinstance(_channels(cat).get(k), dict))
    if keys:
        return keys[0]
    disk = sorted(channel_keys_on_disk())
    if db_optional() and disk:
        return disk[0]
    raise SystemExit("CHANNEL_CATALOG 無 channel_key（先登錄 channels）")


def default_host_channel_key() -> str:
    """相容舊名；等同 default_channel_key_for_secrets。"""
    return default_channel_key_for_secrets()


def product_default_channel_id(product_code: str, *, data: dict[str, Any] | None = None) -> str:
    cat = data if data is not None else load_catalog()
    defaults = cat.get("product_defaults")
    if not isinstance(defaults, dict):
        raise SystemExit("CHANNEL_CATALOG 缺 product_defaults")
    code = (product_code or "").strip()
    key = defaults.get(code)
    if not isinstance(key, str) or not key.strip():
        raise SystemExit(f"product_defaults 未定義產品：{code!r}")
    return key.strip()


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def upload_config_targets(product_code: str, *, data: dict[str, Any] | None = None) -> list[str]:
    """上載目標（multi）唯讀 runs/CHANNEL_CATALOG.json → upload_config.products[]。"""
    from product_registry import upload_config_product_keys  # noqa: WPS433

    cat = data if data is not None else load_catalog()
    cfg = cat.get("upload_config")
    if not isinstance(cfg, dict):
        return []
    products = cfg.get("products")
    if not isinstance(products, dict):
        return []
    block = None
    for key in upload_config_product_keys(product_code):
        cand = products.get(key)
        if isinstance(cand, dict):
            block = cand
            break
    if not isinstance(block, dict):
        return []
    raw = block.get("targets")
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    for ref in raw:
        r = str(ref).strip()
        if r:
            out.append(channel_ref_to_key(r, data=cat))
    return out


def item_channel_key_list(item: dict[str, Any] | None) -> list[str]:
    """單集目標頻道（可多個）；禁預設。"""
    if not item:
        return []
    raw_keys = item.get("channel_keys")
    if isinstance(raw_keys, list):
        out = [str(k).strip() for k in raw_keys if isinstance(k, (str, int)) and str(k).strip()]
        if out:
            return out
    for field in ("channel_key", "publish_channel_id"):
        val = item.get(field)
        if isinstance(val, str) and val.strip():
            return [val.strip()]
    return []


def resolve_publish_targets(
    *,
    product_code: str,
    slug: str | None = None,
    item: dict[str, Any] | None = None,
    override_channels: list[str] | None = None,
) -> list[dict[str, Any]]:
    """上載目標（可多頻道）；每項＝get_channel 欄位＋ resolved_from。"""
    cat = load_catalog()
    keys: list[str] = []
    source = ""

    if override_channels:
        for ref in override_channels:
            r = (ref or "").strip()
            if not r:
                continue
            keys.append(channel_ref_to_key(r, data=cat))
        source = "cli_override"
    else:
        keys = upload_config_targets(product_code, data=cat)
        source = "upload_config"

    if not keys:
        who = f"slug={slug}" if slug else product_code
        from production_survive import db_optional  # noqa: WPS433

        hint = (
            f"須 CHANNEL_CATALOG.upload_config.products.{product_code}.targets[]"
            if not db_optional()
            else "無 DB 時須 `run_episode … --channel <鍵>`（`ops/secrets/channels/<鍵>/` 須在碟）"
        )
        raise SystemExit(f"拒絕上載｜未指定頻道（{who}）。{hint}")

    out: list[dict[str, Any]] = []
    for key in keys:
        rec = get_channel(key, data=cat)
        rec["resolved_from"] = source
        rec["product_code"] = product_code
        if slug:
            rec["slug"] = slug
        out.append(rec)
    return out


def resolve_publish(
    *,
    product_code: str,
    slug: str | None = None,
    item: dict[str, Any] | None = None,
    override_channel_id: str | None = None,
) -> dict[str, Any]:
    """單頻道（相容）；多目標請用 resolve_publish_targets。"""
    overrides = [override_channel_id] if override_channel_id else None
    targets = resolve_publish_targets(
        product_code=product_code,
        slug=slug,
        item=item,
        override_channels=overrides,
    )
    return targets[0]


def resolve_for_flash_run(
    slug: str,
    *,
    override_channel_id: str | None = None,
) -> dict[str, Any]:
    return resolve_for_flash_targets(slug, override_channels=(
        [override_channel_id] if override_channel_id else None
    ))[0]


def resolve_for_flash_targets(
    slug: str,
    *,
    override_channels: list[str] | None = None,
) -> list[dict[str, Any]]:
    item: dict[str, Any] | None = None
    if FLASH_DB.is_file():
        flash = _load_json(FLASH_DB) or {}
        raw = (flash.get("items") or {}).get(slug)
        if isinstance(raw, dict):
            item = raw
    return resolve_publish_targets(
        product_code="flash",
        slug=slug,
        item=item,
        override_channels=override_channels,
    )


def resolve_for_week_slug(
    slug: str,
    *,
    override_channel_id: str | None = None,
) -> dict[str, Any]:
    item: dict[str, Any] | None = None
    if WEEK_DB.is_file():
        week = _load_json(WEEK_DB) or {}
        raw = (week.get("items") or {}).get(slug)
        if isinstance(raw, dict):
            item = raw
    return resolve_publish(
        product_code="匯報",
        slug=slug,
        item=item,
        override_channel_id=override_channel_id,
    )


def secrets_path_for_publish(rec: dict[str, Any]) -> Path:
    key = str(rec.get("id") or "").strip()
    if not key:
        raise SystemExit("resolve 結果缺 channel id")
    return secrets_dir_for_channel(key, OPS)


def stamp_item_channel_fields(
    item: dict[str, Any],
    *,
    channel_key: str | None = None,
    youtube_channel_id: str | None = None,
    secrets_slot: str | None = None,
    rec: dict[str, Any] | None = None,
) -> None:
    """單集頻道欄（共用 DB）。channel_id＝YouTube UC；channel_key＝登錄鍵。"""
    if rec:
        channel_key = channel_key or rec.get("id")
        youtube_channel_id = youtube_channel_id or rec.get("youtube_channel_id")
        secrets_slot = secrets_slot or rec.get("slot")
    if channel_key:
        item["channel_key"] = channel_key
        item["publish_channel_id"] = channel_key
    if youtube_channel_id:
        item["channel_id"] = youtube_channel_id
        item["publish_youtube_channel_id"] = youtube_channel_id
    if secrets_slot:
        item["publish_secrets_slot"] = secrets_slot


def stamp_item_publish_fields(item: dict[str, Any], rec: dict[str, Any]) -> None:
    stamp_item_channel_fields(item, rec=rec)


def format_publish_banner(rec: dict[str, Any]) -> str:
    yt = rec.get("youtube_channel_id") or "（未登錄 UC）"
    return (
        f"發布頻道＝{rec.get('id')}｜{rec.get('label')}｜"
        f"slot={rec.get('slot')}｜yt={yt}｜來源＝{rec.get('resolved_from')}"
    )


def channel_for_slot(slot: str, *, data: dict[str, Any] | None = None) -> dict[str, Any] | None:
    s = normalize_slot(slot)
    if not s:
        return None
    cat = data if data is not None else load_catalog()
    for key, ch in _channels(cat).items():
        if not isinstance(ch, dict):
            continue
        if normalize_slot(str(ch.get("slot") or "")) == s:
            rec = dict(ch)
            rec["id"] = key
            rec["slot"] = s
            return rec
    return None


def validate_bindings() -> list[str]:
    """回傳問題列表；空＝OK。規則＝CHANNEL_CATALOG.validation。"""
    cat = load_catalog()
    issues: list[str] = []
    v = cat.get("validation") if isinstance(cat.get("validation"), dict) else {}
    required = list(v.get("required_per_channel") or ["label", "youtube_channel_id", "secrets_uri"])
    channel_keys = _channels(cat)
    if not channel_keys:
        issues.append("channels 為空（至少登錄一個頻道）")
    slot_to_key: dict[str, str] = {}
    for key, ch in _channels(cat).items():
        if not isinstance(ch, dict):
            issues.append(f"channels.{key} 非 object")
            continue
        for field in required:
            if not str(ch.get(field) or "").strip():
                issues.append(f"channels.{key} 缺 {field}")
        slot = normalize_slot(str(ch.get("slot") or ""))
        if slot:
            if slot in slot_to_key:
                issues.append(f"legacy slot {slot} 重複：{slot_to_key[slot]} 與 {key}")
            else:
                slot_to_key[slot] = key
    cfg = cat.get("upload_config") if isinstance(cat.get("upload_config"), dict) else {}
    products = cfg.get("products") if isinstance(cfg.get("products"), dict) else {}
    for prod, block in products.items():
        if not isinstance(block, dict):
            continue
        for tgt in block.get("targets") or []:
            tk = str(tgt or "").strip()
            if not tk:
                continue
            if tk not in channel_keys:
                issues.append(f"upload_config.{prod}.targets 未知 channel_key：{tk!r}")
    return issues


def render_channel_self_check() -> str:
    """頻道原子自檢（不列 host／不推本機該用哪槽）。"""
    cat = load_catalog()
    pm = cat.get("plugin_model") if isinstance(cat.get("plugin_model"), dict) else {}
    lines = [
        "頻道原子｜只管 CHANNEL_CATALOG",
        str(pm.get("one_liner") or "—"),
        "",
        "**channels**",
    ]
    for key in sorted(_channels(cat)):
        ch = _channels(cat).get(key)
        if not isinstance(ch, dict):
            continue
        yt = ch.get("youtube_channel_id") or "（待 OAuth／sync）"
        leg = ch.get("slot") or "—"
        sdir = secrets_dir_for_channel(key, OPS)
        try:
            srel = sdir.relative_to(OUT)
        except ValueError:
            srel = sdir
        ok = "OK" if sdir.is_dir() else "MISS"
        lines.append(
            f"- `{key}`｜{ch.get('label') or key}｜legacy_slot={leg}｜UC={yt}｜secrets={ok} `{srel}/`"
        )
    cfg = cat.get("upload_config") if isinstance(cat.get("upload_config"), dict) else {}
    products = cfg.get("products") if isinstance(cfg.get("products"), dict) else {}
    if products:
        lines.extend(["", "**upload_config**（上載組裝用）"])
        for prod, block in sorted(products.items()):
            if not isinstance(block, dict):
                continue
            tg = block.get("targets") or []
            lines.append(f"- {prod} → {', '.join(str(t) for t in tg) or '（空）'}")
    lines.append("")
    lines.append("主機／本機槽 → O20；勿用 hostname 選頻道。")
    return "\n".join(lines)


def render_table() -> str:
    cat = load_catalog()
    lines = [
        "頻道登錄（CHANNEL_CATALOG）",
        f"正本＝{CHANNEL_DB.relative_to(OUT)}",
        "",
        "| 鍵 | 顯示名 | slot | YouTube ID | Gmail |",
        "|---|---|---|---|---|",
    ]
    for key, ch in sorted(_channels(cat).items()):
        if not isinstance(ch, dict):
            continue
        lines.append(
            "| "
            + " | ".join(
                [
                    key,
                    str(ch.get("label") or "—"),
                    str(ch.get("slot") or "—"),
                    str(ch.get("youtube_channel_id") or "—"),
                    str(ch.get("gmail") or "—"),
                ]
            )
            + " |"
        )
    defaults = cat.get("product_defaults")
    if isinstance(defaults, dict):
        lines.append("")
        lines.append("產品預設發布：")
        for prod, cid in sorted(defaults.items()):
            lines.append(f"- **{prod}** → `{cid}`")
    return "\n".join(lines)


def _cli() -> int:
    ap = argparse.ArgumentParser(description="多頻道登錄與發布解析")
    ap.add_argument("--json", action="store_true", help="stdout JSON（全表）")
    ap.add_argument("--resolve", action="store_true", help="解析單集發布頻道")
    ap.add_argument("--product", default="", help="flash｜week")
    ap.add_argument("--slug", default="", help="庫 slug")
    ap.add_argument("--channel", default="", help="覆寫頻道鍵")
    ap.add_argument("--check", action="store_true", help="驗證頻道庫＋upload_config（不讀 host）")
    args = ap.parse_args()

    if args.check:
        issues = validate_bindings()
        if issues:
            for msg in issues:
                print(f"FAIL: {msg}", file=sys.stderr)
            return 2
        print("OK CHANNEL_CATALOG｜頻道原子")
        print(render_channel_self_check())
        return 0

    if args.resolve:
        prod = (args.product or "").strip()
        slug = (args.slug or "").strip()
        override = (args.channel or "").strip() or None
        if prod in ("快訊", "flash"):
            if not slug:
                raise SystemExit("flash 需要 --slug")
            rec = resolve_for_flash_run(slug, override_channel_id=override)
        elif prod == "匯報":
            if not slug:
                raise SystemExit("匯報需要 --slug")
            rec = resolve_for_week_slug(slug, override_channel_id=override)
        elif prod:
            rec = resolve_publish(
                product_code=prod,
                slug=slug or None,
                override_channel_id=override,
            )
        else:
            raise SystemExit("需要 --product flash｜匯報")
        if args.json:
            print(json.dumps(rec, ensure_ascii=False, indent=2))
        else:
            print(format_publish_banner(rec))
            print(f"secrets＝{rec.get('secrets_dir')}")
        return 0

    if args.json:
        print(json.dumps(load_catalog(), ensure_ascii=False, indent=2))
        return 0

    print(render_table())
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())