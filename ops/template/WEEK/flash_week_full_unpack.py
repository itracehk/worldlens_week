#!/usr/bin/env python3
"""WEEK_FULL 總包拆檔 → goods/week/<slug>/out_source/（匯入前等候夾）

格式（外 AI 交件）：
  ## FILE: `goods/week/<任意slug>/topic/CURRENT.md`
  ```markdown
  …
  ```

路徑內 slug 會改寫為 --slug；正文經 import 同款 _fix_import_body。

用法：
  python3 ops/template/WEEK/flash_week_full_unpack.py \\
    --slug 2026-12-05_celeb-slot-host-22adae \\
    --file goods/week/.../out_source/WEEK_FULL_....md
  python3 ops/template/WEEK/flash_week_full_unpack.py --slug <id> --file <md> --import

**單工：** 本腳本只拆檔（`--import`＝拆完呼叫匯入工人，仍不 export/assemble）。
A2 後續見 `WORKER_JOBS.md`（`flash_shot_pieces --export` → split）。

分檔匯入（不經總包）仍用 flash_external_ai_import.py --dir goods/week/<slug>/out_source。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
sys.path.insert(0, str(PKG))

from flash_external_ai_import import (  # noqa: E402
    OUT_SOURCE_SUBDIR,
    _archive_imported_source,
    _fix_import_body,
    ensure_out_source,
    import_allowed,
    run_import,
)
from flash_manifest import episode_run_dir, get_item  # noqa: E402
from goods_write_archive import write_text  # noqa: E402

_FILE_HEAD = re.compile(r"^##\s+FILE:\s+`([^`]+)`\s*$")
_GOODS_REL = re.compile(r"^goods/week/[^/]+/(.+)$")
_PART_MARKER = re.compile(r"^\s*<!--\s*WEEK_FULL\s+part\s+\d+/\d+", re.I)


def _normalize_week_full_text(text: str) -> str:
    """四段合併殘留標記｜去掉 part HTML 註解行。"""
    out: list[str] = []
    for line in text.splitlines():
        if _PART_MARKER.match(line):
            continue
        out.append(line)
    return "\n".join(out)

# 匯入工人讀 out_source 根檔名
_TO_OUT_SOURCE: dict[str, str] = {
    "topic/CURRENT.md": "CURRENT.md",
    "audio/narration_v2_hormone.txt": "narration_v2_hormone.txt",
    "deliver/week_yt_title_desc.txt": "week_yt_title_desc.txt",
    "deliver/storyboard_memo_v14.md": "storyboard_memo_v14.md",
}


def parse_week_full_sections(text: str) -> list[tuple[str, str]]:
    lines = text.splitlines()
    sections: list[tuple[str, str]] = []
    i = 0
    while i < len(lines):
        m = _FILE_HEAD.match(lines[i])
        if not m:
            i += 1
            continue
        goods_path = m.group(1).strip()
        i += 1
        while i < len(lines) and not lines[i].strip():
            i += 1
        if i >= len(lines) or not lines[i].startswith("```"):
            continue
        i += 1
        body_lines: list[str] = []
        while i < len(lines) and not lines[i].startswith("```"):
            body_lines.append(lines[i])
            i += 1
        if i < len(lines):
            i += 1
        body = "\n".join(body_lines).strip() + "\n"
        sections.append((goods_path, body))
    return sections


def _dest_under_run(run: Path, goods_path: str) -> Path | None:
    gm = _GOODS_REL.match(goods_path.strip())
    if not gm:
        return None
    rest = gm.group(1)
    if rest.startswith(f"{OUT_SOURCE_SUBDIR}/"):
        return run / rest
    mapped = _TO_OUT_SOURCE.get(rest)
    if mapped:
        return run / OUT_SOURCE_SUBDIR / mapped
    if rest.startswith("deliver/"):
        return run / OUT_SOURCE_SUBDIR / Path(rest).name
    return None


def unpack_week_full(
    slug: str,
    md_path: Path,
    *,
    dry_run: bool = False,
    note: str = "week_full_unpack",
) -> dict[str, Any]:
    ok, reason = import_allowed(slug)
    if not ok:
        raise ValueError(reason)
    md_path = md_path.expanduser().resolve()
    if not md_path.is_file() or md_path.stat().st_size < 80:
        raise SystemExit(f"MISS｜總包檔：{md_path}")
    item = get_item(slug)
    run = episode_run_dir(slug, item)
    ensure_out_source(slug, item)
    raw = md_path.read_text(encoding="utf-8", errors="replace")
    sections = parse_week_full_sections(_normalize_week_full_text(raw))
    if not sections:
        raise SystemExit("MISS｜總包內無 ## FILE: `goods/week/…` 段")

    from flash_shot_pieces import out_rel  # noqa: WPS433

    written: list[str] = []
    skipped: list[str] = []
    for goods_path, raw_body in sections:
        dest = _dest_under_run(run, goods_path)
        if dest is None:
            skipped.append(goods_path)
            continue
        body = _fix_import_body(raw_body, slug)
        if dest.suffix.lower() == ".json":
            try:
                json.loads(body)
            except json.JSONDecodeError as exc:
                raise SystemExit(f"BAD JSON｜{goods_path}｜{exc}") from exc

        if dry_run:
            written.append(out_rel(dest))
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        write_text(dest, body, note=note)
        written.append(out_rel(dest))
        print(f"OK unpack -> {written[-1]}", flush=True)

    bundle_archived: str | None = None
    if not dry_run and written and md_path.is_file():
        osrc = (run / OUT_SOURCE_SUBDIR).resolve()
        try:
            rel_os = md_path.resolve().relative_to(osrc)
            if len(rel_os.parts) == 1 and md_path.name.startswith("WEEK_FULL_"):
                bundle_archived = _archive_imported_source(run, md_path, note=note)
        except ValueError:
            pass

    return {
        "ok": bool(written),
        "slug": slug,
        "source": out_rel(md_path),
        "sections": len(sections),
        "written": written,
        "skipped": skipped,
        "bundle_archived": bundle_archived,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="WEEK_FULL 總包拆入 out_source")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--file", required=True, help="WEEK_FULL_*.md 路徑")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument(
        "--import",
        dest="do_import",
        action="store_true",
        help="拆完立刻 run_import（staging＝該集 out_source）",
    )
    ap.add_argument("--note", default="WEEK_FULL unpack")
    args = ap.parse_args()
    slug = args.slug.strip()
    md = Path(args.file)
    if not md.is_file():
        run_md = OUT / "goods" / "week" / slug / OUT_SOURCE_SUBDIR / Path(args.file).name
        if run_md.is_file():
            md = run_md
    if args.do_import and not args.dry_run:
        from flash_external_ai_import import run_week_full_import  # noqa: WPS433

        try:
            out = run_week_full_import(slug, md, note=args.note, do_assemble=True)
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0 if out.get("ok") else 2
    try:
        out = unpack_week_full(slug, md, dry_run=args.dry_run, note=args.note)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())