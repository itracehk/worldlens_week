#!/usr/bin/env python3
"""扁平 ops/secrets/* → ops/secrets/A/ 與 ops/secrets/B/（兩套並存）。

  python3 ops/system/secrets_layout_migrate.py           # dry-run
  python3 ops/system/secrets_layout_migrate.py --apply --to B

只動本 OUT ops/secrets/；不讀正文、不貼 chat。
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from _paths import OPS, OUT  # noqa: E402

KEEP_TOP = frozenset(
    {
        "README.md",
        "A",
        "B",
        "dev",
        "prod",
    }
)


def _flat_candidates(base: Path) -> list[Path]:
    if not base.is_dir():
        return []
    out: list[Path] = []
    for p in base.iterdir():
        if not p.is_file():
            continue
        if p.name in KEEP_TOP:
            continue
        if p.name.startswith("."):
            continue
        out.append(p)
    return sorted(out, key=lambda x: x.name)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="實際搬移")
    ap.add_argument(
        "--to",
        choices=("A", "B"),
        default="B",
        help="扁平檔搬入哪一套（預設 B＝原產線扁平檔）",
    )
    args = ap.parse_args()
    base = OPS / "secrets"
    dest = base / args.to
    slot_a = base / "A"
    slot_b = base / "B"

    moves = _flat_candidates(base)
    lines = [
        f"OUT={OUT.name}",
        f"扁平待搬 {len(moves)} 檔 → ops/secrets/{args.to}/",
        "建槽：ops/secrets/A + ops/secrets/B",
    ]
    for p in moves:
        lines.append(f"  {p.name} → secrets/{args.to}/{p.name}")

    if not args.apply:
        lines.append("（dry-run；加 --apply 執行）")
        print("\n".join(lines))
        return 0

    dest.mkdir(parents=True, exist_ok=True)
    slot_a.mkdir(parents=True, exist_ok=True)
    slot_b.mkdir(parents=True, exist_ok=True)
    other = slot_b if args.to == "A" else slot_a
    readme = other / "PLACE_FILES_HERE.md"
    if not readme.is_file():
        readme.write_text(
            f"# {other.name} 套\n\n"
            f"與 `ops/secrets/{args.to}/` **同檔名結構**；放另一套完整外部依賴。\n"
            f"本機 `ops/ENV`＝`{other.name}` 時工人才讀此目錄。\n",
            encoding="utf-8",
        )

    for p in moves:
        target = dest / p.name
        if target.is_file():
            lines.append(f"SKIP exists: {target.name}")
            continue
        shutil.move(str(p), str(target))
        lines.append(f"OK {p.name}")

    lines.append("完成")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())