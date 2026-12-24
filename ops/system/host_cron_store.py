#!/usr/bin/env python3
"""各機 cron 設定目錄（正本 ops/host/<host_id>/）。

定時工作＝HOST_JOBS.conf；身份詳情＝host-detail.json。
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

from _paths import OUT  # noqa: E402
from host_jobs_conf import JOBS_CONF, jobs_conf_path, seed_jobs_conf  # noqa: E402
from host_registry import local_host_id  # noqa: E402

HOST_ID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I
)
LEGACY_CONFS = (
    "FLASH_WRITE_SCHEDULE.conf",
    "WEEK_PUBLISH_SCHEDULE.conf",
)


def _out_base(out_root: Path | None = None) -> Path:
    return Path(out_root) if out_root is not None else OUT


def _host_root(out_root: Path | None = None) -> Path:
    return _out_base(out_root) / "ops" / "host"


def _global_cron(out_root: Path | None = None) -> Path:
    return _out_base(out_root) / "ops" / "cron"


def rel_path_under_out(path: Path, root: Path) -> str:
    """OUT 邏輯路徑 vs 實路徑（symlink/Dropbox）時仍回傳 ops/… 相對字串。"""
    for base in (root, root.resolve()):
        for candidate in (path, path.resolve()):
            try:
                return str(candidate.relative_to(base))
            except ValueError:
                continue
    normalized = str(path).replace("\\", "/")
    for anchor in ("ops/host/", "ops/cron/"):
        idx = normalized.find(anchor)
        if idx >= 0:
            return normalized[idx:]
    return normalized


def validate_host_id(hid: str) -> str:
    h = (hid or "").strip()
    if not HOST_ID_RE.match(h):
        raise ValueError(f"host_id 須為 UUID（得 {hid!r}）")
    return h


def host_cron_dir(
    host_id: str, *, out_root: Path | None = None, mkdir: bool = False
) -> Path:
    hid = validate_host_id(host_id)
    d = _host_root(out_root) / hid
    if mkdir:
        d.mkdir(parents=True, exist_ok=True)
        (d / "snippets").mkdir(parents=True, exist_ok=True)
    return d


def local_host_cron_dir(*, out_root: Path | None = None, mkdir: bool = False) -> Path:
    return host_cron_dir(local_host_id(), out_root=out_root, mkdir=mkdir)


def ensure_host_cron_tree(
    host_id: str | None = None, *, out_root: Path | None = None
) -> Path:
    """缺則建目錄；HOST_JOBS.conf 自範本或舊雙 conf 合併。"""
    d = host_cron_dir(host_id or local_host_id(), out_root=out_root, mkdir=True)
    seed_jobs_conf(d)
    global_cron = _global_cron(out_root)
    for name in LEGACY_CONFS:
        dst = d / name
        src = global_cron / name
        if not dst.is_file() and src.is_file():
            shutil.copyfile(src, dst)
    readme = _host_root(out_root) / "README.md"
    if not readme.is_file():
        readme.write_text(
            "# 各機設定\n\n"
            "- `host-detail.json`：身份／cron 自報／網路（HOST_CATALOG 只留 status）\n"
            "- `HOST_JOBS.conf`：定時工作（`[job.*]`；含 flash 插件寫作／出版等）\n"
            "- `write.on`／`publish.off`：軟停旗\n"
            "- `snippets/*.crontab`：本機 crontab 片段\n",
            encoding="utf-8",
        )
    return d


def host_jobs_conf_path(host_id: str, *, out_root: Path | None = None) -> Path:
    d = host_cron_dir(host_id, out_root=out_root)
    if jobs_conf_path(d).is_file():
        return jobs_conf_path(d)
    return _global_cron(out_root) / JOBS_CONF


def write_conf_path(host_id: str, *, out_root: Path | None = None) -> Path:
    """寫作節奏：HOST_JOBS.conf（相容舊名）。"""
    d = ensure_host_cron_tree(host_id, out_root=out_root)
    if jobs_conf_path(d).is_file():
        return jobs_conf_path(d)
    return host_jobs_conf_path(host_id, out_root=out_root)


def publish_conf_path(host_id: str, *, out_root: Path | None = None) -> Path:
    """出版節奏：同一 HOST_JOBS.conf。"""
    return write_conf_path(host_id, out_root=out_root)


def write_on_path(host_id: str, *, out_root: Path | None = None) -> Path:
    return host_cron_dir(host_id, out_root=out_root) / "write.on"


def write_off_path(host_id: str, *, out_root: Path | None = None) -> Path:
    return host_cron_dir(host_id, out_root=out_root) / "write.off"


def publish_off_path(host_id: str, *, out_root: Path | None = None) -> Path:
    return host_cron_dir(host_id, out_root=out_root) / "publish.off"


def write_snippet_path(
    host_id: str, *, profile: str, out_root: Path | None = None
) -> Path:
    p = (profile or "mbp").lower()
    name = "mini_auto.crontab" if p == "mini" else "mbp_auto.crontab"
    return host_cron_dir(host_id, out_root=out_root) / "snippets" / name


def publish_snippet_path(
    host_id: str, *, profile: str, out_root: Path | None = None
) -> Path:
    p = (profile or "mbp").lower()
    name = "mini_publish.crontab" if p == "mini" else "mbp_publish.crontab"
    return host_cron_dir(host_id, out_root=out_root) / "snippets" / name


def rel_host_dir(host_id: str) -> str:
    return f"ops/host/{validate_host_id(host_id)}"


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="各機 cron 目錄")
    ap.add_argument("--ensure", action="store_true", help="建本機 ops/host/<host_id>")
    ap.add_argument("--host-id", default="", help="預設本機 host_id")
    ap.add_argument("--print-dir", action="store_true")
    args = ap.parse_args()
    hid = (args.host_id or "").strip() or local_host_id()
    if args.ensure:
        ensure_host_cron_tree(hid)
    if args.print_dir or args.ensure:
        d = host_cron_dir(hid)
        print(str(d))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())