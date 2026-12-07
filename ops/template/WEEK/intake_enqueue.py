#!/usr/bin/env python3
"""MBP「備自製資源」：有生產必須入庫（失敗作品也是作品）。

- 齊表 → **可選**寫 WEEK_CATALOG 鏡像＋emit（製片＝`run_episode` 對 `goods/week/<id>`；無庫仍可製片）
- 不齊 → **仍寫 DB**（stage=`blocked`＋last_error）＋emit
- 缺 run／缺講稿 → 仍盡力登記 blocked（有目錄就入庫）

用法：
  python3 ops/intake_enqueue.py --run goods/week/<slug>
  python3 ops/intake_enqueue.py --run goods/week/<slug> --force   # 跳過 gate 強入隊（緊急）
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
OPS = PKG.parents[1]
OUT = PKG.parents[2]
import sys
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OPS / "system"))
sys.path.insert(0, str(OPS))


def _emit(host: str, action: str, slug: str, note: str) -> None:
    try:
        from catalog_report_emit import emit as report_emit  # noqa: WPS433

        report_emit(host=host, action=action, slug=slug, note=note)
    except Exception as e:  # noqa: BLE001
        print(f"WARN report_emit: {type(e).__name__}: {e}", flush=True)


def _register_blocked(run: Path, reason: str) -> int:
    """失敗／阻塞作品仍進 PRODUCT_CATALOG.items（不入隊）。"""
    from flash_manifest import (  # noqa: WPS433
        empty_item,
        upsert_item,
        catalog_path,
        rel_uri,
    )

    slug = run.name
    item = empty_item(slug)
    audio = run / "audio"
    narr = None
    if audio.is_dir():
        for name in ("narration_v2_hormone.txt", "narration_chunks.txt"):
            p = audio / name
            if p.is_file():
                narr = p
                break
        if narr is None:
            cands = sorted(audio.glob("narration_*.txt"))
            narr = cands[0] if cands else None
    if narr is not None:
        item["narration_uri"] = rel_uri(narr)
    # 掛庫意圖（若有）
    lib_p = run / "assets" / "portrait_library_slug.txt"
    miss = run / "assets" / "PORTRAIT_MISSING.txt"
    if lib_p.is_file():
        lib = lib_p.read_text(encoding="utf-8", errors="replace").strip().splitlines()
        lib = (lib[0] if lib else "").strip()
        if lib:
            item["portrait"]["library_slug"] = lib
    elif miss.is_file():
        tip = miss.read_text(encoding="utf-8", errors="replace").strip().splitlines()
        tip0 = (tip[0] if tip else "").strip()
        if tip0:
            reason = f"{reason}｜{tip0[:200]}"
    item["stage"] = "blocked"
    item["last_error"] = reason[:500]
    upsert_item(slug, item, enqueue=False)
    print(f"OK catalog blocked: {slug} → {catalog_path()}｜{reason[:180]}")
    _emit("MBP", "intake_blocked", slug, reason[:240])
    return 2


def enqueue(run: Path, *, force: bool = False) -> int:
    run = run.resolve()
    if not run.is_dir():
        print(f"FAIL: run 不存在 {run}", file=sys.stderr)
        return 1
    from product_run_paths import run_parent_ok  # noqa: WPS433

    if not run_parent_ok(run):
        print(f"FAIL: 預期 goods/week|week/<slug>（舊 runs/ 可），得 {run}", file=sys.stderr)
        return 1

    sys.path.insert(0, str(OPS))
    from portrait_gate import (  # noqa: WPS433
        pending_ready,
        resolve_portraits,
        read_run_library_slug,
        check_intake_for_run,
    )
    from flash_manifest import (  # noqa: WPS433
        build_item_once,
        upsert_item,
        catalog_path,
    )

    narr_ok = (
        any(run.joinpath("audio").glob("narration_*.txt"))
        if (run / "audio").is_dir()
        else False
    )
    if not narr_ok:
        return _register_blocked(run, "缺 audio/narration_*.txt（失敗作品仍入庫）")

    ready = force or pending_ready(run)
    if not ready:
        _slug, gaps = check_intake_for_run(run)
        detail = "；".join(gaps) if gaps else "入庫表格不齊"
        if not _slug:
            detail = f"未掛庫 slug｜{detail}"
        return _register_blocked(run, f"portrait_gate: {detail}")

    ports = resolve_portraits(run)
    lib = read_run_library_slug(run) or "?"
    if not ports:
        return _register_blocked(run, "無可登記頭像（失敗作品仍入庫）")

    item = build_item_once(run, portrait_file=ports[0], library_slug=lib)
    upsert_item(run.name, item, enqueue=False)

    print(f"OK catalog: {run.name} → {catalog_path()}")
    _emit("MBP", "intake_register", run.name, f"library={lib}")
    return 0


def main() -> None:
    ap = argparse.ArgumentParser(
        description="備資源：有生產必入庫（齊表入隊；不齊=blocked 仍寫 DB）"
    )
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument(
        "--force",
        action="store_true",
        help="緊急：跳過 portrait_gate 強入隊（仍須有可登記頭像）",
    )
    args = ap.parse_args()
    sys.path.insert(0, str(OPS))
    from product_prompt_gate import require_online  # noqa: WPS433

    if not require_online("匯報", soft=True):  # 缺門牌／缺 DB 仍允許登記鏡像
        print("WARN 產品門牌軟下線｜仍處理 run（生存模式）", file=sys.stderr, flush=True)
    raise SystemExit(enqueue(args.run, force=args.force))


if __name__ == "__main__":
    main()
