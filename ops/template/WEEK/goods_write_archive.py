#!/usr/bin/env python3
"""goods 產物｜覆寫前必 archive（硬｜2026-12-01）。

規則：工人輸出若目標檔已存在 → **先**移入 archive／再寫新檔；**禁**直接覆蓋。
適用：`goods/week/<slug>/` 下講稿、分鏡 batch、frames、成片、ASS、meta 等。
"""
from __future__ import annotations

import os
import shutil
import time
from pathlib import Path

def archive_stamp() -> str:
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())


def archive_dir_for(path: Path) -> Path:
    """硬：原 path 同層 archive/（例 batches/foo.md → batches/archive/）。禁抬到上一層。"""
    return path.parent / "archive"


def archive_existing(path: Path, *, note: str = "") -> Path | None:
    """目標已存在且 size>0 → move 到 archive/，回傳新路徑；否則 None。"""
    del note
    if not path.is_file():
        return None
    try:
        if path.stat().st_size <= 0:
            return None
    except OSError:
        return None
    arch = archive_dir_for(path)
    arch.mkdir(parents=True, exist_ok=True)
    dest = arch / f"{path.stem}_REV_{archive_stamp()}{path.suffix}"
    if dest.exists():
        dest = arch / f"{path.stem}_REV_{archive_stamp()}_{os.getpid()}{path.suffix}"
    shutil.move(str(path), str(dest))
    return dest


def prepare_replace(path: Path, *, note: str = "") -> Path | None:
    """寫新檔前呼叫。回傳已 archive 路徑（可印 log）。"""
    return archive_existing(path, note=note)


def write_text(path: Path, text: str, *, encoding: str = "utf-8", note: str = "") -> Path | None:
    archived = prepare_replace(path, note=note)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding=encoding)
    return archived


def write_bytes(path: Path, data: bytes, *, note: str = "") -> Path | None:
    archived = prepare_replace(path, note=note)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return archived


def copy2_replace(src: Path, dest: Path, *, note: str = "") -> Path | None:
    """shutil.copy2 覆寫前先 archive dest。"""
    archived = prepare_replace(dest, note=note)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    return archived
