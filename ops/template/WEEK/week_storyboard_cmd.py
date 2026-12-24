#!/usr/bin/env python3
"""匯報 L35｜口令「匯報分鏡」工人（P05 分鏡正文｜$0）。

  # 產 P05 bundle（貼外 AI）或手動見 prompts/00_手動工序索引.md
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_storyboard_cmd.py --slug <產品ID> --bundle --write

  # 只檢查正本是否存在
  python3 ops/template/WEEK/week_storyboard_cmd.py --slug <產品ID> --check
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_PKG = Path(__file__).resolve().parent
OUT = _PKG.parent.parent.parent
sys.path.insert(0, str(_PKG))


def _rel(p: Path) -> str:
    """邏輯 OUT 相對（goods symlink 實樹 → goods/week/…）。"""
    from flash_shot_pieces import out_rel  # noqa: WPS433

    return out_rel(p)


def main() -> int:
    ap = argparse.ArgumentParser(description="匯報分鏡正文｜L35")
    ap.add_argument("--slug", required=True, help="產品ID")
    ap.add_argument("--bundle", action="store_true", help="產 manual_ai/P05_bundle.md")
    ap.add_argument("--write", action="store_true", help="與 --bundle 同用：寫檔")
    ap.add_argument(
        "--check",
        action="store_true",
        help="檢查 deliver/storyboard_memo_v14.md 非空",
    )
    args = ap.parse_args()
    slug = args.slug.strip()
    run = OUT / "goods" / "week" / slug
    memo = run / "deliver" / "storyboard_memo_v14.md"

    if args.check:
        if not memo.is_file():
            print(f"MISS｜{_rel(memo)}")
            return 2
        n = memo.stat().st_size
        if n < 80:
            print(f"EMPTY｜{_rel(memo)}｜{n} bytes")
            return 2
        print(f"OK｜{_rel(memo)}｜{n} bytes")
        return 0

    if args.bundle:
        from flash_manual_ai_bundle import build_bundle  # noqa: WPS433

        body = build_bundle(slug, "P05")
        if args.write:
            out_dir = run / "manual_ai"
            out_dir.mkdir(parents=True, exist_ok=True)
            out_path = out_dir / "P05_bundle.md"
            out_path.write_text(body, encoding="utf-8")
            print(f"wrote｜{_rel(out_path)}｜{len(body)} chars")
        else:
            print(body, end="")
        print(f"OUT｜{_rel(memo)}（外 AI 寫回後再 flash_storyboard_openart.py）")
        return 0

    ap.print_help()
    print(
        "\n手動：貼 prompts/分鏡prompt.md + short畫面佈局prompt.md → "
        f"{_rel(memo)}"
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())