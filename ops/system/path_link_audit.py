#!/usr/bin/env python3
"""掃文檔／口令庫內 OUT 相對路徑，列出目標不存在的 dead link。

用法：
  python3 ops/system/path_link_audit.py           # stdout 表；有缺失 exit 1
  python3 ops/system/path_link_audit.py --json
  python3 ops/system/path_link_audit.py --include-code  # 含 ops/system|template 程式註解

正本掃描：docs/、根 README／PROJECT_RESOURCES.md、.cursor/rules/、runs/OPS_CATALOG.json（tools）。
禁掃：exports/、trash/、goods/、runs/event_log 全文（量大）；禁貼 secrets。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Iterable

from _paths import OUT  # noqa: E402
from _paths import setup

setup()

PATH_PREFIXES = ("ops/", "runs/", "reports/", "docs/", "goods/", ".cursor/")
BACKTICK_RE = re.compile(
    r"`((" + "|".join(re.escape(p) for p in PATH_PREFIXES) + r")[^`\s*]+)`"
)
MD_LINK_RE = re.compile(
    r"\]\((" + "|".join(re.escape(p) for p in PATH_PREFIXES) + r")[^)\s]+\)"
)
BARE_RE = re.compile(
    r"(?<![\w/.])(" + "|".join(re.escape(p) for p in PATH_PREFIXES) + r")[\w./\-+]+\.(?:md|json|py|sh|html|txt|conf|mdc)(?![\w.])"
)

DEFAULT_ROOTS = [
    OUT / "docs",
    OUT / "README.md",
    OUT / "PROJECT_RESOURCES.md",
    OUT / ".cursor" / "rules",
    OUT / "runs" / "OPS_CATALOG.json",
]

SKIP_DIR_NAMES = frozenset(
    {
        "exports",
        "trash",
        "goods",
        "__pycache__",
        "node_modules",
        ".git",
        "event_log",
        "_save",
    }
)

# 刻意保留／占位（不算 dead）
ALLOW_MISSING = frozenset(
    {
        "goods/week/<slug>",
        "goods/week/<slug>",
    }
)



def _skip_ref(rel: str) -> bool:
    if "<" in rel or "{" in rel or "}" in rel or "|" in rel:
        return True
    if "YYYYMMDD" in rel or "*" in rel:
        return True
    return False


def _norm_ref(raw: str) -> str:
    s = raw.strip().strip("<>").rstrip(".,;:")
    if "#" in s:
        s = s.split("#", 1)[0]
    if "?" in s:
        s = s.split("?", 1)[0]
    return s


def _iter_scan_files(roots: list[Path], *, include_code: bool) -> Iterable[Path]:
    for root in roots:
        if root.is_file():
            yield root
            continue
        if not root.is_dir():
            continue
        for p in root.rglob("*"):
            if not p.is_file():
                continue
            if any(part in SKIP_DIR_NAMES for part in p.parts):
                continue
            if "conflicted copy" in p.name:
                continue
            suf = p.suffix.lower()
            if suf not in {".md", ".mdc", ".json", ".txt", ".html", ".sh"} and not (
                include_code and suf in {".py"}
            ):
                continue
            rel = p.relative_to(OUT)
            if not include_code and str(rel).startswith("ops/"):
                if rel.parts[1:2] in (("system",), ("template",)) and suf == ".py":
                    # 預設不掃工人程式本體（只掃文檔）；--include-code 才掃
                    continue
            yield p


def _extract_paths(text: str) -> set[str]:
    found: set[str] = set()
    for pat in (BACKTICK_RE, MD_LINK_RE, BARE_RE):
        for m in pat.finditer(text):
            found.add(_norm_ref(m.group(1)))
    return found


def _resolve_exists(rel: str) -> bool:
    if not rel or rel in ALLOW_MISSING or _skip_ref(rel):
        return True
    p = OUT / rel
    if rel.endswith("/"):
        return p.is_dir()
    if p.is_symlink():
        return p.exists()
    return p.exists()


def _scan_ops_tools() -> list[dict[str, str]]:
    hits: list[dict[str, str]] = []
    fp = OUT / "runs" / "OPS_CATALOG.json"
    if not fp.is_file():
        return hits
    data = json.loads(fp.read_text(encoding="utf-8"))
    for block in ("ops", "mbp", "mini", "week"):
        for cmd in data.get("commands", {}).get(block) or []:
            pick = str(cmd.get("pick") or "")
            for tool in cmd.get("tools") or []:
                rel = _norm_ref(str(tool))
                if not any(rel.startswith(p) for p in PATH_PREFIXES):
                    continue
                if not _resolve_exists(rel):
                    hits.append(
                        {
                            "file": "runs/OPS_CATALOG.json",
                            "path": rel,
                            "pick": pick,
                            "cmd": str(cmd.get("cmd") or ""),
                        }
                    )
    return hits


def run_audit(*, roots: list[Path], include_code: bool) -> list[dict[str, str]]:
    by_key: dict[tuple[str, str], dict[str, str]] = {}
    for fp in _iter_scan_files(roots, include_code=include_code):
        rel_file = fp.relative_to(OUT).as_posix()
        try:
            text = fp.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for ref in _extract_paths(text):
            if ref in ALLOW_MISSING or "<" in ref:
                continue
            if not _resolve_exists(ref):
                key = (rel_file, ref)
                by_key.setdefault(
                    key,
                    {"file": rel_file, "path": ref, "pick": "", "cmd": ""},
                )
    for row in _scan_ops_tools():
        key = (row["file"], row["path"])
        by_key[key] = row
    return sorted(by_key.values(), key=lambda r: (r["file"], r["path"]))


def main() -> int:
    ap = argparse.ArgumentParser(description="掃 OUT 內文檔 dead link（相對路徑）")
    ap.add_argument("--json", action="store_true")
    ap.add_argument(
        "--include-code",
        action="store_true",
        help="含 ops/system|template 的 .py 註解路徑",
    )
    args = ap.parse_args()

    missing = run_audit(roots=DEFAULT_ROOTS, include_code=args.include_code)

    if args.json:
        print(json.dumps({"missing": missing, "n": len(missing)}, ensure_ascii=False, indent=2))
    else:
        if not missing:
            print("path_link_audit OK｜無缺失路徑")
        else:
            print(f"path_link_audit｜缺失 {len(missing)} 處")
            by_file: dict[str, list[str]] = defaultdict(list)
            for row in missing:
                by_file[row["file"]].append(row["path"])
            for fn in sorted(by_file):
                extra = ""
                for row in missing:
                    if row["file"] == fn and row.get("pick"):
                        extra = f" ({row['pick']} {row.get('cmd')})"
                        break
                print(f"\n{fn}{extra}")
                for p in sorted(by_file[fn]):
                    print(f"  - {p}")

    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())