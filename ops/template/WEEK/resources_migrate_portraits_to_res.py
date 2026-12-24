#!/usr/bin/env python3
"""一次性：portraits/<slug>|portraits/RES-* → resources/RES-NNNN（source.jpg）。"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

OUT = Path(__file__).resolve().parents[3]
RES = OUT / "resources"
POR = RES / "portraits"

SLUG_TO_RES = {
    "elon-musk": "RES-0005",
    "gwynne-shotwell": "RES-0006",
    "jeff-bezos": "RES-0007",
    "jensen-huang": "RES-0008",
    "larry-ellison": "RES-0009",
    "mark-zuckerberg": "RES-0010",
    "sam-altman": "RES-0011",
    "satya-nadella": "RES-0012",
    "sundar-pichai": "RES-0013",
    "tim-cook": "RES-0014",
}


def _patch_meta(path: Path, lib_id: str, slug: str | None) -> None:
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"^# 資源說明｜.+$", f"# 資源說明｜{lib_id}", text, count=1, flags=re.M)
    if "**resource_id**" in text:
        text = re.sub(
            r"(^\|\s*\*\*resource_id\*\*\s*\|[^|]*\|)\s*[^|]*\|",
            rf"\1 `{lib_id}` |",
            text,
            count=1,
            flags=re.M,
        )
        text = re.sub(
            r"(^\|\s*\*\*primary_file\*\*\s*\|[^|]*\|)\s*[^|]*\|",
            r"\1 `source.jpg` |",
            text,
            count=1,
            flags=re.M,
        )
        if slug:
            if "**library_slug**" not in text:
                text = re.sub(
                    r"(^\|\s*\*\*related_slug\*\*\s*\|[^|]*\|)",
                    rf"\1\n| **library_slug** | ✓ | `{slug}` |",
                    text,
                    count=1,
                    flags=re.M,
                )
            text = re.sub(
                r"(^\|\s*\*\*related_slug\*\*\s*\|[^|]*\|)\s*[^|]*\|",
                rf"\1 `{slug}` |",
                text,
                count=1,
                flags=re.M,
            )
    path.write_text(text, encoding="utf-8")


def _move_dir(src: Path, lib_id: str, slug: str | None = None) -> None:
    dest = RES / lib_id
    if dest.exists():
        raise SystemExit(f"exists {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src), str(dest))
    for name in ("portrait.jpg", "portrait.jpeg", "portrait.png"):
        p = dest / name
        if p.is_file() and name != "source.jpg":
            p.rename(dest / "source.jpg")
            break
    _patch_meta(dest / "META.md", lib_id, slug)


def main() -> None:
    if (POR / "RES-0001").is_dir() and not (RES / "RES-0001").is_dir():
        _move_dir(POR / "RES-0001", "RES-0001", slug=None)
        print("OK RES-0001 commons")
    for slug, lib_id in SLUG_TO_RES.items():
        src = POR / slug
        if not src.is_dir():
            print("skip", slug)
            continue
        _move_dir(src, lib_id, slug)
        print("OK", lib_id, slug)


if __name__ == "__main__":
    main()