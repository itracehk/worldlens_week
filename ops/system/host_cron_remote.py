#!/usr/bin/env python3
"""在遠端主機執行 OUT 內 cron 腳本（讀 HOST_CATALOG.remote）。

用法：
  python3 ops/system/host_cron_remote.py --host-id <uuid> -- \\
    /bin/bash ops/cron/cron_flash_full_auto_on.sh
  python3 ops/system/host_cron_remote.py --display-name MBP2016 -- \\
    /bin/bash ops/cron/cron_flash_full_auto_off.sh
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from typing import Any

from _paths import OUT  # noqa: E402
from host_registry import build_fleet_view, host_record, load_db  # noqa: E402


def _find_host(*, host_id: str | None, display: str | None) -> tuple[str, dict[str, Any]]:
    data = load_db()
    hosts = data.get("hosts") if isinstance(data.get("hosts"), dict) else {}
    if host_id:
        rec = host_record(host_id.strip())
        if rec:
            return host_id.strip(), rec
        raise SystemExit(f"無 host_id={host_id}")
    if display:
        d = display.strip().lower()
        for hid in hosts:
            rec = host_record(str(hid))
            if not rec:
                continue
            names = (
                str(rec.get("display_name") or ""),
                str(rec.get("hostname") or ""),
            )
            if any(d in n.lower() or n.lower().startswith(d) for n in names if n):
                return str(hid), rec
        raise SystemExit(f"無 display 匹配：{display}")
    raise SystemExit("須 --host-id 或 --display-name")


def _ssh_argv(rec: dict[str, Any]) -> list[str]:
    remote = rec.get("remote") if isinstance(rec.get("remote"), dict) else {}
    alias = str(remote.get("ssh_alias") or "").strip()
    target = str(remote.get("ssh_target") or "").strip()
    base = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20"]
    if alias:
        return base + [alias]
    if target:
        return base + [target]
    ip = str(rec.get("ip_primary") or "").strip()
    user = (
        str(remote.get("ssh_user") or "").strip()
        or str(rec.get("username") or "").strip()
    )
    if ip and user:
        return base + [f"{user}@{ip}"]
    if ip:
        return base + [ip]
    wh = str(rec.get("worldlens_host") or "").upper()
    hn = str(rec.get("hostname") or "").lower()
    if wh in ("MINI", "MINI_2014", "B", "PROD") or "mini" in hn:
        return base + ["MINI_2014"]
    raise SystemExit(
        "遠端主機缺 remote（ops/host/local/<hostname>/host_remote.json→register）或 ip_primary"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="SSH 執行遠端 OUT cron 腳本")
    ap.add_argument("--host-id", help="HOST_CATALOG host_id")
    ap.add_argument("--display-name", help="display_name 模糊匹配")
    ap.add_argument("--list", action="store_true", help="列庫內可遠端主機")
    ap.add_argument("remote_cmd", nargs=argparse.REMAINDER, help="遠端命令（前加 --）")
    args = ap.parse_args()

    if args.list:
        fleet = build_fleet_view()
        for h in fleet.get("hosts") or []:
            if not isinstance(h, dict):
                continue
            r = h.get("remote") if isinstance(h.get("remote"), dict) else {}
            flag = "ssh" if r.get("ssh_alias") or r.get("ssh_target") else "—"
            print(
                f"{h.get('host_id')}\t{h.get('host')}\t{h.get('ip_primary')}\t"
                f"{h.get('username')}\tremote={flag}"
            )
        return 0

    if not args.remote_cmd or args.remote_cmd[0] == "--":
        args.remote_cmd = [x for x in args.remote_cmd if x != "--"]
    if not args.remote_cmd:
        ap.error("須遠端命令，例：-- /bin/bash ops/cron/cron_flash_full_auto_on.sh")

    hid, rec = _find_host(host_id=args.host_id, display=args.display_name)
    out_root = str(rec.get("out_root") or "").strip()
    if not out_root:
        raise SystemExit(f"host {hid} 缺 out_root（請在該機 register 一次）")

    inner = " ".join(
        f"'{p}'" if " " in p and not p.startswith("'") else p for p in args.remote_cmd
    )
    shell = (
        f'cd "{out_root}" && export OUT_ROOT="$(pwd -L)" && exec {inner}'
    )
    argv = _ssh_argv(rec) + [shell]
    print(f"REMOTE host_id={hid} → {' '.join(argv[:3])}…", flush=True)
    return subprocess.call(argv, cwd=str(OUT))


if __name__ == "__main__":
    raise SystemExit(main())