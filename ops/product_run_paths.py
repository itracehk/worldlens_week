"""產品產出目錄（硬｜2026-11-24）：

- 活躍：goods/week/<slug>（週報宿主；≠ ops/template 工人包）
- 下架：trash/week/（OUT 根）
- 相容：`goods/week/`、`FLASH_*` 庫名僅讀舊樹（2026-12-01 前）
- runs/ 僅管理庫；相容舊 runs/、根 flash/、week/。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

# 人眼／菜單／HANDOFF：`goods/week|week/<slug>`（非 runs/<slug>）
_LEGACY_RUN_BACKTICK = re.compile(
    r"`(?:runs|flash|week|products/(?:flash|week))/(\d{4}-\d{2}-\d{2}_[^`]+)`"
)

OUT = Path(__file__).resolve().parents[1]
GOODS_OUT = "goods"
WEEK_SLUG = re.compile(r"_long-.+-week", re.I)

LEGACY_RUN_PARENTS = frozenset({"runs", "flash", "week", "flash", "trash"})


def product_key(slug: str) -> str:
    """2026-12-01 起預設週報宿主 week；舊 slug 不含 -week 仍 week。"""
    return "week"


def _week_trash(item: dict | None) -> bool:
    if not item:
        return False
    st = (item.get("status") or "")
    if "已下架" in st:
        return True
    yt = item.get("youtube") or {}
    if (yt.get("video_id") or "").strip() in ("", "—") and yt.get("deleted_at"):
        return True
    return False


def _flash_trash(item: dict | None) -> bool:
    if not item:
        return False
    return (item.get("stage") or "") == "deleted"


def is_trash(slug: str, item: dict | None) -> bool:
    return _week_trash(item) if product_key(slug) == "week" else _flash_trash(item)


def active_relpath(slug: str) -> str:
    return f"{GOODS_OUT}/{product_key(slug)}/{slug}"


def trash_relpath(slug: str) -> str:
    return f"trash/{product_key(slug)}/{slug}"


def run_relpath(slug: str, item: dict | None = None, *, prefer_trash: bool | None = None) -> str:
    if item:
        uri = (item.get("run_uri") or "").strip().rstrip("/")
        if uri:
            return uri
    pk = product_key(slug)
    trash = is_trash(slug, item) if prefer_trash is None else prefer_trash
    if trash:
        rel = trash_relpath(slug)
        if (OUT / rel).is_dir():
            return rel
    rel = active_relpath(slug)
    if (OUT / rel).is_dir():
        return rel
    # legacy（根 flash/｜week/｜runs/）
    for leg in (
        f"products/week/{slug}",
        f"products/week/{slug}",
        f"flash/{slug}",
        f"week/{slug}",
        f"runs/{slug}",
        f"runs/trash/{slug}",
    ):
        if (OUT / leg).is_dir():
            return leg
    return trash_relpath(slug) if trash else active_relpath(slug)


def run_dir(slug: str, item: dict | None = None, *, prefer_trash: bool | None = None) -> Path:
    if item and (item.get("run_uri") or "").strip():
        return OUT / run_relpath(slug, item, prefer_trash=prefer_trash)
    candidates: list[str] = []
    pk = product_key(slug)
    trash = is_trash(slug, item) if prefer_trash is None else prefer_trash
    if trash:
        candidates.append(trash_relpath(slug))
    candidates.extend(
        [
            active_relpath(slug),
            f"products/week/{slug}",
            f"products/week/{slug}",
            f"flash/{slug}",
            f"week/{slug}",
            f"runs/{slug}",
            f"runs/trash/{slug}",
        ]
    )
    seen: set[str] = set()
    for rel in candidates:
        if rel in seen:
            continue
        seen.add(rel)
        p = OUT / rel
        if p.is_dir():
            return p
    return OUT / (trash_relpath(slug) if trash else active_relpath(slug))


def rel_from_run(run: Path) -> str:
    """實體 episode 目錄 → 相對 OUT 路徑（goods/* 優先；舊樹仍可解析）。"""
    run = run.resolve()
    try:
        return str(run.relative_to(OUT.resolve()))
    except ValueError:
        return run_relpath(run.name)


def resolve_run_arg(arg: str) -> Path:
    """--run goods/week/<slug>｜week/…｜runs/…（舊）。"""
    raw = arg.strip().rstrip("/")
    p = Path(raw)
    if p.is_absolute():
        return p.resolve()
    if "/" in raw:
        return (OUT / raw).resolve()
    return run_dir(raw)


def slug_from_run_path(run: Path) -> str:
    return run.resolve().name


def run_parent_ok(run: Path) -> bool:
    parent = run.resolve().parent.name
    grand = run.resolve().parent.parent.name if run.parent.parent else ""
    great = (
        run.resolve().parent.parent.parent.name
        if run.resolve().parent.parent and run.resolve().parent.parent.parent
        else ""
    )
    if parent in ("flash", "week") and grand in (GOODS_OUT, "products"):
        return True
    if parent in ("flash", "week") and grand not in ("trash", GOODS_OUT, "products"):
        return True  # 舊根 flash/｜week/
    if parent == "runs" and grand != "trash":
        return True
    if grand == "trash" and parent in ("flash", "week"):
        return True
    return False


def rewrite_uri(val: str, slug: str, new_rel: str) -> str:
    if not val or not isinstance(val, str):
        return val
    pk = product_key(slug)
    prefixes = [
        f"runs/{slug}",
        f"runs/trash/{slug}",
        f"flash/{slug}",
        f"week/{slug}",
        f"{GOODS_OUT}/flash/{slug}",
        f"{GOODS_OUT}/week/{slug}",
        f"products/week/{slug}",
        f"products/week/{slug}",
        f"trash/week/{slug}",
        f"trash/week/{slug}",
    ]
    for old in prefixes:
        if val == old or val.startswith(old + "/"):
            return new_rel + val[len(old) :]
    return val


def rewrite_legacy_run_uris(text: str) -> str:
    """把 `` `runs/<slug>` `` 等舊路徑改成 `goods/week|week/<slug>`。"""
    if not text:
        return text

    def repl(m: re.Match[str]) -> str:
        slug = m.group(1).strip()
        return f"`{active_relpath(slug)}`"

    return _LEGACY_RUN_BACKTICK.sub(repl, text)


def patch_item_uris(item: dict[str, Any], slug: str, new_rel: str) -> None:
    item["run_uri"] = new_rel
    stack: list[Any] = [item]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            for k, v in list(cur.items()):
                if isinstance(v, str) and ("/" in v or k.endswith("_uri")):
                    cur[k] = rewrite_uri(v, slug, new_rel)
                elif isinstance(v, (dict, list)):
                    stack.append(v)
        elif isinstance(cur, list):
            for i, v in enumerate(cur):
                if isinstance(v, str) and "/" in v:
                    cur[i] = rewrite_uri(v, slug, new_rel)
                elif isinstance(v, (dict, list)):
                    stack.append(v)