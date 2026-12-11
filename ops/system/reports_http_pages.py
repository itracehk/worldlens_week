#!/usr/bin/env python3
"""reports-http 頁面清單＋OPS 報表區＋共用 HTTP 導覽／連結修正。

正本埠：`WORLDLENS_REPORTS_HTTP_PORT`（week 常 9038｜flash 8765）
根路徑＝`reports/`（`/OPS_CONSOLE.html`、`/MARKET_YT_*.html`）
"""
from __future__ import annotations

import html
import os
import sys
from pathlib import Path

from _paths import OUT  # noqa: E402
from reports_layout import COMMAND_MENU_HTTP_PATH, REPORTS  # noqa: E402
from video_ui_labels import O25_PAGE_TITLE  # noqa: E402

_WEEK_PKG = OUT / "ops" / "template" / "WEEK"
if str(_WEEK_PKG) not in sys.path:
    sys.path.insert(0, str(_WEEK_PKG))
from flash_reports_layout import LIFECYCLE_HTTP  # noqa: E402

# (id, http_path, label, group) — path 以 reports-http 根為準
_HTTP_REPORT_ROWS: tuple[tuple[str, str, str, str], ...] = (
    ("ops_self", "OPS_CONSOLE.html", "OPS 總覽", "OPS"),
    ("ops_pipeline", "OPS_CONSOLE.html#ops-pipeline", "出貨節奏", "OPS"),
    ("ops_minister", "OPS_CONSOLE.html#ops-minister", "資源大臣", "OPS"),
    ("ops_commands", "OPS_CONSOLE.html#ops-commands", "口令菜單", "OPS"),
    ("ops_reports", "OPS_CONSOLE.html#ops-reports", "報表索引", "OPS"),
    ("lifecycle", LIFECYCLE_HTTP, O25_PAGE_TITLE, "主控"),
    ("cmd_menu", COMMAND_MENU_HTTP_PATH, "口令選單（跳轉）", "主控"),
    ("pipe_html", "PIPELINE_STATUS.html", "出貨節奏 HTML", "產線"),
    ("minister_html", "RESOURCE_MINISTER.html", "資源大臣 HTML", "產線"),
    ("product_html", "PRODUCT_STATUS.html", "產品狀態 HTML", "產線"),
    ("market_perf", "MARKET_YT_PERFORMANCE.html", "市場｜逐片成效", "市場"),
    ("market_ins", "MARKET_YT_INSIGHTS.html", "市場｜洞察＋搜尋詞", "市場"),
    ("panorama", "PROJECT_RESOURCES.md", "人眼全景 MD", "全景"),
    ("minister_md", "RESOURCE_MINISTER.md", "資源大臣 MD", "全景"),
    ("views_person", "runs/PUBLIC_VIEWS_BY_PERSON.md", "按人 views MD", "全景"),
    ("changes", "CHANGES.jsonl", "變更流水 CHANGES", "全景"),
)


def reports_http_port() -> int:
    raw = (os.environ.get("WORLDLENS_REPORTS_HTTP_PORT") or "").strip()
    if raw.isdigit():
        return int(raw)
    return 9038 if (_WEEK_PKG / "WEEK_CATALOG.json").is_file() else 8765


def reports_http_base() -> str:
    return f"http://127.0.0.1:{reports_http_port()}"


def iter_http_report_rows(*, skip_missing_files: bool = True) -> list[tuple[str, str, str, str]]:
    """可點連結列（碟上無檔可選略過，錨點／OPS 頁永遠保留）。"""
    out: list[tuple[str, str, str, str]] = []
    seen_paths: set[str] = set()
    for row in _HTTP_REPORT_ROWS:
        _id, path, label, group = row
        if path in seen_paths:
            continue
        seen_paths.add(path)
        if skip_missing_files and "#" not in path:
            disk = _disk_path(path)
            if disk is not None and not disk.is_file():
                continue
        out.append(row)
    for extra in _discover_extra_reports():
        if extra[1] in seen_paths:
            continue
        seen_paths.add(extra[1])
        out.append(extra)
    return out


def _disk_path(http_path: str) -> Path | None:
    p = http_path.split("#", 1)[0].strip().lstrip("/")
    if not p:
        return None
    if p.startswith("runs/"):
        return OUT / p
    if p.startswith("week/"):
        rel = p[len("week/") :]
        return OUT / "ops" / "template" / "WEEK" / "reports" / rel
    if p.startswith("flash/"):
        rel = p[len("flash/") :]
        wk = OUT / "ops" / "template" / "WEEK" / "reports" / rel
        if wk.is_file():
            return wk
        return OUT / "ops" / "template" / "FLASH" / "reports" / rel
    if p == COMMAND_MENU_HTTP_PATH:
        return OUT / "ops" / COMMAND_MENU_HTTP_PATH
    return REPORTS / p


def _discover_extra_reports() -> list[tuple[str, str, str, str]]:
    """reports/*.html 其餘（跳過衝突副本）。"""
    known = {r[1].split("#", 1)[0] for r in _HTTP_REPORT_ROWS}
    found: list[tuple[str, str, str, str]] = []
    for p in sorted(REPORTS.glob("*.html")):
        if "conflict" in p.name.lower():
            continue
        if p.name in known:
            continue
        found.append(
            (f"disc_{p.stem.lower()}", p.name, p.stem, "其他"),
        )
    return found


def reports_http_catalog() -> dict:
    base = reports_http_base()
    pages = [
        {
            "id": k,
            "label": lab,
            "group": grp,
            "path": path,
            "url": f"{base}/{path.lstrip('/')}",
        }
        for k, path, lab, grp in iter_http_report_rows(skip_missing_files=False)
    ]
    return {
        "ok": True,
        "port": reports_http_port(),
        "base": base,
        "post_ops_run": f"{base}/v1/ops/run",
        "pages": pages,
    }


def _http_href(path: str) -> str:
    p = path.strip()
    if p.startswith("reports/"):
        p = p[len("reports/") :]
    return p


def render_ops_reports_panel() -> str:
    """OPS #ops-reports｜所有報表連結（http 根路徑）。"""
    base = reports_http_base()
    by_group: dict[str, list[str]] = {}
    for _id, path, lab, group in iter_http_report_rows():
        hp = _http_href(path)
        frag = ""
        if "#" in hp:
            hp, frag = hp.split("#", 1)
            frag = "#" + frag
        card = (
            f'<a class="ops-rep-card" href="/{html.escape(hp, quote=True)}'
            f'{html.escape(frag, quote=True)}">'
            f"<b>{html.escape(lab)}</b>"
            f'<span class="meta">{html.escape(_http_href(path))}</span></a>'
        )
        by_group.setdefault(group, []).append(card)
    group_order = ("OPS", "主控", "產線", "市場", "全景", "其他")
    blocks: list[str] = []
    for g in group_order:
        cards = by_group.pop(g, None)
        if not cards:
            continue
        blocks.append(
            f'<div class="ops-rep-group"><h3 class="ops-rep-group-h">{html.escape(g)}</h3>'
            f'<div class="ops-rep-grid">{"".join(cards)}</div></div>'
        )
    for g, cards in sorted(by_group.items()):
        blocks.append(
            f'<div class="ops-rep-group"><h3 class="ops-rep-group-h">{html.escape(g)}</h3>'
            f'<div class="ops-rep-grid">{"".join(cards)}</div></div>'
        )
    return f"""
<section id="ops-reports" aria-label="報表與市場研究">
<h2 class="ops-sec-h">報表（本機 HTTP）</h2>
<p class="meta ops-http-hint">用 <code>./weekMaker.sh</code> 或
<code>python3 ops/system/reports_local_http.py</code> 起服務
（常見埠 {reports_http_port()}）｜
<a href="{html.escape(base + '/OPS_CONSOLE.html')}">{html.escape(base)}/</a>
｜口令執行 <code>POST /v1/ops/run</code>
｜目錄 API <code>/v1/reports/catalog</code></p>
{"".join(blocks)}
</section>
""".strip()


def ops_reports_panel_css() -> str:
    return """
#ops-reports{margin:0 0 1.25rem}
.ops-http-hint{margin:0 0 10px;line-height:1.45}
.ops-rep-group{margin:0 0 14px}
.ops-rep-group-h{font-size:14px;font-weight:800;color:#143;margin:0 0 6px}
.ops-rep-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(11rem,1fr));gap:8px}
.ops-rep-card{display:block;padding:10px 12px;border:1px solid #c5d0dc;border-radius:8px;
background:#f8fafc;text-decoration:none;color:inherit}
.ops-rep-card:hover{border-color:#6a9fd4;background:#fff}
.ops-rep-card b{display:block;font-size:14px;color:#143;margin:0 0 4px}
.ops-rep-card .meta{font-size:11px;color:#5a6672;word-break:break-all}
""".strip()


def reports_http_nav_bar(*, extra_class: str = "") -> str:
    cls = f"wl-reports-nav {extra_class}".strip()
    parts = [f'<p class="{html.escape(cls)}">']
    for i, (_id, path, lab, _g) in enumerate(iter_http_report_rows()):
        if i:
            parts.append(" · ")
        hp = _http_href(path)
        parts.append(f'<a href="/{html.escape(hp, quote=True)}">{html.escape(lab)}</a>')
    parts.append("</p>")
    return "".join(parts)


def reports_http_fixup_script() -> str:
    """reports-http：碟上 reports/…｜../ops/… href → 根路徑（/OPS_CONSOLE.html、/week/…）。"""
    return r"""<script>
(function(){
  if (location.protocol !== 'http:' && location.protocol !== 'https:') return;
  function fix(h){
    if(!h||h.indexOf(':')>=0) return h;
    var frag='';
    if(h.indexOf('#')>=0){ frag=h.slice(h.indexOf('#')); h=h.slice(0,h.indexOf('#')); }
    var p=h.replace(/^\.\//,'');
    if(p.charAt(0)==='/') p=p.slice(1);
    while(p.indexOf('../')===0) p=p.replace(/^\.\.\//,'');
    if(p.indexOf('reports/')===0) p=p.slice(8);
    if(p.indexOf('ops/template/WEEK/reports/')===0)
      p='week/'+p.slice(28);
    else if(p.indexOf('ops/template/FLASH/reports/')===0)
      p='flash/'+p.slice(28);
    if(p.indexOf('LIFECYCLE')>=0 && p.indexOf('week/')<0 && p.indexOf('flash/')<0)
      p='week/LIFECYCLE.html';
    if(p.indexOf('OPS_CONSOLE')>=0){
      var q=p.indexOf('#');
      p='OPS_CONSOLE.html'+(q>=0?p.slice(q):'');
    }
    if(!p) return h+frag;
    return '/'+p+frag;
  }
  document.querySelectorAll('a[href]').forEach(function(a){
    var h=a.getAttribute('href')||'';
    if(!h||h.indexOf(':')>=0) return;
    if(h.charAt(0)==='#') return;
    var n=fix(h);
    if(n!==h) a.setAttribute('href',n);
  });
})();
</script>"""


def reports_http_page_tail() -> str:
    """併入 reports/ 下 HTML 頁尾（HTTP 連結修正）。"""
    return reports_http_fixup_script()