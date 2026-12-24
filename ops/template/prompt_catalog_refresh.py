#!/usr/bin/env python3
"""彙總各產品 PROMPT_MANIFEST → `ops/template/PROMPT_CATALOG.json`（分類索引）。"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CATALOG = ROOT / "PROMPT_CATALOG.json"

PRODUCTS = [
    ("快訊", "flash", ROOT / "FLASH"),
    ("週報", "week", ROOT / "WEEK"),
]


def _load_manifest(pkg: Path) -> dict:
    p = pkg / "PROMPT_MANIFEST.json"
    if not p.is_file():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def main() -> int:
    entries: list[dict] = []
    for code, uid, pkg in PRODUCTS:
        m = _load_manifest(pkg)
        parts = m.get("parts") or []
        entries.append(
            {
                "product_code": code,
                "entity_uid": uid,
                "door": str(m.get("door") or f"ops/template/{uid.upper()}/PROMPT.md"),
                "manifest": f"ops/template/{pkg.name}/PROMPT_MANIFEST.json",
                "schema": m.get("schema"),
                "taxonomy_phases": (m.get("taxonomy") or {}).get("phases") or [],
                "parts_count": len(parts),
                "export_dir": f"ops/template/{pkg.name}/export/portable_prompts",
                "parts": parts,
            }
        )
    portable_door = ROOT / "PORTABLE" / "PROMPT.md"
    entries.append(
        {
            "product_code": "外攜短卡",
            "entity_uid": "portable",
            "door": "ops/template/PORTABLE/PROMPT.md",
            "manifest": None,
            "schema": "worldlens.portable_prompt/v1",
            "taxonomy_phases": ["外平台"],
            "parts_count": 1 if portable_door.is_file() else 0,
            "export_dir": "ops/template/PORTABLE/export",
            "parts": [
                {
                    "id": "door",
                    "file": "ops/template/PORTABLE/PROMPT.md",
                    "label": "外攜短卡門牌",
                    "lifecycle": "外平台貼文",
                    "phase": "外平台",
                    "command": "",
                }
            ],
        }
    )
    doc = {
        "schema": "worldlens.prompt_catalog/v1",
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "products": entries,
    }
    CATALOG.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK｜{CATALOG.relative_to(ROOT.parent.parent)}｜{len(entries)} products")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())