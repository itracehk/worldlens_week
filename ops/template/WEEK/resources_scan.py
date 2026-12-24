#!/usr/bin/env python3
"""掃 workspace `resources/RES-NNNNNN`（六位序號｜禁 INDEX.md）。"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]

RES_LIB_WIDTH = 6
RES_LIB_RE = re.compile(rf"^RES-\d{{{RES_LIB_WIDTH}}}$")
LEGACY_LIB_RE = re.compile(r"^RES-(\d{1,8})$")


def format_lib_id(n: int) -> str:
    return f"RES-{int(n):0{RES_LIB_WIDTH}d}"


def normalize_lib_id(raw: str) -> str | None:
    """舊四位等 → 現行六位；非序號庫 id 回 None。"""
    raw = (raw or "").strip()
    if RES_LIB_RE.match(raw):
        return raw
    m = LEGACY_LIB_RE.match(raw)
    if not m:
        return None
    return format_lib_id(int(m.group(1)))
PRIMARY_NAMES = (
    "source.svg",
    "source.png",
    "source.jpg",
    "source.jpeg",
    "source.webp",
    "portrait.jpg",
    "portrait.jpeg",
    "portrait.png",
    "portrait.webp",
)

SKIP_DIR = frozenset({"_archive", "__pycache__", "portraits"})


def resources_root() -> Path:
    return OUT / "resources"


def portraits_root() -> Path:
    """相容舊路徑（`_archive`）。"""
    return resources_root() / "portraits"


def find_lib_dir(lib_id: str) -> Path | None:
    lib_id = normalize_lib_id((lib_id or "").strip()) or ""
    if not lib_id:
        return None
    p = resources_root() / lib_id
    if p.is_dir():
        return p
    return None


def find_lib_meta(lib_id: str) -> Path | None:
    d = find_lib_dir(lib_id)
    if d is None:
        return None
    p = d / "META.md"
    return p if p.is_file() else None


def find_primary_in_dir(folder: Path) -> Path | None:
    if not folder.is_dir():
        return None
    for name in PRIMARY_NAMES:
        p = folder / name
        if p.is_file():
            return p
    return None


def resolve_lib_source(lib_id: str) -> Path | None:
    d = find_lib_dir(lib_id)
    if d is None:
        return None
    return find_primary_in_dir(d)


@lru_cache(maxsize=1)
def _slug_index() -> dict[str, str]:
    """library_slug / related_slug / 舊 slug 目錄名 → lib_id。"""
    idx: dict[str, str] = {}
    root = resources_root()
    if not root.is_dir():
        return idx
    old = portraits_root()
    if old.is_dir():
        for child in old.iterdir():
            if child.is_dir() and not child.name.startswith("_"):
                if not RES_LIB_RE.match(child.name):
                    if find_primary_in_dir(child):
                        idx.setdefault(child.name, child.name)
    for child in sorted(root.iterdir()):
        if not child.is_dir() or child.name in SKIP_DIR or child.name.startswith("."):
            continue
        lib_id = normalize_lib_id(child.name)
        if not lib_id:
            continue
        meta = child / "META.md"
        if not meta.is_file():
            continue
        text = meta.read_text(encoding="utf-8", errors="replace")
        from resource_meta_parse import meta_field  # noqa: WPS433

        kind = (meta_field(text, "kind") or "").lower()
        for key in ("library_slug", "related_slug"):
            val = (meta_field(text, key) or "").strip()
            if not val or val == "—":
                continue
            prev = idx.get(val)
            if prev and kind != "portrait":
                continue
            if prev and kind == "portrait":
                idx[val] = lib_id
            else:
                idx.setdefault(val, lib_id)
    return idx


def lib_id_for_slug(slug: str) -> str | None:
    slug = (slug or "").strip()
    if not slug:
        return None
    hit = _slug_index().get(slug)
    if hit:
        norm = normalize_lib_id(hit)
        if norm:
            return norm
    norm = normalize_lib_id(slug)
    if norm:
        return norm if find_lib_dir(norm) else None
    return None


def resolve_portrait_slug(slug: str) -> Path | None:
    slug = (slug or "").strip()
    if not slug or "/" in slug or ".." in slug:
        return None
    lib_id = lib_id_for_slug(slug)
    if lib_id:
        d = find_lib_dir(lib_id)
        if d is not None:
            return find_primary_in_dir(d)
    legacy = portraits_root() / slug
    return find_primary_in_dir(legacy) if legacy.is_dir() else None


def slug_exists(slug: str) -> bool:
    return resolve_portrait_slug(slug) is not None


def list_lib_ids() -> list[str]:
    root = resources_root()
    if not root.is_dir():
        return []
    out: list[str] = []
    for child in sorted(root.iterdir()):
        if not child.is_dir():
            continue
        norm = normalize_lib_id(child.name)
        if norm and child.name == norm:
            out.append(norm)
    return out


def next_lib_id() -> str:
    root = resources_root()
    nums: list[int] = []
    if root.is_dir():
        for child in root.iterdir():
            if child.is_dir():
                m = LEGACY_LIB_RE.match(child.name)
                if m:
                    nums.append(int(m.group(1)))
    n = max(nums) + 1 if nums else 1
    return format_lib_id(n)


def ext_for_path(p: Path) -> str:
    return p.suffix if p.suffix else ".bin"


def clear_slug_index_cache() -> None:
    _slug_index.cache_clear()