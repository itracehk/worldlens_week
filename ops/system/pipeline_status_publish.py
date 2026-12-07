#!/usr/bin/env python3
"""已廢（2026-11-26）｜PIPELINE_STATUS.public 與 Pages 鏡像刪除。

戶外＝`reports_layout.PIPELINE_STATUS_SHARE_URL`（Dropbox；信／TG 只發連結）。
"""
from __future__ import annotations

import argparse
import json
import sys

from _paths import setup  # noqa: E402
from reports_layout import PIPELINE_STATUS_REL  # noqa: E402

setup()


def main() -> int:
    ap = argparse.ArgumentParser(description="已廢｜對外精簡產線 HTML 刪除")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    msg = {
        "ok": False,
        "skipped": True,
        "error": "已廢｜PIPELINE_STATUS.public.html 刪除",
        "note": f"戶外請手動分享 {PIPELINE_STATUS_REL}",
    }
    if args.json:
        print(json.dumps(msg, ensure_ascii=False, indent=2))
    else:
        print(f"[pipeline_publish] {msg['error']}｜{msg['note']}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())