#!/usr/bin/env python3
"""R&D／靈感庫（正本＝runs/RD_CATALOG.json｜≠ PRODUCT_CATALOG｜禁 AI 手排）。

現實路徑：idea → 產品／系統。本庫＝靈感孵化；落地後產品進 PRODUCT、系統進 OPS／架構實作。
kind＝題材軌（產品開發／系統架構／市場…）；stage＝靈感→進行中→已落地。

用法：
  python3 ops/rd_list_print.py
  python3 ops/rd_list_print.py --idea '標題｜說明'
  python3 ops/rd_list_print.py --idea '市場｜標題｜說明'   # 或 --idea-kind 市場
  python3 ops/rd_list_print.py --idea-land <id>｜產品|系統
  python3 ops/rd_list_print.py --idea-done <id>
  python3 ops/rd_list_print.py --register goods/week/<slug>   # 试寫；匯報請 week_list_print
  python3 ops/rd_list_print.py --rewrite-uris   # items 內 handoff URI 收斂
  python3 ops/rd_list_print.py --json

匯報正本＝ops/template/WEEK/WEEK_CATALOG.json（RD＝靈感臨時）。
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from _paths import SYSTEM, OPS, OUT  # noqa: E402
RD_DB = OUT / "runs" / "RD_CATALOG.json"
PROD_DB = OPS / "template" / "FLASH" / "WEEK_CATALOG.json"

SEC_RE = re.compile(r"（约\s*(\d+)\s*s）|（約\s*(\d+)\s*s）|约\s*(\d+)\s*s|約\s*(\d+)\s*s", re.I)
PURPOSE = (
    "現實：idea → 產品／系統｜本庫＝靈感孵化"
    "（題材＝產品開發／系統架構／產線運維／市場／內容敘事／其他）"
    "＋不發布试寫｜產品落地→PRODUCT｜系統落地→OPS／架構｜禁入隊 queue[]｜口令 待辦事項（舊 R&D）"
)

# 題材軌（改這裡＝改庫 idea_kinds）；落地去向另見 lands_as＝產品｜系統
IDEA_KINDS: list[dict[str, str]] = [
    {"id": "產品開發", "summary": "→產品｜新產品／试寫線／未上線規格", "default_lands": "產品"},
    {"id": "系統架構", "summary": "→系統｜庫拆分／鎖／主從／互斥／路徑", "default_lands": "系統"},
    {"id": "產線運維", "summary": "→系統｜cron／queue／通知／開關", "default_lands": "系統"},
    {"id": "市場", "summary": "→產品｜定位／渠道／包裝／增長／競品", "default_lands": "產品"},
    {"id": "內容敘事", "summary": "→產品｜口播／版式／調性／封面", "default_lands": "產品"},
    {"id": "其他", "summary": "未定去向｜未分類靈光", "default_lands": ""},
]
KIND_IDS = [k["id"] for k in IDEA_KINDS]
KIND_DEFAULT_LANDS = {k["id"]: k.get("default_lands") or "" for k in IDEA_KINDS}
KIND_ALIASES = {
    "spark": "其他",
    "idea": "其他",
    "arch": "系統架構",
    "architecture": "系統架構",
    "ops": "產線運維",
    "product": "產品開發",
    "market": "市場",
    "go-to-market": "市場",
    "gtm": "市場",
    "content": "內容敘事",
}

# idea → 產品／系統 的階段正本
IDEA_STAGES: list[dict[str, str]] = [
    {"id": "靈感", "summary": "剛進庫／待決"},
    {"id": "進行中", "summary": "试寫／設計／驗中"},
    {"id": "已落地", "summary": "已變成產品或系統"},
]
STAGE_IDS = [s["id"] for s in IDEA_STAGES]
LANDS_AS = ("產品", "系統")


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _norm_kind(raw: str | None) -> str:
    s = str(raw or "").strip()
    if not s:
        return "其他"
    if s in KIND_IDS:
        return s
    low = s.lower()
    if low in KIND_ALIASES:
        return KIND_ALIASES[low]
    # fuzzy contain
    for kid in KIND_IDS:
        if kid in s or s in kid:
            return kid
    return "其他"


def _norm_stage(raw: str | None, status: str | None = None) -> str:
    s = str(raw or "").strip()
    if s in STAGE_IDS:
        return s
    st = str(status or "")
    if "已落地" in st or "已決" in st or "關閉" in st or "done" in st.lower():
        return "已落地"
    if "進行中" in st or "開發中" in st or "试寫" in st:
        return "進行中"
    if "靈感" in st or "待決" in st or not st:
        return "靈感"
    return "靈感"


def _norm_lands(raw: str | None, kind: str | None = None) -> str:
    s = str(raw or "").strip()
    if s in LANDS_AS:
        return s
    if s.lower() in ("product", "prod"):
        return "產品"
    if s.lower() in ("system", "sys", "ops"):
        return "系統"
    return str(KIND_DEFAULT_LANDS.get(_norm_kind(kind), "") or "")


def _ensure_kinds(data: dict[str, Any]) -> None:
    data["idea_kinds"] = IDEA_KINDS
    data["idea_stages"] = IDEA_STAGES
    data["pipeline"] = "idea → 產品／系統"
    data["schema"] = "worldlens.rd_catalog.v4"
    data["purpose"] = PURPOSE


def _normalize_idea(it: dict[str, Any]) -> dict[str, Any]:
    kid = _norm_kind(it.get("kind"))
    stage = _norm_stage(it.get("stage"), it.get("status"))
    lands = _norm_lands(it.get("lands_as"), kid)
    it["kind"] = kid
    it["stage"] = stage
    it["lands_as"] = lands
    # status 對齊 stage（保留既有文案若已含關鍵字）
    st = str(it.get("status") or "")
    if stage == "已落地" and "已落地" not in st and "已決" not in st:
        it["status"] = f"已落地｜{lands}" if lands else "已落地"
    elif stage == "進行中" and "進行中" not in st and "開發中" not in st:
        it["status"] = f"{kid}｜進行中" if kid else "進行中"
    elif stage == "靈感" and not st:
        it["status"] = "靈感｜待決"
    return it


def _load() -> dict[str, Any]:
    if not RD_DB.is_file():
        raise SystemExit(f"missing {RD_DB.relative_to(OUT)}")
    data = json.loads(RD_DB.read_text(encoding="utf-8"))
    if not isinstance(data.get("items"), dict):
        data["items"] = {}
    if not isinstance(data.get("ideas"), dict):
        data["ideas"] = {}
    _ensure_kinds(data)
    ideas = data["ideas"]
    for iid, it in list(ideas.items()):
        if not isinstance(it, dict):
            continue
        ideas[iid] = _normalize_idea(it)
    return data


def _save(data: dict[str, Any]) -> None:
    data["updated_at"] = _now()
    RD_DB.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def _rel(p: Path) -> str:
    try:
        return str(p.resolve().relative_to(OUT.resolve()))
    except Exception:
        return str(p)


def _abs_run_uri(rel: str) -> bool:
    if not rel:
        return False
    return rel.split("/", 1)[0] in (
        "runs",
        "goods",
        "trash",
        "flash",
        "week",
        "products",
    )


def _canonical_uri(base_rel: str, sub: str) -> str:
    """handoff 相對路徑 → goods/week|week 或 trash/*（相容 runs/）。"""
    sub = (sub or "").strip().lstrip("/")
    base = base_rel.rstrip("/")
    if not sub:
        return base
    if sub.startswith("runs/"):
        parts = sub.split("/", 2)
        if len(parts) >= 3:
            sub = parts[2]
        else:
            return base
    elif _abs_run_uri(sub):
        return sub
    return f"{base}/{sub}"


def _parse_handoff(text: str, run_slug: str, base_rel: str) -> dict[str, Any]:
    out: dict[str, Any] = {
        "run": run_slug,
        "product_code": "匯報",
        "status": "R&D｜不發布",
    }
    for ln in text.splitlines():
        s = ln.strip()
        if not s:
            continue
        if s.startswith("跨 chat 續做口令：") or s.startswith("跨 chat 续做口令："):
            out["cross_chat"] = s.split("：", 1)[-1].split(":", 1)[-1].strip()
        elif s.lower().startswith("prompt:"):
            out["prompt_uri"] = s.split(":", 1)[1].strip()
        elif s.startswith("講稿:") or s.startswith("讲稿:"):
            out["narration_uri"] = _canonical_uri(base_rel, s.split(":", 1)[1].strip())
        elif s.startswith("試聽:") or s.startswith("试听:"):
            body = s.split(":", 1)[1].strip()
            path_part = body.split("（")[0].split("(")[0].strip()
            out["listen_uri"] = _canonical_uri(base_rel, path_part)
            m = SEC_RE.search(body)
            if m:
                sec = next(g for g in m.groups() if g)
                out["listen_sec"] = int(sec)
        elif s.startswith("庫頭:") or s.startswith("库头:"):
            lib = s.split(":", 1)[1].strip().rstrip("/")
            # ops/assets/portraits/<slug>/
            m = re.search(r"portraits/([^/]+)", lib)
            if m:
                out["portrait_library_slug"] = m.group(1)
        elif s.startswith("狀態:") or s.startswith("状态:"):
            out["status"] = s.split(":", 1)[1].strip()
        elif s.startswith("主刀備註:") or s.startswith("主刀备注:"):
            out["notes"] = s.split(":", 1)[1].strip()
        elif s.startswith("下一步口令"):
            rest = s.split(":", 1)[-1].strip()
            # 改稿｜試聽重跑｜文稿過（…）
            rest = re.sub(r"（.*?）", "", rest).strip()
            cmds = [c.strip() for c in re.split(r"[｜|／/]", rest) if c.strip()]
            if cmds:
                out["next_cmds"] = cmds
        elif s.startswith("狀態備註:") or s.startswith("状态备注:"):
            note = s.split(":", 1)[1].strip()
            prev = str(out.get("notes") or "").strip()
            out["notes"] = f"{prev}｜{note}" if prev else note
    out["handoff_uri"] = f"{base_rel.rstrip('/')}/CHAT_HANDOFF.txt"
    out["run_uri"] = base_rel
    out["updated_at"] = _now()
    return out


def _merge_item(old: dict[str, Any], new: dict[str, Any]) -> dict[str, Any]:
    merged = dict(old)
    for k, v in new.items():
        if v is None or v == "":
            continue
        merged[k] = v
    merged["updated_at"] = _now()
    return merged


def rewrite_catalog_uris(data: dict[str, Any], *, dry_run: bool) -> list[str]:
    from product_run_paths import rewrite_uri, run_relpath  # noqa: WPS433

    notes: list[str] = []
    changed = False
    for slug, it in (data.get("items") or {}).items():
        if not isinstance(it, dict):
            continue
        base = run_relpath(slug, it)
        item_changed = False
        for key in ("handoff_uri", "narration_uri", "listen_uri", "prompt_uri"):
            if key in it and isinstance(it[key], str):
                new = rewrite_uri(it[key], slug, base)
                if new != it[key]:
                    it[key] = new
                    item_changed = True
        if it.get("run_uri") != base:
            it["run_uri"] = base
            item_changed = True
        if item_changed:
            notes.append(f"URI｜`{slug}`→`{base}`")
            changed = True
    if changed and not dry_run:
        _save(data)
    elif not notes:
        notes.append("URI｜無需改")
    return notes


def sync_from_handoffs(data: dict[str, Any], *, dry_run: bool) -> list[str]:
    from product_run_paths import run_relpath  # noqa: WPS433

    notes: list[str] = []
    items = data.setdefault("items", {})
    changed = False
    for slug, it in list(items.items()):
        if not isinstance(it, dict):
            continue
        base_rel = run_relpath(slug, it)
        uri = str(it.get("handoff_uri") or f"{base_rel.rstrip('/')}/CHAT_HANDOFF.txt")
        path = OUT / uri
        if not path.is_file():
            notes.append(f"缺 handoff｜`{uri}`")
            continue
        parsed = _parse_handoff(
            path.read_text(encoding="utf-8", errors="replace"), slug, base_rel
        )
        merged = _merge_item(it, parsed)
        if merged != it:
            notes.append(f"刷新｜`{slug}`")
            if not dry_run:
                items[slug] = merged
                changed = True
        else:
            notes.append(f"無變｜`{slug}`")
    if changed and not dry_run:
        _save(data)
    return notes


def register_run(data: dict[str, Any], run_rel: str, *, dry_run: bool) -> str:
    run_rel = run_rel.strip().rstrip("/")
    from product_run_paths import resolve_run_arg, run_dir  # noqa: WPS433

    if "/" in run_rel.strip():
        run_path = resolve_run_arg(run_rel)
    else:
        run_path = run_dir(run_rel)
    from product_run_paths import rel_from_run  # noqa: WPS433

    slug = run_path.name
    base_rel = rel_from_run(run_path)
    handoff = run_path / "CHAT_HANDOFF.txt"
    if not handoff.is_file():
        raise SystemExit(f"缺 CHAT_HANDOFF.txt：{_rel(handoff)}")
    parsed = _parse_handoff(
        handoff.read_text(encoding="utf-8", errors="replace"), slug, base_rel
    )
    old = (data.get("items") or {}).get(slug)
    if isinstance(old, dict):
        parsed = _merge_item(old, parsed)
    if not dry_run:
        data.setdefault("items", {})[slug] = parsed
        _save(data)
        # 自產線舊庫拔除，免 draft 撞帳
        _detach_from_prod(slug)
    return f"{'會登錄' if dry_run else '已登錄'}｜`{slug}`｜{parsed.get('cross_chat') or ''}"


def _detach_from_prod(slug: str) -> str:
    if not PROD_DB.is_file():
        return "no_prod_db"
    prod = json.loads(PROD_DB.read_text(encoding="utf-8"))
    items = prod.get("items")
    if not isinstance(items, dict) or slug not in items:
        return "not_in_prod"
    items.pop(slug, None)
    # also drop from any list refs under portraits used_by? leave steward
    prod["updated_at"] = _now()
    PROD_DB.write_text(
        json.dumps(prod, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return "detached"


def rd_slug_set(data: dict[str, Any] | None = None) -> set[str]:
    if data is None:
        if not RD_DB.is_file():
            return set()
        data = json.loads(RD_DB.read_text(encoding="utf-8"))
    items = data.get("items") or {}
    return {str(k) for k in items.keys()} if isinstance(items, dict) else set()


def _slugify_idea(title: str) -> str:
    s = unicodedata.normalize("NFKC", title or "").strip().lower()
    s = re.sub(r"\s+", "-", s)
    s = re.sub(r"[^a-z0-9\u4e00-\u9fff_-]+", "", s)
    s = s.strip("-_")[:48] or "idea"
    return s


def add_idea(
    data: dict[str, Any],
    text: str,
    *,
    dry_run: bool,
    source: str = "chat",
    kind: str | None = None,
) -> str:
    """登錄靈感：`標題｜說明` 或 `kind｜標題｜說明`。"""
    raw = (text or "").strip()
    if not raw:
        raise SystemExit(
            "--idea 需要文字（例：市場｜Shorts 包裝｜一句 或 出版互斥｜真 DB 鎖）"
        )
    parts = [p.strip() for p in re.split(r"[｜|]", raw) if p.strip()]
    parsed_kind = kind
    title = ""
    body = ""
    if parts and (parts[0] in KIND_IDS or parts[0].lower() in KIND_ALIASES):
        parsed_kind = parts[0]
        title = parts[1] if len(parts) > 1 else parts[0]
        body = "｜".join(parts[2:]) if len(parts) > 2 else ""
    elif len(parts) >= 2:
        title, body = parts[0], "｜".join(parts[1:])
    else:
        title, body = raw, ""
    title = title.strip()
    body = body.strip()
    kind_s = _norm_kind(parsed_kind)
    ideas = data.setdefault("ideas", {})
    if not isinstance(ideas, dict):
        ideas = {}
        data["ideas"] = ideas
    base_id = _slugify_idea(title)
    idea_id = base_id
    n = 2
    while idea_id in ideas and str((ideas[idea_id] or {}).get("title") or "") != title:
        idea_id = f"{base_id}-{n}"
        n += 1
    old = ideas.get(idea_id) if isinstance(ideas.get(idea_id), dict) else {}
    lands = _norm_lands(old.get("lands_as"), kind_s)
    row = _normalize_idea(
        {
            "id": idea_id,
            "title": title,
            "body": body or str(old.get("body") or ""),
            "status": str(old.get("status") or "靈感｜待決"),
            "kind": kind_s,
            "stage": str(old.get("stage") or "靈感"),
            "lands_as": lands,
            "source": source,
            "created_at": str(old.get("created_at") or _now()),
            "updated_at": _now(),
        }
    )
    lands_s = row.get("lands_as") or "未定"
    if dry_run:
        return f"會登錄 idea｜[{kind_s}→{lands_s}] `{idea_id}`｜{title}"
    ideas[idea_id] = row
    data["ideas"] = ideas
    _ensure_kinds(data)
    _save(data)
    return f"已登錄 idea｜[{kind_s}→{lands_s}] `{idea_id}`｜{title}"


def land_idea(
    data: dict[str, Any], spec: str, *, dry_run: bool
) -> str:
    """`--idea-land id｜產品|系統`：標已落地（產品→PRODUCT；系統→OPS／架構）。"""
    raw = (spec or "").strip()
    parts = [p.strip() for p in re.split(r"[｜|]", raw) if p.strip()]
    if not parts:
        raise SystemExit("--idea-land 需要：id｜產品|系統")
    idea_id = parts[0]
    lands_raw = parts[1] if len(parts) > 1 else ""
    ideas = data.setdefault("ideas", {})
    if not isinstance(ideas, dict) or idea_id not in ideas:
        raise SystemExit(f"無此 idea id：{idea_id}")
    row = _normalize_idea(dict(ideas[idea_id] or {}))
    lands = _norm_lands(lands_raw or row.get("lands_as"), row.get("kind"))
    if lands not in LANDS_AS:
        raise SystemExit(f"--idea-land 去向須為 產品|系統（得：{lands_raw or '空'}）")
    row["lands_as"] = lands
    row["stage"] = "已落地"
    row["status"] = f"已落地｜{lands}"
    row["updated_at"] = _now()
    hint = (
        "下一步寫入 PRODUCT_CATALOG"
        if lands == "產品"
        else "下一步寫入 OPS／架構實作"
    )
    if dry_run:
        return f"會標已落地｜`{idea_id}`→{lands}｜{hint}"
    ideas[idea_id] = row
    _save(data)
    return f"已落地｜`{idea_id}`→{lands}｜{row.get('title')}｜{hint}"


def mark_idea_done(data: dict[str, Any], idea_id: str, *, dry_run: bool) -> str:
    ideas = data.setdefault("ideas", {})
    if not isinstance(ideas, dict) or idea_id not in ideas:
        raise SystemExit(f"無此 idea id：{idea_id}")
    row = _normalize_idea(dict(ideas[idea_id] or {}))
    lands = row.get("lands_as") or _norm_lands(None, row.get("kind"))
    if lands in LANDS_AS:
        row["lands_as"] = lands
        row["stage"] = "已落地"
        row["status"] = f"已落地｜{lands}"
    else:
        row["stage"] = "已落地"
        row["status"] = "已決"
    row["updated_at"] = _now()
    if dry_run:
        return f"會標已決／已落地｜`{idea_id}`"
    ideas[idea_id] = row
    _save(data)
    dest = f"→{lands}" if lands else ""
    return f"已決｜`{idea_id}`{dest}｜{row.get('title')}"


def _append_idea_todos(lines: list[str], iid: str, it: dict[str, Any]) -> None:
    """Expand nested validation.todos (and plain todos[]) under an idea."""
    todos: list[Any] = []
    val = it.get("validation")
    if isinstance(val, dict) and isinstance(val.get("todos"), list):
        todos.extend(val["todos"])
    if isinstance(it.get("todos"), list):
        todos.extend(it["todos"])
    if not todos:
        return
    lines.extend(
        [
            "",
            f"##### 待辦 `{iid}`",
            "| done | id | 事項 |",
            "|---|---|---|",
        ]
    )
    for t in todos:
        if not isinstance(t, dict):
            continue
        done = "✅" if t.get("done") else "☐"
        lines.append(
            f"| {done} | `{t.get('id') or '—'}` | {t.get('label') or t.get('title') or '—'} |"
        )


def render_table(data: dict[str, Any], sync_notes: list[str] | None = None) -> str:
    lines = [
        "待辦事項／靈感庫（正本＝runs/RD_CATALOG.json｜≠ PRODUCT_CATALOG）",
        "口令用途＝**列出庫內全部 idea 進度＋巢狀待辦**",
        f"DB `updated_at`＝{data.get('updated_at') or '—'}｜{data.get('purpose') or PURPOSE}",
        "",
        "### 路徑",
        "`idea` → **產品**（PRODUCT_CATALOG）／**系統**（OPS／架構實作）",
        "| stage | 一句 |",
        "|---|---|",
    ]
    for s in data.get("idea_stages") or IDEA_STAGES:
        if isinstance(s, dict):
            lines.append(f"| **{s.get('id')}** | {s.get('summary') or '—'} |")

    lines.extend(
        [
            "",
            "### 題材軌（idea_kinds｜決定預設去向）",
            "| kind | 一句 |",
            "|---|---|",
        ]
    )
    for k in data.get("idea_kinds") or IDEA_KINDS:
        if isinstance(k, dict):
            lines.append(f"| **{k.get('id')}** | {k.get('summary') or '—'} |")

    lines.extend(["", "### 待辦進度（全部 ideas）"])
    ideas = data.get("ideas") or {}
    by_kind: dict[str, list[tuple[str, dict[str, Any]]]] = {kid: [] for kid in KIND_IDS}
    done_ideas: list[tuple[str, dict[str, Any]]] = []
    if isinstance(ideas, dict):
        for iid, it in ideas.items():
            if not isinstance(it, dict):
                continue
            it = _normalize_idea(dict(it))
            stage = str(it.get("stage") or "")
            kid = _norm_kind(it.get("kind"))
            if stage == "已落地" or "已決" in str(it.get("status") or ""):
                done_ideas.append((str(iid), it))
            else:
                by_kind.setdefault(kid, []).append((str(iid), it))

    any_open = any(by_kind.get(k) for k in KIND_IDS)
    if not any_open and not done_ideas:
        lines.append("（空）用 `--idea '市場｜標題｜說明'` 或 `--idea-kind 市場`")
    else:
        open_n = sum(len(by_kind.get(k) or []) for k in KIND_IDS)
        lines.append(f"未落地 **{open_n}**｜已落地 **{len(done_ideas)}**｜合計 **{open_n + len(done_ideas)}**")
        for kid in KIND_IDS:
            rows = by_kind.get(kid) or []
            if not rows:
                continue
            lines.extend(
                [
                    "",
                    f"#### {kid}（未落地）",
                    "| id | stage | → | 標題 | 一句 |",
                    "|---|---|---|---|---|",
                ]
            )
            for iid, it in sorted(
                rows, key=lambda x: str(x[1].get("updated_at") or ""), reverse=True
            ):
                body = str(it.get("body") or "").replace("\n", " ")
                if len(body) > 48:
                    body = body[:48] + "…"
                lines.append(
                    f"| `{iid}` | **{it.get('stage') or '靈感'}** | "
                    f"{it.get('lands_as') or '未定'} | "
                    f"{it.get('title') or '—'} | {body or '—'} |"
                )
                _append_idea_todos(lines, iid, it)
        if done_ideas:
            lines.extend(
                [
                    "",
                    "#### 已落地（全部）",
                    "| id | kind | stage | → | 標題 |",
                    "|---|---|---|---|---|",
                ]
            )
            for iid, it in sorted(
                done_ideas, key=lambda x: str(x[1].get("updated_at") or ""), reverse=True
            ):
                lines.append(
                    f"| `{iid}` | {_norm_kind(it.get('kind'))} | "
                    f"**{it.get('stage') or '已落地'}** | "
                    f"{it.get('lands_as') or '—'} | {it.get('title') or '—'} |"
                )
                _append_idea_todos(lines, iid, it)

    lines.extend(
        [
            "",
            "### 產品代號（本庫｜開發／试寫）",
            "| 代號 | 狀態 | 一句 | 跨 chat |",
            "|---|---|---|---|",
        ]
    )
    for pc in data.get("product_codes") or []:
        if not isinstance(pc, dict):
            continue
        lines.append(
            f"| **{pc.get('code') or '—'}** | {pc.get('status') or '—'} | "
            f"{pc.get('summary') or '—'} | `{pc.get('cross_chat') or '—'}` |"
        )

    lines.extend(
        [
            "",
            "### 试寫条目（不發布）",
            "| 跨 chat | run | 狀態 | 試聽秒 | 下一步 |",
            "|---|---|---|---|---|",
        ]
    )
    items = data.get("items") or {}
    if not items:
        lines.append("| （空） | — | — | — | — |")
    else:
        for slug in sorted(items.keys()):
            it = items[slug]
            if not isinstance(it, dict):
                continue
            nxt = it.get("next_cmds") or []
            nxt_s = "／".join(nxt) if isinstance(nxt, list) else str(nxt)
            sec = it.get("listen_sec")
            sec_s = str(sec) if sec is not None else "—"
            lines.append(
                f"| **{it.get('cross_chat') or '—'}** | `{it.get('run') or slug}` | "
                f"{it.get('status') or '—'} | {sec_s} | {nxt_s or '—'} |"
            )

    lines.extend(["", "### 備註／主刀"])
    any_notes = False
    for slug, it in sorted((items or {}).items()):
        if not isinstance(it, dict):
            continue
        note = str(it.get("notes") or "").strip()
        if note:
            any_notes = True
            lines.append(f"- `{slug}`：{note}")
    if not any_notes:
        lines.append("（無）")

    if sync_notes is not None:
        lines.append("")
        lines.append("### 同步")
        if sync_notes:
            lines.extend(f"- {n}" for n in sync_notes)
        else:
            lines.append("- （無）")

    bans = data.get("ban") or []
    if bans:
        lines.extend(["", "### 禁", *[f"- {b}" for b in bans]])

    lines.extend(
        [
            "",
            "idea：`--idea '市場｜標題｜說明'`｜kind＝"
            f"{'／'.join(KIND_IDS)}｜落地：`--idea-land <id>｜產品|系統`｜關閉：`--idea-done <id>`。",
            "试寫：`--register goods/week/<slug>`（須 CHAT_HANDOFF；自 FLASH 庫拔除）。",
            "URI 收斂：`--rewrite-uris`。",
            "改庫＝`runs/RD_CATALOG.json`；菜單口令＝`待辦事項`（舊 `R&D`）。",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="R&D / inspiration catalog")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-sync", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument(
        "--register",
        metavar="RUN",
        help="登錄试寫 goods/week/<slug>（讀 CHAT_HANDOFF；自 FLASH 庫拔除）",
    )
    ap.add_argument(
        "--rewrite-uris",
        action="store_true",
        help="items 內 handoff／講稿 URI 收斂至 goods/*",
    )
    ap.add_argument(
        "--idea",
        metavar="TEXT",
        help="登錄靈感：標題｜說明 或 kind｜標題｜說明",
    )
    ap.add_argument(
        "--idea-kind",
        metavar="KIND",
        help=f"靈感分類：{'／'.join(KIND_IDS)}",
    )
    ap.add_argument(
        "--idea-done",
        metavar="ID",
        help="idea 標已決／已落地",
    )
    ap.add_argument(
        "--idea-land",
        metavar="SPEC",
        help="落地：id｜產品|系統（產品→PRODUCT；系統→OPS／架構）",
    )
    args = ap.parse_args()
    data = _load()
    sync_notes: list[str] | None = None

    if args.idea:
        msg = add_idea(
            data, args.idea, dry_run=args.dry_run, kind=args.idea_kind
        )
        data = _load() if not args.dry_run else data
        sync_notes = [msg]
    elif args.idea_land:
        msg = land_idea(data, args.idea_land, dry_run=args.dry_run)
        data = _load() if not args.dry_run else data
        sync_notes = [msg]
    elif args.idea_done:
        msg = mark_idea_done(data, args.idea_done, dry_run=args.dry_run)
        data = _load() if not args.dry_run else data
        sync_notes = [msg]
    elif args.rewrite_uris:
        sync_notes = rewrite_catalog_uris(data, dry_run=args.dry_run)
        if not args.dry_run:
            data = _load()
    elif args.register:
        msg = register_run(data, args.register, dry_run=args.dry_run)
        data = _load() if not args.dry_run else data
        sync_notes = [msg]
    elif not args.no_sync:
        sync_notes = sync_from_handoffs(data, dry_run=args.dry_run)
        if not args.dry_run:
            data = _load()

    if args.json:
        out = dict(data)
        out["sync_notes"] = sync_notes
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    print(render_table(data, sync_notes))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
