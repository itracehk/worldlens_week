#!/usr/bin/env python3
"""靜默鏈【過】（**廢 2026-11-30**）：改 no-op；產線無【過】閘，唯 M02 驗內容非空。

保留 CLI 相容 cron 殼；`--verify` 恆 OK。

階段：
  write   ＝ K02 鎖題（若未鎖）＋ K04 文稿過（.narration_pass）
  image   ＝ ③ 頭像過（.res_custom_pass）
  record  ＝ ④⑤ 錄音／錄像過（.audio_pass / .video_pass）
  produce ＝ image + record（製片槽收尾）
  all     ＝ write + produce（寫作槽若已跑 K01/K03 後補過）

用法：
  python3 ops/template/WEEK/flash_silent_lifecycle_passes.py \\
    --slug <slug> --phase write|image|record|produce|all [--note …]
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
OPS = PKG.parents[1]
OUT = PKG.parents[2]
for p in (PKG, OPS, OPS / "system"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from product_run_paths import run_dir  # noqa: E402


def _norm_slug(raw: str) -> str:
    s = (raw or "").strip().replace("\\", "/")
    for prefix in ("goods/week/", "flash/"):
        if s.startswith(prefix):
            s = s[len(prefix) :]
    return s.strip("/")


def _py() -> str:
    return sys.executable


def _run(cmd: list[str], *, soft: bool = False) -> int:
    print("RUN", " ".join(cmd), flush=True)
    rc = subprocess.call(cmd)
    if rc != 0 and not soft:
        raise SystemExit(rc)
    return rc


def _topic_locked(slug: str) -> bool:
    from flash_manifest import load_catalog  # noqa: WPS433

    cat = load_catalog()
    items = cat.get("items") if isinstance(cat.get("items"), dict) else {}
    it = items.get(slug) or {}
    lc = it.get("lifecycle") if isinstance(it.get("lifecycle"), dict) else {}
    pl = lc.get("topic_payload") if isinstance(lc.get("topic_payload"), dict) else {}
    if pl.get("k02_at"):
        return True
    ev_path = OUT / "runs" / "event_log" / "events.jsonl"
    if not ev_path.is_file():
        return False
    try:
        size = ev_path.stat().st_size
        with ev_path.open("rb") as f:
            f.seek(max(0, size - 500_000))
            chunk = f.read().decode("utf-8", errors="replace")
    except OSError:
        return False
    import json

    for line in reversed(chunk.splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if str(ev.get("slug") or "").strip() != slug:
            continue
        if str(ev.get("action") or "").strip() == "topic_lock":
            return True
    return False


def phase_write(slug: str, note: str) -> None:
    print(f"SKIP silent_lifecycle_passes (retired): write slug={slug}", flush=True)


def phase_image(slug: str, note: str) -> None:
    print(f"SKIP silent_lifecycle_passes (retired): image slug={slug}", flush=True)


def phase_record(slug: str, note: str) -> None:
    print(f"SKIP silent_lifecycle_passes (retired): record slug={slug}", flush=True)


def phase_produce(slug: str, note: str) -> None:
    phase_image(slug, note)
    phase_record(slug, note)


def _event_actions(slug: str) -> set[str]:
    import json

    ev_path = OUT / "runs" / "event_log" / "events.jsonl"
    acts: set[str] = set()
    if not ev_path.is_file():
        return acts
    try:
        size = ev_path.stat().st_size
        with ev_path.open("rb") as f:
            f.seek(max(0, size - 2_000_000))
            chunk = f.read().decode("utf-8", errors="replace")
    except OSError:
        return acts
    for line in chunk.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if str(ev.get("slug") or "").strip() != slug:
            continue
        act = str(ev.get("action") or "").strip()
        if act:
            acts.add(act)
    return acts


def _k02_locked(slug: str) -> bool:
    if _topic_locked(slug):
        return True
    return "topic_lock" in _event_actions(slug)


# (薄章, event_log action)
_VERIFY_WRITE: list[tuple[str, str]] = [
    (".narration_pass", "narration_pass"),
]
_VERIFY_PRODUCE: list[tuple[str, str]] = [
    (".res_custom_pass", "res_custom_pass"),
    (".audio_pass", "audio_pass"),
    (".video_pass", "video_pass"),
]
_VERIFY_AUDIT: list[tuple[str, str]] = [
    (".publish_pass", "publish_pass"),
]


def verify_strict(slug: str, expect: str) -> list[str]:
    """廢【過】硬閘（2026-11-30）；恆不阻擋。"""
    _ = slug, expect
    return []


def main() -> None:
    ap = argparse.ArgumentParser(description="靜默鏈【過】｜與人工閘相同工人")
    ap.add_argument("--slug", required=True)
    ap.add_argument(
        "--phase",
        choices=("write", "image", "record", "produce", "all"),
        help="執行【過】（與 --verify 二擇一）",
    )
    ap.add_argument(
        "--verify",
        choices=("write", "produce", "audit", "cron_make"),
        help="僅驗證薄章+event（硬；Cron 收尾）",
    )
    ap.add_argument("--note", default="靜默", help="併入各步 emit 註記")
    args = ap.parse_args()
    slug = _norm_slug(args.slug)
    if not slug:
        raise SystemExit("缺 slug")
    if args.verify:
        miss = verify_strict(slug, args.verify)
        if miss:
            print("FAIL lifecycle_gate:", ", ".join(miss), file=sys.stderr)
            raise SystemExit(2)
        print(f"OK lifecycle_gate: {slug} expect={args.verify}")
        return
    if not args.phase:
        raise SystemExit("須 --phase 或 --verify")
    note = (args.note or "靜默").strip()
    ph = args.phase
    if ph == "write":
        phase_write(slug, note)
        miss = verify_strict(slug, "write")
    elif ph == "image":
        phase_image(slug, note)
        miss = verify_strict(slug, "produce")
    elif ph == "record":
        phase_record(slug, note)
        miss = verify_strict(slug, "produce")
    elif ph == "produce":
        phase_produce(slug, note)
        miss = verify_strict(slug, "produce")
    else:
        phase_write(slug, note)
        phase_produce(slug, note)
        miss = verify_strict(slug, "write") + verify_strict(slug, "produce")
    if miss:
        print("FAIL lifecycle_passes 殘缺:", ", ".join(miss), file=sys.stderr)
        raise SystemExit(2)
    print(f"OK silent_lifecycle_passes: {slug} phase={ph}")


if __name__ == "__main__":
    main()