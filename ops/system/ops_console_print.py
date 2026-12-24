#!/usr/bin/env python3
"""OPS 合併控制台（硬｜2026-11-30）：出貨節奏 + 資源大臣 單頁。

正本：reports/OPS_CONSOLE.html（8765）
舊址 PIPELINE_STATUS.html / RESOURCE_MINISTER.html ＝ redirect → #ops-pipeline / #ops-minister
"""
from __future__ import annotations

import html
from pathlib import Path
from typing import Any

from _paths import OUT  # noqa: E402
from reports_http_nav import (  # noqa: E402
    nav_bar,
    nav_bar_css,
    ops_section_nav,
    peer_corner_css,
    peer_corner_link,
    reports_http_nav_fixup_script,
)
from reports_http_pages import (  # noqa: E402
    ops_reports_panel_css,
    render_ops_reports_panel,
    reports_http_port,
)
from video_ui_labels import O25_PAGE_TITLE  # noqa: E402
from reports_layout import (  # noqa: E402
    OPS_CONSOLE,
    OPS_CONSOLE_REL,
    PIPELINE_STATUS,
    PIPELINE_STATUS_REL,
    RESOURCE_MINISTER,
)

_OPS_CONSOLE_CSS = """
.ops-sec-h{font-size:1.15rem;margin:1.5rem 0 .6rem;font-weight:800;color:#143}
#ops-pipeline{margin:0 0 .5rem}
#ops-minister,#ops-commands{width:100%;max-width:100%}
.ops-console-lede{color:#555;font-size:13px;margin:.25rem 0 1rem}
"""


def write_ops_console_redirect_stubs() -> None:
    for dest, anchor, title in (
        (PIPELINE_STATUS, "ops-pipeline", "出貨節奏"),
        (RESOURCE_MINISTER, "ops-minister", "資源大臣"),
    ):
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(
            "<!DOCTYPE html>\n"
            '<html lang="zh-Hant"><head>\n'
            '<meta charset="utf-8"/>\n'
            f'<meta http-equiv="refresh" content="0;url=OPS_CONSOLE.html#{anchor}"/>\n'
            '<meta name="viewport" content="width=device-width,initial-scale=1"/>\n'
            f"<title>{html.escape(title)}（已併入 OPS）</title>\n"
            "</head><body>\n"
            f'<p>已併入 <a href="OPS_CONSOLE.html#{anchor}">OPS 控制台</a>。</p>\n'
            "</body></html>\n",
            encoding="utf-8",
        )


def write_ops_console_html(
    snap: dict[str, Any],
    agg: dict[str, Any],
    dep: dict[str, Any] | None,
    *,
    online_report: dict[str, Any] | None = None,
    public_url: str | None = None,
    path: Path | None = None,
) -> Path:
    from pipeline_status_print import (  # noqa: WPS433
        _day_pager_js,
        _ensure_ship_days,
        _fmt_ts_clear,
        _pipeline_live_sync_js,
        _status_page_css,
        render_factory_panel_html,
        render_product_health_html,
        write_pipeline_meta,
    )
    from command_menu_print import (  # noqa: WPS433
        load_commands,
        ops_commands_section_css,
        render_ops_menu_embed,
    )
    from resource_minister import render_minister_section_html  # noqa: WPS433

    out = path or OPS_CONSOLE
    gen = _fmt_ts_clear(str(snap.get("report_generated_at") or ""))
    ship_days = _ensure_ship_days(snap)
    online_bit = "已刷新" if online_report and online_report.get("ok") else (
        "跳過" if online_report is None else "有警告"
    )
    machine_board = render_factory_panel_html(snap, gen=gen, online_bit=online_bit)
    product_health = render_product_health_html(
        ship_days, snap=snap, online_report=online_report
    )
    minister_block = render_minister_section_html(agg, dep)
    ops_commands = render_ops_menu_embed(load_commands())
    ops_reports = render_ops_reports_panel()
    section_nav = ops_section_nav(anchor="ops_console")
    rep_port = reports_http_port()
    gen_raw = str(snap.get("report_generated_at") or "").strip()
    gen_attr = html.escape(gen_raw, quote=True)
    foot = ""
    body = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>OPS</title>
<style>
{_status_page_css()}
{_OPS_CONSOLE_CSS}
{nav_bar_css()}
{peer_corner_css()}
{ops_commands_section_css()}
{ops_reports_panel_css()}
</style>
</head>
<body data-pipeline-generated="{gen_attr}" data-reports-http-port="{rep_port}">
{peer_corner_link(anchor="ops_console")}
<header class="report-head wl-page-head" aria-label="OPS 控制台">
  <h1 class="report-h1">OPS</h1>
  <p class="ops-console-lede">報表索引含 <b>市場｜逐片 YT 成效</b>｜主控＝{html.escape(O25_PAGE_TITLE)}（<code>./weekMaker.sh</code>）</p>
  {section_nav}
  {nav_bar(anchor="ops_console")}
</header>
{ops_reports}
<section id="ops-pipeline" aria-label="出貨節奏">
  <h2 class="ops-sec-h">出貨節奏</h2>
  {machine_board}
  {product_health}
</section>
{minister_block}
{ops_commands}
{foot}
{_day_pager_js()}
{_pipeline_live_sync_js()}
{reports_http_nav_fixup_script()}
</body>
</html>
"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body, encoding="utf-8")
    write_pipeline_meta(snap)
    write_ops_console_redirect_stubs()
    return out


def refresh_ops_console(
    *,
    snap: dict[str, Any] | None = None,
    minister_agg: dict[str, Any] | None = None,
    minister_dep: dict[str, Any] | None = None,
    online_report: dict[str, Any] | None = None,
    public_url: str | None = None,
    quiet: bool = False,
) -> Path:
    from pipeline_status_print import _load, build_snapshot  # noqa: WPS433
    from resource_minister import build_minister_ui, compute_dependency, load_ledger  # noqa: WPS433

    if snap is None:
        snap = build_snapshot(_load())
    if minister_agg is None:
        minister_agg, minister_dep = build_minister_ui(today_only=True)
    elif minister_dep is None:
        minister_dep = compute_dependency(minister_agg, load_ledger())
    path = write_ops_console_html(
        snap,
        minister_agg,
        minister_dep,
        online_report=online_report,
        public_url=public_url,
    )
    if not quiet:
        print(f"wrote {OPS_CONSOLE_REL}（+ pipeline/minister redirect stubs）", flush=True)
    return path


def open_ops_console_in_browser(
    *,
    browser: str | None = None,
    http: bool | None = None,
    lan: bool = False,
    fragment: str = "",
) -> None:
    from reports_local_http import (  # noqa: WPS433
        apply_weekmaker_config_env,
        load_weekmaker_config,
        open_report_in_browser,
        prefer_reports_http_open,
    )

    cfg = apply_weekmaker_config_env()
    prefer = lan or bool(http) or (prefer_reports_http_open() if http is None else bool(http))
    name = (browser or cfg.get("browser") or "Opera").strip()
    page = "OPS_CONSOLE.html"
    frag = (fragment or "").strip().lstrip("#")
    if frag:
        page = f"{page}#{frag}"
    from reports_layout import OPS_CONSOLE  # noqa: WPS433

    open_report_in_browser(
        page,
        browser=name,
        lan=lan,
        prefer_http=prefer,
        fallback=OPS_CONSOLE,
        log_label="ops",
    )


if __name__ == "__main__":
    import argparse as _ap

    _cli = _ap.ArgumentParser(description="OPS 控制台 HTML")
    _cli.add_argument("--open", action="store_true", help="外開 OPS（預設 week＝reports-http）")
    _cli.add_argument("--http", action="store_true", help="強制 http（覆寫 config）")
    _cli.add_argument("--no-http", action="store_true", help="改 file://")
    _cli.add_argument("--lan", action="store_true", help="reports-http 聽 0.0.0.0")
    _cli.add_argument("--browser", default=None, help="macOS 瀏覽器 App")
    _cli.add_argument(
        "--fragment",
        default="",
        help="頁內錨（例 ops-commands）",
    )
    _args = _cli.parse_args()
    refresh_ops_console()
    if _args.open:
        http_flag: bool | None = False if _args.no_http else (True if _args.http else None)
        open_ops_console_in_browser(
            browser=_args.browser,
            http=http_flag,
            lan=bool(_args.lan),
            fragment=_args.fragment,
        )