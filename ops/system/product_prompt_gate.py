#!/usr/bin/env python3
"""產品文件包／門牌發現閘（硬｜2026-11-22｜R&D 產品prompt門牌）。

正本：產品包內 `WEEK_CATALOG.product_codes.items[]`（缺庫時 fallback＝`ops/template/WEEK/PROMPT.*` 在磁碟）
- **系統層**只認 `uid`（例 `flash`）＋`prompt_pkg`；**品牌 code**（例快訊）僅插件內文案
- `prompt_pkg`＝`ops/template/<PRODUCT>/`（門牌＋工人＋DB）
- `prompt`＝包內門牌（`PROMPT.txt`｜`.md`）
規則：文件包＋門牌齊＝在線；移走包／門牌＝軟下線（列表／菜單不掛；該線工人拒跑）。
禁掃碟補；禁互借他線正本。

用法：
  python3 ops/system/product_prompt_gate.py                 # 列在線／軟下線
  python3 ops/system/product_prompt_gate.py --check week    # 在線 exit 0；否則 2
  python3 ops/system/product_prompt_gate.py --check week --soft  # 缺檔 exit 0（cron）
  from product_prompt_gate import require_online, is_online
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from _paths import SYSTEM, OPS, OUT  # noqa: E402
CATALOG = OPS / "template" / "WEEK" / "WEEK_CATALOG.json"


def _rel(p: Path) -> str:
    try:
        return str(p.relative_to(OUT))
    except ValueError:
        return str(p)


def _default_flash_pkg_items() -> list[dict[str, Any]]:
    pkg = OPS / "template" / "WEEK"
    if not pkg.is_dir():
        return []
    for name in ("PROMPT.txt", "PROMPT.md"):
        prompt = pkg / name
        if prompt.is_file():
            return [
                {
                    "code": "匯報",
                    "uid": "week",
                    "prompt_pkg": "ops/template/WEEK",
                    "prompt": f"ops/template/WEEK/{name}",
                }
            ]
    return []


def _load_items() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    if CATALOG.is_file():
        try:
            data = json.loads(CATALOG.read_text(encoding="utf-8"))
            pc = data.get("product_codes")
            if isinstance(pc, dict):
                raw = pc.get("items")
                if isinstance(raw, list):
                    items = [x for x in raw if isinstance(x, dict)]
        except (OSError, json.JSONDecodeError):
            items = []
    if items:
        return items
    fallback = _default_flash_pkg_items()
    if fallback:
        return fallback
    raise SystemExit(
        f"缺產品門牌：無 {CATALOG.name} 且無 ops/template/WEEK/PROMPT.txt｜PROMPT.md"
    )


def _abs(raw: str) -> Path | None:
    raw = (raw or "").strip()
    if not raw:
        return None
    p = Path(raw)
    return p if p.is_absolute() else (OUT / p)


def prompt_path_for(item: dict[str, Any]) -> Path | None:
    return _abs(str(item.get("prompt") or ""))


def pkg_path_for(item: dict[str, Any]) -> Path | None:
    raw = str(item.get("prompt_pkg") or "").strip()
    if raw:
        return _abs(raw)
    prompt = prompt_path_for(item)
    return prompt.parent if prompt is not None else None


def product_status(item: dict[str, Any]) -> dict[str, Any]:
    code = str(item.get("code") or "").strip()
    prompt = prompt_path_for(item)
    pkg = pkg_path_for(item)
    pkg_ok = bool(pkg and pkg.is_dir())
    prompt_ok = bool(prompt and prompt.is_file())
    online = pkg_ok and prompt_ok
    if online:
        reason = ""
    elif not pkg:
        reason = "未登記 prompt_pkg／prompt"
    elif not pkg_ok:
        reason = "缺文件包"
    elif not prompt:
        reason = "未登記 prompt"
    else:
        reason = "缺門牌"
    uid = str(item.get("uid") or "").strip()
    return {
        "code": code,
        "uid": uid,
        "prompt_pkg": _rel(pkg) if pkg else None,
        "prompt": _rel(prompt) if prompt else None,
        "online": online,
        "status": "在線" if online else "軟下線",
        "reason": reason,
        "item": item,
    }


def list_statuses() -> list[dict[str, Any]]:
    return [product_status(it) for it in _load_items() if str(it.get("code") or "").strip()]


# 舊口令／cron 仍叫「快訊」；產品 code 已改匯報（uid=week）
_CODE_ALIASES: dict[str, str] = {
    "快訊": "匯報",
    "flash": "week",
}


def _normalize_product_code(code: str) -> str:
    code = (code or "").strip()
    if not code:
        return ""
    if code in _CODE_ALIASES:
        return _CODE_ALIASES[code]
    low = code.lower()
    if low in ("flash", "week"):
        for s in list_statuses():
            uid = str(s.get("uid") or (s.get("item") or {}).get("uid") or "").strip()
            if uid == low:
                return str(s.get("code") or code)
    return code


def status_by_code() -> dict[str, dict[str, Any]]:
    return {s["code"]: s for s in list_statuses() if s["code"]}


def _status_lookup(code: str) -> dict[str, Any] | None:
    raw = (code or "").strip()
    if not raw:
        return None
    canon = _normalize_product_code(raw)
    by_code = status_by_code()
    if canon in by_code:
        return by_code[canon]
    low = raw.lower()
    if low in ("flash", "week"):
        for s in list_statuses():
            uid = str(s.get("uid") or (s.get("item") or {}).get("uid") or "").strip()
            if uid == low:
                return s
    return None


def is_online(code: str) -> bool:
    code = (code or "").strip()
    if not code:
        return False
    st = _status_lookup(code)
    return bool(st and st["online"])


def online_codes() -> set[str]:
    return {s["code"] for s in list_statuses() if s["online"]}


def uid_for_code(code: str) -> str | None:
    code = (code or "").strip()
    if not code:
        return None
    st = _status_lookup(code)
    if not st:
        return None
    item = st.get("item") or {}
    return str(item.get("uid") or "").strip() or None


def online_uids() -> set[str]:
    out: set[str] = set()
    for s in list_statuses():
        if not s.get("online"):
            continue
        item = s.get("item") or {}
        uid = str(item.get("uid") or "").strip()
        if uid:
            out.add(uid)
    return out


def is_online_uid(uid: str) -> bool:
    uid = (uid or "").strip()
    return uid in online_uids()


def require_online(code: str, *, soft: bool = False, log=print) -> bool:
    """在線→True。缺檔：soft＝印訊後 False（caller 應 exit 0）；否則 SystemExit(2)。"""
    raw = (code or "").strip()
    st = _status_lookup(raw)
    if st and st["online"]:
        return True
    code = _normalize_product_code(raw) or raw
    pkg = (st or {}).get("prompt_pkg") or "ops/template/<PRODUCT>"
    prompt = (st or {}).get("prompt") or "PROMPT.*"
    reason = (st or {}).get("reason") or "缺文件包／門牌"
    msg = f"產品軟下線｜{code or '？'}｜{reason}｜包 `{pkg}`｜門牌 `{prompt}`｜移回文件包才准跑"
    if soft:
        log(msg)
        return False
    print(msg, file=sys.stderr, flush=True)
    raise SystemExit(2)


def render_table(rows: list[dict[str, Any]] | None = None) -> str:
    rows = rows if rows is not None else list_statuses()
    lines = [
        "產品文件包（正本＝product_codes.prompt_pkg＋prompt｜齊＝在線｜移出＝軟下線）",
        "",
        "| 代號 | 狀態 | 文件包 | 門牌 |",
        "|---|---|---|---|",
    ]
    for s in rows:
        note = s.get("reason") or ""
        status = s["status"] + (f"（{note}）" if note else "")
        lines.append(
            f"| **{s['code']}** | {status} | `{s.get('prompt_pkg') or '—'}` | `{s.get('prompt') or '—'}` |"
        )
    lines.append("")
    lines.append(
        "工人＝`ops/system/product_prompt_gate.py`；新線＝複製 `ops/template/_TEMPLATE/`（或任一線）改名＋掛 DB。"
    )
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="產品文件包／門牌發現閘")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--check", metavar="CODE", help="檢查單一產品代號是否在線")
    ap.add_argument(
        "--soft",
        action="store_true",
        help="搭配 --check：缺檔 exit 0（cron 軟停）",
    )
    args = ap.parse_args()
    if args.check:
        key = (args.check or "").strip()
        for s in list_statuses():
            if not s.get("online"):
                continue
            uid = str(s.get("uid") or (s.get("item") or {}).get("uid") or "").strip()
            if key in (s.get("code"), uid):
                return 0
        ok = require_online(key, soft=args.soft)
        return 0 if ok else (0 if args.soft else 2)
    rows = list_statuses()
    if args.json:
        out = [{k: v for k, v in s.items() if k != "item"} for s in rows]
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    print(render_table(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
