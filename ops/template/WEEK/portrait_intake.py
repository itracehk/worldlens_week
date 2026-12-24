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
import subprocess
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


def _forbidden_git_path(path: Path) -> bool:
    """硬：含 PRIVATE 外置／resolve 出 OUT 的路徑禁 git add。"""
    try:
        resolved = path.resolve()
    except OSError:
        return True
    text = str(resolved)
    if (
        "PRIVATE" in text.upper()
        or "_PRIVATE-ARCHIVE-OUTSIDE" in text
        or "worldlens_week_PRIVATE-ARCHIVE-OUTSIDE" in text
    ):
        return True
    try:
        resolved.relative_to(OUT.resolve())
    except ValueError:
        return True
    return False


def _git_stage_portrait(lib: str, lib_dir: Path | None) -> bool:
    """G02：入庫後暫存肖像庫＋WEEK 庫頭（不 commit／不 push）。"""
    if os.environ.get("PORTRAIT_INTAKE_NO_GIT", "").strip() in ("1", "true", "yes"):
        return False
    if not (OUT / ".git").is_dir():
        print("portrait_intake: no .git — skip git add（請本機開 G02 倉）", flush=True)
        return False
    rels: list[str] = ["ops/template/WEEK/WEEK_CATALOG.json"]
    if lib_dir is not None and lib_dir.is_dir():
        if _forbidden_git_path(lib_dir):
            print(
                "portrait_intake: skip git add — 肖像路徑在 PRIVATE／OUT 外（禁上傳遠端）",
                flush=True,
            )
            return False
        try:
            rels.insert(0, lib_dir.relative_to(OUT).as_posix())
        except ValueError:
            pass
    legacy = OUT / "ops/assets/portraits" / lib
    if legacy.is_dir() and not _forbidden_git_path(legacy):
        rels.append(f"ops/assets/portraits/{lib}")
    elif legacy.is_dir():
        print("portrait_intake: skip legacy portraits path（PRIVATE／OUT 外）", flush=True)
    paths = [p for p in rels if (OUT / p).exists()]
    paths = [p for p in paths if not _forbidden_git_path(OUT / p)]
    if not paths:
        return False
    try:
        r = subprocess.run(
            ["git", "-C", str(OUT), "add", "--", *paths],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"portrait_intake: git add skip｜{exc}", flush=True)
        return False
    if r.returncode != 0:
        err = (r.stderr or r.stdout or "").strip().replace("\n", " ")[:180]
        print(f"portrait_intake: git add skip｜{err}", flush=True)
        return False
    print(f"portrait_intake: git staged｜{','.join(paths)}", flush=True)
    print("下一步：口令 G02推工作區（僅非 PRIVATE 路徑）", flush=True)
    return True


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
    ap.add_argument(
        "--no-git",
        action="store_true",
        help="不入庫後 git add（預設會 stage 肖像路徑供 G02）",
    )
    args = ap.parse_args()
    if args.no_git:
        os.environ["PORTRAIT_INTAKE_NO_GIT"] = "1"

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
    _git_stage_portrait(lib, root)
    _emit(slug=lib, note=note, episode=episode)
    os.environ["OPENART_CREDITS_USED"] = str(credits)
    print(
        f"OK portrait_intake: {lib}｜credits≈{credits}｜emit done｜portraits={n}",
        flush=True,
    )
    print(json.dumps({"library": lib, "credits": credits, "historyId": hist, "resourceId": res}, ensure_ascii=False))


if __name__ == "__main__":
    main()
