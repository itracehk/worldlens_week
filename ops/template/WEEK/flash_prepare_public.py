#!/usr/bin/env python3
"""快訊備公開資源：掛庫 slug、庫頭／Commons 類資產到 run（$0；不燒 OpenArt）。

OpenArt／製作類新人頭 → 再跑「快訊備自製資源」。
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
sys.path.insert(0, str(PKG))

from flash_product_scaffold import (  # noqa: E402
    is_placeholder_marked,
    placeholder_sidecar_path,
)
from portrait_gate import (  # noqa: E402
    intake_gaps,
    read_run_library_slug,
    resolve_library_portrait,
)


def _library_is_made(slug: str) -> bool:
    root = PKG.parents[2] / "resources" / "portraits" / slug
    meta = root / "META.md"
    blob = ""
    if not meta.is_file():
        return False
    from resource_meta_parse import meta_acquisition_is_made  # noqa: WPS433

    return meta_acquisition_is_made(meta.read_text(encoding="utf-8", errors="replace"))


def main() -> None:
    ap = argparse.ArgumentParser(description="快訊備公開資源：掛庫 slug＋庫頭複製到 run")
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument(
        "--library-slug",
        default="",
        help="庫 slug（可選；否則讀 run/assets/portrait_library_slug.txt）",
    )
    args = ap.parse_args()
    run = args.run
    if not run.is_dir():
        raise SystemExit(f"run 不存在: {run}")

    slug = (args.library_slug or "").strip() or read_run_library_slug(run)
    if not slug:
        raise SystemExit(
            "缺 library slug：--library-slug 或先寫 assets/portrait_library_slug.txt"
        )

    assets = run / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    slug_file = assets / "portrait_library_slug.txt"
    if not slug_file.is_file() or slug_file.read_text(encoding="utf-8").strip() != slug:
        slug_file.write_text(slug + "\n", encoding="utf-8")

    lib = resolve_library_portrait(slug)
    copied = False
    if lib is not None:
        dest = assets / "portrait.jpg"
        need_copy = not dest.is_file() or (
            dest.is_file() and is_placeholder_marked(dest)
        )
        if need_copy:
            shutil.copy2(lib, dest)
            copied = True
            sc = placeholder_sidecar_path(dest)
            if sc.is_file():
                sc.unlink()

    gaps = intake_gaps(slug)
    made = _library_is_made(slug)
    need_openart = made or any("PROMPT.txt" in g for g in gaps)

    print(
        f"OK flash_prepare_public: slug={slug} "
        f"lib_portrait={'yes' if lib else 'no'} copied={'yes' if copied else 'no'}"
    )
    if need_openart:
        print("NEXT: 快訊備自製資源（OpenArt→portrait_intake→gate→入隊）")
        sys.exit(0)
    if gaps:
        print("INCOMPLETE_LIBRARY:" + ";".join(gaps))
        print("NEXT: 補庫表或快訊備自製資源")
        sys.exit(2)
    print("NEXT: 快訊備自製資源（gate＋入隊；庫重用 $0）")

    try:
        sys.path.insert(0, str(PKG.parents[1] / "system"))
        from resource_minister import register as rm_register  # noqa: WPS433

        rm_register(
            pick="K05",
            slug=run.name,
            cmd="快訊備公開資源",
            note=f"slug={slug} need_openart={need_openart}",
        )
    except Exception as ex:  # noqa: BLE001
        print(f"WARN resource_minister K05: {type(ex).__name__}: {ex}", flush=True)


if __name__ == "__main__":
    main()