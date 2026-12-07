#!/usr/bin/env python3
"""肖像入庫工人（MBP｜燒 OpenArt／credits 後必跑｜2026-11-19）。

硬：只要燒了 OpenArt（或同等付費大頭）＋寫進 `ops/assets/portraits/<slug>/`
→ **必須**本工人收尾＝驗入庫單＋emit 改動報表（可追花費）。
禁 AI 手做入庫卻不報。

用法：
  python3 ops/portrait_intake.py --slug john-ketchum \\
    --history-id wlqYSya3qodAMmi9j8zr --resource-id zt2u2tQeLn7x32uY3l33 \\
    --credits 30 --model nano-banana-2
  python3 ops/portrait_intake.py --slug john-ketchum --run runs/<ep-slug>
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent  # ops/template/WEEK
OPS = PKG.parents[1]
OUT = PKG.parents[2]
import sys
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OPS / "system"))
sys.path.insert(0, str(OPS))
PORTRAITS = OUT / "resources"

sys.path.insert(0, str(OPS))


def _emit(*, slug: str, note: str, episode: str | None) -> None:
    from catalog_report_emit import emit as report_emit  # noqa: WPS433

    report_emit(
        host="MBP",
        action="portrait_intake",
        slug=episode,
        note=note,
        refresh=True,
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="肖像入庫收尾＝驗單＋emit（燒 credits 必報）")
    ap.add_argument("--slug", required=True, help="庫 slug（例 john-ketchum）")
    ap.add_argument("--run", default="", help="可選：掛到哪一集 goods/week/<slug>")
    ap.add_argument("--history-id", default="", help="OpenArt historyId")
    ap.add_argument("--resource-id", default="", help="OpenArt resourceId")
    ap.add_argument("--credits", type=int, default=0, help="本次約耗 credits（可追）")
    ap.add_argument("--model", default="nano-banana-2", help="OpenArt model id")
    ap.add_argument(
        "--method",
        default="製作",
        help="取得方式（製作／下載）；寫進 note",
    )
    args = ap.parse_args()

    lib = (args.slug or "").strip()
    if not lib:
        raise SystemExit("缺 --slug")
    sys.path.insert(0, str(PKG))
    from resources_scan import find_lib_dir, lib_id_for_slug  # noqa: WPS433

    lib_id = lib_id_for_slug(lib)
    root = find_lib_dir(lib_id) if lib_id else None
    if root is None:
        raise SystemExit(f"缺庫 RES（library_slug={lib}）")

    from portrait_gate import intake_gaps  # noqa: WPS433

    gaps = intake_gaps(lib)
    if gaps:
        raise SystemExit("入庫單不齊：" + "｜".join(gaps))

    # 掃進 DB portraits（管家工人；不打線上）
    from catalog_steward import register_portraits  # noqa: WPS433
    from flash_manifest import load_catalog, save_catalog  # noqa: WPS433

    cat = load_catalog()
    n = register_portraits(cat)
    save_catalog(cat)

    hist = (args.history_id or "").strip() or "—"
    res = (args.resource_id or "").strip() or "—"
    credits = int(args.credits or 0)
    model = (args.model or "").strip() or "—"
    method = (args.method or "").strip() or "製作"
    episode = (args.run or "").strip() or None
    if episode:
        ep = Path(episode)
        if not ep.is_absolute():
            ep = OUT / ep
        episode = ep.name if ep.name else episode

    note = (
        f"library={lib} method={method} model={model} "
        f"historyId={hist} resourceId={res} credits≈{credits} "
        f"portraits_db={n}"
    )
    _emit(slug=lib, note=note, episode=episode)
    os.environ["OPENART_CREDITS_USED"] = str(credits)
    print(
        f"OK portrait_intake: {lib}｜credits≈{credits}｜emit done｜portraits={n}",
        flush=True,
    )
    print(json.dumps({"library": lib, "credits": credits, "historyId": hist, "resourceId": res}, ensure_ascii=False))


if __name__ == "__main__":
    main()
