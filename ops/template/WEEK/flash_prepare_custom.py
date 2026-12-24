#!/usr/bin/env python3
"""快訊備自製資源：製作類新人頭收尾＋驗單登記庫。

前置（chat／OpenArt）：生成大頭 → `portrait_intake.py` 入庫。
本工人：portrait_gate --check（已廢閘｜恆過）→ intake_enqueue（僅寫 catalog；**不入隊**）。
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]


def main() -> None:
    ap = argparse.ArgumentParser(description="快訊備自製資源：gate＋登記 catalog")
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument(
        "--skip-enqueue",
        action="store_true",
        help="只 gate --check（不登記 catalog）",
    )
    args = ap.parse_args()
    run = args.run.resolve()
    if not run.is_dir():
        raise SystemExit(f"run 不存在: {run}")

    gate = PKG / "portrait_gate.py"
    enq = PKG / "intake_enqueue.py"
    py = sys.executable

    print(f"PROGRESS flash_prepare_custom slug={run.name}", flush=True)
    print("PROGRESS portrait_gate --check（頭像／自製資源）", flush=True)
    r = subprocess.run(
        [py, str(gate), "--run", str(run), "--check"],
        cwd=str(OUT),
    )
    if r.returncode != 0:
        raise SystemExit(r.returncode)

    if args.skip_enqueue:
        print("OK flash_prepare_custom: gate only")
        return

    print("PROGRESS intake_enqueue（登記 catalog）", flush=True)
    r2 = subprocess.run([py, str(enq), "--run", str(run)], cwd=str(OUT))
    if r2.returncode != 0:
        raise SystemExit(r2.returncode)
    print("OK flash_prepare_custom: gated+registered")


if __name__ == "__main__":
    main()