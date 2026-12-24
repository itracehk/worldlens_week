#!/usr/bin/env python3
"""O25 快取刷新：重寫 HTML ＋ 側車 JSON（供瀏覽器「同步資料」）。"""
from __future__ import annotations

import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
for p in (PKG, PKG.parents[1], PKG.parents[1] / "system"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from flash_lifecycle_print import build_report, write_lifecycle_artifacts  # noqa: E402


def refresh_o25(*, quiet: bool = True) -> None:
    write_lifecycle_artifacts(build_report(), quiet=quiet)


def main() -> int:
    refresh_o25(quiet=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())