#!/usr/bin/env python3
"""分類標記 → 可攜包 → 產品門牌備份 → 輸出 `prompt_backup/<stamp>/`（硬｜2026-11-29）。

1. 刷新 `ops/template/PROMPT_CATALOG.json`
2. 驗證快訊／週報分檔
3. `entity_backup` 三產品門牌（`backup/product/`）
4. 匯出可攜包＋`CLASSIFICATION.tsv` → `prompt_backup/<stamp>/` 並鏡像各產品 `export/`

用法：
  OUT_ROOT="$(pwd -L)" python3 ops/template/prompt_backup_export.py
  OUT_ROOT="$(pwd -L)" python3 ops/template/prompt_backup_export.py --skip-backup
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

TEMPLATE = Path(__file__).resolve().parent
OUT = TEMPLATE.parent.parent

sys.path.insert(0, str(TEMPLATE))
sys.path.insert(0, str(OUT / "ops" / "system"))

from prompt_manifest_tsv import manifest_classification_tsv  # noqa: E402

TZ = ZoneInfo("Asia/Taipei")


def _stamp() -> str:
    return datetime.now(TZ).strftime("%Y-%m-%d_%H%M%S")


def _run_py(script: Path, *args: str) -> None:
    env = {**os.environ, "OUT_ROOT": str(OUT)}
    r = subprocess.run(
        [sys.executable, str(script), *args],
        cwd=str(OUT),
        env=env,
        check=False,
    )
    if r.returncode != 0:
        raise SystemExit(f"失敗｜{script.name} {' '.join(args)}｜exit={r.returncode}")


def _export_portable(pkg_name: str, dest: Path) -> None:
    if pkg_name == "FLASH":
        sys.path.insert(0, str(TEMPLATE / "FLASH"))
        from flash_prompt_io import export_portable  # noqa: WPS433

        export_portable(dest)
        return
    if pkg_name == "WEEK":
        sys.path.insert(0, str(TEMPLATE / "WEEK"))
        from week_prompt_io import export_portable  # noqa: WPS433

        export_portable(dest)
        return
    if pkg_name == "PORTABLE":
        dest.mkdir(parents=True, exist_ok=True)
        pkg = TEMPLATE / "PORTABLE"
        for name in ("PROMPT.md", "PACKAGE.txt"):
            src = pkg / name
            if src.is_file():
                shutil.copy2(src, dest / name)
        parts = [
            {
                "id": "door",
                "file": "ops/template/PORTABLE/PROMPT.md",
                "label": "外攜短卡門牌",
                "lifecycle": "外平台貼文",
                "phase": "外平台",
                "command": "",
            }
        ]
        tsv = manifest_classification_tsv(parts)
        (dest / "CLASSIFICATION.tsv").write_text(tsv, encoding="utf-8")
        (dest / "MANIFEST.txt").write_text(tsv, encoding="utf-8")
        return
    raise SystemExit(f"未知產品包 {pkg_name}")


def _backup_products(note: str) -> list[dict]:
    from entity_backup import _uid_for_product_code, backup_one  # noqa: WPS433
    from product_prompt_gate import list_statuses  # noqa: WPS433

    rows: list[dict] = []
    for st in list_statuses():
        if not st.get("online"):
            continue
        code = st["code"]
        uid = _uid_for_product_code(code)
        row = backup_one(
            "product",
            uid,
            code,
            note=note,
            force=False,
        )
        if row:
            rows.append(
                {
                    "product_code": code,
                    "entity_uid": uid,
                    "backup_id": row.get("backup_id"),
                    "backup_rel": row.get("backup_rel"),
                    "sha256": row.get("sha256"),
                    "result": row.get("_result") or row.get("result") or "ok",
                }
            )
    return rows


def _emit_export(stamp: str, dest_rel: str, backups: list[dict]) -> None:
    try:
        from catalog_report_emit import emit  # noqa: WPS433

        host = os.environ.get("WORLDLENS_HOST") or os.uname().nodename
        emit(
            host=host,
            action="update",
            note=f"prompt_backup匯出｜{dest_rel}",
            notify=False,
            payload={
                "schema": "worldlens.prompt_backup_export/v1",
                "stamp": stamp,
                "dest_rel": dest_rel,
                "product_backups": backups,
            },
        )
    except Exception as e:  # noqa: BLE001
        print(f"WARN emit｜{type(e).__name__}: {e}", file=sys.stderr)


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="分類標記打包備份→prompt_backup/")
    ap.add_argument("--skip-backup", action="store_true", help="略過 backup/product（只匯出）")
    ap.add_argument("--force-backup", action="store_true", help="強制新產品快照")
    args = ap.parse_args()

    _run_py(TEMPLATE / "prompt_catalog_refresh.py")
    _run_py(TEMPLATE / "FLASH" / "flash_prompt_io.py", "--verify")
    _run_py(TEMPLATE / "WEEK" / "week_prompt_io.py", "--verify")

    note = "prompt_backup匯出"
    backups: list[dict] = []
    if not args.skip_backup:
        if args.force_backup:
            _run_py(OUT / "ops/system/product_prompt_backup.py", "backup", "--product", "全部", "--note", note, "--force")
            from entity_backup import _load_manifest  # noqa: WPS433
            from product_prompt_gate import list_statuses  # noqa: WPS433
            from entity_backup import _uid_for_product_code  # noqa: WPS433

            man = _load_manifest()
            for st in list_statuses():
                if not st.get("online"):
                    continue
                uid = _uid_for_product_code(st["code"])
                hit = next(
                    (
                        r
                        for r in man
                        if r.get("entity_kind") == "product" and r.get("entity_id") == uid
                    ),
                    None,
                )
                if hit:
                    backups.append(
                        {
                            "product_code": st["code"],
                            "entity_uid": uid,
                            "backup_id": hit.get("backup_id"),
                            "backup_rel": hit.get("backup_rel"),
                            "sha256": hit.get("sha256"),
                            "result": "ok",
                        }
                    )
        else:
            backups = _backup_products(note)

    stamp = _stamp()
    root = OUT / "prompt_backup" / stamp
    root.mkdir(parents=True, exist_ok=True)

    packs = [
        ("快訊", "FLASH", "flash"),
        ("週報", "WEEK", "week"),
        ("外攜短卡", "PORTABLE", "portable"),
    ]
    for _label, pkg, sub in packs:
        out = root / sub
        _export_portable(pkg, out)
        mirror = TEMPLATE / pkg / "export" / ("portable_prompts" if pkg != "PORTABLE" else "")
        if pkg == "PORTABLE":
            mirror = TEMPLATE / "PORTABLE" / "export"
        mirror.mkdir(parents=True, exist_ok=True)
        for child in out.iterdir():
            if child.is_file():
                shutil.copy2(child, mirror / child.name)

    catalog = TEMPLATE / "PROMPT_CATALOG.json"
    if catalog.is_file():
        shutil.copy2(catalog, root / "PROMPT_CATALOG.json")

    index = {
        "schema": "worldlens.prompt_backup_index/v1",
        "stamp": stamp,
        "created_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "dest_rel": _rel(root),
        "product_backups": backups,
        "products": [
            {"code": code, "export_subdir": sub, "classification": f"{sub}/CLASSIFICATION.tsv"}
            for code, _pkg, sub in packs
        ],
    }
    (root / "INDEX.json").write_text(
        json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        f"# prompt 匯出包｜{stamp}",
        "",
        "| 產品 | 目錄 | 分類標記 |",
        "|---|---|---|",
    ]
    for code, _pkg, sub in packs:
        lines.append(f"| **{code}** | `{sub}/` | `{sub}/CLASSIFICATION.tsv` |")
    lines.extend(
        [
            "",
            f"- 總索引：`PROMPT_CATALOG.json`",
            f"- 實體備份：見 `INDEX.json` → `product_backups`（庫 `backup/product/`）",
            "",
            "工人：`ops/template/prompt_backup_export.py`",
        ]
    )
    (root / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    latest = OUT / "prompt_backup" / "latest"
    if latest.is_symlink() or latest.exists():
        if latest.is_symlink():
            latest.unlink()
        elif latest.is_dir():
            shutil.rmtree(latest)
        else:
            latest.unlink()
    latest.symlink_to(stamp, target_is_directory=True)

    dest_rel = _rel(root)
    print(f"OK｜{dest_rel}｜latest→{stamp}")
    _emit_export(stamp, dest_rel, backups)
    return 0


def _rel(p: Path) -> str:
    try:
        return str(p.relative_to(OUT))
    except ValueError:
        return str(p)


if __name__ == "__main__":
    raise SystemExit(main())