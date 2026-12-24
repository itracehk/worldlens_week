#!/usr/bin/env python3
"""一次性：庫目錄 `RES-0001` → `RES-000001`（六位）＋ META／集內 lib_id 字串。"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
import sys

sys.path.insert(0, str(PKG))
from resources_scan import format_lib_id, resources_root  # noqa: E402

OLD_DIR_RE = re.compile(r"^RES-(\d{1,8})$")
# 僅庫 id（≥4 位）；不動集內 compose `RES-01`
LIB_ID_IN_TEXT = re.compile(r"\bRES-(\d{4,8})\b")


def _canonical_id(old: str) -> str:
    m = OLD_DIR_RE.match(old)
    if not m:
        raise ValueError(old)
    return format_lib_id(int(m.group(1)))


def _patch_text(text: str, mapping: dict[str, str]) -> str:
    def repl(m: re.Match[str]) -> str:
        raw = f"RES-{m.group(1)}"
        return mapping.get(raw, format_lib_id(int(m.group(1))))

    return LIB_ID_IN_TEXT.sub(repl, text)


def widen_resources() -> dict[str, str]:
    root = resources_root()
    mapping: dict[str, str] = {}
    dirs: list[Path] = []
    for child in sorted(root.iterdir()):
        if not child.is_dir():
            continue
        m = OLD_DIR_RE.match(child.name)
        if not m:
            continue
        new_name = format_lib_id(int(m.group(1)))
        if child.name == new_name:
            continue
        mapping[child.name] = new_name
        dirs.append(child)
    for child in sorted(dirs, key=lambda p: int(OLD_DIR_RE.match(p.name).group(1)), reverse=True):
        new_name = mapping[child.name]
        dest = root / new_name
        if dest.exists():
            raise SystemExit(f"BLOCK exists {dest}")
        child.rename(dest)
        meta = dest / "META.md"
        if meta.is_file():
            meta.write_text(_patch_text(meta.read_text(encoding="utf-8"), mapping), encoding="utf-8")
        print("OK", child.name, "→", new_name)
    return mapping


def patch_run(run: Path, mapping: dict[str, str]) -> None:
    if not mapping:
        return
    paths = [
        run / "deliver" / "storyboard_compose.v1.json",
        run / "assets" / "storyboard_refs" / "INDEX.json",
        run / "assets" / "portrait.META.md",
    ]
    for sub in (run / "assets" / "storyboard_refs").glob("*.META.md"):
        paths.append(sub)
    for p in paths:
        if not p.is_file():
            continue
        p.write_text(_patch_text(p.read_text(encoding="utf-8"), mapping), encoding="utf-8")
        print("PATCH", p.relative_to(OUT))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", help="goods/week/<slug> 路徑（相對 OUT）")
    args = ap.parse_args()
    mapping = widen_resources()
    if args.run:
        patch_run((OUT / args.run).resolve(), mapping)
    print("DONE", len(mapping), "dirs")


if __name__ == "__main__":
    main()