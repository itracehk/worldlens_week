#!/usr/bin/env python3
"""解析 `worldlens.resource_meta/v1` 表格 META（resources／portraits／goods）。"""
from __future__ import annotations

import re

TABLE_ROW = re.compile(
    r"^\|\s*\*\*(?P<key>[^*]+)\*\*\s*\|[^|]*\|\s*(?P<val>[^|]*?)\s*\|",
    re.M,
)


def meta_table_fields(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for m in TABLE_ROW.finditer(text or ""):
        key = m.group("key").strip()
        val = m.group("val").strip().strip("`")
        if key and val and val != "—":
            out[key] = val
    return out


def meta_field(text: str, key: str) -> str | None:
    return meta_table_fields(text).get(key)


def meta_acquisition_is_made(text: str) -> bool:
    f = meta_table_fields(text)
    acq = f.get("acquisition") or ""
    if "製作" in acq:
        return True
    return bool(re.search(r"\*\*製作\*\*|取得方式[^\n]*製作", text or ""))


def meta_acquisition_is_download(text: str) -> bool:
    f = meta_table_fields(text)
    acq = f.get("acquisition") or ""
    if "下載" in acq:
        return True
    return bool(re.search(r"\*\*下載\*\*|取得方式[^\n]*下載", text or ""))


def meta_alias(text: str) -> str | None:
    f = meta_table_fields(text)
    if f.get("alias"):
        return f["alias"]
    m = re.search(r"別名[：:]\s*(.+)", text or "")
    return m.group(1).strip() if m else None


def meta_openart_ids(text: str) -> tuple[str | None, str | None]:
    f = meta_table_fields(text)
    hid = f.get("openart_history_id")
    rid = f.get("openart_resource_id")
    if hid or rid:
        return hid, rid
    blob = text or ""
    m1 = re.search(r"historyId[：:]\s*`([^`]+)`", blob)
    m2 = re.search(r"resourceId[：:]\s*`([^`]+)`", blob)
    return (m1.group(1).strip() if m1 else None, m2.group(1).strip() if m2 else None)