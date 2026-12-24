#!/usr/bin/env python3
"""遷移包：整理系統／插件 prompt、口令菜單、文件列表、依賴、goods 索引。

用法（在 OUT 根）：
  python3 ops/system/migration_pack_build.py           # 全量重建 migration_pack/
  python3 ops/system/migration_pack_build.py --test    # 僅跑煙霧測試（不改檔）

正本輸出：migration_pack/（相對 OUT）
"""
from __future__ import annotations

import argparse
import html
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from _paths import OPS, OUT, SYSTEM  # noqa: E402
from _paths import setup

setup()

PACK = OUT / "migration_pack"
DOCS = OUT / "docs"
RULES = OUT / "rules"
RUNS = OUT / "runs"

SKIP_COPY_SUFFIX = {".pyc", ".mp4", ".mp3", ".wav", ".jpg", ".jpeg", ".png", ".gif", ".zip"}
SKIP_COPY_NAMES = {"__pycache__", "secrets", ".git"}


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read_text(path: Path, max_bytes: int = 400_000) -> str:
    if not path.is_file():
        return f"（缺檔：{path.relative_to(OUT)}）\n"
    data = path.read_bytes()
    if len(data) > max_bytes:
        head = data[: max_bytes // 2].decode("utf-8", errors="replace")
        tail = data[-max_bytes // 4 :].decode("utf-8", errors="replace")
        return head + "\n\n…【中間省略】…\n\n" + tail
    return data.decode("utf-8", errors="replace")


def build_master_system(dest: Path) -> None:
    """全局性、與單一產品無關的系統說明 + 踩坑規矩。"""
    parts: list[str] = [
        "# master_prompt_for_system（worldlens 遷移包）\n",
        f"generated_at: {_utc()}\n",
        "用途：貼給任意 AI／人，只描述 **OPS 系統層**（非flash／week內容線）。\n",
        "執行：所有口令優先用 **本機 CLI**（見 migration_pack/menu/COMMAND_MENU.md）。\n",
        "---\n\n",
        "## 鐵律（摘要）\n",
        _read_text(DOCS / "PRODUCT_SHEET.md", 120_000),
        "\n\n---\n\n## 規則索引\n",
        _read_text(DOCS / "RULES_CANON.md", 80_000),
        "\n\n---\n\n## 目錄／數據\n",
        _read_text(DOCS / "DATA_LAYOUT.md", 40_000),
        "\n\n---\n\n## 主從／換機\n",
        _read_text(DOCS / "HOST_AND_GLOBAL.md", 80_000),
        "\n\n---\n\n## Token／路徑圈\n",
        _read_text(RULES / "TOKEN_AND_ACCESS.md", 20_000),
        _read_text(RULES / "PROJECT_ROUTING.md", 15_000),
        "\n\n---\n\n## 踩坑／血淚（必遵）\n",
        _read_text(DOCS / "PITFALLS.md", 40_000),
        "\n\n---\n\n## 遷移後 CLI 入口\n",
        "- 重建本包：`python3 ops/system/migration_pack_build.py`\n",
        "- 口令菜單：`python3 ops/system/command_menu_print.py --html --open`\n",
        "- 系統拓撲＋費用卡：`python3 ops/system/system_list_print.py`\n",
        "- 同步線上：`python3 ops/system/catalog_steward.py`（**禁 AI 掃碟**）\n",
    ]
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("".join(parts), encoding="utf-8")


def build_master_plugin(dest: Path) -> None:
    """插件式產品線契約 + 各產品門牌摘要。"""
    flash_prompt = OPS / "template" / "FLASH" / "PROMPT.md"
    if not flash_prompt.is_file():
        flash_prompt = OPS / "template" / "FLASH" / "PROMPT.txt"
    week_prompt = OPS / "template" / "WEEK" / "PROMPT.txt"
    portable = OPS / "template" / "PORTABLE" / "PROMPT.md"
    parts = [
        "# master_prompt_for_plugin_template（worldlens 遷移包）\n",
        f"generated_at: {_utc()}\n",
        "用途：新增或維護 **產品線插件**（`ops/template/<PRODUCT>/`）時貼給 AI。\n",
        "系統層規則見 `migration_pack/system/master_prompt_for_system.md`。\n",
        "---\n\n",
        "## 插件契約（摘自產品單）\n",
        "每條產品線＝**門牌 + 工人 + DB** 全在 `ops/template/<PRODUCT>/`。\n",
        "禁跨線 queue；禁裸口令；正本 DB 在包內 `*_CATALOG.json`。\n",
        "軟下線：移走包或門牌 → `product_prompt_gate` 拒跑。\n\n",
        "### FLASH 插件門牌摘要\n",
        _read_text(flash_prompt, 100_000),
        "\n\n### 匯報（WEEK）門牌\n",
        _read_text(week_prompt, 100_000) if week_prompt.is_file() else "（缺 WEEK/PROMPT.txt）\n",
        "\n\n### 外攜短卡（PORTABLE）\n",
        _read_text(portable, 30_000) if portable.is_file() else "（缺 PORTABLE/PROMPT.md）\n",
        "\n\n---\n\n## 插件目錄對應代碼\n",
        "鏡像：`migration_pack/plugin_template/code/<PRODUCT>/`（本包同步 py/sh/json/txt/md）。\n",
    ]
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("".join(parts), encoding="utf-8")


def _copy_tree_filtered(src: Path, dest: Path) -> list[str]:
    """複製目錄（跳過媒體／cache／secrets），回傳相對路徑列表。"""
    written: list[str] = []
    if not src.is_dir():
        return written
    for path in sorted(src.rglob("*")):
        rel = path.relative_to(src)
        if any(p in SKIP_COPY_NAMES for p in rel.parts):
            continue
        if path.is_dir():
            continue
        if path.suffix.lower() in SKIP_COPY_SUFFIX:
            continue
        if path.stat().st_size > 2_000_000:
            continue
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, out)
        written.append(str(rel))
    return written


def copy_system_code(dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for py in sorted(SYSTEM.glob("*.py")):
        shutil.copy2(py, dest / py.name)
    # 產品路徑工人（系統依賴）
    prp = OPS / "product_run_paths.py"
    if prp.is_file():
        shutil.copy2(prp, dest / "product_run_paths.py")
    (dest / "README.md").write_text(
        "# 系統工人鏡像\n\n"
        "正本仍在 `ops/system/`。本目錄供遷移／離線 AI 閱閱讀；執行請用 OUT 內正本路徑。\n",
        encoding="utf-8",
    )


def copy_plugin_code(dest: Path) -> dict[str, list[str]]:
    manifest: dict[str, list[str]] = {}
    for product in ("FLASH", "WEEK", "PORTABLE"):
        src = OPS / "template" / product
        if not src.is_dir():
            continue
        sub = dest / product
        manifest[product] = _copy_tree_filtered(src, sub)
    (dest / "README.md").write_text(
        "# 產品插件工人鏡像\n\n"
        "執行仍用 `ops/template/<PRODUCT>/` 正本。\n",
        encoding="utf-8",
    )
    return manifest


def load_ops_catalog() -> dict[str, Any]:
    p = RUNS / "OPS_CATALOG.json"
    return json.loads(p.read_text(encoding="utf-8"))


def build_command_menu(menu_dir: Path) -> None:
    """從 OPS_CATALOG 生成帶 local_cli 的菜單 md/html。"""
    from command_local_cli import ensure_all_local_cli, resolve_local_cli  # noqa: E402

    cat = load_ops_catalog()
    cmds = cat.get("commands") or {}
    ensure_all_local_cli(cmds)

    sections = (
        ("mbp", "① MBP｜影片寫作"),
        ("week", "①b 匯報"),
        ("mbp_auto", "② 自動"),
        ("mini", "③ Mini"),
        ("ops", "④ 系統／管理"),
    )

    lines_md: list[str] = [
        "# 口令表（遷移包）\n",
        f"updated: {_utc()}\n\n",
        "| 回 | 口令 | 做什麼 | 費用 | 本機 CLI |\n",
        "|----|------|--------|------|----------|\n",
    ]
    rows_html: list[str] = []

    for key, title in sections:
        lines_md.append(f"\n## {title}\n\n")
        for item in cmds.get(key) or []:
            if not isinstance(item, dict):
                continue
            pick = str(item.get("pick") or "")
            cmd = str(item.get("cmd") or "")
            do = str(item.get("do") or "").replace("\n", " ")
            cost = str(item.get("cost") or "")
            cli = resolve_local_cli(cmd, item).replace("\n", "<br>")
            cli_md = resolve_local_cli(cmd, item).replace("\n", " ")
            lines_md.append(
                f"| {pick} | {cmd} | {do} | {cost} | `{cli_md}` |\n"
            )
            rows_html.append(
                "<tr>"
                f"<td>{html.escape(pick)}</td>"
                f"<td><strong>{html.escape(cmd)}</strong></td>"
                f"<td>{html.escape(do)}</td>"
                f"<td>{html.escape(cost)}</td>"
                f"<td><pre class='cli'>{html.escape(cli.replace('<br>', chr(10)))}</pre></td>"
                "</tr>"
            )

    menu_dir.mkdir(parents=True, exist_ok=True)
    (menu_dir / "COMMAND_MENU.md").write_text("".join(lines_md), encoding="utf-8")

    page = f"""<!DOCTYPE html>
<html lang="zh-Hant"><head>
<meta charset="utf-8"/>
<title>口令表｜migration_pack</title>
<style>
body{{font-family:system-ui,sans-serif;margin:1rem 2rem;}}
table{{border-collapse:collapse;width:100%;font-size:14px;}}
th,td{{border:1px solid #ccc;padding:6px 8px;vertical-align:top;}}
th{{background:#f4f4f4;}}
pre.cli{{white-space:pre-wrap;margin:0;font-size:12px;}}
</style></head><body>
<h1>口令表（遷移包）</h1>
<p>updated: {_utc()}｜執行前 <code>cd</code> 到 OUT 根（<code>pwd -L</code>）</p>
<table>
<thead><tr><th>回</th><th>口令</th><th>做什麼</th><th>費用</th><th>本機 CLI</th></tr></thead>
<tbody>
{"".join(rows_html)}
</tbody></table>
</body></html>"""
    (menu_dir / "COMMAND_MENU.html").write_text(page, encoding="utf-8")


def iter_pack_files() -> list[tuple[str, str, int]]:
    """(相對路徑, 一句說明, bytes)"""
    items: list[tuple[str, str, int]] = []
    hints = {
        "system/master_prompt_for_system.md": "系統層 master prompt",
        "plugin_template/master_prompt_for_plugin_template.md": "產品插件 master prompt",
        "menu/COMMAND_MENU.md": "口令 + CLI",
        "consolidated/": "給免費 AI 的關鍵文件夾",
        "EXTERNAL_DEPS.md": "MCP／API／訂閱",
        "goods/MEDIA_INDEX.json": "上線／下架索引",
    }
    if not PACK.is_dir():
        return items
    for p in sorted(PACK.rglob("*")):
        if p.is_dir():
            continue
        rel = str(p.relative_to(PACK))
        size = p.stat().st_size
        desc = hints.get(rel, hints.get(rel.split("/")[0] + "/", "遷移包檔案"))
        items.append((rel, desc, size))
    return items


def build_filelist(filelist_dir: Path) -> None:
    items = iter_pack_files()
    lines = [
        "# migration_pack 文件列表\n",
        f"updated: {_utc()}\n\n",
        "| 路徑 | 說明 | 大小 |\n",
        "|------|------|------|\n",
    ]
    rows = []
    for rel, desc, size in items:
        lines.append(f"| `{rel}` | {desc} | {size} |\n")
        rows.append(
            f"<tr><td><code>{html.escape(rel)}</code></td>"
            f"<td>{html.escape(desc)}</td><td>{size}</td></tr>"
        )
    filelist_dir.mkdir(parents=True, exist_ok=True)
    (filelist_dir / "FILELIST.md").write_text("".join(lines), encoding="utf-8")
    html_page = f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"/>
<title>FILELIST｜migration_pack</title>
<style>table{{border-collapse:collapse;width:100%;}} th,td{{border:1px solid #ccc;padding:6px;}}</style>
</head><body><h1>migration_pack 文件列表</h1>
<table><thead><tr><th>路徑</th><th>說明</th><th>大小</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></body></html>"""
    (filelist_dir / "FILELIST.html").write_text(html_page, encoding="utf-8")


def build_external_deps(dest: Path) -> None:
    cat = load_ops_catalog()
    rc = (cat.get("commands") or {}).get("rate_card") or {}
    req = (OUT / "requirements.txt").read_text(encoding="utf-8") if (OUT / "requirements.txt").is_file() else ""

    mcp_block = """
## MCP（Cursor 內建／可選｜非本機 CLI 必要）

| 命名空間 | 用途 |
|----------|------|
| user-OpenArt | 人像生成（可改本機 API／手動上傳） |
| cursor-ide-browser | 瀏覽器自動化（門牌／授權除錯） |
| user-adspower / user-1688 / user-tiktok | 與本產線無預設耦合 |
| cursor-origin | Git on Cursor（本 OUT **禁 git** 除非點名） |

**遷移原則：** 產線工人＝`python3`／`bash`；MCP 僅輔助，不可替代 `queue_worker`／`catalog_steward`。
"""

    body = [
        "# 外部依賴（migration_pack）\n",
        f"updated: {_utc()}\n\n",
        "## Python（requirements.txt）\n\n```\n",
        req.strip(),
        "\n```\n\n",
        "## 費用卡（摘自 OPS_CATALOG.commands.rate_card）\n\n```json\n",
        json.dumps(rc, ensure_ascii=False, indent=2),
        "\n```\n",
        mcp_block,
        "\n## 本機二進位\n\n- `ffmpeg`（豎片／包裝）\n- `python3` 3.11+\n",
        "## 憑證（不入包）\n\n",
        "- `ops/secrets/client_secret.json`、`token.json`（YouTube）\n",
        "- `ops/secrets/cursor_api_key*`（無頭選題／寫稿 SDK）\n",
        "- SMTP／Telegram 設定見 `HOST_AND_GLOBAL.md`\n",
    ]
    dest.write_text("".join(body), encoding="utf-8")


def goods_media_index(dest: Path) -> None:
    """索引上線（有 video_id）與僅本地；下架在 trash/。"""
    index: dict[str, Any] = {
        "updated_at": _utc(),
        "online": {"flash": [], "week": []},
        "offline_local": {"flash": [], "week": []},
        "trash": {"flash": [], "week": []},
        "note": "媒體檔不複製；路徑相對 OUT。online＝deliver/yt_upload_result.txt 含 video_id",
    }

    def slug_online(run_dir: Path) -> bool:
        f = run_dir / "deliver" / "yt_upload_result.txt"
        if not f.is_file():
            return False
        t = f.read_text(encoding="utf-8", errors="replace")
        return "video_id" in t.lower() or len(t.strip()) > 8

    for product, sub in (("flash", "flash"), ("week", "week")):
        goods_root = OUT / "goods" / sub
        if goods_root.is_dir():
            for d in sorted(goods_root.iterdir()):
                if not d.is_dir() or d.name.startswith("."):
                    continue
                bucket = "online" if slug_online(d) else "offline_local"
                index[bucket][product].append(d.name)
        trash_root = OUT / "trash" / sub
        if trash_root.is_dir():
            for d in sorted(trash_root.iterdir()):
                if d.is_dir():
                    index["trash"][product].append(d.name)

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")

    readme = PACK / "goods" / "README.md"
    readme.parent.mkdir(parents=True, exist_ok=True)
    readme.write_text(
        "# goods/ 媒體分類（遷移包索引）\n\n"
        "本包 **不複製** mp4/mp3；只提供 `MEDIA_INDEX.json`。\n\n"
        "| OUT 路徑 | 狀態 |\n"
        "|----------|------|\n"
        "| `goods/week|week/<slug>/` | 在製或已上架（見 index online） |\n"
        "| 無 `video_id` 結果檔 | `offline_local` |\n"
        "| `trash/week|week/` | 下架歸檔 |\n",
        encoding="utf-8",
    )


def build_consolidated(dest: Path) -> None:
    """單夾給免費 AI：關鍵正本（無 secrets、無大媒體）。"""
    dest.mkdir(parents=True, exist_ok=True)
    copies = [
        (OUT / "00_START_HERE.md", "00_START_HERE.md"),
        (OUT / "IMPORT.md", "IMPORT.md"),
        (RUNS / "HANDOFF.md", "HANDOFF.md"),
        (DOCS / "RULES_CANON.md", "RULES_CANON.md"),
        (DOCS / "PITFALLS.md", "PITFALLS.md"),
        (DOCS / "DATA_LAYOUT.md", "DATA_LAYOUT.md"),
        (OUT / "requirements.txt", "requirements.txt"),
        (RUNS / "OPS_CATALOG.json", "OPS_CATALOG.json"),
        (PACK / "system" / "master_prompt_for_system.md", "master_prompt_for_system.md"),
        (
            PACK / "plugin_template" / "master_prompt_for_plugin_template.md",
            "master_prompt_for_plugin_template.md",
        ),
        (PACK / "menu" / "COMMAND_MENU.md", "COMMAND_MENU.md"),
        (PACK / "EXTERNAL_DEPS.md", "EXTERNAL_DEPS.md"),
    ]
    for src, name in copies:
        if src.is_file():
            shutil.copy2(src, dest / name)
    (dest / "README.md").write_text(
        "# consolidated（給其他免費 AI）\n\n"
        "優先讀：`master_prompt_for_system.md` → `master_prompt_for_plugin_template.md` → `COMMAND_MENU.md`。\n"
        "勿貼 `ops/secrets/`。\n",
        encoding="utf-8",
    )


def build_function_layout() -> None:
    """按功能劃分的 OUT 地圖（精簡）。"""
    text = """# 功能子目錄（OUT 正本｜migration_pack 摘要）

| 功能 | 路徑 |
|------|------|
| 規則／產品單 | `docs/` |
| 系統工人 | `ops/system/` |
| 產品插件 | `ops/template/WEEK|WEEK|PORTABLE/` |
| 項目 DB／口令庫 | `runs/`（`OPS_CATALOG.json` 等） |
| 在線／在製成片 | `goods/week|week/<slug>/` |
| 下架歸檔 | `trash/week|week/` |
| 人眼報表 | `reports/`、`PROJECT_RESOURCES.md` |
| 憑證（不入遷移包） | `ops/secrets/` |
| 遷移包輸出 | `migration_pack/` |
| 給外平台 AI 單夾 | `migration_pack/consolidated/` |

媒體分類索引：`migration_pack/goods/MEDIA_INDEX.json`（不複製 mp4）。
"""
    (PACK / "FUNCTION_LAYOUT.md").write_text(text, encoding="utf-8")


def build_readme() -> None:
    PACK.mkdir(parents=True, exist_ok=True)
    (PACK / "README.md").write_text(
        f"# migration_pack（worldlens）\n\n"
        f"built: {_utc()}\n\n"
        "## 結構\n\n"
        "| 目錄 | 內容 |\n"
        "|------|------|\n"
        "| `system/` | master_prompt_for_system + 工人鏡像 |\n"
        "| `plugin_template/` | master_prompt_for_plugin_template + 產品工人鏡像 |\n"
        "| `menu/` | 口令 md/html（含 CLI） |\n"
        "| `filelist/` | 本包檔案列表 |\n"
        "| `consolidated/` | 單夾給免費 AI |\n"
        "| `goods/` | 上線／下架索引（無媒體） |\n"
        "| `tests/` | 煙霧測試紀錄 |\n\n"
        "## 重建\n\n"
        "```bash\n"
        "cd \"$(pwd -L)\"   # OUT 根\n"
        "python3 ops/system/migration_pack_build.py\n"
        "```\n",
        encoding="utf-8",
    )


def run_smoke_tests(test_dir: Path) -> tuple[bool, str]:
    test_dir.mkdir(parents=True, exist_ok=True)
    log_lines: list[str] = [f"# smoke tests @ {_utc()}\n"]
    ok = True

    def run_one(label: str, argv: list[str]) -> None:
        nonlocal ok
        try:
            r = subprocess.run(
                argv,
                cwd=str(OUT),
                capture_output=True,
                text=True,
                timeout=120,
            )
            log_lines.append(f"## {label}\n")
            log_lines.append(f"cmd: {' '.join(argv)}\n")
            log_lines.append(f"exit: {r.returncode}\n")
            if r.stdout:
                log_lines.append("stdout:\n" + r.stdout[:4000] + "\n")
            if r.stderr:
                log_lines.append("stderr:\n" + r.stderr[:2000] + "\n")
            if r.returncode != 0:
                ok = False
        except Exception as e:
            log_lines.append(f"## {label} FAILED: {e}\n")
            ok = False

    run_one("system_list_print --check", [sys.executable, str(SYSTEM / "system_list_print.py"), "--check"])
    run_one(
        "import flash_manifest",
        [
            sys.executable,
            "-c",
            "import importlib.util, sys; "
            "sys.path.insert(0, 'ops/system'); "
            "from _paths import setup; setup(); "
            "spec=importlib.util.spec_from_file_location('fm', 'ops/template/WEEK/flash_manifest.py'); "
            "m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); "
            "print('flash_manifest OK')",
        ],
    )
    run_one(
        "command_menu --json head",
        [sys.executable, str(SYSTEM / "command_menu_print.py"), "--json"],
    )
    run_one(
        "catalog_steward --help",
        [sys.executable, str(SYSTEM / "catalog_steward.py"), "--help"],
    )

    out = test_dir / "smoke_test.log"
    out.write_text("".join(log_lines), encoding="utf-8")
    return ok, str(out.relative_to(OUT))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="只跑測試")
    args = ap.parse_args()

    if args.test:
        ok, path = run_smoke_tests(PACK / "tests")
        print("OK" if ok else "FAIL", path)
        return 0 if ok else 1

    # 清空再建
    if PACK.is_dir():
        for child in PACK.iterdir():
            if child.name == ".gitkeep":
                continue
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()

    build_readme()
    build_function_layout()
    build_master_system(PACK / "system" / "master_prompt_for_system.md")
    build_master_plugin(PACK / "plugin_template" / "master_prompt_for_plugin_template.md")
    copy_system_code(PACK / "system" / "code")
    manifest = copy_plugin_code(PACK / "plugin_template" / "code")
    (PACK / "plugin_template" / "code_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    build_command_menu(PACK / "menu")
    build_external_deps(PACK / "EXTERNAL_DEPS.md")
    goods_media_index(PACK / "goods" / "MEDIA_INDEX.json")
    build_consolidated(PACK / "consolidated")
    build_filelist(PACK / "filelist")

    ok, test_path = run_smoke_tests(PACK / "tests")
    print(f"migration_pack built under {PACK.relative_to(OUT)}")
    print(f"smoke: {'PASS' if ok else 'FAIL'} → {test_path}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())