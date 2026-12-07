#!/usr/bin/env python3
"""快訊門牌：工序分檔讀取與組裝（硬｜2026-11-29）。

正本＝`prompts/*.md` 分檔；門牌＝`PROMPT.md`（索引＋目錄）。
工人／Agent 讀全文＝`compose_body()`；讀單段＝`read_stage(stage_id)`。

清單：`PROMPT_MANIFEST.json`（與 BACKUP_SET.prompt_parts 同步）。
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

FLASH_PKG = Path(__file__).resolve().parent
TEMPLATE_ROOT = FLASH_PKG.parent
MANIFEST = FLASH_PKG / "PROMPT_MANIFEST.json"
DOOR = FLASH_PKG / "PROMPT.md"
LEGACY_TXT = FLASH_PKG / "PROMPT.txt"


def _strip_md_comment_header(text: str) -> str:
    lines = text.splitlines()
    if not lines:
        return ""
    first = lines[0].strip()
    if first.startswith("<!--") and first.endswith("-->"):
        lines = lines[1:]
    return "\n".join(lines).lstrip("\n")


@lru_cache(maxsize=1)
def load_manifest() -> dict:
    if not MANIFEST.is_file():
        raise FileNotFoundError(MANIFEST.name)
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def door_path() -> Path:
    return DOOR


def legacy_txt_path() -> Path:
    return LEGACY_TXT


def stage_ids() -> list[str]:
    parts = load_manifest().get("parts") or []
    return [str(p.get("id") or "") for p in parts if p.get("id")]


_STAGE_ALIASES = {
    "K01": "topic",
    "K02": "topic_pass",
    "K03": "narration",
    "K04": "narration_pass",
    "K05": "res_public",
    "K06": "portrait",
    "K07": "publish_pass",
    "M00": "layout",
    "M01": "audio",
    "M02": "publish",
    "M03": "cover",
    "M04": "ops",
    "00": "common",
    "whitelist": "whitelist",
    "banned": "banned",
    "tts": "tts",
    "lyrics": "lyrics",
    "ai": "ai",
}


def part_path(stage_id: str) -> Path | None:
    sid = _STAGE_ALIASES.get(stage_id, stage_id)
    for p in load_manifest().get("parts") or []:
        if str(p.get("id")) == sid:
            rel = str(p.get("file") or "").strip()
            if rel:
                return FLASH_PKG / rel
    if stage_id.endswith(".md"):
        p = FLASH_PKG / "prompts" / stage_id
        return p if p.is_file() else None
    return None


def read_stage(stage_id: str, *, strip_header: bool = True) -> str:
    p = part_path(stage_id)
    if not p or not p.is_file():
        return f"（缺分檔 {stage_id}）"
    raw = p.read_text(encoding="utf-8")
    return _strip_md_comment_header(raw) if strip_header else raw


def compose_body(*, strip_part_headers: bool = False) -> str:
    chunks: list[str] = []
    intro = load_manifest().get("compose_intro") or ""
    if intro.strip():
        chunks.append(intro.strip())
    for p in load_manifest().get("parts") or []:
        sid = str(p.get("id") or "")
        body = read_stage(sid, strip_header=strip_part_headers)
        if body.strip():
            chunks.append(body.strip())
    return "\n\n".join(chunks) + "\n"


def compose_plain_for_agents() -> str:
    """O25／無頭彈層：純文字（無 HTML comment）。"""
    return compose_body(strip_part_headers=True)


def export_portable(dest: Path) -> Path:
    """匯出可攜目錄：分檔 + 清單 + 組裝全文 + 說明（不依賴 Cursor）。"""
    dest = dest.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    prompts_dir = FLASH_PKG / "prompts"
    for src in sorted(prompts_dir.glob("*prompt.md")):
        (dest / src.name).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    guide = prompts_dir / "快訊產製可攜說明.md"
    if guide.is_file():
        (dest / guide.name).write_text(guide.read_text(encoding="utf-8"), encoding="utf-8")
    (dest / "PROMPT_MANIFEST.json").write_text(
        MANIFEST.read_text(encoding="utf-8"), encoding="utf-8"
    )
    (dest / "PROMPT.md").write_text(DOOR.read_text(encoding="utf-8"), encoding="utf-8")
    (dest / "COMPOSED_FULL.md").write_text(compose_plain_for_agents(), encoding="utf-8")
    # 廢 top10 可攜匯出（2026-12-04）；見 prompts/白名單prompt.md
    banned = FLASH_PKG.parent.parent / "system" / "docs" / "BANNED_WORDS.md"
    if banned.is_file():
        (dest / "BANNED_WORDS.md").write_text(banned.read_text(encoding="utf-8"), encoding="utf-8")
    ext = FLASH_PKG / "PROMPT_EXTERNAL_SAFE.md"
    if ext.is_file():
        (dest / "PROMPT_EXTERNAL_SAFE.md").write_text(ext.read_text(encoding="utf-8"), encoding="utf-8")
    parts = load_manifest().get("parts") or []
    import sys

    if str(TEMPLATE_ROOT) not in sys.path:
        sys.path.insert(0, str(TEMPLATE_ROOT))
    from prompt_manifest_tsv import manifest_classification_tsv

    tsv = manifest_classification_tsv(parts)
    (dest / "CLASSIFICATION.tsv").write_text(tsv, encoding="utf-8")
    (dest / "MANIFEST.txt").write_text(tsv, encoding="utf-8")
    return dest


def prompt_parts_for_backup() -> list[Path]:
    out: list[Path] = [MANIFEST, DOOR]
    for sid in stage_ids():
        p = part_path(sid)
        if p and p.is_file():
            out.append(p)
    return out


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="快訊門牌分檔組裝")
    ap.add_argument("--print", action="store_true", help="stdout 輸出組輸出組裝全文（≈舊 PROMPT.txt）")
    ap.add_argument("--stage", default="", help="只印單段 id（例 K01）")
    ap.add_argument("--verify", action="store_true", help="檢查分檔齊全")
    ap.add_argument(
        "--export-dir",
        default="",
        metavar="DIR",
        help="匯出可攜產製包（分檔+COMPOSED_FULL+白名單+禁詞）",
    )
    args = ap.parse_args()
    if args.verify:
        missing = [sid for sid in stage_ids() if not part_path(sid) or not part_path(sid).is_file()]
        if missing:
            print("缺分檔:", ", ".join(missing))
            return 2
        print("OK", len(stage_ids()), "parts")
        return 0
    if args.stage:
        print(read_stage(args.stage.strip(), strip_header=True))
        return 0
    if args.print:
        print(compose_plain_for_agents(), end="")
        return 0
    if args.export_dir.strip():
        out = export_portable(Path(args.export_dir.strip()))
        print(f"exported｜{out}")
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())