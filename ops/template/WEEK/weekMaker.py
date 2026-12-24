#!/usr/bin/env python3
"""week Maker 啟動器（O25）｜口令正本 weekMaker.sh（別名 maker／影片列表）。

實作：flash_lifecycle_print（庫／HTML 殼）
正本 HTML：ops/template/WEEK/reports/LIFECYCLE.html
設定：weekMaker.config.json

用法：
  ./weekMaker.sh
  ./weekMaker.sh --stop
  python3 ops/template/WEEK/weekMaker.py --launch
  python3 ops/template/WEEK/weekMaker.py --stop
  python3 ops/template/WEEK/weekMaker.py --open --http --browser Safari
  python3 ops/template/WEEK/flash_lifecycle_print.py   # 舊直呼（相容）
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
OPS = PKG.parents[1]
OUT = PKG.parents[2]
for p in (PKG, OPS, OPS / "system"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from video_ui_labels import O25_PAGE_TITLE  # noqa: E402
from flash_lifecycle_print import (  # noqa: E402
    build_report,
    render_html,
    write_lifecycle_artifacts as _write_lifecycle_artifacts_impl,
)
from flash_reports_layout import (  # noqa: E402
    LIFECYCLE_DATA as FLASH_LIFECYCLE_DATA,
    LIFECYCLE_DATA_REL as FLASH_LIFECYCLE_DATA_REL,
    LIFECYCLE_HTML as FLASH_LIFECYCLE,
    LIFECYCLE_HTTP,
    LIFECYCLE_REL as FLASH_LIFECYCLE_REL,
)

WEEKMAKER_CONFIG = PKG / "weekMaker.config.json"


def _o25_port_for_page() -> int:
    try:
        from o25_local_exec import default_o25_port  # noqa: WPS433

        return int(default_o25_port())
    except Exception:  # noqa: BLE001
        raw = (os.environ.get("WORLDLENS_O25_EXEC_PORT") or "").strip()
        return int(raw) if raw.isdigit() else 9037


def _flag_in_argv(flag: str) -> bool:
    return flag in sys.argv


def load_weekmaker_config(path: Path | None = None) -> dict[str, Any]:
    p = path or WEEKMAKER_CONFIG
    if not p.is_file():
        return {}
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return raw if isinstance(raw, dict) else {}


def apply_weekmaker_config_env(cfg: dict[str, Any]) -> None:
    o25 = cfg.get("o25_port")
    if o25 is not None and str(o25).strip().isdigit():
        os.environ["WORLDLENS_O25_EXEC_PORT"] = str(int(o25))
    rp = cfg.get("reports_http_port")
    if rp is not None and str(rp).strip().isdigit():
        os.environ["WORLDLENS_REPORTS_HTTP_PORT"] = str(int(rp))


def _reports_http_port() -> int:
    raw = (os.environ.get("WORLDLENS_REPORTS_HTTP_PORT") or "").strip()
    if raw.isdigit():
        return int(raw)
    return 9038 if (PKG / "WEEK_CATALOG.json").is_file() else 8765


def open_in_browser(app: str | None, target: str) -> None:
    name = (app or "Opera").strip()
    if name:
        subprocess.run(["open", "-a", name, target], check=False)
    else:
        subprocess.run(["open", target], check=False)


def stop_maker_sidecars() -> int:
    """停本 OUT 的 reports-http + o25-exec（埠見 weekMaker.config／env）。"""
    from o25_local_exec import stop_o25_exec  # noqa: WPS433
    from reports_local_http import stop_reports_http  # noqa: WPS433

    http_port = _reports_http_port()
    exec_port = _o25_port_for_page()
    ok_http = stop_reports_http()
    ok_o25 = stop_o25_exec()
    print(
        f"reports-http 埠 {http_port}: "
        f"{'已停' if ok_http else '仍佔用或未能確認'}",
        flush=True,
    )
    print(
        f"o25-exec 埠 {exec_port}: "
        f"{'已停' if ok_o25 else '仍佔用或未能確認'}",
        flush=True,
    )
    return 0 if ok_http and ok_o25 else 1


def _want_open_browser(args: argparse.Namespace, cfg: dict[str, Any]) -> bool:
    """啟動後外開瀏覽器：預設關；明示 --browser 或 config open_browser=true 才開。"""
    if _flag_in_argv("--browser"):
        return bool(str(getattr(args, "browser", "") or "").strip())
    if "open_browser" in cfg:
        return bool(cfg.get("open_browser"))
    return False


def _merge_launch_from_config(args: argparse.Namespace, cfg: dict[str, Any]) -> None:
    apply_weekmaker_config_env(cfg)
    args.open = True
    if not _flag_in_argv("--http"):
        args.http = bool(cfg.get("http", False))
    if not _flag_in_argv("--lan"):
        args.lan = bool(cfg.get("lan", False))
    if not _flag_in_argv("--no-sidecar"):
        args.no_sidecar = bool(cfg.get("no_sidecar", False))
    if not getattr(args, "browser", None):
        args.browser = str(cfg.get("browser") or "Opera")
    args._weekmaker_cfg = cfg  # noqa: SLF001 — launch 後段讀 open_browser


def write_lifecycle_data(data: dict[str, Any], *, quiet: bool = False) -> dict[str, Any]:
    """只寫側車 LIFECYCLE.data.json。"""
    _, snapshot, _ = render_html(data)
    FLASH_LIFECYCLE_DATA.parent.mkdir(parents=True, exist_ok=True)
    FLASH_LIFECYCLE_DATA.write_text(
        json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    if quiet:
        print(
            f"[o25] refreshed data {snapshot.get('generated_at', '')} "
            f"→ {FLASH_LIFECYCLE_DATA_REL}",
            flush=True,
        )
    else:
        print(f"wrote {FLASH_LIFECYCLE_DATA_REL}")
    return snapshot


def write_lifecycle_artifacts(data: dict[str, Any], *, quiet: bool = False) -> None:
    _write_lifecycle_artifacts_impl(data, quiet=quiet)


def main() -> int:
    ap = argparse.ArgumentParser(description=f"{O25_PAGE_TITLE}（O25）")
    ap.add_argument("--json", action="store_true")
    ap.add_argument(
        "--launch",
        action="store_true",
        help="讀 weekMaker.config.json 並開頁（weekMaker.sh 正本）",
    )
    ap.add_argument(
        "--stop",
        action="store_true",
        help="停 reports-http + o25-exec（不開頁、不刷新列表）",
    )
    ap.add_argument(
        "--ops",
        action="store_true",
        help="開 OPS 控制台（共用 weekMaker.config 的 reports-http）",
    )
    ap.add_argument(
        "--config",
        metavar="PATH",
        help="設定檔（預設 ops/template/WEEK/weekMaker.config.json）",
    )
    ap.add_argument(
        "--browser",
        metavar="APP",
        help="macOS 瀏覽器 App 名（例 Opera｜Safari｜Google Chrome）",
    )
    ap.add_argument(
        "--open",
        action="store_true",
        help="開 LIFECYCLE 頁（預設起 o25-exec；瀏覽器見 --browser）",
    )
    ap.add_argument(
        "--with-sidecar",
        action="store_true",
        help="同 --open 預設（相容舊旗標）",
    )
    ap.add_argument(
        "--no-sidecar",
        action="store_true",
        help="搭配 --open：不起 o25-exec（file 頁無法拉 data.json）",
    )
    ap.add_argument(
        "--write-html",
        action="store_true",
        help="重寫 LIFECYCLE.html 殼（改版 UI／JS 時；日常刷新用 flash_lifecycle_refresh）",
    )
    ap.add_argument(
        "--http",
        action="store_true",
        help="搭配 --open：另起 reports-http（8765）並用 http 外開",
    )
    ap.add_argument(
        "--lan",
        action="store_true",
        help="o25-exec／reports-http 監聽 0.0.0.0（搭配 --http 區網讀報表）",
    )
    ap.add_argument(
        "--open-file",
        action="store_true",
        help="同 --open（相容舊旗標）",
    )
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()
    env_cfg = (os.environ.get("WEEKMAKER_CONFIG") or "").strip()
    default_cfg = Path(env_cfg) if env_cfg else WEEKMAKER_CONFIG
    cfg_path = Path(args.config) if args.config else default_cfg
    if args.stop:
        apply_weekmaker_config_env(load_weekmaker_config(cfg_path))
        return stop_maker_sidecars()
    if args.ops:
        cfg = load_weekmaker_config(cfg_path) if cfg_path.is_file() else {}
        apply_weekmaker_config_env(cfg)
        try:
            sys.path.insert(0, str(OUT / "ops" / "system"))
            from ops_console_print import open_ops_console_in_browser, refresh_ops_console  # noqa: WPS433

            refresh_ops_console(quiet=True)
            http_cfg = bool(cfg.get("http", True)) if cfg else True
            open_ops_console_in_browser(
                browser=str(cfg.get("browser") or "Opera"),
                http=http_cfg,
                lan=bool(cfg.get("lan", False)),
            )
        except Exception as exc:
            print(f"[ops] 外開失敗: {exc}", file=sys.stderr)
            return 1
        return 0
    if args.launch:
        _merge_launch_from_config(args, load_weekmaker_config(cfg_path))
    elif cfg_path.is_file() and not args.config:
        apply_weekmaker_config_env(load_weekmaker_config(cfg_path))
    if args.with_sidecar:
        args.no_sidecar = False
    data = build_report()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    if not args.no_write:
        need_html = bool(
            args.write_html
            or args.open
            or args.open_file
            or not FLASH_LIFECYCLE.is_file()
        )
        if need_html:
            write_lifecycle_artifacts(data, quiet=False)
        else:
            write_lifecycle_data(data, quiet=False)
    if args.open or args.open_file:
        open_any = args.open or args.open_file
        url = ""
        want_sidecar = open_any and not args.no_sidecar
        bind = "0.0.0.0" if args.lan else "127.0.0.1"
        if args.lan:
            stop_maker_sidecars()
        if want_sidecar:
            try:
                from o25_local_exec import spawn_if_needed  # noqa: WPS433

                exec_port = _o25_port_for_page()
                spawn_if_needed(port=exec_port, bind_host=bind)
                print(
                    f"o25-exec 已就緒（埠 {exec_port}｜本機執行／K01／寫稿）",
                    flush=True,
                )
            except Exception as exc:
                print(f"[o25] exec 未起: {exc}", file=sys.stderr)
        if open_any and args.http:
            try:
                from reports_local_http import (  # noqa: WPS433
                    _emit_urls,
                    spawn_if_needed as spawn_reports_http,
                )

                http_port = _reports_http_port()
                base = spawn_reports_http(port=http_port, bind_host=bind)
                url = f"{base}/{LIFECYCLE_HTTP}"
                print(f"O25 http: {url}", flush=True)
                if args.lan:
                    _emit_urls(bind_host=bind, port=http_port)
            except Exception as exc:
                print(f"[o25] reports-http 未起: {exc}", file=sys.stderr)
        open_target = url or str(FLASH_LIFECYCLE.resolve())
        if not url:
            print(f"O25 file: {FLASH_LIFECYCLE_REL}", flush=True)
        cfg_for_open = getattr(args, "_weekmaker_cfg", None)
        if not isinstance(cfg_for_open, dict):
            cfg_for_open = load_weekmaker_config(cfg_path) if cfg_path.is_file() else {}
        if _want_open_browser(args, cfg_for_open):
            browser = getattr(args, "browser", None) or str(
                cfg_for_open.get("browser") or "Opera"
            )
            open_in_browser(browser, open_target)
        else:
            print(
                "未外開瀏覽器｜open_browser=false｜要開加 --browser Opera",
                flush=True,
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())