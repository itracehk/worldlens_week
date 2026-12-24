#!/usr/bin/env python3
"""單鏡 Google Search AI 模式｜外 AI prompt（禁代開 Google）。"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
sys.path.insert(0, str(PKG))

from flash_shot_pieces import piece_dir, piece_narration_excerpt  # noqa: E402
from goods_write_archive import write_text as goods_write_text  # noqa: E402

def google_search_ai_prompt_basename(shot_id: int) -> str:
    """上傳 Google AI 時檔名須帶鏡號（多鏡勿都叫 google_search_ai_prompt.md）。"""
    return f"google_search_ai_prompt_shot_{int(shot_id):02d}.md"


_LEGACY_OUT_NAME = "google_search_ai_prompt.md"


def resolve_google_search_ai_prompt_file(run: Path, shot_id: int) -> dict[str, object]:
    """磁碟上實際檔（新檔名優先；舊檔相容）→ Maker／Finder 用。"""
    run = run.resolve()
    slug = run.name
    nn = f"{int(shot_id):02d}"
    d = piece_dir(run, shot_id)
    new_p = d / google_search_ai_prompt_basename(shot_id)
    leg_p = d / _LEGACY_OUT_NAME
    if new_p.is_file():
        chosen = new_p
    elif leg_p.is_file():
        chosen = leg_p
    else:
        chosen = new_p
    rel = f"goods/week/{slug}/deliver/shot_pieces/shot_{nn}/{chosen.name}"
    return {
        "rel": rel,
        "basename": chosen.name,
        "has_file": chosen.is_file(),
    }
SHELL_PATH = PKG / "prompts" / "GoogleSearch公開資源鏡prompt.md"
_SHELL_BLOCK_RE = re.compile(
    r"```\s*\n你是 Worldlens「匯報」單鏡公開素材編制員.*?\n```",
    re.DOTALL,
)


def _load_shell_template() -> str:
    raw = SHELL_PATH.read_text(encoding="utf-8", errors="replace")
    m = _SHELL_BLOCK_RE.search(raw)
    if not m:
        raise RuntimeError(f"MISS shell block in {SHELL_PATH}")
    body = m.group(0)
    return body.removeprefix("```\n").removesuffix("\n```").strip()


def _memo_shot_title(text: str, shot_id: int) -> str:
    m = re.search(
        rf"^##\s*分鏡\s*{shot_id}\s*｜\s*(.+?)(?:（|\(|$)",
        text,
        re.M,
    )
    if m:
        return m.group(1).strip()
    m = re.search(r"^##\s*分鏡\s*\d+\s*｜\s*(.+?)(?:（|\(|$)", text, re.M)
    return m.group(1).strip() if m else f"分鏡 {shot_id}"


def _memo_bullet_field(text: str, label: str) -> str:
    pat = re.compile(rf"^\s*-\s*\*\*{re.escape(label)}\*\*\s*：\s*(.*)$", re.M)
    m = pat.search(text)
    if not m:
        return ""
    first = m.group(1).strip()
    lines = [first] if first else []
    for line in text[m.end() :].splitlines():
        if re.match(r"^\s*-\s*\*\*", line) or line.startswith("##"):
            break
        s = line.strip()
        if s:
            lines.append(s)
        elif lines:
            break
    return "\n".join(lines).strip()


def _indent_block(s: str, prefix: str = "") -> str:
    s = (s or "").strip()
    if not s:
        return "（無）"
    return "\n".join(prefix + ln for ln in s.splitlines())


def _read_res_table(run: Path, shot_id: int) -> str:
    p = piece_dir(run, shot_id) / "res.md"
    if not p.is_file():
        return "（尚無 res.md）"
    return p.read_text(encoding="utf-8", errors="replace").strip() or "（空表）"


def _ai_visual_excerpt(memo_text: str, *, limit: int = 900) -> str:
    block = _memo_bullet_field(memo_text, "AI 視覺生成 Prompt")
    if not block:
        return "（memo 未寫 AI 視覺生成 Prompt）"
    if limit > 0 and len(block) > limit:
        return block[: limit - 1] + "…"
    return block


def build_google_search_ai_prompt(
    run: Path,
    shot_id: int,
    *,
    product_title: str = "",
) -> dict[str, object]:
    run = run.resolve()
    slug = run.name
    nn = f"{shot_id:02d}"
    shell = _load_shell_template()
    narr = piece_narration_excerpt(run, shot_id, limit=1200).strip()
    memo_p = piece_dir(run, shot_id) / "memo.md"
    memo_text = memo_p.read_text(encoding="utf-8", errors="replace") if memo_p.is_file() else ""
    shot_name = _memo_shot_title(memo_text, shot_id) if memo_text else f"分鏡 {shot_id}"
    if not narr and memo_text:
        narr = _memo_bullet_field(memo_text, "對應講稿")
    memo_block = memo_text.strip() if memo_text else "（尚無 memo.md）"
    if len(memo_block) > 2200:
        memo_block = memo_block[:2199] + "…"
    title = (product_title or "").strip() or slug
    existing_res = _read_res_table(run, shot_id)
    repl = {
        "{{PRODUCT_ID}}": slug,
        "{{PRODUCT_TITLE}}": title,
        "{{SHOT_NN}}": nn,
        "{{SHOT_NAME}}": shot_name,
        "{{NARRATION_BLOCK}}": _indent_block(narr or "（尚無 narration.txt）"),
        "{{MEMO_BLOCK}}": _indent_block(memo_block),
        "{{AI_VISUAL_BLOCK}}": _indent_block(_ai_visual_excerpt(memo_text)),
        "{{EXISTING_RES_BLOCK}}": _indent_block(existing_res),
    }
    body = shell
    for k, v in repl.items():
        body = body.replace(k, v)
    resolved = resolve_google_search_ai_prompt_file(run, shot_id)
    out_name = google_search_ai_prompt_basename(shot_id)
    header = f"# 鏡 {nn}｜{shot_name}｜Google Search AI 外 AI prompt\n\n"
    markdown = header + body.strip() + "\n"
    target_rel = f"goods/week/{slug}/deliver/shot_pieces/shot_{nn}/{out_name}"
    return {
        "markdown": markdown,
        "rel": target_rel,
        "basename": out_name,
        "shot_name": shot_name,
        "on_disk_rel": resolved["rel"],
        "has_on_disk": resolved["has_file"],
    }


def build_gsearch_public_prompt(
    run: Path,
    shot_id: int,
    *,
    product_title: str = "",
) -> str:
    return str(
        build_google_search_ai_prompt(run, shot_id, product_title=product_title)["markdown"]
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="單鏡 Google Search AI 模式外 AI prompt")
    ap.add_argument("--run", type=Path, required=True, help="goods/week/<slug>")
    ap.add_argument("--shot", type=int, required=True, help="鏡號 1…")
    ap.add_argument("--title", default="", help="片名（可選）")
    ap.add_argument(
        "--write",
        action="store_true",
        help="寫入 shot_NN/google_search_ai_prompt_shot_NN.md",
    )
    args = ap.parse_args()
    run = args.run.resolve()
    if not run.is_dir():
        print(f"MISS run {run}", file=sys.stderr)
        return 1
    kit = build_google_search_ai_prompt(run, args.shot, product_title=args.title)
    text = str(kit["markdown"])
    if args.write:
        out_p = piece_dir(run, args.shot) / google_search_ai_prompt_basename(args.shot)
        goods_write_text(out_p, text, note="google_search_ai_prompt")
        print(str(out_p.relative_to(OUT) if OUT in out_p.parents else out_p))
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())