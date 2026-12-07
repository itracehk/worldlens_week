#!/usr/bin/env python3
"""原子「物」正本備份／還原（硬｜2026-11-28）。

備份根：`backup/`（分類子目類子目錄）｜manifest＝`backup/manifest.jsonl`
事件：每動作 → `catalog_report_emit`（entity_backup｜restore｜diff）

用法：
  python3 ops/system/entity_backup.py backup [--scope 全部|產品|頻道|主機|基建|db|cursor|secrets]
      [--entity product:week|db:flash|cursor:workspace|secrets:workspace|…] [--note …] [--force]
  python3 ops/system/entity_backup.py batch list [--limit 20]
  python3 ops/system/entity_backup.py list [--entity …] [--limit 30]
  python3 ops/system/entity_backup.py restore --entity product:week [--id …] [--dry-run]
  python3 ops/system/entity_backup.py restore --scope 全部 --batch <batch_id>
      [--dry-run] [--confirm-secrets] [--allow-partial] [--no-pre-backup]
  python3 ops/system/entity_backup.py diff --entity product:week
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterator
from zoneinfo import ZoneInfo

from _paths import OUT, setup  # noqa: E402

setup()

from product_prompt_gate import list_statuses, prompt_path_for, status_by_code  # noqa: E402

BACKUP_ROOT = OUT / "backup"
MANIFEST = BACKUP_ROOT / "manifest.jsonl"
BATCHES = BACKUP_ROOT / "batches.jsonl"
ENTITY_WORKERS = BACKUP_ROOT / "ENTITY_WORKERS.json"
INFRA_SET = BACKUP_ROOT / "INFRA_SET.json"
_RESTORE_KIND_ORDER = (
    "product",
    "channel",
    "host",
    "system",
    "db",
    "cursor",
    "secrets",
)
_PRODUCT_PKG = {"flash": "WEEK", "week": "WEEK", "portable": "PORTABLE"}
_SKIP_NAMES = {".DS_Store"}
TZ = ZoneInfo("Asia/Taipei")

ScopeFn = Callable[[], Iterator[tuple[str, str, str]]]  # kind, entity_id, label


def _now_stamp() -> str:
    return datetime.now(TZ).strftime("%Y-%m-%d_%H%M%S")


def _rel(p: Path) -> str:
    try:
        return str(p.relative_to(OUT))
    except ValueError:
        return str(p)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha256_files(paths: list[Path]) -> str:
    h = hashlib.sha256()
    for p in sorted(paths, key=lambda x: str(x)):
        h.update(p.name.encode())
        h.update(_sha256_file(p).encode())
    return h.hexdigest()


def _event_host() -> str:
    h = (os.environ.get("WORLDLENS_HOST") or "").strip()
    if h:
        return h
    try:
        import socket

        return socket.gethostname().split(".")[0] or "MBP"
    except OSError:
        return "MBP"


def _emit(
    action: str,
    *,
    kind: str,
    entity_id: str,
    label: str,
    result: str,
    note: str = "",
    extra: dict[str, Any] | None = None,
) -> None:
    payload: dict[str, Any] = {
        "entity_kind": kind,
        "entity_id": entity_id,
        "label": label,
        "result": result,
    }
    if extra:
        payload.update(extra)
    note_s = "｜".join(x for x in (note, f"result={result}", f"{kind}:{entity_id}") if x)
    try:
        from catalog_report_emit import emit  # noqa: WPS433

        emit(
            host=_event_host(),
            action=action,
            slug=None,
            note=note_s,
            refresh=False,
            notify=False,
            payload=payload,
        )
    except Exception as e:  # noqa: BLE001
        print(f"[entity_backup] WARN event: {type(e).__name__}: {e}", file=sys.stderr)


def _load_manifest() -> list[dict[str, Any]]:
    if not MANIFEST.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        rows.append(json.loads(line))
    return rows


def _load_entity_workers() -> dict[str, Any]:
    if not ENTITY_WORKERS.is_file():
        return {}
    return json.loads(ENTITY_WORKERS.read_text(encoding="utf-8"))


def _load_infra_set() -> dict[str, Any]:
    if not INFRA_SET.is_file():
        return {}
    return json.loads(INFRA_SET.read_text(encoding="utf-8"))


def _infra_spec(kind: str, entity_id: str) -> dict[str, Any] | None:
    entities = _load_infra_set().get("entities") or {}
    spec = entities.get(f"{kind}:{entity_id}")
    return spec if isinstance(spec, dict) else None


def _paths_from_spec(spec: dict[str, Any]) -> list[Path]:
    paths: list[Path] = []
    for rel in spec.get("files") or []:
        p = OUT / str(rel)
        if p.is_file():
            paths.append(p)
    for drel in spec.get("dirs") or []:
        root = OUT / str(drel)
        if not root.is_dir():
            continue
        for f in sorted(root.rglob("*")):
            if not f.is_file():
                continue
            if f.name in _SKIP_NAMES:
                continue
            paths.append(f)
    return paths


def _iter_infra_entities(*, kind_prefix: str | None = None) -> Iterator[tuple[str, str, str]]:
    for key, spec in (_load_infra_set().get("entities") or {}).items():
        if not isinstance(spec, dict) or ":" not in key:
            continue
        kind, eid = key.split(":", 1)
        if kind_prefix and kind != kind_prefix:
            continue
        yield kind, eid, str(spec.get("label") or eid)


def _worker_relpaths(kind: str, entity_id: str) -> list[str]:
    out: list[str] = []
    if kind == "product":
        pkg = _PRODUCT_PKG.get(entity_id)
        if pkg:
            bf = OUT / "ops" / "template" / pkg / "BACKUP_SET.json"
            if bf.is_file():
                data = json.loads(bf.read_text(encoding="utf-8"))
                out.extend(data.get("workers") or [])
                out.extend(data.get("prompt_parts") or [])
    reg = _load_entity_workers()
    block = reg.get(kind) if isinstance(reg.get(kind), dict) else {}
    if kind == "host":
        out.extend(block.get("_default") or [])
    else:
        out.extend(block.get(entity_id) or [])
    return out


def snapshot_paths(kind: str, entity_id: str) -> list[Path]:
    """正本門牌／庫 ＋ 該物不可替代工人（BACKUP_SET／ENTITY_WORKERS）。"""
    paths = list(_canon_paths(kind, entity_id))
    seen = {_rel(p) for p in paths}
    for rel in _worker_relpaths(kind, entity_id):
        p = OUT / rel
        if p.is_file() and rel not in seen:
            paths.append(p)
            seen.add(rel)
    return paths


def _append_manifest(row: dict[str, Any]) -> None:
    BACKUP_ROOT.mkdir(parents=True, exist_ok=True)
    with MANIFEST.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def _append_batch(row: dict[str, Any]) -> None:
    BACKUP_ROOT.mkdir(parents=True, exist_ok=True)
    with BATCHES.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def _load_batches() -> list[dict[str, Any]]:
    if not BATCHES.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in BATCHES.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def _batch_record(batch_id: str) -> dict[str, Any] | None:
    rows = [r for r in _load_batches() if r.get("batch_id") == batch_id]
    return rows[-1] if rows else None


def _expected_full_scope_entities() -> list[tuple[str, str, str]]:
    return list(iter_scope("全部"))


def _restore_sort_key(ent: dict[str, Any]) -> tuple[int, str, str]:
    kind = str(ent.get("entity_kind") or "")
    eid = str(ent.get("entity_id") or "")
    try_idx = _RESTORE_KIND_ORDER.index(kind) if kind in _RESTORE_KIND_ORDER else 50
    if kind == "system" and eid == "ops_catalog":
        try_idx = 96
    return (try_idx, kind, eid)


def _entity_key(kind: str, entity_id: str) -> str:
    return f"{kind}:{entity_id}"


def _latest(kind: str, entity_id: str) -> dict[str, Any] | None:
    rows = [
        r
        for r in _load_manifest()
        if r.get("entity_kind") == kind and r.get("entity_id") == entity_id
    ]
    if not rows:
        uid = entity_id
        if kind == "product":
            rows = [r for r in _load_manifest() if r.get("uid") == uid]
    if not rows:
        return None
    return max(rows, key=lambda r: r.get("backup_id") or "")


def _uid_for_product_code(code: str) -> str:
    st = status_by_code().get(code.strip())
    if not st:
        raise SystemExit(f"未知產品：{code}")
    item = st.get("item") or {}
    return str(item.get("uid") or code).strip() or code


def _iter_products() -> Iterator[tuple[str, str, str]]:
    for s in list_statuses():
        if not s.get("online"):
            continue
        code = str(s["code"])
        uid = _uid_for_product_code(code)
        yield "product", uid, code


def _iter_hosts() -> Iterator[tuple[str, str, str]]:
    cat = OUT / "runs" / "HOST_CATALOG.json"
    if not cat.is_file():
        return
    data = json.loads(cat.read_text(encoding="utf-8"))
    for hid in (data.get("hosts") or {}):
        yield "host", str(hid), str(hid)[:8]


def _canon_paths(kind: str, entity_id: str) -> list[Path]:
    if kind == "product":
        code = entity_id
        for s in list_statuses():
            c = str(s["code"])
            uid = _uid_for_product_code(c)
            if entity_id in (c, uid):
                code = c
                break
        s = status_by_code().get(code)
        if not s:
            raise SystemExit(f"未知產品 entity_id={entity_id}")
        p = prompt_path_for(s["item"])
        if not p or not p.is_file():
            raise SystemExit(f"缺門牌｜{code}")
        return [p]
    if kind == "channel" and entity_id == "catalog":
        p = OUT / "runs" / "CHANNEL_CATALOG.json"
        if not p.is_file():
            raise SystemExit("缺 CHANNEL_CATALOG.json")
        return [p]
    if kind == "host":
        base = OUT / "ops" / "host" / entity_id
        paths = [base / "HOST_JOBS.conf", base / "host-detail.json"]
        paths = [p for p in paths if p.is_file()]
        if not paths:
            raise SystemExit(f"缺主機正本｜{entity_id}")
        return paths
    if kind == "system":
        mapping = {
            "ops_catalog": OUT / "runs" / "OPS_CATALOG.json",
            "host_catalog": OUT / "runs" / "HOST_CATALOG.json",
            "channel_catalog": OUT / "runs" / "CHANNEL_CATALOG.json",
        }
        p = mapping.get(entity_id)
        if not p or not p.is_file():
            raise SystemExit(f"缺基建正本｜system:{entity_id}")
        return [p]
    spec = _infra_spec(kind, entity_id)
    if spec:
        paths = _paths_from_spec(spec)
        if not paths:
            raise SystemExit(f"基建物無可備份檔｜{kind}:{entity_id}")
        return paths
    raise SystemExit(f"未知物｜{kind}:{entity_id}")


def _backup_dir(kind: str, entity_id: str) -> Path:
    if kind == "product":
        return BACKUP_ROOT / "product" / entity_id
    if kind == "channel":
        return BACKUP_ROOT / "channel" / entity_id
    if kind == "host":
        return BACKUP_ROOT / "host" / entity_id
    if kind == "system":
        return BACKUP_ROOT / "system" / entity_id
    if kind in ("cursor", "db", "secrets"):
        return BACKUP_ROOT / kind / entity_id
    return BACKUP_ROOT / kind / entity_id


def backup_one(
    kind: str,
    entity_id: str,
    label: str,
    *,
    note: str,
    force: bool,
    batch_id: str = "",
) -> dict[str, Any] | None:
    paths = snapshot_paths(kind, entity_id)
    digest = _sha256_files(paths)
    latest = _latest(kind, entity_id)
    if latest and latest.get("sha256") == digest and not force:
        print(f"unchanged｜{kind}:{label}｜sha256={digest[:8]}…")
        extra: dict[str, Any] = {
            "sha256": digest,
            "backup_id": latest.get("backup_id"),
        }
        if batch_id:
            extra["batch_id"] = batch_id
        _emit(
            "entity_backup",
            kind=kind,
            entity_id=entity_id,
            label=label,
            result="unchanged",
            note=note,
            extra=extra,
        )
        out = dict(latest)
        out["_result"] = "unchanged"
        return out
    stamp = _now_stamp()
    dest_dir = _backup_dir(kind, entity_id) / stamp
    dest_dir.mkdir(parents=True, exist_ok=True)
    files_meta: list[dict[str, str]] = []
    for src in paths:
        rel = _rel(src)
        dest = dest_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        files_meta.append({"canon_rel": rel, "backup_rel": _rel(dest)})
    spec = _infra_spec(kind, entity_id)
    sensitive = bool(spec and spec.get("sensitive"))
    row = {
        "backup_id": stamp,
        "entity_kind": kind,
        "entity_id": entity_id,
        "label": label,
        "sha256": digest,
        "bytes": sum((OUT / m["backup_rel"]).stat().st_size for m in files_meta),
        "files": files_meta,
        "sensitive": sensitive,
        "note": (note or "").strip(),
        "created_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "uid": entity_id if kind == "product" else None,
        "code": label if kind == "product" else None,
        "backup_rel": files_meta[0]["backup_rel"] if len(files_meta) == 1 else _rel(dest_dir),
        "prompt_rel": files_meta[0]["canon_rel"] if kind == "product" and files_meta else None,
    }
    if batch_id:
        row["batch_id"] = batch_id
    _append_manifest(row)
    n_workers = max(0, len(files_meta) - len(_canon_paths(kind, entity_id)))
    sens = "｜敏感" if sensitive else ""
    print(
        f"backup OK｜{kind}:{label}｜{len(files_meta)} files（工人+{n_workers}）{sens}"
        f"｜sha256={digest[:8]}"
    )
    _emit(
        "entity_backup",
        kind=kind,
        entity_id=entity_id,
        label=label,
        result="ok",
        note=note,
        extra={
            "backup_id": stamp,
            "sha256": digest,
            "backup_rel": row["backup_rel"],
            "file_count": len(files_meta),
            "worker_count": n_workers,
            **({"batch_id": batch_id} if batch_id else {}),
        },
    )
    row["_result"] = "ok"
    return row


def restore_one(
    kind: str,
    entity_id: str,
    label: str,
    *,
    backup_id: str,
    dry_run: bool,
    batch_id: str = "",
    pre_backup: bool = True,
) -> int:
    bid = backup_id
    if not bid:
        row = _latest(kind, entity_id)
    else:
        rows = [
            r
            for r in _load_manifest()
            if r.get("entity_kind") == kind
            and r.get("entity_id") == entity_id
            and r.get("backup_id") == bid
        ]
        row = rows[-1] if rows else None
    if not row:
        raise SystemExit(f"無備份｜{kind}:{entity_id}")
    files = row.get("files")
    if not files and row.get("backup_rel"):
        files = [{"backup_rel": row["backup_rel"], "canon_rel": row.get("prompt_rel") or ""}]
    if not files:
        raise SystemExit("manifest 缺 files")
    if dry_run:
        print(f"dry-run restore｜{kind}:{label}←{row.get('backup_id')}")
        ex: dict[str, Any] = {"backup_id": row.get("backup_id")}
        if batch_id:
            ex["batch_id"] = batch_id
        _emit(
            "entity_restore",
            kind=kind,
            entity_id=entity_id,
            label=label,
            result="dry_run",
            extra=ex,
        )
        return 0
    if pre_backup:
        backup_one(kind, entity_id, label, note="restore前自動快照", force=False)
    for item in files:
        canon_rel = (item.get("canon_rel") or "").strip()
        if not canon_rel:
            continue
        src = OUT / item["backup_rel"]
        if not src.is_file():
            raise SystemExit(f"備份檔不存在｜{item['backup_rel']}")
        dest = OUT / canon_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
    print(f"restore OK｜{kind}:{label}←{row.get('backup_id')}")
    ex_ok: dict[str, Any] = {"backup_id": row.get("backup_id")}
    if batch_id:
        ex_ok["batch_id"] = batch_id
    _emit(
        "entity_restore",
        kind=kind,
        entity_id=entity_id,
        label=label,
        result="ok",
        extra=ex_ok,
    )
    return 0


def _batch_entity_entry(
    kind: str,
    entity_id: str,
    label: str,
    row: dict[str, Any] | None,
    *,
    result: str,
) -> dict[str, Any]:
    bid = (row or {}).get("backup_id") or ""
    return {
        "entity_kind": kind,
        "entity_id": entity_id,
        "label": label,
        "backup_id": bid,
        "result": result,
        "sha256": (row or {}).get("sha256"),
    }


def backup_batch_finalize(
    batch_id: str,
    *,
    note: str,
    entities: list[dict[str, Any]],
    complete: bool,
) -> None:
    ok_n = sum(1 for e in entities if e.get("result") == "ok")
    unch = sum(1 for e in entities if e.get("result") == "unchanged")
    fail_n = sum(1 for e in entities if e.get("result") == "fail")
    row = {
        "batch_id": batch_id,
        "note": (note or "").strip(),
        "created_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "host": _event_host(),
        "scope": "全部",
        "complete": complete,
        "entity_count": len(entities),
        "counts": {"ok": ok_n, "unchanged": unch, "fail": fail_n},
        "entities": entities,
    }
    _append_batch(row)
    _emit(
        "entity_backup_batch",
        kind="batch",
        entity_id=batch_id,
        label="全系統備份",
        result="ok" if complete and fail_n == 0 else "partial",
        note=note,
        extra={
            "batch_id": batch_id,
            "complete": complete,
            "entity_count": len(entities),
            "counts": row["counts"],
        },
    )
    print(f"batch_id={batch_id}｜complete={complete}｜ok={ok_n} unchanged={unch} fail={fail_n}")


def restore_batch(
    batch_id: str,
    *,
    dry_run: bool,
    confirm_secrets: bool,
    allow_partial: bool,
    pre_backup: bool,
) -> int:
    batch = _batch_record(batch_id)
    if not batch:
        raise SystemExit(f"無 batch｜{batch_id}")
    if not batch.get("complete"):
        raise SystemExit(f"batch 未完成｜{batch_id}（禁還原）")
    ents = list(batch.get("entities") or [])
    if not ents:
        raise SystemExit(f"batch 無 entities｜{batch_id}")

    expected = _expected_full_scope_entities()
    exp_keys = {_entity_key(k, e) for k, e, _ in expected}
    got_keys = {_entity_key(str(x.get("entity_kind")), str(x.get("entity_id"))) for x in ents}
    missing = exp_keys - got_keys
    if missing and not allow_partial:
        raise SystemExit(
            f"batch 缺物｜{len(missing)} 個：{', '.join(sorted(missing)[:8])}"
            f"{'…' if len(missing) > 8 else ''}（要略過請 --allow-partial）"
        )

    has_secrets = any(str(x.get("entity_kind")) == "secrets" for x in ents)
    if has_secrets and not confirm_secrets and not dry_run:
        raise SystemExit("含 secrets｜需 --confirm-secrets")

    ents.sort(key=_restore_sort_key)
    ents_summ = [
        f"{x.get('entity_kind')}:{x.get('label') or x.get('entity_id')}←{x.get('backup_id')}"
        for x in ents
    ]
    print(f"restore batch｜{batch_id}｜{len(ents)} 物" + ("｜dry-run" if dry_run else ""))
    for line in ents_summ:
        print(f"  · {line}")

    _emit(
        "entity_restore_batch",
        kind="batch",
        entity_id=batch_id,
        label="全系統還原",
        result="dry_run" if dry_run else "started",
        note=batch.get("note") or "",
        extra={"batch_id": batch_id, "entity_count": len(ents), "dry_run": dry_run},
    )

    fail: list[str] = []
    for ent in ents:
        kind = str(ent.get("entity_kind") or "")
        eid = str(ent.get("entity_id") or "")
        label = str(ent.get("label") or resolve_label(kind, eid))
        bid = str(ent.get("backup_id") or "")
        if not bid:
            msg = f"缺 backup_id｜{kind}:{eid}"
            fail.append(msg)
            print(msg, file=sys.stderr)
            if not allow_partial:
                break
            continue
        try:
            rc = restore_one(
                kind,
                eid,
                label,
                backup_id=bid,
                dry_run=dry_run,
                batch_id=batch_id,
                pre_backup=pre_backup and not dry_run,
            )
            if rc != 0:
                fail.append(f"{kind}:{eid}")
        except SystemExit as ex:
            fail.append(f"{kind}:{eid}｜{ex}")
            print(ex, file=sys.stderr)
            if not allow_partial:
                break

    if fail:
        _emit(
            "entity_restore_batch",
            kind="batch",
            entity_id=batch_id,
            label="全系統還原",
            result="fail",
            extra={"batch_id": batch_id, "failed": fail[:20]},
        )
        raise SystemExit(f"batch 還原失敗｜{len(fail)} 物")

    _emit(
        "entity_restore_batch",
        kind="batch",
        entity_id=batch_id,
        label="全系統還原",
        result="ok" if not dry_run else "dry_run",
        extra={"batch_id": batch_id, "entity_count": len(ents)},
    )
    print(f"restore batch OK｜{batch_id}")
    return 0


def diff_one(kind: str, entity_id: str, label: str) -> int:
    row = _latest(kind, entity_id)
    if not row:
        raise SystemExit(f"無備份｜{kind}:{entity_id}")
    cur = _sha256_files(snapshot_paths(kind, entity_id))
    old = row.get("sha256") or ""
    if not old and row.get("backup_rel"):
        bp = OUT / row["backup_rel"]
        if bp.is_file():
            old = _sha256_file(bp)
    if cur == old:
        print(f"same｜{kind}:{label}")
        _emit(
            "entity_diff",
            kind=kind,
            entity_id=entity_id,
            label=label,
            result="same",
            extra={"backup_id": row.get("backup_id")},
        )
        return 0
    print(f"diff｜{kind}:{label}｜現行 {cur[:8]}… ≠ 備份 {old[:8]}…")
    _emit(
        "entity_diff",
        kind=kind,
        entity_id=entity_id,
        label=label,
        result="diff",
        extra={"sha256_current": cur, "sha256_backup": old},
    )
    return 1


def parse_entity(spec: str) -> tuple[str, str]:
    spec = (spec or "").strip()
    if ":" in spec:
        k, e = spec.split(":", 1)
        k = k.strip().lower()
        e = e.strip()
        if k == "product":
            try:
                return k, _uid_for_product_code(e)
            except SystemExit:
                pass
        return k, e
    if spec in ("快訊", "匯報", "外攜短卡") or status_by_code().get(spec):
        return "product", _uid_for_product_code(spec)
    raise SystemExit(f"entity 格式｜kind:id｜例 product:week｜host:<uuid>")


def resolve_label(kind: str, entity_id: str) -> str:
    if kind == "product":
        for s in list_statuses():
            if _uid_for_product_code(s["code"]) == entity_id or s["code"] == entity_id:
                return str(s["code"])
        return entity_id
    if kind == "system":
        return entity_id
    if kind == "channel":
        return "CHANNEL_CATALOG"
    spec = _infra_spec(kind, entity_id)
    if spec and spec.get("label"):
        return str(spec["label"])
    return entity_id[:12] if len(entity_id) > 12 else entity_id


def iter_scope(scope: str) -> Iterator[tuple[str, str, str]]:
    scope = (scope or "全部").strip()
    if scope in ("全部", "all", "*"):
        yield from _iter_products()
        yield "channel", "catalog", "頻道庫"
        yield from _iter_hosts()
        for sid in ("ops_catalog", "host_catalog", "channel_catalog"):
            yield "system", sid, sid
        yield from _iter_infra_entities()
        return
    if scope in ("產品", "product", "products"):
        yield from _iter_products()
        return
    if scope in ("頻道", "channel"):
        yield "channel", "catalog", "頻道庫"
        return
    if scope in ("主機", "host", "hosts"):
        yield from _iter_hosts()
        return
    if scope in ("基建", "system", "infra"):
        for sid in ("ops_catalog", "host_catalog", "channel_catalog"):
            yield "system", sid, sid
        yield from _iter_infra_entities()
        return
    if scope in ("db", "database"):
        yield from _iter_infra_entities(kind_prefix="db")
        return
    if scope in ("cursor",):
        yield from _iter_infra_entities(kind_prefix="cursor")
        return
    if scope in ("secrets", "金鑰"):
        yield from _iter_infra_entities(kind_prefix="secrets")
        return
    k, e = parse_entity(scope)
    yield k, e, resolve_label(k, e)


def main() -> int:
    ap = argparse.ArgumentParser(description="原子物正本備份／還原")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_b = sub.add_parser("backup")
    p_b.add_argument(
        "--scope",
        default="",
        help="全部｜產品｜頻道｜主機｜基建｜db｜cursor｜secrets",
    )
    p_b.add_argument("--entity", default="", help="例 product:week｜host:<id>")
    p_b.add_argument("--note", default="")
    p_b.add_argument("--force", action="store_true")
    p_b.set_defaults(func=lambda a: _cmd_backup(a))

    p_l = sub.add_parser("list")
    p_l.add_argument("--entity", default="")
    p_l.add_argument("--limit", type=int, default=40)
    p_l.set_defaults(func=lambda a: _cmd_list(a))

    p_bl = sub.add_parser("batch")
    p_bl_sub = p_bl.add_subparsers(dest="batch_cmd", required=True)
    p_bll = p_bl_sub.add_parser("list")
    p_bll.add_argument("--limit", type=int, default=20)
    p_bll.set_defaults(func=lambda a: _cmd_batch_list(a))

    p_r = sub.add_parser("restore")
    p_r.add_argument("--entity", default="")
    p_r.add_argument("--scope", default="")
    p_r.add_argument("--batch", default="")
    p_r.add_argument("--id", default="")
    p_r.add_argument("--dry-run", action="store_true")
    p_r.add_argument("--confirm-secrets", action="store_true")
    p_r.add_argument("--allow-partial", action="store_true")
    p_r.add_argument("--no-pre-backup", action="store_true")
    p_r.set_defaults(func=lambda a: _cmd_restore(a))

    p_d = sub.add_parser("diff")
    p_d.add_argument("--entity", required=True)
    p_d.set_defaults(func=lambda a: _cmd_diff(a))

    args = ap.parse_args()
    return int(args.func(args))


def _cmd_backup(args: argparse.Namespace) -> int:
    targets: list[tuple[str, str, str]] = []
    if args.entity:
        k, e = parse_entity(args.entity)
        targets = [(k, e, resolve_label(k, e))]
    else:
        scope = args.scope or "全部"
        targets = list(iter_scope(scope))
    scope_name = (args.scope or "全部").strip() if not args.entity else ""
    is_full = not args.entity and scope_name in ("全部", "all", "*")
    batch_id = _now_stamp() if is_full else ""
    batch_entities: list[dict[str, Any]] = []
    batch_complete = True
    for kind, eid, label in targets:
        try:
            row = backup_one(
                kind,
                eid,
                label,
                note=args.note or "",
                force=args.force,
                batch_id=batch_id,
            )
            if is_full:
                if row is None:
                    batch_entities.append(
                        _batch_entity_entry(kind, eid, label, _latest(kind, eid), result="fail")
                    )
                    batch_complete = False
                    continue
                res = str(row.pop("_result", "ok"))
                batch_entities.append(_batch_entity_entry(kind, eid, label, row, result=res))
        except SystemExit as ex:
            print(ex, file=sys.stderr)
            if is_full:
                batch_entities.append(
                    _batch_entity_entry(kind, eid, label, _latest(kind, eid), result="fail")
                )
                batch_complete = False
        except OSError as ex:
            print(f"skip｜{kind}:{label}｜{ex}", file=sys.stderr)
            if is_full:
                batch_entities.append(
                    _batch_entity_entry(kind, eid, label, _latest(kind, eid), result="fail")
                )
                batch_complete = False
    if is_full and batch_entities:
        backup_batch_finalize(
            batch_id,
            note=args.note or "",
            entities=batch_entities,
            complete=batch_complete,
        )
    return 0


def _cmd_list(args: argparse.Namespace) -> int:
    rows = _load_manifest()
    if args.entity:
        k, e = parse_entity(args.entity)
        rows = [r for r in rows if r.get("entity_kind") == k and r.get("entity_id") == e]
    rows.sort(key=lambda r: r.get("backup_id") or "", reverse=True)
    if not rows:
        print("(無備份)")
        return 0
    print("| backup_id | kind | entity | label | sha256 | note |")
    print("|---|---|---|---|---|---|")
    for r in rows[: int(args.limit)]:
        print(
            f"| {r.get('backup_id')} | {r.get('entity_kind')} | {r.get('entity_id')} "
            f"| {r.get('label')} | `{str(r.get('sha256', ''))[:8]}` | {r.get('note') or '—'} |"
        )
    return 0


def _cmd_batch_list(args: argparse.Namespace) -> int:
    rows = _load_batches()
    rows.sort(key=lambda r: r.get("batch_id") or "", reverse=True)
    if not rows:
        print("(無 batch)")
        return 0
    print("| batch_id | complete | entities | ok | unchanged | fail | note |")
    print("|---|---|---|---|---|---|---|")
    for r in rows[: int(args.limit)]:
        c = r.get("counts") or {}
        print(
            f"| {r.get('batch_id')} | {r.get('complete')} | {r.get('entity_count')} "
            f"| {c.get('ok', '—')} | {c.get('unchanged', '—')} | {c.get('fail', '—')} "
            f"| {r.get('note') or '—'} |"
        )
    return 0


def _cmd_restore(args: argparse.Namespace) -> int:
    scope = (args.scope or "").strip()
    batch = (args.batch or "").strip()
    if batch and scope in ("全部", "all", "*"):
        return restore_batch(
            batch,
            dry_run=args.dry_run,
            confirm_secrets=args.confirm_secrets,
            allow_partial=args.allow_partial,
            pre_backup=not args.no_pre_backup,
        )
    if not args.entity:
        raise SystemExit("需 --entity … 或 --scope 全部 --batch <batch_id>")
    k, e = parse_entity(args.entity)
    label = resolve_label(k, e)
    bid = (args.id or "").strip()
    return restore_one(k, e, label, backup_id=bid, dry_run=args.dry_run)


def _cmd_diff(args: argparse.Namespace) -> int:
    k, e = parse_entity(args.entity)
    return diff_one(k, e, resolve_label(k, e))


if __name__ == "__main__":
    raise SystemExit(main())