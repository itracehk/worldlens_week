#!/usr/bin/env python3
"""選題／寫稿／分鏡｜依 write_ai.config.json 分派 Cursor SDK 或 Vertex（本庫）。

  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_write_ai_run.py \\
    --stage topic|narration|storyboard --slug <產品ID> [--emit] [--export]
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

_PKG = Path(__file__).resolve().parents[1]
_OUT = (
    Path(os.environ["OUT_ROOT"]).resolve()
    if (os.environ.get("OUT_ROOT") or "").strip()
    else _PKG.parents[2]
)
sys.path.insert(0, str(_PKG))

from write_ai_config import provider_for_stage  # noqa: E402


def _run(cmd: list[str], *, env: dict[str, str] | None = None) -> int:
    e = os.environ.copy()
    e["OUT_ROOT"] = str(_OUT)
    if env:
        e.update(env)
    print("RUN:", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, cwd=str(_OUT), env=e)
    return int(r.returncode)


def run_topic(slug: str, *, emit: bool, provider: str) -> int:
    if provider == "vertex":
        cmd = [
            sys.executable,
            str(_PKG / "cron" / "flash_vertex_topic.py"),
        ]
        if slug:
            cmd.extend(["--slug", slug])
        if emit:
            cmd.append("--register")
        return _run(cmd)
    if provider == "cursor_sdk":
        if not slug:
            print("FAIL: cursor topic 需要 --slug", file=sys.stderr)
            return 2
        env = {
            "WEEK_RUN_SLUG": slug,
            "FORCE_AUTO_TOPIC": "1",
        }
        return _run(
            ["/bin/bash", str(_PKG / "cron" / "flash_auto_topic.sh")],
            env=env,
        )
    print(f"FAIL: provider={provider} 尚未接選題", file=sys.stderr)
    return 5


def run_narration(slug: str, *, emit: bool, provider: str) -> int:
    if not slug:
        print("FAIL: narration 需要 --slug", file=sys.stderr)
        return 2
    if provider == "vertex":
        cmd = [
            sys.executable,
            str(_PKG / "cron" / "flash_vertex_narration.py"),
            "--slug",
            slug,
        ]
        if emit:
            cmd.append("--emit")
        return _run(cmd)
    if provider == "cursor_sdk":
        env = {"WEEK_RUN_SLUG": slug}
        return _run(
            ["/bin/bash", str(_PKG / "cron" / "flash_auto_narration_once.sh")],
            env=env,
        )
    print(f"FAIL: provider={provider} 尚未接寫稿", file=sys.stderr)
    return 5


def run_storyboard(slug: str, *, export: bool, provider: str) -> int:
    """Vertex＝整檔 A2；再（預設）flash_shot_pieces --export 拆每鏡 memo/compose。"""
    if not slug:
        print("FAIL: storyboard 需要 --slug", file=sys.stderr)
        return 2
    if provider == "vertex":
        rc = _run(
            [
                sys.executable,
                str(_PKG / "cron" / "flash_vertex_storyboard.py"),
                "--slug",
                slug,
            ]
        )
        if rc != 0:
            return rc
        if not export:
            print(
                "NOTE: 已寫整檔 memo＋compose｜未 --export｜"
                "拆鏡請 flash_shot_pieces --export",
                flush=True,
            )
            return 0
        # 拆鏡工人（單義｜整檔→每鏡 memo／compose）
        return _run(
            [
                sys.executable,
                str(_PKG / "flash_shot_pieces.py"),
                "--slug",
                slug,
                "--export",
            ]
        )
    if provider == "cursor_sdk":
        # 靜默／cron：同選題／寫稿＝flash_auto_*＋FLASH_STAGE=storyboard
        env = {"WEEK_RUN_SLUG": slug, "FLASH_STAGE": "storyboard"}
        rc = _run(
            ["/bin/bash", str(_PKG / "cron" / "flash_auto_storyboard_once.sh")],
            env=env,
        )
        if rc != 0:
            return rc
        if not export:
            print(
                "NOTE: 已寫整檔 memo＋compose｜未 --export｜"
                "拆鏡請 flash_shot_pieces --export",
                flush=True,
            )
            return 0
        return _run(
            [
                sys.executable,
                str(_PKG / "flash_shot_pieces.py"),
                "--slug",
                slug,
                "--export",
            ]
        )
    print(f"FAIL: provider={provider} 尚未接分鏡", file=sys.stderr)
    return 5


def main() -> int:
    ap = argparse.ArgumentParser(description="write_ai 分派｜選題／寫稿／分鏡")
    ap.add_argument(
        "--stage",
        required=True,
        choices=("topic", "narration", "storyboard"),
    )
    ap.add_argument("--slug", default="")
    ap.add_argument(
        "--emit",
        action="store_true",
        help="topic＝register＋emit；narration＝ai_stage_emit",
    )
    ap.add_argument(
        "--export",
        action="store_true",
        help="storyboard＝寫整檔後連做 L36 flash_shot_pieces --export（拆鏡另工；預設不連做）",
    )
    ap.add_argument(
        "--no-export",
        action="store_true",
        help="storyboard＝只寫整檔（預設行為；相容旗標）",
    )
    ap.add_argument(
        "--provider",
        default="",
        help="覆寫設定檔（cursor_sdk｜vertex｜other）",
    )
    args = ap.parse_args()
    provider = (args.provider or "").strip() or provider_for_stage(args.stage)
    print(
        f"START flash_write_ai_run stage={args.stage} provider={provider} "
        f"slug={args.slug or '—'}",
        flush=True,
    )
    if args.stage == "topic":
        return run_topic(args.slug.strip(), emit=args.emit, provider=provider)
    if args.stage == "narration":
        return run_narration(args.slug.strip(), emit=args.emit, provider=provider)
    # 預設只寫整檔；要連做拆鏡須 --export（Maker：P05 與 L36 分開）
    do_export = bool(args.export) and not bool(args.no_export)
    return run_storyboard(
        args.slug.strip(), export=do_export, provider=provider
    )


if __name__ == "__main__":
    raise SystemExit(main())
