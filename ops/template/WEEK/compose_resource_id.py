#!/usr/bin/env python3
"""分鏡資源 content id（硬）｜lib_id＝主檔 MD5（32 位小寫 hex）。

與集內鏡層 rid（RES-01…）分工：memo／layers 仍用兩位 RES-xx；掛庫對帳用 lib_id＝檔案指紋，避免 RES-000005 與 Tesla SVG 脫鉤。
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

_MD5_RE = re.compile(r"^[a-f0-9]{32}$")
_LEGACY_LIB_RE = re.compile(r"^RES-\d{6}$", re.I)


def file_content_md5(path: Path, *, chunk: int = 1 << 20) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def uri_prepublish_md5(uri: str) -> str:
    """下載前暫態：正規化 URI 字串的 MD5（intake 後應改為 file_content_md5）。"""
    u = (uri or "").strip()
    return hashlib.md5(u.encode("utf-8")).hexdigest()


def is_content_lib_id(raw: str) -> bool:
    return bool(_MD5_RE.fullmatch((raw or "").strip().lower()))


def is_legacy_lib_id(raw: str) -> bool:
    return bool(_LEGACY_LIB_RE.fullmatch((raw or "").strip().upper()))