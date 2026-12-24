#!/usr/bin/env python3
"""廢棄正本＝goods/week/<slug>/_PRODUCT_DISCARDED.md｜DB 鏡像同步。

硬：
- **單向 goods→DB**：`_PRODUCT_DISCARDED.md` 有無決定廢棄；庫只鏡像（`sync_discard_from_goods`）
- ⑧營運已掛 video_id → 禁寫新標記（須走 Studio）
- 工序 **無固定順序**；廢棄≠刪樹

用法：
  python3 ops/template/WEEK/flash_product_discard.py --slug <id> --confirm
  python3 ops/template/WEEK/flash_product_discard.py --slug <id> --sync-from-goods
  # 或手建 goods/…/_PRODUCT_DISCARDED.md 後只跑 --sync-from-goods
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
OPS = OUT / "ops"
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OPS / "system"))

from flash_manifest import (  # noqa: E402
    archive_catalog_item_mirror,
    dequeue,
    effective_youtube,
    episode_run_dir,
    get_item,
    load_catalog,
    save_catalog,
    upsert_item,
    _now,
)

DISCARD_MARKER = "_PRODUCT_DISCARDED.md"
DISCARD_MARKER_LEGACY = (
    "PRODUCT_DISCARDED.md",
    ".product_discarded",
)  # 舊名｜仍讀取相容
DISCARD_MARKER_SCHEMA = "worldlens.flash.product_discarded/v1"


def _discard_marker_paths(run: Path) -> list[Path]:
    out: list[Path] = []
    for name in (DISCARD_MARKER, *DISCARD_MARKER_LEGACY):
        p = run / name
        if p.is_file():
            out.append(p)
    return out


def parse_discard_marker(run: Path) -> dict[str, str] | None:
    paths = _discard_marker_paths(run)
    if not paths:
        return None
    p = paths[0]
    if p.stat().st_size < 8:
        return None
    data: dict[str, str] = {}
    try:
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            data[k.strip()] = v.strip()
    except OSError:
        return None
    if data.get("stage") == "deleted":
        return data
    if data.get("schema") == DISCARD_MARKER_SCHEMA:
        return data
    return None


def is_discarded_goods(slug: str, run: Path | None = None) -> bool:
    item = get_item(slug)
    run = run or episode_run_dir(slug, item)
    return parse_discard_marker(run) is not None


def _write_discard_marker(slug: str, *, note: str) -> Path:
    run = episode_run_dir(slug)
    run.mkdir(parents=True, exist_ok=True)
    p = run / DISCARD_MARKER
    body = "\n".join(
        [
            f"schema={DISCARD_MARKER_SCHEMA}",
            f"slug={slug}",
            f"discarded_at={_now()}",
            f"note={(note or '廢棄')[:480]}",
            "stage=deleted",
            "",
        ]
    )
    p.write_text(body, encoding="utf-8")
    return p


def _infer_stage_after_undiscard(slug: str, item: dict, run: Path) -> str:
    yt = effective_youtube(item)
    vid = str(yt.get("video_id") or "").strip()
    if vid and str(yt.get("upload_status") or "") == "uploaded":
        return "uploaded"
    try:
        from flash_product_scaffold import deliver_video_mp4  # noqa: WPS433

        mp4 = deliver_video_mp4(run)
        if mp4 and mp4.is_file() and mp4.stat().st_size > 1024:
            return "produced"
    except Exception:
        pass
    ad = run / "audio"
    if ad.is_dir():
        for p in sorted(ad.glob("narration*.txt")):
            if p.is_file() and p.stat().st_size > 32:
                return "draft"
    topic = run / "topic" / "CURRENT.md"
    if topic.is_file() and topic.stat().st_size > 16:
        return "draft"
    return "draft"


def _apply_goods_not_discarded_to_db(slug: str, run: Path | None = None) -> dict:
    """goods 無標記 → 庫不得留 deleted（依 run 推 stage）。"""
    item = get_item(slug)
    run = run or episode_run_dir(slug, item)
    if parse_discard_marker(run):
        return item
    if str(item.get("stage") or "") != "deleted":
        return item
    archive_catalog_item_mirror(slug, note="sync_discard_from_goods", run=run)
    stage = _infer_stage_after_undiscard(slug, item, run)
    item["stage"] = stage
    item["updated_at"] = _now()
    le = str(item.get("last_error") or "")
    if le.startswith("discarded") or "廢棄" in le[:40]:
        item["last_error"] = None
    tn = str(item.get("topic_note") or "").strip()
    if tn:
        parts = [p for p in tn.split("｜") if p and p != "廢棄" and not p.startswith("廢棄")]
        item["topic_note"] = "｜".join(parts)[:480]
    item = upsert_item(slug, item, enqueue=False)
    print(
        f"OK sync_discard_from_goods slug={slug} stage={stage}（goods 無標記）",
        flush=True,
    )
    return item


def sync_discard_from_goods(slug: str, run: Path | None = None) -> dict:
    """單向 goods→DB：讀標記檔有無，寫庫 stage／隊列。"""
    item = get_item(slug)
    run = run or episode_run_dir(slug, item)
    if not run.is_dir():
        return item
    if is_discarded_goods(slug, run):
        return sync_discard_from_run(slug, run)
    return _apply_goods_not_discarded_to_db(slug, run)


# 舊名｜別名
sync_discard_mirror_from_run = sync_discard_from_goods


def sync_discard_from_run(
    slug: str, run: Path | None = None, *, note: str = ""
) -> dict:
    """讀 _PRODUCT_DISCARDED.md → 鏡像寫回 WEEK_CATALOG（goods→DB）。"""
    item = get_item(slug)
    run = run or episode_run_dir(slug, item)
    meta = parse_discard_marker(run)
    if not meta:
        return item
    archive_catalog_item_mirror(slug, note="sync_discard_from_run", run=run)
    note = (meta.get("note") or note or f"goods {DISCARD_MARKER}").strip()[:480]
    at = (meta.get("discarded_at") or "").strip() or _now()
    item["stage"] = "deleted"
    item["updated_at"] = at
    item["last_error"] = f"discarded｜{note}"[:500]
    prev = str(item.get("topic_note") or "").strip()
    if "廢棄" not in prev:
        item["topic_note"] = (prev + "｜廢棄").strip("｜")[:480] if prev else f"廢棄｜{note[:120]}"
    item = upsert_item(slug, item, enqueue=False)
    dequeue(slug, queue="produce")
    dequeue(slug, queue="publish")
    cat = load_catalog()
    for key in ("produce_queue", "queue", "publish_queue"):
        if isinstance(cat.get(key), list):
            cat[key] = [s for s in cat[key] if s != slug]
    save_catalog(cat)
    print(f"OK sync_discard_from_run slug={slug} stage=deleted", flush=True)
    return item


def discard_blocked(slug: str, item: dict | None = None, *, run: Path | None = None) -> tuple[bool, str]:
    item = item if item is not None else get_item(slug)
    run = run or episode_run_dir(slug, item)
    if parse_discard_marker(run):
        return False, f"goods 已有 {DISCARD_MARKER}"
    yt = effective_youtube(item)
    if str(yt.get("video_id") or "").strip():
        return False, "⑧營運已掛片（有 video_id）｜禁廢棄"
    return True, ""


def apply_product_discard(slug: str, *, note: str = "") -> dict:
    ok, reason = discard_blocked(slug)
    if not ok:
        raise ValueError(reason)
    note = (note or "O25 廢棄").strip()[:480]
    marker = _write_discard_marker(slug, note=note)
    sync_discard_from_run(slug, note=note)
    try:
        from catalog_report_emit import emit as report_emit  # noqa: WPS433

        report_emit(
            who="MBP",
            action="product_discard",
            slug=slug,
            note=note,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"WARN product_discard emit: {exc}", flush=True)
    subprocess.run(
        [sys.executable, str(PKG / "flash_lifecycle_print.py")],
        cwd=OUT,
        check=False,
    )
    marker_rel = str(marker.relative_to(OUT)).replace("\\", "/")
    return {"slug": slug, "stage": "deleted", "marker": marker_rel}


def apply_sync_discard_from_goods(slug: str) -> dict:
    """O25【同步 goods→DB】：讀標記、寫庫、重刷 LIFECYCLE。"""
    run = episode_run_dir(slug)
    if not run.is_dir():
        raise ValueError(f"無 run 樹 goods/week/{slug}")
    item = sync_discard_from_goods(slug, run)
    subprocess.run(
        [sys.executable, str(PKG / "flash_lifecycle_print.py")],
        cwd=OUT,
        check=False,
    )
    return {
        "slug": slug,
        "stage": str(item.get("stage") or ""),
        "discarded_goods": is_discarded_goods(slug, run),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=f"廢棄：goods {DISCARD_MARKER} → 同步庫")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--note", default="廢棄")
    ap.add_argument("--confirm", action="store_true", help="寫標記＋同步庫")
    ap.add_argument(
        "--sync-from-goods",
        action="store_true",
        help="單向 goods→DB（讀 _PRODUCT_DISCARDED.md）",
    )
    args = ap.parse_args()
    slug = args.slug.strip()
    if args.sync_from_goods:
        item = sync_discard_from_goods(slug)
        st = str(item.get("stage") or "—")
        print(f"OK sync-from-goods slug={slug} stage={st}", flush=True)
        return 0
    if not args.confirm:
        print("ERROR: 須 --confirm 或 --sync-from-goods", file=sys.stderr)
        return 2
    try:
        apply_product_discard(slug, note=args.note)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"OK product_discard slug={slug}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())