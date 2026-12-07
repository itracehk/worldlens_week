#!/usr/bin/env python3
"""DB 管理一覽（正本＝本表 canon＋各庫檔｜禁 AI 手排｜禁掃碟當庫）。

嵌入口令「產線管理」畫面（PIPELINE_STATUS.html）；無獨立菜單口令。
除錯仍可單跑本檔 stdout／--json。

用法：
  python3 ops/system/db_list_print.py          # stdout（除錯）
  python3 ops/system/db_list_print.py --json
  python3 ops/system/db_list_print.py --check  # 多報撞庫／缺檔
"""
from __future__ import annotations

import argparse
import html
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from _paths import SYSTEM, OPS, OUT  # noqa: E402
PROD = OPS / "products" / "FLASH" / "WEEK_CATALOG.json"
OPS_DB = OUT / "runs" / "OPS_CATALOG.json"
RD = OUT / "runs" / "RD_CATALOG.json"
WEEK = OPS / "products" / "WEEK" / "WEEK_CATALOG.json"
EVENT_LOG_DIR = OUT / "runs" / "event_log"
INTAKE_MIRROR = OUT / "runs" / "INTAKE_QUEUE.txt"
HANDOFF = OUT / "runs" / "HANDOFF.md"

# 允許存在的機器庫／狀態源（再另造＝禁；改名單＝改本檔＋PRODUCT_SHEET）
DB_CANON: list[dict[str, str]] = [
    {
        "id": "prod",
        "name": "FLASH 全包庫",
        "uri": "ops/template/WEEK/WEEK_CATALOG.json",
        "role": "FLASH 正本｜全包內",
        "cmd": "產線管理／同步線上數據／產品管理…",
        "owns": "items／queue／portraits／channel／product_codes",
    },
    {
        "id": "week",
        "name": "匯報全包庫",
        "uri": "ops/template/WEEK/WEEK_CATALOG.json",
        "role": "匯報正本｜全包內",
        "cmd": "匯報*／讀本地報表",
        "owns": "匯報 items｜禁 FLASH.queue｜≠ RD",
    },
    {
        "id": "ops",
        "name": "項目管理庫",
        "uri": "runs/OPS_CATALOG.json",
        "role": "口令／角色／通知",
        "cmd": "菜單／角色列表／通知一覽／系統拓撲／產線管理",
        "owns": "commands／roles／mail_lists",
    },
    {
        "id": "channels",
        "name": "頻道登錄庫",
        "uri": "runs/CHANNEL_CATALOG.json",
        "role": "多頻道｜UC ID｜secrets 槽",
        "cmd": "依賴環境／上載工人自動讀",
        "owns": "channels｜product_defaults｜→A/B secrets",
    },
    {
        "id": "rd",
        "name": "R&D 庫（靈感臨時）",
        "uri": "runs/RD_CATALOG.json",
        "role": "idea→產品／系統｜非匯報正本",
        "cmd": "待辦事項",
        "owns": "ideas｜禁匯報 items（改 WEEK_CATALOG）｜禁入隊 queue[]",
    },
    {
        "id": "event_log",
        "name": "事件 log",
        "uri": "runs/event_log/",
        "role": "只 insert 閘門",
        "cmd": "待寄／出信（經管家）",
        "owns": "產線／通知回溯；產線管理脈衝 action=pipeline_status｜禁改舊列",
    },
    {
        "id": "intake_mirror",
        "name": "入隊鏡像（deprecated）",
        "uri": "runs/INTAKE_QUEUE.txt",
        "role": "已棄用｜勿讀",
        "cmd": "—",
        "owns": "真相＝WEEK_CATALOG.queue[]｜本檔不再同步",
    },
    {
        "id": "handoff",
        "name": "交接",
        "uri": "runs/HANDOFF.md",
        "role": "人眼交接",
        "cmd": "產線管理（對帳寫入 ## 產線現況）",
        "owns": "下一動／產線現況；狀態勿手寫蓋 DB",
    },
]


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return {"_error": str(e)}
    return data if isinstance(data, dict) else {"_error": "not_object"}


def _size_label(path: Path) -> str:
    if path.is_file():
        n = path.stat().st_size
        if n < 1024:
            return f"{n}B"
        if n < 1024 * 1024:
            return f"{n / 1024:.1f}KB"
        return f"{n / (1024 * 1024):.1f}MB"
    if path.is_dir():
        files = [p for p in path.rglob("*") if p.is_file()]
        n = sum(p.stat().st_size for p in files)
        return f"{len(files)}檔／{n / 1024:.1f}KB" if files else "0檔"
    return "缺"


def _prod_stats(data: dict[str, Any] | None) -> dict[str, Any]:
    if not data or data.get("_error"):
        return {"ok": False, "error": (data or {}).get("_error", "missing")}
    items = data.get("items") if isinstance(data.get("items"), dict) else {}
    queue = data.get("queue") if isinstance(data.get("queue"), list) else []
    stages: dict[str, int] = {}
    for it in items.values():
        if isinstance(it, dict):
            st = str(it.get("stage") or "?")
            stages[st] = stages.get(st, 0) + 1
    return {
        "ok": True,
        "updated_at": data.get("updated_at"),
        "schema": data.get("schema"),
        "items": len(items),
        "queue": len(queue),
        "stages": stages,
        "product_codes": len((data.get("product_codes") or {}).get("items") or [])
        if isinstance(data.get("product_codes"), dict)
        else 0,
    }


def _ops_stats(data: dict[str, Any] | None) -> dict[str, Any]:
    if not data or data.get("_error"):
        return {"ok": False, "error": (data or {}).get("_error", "missing")}
    cmds = data.get("commands") if isinstance(data.get("commands"), dict) else {}
    roles = data.get("roles") if isinstance(data.get("roles"), dict) else {}
    role_items = roles.get("items") if isinstance(roles.get("items"), dict) else {}
    return {
        "ok": True,
        "updated_at": data.get("updated_at"),
        "schema": data.get("schema"),
        "commands_ops": len(cmds.get("ops") or []) if isinstance(cmds.get("ops"), list) else 0,
        "commands_mbp": len(cmds.get("mbp") or []) if isinstance(cmds.get("mbp"), list) else 0,
        "roles": len(role_items),
    }


def _rd_stats(data: dict[str, Any] | None) -> dict[str, Any]:
    if not data or data.get("_error"):
        return {"ok": False, "error": (data or {}).get("_error", "missing")}
    items = data.get("items") if isinstance(data.get("items"), dict) else {}
    ideas = data.get("ideas") if isinstance(data.get("ideas"), dict) else {}
    return {
        "ok": True,
        "updated_at": data.get("updated_at"),
        "schema": data.get("schema"),
        "items": len(items),
        "ideas": len(ideas),
        "slugs": sorted(items.keys()),
    }


def _week_stats(data: dict[str, Any] | None) -> dict[str, Any]:
    if not data or data.get("_error"):
        return {"ok": False, "error": (data or {}).get("_error", "missing")}
    items = data.get("items") if isinstance(data.get("items"), dict) else {}
    return {
        "ok": True,
        "updated_at": data.get("updated_at"),
        "schema": data.get("schema"),
        "items": len(items),
        "slugs": sorted(items.keys()),
        "product_code": data.get("product_code") or "匯報",
    }


def _event_stats() -> dict[str, Any]:
    if not EVENT_LOG_DIR.is_dir():
        return {"ok": False, "error": "missing_dir"}
    files = sorted(p for p in EVENT_LOG_DIR.iterdir() if p.is_file())
    return {
        "ok": True,
        "files": len(files),
        "latest": files[-1].name if files else None,
    }


def build_snapshot() -> dict[str, Any]:
    prod = _load_json(PROD)
    ops = _load_json(OPS_DB)
    rd = _load_json(RD)
    week = _load_json(WEEK)
    prod_s = _prod_stats(prod)
    ops_s = _ops_stats(ops)
    rd_s = _rd_stats(rd)
    week_s = _week_stats(week)
    rows = []
    for spec in DB_CANON:
        uri = spec["uri"]
        path = OUT / uri.rstrip("/")
        row = {
            **spec,
            "exists": path.exists(),
            "size": _size_label(path) if path.exists() else "缺",
        }
        if spec["id"] == "prod":
            row["stats"] = prod_s
        elif spec["id"] == "week":
            row["stats"] = week_s
        elif spec["id"] == "ops":
            row["stats"] = ops_s
        elif spec["id"] == "rd":
            row["stats"] = rd_s
        elif spec["id"] == "event_log":
            row["stats"] = _event_stats()
        elif spec["id"] == "intake_mirror":
            qn = prod_s.get("queue") if prod_s.get("ok") else None
            deprecated = False
            if path.is_file():
                head = path.read_text(encoding="utf-8", errors="replace")[:200]
                deprecated = "DEPRECATED" in head
            row["stats"] = {
                "ok": path.is_file(),
                "note": (
                    f"deprecated｜產線 queue[]＝{qn}"
                    if deprecated
                    else f"仍像舊鏡像｜應停同步｜queue[]＝{qn}"
                ),
            }
            if path.is_file() and not deprecated:
                row["_stale_mirror"] = True
        elif spec["id"] == "handoff":
            row["stats"] = {
                "ok": path.is_file(),
                "mtime": datetime.fromtimestamp(
                    path.stat().st_mtime, tz=timezone.utc
                ).strftime("%Y-%m-%dT%H:%M:%SZ")
                if path.is_file()
                else None,
            }
        rows.append(row)

    issues: list[dict[str, str]] = []
    # 缺檔／舊鏡像未棄用
    for row in rows:
        if not row.get("exists"):
            issues.append(
                {
                    "kind": "missing",
                    "detail": f"缺 `{row['uri']}`（{row['name']}）",
                }
            )
        if row.pop("_stale_mirror", None):
            issues.append(
                {
                    "kind": "stale_mirror",
                    "detail": (
                        "`INTAKE_QUEUE.txt` 仍像舊鏡像｜應停同步"
                        "（save_catalog 會改寫 DEPRECATED 頭）"
                    ),
                }
            )
    # WEEK／RD slug 撞產線 items
    p_items = (prod.get("items") or {}) if prod else {}
    if prod_s.get("ok") and week_s.get("ok"):
        for slug in week_s.get("slugs") or []:
            if slug in p_items:
                st = (p_items.get(slug) or {}).get("stage")
                issues.append(
                    {
                        "kind": "collision",
                        "detail": (
                            f"WEEK `{slug}` 仍在產線 items｜stage={st}｜"
                            "應拔除（匯報禁flash 庫）"
                        ),
                    }
                )
    if prod_s.get("ok") and rd_s.get("ok") and rd:
        for slug in rd_s.get("slugs") or []:
            if slug in p_items:
                st = (p_items.get(slug) or {}).get("stage")
                issues.append(
                    {
                        "kind": "collision",
                        "detail": (
                            f"R&D `{slug}` 仍在產線 items｜stage={st}｜應拔除"
                        ),
                    }
                )
            if week_s.get("ok") and slug in set(week_s.get("slugs") or []):
                issues.append(
                    {
                        "kind": "collision",
                        "detail": (
                            f"`{slug}` 同時在 RD.items＋WEEK｜RD＝靈感臨時｜"
                            "应只留 WEEK_CATALOG"
                        ),
                    }
                )
    # 產線 draft 名像 long-week 但未進 WEEK
    if prod_s.get("ok") and prod:
        week_set = set(week_s.get("slugs") or [])
        for slug, it in (prod.get("items") or {}).items():
            if not isinstance(it, dict):
                continue
            if "long-" in str(slug) and "week" in str(slug) and slug not in week_set:
                issues.append(
                    {
                        "kind": "orphan_week",
                        "detail": (
                            f"產線 `{slug}` stage={it.get('stage')} 像匯報"
                            "但未在 WEEK_CATALOG｜考慮口令匯報庫 --register"
                        ),
                    }
                )
    # RD 仍掛匯報试寫
    if rd_s.get("ok") and (rd_s.get("slugs") or []):
        issues.append(
            {
                "kind": "rd_week_leak",
                "detail": (
                    f"RD_CATALOG.items 仍有 {len(rd_s.get('slugs') or [])} 筆｜"
                    "匯報正本＝WEEK_CATALOG｜請遷出"
                ),
            }
        )
    # product_codes（口令「產品管理」正本）
    if prod and not prod.get("_error"):
        pc = prod.get("product_codes")
        if not isinstance(pc, dict) or not (pc.get("items") or []):
            issues.append(
                {
                    "kind": "missing_product_codes",
                    "detail": "產線庫缺 product_codes.items｜口令「產品管理」會失效",
                }
            )
        for leak in ("commands", "roles", "mail_lists"):
            if isinstance(prod.get(leak), dict) and prod.get(leak):
                issues.append(
                    {
                        "kind": "mgmt_leak",
                        "detail": (
                            f"產線庫仍有 `{leak}`｜應在 OPS_CATALOG｜"
                            "跑 `python3 ops/ops_manifest.py --migrate`"
                        ),
                    }
                )
    if ops and not ops.get("_error"):
        if not isinstance(ops.get("commands"), dict) or not ops.get("commands"):
            issues.append(
                {
                    "kind": "missing_ops_commands",
                    "detail": "OPS_CATALOG 缺 commands｜菜單會失效",
                }
            )
        roles = ops.get("roles") if isinstance(ops.get("roles"), dict) else {}
        if not isinstance(roles.get("items"), dict) or not roles.get("items"):
            issues.append(
                {
                    "kind": "missing_ops_roles",
                    "detail": "OPS_CATALOG 缺 roles.items｜角色／通知會失效",
                }
            )
    elif not OPS_DB.is_file():
        issues.append(
            {
                "kind": "missing",
                "detail": "缺 `runs/OPS_CATALOG.json`｜先 ops_manifest.py --migrate",
            }
        )
    # docs 指針
    if prod and isinstance(prod.get("docs"), dict):
        docs = prod["docs"]
        if docs.get("machine_db") != "ops/template/WEEK/WEEK_CATALOG.json":
            issues.append(
                {
                    "kind": "docs_drift",
                    "detail": f"docs.machine_db={docs.get('machine_db')!r}",
                }
            )
        if docs.get("rd_catalog") != "runs/RD_CATALOG.json":
            issues.append(
                {
                    "kind": "docs_drift",
                    "detail": f"docs.rd_catalog={docs.get('rd_catalog')!r}（應為 runs/RD_CATALOG.json）",
                }
            )
        if docs.get("week_catalog") != "ops/template/WEEK/WEEK_CATALOG.json":
            issues.append(
                {
                    "kind": "docs_drift",
                    "detail": f"docs.week_catalog={docs.get('week_catalog')!r}（應為 ops/template/WEEK/WEEK_CATALOG.json）",
                }
            )
        if docs.get("ops_catalog") != "runs/OPS_CATALOG.json":
            issues.append(
                {
                    "kind": "docs_drift",
                    "detail": f"docs.ops_catalog={docs.get('ops_catalog')!r}（應為 runs/OPS_CATALOG.json）",
                }
            )

    return {
        "checked_at": _now(),
        "rows": rows,
        "issues": issues,
        "ban": [
            "再另造狀態正本（允許＝產線／WEEK／OPS／R&D｜清單＝DB_CANON）",
            "commands／roles 寫回 PRODUCT_CATALOG",
            "AI 掃 runs/* 當庫",
            "WEEK／R&D 条目寫入 PRODUCT_CATALOG.queue",
            "匯報条目留在 RD_CATALOG.items（正本＝WEEK）",
            "手寫 HANDOFF 產片／入隊狀態蓋過 DB",
        ],
    }


def row_status_line(row: dict[str, Any]) -> str:
    """單庫現況一句（stdout 除錯用｜可較詳）。"""
    st = row.get("stats") or {}
    if row["id"] == "prod" and st.get("ok"):
        stages = st.get("stages") or {}
        stage_bit = "／".join(f"{k}:{v}" for k, v in sorted(stages.items()))
        return (
            f"items={st.get('items')}｜queue={st.get('queue')}｜"
            f"codes={st.get('product_codes')}｜"
            f"{stage_bit or '—'}｜upd={st.get('updated_at') or '—'}"
        )
    if row["id"] == "week" and st.get("ok"):
        return (
            f"items={st.get('items')}｜code={st.get('product_code')}｜"
            f"upd={st.get('updated_at') or '—'}"
        )
    if row["id"] == "ops" and st.get("ok"):
        return (
            f"ops口令={st.get('commands_ops')}｜mbp={st.get('commands_mbp')}｜"
            f"roles={st.get('roles')}｜upd={st.get('updated_at') or '—'}"
        )
    if row["id"] == "rd" and st.get("ok"):
        return (
            f"ideas={st.get('ideas')}｜items={st.get('items')}｜"
            f"upd={st.get('updated_at') or '—'}"
        )
    if row["id"] == "event_log" and st.get("ok"):
        return f"檔={st.get('files')}｜最新={st.get('latest') or '—'}"
    if row["id"] == "intake_mirror":
        return str(st.get("note") or row.get("size") or "—")
    if row["id"] == "handoff" and st.get("ok"):
        return f"mtime={st.get('mtime') or '—'}"
    return str(
        st.get("error") or ("缺檔" if not row.get("exists") else row.get("size") or "—")
    )


def row_status_compact(row: dict[str, Any]) -> str:
    """產線畫面用｜短句＋可換行（禁塞 path／ISO upd／全 stage 牆）。"""
    st = row.get("stats") or {}
    rid = row.get("id")
    if rid == "prod" and st.get("ok"):
        stages = st.get("stages") or {}
        up = stages.get("uploaded")
        qd = stages.get("queued")
        bits = [f"{st.get('items')}項", f"Q{st.get('queue')}"]
        if up is not None:
            bits.append(f"上{up}")
        if qd:
            bits.append(f"排{qd}")
        return "｜".join(str(b) for b in bits)
    if rid == "week" and st.get("ok"):
        return f"{st.get('items')}項｜匯報"
    if rid == "ops" and st.get("ok"):
        return f"口令{st.get('commands_ops')}｜角色{st.get('roles')}"
    if rid == "rd" and st.get("ok"):
        return f"靈感{st.get('ideas')}｜items{st.get('items')}"
    if rid == "event_log" and st.get("ok"):
        return f"檔{st.get('files')}"
    if rid == "handoff" and st.get("ok"):
        return "HANDOFF"
    if rid == "intake_mirror":
        return "棄用｜真相＝queue[]"
    return str(
        st.get("error") or ("缺檔" if not row.get("exists") else row.get("size") or "—")
    )


# 產線畫面略過（降噪｜stdout --check 仍列）
_PIPELINE_HTML_SKIP_IDS = frozenset({"intake_mirror"})


def render_pipeline_html_section(snap: dict[str, Any]) -> str:
    """產線管理畫面嵌入｜庫一覽＋撞庫（禁獨立口令頁｜精簡多行）。"""
    issues = snap.get("issues") or []
    checked = html.escape(str(snap.get("checked_at") or "—"))
    if "T" in checked:
        checked = checked.split("T")[0] + " " + checked.split("T")[1][:5] + "Z"
    if issues:
        banner = (
            f'<div class="db-banner bad">撞庫／缺檔 <b>{len(issues)}</b></div>'
        )
        iss_rows = "".join(
            f"<tr><td class='k'>{html.escape(str(i.get('kind') or ''))}</td>"
            f"<td>{html.escape(str(i.get('detail') or ''))}</td></tr>"
            for i in issues
        )
        iss_bit = (
            f'<table class="db-iss" role="presentation"><tbody>{iss_rows}</tbody></table>'
        )
    else:
        banner = '<div class="db-banner ok">庫檢查通過｜無缺檔／無撞庫</div>'
        iss_bit = ""
    cards: list[str] = []
    for row in snap.get("rows") or []:
        if not isinstance(row, dict):
            continue
        if str(row.get("id") or "") in _PIPELINE_HTML_SKIP_IDS:
            continue
        name = html.escape(str(row.get("name") or row.get("id") or "—"))
        cur = html.escape(row_status_compact(row))
        miss = " miss" if not row.get("exists") else ""
        cards.append(
            f"<div class='db-card{miss}'>"
            f"<div class='db-name'>{name}</div>"
            f"<div class='db-cur'>{cur}</div>"
            f"</div>"
        )
    table = (
        f"<div class='db-cards'>{''.join(cards)}</div>"
        if cards
        else "<div class='db-empty'>無庫列</div>"
    )
    return f"""
<section class="db-inv" aria-label="機器庫／撞庫">
<div class="top">
  <b>機器庫</b>
  <span class="meta">{checked}</span>
</div>
{banner}
{iss_bit}
{table}
</section>
"""


def render_table(snap: dict[str, Any], *, check: bool) -> str:
    lines = [
        "DB 管理（正本＝本表 canon＋各庫檔｜禁 AI 手排｜畫面＝產線管理）",
        f"檢查於 {snap.get('checked_at')}｜產線／WEEK／OPS／R&D",
        "",
        "### 機器庫／狀態源",
        "| 庫 | URI | 角色 | 口令 | 現況 |",
        "|---|---|---|---|---|",
    ]
    for row in snap["rows"]:
        cur = row_status_line(row)
        lines.append(
            f"| **{row['name']}** | `{row['uri']}` | {row['role']} | "
            f"{row['cmd']} | {cur} |"
        )

    lines.extend(
        [
            "",
            "### 誰管什麼",
            "| 庫 | 擁有欄／用途 |",
            "|---|---|",
        ]
    )
    for row in snap["rows"]:
        lines.append(f"| **{row['name']}** | {row['owns']} |")

    issues = snap.get("issues") or []
    lines.extend(["", "### 撞庫／缺檔檢查"])
    if issues:
        lines.extend(["| kind | 明細 |", "|---|---|"])
        for iss in issues:
            lines.append(f"| {iss.get('kind')} | {iss.get('detail')} |")
    else:
        lines.append("通過：無缺檔／無 R&D↔產線 slug 撞庫")
    if check:
        lines.append("（`--check`）")

    bans = snap.get("ban") or []
    if bans:
        lines.extend(["", "### 禁", *[f"- {b}" for b in bans]])

    lines.extend(
        [
            "",
            "相關口令：`產線管理`（畫面含本表）｜`待辦事項`｜`同步線上數據`｜`菜單`。",
            "改 canon＝改 `ops/system/db_list_print.py` 的 `DB_CANON`＋`docs/PRODUCT_SHEET.md`。",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Print DB inventory（嵌入產線管理；本檔＝除錯 stdout）"
    )
    ap.add_argument("--json", action="store_true")
    ap.add_argument(
        "--check",
        action="store_true",
        help="強調檢查結果（預設仍會做撞庫掃描並列入）",
    )
    args = ap.parse_args()
    snap = build_snapshot()
    # always compute issues; --check only changes empty-state wording
    if args.json:
        print(json.dumps(snap, ensure_ascii=False, indent=2))
        return 0
    print(render_table(snap, check=args.check or bool(snap.get("issues"))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
