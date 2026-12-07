#!/usr/bin/env python3
"""分割：整檔 memo → 每鏡 `openart.md`（＋可選 batches）｜$0｜不製圖。

**單工（硬）：** 只寫 openart／batch 文案；禁 openart 生圖、禁匯入、禁 `flash_shot_pieces`。
**脫庫（硬）：** 只讀 `--run` 集目錄；不依 `WEEK_CATALOG`。

`storyboard_memo_v14.md`＝**template 部件名**（在 product_template；開產品 clone 進
`goods/week/<slug>/deliver/`）。工人只讀該集路徑，不感知 template 目錄樹。

**硬｜memo 改完必 split：** 預設 **archive 下游**（frames／口播／錄像／shot_pieces／
yt_upload 舊產）再寫新 batch；禁殘留舊 jpg／舊 mp3 誤導。例外＝`--no-archive-downstream`。

主路亦可手贴描述進 `deliver/storyboard_openart_batches/` → openart `--doc`。

用法：
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_storyboard_split.py \\
    --run goods/week/<slug>
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
sys.path.insert(0, str(PKG))

from flash_storyboard_openart import (  # noqa: E402
    DEFAULT_BATCH_SIZE,
    OPENART_MODEL,
    _archive_orphan_frames,
    _rel,
    _resolve_run,
    archive_memo_downstream,
    chunk_batches,
    mirror_full_storyboard_template,
    parse_storyboard,
    resolve_storyboard_path,
    verify_split_vs_memo,
    work_order_from_item,
    write_batch_files,
)


def split_storyboard(
    run: Path,
    slug: str,
    *,
    batch_size: int = DEFAULT_BATCH_SIZE,
    prune_stale_frames: bool = False,
    archive_downstream: bool = True,
) -> dict:
    """有輸入才切；空檔／無分鏡標題＝拒做（避免 0 輸入寫出空 batch）。"""
    work_order = work_order_from_item(slug)
    sb = resolve_storyboard_path(run, slug=slug, work_order=work_order)
    if sb is None or not sb.is_file():
        raise FileNotFoundError(
            f"MISS 總分鏡｜需要非空 goods/week/{slug}/deliver/storyboard_memo_v14.md"
        )
    if sb.stat().st_size < 80:
        raise ValueError(f"總分鏡過短／疑似空檔：{_rel(sb)}（{sb.stat().st_size} bytes）")
    shots = parse_storyboard(sb)
    if not shots:
        raise ValueError(
            f"總分鏡無「## 分鏡 N｜」｜{_rel(sb)}｜拒切批（避免空 batch 誤製圖）"
        )
    for s in shots:
        if not (s.get("prompt") or "").strip():
            raise ValueError(
                f"分鏡{s.get('shot')}｜{s.get('title')} 無可用 Prompt｜拒切批"
            )
    source_rel = _rel(sb)
    template_rel = mirror_full_storyboard_template(work_order, sb)
    batches = chunk_batches(shots, batch_size)
    # 硬：先 archive 下游舊產，再寫新 openart.md（禁寫完又被清）
    downstream: list[str] = []
    if archive_downstream:
        downstream = archive_memo_downstream(run)
    pruned_frames: list[str] = []
    if prune_stale_frames:
        pruned_frames = _archive_orphan_frames(
            run / "deliver" / "storyboard_frames",
            keep_n=len(shots),
        )
    rows = write_batch_files(
        slug=slug,
        work_order=work_order,
        batches=batches,
        source_rel=source_rel,
        run=run,
    )
    if not rows:
        raise ValueError("切批結果 0 檔｜拒當成成功")
    for r in rows:
        rel = str(r.get("batch_doc_rel") or "")
        p = (OUT / rel) if rel and not Path(rel).is_absolute() else Path(rel)
        if not rel or not p.is_file() or p.stat().st_size < 40:
            raise ValueError(f"batch 寫入失敗／過短：{rel or r.get('id')}")
    check = verify_split_vs_memo(run, shots, batch_size=batch_size)
    return {
        "ok": True,
        "slug": slug,
        "storyboard_rel": source_rel,
        "storyboard_template_rel": template_rel or source_rel,
        "shot_count": len(shots),
        "batch_count": len(rows),
        "batches_dir": f"goods/week/{slug}/deliver/storyboard_openart_batches/",
        "batches": rows,
        "archived_downstream": downstream,
        "pruned_frames": pruned_frames,
        "split_check": check,
        "cli_openart_one": (
            f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_storyboard_openart.py '
            f"--doc goods/week/{slug}/deliver/storyboard_openart_batches/<檔名.md>"
        ),
        "model": OPENART_MODEL,
    }


def main() -> int:
    ap = argparse.ArgumentParser(
        description="總分鏡 → storyboard_openart_batches/*.md（預設名可改｜不製圖）"
    )
    ap.add_argument("--run", required=True, help="goods/week/<slug>")
    ap.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    ap.add_argument("--json", action="store_true")
    ap.add_argument(
        "--prune-stale-frames",
        action="store_true",
        help="超出正本鏡數的 shot_NN* → frames/archive（鏡數縮減時）",
    )
    ap.add_argument(
        "--no-archive-downstream",
        action="store_true",
        help="例外：不歸檔 frames／口播／錄像／shot_pieces／yt_upload（預設會歸檔）",
    )
    args = ap.parse_args()
    run = _resolve_run(args.run)
    if not run.is_dir():
        print(f"MISS run {run}", file=sys.stderr)
        return 2
    slug = run.name
    try:
        out = split_storyboard(
            run,
            slug,
            batch_size=max(1, int(args.batch_size)),
            prune_stale_frames=bool(args.prune_stale_frames),
            archive_downstream=not bool(args.no_archive_downstream),
        )
    except (FileNotFoundError, ValueError) as e:
        print(str(e), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    print(
        f"已分割 {out['shot_count']} 鏡 → {out['batches_dir']}（model={out['model']}）",
        flush=True,
    )
    print(f"正本：{out['storyboard_rel']}", flush=True)
    for b in out["batches"]:
        print(f"  {b['label']}｜{b.get('batch_doc_rel') or ''}｜{b.get('cli')}", flush=True)
    ds = out.get("archived_downstream") or []
    if ds:
        print(f"下游已 archive｜{len(ds)} 檔（frames／口播／錄像／件包／YT 舊產）", flush=True)
        for rel in ds[:12]:
            print(f"  archive ← {rel}", flush=True)
        if len(ds) > 12:
            print(f"  …另 {len(ds) - 12} 檔", flush=True)
    for rel in out.get("pruned_frames") or []:
        print(f"archived {rel}", flush=True)
    chk = out.get("split_check") or {}
    if chk.get("warnings"):
        for w in chk["warnings"]:
            print(f"  ~ {w}", flush=True)
    print(
        "下一步：OpenArt --doc batch → 口播 → 錄像（下游已清空舊檔；勿再開舊 jpg）",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
