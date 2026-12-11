#!/usr/bin/env python3
"""O25 本機 HTTP：reports/ + goods/ 媒體（預設僅 127.0.0.1；可 --lan 區網）。

  python3 ops/system/reports_local_http.py
  python3 ops/system/reports_local_http.py --lan
  python3 ops/system/reports_local_http.py --stop

  week OUT（MBP）：http://127.0.0.1:9038/week/LIFECYCLE.html（預設埠 9038；deploy／Mini＝9238）
  flash OUT：http://127.0.0.1:8765/flash/LIFECYCLE.html
  http://…/COMMAND_MENU.html  （碟上 ops/COMMAND_MENU.html）
  http://…/RESOURCE_MINISTER.html  （reports/）
  http://…/PIPELINE_STATUS.html｜PRODUCT_STATUS.html
  http://…/goods/week/<slug>/audio/…mp3
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from _paths import OUT  # noqa: E402

_WEEK_CATALOG = OUT / "ops" / "template" / "WEEK" / "WEEK_CATALOG.json"
_WEEKMAKER_CONFIG = OUT / "ops" / "template" / "WEEK" / "weekMaker.config.json"


def _is_week_out() -> bool:
    return _WEEK_CATALOG.is_file()


def load_weekmaker_config() -> dict:
    if not _WEEKMAKER_CONFIG.is_file():
        return {}
    try:
        raw = json.loads(_WEEKMAKER_CONFIG.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return raw if isinstance(raw, dict) else {}


def apply_weekmaker_config_env(cfg: dict | None = None) -> dict:
    """寫入 WORLDLENS_* 埠 env（與 weekMaker.config 一致）。"""
    data = cfg if isinstance(cfg, dict) else load_weekmaker_config()
    rp = data.get("reports_http_port")
    if rp is not None and str(rp).strip().isdigit():
        os.environ["WORLDLENS_REPORTS_HTTP_PORT"] = str(int(rp))
    o25 = data.get("o25_port")
    if o25 is not None and str(o25).strip().isdigit():
        os.environ["WORLDLENS_O25_EXEC_PORT"] = str(int(o25))
    return data


def prefer_reports_http_open() -> bool:
    """week OUT 預設與 weekMaker.config 的 http 一致（缺檔視為 True）。"""
    if not _is_week_out():
        return False
    cfg = load_weekmaker_config()
    if "http" in cfg:
        return bool(cfg.get("http"))
    return True


def _default_lifecycle_http() -> str:
    return "week/LIFECYCLE.html" if _is_week_out() else "flash/LIFECYCLE.html"


def _default_reports_port() -> int:
    raw = (os.environ.get("WORLDLENS_REPORTS_HTTP_PORT") or "").strip()
    if raw.isdigit():
        return int(raw)
    return 9038 if _is_week_out() else 8765


DEFAULT_PORT = _default_reports_port()
DEFAULT_BIND = os.environ.get("WORLDLENS_REPORTS_HTTP_BIND", "127.0.0.1").strip()
_REPORTS = OUT / "reports"
_WEEK_REPORTS = OUT / "ops" / "template" / "WEEK" / "reports"
_FLASH_REPORTS = OUT / "ops" / "template" / "FLASH" / "reports"
_GOODS = OUT / "goods"
_RUNS = OUT / "runs"
_ASSETS = OUT / "ops" / "assets"
_COMMAND_MENU = OUT / "ops" / "COMMAND_MENU.html"
_PID_FILE = OUT / "runs" / "reports_http.pid"
_HEALTH_PATH = "/_worldlens/reports_health"
_STOP_ALL_PATH = "/_worldlens/o25_http_stop"


class ReportsHandler(SimpleHTTPRequestHandler):
    """reports 根檔 + COMMAND_MENU + /goods/ + /ops/assets/（禁 path traversal）。"""

    # text/plain 等無 charset 時瀏覽器常當 Latin-1 → 中文亂碼（檔本身是 UTF-8）
    _CHARSET_TYPES = (
        "text/",
        "application/json",
        "application/javascript",
        "application/xml",
        "image/svg+xml",
    )

    def guess_type(self, path: str) -> str:  # noqa: D401
        ctype = super().guess_type(path)
        if not ctype or "charset=" in ctype.lower():
            return ctype
        if any(ctype.startswith(p) or ctype == p.rstrip("/") for p in self._CHARSET_TYPES):
            return f"{ctype}; charset=utf-8"
        return ctype

    def end_headers(self) -> None:
        # 全站禁瀏覽器快取（LIFECYCLE／JSON／goods plate／mp4 同名覆寫必見新檔）
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def do_GET(self) -> None:
        clean = unquote(urlparse(self.path).path)
        if clean.rstrip("/") == _HEALTH_PATH:
            body = json.dumps({"out": OUT.name}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if clean == "/v1/reports/catalog":
            try:
                sys.path.insert(0, str(OUT / "ops" / "system"))
                from reports_http_pages import reports_http_catalog  # noqa: WPS433

                body = json.dumps(
                    reports_http_catalog(), ensure_ascii=False
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except Exception as exc:  # noqa: BLE001
                body = json.dumps(
                    {"ok": False, "error": str(exc)}, ensure_ascii=False
                ).encode("utf-8")
                self.send_response(500)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            return
        if clean.startswith("/reports/"):
            inner = clean[len("/reports/") :].lstrip("/") or _default_lifecycle_http()
            loc = "/" + inner
            self.send_response(302)
            self.send_header("Location", loc)
            self.end_headers()
            return
        return super().do_GET()

    def do_POST(self) -> None:  # noqa: N802
        clean = unquote(urlparse(self.path).path)
        if clean.rstrip("/") != _STOP_ALL_PATH:
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            data = json.loads(raw.decode("utf-8"))
        except (json.JSONDecodeError, ValueError):
            data = {}
        if data.get("confirm") is not True:
            self.send_error(400)
            return
        from o25_local_exec import stop_o25_exec  # noqa: WPS433

        o25_ok = stop_o25_exec()
        body = json.dumps(
            {"ok": True, "o25_exec": o25_ok, "reports_http": "stopping"},
            ensure_ascii=False,
        ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

        def _stop_self() -> None:
            time.sleep(0.25)
            stop_reports_http()

        threading.Thread(target=_stop_self, daemon=True).start()

    def log_message(self, fmt: str, *args: object) -> None:
        if os.environ.get("WORLDLENS_REPORTS_HTTP_LOG") == "1":
            super().log_message(fmt, *args)

    def _safe_under(self, root: Path, rel: str) -> Path | None:
        if not rel or ".." in rel.split("/"):
            return None
        target = (root / rel).resolve()
        root_r = root.resolve()
        try:
            target.relative_to(root_r)
        except ValueError:
            return None
        return target

    def translate_path(self, path: str) -> str:
        clean = unquote(urlparse(path).path)
        if clean.startswith("/goods/"):
            rel = clean[len("/goods/") :].lstrip("/")
            p = self._safe_under(_GOODS, rel)
            return str(p) if p else str(_REPORTS / ".forbidden")
        if clean.startswith("/ops/assets/"):
            rel = clean[len("/ops/assets/") :].lstrip("/")
            p = self._safe_under(_ASSETS, rel)
            return str(p) if p else str(_REPORTS / ".forbidden")
        rel = clean.lstrip("/") or _default_lifecycle_http()
        # 碟上路徑常寫 reports/Foo.html；HTTP 根即 reports/ 目錄，勿重複前綴
        if rel.startswith("reports/"):
            rel = rel[len("reports/") :].lstrip("/") or _default_lifecycle_http()
        if rel.rstrip("/") == "COMMAND_MENU.html" and _COMMAND_MENU.is_file():
            return str(_COMMAND_MENU.resolve())
        if rel.startswith("week/"):
            inner = rel[len("week/") :]
            p = self._safe_under(_WEEK_REPORTS, inner)
            return str(p) if p else str(_REPORTS / ".forbidden")
        if rel.startswith("flash/"):
            inner = rel[len("flash/") :]
            p = self._safe_under(_WEEK_REPORTS, inner)
            if p and p.is_file():
                return str(p)
            p = self._safe_under(_FLASH_REPORTS, inner)
            return str(p) if p else str(_REPORTS / ".forbidden")
        if rel.startswith("runs/"):
            inner = rel[len("runs/") :]
            p = self._safe_under(_RUNS, inner)
            return str(p) if p else str(_REPORTS / ".forbidden")
        p = self._safe_under(_REPORTS, rel)
        return str(p) if p else str(_REPORTS / ".forbidden")


def _validate_bind(host: str) -> str:
    host = host.strip()
    try:
        socket.inet_aton(host)
    except OSError as exc:
        raise ValueError(f"無效 bind: {host!r}") from exc
    return host


def _lan_ipv4() -> str | None:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
    except OSError:
        return None


def _emit_urls(
    *, bind_host: str, port: int, path: str | None = None
) -> None:
    if not path:
        path = _default_lifecycle_http()
    local = f"http://127.0.0.1:{port}/{path}"
    print(local, flush=True)
    if bind_host not in ("127.0.0.1", "::1"):
        ip = _lan_ipv4()
        if ip:
            print(f"http://{ip}:{port}/{path}  （區網他機）", flush=True)
        print(
            "⚠ reports-http 已對外監聽：reports／goods／ops/assets 同網段可讀｜用完 --stop",
            flush=True,
        )


def _port_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.35):
            return True
    except OSError:
        return False


def _read_pid() -> int | None:
    if not _PID_FILE.is_file():
        return None
    try:
        return int(_PID_FILE.read_text(encoding="utf-8").strip())
    except (ValueError, OSError):
        return None


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def stop_reports_http() -> bool:
    pid = _read_pid()
    if pid and _pid_alive(pid):
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
        for _ in range(30):
            if not _pid_alive(pid):
                break
            time.sleep(0.1)
    if _PID_FILE.is_file():
        try:
            _PID_FILE.unlink()
        except OSError:
            pass
    return not _port_open("127.0.0.1", DEFAULT_PORT)


def run_foreground(*, port: int = DEFAULT_PORT, bind_host: str = DEFAULT_BIND) -> int:
    bind_host = _validate_bind(bind_host)
    if not _REPORTS.is_dir():
        print(f"FAIL reports 不存在: {_REPORTS}", file=sys.stderr)
        return 2
    httpd = ThreadingHTTPServer((bind_host, port), ReportsHandler)
    _PID_FILE.parent.mkdir(parents=True, exist_ok=True)
    _PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    print(
        f"reports-http {bind_host}:{port} pid={os.getpid()} "
        f"(reports + COMMAND_MENU + /goods/ + /ops/assets/)",
        flush=True,
    )
    if bind_host != "127.0.0.1":
        _emit_urls(bind_host=bind_host, port=port)
    try:
        httpd.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        if _PID_FILE.is_file():
            try:
                _PID_FILE.unlink()
            except OSError:
                pass
    return 0


def open_report_in_browser(
    page: str,
    *,
    browser: str = "Opera",
    lan: bool = False,
    prefer_http: bool = False,
    fallback: Path | None = None,
    log_label: str = "report",
) -> None:
    """預設 file:// fallback；prefer_http 或 lan 才起 reports-http（week 常 9038）。"""
    page = (page or "").lstrip("/")
    if not page and fallback is None:
        return
    url = ""
    if prefer_http or lan:
        try:
            bind = "0.0.0.0" if lan else "127.0.0.1"
            base = spawn_if_needed(bind_host=bind)
            url = f"{base}/{page}" if page else ""
            if url:
                print(f"{log_label} http: {url}", flush=True)
            if lan and page:
                _emit_urls(bind_host=bind, port=DEFAULT_PORT, path=page)
        except Exception as exc:
            print(f"[{log_label}] http 未起: {exc}", file=sys.stderr)
    open_target = url
    if not open_target and fallback is not None and fallback.is_file():
        open_target = str(fallback.resolve())
        print(f"{log_label} file: {open_target}", flush=True)
    if not open_target:
        return
    if sys.platform == "darwin":
        subprocess.run(["open", "-a", browser, open_target], check=False)
    else:
        subprocess.run(["open", open_target], check=False)


def _reports_health_out(base: str) -> str:
    try:
        import urllib.request

        with urllib.request.urlopen(f"{base}{_HEALTH_PATH}", timeout=0.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return str((data or {}).get("out") or "")
    except Exception:  # noqa: BLE001
        return ""


def spawn_if_needed(*, port: int = DEFAULT_PORT, bind_host: str = DEFAULT_BIND) -> str:
    bind_host = _validate_bind(bind_host)
    base = f"http://127.0.0.1:{port}"
    if _port_open("127.0.0.1", port):
        health_out = _reports_health_out(base)
        if health_out and health_out != OUT.name:
            raise RuntimeError(
                f"reports-http 埠 {port} 被其他 out={health_out!r} 佔用｜"
                f"本 OUT={OUT.name}｜請換 WORLDLENS_REPORTS_HTTP_PORT／"
                "python3 ops/system/reports_local_http.py --stop 後重試"
            )
        if not health_out:
            raise RuntimeError(
                f"reports-http 埠 {port} 已在用但無法辨識 OUT｜"
                "請 python3 ops/system/reports_local_http.py --stop 後重試"
            )
        if bind_host != "127.0.0.1":
            print(
                f"[reports-http] 埠 {port} 已在用；要區網請先 "
                "python3 ops/system/reports_local_http.py --stop 再 --lan",
                file=sys.stderr,
                flush=True,
            )
        return base
    script = Path(__file__).resolve()
    env = os.environ.copy()
    env["WORLDLENS_REPORTS_HTTP_PORT"] = str(port)
    env["WORLDLENS_REPORTS_HTTP_BIND"] = bind_host
    subprocess.Popen(
        [
            sys.executable,
            str(script),
            "--foreground",
            "--bind",
            bind_host,
        ],
        cwd=str(OUT),
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    for _ in range(80):
        if _port_open("127.0.0.1", port):
            return base
        time.sleep(0.1)
    raise RuntimeError(f"reports-http {bind_host}:{port} 未起來")


def main() -> int:
    ap = argparse.ArgumentParser(description="O25 reports + goods 本機 HTTP")
    ap.add_argument("--foreground", action="store_true", help="目前行程 serve")
    ap.add_argument("--stop", action="store_true", help="停 runs/reports_http.pid")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument(
        "--bind",
        default=DEFAULT_BIND,
        metavar="HOST",
        help="監聽位址（預設 127.0.0.1；區網用 0.0.0.0 或 --lan）",
    )
    ap.add_argument(
        "--lan",
        action="store_true",
        help="等同 --bind 0.0.0.0（同 Wi‑Fi／區網他機可連）",
    )
    args = ap.parse_args()
    bind_host = "0.0.0.0" if args.lan else args.bind
    try:
        bind_host = _validate_bind(bind_host)
    except ValueError as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 2
    if args.stop:
        stop_reports_http()
        print("OK reports-http stopped", flush=True)
        return 0
    if args.foreground:
        return run_foreground(port=args.port, bind_host=bind_host)
    spawn_if_needed(port=args.port, bind_host=bind_host)
    _emit_urls(bind_host=bind_host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())