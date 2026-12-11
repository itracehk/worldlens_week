#!/usr/bin/env python3
"""從 OPS_CATALOG.commands 出點選卡（正本＝項目管理庫｜禁 AI 重排｜禁 Canvas）。

用法：
  python3 ops/system/command_menu_print.py --html --open  # 菜單口令：刷新＋Opera 開碟上 OPS_CONSOLE
  python3 ops/system/command_menu_print.py --html --open --http --lan  # 選配 8765 區
  python3 ops/system/command_menu_print.py                # 選配：stdout 純文字表（明示「文字菜單」）
  python3 ops/system/command_menu_print.py --html         # 只寫 ops/COMMAND_MENU.html（不開）
  python3 ops/system/command_menu_print.py --json
  python3 ops/system/command_menu_print.py --write-md
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from _paths import SYSTEM, OPS, OUT  # noqa: E402
from _paths import setup; setup()
from command_local_cli import (  # noqa: E402
    ensure_all_local_cli,
    resolve_local_cli,
)
from product_run_paths import rewrite_legacy_run_uris  # noqa: E402
from reports_http_nav import nav_bar, nav_bar_css  # noqa: E402
from video_ui_labels import (  # noqa: E402
    O25_PAGE_TITLE,
    cmd_ui_label,
    do_ui_card,
    ensure_all_flash_ui_aliases,
    flash_menu_group_title,
)
HANDOFF = OUT / "runs" / "HANDOFF.md"
MENU_MD = OPS / "COMMAND_MENU.md"  # 仍寫 ops/ 根給人眼
MENU_HTML = OPS / "COMMAND_MENU.html"

SECTIONS = (
    ("mbp", "① MBP"),
    ("mbp_auto", "② 自動"),
    ("mini", "③ Mini"),
    ("ops", "④ ops"),
    ("admin", "⑤ admin"),
)

# 點選卡分區正本（亦可寫入 OPS_CATALOG.commands.menu_layout）
# 順序硬：管理 → 影片列表 O25（K→M）→ 組合定時 → 匯報｜口令正本＝影片*
# 外開瀏覽器＝Opera（menu_browser；菜單口令 --html --open）
DEFAULT_MENU_BROWSER = "Opera"
# 菜單「回」欄編號正本：至少 3 字元（例 O01、K01、M01）
PICK_MIN_LEN = 3

DEFAULT_MENU_LAYOUT: list[dict[str, Any]] = [
    {
        "id": "mgmt_hot",
        "title": "重要｜管理",
        "picks": [
            "O11",
            "O12",
            "O06",
            "O25",
            "O14",
            "O22",
            "O24",
        ],
    },
    {
        "id": "mgmt_notify",
        "title": "通知｜角色／帳",
        "picks": [
            "O07",
            "O08",
            "O09",
            "O10",
            "O19",
            "O20",
            "O18",
            "O02",
            "O01",
            "O00",
        ],
    },
]

# FLASH 插件工序｜嵌 O25 影片列表頁底（非 COMMAND_MENU）
VIDEO_PLUGIN_MENU_LAYOUT: list[dict[str, Any]] = [
    {
        "id": "xl_survival",
        "title": "影片｜純手工（無 DB｜goods 正本）",
        "picks": ["H00", "K00", "M01", "M10", "M02"],
    },
    {
        "id": "xl_pipeline",
        "title": "影片｜產品口令（①選題→⑧發佈）",
        "picks": [
            "K01",
            "K02",
            "K03",
            "L11",
            "L13",
            "L35",
            "K04",
            "K05",
            "K06",
            "M00",
            "M01",
            "M10",
            "K07",
            "M02",
            "M03",
            "M08",
            "M09",
        ],
    },
    {
        "id": "xl_batch",
        "title": "影片｜組合（手動｜非 cron）",
        "picks": ["W01"],
    },
    {
        "id": "xl_g01",
        "title": "文稿旁路｜G01（GitHub｜非閘門）",
        "picks": ["G01a", "G01b"],
    },
    {
        "id": "xl_g02",
        "title": "工作區版控｜G02（GitHub｜≠文稿）",
        "picks": ["G02a", "G02b"],
    },
    {
        "id": "flash_cron",
        "title": "影片｜靜默 Cron（分頻｜僅此四鍵）",
        "picks": ["A04", "A02", "B01", "A03", "B02"],
    },
]


def menu_layout(cmds: dict[str, Any]) -> list[dict[str, Any]]:
    layout = cmds.get("menu_layout")
    if isinstance(layout, list) and layout:
        return [x for x in layout if isinstance(x, dict) and x.get("picks")]
    return DEFAULT_MENU_LAYOUT


def flash_menu_layout(cmds: dict[str, Any]) -> list[dict[str, Any]]:
    layout = cmds.get("flash_menu_layout")
    if isinstance(layout, list) and layout:
        return [x for x in layout if isinstance(x, dict) and x.get("picks")]
    return VIDEO_PLUGIN_MENU_LAYOUT


def flash_menu_pick_set(cmds: dict[str, Any]) -> set[str]:
    """O25 頁底已掛載的 pick（全局菜單禁再列／禁進「其他」）。"""
    out: set[str] = set()
    for block in flash_menu_layout(cmds):
        for pick in block.get("picks") or []:
            p = str(pick).strip()
            if p:
                out.add(p)
    return out


def iter_flash_menu_groups(cmds: dict[str, Any]) -> list[tuple[str, list[dict[str, str]]]]:
    """FLASH 插件工序分區（O25 頁底｜系統顯示影片）。"""
    by_pick = rows_by_pick(cmds)
    groups: list[tuple[str, list[dict[str, str]]]] = []
    for block in flash_menu_layout(cmds):
        title = flash_menu_group_title(
            str(block.get("title") or block.get("id") or "").strip() or "—"
        )
        rows: list[dict[str, str]] = []
        for pick in block.get("picks") or []:
            p = str(pick).strip()
            row = by_pick.get(p)
            if row:
                rows.append(row)
        if rows:
            groups.append((title, rows))
    return groups


def load_commands() -> dict[str, Any]:
    from ops_manifest import get_commands  # noqa: WPS433

    cmds = get_commands()
    if not isinstance(cmds, dict) or not cmds:
        raise SystemExit("OPS_CATALOG.commands missing｜先 python3 ops/ops_manifest.py --migrate")
    return cmds


def handoff_next() -> str:
    if not HANDOFF.is_file():
        return "（無 HANDOFF）"
    text = HANDOFF.read_text(encoding="utf-8")
    m = re.search(r"##\s*下一動[^\n]*\n+(.*?)(?:\n##|\Z)", text, re.S)
    if not m:
        return "見 runs/HANDOFF.md"
    block = m.group(1).strip()
    # 第一句／第一行非空
    for line in block.splitlines():
        line = line.strip().lstrip("*").strip()
        if line:
            line = re.sub(r"\*+", "", line)
            line = re.sub(r"\s+", " ", line).strip()
            line = rewrite_legacy_run_uris(line)
            return line[:160]
    return "見 runs/HANDOFF.md"


def _online_product_codes() -> set[str] | None:
    """門牌在線代號；閘壞＝None（不過濾，避免菜單整空）。"""
    try:
        from product_prompt_gate import online_codes  # noqa: WPS433

        return online_codes()
    except Exception:  # noqa: BLE001
        return None


def _online_product_uids() -> set[str] | None:
    try:
        from product_prompt_gate import online_uids  # noqa: WPS433

        return online_uids()
    except Exception:  # noqa: BLE001
        return None


def iter_picker_rows(cmds: dict[str, Any]) -> list[dict[str, str]]:
    """展開 pick 列（含開全自動 presets）。缺產品門牌＝該線口令不掛（軟下線）。"""
    online = _online_product_codes()
    online_uid = _online_product_uids()
    rows: list[dict[str, str]] = []
    sections = list(SECTIONS) + [("week", "匯報")]
    for sec_key, _label in sections:
        for item in cmds.get(sec_key) or []:
            if not isinstance(item, dict):
                continue
            if item.get("retired"):
                continue
            product_uid = str(item.get("product_uid") or "").strip()
            product_code = str(item.get("product_code") or "").strip()
            if online_uid is not None and product_uid:
                if product_uid not in online_uid:
                    continue
            elif online is not None and product_code and product_code not in online:
                continue  # 軟下線：不掛該產品口令
            presets = item.get("pick_presets")
            if isinstance(presets, list) and presets:
                for p in presets:
                    if not isinstance(p, dict):
                        continue
                    pick = str(p.get("pick") or "").strip()
                    cmd = str(p.get("cmd") or item.get("cmd") or "").strip()
                    do = str(p.get("do") or item.get("do") or "").strip()
                    if pick and cmd:
                        cli = resolve_local_cli(cmd, None)
                        rows.append(
                            {
                                "section": sec_key,
                                "pick": pick,
                                "cmd": cmd,
                                "do": do,
                                "local_cli": cli,
                            }
                        )
                continue
            pick = str(item.get("pick") or "").strip()
            cmd = str(item.get("cmd") or "").strip()
            do = str(item.get("do_card") or item.get("do") or "").strip()
            if pick and cmd:
                cli = resolve_local_cli(cmd, item)
                rows.append(
                    {
                        "section": sec_key,
                        "pick": pick,
                        "cmd": cmd,
                        "do": do,
                        "local_cli": cli,
                    }
                )
    return rows


def rows_by_pick(cmds: dict[str, Any]) -> dict[str, dict[str, str]]:
    return {r["pick"]: r for r in iter_picker_rows(cmds)}


def iter_menu_groups(cmds: dict[str, Any]) -> list[tuple[str, list[dict[str, str]]]]:
    """依 menu_layout 分組；未列 pick 附在末組「其他」（不含 flash_menu_layout）。"""
    by_pick = rows_by_pick(cmds)
    used: set[str] = set()
    used |= flash_menu_pick_set(cmds)
    groups: list[tuple[str, list[dict[str, str]]]] = []
    for block in menu_layout(cmds):
        title = str(block.get("title") or block.get("id") or "").strip() or "—"
        rows: list[dict[str, str]] = []
        for pick in block.get("picks") or []:
            p = str(pick).strip()
            row = by_pick.get(p)
            if not row:
                continue
            rows.append(row)
            used.add(p)
        if rows:
            groups.append((title, rows))
    leftover = [r for p, r in by_pick.items() if p not in used]
    if leftover:
        # stable-ish: pick string sort
        leftover.sort(key=lambda r: r["pick"])
        groups.append(("其他", leftover))
    return groups


def _scrub_menu_do(text: str) -> str:
    """菜單「做什麼」禁裸露 runs/<slug>（成品樹＝goods/*）。"""
    if not text:
        return text
    t = text.replace("runs/<slug>", "goods/week/<slug>")
    t = t.replace("runs/<slug>/", "goods/week/<slug>/")
    t = rewrite_legacy_run_uris(t)
    return t


def _card_cli(text: str, *, limit: int = 120) -> str:
    cli = (text or "").replace("|", "／").strip()
    if len(cli) <= limit:
        return cli
    return cli[: limit - 1].rstrip() + "…"


def _card_do(text: str) -> str:
    do = text.replace("|", "／")
    do = re.sub(r"\*+", "", do)
    if len(do) <= 36:
        return do
    cut = do[:36]
    for sep in ("→", "；", "／", "、", "（"):
        i = cut.rfind(sep)
        if i >= 12:
            return cut[: i + (0 if sep == "（" else 1)].rstrip("→；／、") + "…"
    return cut.rstrip() + "…"


def _menu_line_row(row: dict[str, str], *, with_cli: bool = False) -> str:
    """一行一口令（正本｜HTML／MD／stdout 共用語意）。"""
    pick = str(row.get("pick") or "").strip()
    cmd = str(row.get("cmd") or "").strip()
    cmd_show = cmd_ui_label(cmd)
    do = _scrub_menu_do(do_ui_card(str(row.get("do") or ""))).replace("|", "／")
    do = re.sub(r"\*+", "", do)
    line = f"**{pick}** · **{cmd_show}** — {do}"
    if with_cli:
        cli = str(row.get("local_cli") or "").strip().replace("\n", " ")
        if cli:
            line += f" · `{_card_cli(cli, limit=96)}`"
    return line


def render_card(cmds: dict[str, Any], *, status: str | None = None) -> str:
    status = status if status is not None else handoff_next()
    offline_note = ""
    try:
        from product_prompt_gate import list_statuses  # noqa: WPS433

        off = [s["code"] for s in list_statuses() if not s["online"]]
        if off:
            offline_note = f"；軟下線（缺門牌不掛）＝{'／'.join(off)}"
    except Exception:  # noqa: BLE001
        offline_note = ""
    lines = [
        f"現況：{status}",
        "註：`影片｜`工序＝O25 頁底（FLASH 插件口令）；本菜單＝跨產品管理／通知。"
        f"{offline_note}。",
        "",
    ]
    for title, rows in iter_menu_groups(cmds):
        lines.append(f"### {title}")
        for row in rows:
            lines.append(f"- {_menu_line_row(row)}")
        lines.append("")
    lines.append("回編號（例 `W`／`P`／`1`／`A5`）或貼口令全文。CLI＝終端機免 chat。")
    return "\n".join(lines)


_CMD_COPY_SCRIPT = r"""
document.querySelectorAll('button.cmd').forEach(btn=>{
  btn.addEventListener('click',async(ev)=>{
    const cmd=btn.getAttribute('data-cmd')||'';
    const cli=btn.getAttribute('data-cli')||'';
    const pick=btn.getAttribute('data-pick')||'';
    const useCli=ev.detail>=2;
    const text=useCli&&cli?cli:cmd;
    let ok=false;
    try{await navigator.clipboard.writeText(text);ok=true;}
    catch(e){
      const ta=document.createElement('textarea');ta.value=text;document.body.appendChild(ta);
      ta.select();ok=document.execCommand('copy');ta.remove();
    }
    const toast=document.getElementById('toast')||document.getElementById('lc-cmd-toast')
      ||document.getElementById('ops-cmd-toast');
    if(!toast) return;
    toast.textContent=ok
      ?(useCli&&cli
        ?('已複製 CLI（'+pick+'）→ 終端機執行')
        :('已複製口令「'+cmd+'」→ 貼 chat（編號 '+pick+'）｜雙擊複製 CLI'))
      :('複製失敗：'+text.slice(0,80));
    toast.classList.add('on');
    setTimeout(()=>toast.classList.remove('on'),2800);
  });
});
"""


def _cmd_button_html(row: dict[str, str]) -> str:
    pick = html.escape(row["pick"])
    cmd_raw = str(row["cmd"])
    cmd = html.escape(cmd_ui_label(cmd_raw))
    do = html.escape(_card_do(do_ui_card(str(row["do"]))))
    cli_raw = str(row.get("local_cli") or "")
    cli = html.escape(cli_raw)
    payload = html.escape(cmd_raw, quote=True)
    cli_attr = html.escape(cli_raw, quote=True)
    return (
        f'<button type="button" class="cmd" data-cmd="{payload}" data-pick="{pick}"'
        f' data-cli="{cli_attr}">'
        f'<div class="head"><span class="pick">{pick}</span>'
        f'<span class="label">{cmd}</span>'
        f'<span class="do">{do}</span></div>'
        f'<span class="cli">{cli}</span>'
        f"</button>"
    )


def render_o25_app_guide_html() -> str:
    """week Maker｜外 AI／template／bundle 應用說明（與 prompts 正本對齊）。"""
    rows_tpl = (
        (
            "規則正本",
            "<code>ops/template/WEEK/prompts/*.md</code>",
            "手改優先；Gemini 分散上傳 prompts＝餵法 A",
        ),
        (
            "工序索引＋Plan B",
            "<code>prompts/00_手動工序索引.md</code>",
            "手動分檔＝餵法 B｜<strong>Plan B</strong>＝K00 後手替檔＋①M01／③M10／CapCut 蓋 yt_upload（H00）",
        ),
        (
            "階段 bundle",
            "<code>export/manual_ai/&lt;slug&gt;/&lt;K01|K03|P05|K06&gt;_bundle.md</code>",
            "template <b>中間產物</b>（≈ prompts 整合）＝餵法 C",
        ),
        (
            "開產品 FULL",
            "<code>export/WEEK_FULL_bundle.md</code>",
            "工具列【開產品·外AI】；執行後見 GoogleAI 模擬產線",
        ),
        (
            "成品部件",
            "<code>goods/week/&lt;slug&gt;/</code> ①–⑧",
            "外 AI 產出覆寫這裡；bundle 本身不是部件",
        ),
    )
    rows_use = (
        (
            "看工序 I/O",
            "點表各格",
            "輸入／何時／如何用／CLI／輸出；正本 <code>flash_step_io.py</code>",
        ),
        (
            "Plan B 純手工",
            "口令 <b>H00</b>／頁底「純手工」組｜workshop ①M01／③M10",
            "K00→手替 topic／講稿／memo／compose／plate／mp3／mp4→TTS／ffmpeg；可 CapCut 手剪 yt_upload 再發佈；不靠寫作 AI",
        ),
        (
            "寫作／製圖 AI 切換",
            "頂欄【寫作AI】或改 <code>write_ai.config.json</code>",
            "寫作＝provider／stages.topic|narration|storyboard；製圖＝stages.plates（openart｜vertex）｜可關＝走 Plan B",
        ),
        (
            "選題／寫稿／分鏡 CLI",
            "①②③格彈層【CLI｜複製】",
            "<code>flash_write_ai_run --stage topic|narration|storyboard</code>",
        ),
        (
            "製圖 L38 CLI",
            "workshop【L38】／③製圖",
            "<code>flash_plates_run --slug …</code>（讀 stages.plates）",
        ),
        (
            "外 AI 選題／寫稿",
            "①②格【執行產生 bundle】",
            "bundle 上傳 Gemini；或手貼分檔",
        ),
        (
            "外 AI 分鏡／頭像",
            "③格【外AI分鏡／外AI頭像】",
            "同上；本機製圖另見 L38／stages.plates",
        ),
        (
            "口令複製",
            "頁底 <a href=\"#lc-flash-cmds\">影片工序口令</a>",
            "點＝口令；雙擊＝CLI",
        ),
        (
            "省力層",
            "<a href=\"#lc-o25-sidecar\">9038／9037</a>",
            "選配；沒開仍可終端＋Finder",
        ),
    )
    rows_write_ai = (
        (
            "改供應商（正本）",
            "手改 <code>ops/template/WEEK/write_ai.config.json</code>",
            "何時：要換 Cursor／Vertex／OpenArt；不必跑 py",
        ),
        (
            "K01 選題",
            "<code>flash_write_ai_run --stage topic --slug … --emit</code>",
            "何時：已有產品目錄要自動選題",
        ),
        (
            "K03 寫稿",
            "<code>flash_write_ai_run --stage narration --slug … --emit</code>",
            "何時：題已定要寫講稿",
        ),
        (
            "P05 分鏡",
            "<code>flash_write_ai_run --stage storyboard --slug … --no-export</code>",
            "何時：講稿齊要寫整檔 memo＋compose（不拆鏡）",
        ),
        (
            "L36 拆鏡",
            "<code>flash_shot_pieces --slug … --export</code>",
            "何時：P05 後、製圖前；$0",
        ),
        (
            "L38 製圖",
            "<code>flash_plates_run --slug … [--shot N]</code>",
            "何時：要 plate.png；分派讀 stages.plates",
        ),
        (
            "只重渲 plate",
            "<code>week_plate_layout --slug … --render-shots</code>",
            "何時：已有 plate_layout；$0 不燒 Vertex",
        ),
    )
    feed = (
        "<p class=\"meta ops-cmd-hint\" style=\"margin:8px 0 6px\">"
        "<b>餵 Google AI（擇一）：</b>"
        " A＝上傳 <code>prompts/</code> 分檔｜"
        " B＝照工序索引手貼｜"
        " C＝上傳/貼單檔 bundle。"
        " 詳 <code>prompts/GoogleAI模擬產線prompt.md</code>。"
        "</p>"
    )
    parts: list[str] = [
        '<section id="lc-app-guide" class="lc-survival-steps" aria-label="應用說明">',
        '<h2 class="lc-survival-h" style="font-size:1.05rem;margin-top:0">應用說明</h2>',
        '<p class="meta ops-cmd-hint" style="margin:0 0 8px">'
        f"本頁＝<b>{html.escape(O25_PAGE_TITLE)}（O25）</b>：產品表＋工序彈層＋頁底口令。"
        " 外 AI 不燒 Cursor；template 管規則與 bundle，goods 管每集部件。</p>",
        feed,
        '<table class="lc-survival-tbl"><thead><tr>',
        "<th>層</th><th>路徑</th><th>說明</th></tr></thead><tbody>",
    ]
    for a, b, c in rows_tpl:
        parts.append(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td></tr>")
    parts.append("</tbody></table>")
    parts.append(
        '<h4 class="lc-survival-h" style="margin:12px 0 6px;font-size:13px">本頁操作</h4>'
    )
    parts.append(
        '<table class="lc-survival-tbl"><thead><tr>'
        "<th>要做的事</th><th>在哪</th><th>備註</th></tr></thead><tbody>"
    )
    for a, b, c in rows_use:
        parts.append(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>")
    parts.append("</tbody></table>")
    parts.append(
        '<h4 class="lc-survival-h" style="margin:12px 0 6px;font-size:13px">'
        "寫作／製圖 AI｜CLI 何時用</h4>"
    )
    parts.append(
        '<p class="meta ops-cmd-hint" style="margin:0 0 6px">'
        "正本設定＝<code>write_ai.config.json</code>；頂欄按鈕／"
        "<code>write_ai_config.py</code>＝同檔讀寫。"
        "各格彈層另有【何時用】【如何用｜CLI】。</p>"
    )
    parts.append(
        '<table class="lc-survival-tbl"><thead><tr>'
        "<th>要做的事</th><th>CLI／路徑</th><th>何時</th></tr></thead><tbody>"
    )
    for a, b, c in rows_write_ai:
        parts.append(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>")
    parts.append("</tbody></table></section>")
    return "\n".join(parts)


def render_o25_sidecar_help_html() -> str:
    """week Maker 頁底｜MBP 9038／9037（DEPLOY／Mini＝9238／9237）重啟正本。"""
    rows = (
        (
            "reports-http",
            "9038",
            "本頁 HTTP、`/goods/…` 開檔預覽（DEPLOY＝9238）",
            "python3 ops/system/reports_local_http.py --stop\n"
            "python3 ops/system/reports_local_http.py",
            "LIFECYCLE 404、埠衝突",
        ),
        (
            "o25-exec",
            "9037",
            "彈層【執行】、Finder 標出 bundle、路徑編輯（DEPLOY＝9237）",
            "python3 ops/system/o25_local_exec.py --stop\n"
            "python3 ops/system/o25_local_exec.py",
            "Finder 失敗、版本舊、無法連線 o25",
        ),
    )
    body: list[str] = [
        '<section id="lc-o25-sidecar" class="lc-survival-steps" '
        'aria-label="本機服務重啟">',
        '<h3 class="lc-survival-h">本機服務（MBP 9038／9037｜DEPLOY 9238／9237）</h3>',
        '<p class="meta ops-cmd-hint" style="margin:0 0 8px">'
        "<b>兩服務都是省力層，不是門檻。</b>沒開 o25-exec 仍可照常產片：在終端貼 CLI、"
        "用 Finder／IDE 開碟上 <code>goods/week/…</code>。"
        "有 sidecar 只是少複製、可點【執行】／Finder 標檔／彈層編輯。"
        "改過 <code>ops/system/*.py</code> 後 <b>--stop 再啟</b>。"
        "頁首 <b>關閉系統</b>＝停兩服務；終端備援："
        "<code>python3 ops/system/o25_local_exec.py --stop-all</code>。"
        "一鍵開頁＋兩服務：<code>weekMaker.sh</code> 或 "
        "<code>flash_lifecycle_print.py --open --http</code>。</p>",
        '<table class="lc-survival-tbl"><thead><tr>',
        "<th>服務</th><th>埠</th><th>有它在幹嘛</th><th>重啟 CLI</th><th>何時重啟</th>",
        "</tr></thead><tbody>",
    ]
    for name, port, use, cli, when in rows:
        body.append(
            f"<tr><td><b>{html.escape(name)}</b></td><td>{html.escape(port)}</td>"
            f"<td>{html.escape(use)}</td>"
            f'<td><code class="lc-survival-cli">{html.escape(cli)}</code></td>'
            f"<td>{html.escape(when)}</td></tr>"
        )
    no_sidecar = (
        (
            "產生 Google AI 用 bundle",
            "終端跑彈層 CLI；或工序口令 <b>雙擊</b>＝複製 CLI 再貼終端",
        ),
        (
            "把 bundle 丟進瀏覽器 Gemini",
            "Finder 手動開 <code>ops/template/WEEK/export/manual_ai/&lt;slug&gt;/*_bundle.md</code>"
            "；有 reports-http（9038）可用【瀏覽器開檔預覽】",
        ),
        (
            "選題／寫稿／製片",
            "終端跑工序 CLI（同 O25 彈層顯示）；<b>不</b>必點【執行】",
        ),
        (
            "改講稿／題目檔",
            "IDE 開路徑；或只開 9038、不開 9037，用瀏覽器看 <code>/goods/…</code>",
        ),
        (
            "兩服務都沒開",
            "仍能：終端工人＋碟上檔；本頁可用 "
            "<code>flash_lifecycle_print.py --open</code>（file://）看表",
        ),
    )
    body.append("</tbody></table>")
    body.append(
        '<h4 class="lc-survival-h" style="margin:14px 0 6px;font-size:13px">'
        "沒開 o25-exec（9037）仍可（對照）</h4>"
    )
    body.append(
        '<table class="lc-survival-tbl"><thead><tr>'
        "<th>要做的事</th><th>不用 sidecar 的做法</th></tr></thead><tbody>"
    )
    for want, how in no_sidecar:
        body.append(f"<tr><td>{want}</td><td>{how}</td></tr>")
    body.append("</tbody></table></section>")
    return "\n".join(body)


def render_survival_steps_html(cmds: dict[str, Any]) -> str:
    """純手工逐步表（影片列表＋口令區共用；無 sidecar 依賴）。"""
    steps = cmds.get("survival_manual_steps")
    if not isinstance(steps, list) or not steps:
        return ""
    rows: list[str] = [
        '<section id="lc-survival-steps" class="lc-survival-steps" aria-label="純手工製法">',
        '<h3 class="lc-survival-h">純手工製法（逐步｜無 DB／無 sidecar）</h3>',
        '<table class="lc-survival-tbl"><thead><tr>',
        "<th>步</th><th>口令</th><th>產出</th><th>CLI／做法</th><th>備註</th>",
        "</tr></thead><tbody>",
    ]
    for raw in steps:
        if not isinstance(raw, dict):
            continue
        st = html.escape(str(raw.get("step") or ""))
        pk = html.escape(str(raw.get("pick") or ""))
        cmd = html.escape(str(raw.get("cmd") or ""))
        out = html.escape(str(raw.get("out") or ""))
        cli = html.escape(str(raw.get("cli") or ""))
        note = html.escape(str(raw.get("note") or ""))
        label = f"{pk} {cmd}".strip() if pk != "—" else cmd
        rows.append(
            f"<tr><td>{st}</td><td><b>{label}</b></td><td>{out}</td>"
            f'<td><code class="lc-survival-cli">{cli}</code></td><td>{note}</td></tr>'
        )
    rows.append("</tbody></table></section>")
    return "\n".join(rows)


def render_flash_menu_embed(
    cmds: dict[str, Any], *, ops_commands_href: str | None = None
) -> str:
    """O25 頁底影片工序口令（FLASH 插件；與菜單同 pick／複製語意）。"""
    groups = iter_flash_menu_groups(cmds)
    if not groups:
        return ""
    io_blurb = (
        "工序 I/O（輸入→CLI→輸出）見本頁點各格彈層；正本 "
        "`ops/template/WEEK/flash_step_io.py`。"
    )
    if not ops_commands_href:
        try:
            from reports_http_nav import ops_console_href  # noqa: WPS433

            ops_commands_href = ops_console_href(
                anchor="lifecycle", fragment="ops-commands"
            )
        except Exception:  # noqa: BLE001
            ops_commands_href = "../../../../reports/OPS_CONSOLE.html#ops-commands"
    parts = [
        '<section id="lc-flash-cmds" class="lc-flash-cmds" aria-label="影片工序口令">',
        '<h2 class="ops-sec-h">影片工序口令</h2>',
        '<div class="ops-cmd-shell">',
        '<div id="lc-cmd-toast" role="status" aria-live="polite"></div>',
        '<p class="meta ops-cmd-hint">點＝複製<b>口令</b>貼 chat；<b>雙擊</b>＝複製本機 CLI。'
        "跨產品管理口令見 "
        f'<a href="{html.escape(ops_commands_href, quote=True)}">OPS 口令菜單</a>。</p>',
    ]
    parts.append(
        f'<p class="meta ops-cmd-hint" style="font-weight:600;color:#143">'
        f"{html.escape(io_blurb)}</p>"
    )
    parts.append(render_o25_sidecar_help_html())
    for title, rows in groups:
        parts.append(
            f'<div class="ops-cmd-group"><h3 class="ops-cmd-group-h">{html.escape(title)}</h3>'
            f'<div class="ops-cmd-grid">'
        )
        for row in rows:
            parts.append(_cmd_button_html(row))
        parts.append("</div></div>")
    parts.append("</div></section>")
    parts.append(f"<script>{_CMD_COPY_SCRIPT}</script>")
    return "\n".join(parts)


def _ops_status_blurb(status: str, *, limit: int = 220) -> str:
    s = re.sub(r"\s+", " ", (status or "").strip())
    if len(s) <= limit:
        return s
    return s[: limit - 1].rstrip() + "…"


def _commands_menu_rows_css() -> str:
    """口令列樣式（OPS 口令菜單＋O25 影片口令共用）。"""
    return """
#ops-commands .ops-cmd-grid,#lc-flash-cmds .ops-cmd-grid{display:flex;flex-direction:column;gap:3px;width:100%}
#ops-commands button.cmd,#lc-flash-cmds button.cmd{display:flex;flex-direction:row;flex-wrap:nowrap;
align-items:center;text-align:left;width:100%;min-width:0;border:1px solid #d5dee8;border-radius:6px;
padding:5px 8px;background:#f8fafc;cursor:pointer;font:inherit;color:#122;line-height:1.3;gap:6px}
#ops-commands button.cmd:hover,#lc-flash-cmds button.cmd:hover{border-color:#8fa8bc;background:#fff}
#ops-commands button.cmd:focus,#lc-flash-cmds button.cmd:focus{outline:2px solid #143;outline-offset:1px}
#ops-commands button.cmd .head,#lc-flash-cmds button.cmd .head{display:flex;flex:1 1 auto;flex-wrap:nowrap;
align-items:center;gap:6px 8px;min-width:0;overflow:hidden}
#ops-commands button.cmd .pick,#lc-flash-cmds button.cmd .pick{font-weight:800;color:#143;font-size:13px;
flex:0 0 2.6rem}
#ops-commands button.cmd .label,#lc-flash-cmds button.cmd .label{font-weight:700;font-size:14px;color:#1a2a3a;
flex:0 1 auto;white-space:nowrap}
#ops-commands button.cmd .do,#lc-flash-cmds button.cmd .do{font-size:12px;color:#3a4654;flex:1 1 auto;
min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#ops-commands button.cmd .do::before,#lc-flash-cmds button.cmd .do::before{content:'—';margin:0 4px 0 0;
color:#c5d0dc}
#ops-commands button.cmd .cli,#lc-flash-cmds button.cmd .cli{font-family:ui-monospace,Menlo,monospace;
font-size:11px;line-height:1.25;color:#5a6672;flex:0 1 42%;max-width:46%;margin:0;padding:0 0 0 8px;border:0;
border-left:1px solid #e8edf2;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
@media (max-width:640px){
#ops-commands button.cmd,#lc-flash-cmds button.cmd{flex-wrap:wrap;padding:6px 8px}
#ops-commands button.cmd .cli,#lc-flash-cmds button.cmd .cli{flex:1 1 100%;max-width:none;border-left:0;
padding:4px 0 0 0;border-top:1px solid #e8edf2}}
""".strip()


def flash_commands_section_css() -> str:
    """O25 影片列表｜頁底影片口令（與 OPS 口令菜單同列式卡片）。"""
    return (
        """
#lc-flash-cmds{margin:28px 0 16px;padding:0;width:100%;max-width:100%;min-width:0;
border-top:2px solid #d5ddd8}
#lc-flash-cmds .ops-sec-h{font-size:1.05rem;margin:1.1rem 0 .45rem;font-weight:800;color:#143}
#lc-flash-cmds .ops-cmd-shell{background:#fff;border:1px solid #c5d0dc;border-radius:10px;
padding:10px 12px 14px;margin:0 auto 8px;width:100%;box-shadow:0 1px 0 rgba(18,34,51,.04)}
#lc-flash-cmds .ops-cmd-hint{margin:0 0 10px;line-height:1.4;font-size:12px;color:#555}
#lc-flash-cmds #lc-cmd-toast{display:none;font-size:15px;font-weight:700;padding:5px 8px;
border-radius:6px;margin:0 0 8px}
#lc-flash-cmds #lc-cmd-toast.on{display:block;background:#d9f0e1;color:#145a28}
#lc-flash-cmds .ops-cmd-group{margin:0 0 14px}
#lc-flash-cmds .ops-cmd-group:last-child{margin-bottom:0}
#lc-flash-cmds .ops-cmd-group-h{font-size:15px;font-weight:800;color:#143;margin:0 0 4px}
#lc-flash-cmds .ops-cmd-shell a{color:#1f4b3a;font-weight:600;text-decoration:none}
#lc-flash-cmds .ops-cmd-shell a:hover{text-decoration:underline}
.lc-survival-steps{margin:12px 0 16px;padding:10px 12px;border:1px solid #c5d0dc;border-radius:8px;background:#f8faf9}
.lc-survival-h{font-size:14px;font-weight:800;color:#143;margin:0 0 8px}
.lc-survival-tbl{width:100%;border-collapse:collapse;font-size:12px}
.lc-survival-tbl th,.lc-survival-tbl td{border:1px solid #dde5ec;padding:6px 8px;vertical-align:top;text-align:left}
.lc-survival-tbl th{background:#eef4f0;font-weight:700}
.lc-survival-cli{font-family:ui-monospace,Menlo,monospace;font-size:11px;white-space:pre-wrap;word-break:break-all}
"""
        + _commands_menu_rows_css()
    ).strip()


def ops_commands_section_css() -> str:
    """OPS_CONSOLE `<head>`｜與產線管理同淺色卡片語言。"""
    return (
        """
#ops-commands{margin:1.25rem 0 2rem;width:100%;max-width:100%;min-width:0}
#ops-commands .ops-cmd-hint{margin:0 0 6px;line-height:1.4}
#ops-commands .ops-cmd-status{margin:0 0 10px;line-height:1.4;overflow-wrap:anywhere}
#ops-commands .ops-cmd-shell{background:#fff;border:1px solid #c5d0dc;border-radius:10px;
padding:10px 12px 14px;margin:0 auto 8px;width:100%;box-shadow:0 1px 0 rgba(18,34,51,.04)}
#ops-commands #ops-cmd-toast{display:none;font-size:15px;font-weight:700;padding:5px 8px;
border-radius:6px;margin:0 0 8px}
#ops-commands #ops-cmd-toast.on{display:block;background:#d9f0e1;color:#145a28}
#ops-commands .ops-cmd-group{margin:0 0 14px}
#ops-commands .ops-cmd-group:last-child{margin-bottom:0}
#ops-commands .ops-cmd-group-h{font-size:15px;font-weight:800;color:#143;margin:0 0 4px}
#ops-commands .ops-cmd-shell a{color:#1f4b3a;font-weight:600;text-decoration:none}
#ops-commands .ops-cmd-shell a:hover{text-decoration:underline}
.lc-survival-steps{margin:12px 0 16px;padding:10px 12px;border:1px solid #c5d0dc;border-radius:8px;background:#f8faf9}
.lc-survival-h{font-size:14px;font-weight:800;color:#143;margin:0 0 8px}
.lc-survival-tbl{width:100%;border-collapse:collapse;font-size:12px}
.lc-survival-tbl th,.lc-survival-tbl td{border:1px solid #dde5ec;padding:6px 8px;vertical-align:top;text-align:left}
.lc-survival-tbl th{background:#eef4f0;font-weight:700}
.lc-survival-cli{font-family:ui-monospace,Menlo,monospace;font-size:11px;white-space:pre-wrap;word-break:break-all}
"""
        + _commands_menu_rows_css()
    ).strip()


def render_ops_menu_embed(cmds: dict[str, Any], *, status: str | None = None) -> str:
    """OPS_CONSOLE 頁底｜跨產品口令（原 COMMAND_MENU 本體）。"""
    groups = iter_menu_groups(cmds)
    if not groups:
        return ""
    status = status if status is not None else handoff_next()
    status_short = _ops_status_blurb(status)
    parts = [
        '<section id="ops-commands" aria-label="口令菜單">',
        '<h2 class="ops-sec-h">口令菜單</h2>',
        '<p class="meta ops-cmd-hint">點＝複製<b>口令</b>貼 chat；<b>雙擊</b>＝複製本機 CLI。'
        '影片工序口令見 <a href="../ops/template/WEEK/reports/LIFECYCLE.html#lc-flash-cmds">'
        f"{html.escape(O25_PAGE_TITLE)} 頁底</a>。</p>",
        f'<p class="meta ops-cmd-status">現況：{html.escape(status_short)}</p>',
        '<div class="ops-cmd-shell">',
        '<div id="ops-cmd-toast" role="status" aria-live="polite"></div>',
    ]
    parts.append(
        '<p class="meta ops-cmd-hint" style="font-weight:600;color:#143">'
        f"工序 I/O：各步見 {html.escape(O25_PAGE_TITLE)} 點格彈層；正本 "
        "`ops/template/WEEK/flash_step_io.py`。</p>"
    )
    for title, rows in groups:
        parts.append(
            f'<div class="ops-cmd-group"><h3 class="ops-cmd-group-h">{html.escape(title)}</h3>'
            f'<div class="ops-cmd-grid">'
        )
        for row in rows:
            parts.append(_cmd_button_html(row))
        parts.append("</div></div>")
    parts.extend(
        [
            "</div>",
            "</section>",
            f"<script>{_CMD_COPY_SCRIPT}</script>",
        ]
    )
    return "\n".join(parts)


def render_command_menu_redirect_html() -> str:
    """COMMAND_MENU.html＝過渡跳轉（正本口令區在 OPS_CONSOLE）。"""
    return "\n".join(
        [
            "<!DOCTYPE html>",
            '<html lang="zh-Hant"><head>',
            '<meta charset="utf-8"/>',
            '<meta http-equiv="refresh" content="0;url=OPS_CONSOLE.html#ops-commands"/>',
            '<meta name="viewport" content="width=device-width,initial-scale=1"/>',
            "<title>口令菜單（已併入 OPS）</title>",
            "</head><body>",
            '<p>口令區已併入 <a href="OPS_CONSOLE.html#ops-commands">OPS 控制台</a>。</p>',
            "</body></html>",
            "",
        ]
    )


def render_html(cmds: dict[str, Any], *, status: str | None = None) -> str:
    """COMMAND_MENU.html＝跳轉；可點口令區在 OPS_CONSOLE#ops-commands。"""
    _ = cmds, status
    return render_command_menu_redirect_html()


def render_full_md(cmds: dict[str, Any]) -> str:
    schema = cmds.get("schema", "?")
    # pick → cost from underlying items
    cost_by_pick: dict[str, str] = {}
    do_by_pick: dict[str, str] = {}
    for sec_key, _ in SECTIONS:
        for item in cmds.get(sec_key) or []:
            if not isinstance(item, dict):
                continue
            cost = str(item.get("cost") or "").replace("|", "／")
            do_short = str(item.get("do_card") or item.get("do") or "").replace("|", "／")
            do_long = str(item.get("do") or "").replace("|", "／")
            presets = item.get("pick_presets")
            if isinstance(presets, list) and presets:
                for p in presets:
                    if not isinstance(p, dict):
                        continue
                    pk = str(p.get("pick") or "").strip()
                    if pk:
                        cost_by_pick[pk] = cost
                        do_by_pick[pk] = str(p.get("do") or do_short or do_long).replace(
                            "|", "／"
                        )
            else:
                pk = str(item.get("pick") or "").strip()
                if pk:
                    cost_by_pick[pk] = cost
                    do_by_pick[pk] = do_short

    lines = [
        "# 口令菜單｜Worldlens",
        "",
        f"> 正本＝`runs/OPS_CATALOG.json` → `commands`（{schema}）",
        "> **點選卡：** `python3 ops/system/command_menu_print.py`（Agent 只貼 stdout；**禁**AI 重排）",
        "> 口令菜單＝`menu_layout`（管理）｜影片工序＝`flash_menu_layout`（O25｜FLASH 插件）；外開＝Opera",
        "",
        "**鏈：** " + str(cmds.get("chain") or ""),
        "",
        f"**{O25_PAGE_TITLE}（O25）：** "
        + str(cmds.get("o25_blurb") or cmds.get("flash_lifecycle") or ""),
        "",
    ]
    lines.append(
        "**工序 I/O 正本：** `ops/template/WEEK/flash_step_io.py` "
        "（K00–K07、W01、M00–M03、M08–M09、H00；本頁點格彈層同步）。"
    )
    lines.append("")
    lines.extend(["---", ""])
    for title, rows in iter_menu_groups(cmds):
        lines.append(f"## {title}")
        lines.append("")
        for row in rows:
            pick = row["pick"]
            cost = cost_by_pick.get(pick, "")
            line = _menu_line_row(row, with_cli=True)
            if cost:
                line += f" · _{cost}_"
            lines.append(f"- {line}")
        lines.append("")
        lines.append("---")
        lines.append("")

    ban = cmds.get("ban") or []
    if ban:
        lines.append("## 禁（ban）")
        lines.append("")
        for b in ban:
            lines.append(f"- {b}")
        lines.append("")
        lines.append("---")
        lines.append("")

    lines.append("## 下一動（現況）")
    lines.append("")
    lines.append("見 `runs/HANDOFF.md`。點選卡現況行由 `command_menu_print.py` 自動讀。")
    lines.append("")
    return "\n".join(lines)


def _merge_legacy_pick_alias(item: dict[str, Any], legacy: str) -> bool:
    """舊短編號保留為 alias，chat 仍可打舊「回」。"""
    if not legacy:
        return False
    aliases = item.setdefault("aliases", [])
    if not isinstance(aliases, list):
        item["aliases"] = [str(aliases)]
        aliases = item["aliases"]
    if legacy not in aliases:
        aliases.append(legacy)
        return True
    return False


def ensure_picks(cmds: dict[str, Any]) -> bool:
    """依口令名補 pick／do_card（禁用陣列下標，免插入新口令後錯位）。"""
    changed = False
    by_cmd: dict[str, dict[str, tuple[str, str, str]]] = {
        "mbp": {
            "影片開產品": ("K00", "影片｜開產品ID＋全套部件", "0"),
            "影片選題": ("K01", "影片｜掃候選｜禁冷門（白燒）", "1"),
            "影片選題過": ("K02", "影片｜鎖題→寄 PM→立刻寫稿", "2"),
            "影片寫文稿": ("K03", "影片｜寫講稿→寄 PM", "3"),
            "影片文稿過": ("K04", "影片｜放行→備公開／自製", "4"),
            "影片備公開資源": ("K05", "影片｜公開資源｜$0", "5"),
            "影片備自製資源": ("K06", "影片｜自製頭＋入隊", "6"),
        },
        "mini": {
            "影片製片": ("M00", "影片｜備公開→自製→錄音→錄像", "M0"),
            "影片錄音": ("M01", "影片｜文稿→標記＋TTS", "M1"),
            "影片錄像": ("M10", "影片｜圖像＋歌詞＋音合併", "M1V"),
            "影片發佈": ("M02", "影片｜public 發佈", "M2"),
            "影片上載": ("M02", "影片｜public 發佈", "M2"),
            "影片上封面": ("M03", "影片｜只縮圖；禁傳片", "M3"),
            "影片封面人眼pass": ("M08", "影片｜鎖 human_pass｜$0", "M8"),
            "影片標題和封面-批量對齊": ("M09", "影片｜按日批量標題＋封面", "M9"),
        },
        "week": {
            "匯報寫作": ("L00", "匯報｜選題＋寫稿", "L"),
            "匯報選題": ("L01", "匯報｜①選題（燒 token）", "L1"),
            "匯報選題過": ("L02", "匯報｜②選題過", "L2"),
            "匯報寫文稿": ("L03", "匯報｜③寫文稿", "L3"),
            "匯報外AI選題": ("L11", "匯報｜外AI選題bundle", "L11"),
            "匯報外AI寫稿": ("L13", "匯報｜外AI寫稿bundle", "L13"),
            "匯報分鏡": ("L35", "匯報｜④b分鏡正文", "L35"),
            "匯報文稿過": ("L04", "匯報｜④文稿過", "L4"),
            "匯報製片": ("LM00", "匯報｜組合｜④→⑥（chat）", "LM0"),
            "匯報錄音": ("L05", "匯報｜⑤錄音／试聽", "L5"),
            "匯報錄像": ("L06", "匯報｜⑥錄像／預覽", "L6"),
            "匯報發佈": ("L07", "匯報｜⑦發佈｜預設 private", "L7"),
            "匯報上載": ("L07", "匯報｜發佈｜預設 private", "L7"),
            "匯報试聽": ("L05", "匯報｜文稿→標記＋TTS", "L5"),
            "匯報預覽": ("L06", "匯報｜橫板佈局合併", "L6"),
            "匯報全自動一次": ("F01", "匯報｜手動一槽｜預設＝當前 OUT", "F"),
            "匯報上封面": ("L08", "匯報｜只封面｜禁傳片", "L8"),
        },
        "ops": {
            "菜單": ("O00", "跨產品｜stdout 口令表", "O0"),
            "讀本地報表": ("O01", "跨產品｜只讀本地｜註檔戳", "O1"),
            "同步線上數據": ("O02", "跨產品｜同步線上｜含匯報", "O2"),
            "產品管理": ("O06", "跨產品｜開發＋成效（庫）｜Opera｜寄PM", "O6"),
            "角色列表": ("O07", "跨產品｜stdout 角色表", "O7"),
            "通知一覽": ("O08", "跨產品｜stdout 通知一覽", "O8"),
            "列通知": ("O09", "跨產品｜列可寄 id（非 pending）", "O9"),
            "管家出信": ("O10", "跨產品｜管家外寄", ""),
            "產線管理": ("O11", "跨產品｜PjM工廠＋crontab｜預設DB快刷｜每次寄PjM", ""),
            "關停全部背景 cron": ("O18", "跨產品｜兩機全停｜CLI 可離線", ""),
            "待辦事項": ("O12", "跨產品｜列全部 idea 進度／待辦", ""),
            "R&D": ("O12", "跨產品｜列全部 idea 進度／待辦", ""),
            "系統拓撲": ("O14", "跨產品｜stdout 開發／生產拓撲＋內外依賴", ""),
            "頻道對帳": ("O19", "跨產品｜頻道 plugin｜upload_config", ""),
            "依賴環境": ("O19", "跨產品｜頻道 plugin｜upload_config", ""),
            "本機主機對帳": ("O20", "跨產品｜主機 plugin｜register＋對帳", ""),
            "本機並行": ("O20", "跨產品｜主機 plugin｜register＋對帳", ""),
            "環境切換A": ("O20", "跨產品｜主機 plugin｜register＋對帳", ""),
            "環境切換B": ("O20", "跨產品｜主機 plugin｜register＋對帳", ""),
            "MINI cron環境B": ("O20", "跨產品｜主機 plugin｜register＋對帳", ""),
            "讀資源帳": ("O22", "管家｜資源大臣查帳", ""),
            "資源大臣": ("O22", "管家｜資源大臣查帳", ""),
            "資源報表": ("O24", "管家｜資源大臣補登＋報表", ""),
            "補登資源帳": ("O24", "管家｜資源大臣補登＋報表", ""),
        },
    }
    auto_pick = {}
    write_chain_presets = [
        {
            "pick": "W01",
            "cmd": "影片寫作",
            "do": "影片｜連做寫作｜預設＝當前 OUT",
        },
    ]
    cron_produce_open = [
        {
            "pick": "A02",
            "cmd": "開 Cron製作",
            "do": "影片｜HOST_JOBS＋FLASH_WRITE_SCHEDULE",
        },
    ]
    cron_produce_close = [
        {
            "pick": "B01",
            "cmd": "關 Cron製作",
            "do": "影片｜停 Cron製作",
        },
    ]
    cron_publish_open = [
        {
            "pick": "A03",
            "cmd": "開 Cron發佈",
            "do": "影片｜WEEK_PUBLISH_SCHEDULE",
        },
    ]
    cron_config = [
        {
            "pick": "A04",
            "cmd": "讀 Cron 設定",
            "do": "影片｜印 conf＋審計 crontab",
        },
    ]
    cron_publish_close = [
        {
            "pick": "B02",
            "cmd": "關 Cron發佈",
            "do": "影片｜停 Cron發佈",
        },
    ]
    week_once_presets = [
        {
            "pick": "F01",
            "cmd": "匯報全自動一次",
            "do": "匯報｜手動一槽｜預設＝當前 OUT",
        },
    ]
    for sec, cmap in by_cmd.items():
        for item in cmds.get(sec) or []:
            if not isinstance(item, dict):
                continue
            cmd = str(item.get("cmd") or "")
            if cmd not in cmap:
                continue
            pick, do_card, legacy = cmap[cmd]
            if item.get("pick") != pick:
                item["pick"] = pick
                changed = True
            if item.get("do_card") != do_card:
                item["do_card"] = do_card
                changed = True
            if _merge_legacy_pick_alias(item, legacy):
                changed = True

    for item in cmds.get("week") or []:
        if not isinstance(item, dict):
            continue
        if item.get("cmd") == "匯報全自動一次":
            if item.get("pick_presets") != week_once_presets:
                item["pick_presets"] = week_once_presets
                item.pop("pick", None)
                changed = True
            want_card = "匯報｜手動一槽｜預設＝當前 OUT"
            if item.get("do_card") != want_card:
                item["do_card"] = want_card
                changed = True

    for item in cmds.get("mbp") or []:
        if not isinstance(item, dict):
            continue
        if item.get("cmd") == "影片寫作":
            if item.get("pick_presets") != write_chain_presets:
                item["pick_presets"] = write_chain_presets
                item.pop("pick", None)
                changed = True
            if _merge_legacy_pick_alias(item, "W"):
                changed = True
            want_card = "影片｜選題＋寫稿｜預設＝當前 OUT"
            if item.get("do_card") != want_card:
                item["do_card"] = want_card
                changed = True
    for item in cmds.get("mini") or []:
        if not isinstance(item, dict):
            continue
    mbp_auto_kept: list[Any] = []
    for item in cmds.get("mbp_auto") or []:
        if not isinstance(item, dict):
            continue
        cmd = item.get("cmd")
        if cmd in ("Cron製作一次", "開 cron 影片寫作", "關 cron 影片寫作", "開 cron Cron發佈殘留", "停 cron Cron發佈殘留", "關 cron Cron製作一次"):
            changed = True
            continue
        if cmd == "開 Cron製作":
            if item.get("pick_presets") != cron_produce_open:
                item["pick_presets"] = cron_produce_open
                item.pop("pick", None)
                changed = True
            want_card = "影片｜Cron製作｜一題／槽"
            if item.get("do_card") != want_card:
                item["do_card"] = want_card
                changed = True
            als = [a for a in (item.get("aliases") or []) if a != "開 cron Cron製作一次"]
            if als != list(item.get("aliases") or []):
                item["aliases"] = als
                changed = True
        elif cmd == "關 Cron製作":
            if item.get("pick_presets") != cron_produce_close:
                item["pick_presets"] = cron_produce_close
                item.pop("pick", None)
                changed = True
            want_card = "影片｜停 Cron製作"
            if item.get("do_card") != want_card:
                item["do_card"] = want_card
                changed = True
            als = [a for a in (item.get("aliases") or []) if a != "關 cron Cron製作一次"]
            if als != list(item.get("aliases") or []):
                item["aliases"] = als
                changed = True
        elif cmd == "開 Cron發佈":
            if item.get("pick_presets") != cron_publish_open:
                item["pick_presets"] = cron_publish_open
                item.pop("pick", None)
                changed = True
            want_card = "【廢】Cron發佈"
            if item.get("do_card") != want_card:
                item["do_card"] = want_card
                changed = True
        elif cmd == "關 Cron發佈":
            if item.get("pick_presets") != cron_publish_close:
                item["pick_presets"] = cron_publish_close
                item.pop("pick", None)
                changed = True
            want_card = "影片｜停 Cron發佈"
            if item.get("do_card") != want_card:
                item["do_card"] = want_card
                changed = True
        elif cmd == "讀 Cron 設定":
            if item.get("pick_presets") != cron_config:
                item["pick_presets"] = cron_config
                item.pop("pick", None)
                changed = True
            want_card = "影片｜cron conf 正本"
            if item.get("do_card") != want_card:
                item["do_card"] = want_card
                changed = True
        elif cmd in auto_pick:
            pick, do_card = auto_pick[cmd]
            if item.get("pick") != pick:
                item["pick"] = pick
                changed = True
            if item.get("do_card") != do_card:
                item["do_card"] = do_card
                changed = True
        mbp_auto_kept.append(item)
    if len(mbp_auto_kept) != len(cmds.get("mbp_auto") or []):
        cmds["mbp_auto"] = mbp_auto_kept
        changed = True

    admin_retire = frozenset({"開 cron 產線管理", "關 cron 產線管理"})
    for sec in ("admin", "ops"):
        block = cmds.get(sec)
        if not isinstance(block, list):
            continue
        for item in block:
            if not isinstance(item, dict):
                continue
            cmd = str(item.get("cmd") or "")
            if cmd in admin_retire and not item.get("retired"):
                item["retired"] = True
                changed = True

    # 取消口令 DB一覽（O13）｜數據併入產線管理
    ops_sec = cmds.get("ops")
    if isinstance(ops_sec, list):
        kept_ops: list[Any] = []
        dropped = False
        for item in ops_sec:
            if (
                isinstance(item, dict)
                and (
                    item.get("cmd") == "DB一覽"
                    or str(item.get("pick") or "") == "O13"
                )
            ):
                dropped = True
                continue
            if isinstance(item, dict) and item.get("cmd") == "產線管理":
                want_purpose = (
                    "產線管理：工廠健康度，產能預測，燃料／費用（沒錢停運），"
                    "機器庫／撞庫＋兩機 crontab"
                )
                want_do = (
                    "pipeline_status_print.py → 刷新 → **PjM** "
                    "`ops/PIPELINE_STATUS.html`（工廠健康度＋產能／卡點＋燃料／庫"
                    "＋**兩機 crontab**｜**預設不打 YT／無看讚留**｜每次管家寄）｜"
                    "投資人＝產品回報另軌；`--online`＝只刷今天；"
                    "`--no-event`／`--dry-run` 才不寄"
                )
                want_card = "跨產品｜PjM工廠＋crontab｜預設DB快刷｜每次寄PjM"
                tools = list(item.get("tools") or [])
                db_tool = "ops/system/db_list_print.py"
                if db_tool not in tools:
                    tools.append(db_tool)
                    item["tools"] = tools
                    changed = True
                if item.get("purpose") != want_purpose:
                    item["purpose"] = want_purpose
                    changed = True
                if item.get("do") != want_do:
                    item["do"] = want_do
                    changed = True
                if item.get("do_card") != want_card:
                    item["do_card"] = want_card
                    changed = True
            kept_ops.append(item)
        if dropped:
            cmds["ops"] = kept_ops
            changed = True

    if "pick" not in (cmds.get("columns") or []):
        cols = list(cmds.get("columns") or [])
        cols.insert(0, "pick")
        cmds["columns"] = cols
        changed = True
    labels = cmds.setdefault("column_labels", {})
    if labels.get("pick") != "回":
        labels["pick"] = "回"
        changed = True
    if cmds.get("menu_print") != "ops/command_menu_print.py":
        cmds["menu_print"] = "ops/command_menu_print.py"
        changed = True
    if cmds.get("menu_html") != "ops/COMMAND_MENU.html":
        cmds["menu_html"] = "ops/COMMAND_MENU.html"
        changed = True
    if "menu_canvas" in cmds:
        del cmds["menu_canvas"]
        changed = True
    if cmds.get("menu_layout") != DEFAULT_MENU_LAYOUT:
        cmds["menu_layout"] = DEFAULT_MENU_LAYOUT
        changed = True
    if cmds.get("flash_menu_layout") != VIDEO_PLUGIN_MENU_LAYOUT:
        cmds["flash_menu_layout"] = VIDEO_PLUGIN_MENU_LAYOUT
        changed = True
    o25_blurb = (
        f"2026-12-02｜{O25_PAGE_TITLE}＝O25 製作主頁；WEEK｜頂部應用說明｜K00=出生完整體｜"
        "bundle=export/manual_ai｜工序 I/O＝點格"
    )
    io_blurb = (
        f"工序 I/O：{O25_PAGE_TITLE} 點格彈層｜正本 flash_step_io.py｜"
        "goods/week/<id> 部件；bundle 在 template export"
    )
    if cmds.get("survival_manual_blurb") != io_blurb:
        cmds["survival_manual_blurb"] = io_blurb
        changed = True
    if "survival_manual_steps" in cmds:
        del cmds["survival_manual_steps"]
        changed = True
    if cmds.get("o25_blurb") != o25_blurb:
        cmds["o25_blurb"] = o25_blurb
        changed = True
    if "flash_lifecycle" in cmds:
        del cmds["flash_lifecycle"]
        changed = True
    if cmds.get("menu_browser") != DEFAULT_MENU_BROWSER:
        cmds["menu_browser"] = DEFAULT_MENU_BROWSER
        changed = True
    if cmds.get("schema") == "commands_v7":
        cmds["schema"] = "commands_v8"
        changed = True
    if ensure_all_local_cli(cmds):
        changed = True
    if ensure_goods_paths(cmds):
        changed = True
    if ensure_do_no_inline_cli(cmds):
        changed = True
    if ensure_pick_min_len(cmds):
        changed = True
    want_chain = (
        "影片寫作＝選題＋寫文稿｜影片製片＝備資源＋錄音＋錄像｜影片發錄像｜影片發佈＝點名 M02（無隊列）｜"
        "（FLASH uid=flash）｜Cron製作＝可選定時一題｜Cron發佈＝已廢｜"
        "待辦＝靈感臨時｜硬：裸動詞拒；須影片*／菜單編號"
    )
    if cmds.get("chain") != want_chain:
        cmds["chain"] = want_chain
        changed = True
    drop_alias_sub = (
        "｜本機/MINI",
        "本機/MINI",
        "｜MINI",
        "開 MINI",
        "關 MINI",
        "停 MINI",
        "MINI cron",
    )
    for sec in ("mbp", "mini", "mbp_auto", "week", "ops"):
        for item in cmds.get(sec) or []:
            if not isinstance(item, dict):
                continue
            als = list(item.get("aliases") or [])
            if not als:
                pass
            else:
                new_als = [
                    a
                    for a in als
                    if all(sub not in str(a) for sub in drop_alias_sub)
                ]
                if new_als != als:
                    item["aliases"] = new_als
                    changed = True
            req = item.get("requires")
            if isinstance(req, dict):
                host = str(req.get("host") or "")
                if "MINI" in host or host.startswith("可選｜未指定"):
                    req["host"] = "當前 OUT（pwd -L）"
                    changed = True
                exa = str(req.get("example_alt") or "")
                if "MINI" in exa or "｜本機" in exa:
                    req.pop("example_alt", None)
                    changed = True
    for item in cmds.get("ops") or []:
        if not isinstance(item, dict):
            continue
        if item.get("cmd") in (
            "影片列表",
            "影片製作主頁",
            "Davit Maker",
            O25_PAGE_TITLE,
        ):
            want_card = f"{O25_PAGE_TITLE}（O25）"
            if item.get("cmd") != O25_PAGE_TITLE:
                item["cmd"] = O25_PAGE_TITLE
                changed = True
            if item.get("do_card") != want_card:
                item["do_card"] = want_card
                changed = True
            want_do = (
                f"{O25_PAGE_TITLE}（O25｜部件格①–⑧）｜頂部應用說明｜"
                "`LIFECYCLE.html`｜K00＝完整產品樹｜**頁底口令表**"
            )
            if item.get("do") != want_do:
                item["do"] = want_do
                changed = True
    if ensure_all_flash_ui_aliases(cmds):
        changed = True
    for sec in ("mbp", "mini", "mbp_auto", "ops"):
        for item in cmds.get(sec) or []:
            if not isinstance(item, dict):
                continue
            pc = str(item.get("product_code") or "").strip()
            if pc in ("快訊", "flash"):
                if item.get("product_code") != "flash":
                    item["product_code"] = "flash"
                    changed = True
                if item.get("product_uid") != "flash":
                    item["product_uid"] = "flash"
                    changed = True
    return changed


def ensure_pick_min_len(cmds: dict[str, Any]) -> bool:
    """新掛 pick／pick_presets 須 ≥ PICK_MIN_LEN；不足則 stderr 警告（工人 migrate 已補）。"""
    changed = False
    legacy_presets = {
        "A2": "A02",
        "B": "B01",
        "C": "C01",
        "F": "F01",
        "W": "W01",
        "P": "P01",
    }
    for sec in ("mbp", "mini", "mbp_auto", "week", "ops"):
        for item in cmds.get(sec) or []:
            if not isinstance(item, dict):
                continue
            pick = str(item.get("pick") or "").strip()
            if pick and len(pick) < PICK_MIN_LEN:
                print(
                    f"pick too short: {pick!r} cmd={item.get('cmd')!r}",
                    file=sys.stderr,
                )
            presets = item.get("pick_presets")
            if isinstance(presets, list):
                for p in presets:
                    if not isinstance(p, dict):
                        continue
                    pp = str(p.get("pick") or "").strip()
                    if pp in legacy_presets:
                        np = legacy_presets[pp]
                        if pp != np:
                            p["pick"] = np
                            changed = True
                    elif pp and len(pp) < PICK_MIN_LEN:
                        print(
                            f"pick_preset too short: {pp!r} cmd={item.get('cmd')!r}",
                            file=sys.stderr,
                        )
    return changed


def ensure_do_no_inline_cli(cmds: dict[str, Any]) -> bool:
    """有 local_cli 的口令：do 不再嵌 python 一行（避免菜單/報表雙份＋舊路徑）。"""
    changed = False
    want: dict[str, str] = {
        "匯報文稿過": (
            "人放行→登 WEEK 狀態（文稿過｜不發布）。"
            "**禁**備資源／intake／PRODUCT.queue。CLI 見欄「本機 CLI」。"
        ),
    }
    for item in cmds.get("week") or []:
        if not isinstance(item, dict):
            continue
        cmd = str(item.get("cmd") or "")
        if cmd in want and item.get("do") != want[cmd]:
            item["do"] = want[cmd]
            changed = True
    return changed


def ensure_goods_paths(cmds: dict[str, Any]) -> bool:
    """`runs/<slug>` episode 路徑 → goods/week|week（禁再掛進菜單做什麼／tools）。"""
    changed = False
    by_sec = {
        "mbp": "flash",
        "mini": "flash",
        "mbp_auto": "flash",
        "week": "week",
    }
    for sec, pk in by_sec.items():
        goods = f"goods/{pk}/<slug>"
        for item in cmds.get(sec) or []:
            if not isinstance(item, dict):
                continue
            for key in ("do", "local_cli"):
                val = item.get(key)
                if isinstance(val, str) and "runs/<slug>" in val:
                    item[key] = val.replace("runs/<slug>", goods)
                    changed = True
            tools = item.get("tools")
            if isinstance(tools, list):
                nt: list[Any] = []
                t_changed = False
                for t in tools:
                    if isinstance(t, str) and "runs/<slug>" in t:
                        nt.append(t.replace("runs/<slug>", goods))
                        t_changed = True
                    else:
                        nt.append(t)
                if t_changed:
                    item["tools"] = nt
                    changed = True
    return changed


def menu_browser_name(cmds: dict[str, Any]) -> str:
    name = str(cmds.get("menu_browser") or DEFAULT_MENU_BROWSER).strip()
    return name or DEFAULT_MENU_BROWSER


def main() -> int:
    ap = argparse.ArgumentParser(description="Print command picker from OPS_CATALOG.commands")
    ap.add_argument("--json", action="store_true", help="emit picker rows as JSON")
    ap.add_argument("--html", action="store_true", help="write ops/COMMAND_MENU.html")
    ap.add_argument(
        "--open",
        action="store_true",
        help="with --html: Opera 開碟上 reports/OPS_CONSOLE.html#ops-commands",
    )
    ap.add_argument(
        "--http",
        action="store_true",
        help="搭配 --open：強制 reports-http（week 預設 9038；不加旗標仍跟 weekMaker.config http）",
    )
    ap.add_argument(
        "--lan",
        action="store_true",
        help="搭配 --http：8765 監聽 0.0.0.0（他機同網段可讀）",
    )
    ap.add_argument("--write-md", action="store_true", help="overwrite ops/COMMAND_MENU.md from DB")
    ap.add_argument("--ensure-picks", action="store_true", help="write pick codes into DB if missing")
    ap.add_argument("--status", default=None, help="override 現況 line")
    args = ap.parse_args()

    from ops_manifest import get_commands, save_commands  # noqa: WPS433

    cmds = get_commands()
    if not isinstance(cmds, dict) or not cmds:
        print("OPS_CATALOG.commands missing｜先 ops_manifest.py --migrate", file=sys.stderr)
        return 2

    mutated = ensure_picks(cmds)
    if mutated or args.ensure_picks:
        import time

        cmds["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        save_commands(cmds)

    if args.json:
        print(json.dumps(iter_picker_rows(cmds), ensure_ascii=False, indent=2))
        return 0
    if args.write_md:
        MENU_MD.write_text(render_full_md(cmds), encoding="utf-8")
        print(f"wrote {MENU_MD.relative_to(OUT)}")
        return 0

    if args.html:
        MENU_HTML.write_text(render_html(cmds, status=args.status), encoding="utf-8")
        path = MENU_HTML.resolve()
        print(f"html={path.as_posix()}")
        try:
            sys.path.insert(0, str(SYSTEM))
            from ops_console_print import refresh_ops_console  # noqa: WPS433

            refresh_ops_console(quiet=True)
            print("ops_console=reports/OPS_CONSOLE.html（含 #ops-commands）", flush=True)
        except Exception as exc:
            print(f"[menu] ops_console 未刷新: {exc}", file=sys.stderr)
        if args.open:
            browser = menu_browser_name(cmds)
            opened = False
            try:
                sys.path.insert(0, str(SYSTEM))
                from reports_layout import OPS_CONSOLE  # noqa: WPS433
                from reports_local_http import (  # noqa: WPS433
                    apply_weekmaker_config_env,
                    open_report_in_browser,
                    prefer_reports_http_open,
                )

                apply_weekmaker_config_env()
                prefer_http = bool(args.http) or bool(args.lan) or prefer_reports_http_open()
                open_report_in_browser(
                    "OPS_CONSOLE.html#ops-commands",
                    browser=browser,
                    lan=bool(args.lan),
                    prefer_http=prefer_http,
                    fallback=OPS_CONSOLE,
                    log_label="menu",
                )
                opened = True
            except Exception as exc:
                print(f"[menu] 外開失敗: {exc}", file=sys.stderr)
            if not opened:
                from reports_layout import OPS_CONSOLE  # noqa: WPS433

                open_target = str(OPS_CONSOLE if OPS_CONSOLE.is_file() else path)
                try:
                    if sys.platform == "darwin":
                        subprocess.run(
                            ["open", "-a", browser, open_target],
                            check=False,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                        )
                    elif sys.platform.startswith("linux"):
                        exe = None
                        for cand in (browser.lower(), "opera", "opera-stable"):
                            which = subprocess.run(
                                ["which", cand],
                                check=False,
                                capture_output=True,
                                text=True,
                            )
                            if which.returncode == 0 and which.stdout.strip():
                                exe = which.stdout.strip()
                                break
                        if exe:
                            subprocess.run(
                                [exe, open_target],
                                check=False,
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL,
                            )
                        else:
                            subprocess.run(
                                ["xdg-open", open_target],
                                check=False,
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL,
                            )
                    elif sys.platform == "win32":
                        subprocess.run(
                            ["cmd", "/c", "start", "", browser, open_target],
                            check=False,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                        )
                except OSError as e:
                    print(f"warn: could not open browser: {e}", file=sys.stderr)
            print(f"opened={browser}")
        return 0

    print(render_card(cmds, status=args.status))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
