#!/usr/bin/env python3
"""P04 故事全景｜本機腦圖工人。

  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_story_panorama.py \\
    --run goods/week/<slug> --bootstrap
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_story_panorama.py \\
    --run goods/week/<slug> --render-svg
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_story_panorama.py \\
    --run goods/week/<slug> --export-fancy-prompt
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_story_panorama.py \\
    --run goods/week/<slug> --export-draw-prompt
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))

from story_panorama import (  # noqa: E402
    bootstrap_and_render,
    draw_prompt_path,
    export_fancy_prompt_markdown,
    fancy_prompt_path,
    json_path,
    load_doc,
    svg_path,
    write_draw_prompt,
    write_fancy_prompt,
    write_svg,
)


def _run_path(arg: str) -> Path:
    p = Path(arg)
    if not p.is_absolute():
        p = OUT / p
    return p.resolve()


def main() -> int:
    ap = argparse.ArgumentParser(description="P04 故事全景腦圖")
    ap.add_argument("--run", required=True, help="goods/week/<slug>")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--bootstrap", action="store_true", help="選題講稿→json＋svg＋fancy prompt")
    g.add_argument("--render-svg", action="store_true", help="僅重畫 svg（讀現有 json）")
    g.add_argument("--export-fancy-prompt", action="store_true", help="僅匯出外 AI prompt")
    g.add_argument("--export-draw-prompt", action="store_true", help="僅匯出畫圖 prompt（含錯例禁線）")
    g.add_argument(
        "--export-google-prompt",
        action="store_true",
        help="Google 全景問法 → outsource_media/（預設檔名可改 --google-prompt-out）",
    )
    ap.add_argument(
        "--google-prompt-out",
        default="",
        metavar="NAME",
        help="問法檔名（僅檔名；例 custom_問法.md｜預設 story_panorama_google_prompt.txt）",
    )
    args = ap.parse_args()
    run = _run_path(args.run)
    if not run.is_dir():
        print(f"MISS run: {run}", file=sys.stderr)
        return 2
    if args.export_google_prompt:
        from story_panorama import (  # noqa: WPS433
            build_google_panorama_export,
            write_google_panorama_export,
        )

        text, narr_rel = build_google_panorama_export(run)
        out = write_google_panorama_export(run, filename=str(args.google_prompt_out or ""))
        print(f"OK google prompt → {out}")
        if narr_rel:
            print(f"narration（另附，未寫入檔）: {narr_rel}")
        print("--- 問法（僅以下）---")
        print(text)
        return 0
    if args.bootstrap:
        doc = bootstrap_and_render(run)
        print(f"OK json nodes={len(doc.get('nodes') or [])} → {json_path(run)}")
        print(f"OK svg → {svg_path(run)}")
        print(f"OK fancy prompt → {fancy_prompt_path(run)}")
        print(f"OK draw prompt → {draw_prompt_path(run)}")
        return 0
    doc = load_doc(run)
    if not doc:
        print(f"MISS {json_path(run)}｜先 --bootstrap", file=sys.stderr)
        return 2
    if args.render_svg:
        out = write_svg(run, doc)
        print(f"OK svg → {out}")
        return 0
    if args.export_fancy_prompt:
        out = write_fancy_prompt(run, doc)
        print(f"OK fancy prompt → {out}")
        body = export_fancy_prompt_markdown(doc, run)
        print(body[:400] + ("…" if len(body) > 400 else ""))
        return 0
    if args.export_draw_prompt:
        out = write_draw_prompt(run, doc)
        print(f"OK draw prompt → {out}")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())