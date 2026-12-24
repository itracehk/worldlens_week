#!/usr/bin/env python3
"""主機登記庫（正本 runs/HOST_CATALOG.json）。

各機自主：本機 `ops/host/local/<hostname>/host_id`（按機分槽）＋心跳寫庫。
產線管理只讀庫內紀錄；cron＝各機自報 `crontab -l` 摘要（不 SSH）。

用法：
  python3 ops/system/host_registry.py --register
  python3 ops/system/host_registry.py --list
  python3 ops/system/host_registry.py --fleet
"""
from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import os
import platform
import re
import secrets
import socket
import subprocess
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from _paths import OUT  # noqa: E402
from host_detail_store import (  # noqa: E402
    catalog_to_detail,
    compute_status,
    is_fat_catalog_entry,
    load_host_detail,
    merge_host_record,
    save_host_detail,
    slim_catalog_entry,
)

HOST_DB = OUT / "runs" / "HOST_CATALOG.json"
from host_local_store import (  # noqa: E402
    path_host_id,
    path_host_nickname,
    path_host_remote,
    path_host_token,
)
SCHEMA = "worldlens.host_catalog.v3.0"
NICKNAME_MAX = 64
CRON_RESCAN_SEC = 300
HOST_ID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
    re.I,
)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_ts(raw: str) -> datetime | None:
    s = (raw or "").strip()
    if not s:
        return None
    try:
        if s.endswith("Z"):
            return datetime.fromisoformat(s.replace("Z", "+00:00"))
        return datetime.fromisoformat(s)
    except ValueError:
        return None


def _age_minutes(ts: str, *, now: datetime | None = None) -> int | None:
    t0 = _parse_ts(ts)
    if not t0:
        return None
    now = now or datetime.now(timezone.utc)
    if t0.tzinfo is None:
        t0 = t0.replace(tzinfo=timezone.utc)
    return int((now - t0).total_seconds() // 60)


def _local_username() -> str:
    """本機登入帳（SSH user；不進 Dropbox）。"""
    try:
        return getpass.getuser().strip()
    except Exception:  # noqa: BLE001
        return (
            (os.environ.get("USER") or os.environ.get("LOGNAME") or "unknown").strip()
        )


def _load_local_remote() -> dict[str, Any]:
    fp = path_host_remote()
    if not fp.is_file():
        return {}
    try:
        data = json.loads(fp.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def _remote_for_register(*, username: str) -> dict[str, Any]:
    """合併本機 host_remote.json；缺 ssh_user 時補本機 username。"""
    remote = dict(_load_local_remote())
    remote.pop("_note", None)
    if username and not str(remote.get("ssh_user") or "").strip():
        remote["ssh_user"] = username
    return remote


def _cron_profile() -> str:
    wh = (os.environ.get("WORLDLENS_HOST") or "").strip().upper()
    if wh in ("MINI", "MINI_2014", "B", "PROD"):
        return "mini"
    if wh in ("MBP", "A", "DEV"):
        return "mbp"
    try:
        hn = socket.gethostname().lower().split(".")[0]
    except OSError:
        hn = ""
    if "mini" in hn or hn in ("llm",) or hn.startswith("itrace-mm"):
        return "mini"
    return "mbp"


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def local_host_token() -> str:
    """本機註冊密鑰（禁 Dropbox；防在庫裡瞎造 host_id）。"""
    fp = path_host_token()
    fp.parent.mkdir(parents=True, exist_ok=True)
    if fp.is_file():
        tok = fp.read_text(encoding="utf-8").strip().splitlines()[0].strip()
        if len(tok) >= 32:
            return tok
    tok = secrets.token_hex(32)
    fp.write_text(tok + "\n", encoding="utf-8")
    try:
        fp.chmod(0o600)
    except OSError:
        pass
    return tok


def local_host_nickname(*, fallback_hostname: str | None = None) -> str:
    """人眼暱稱（本機檔／環境變數；禁 Dropbox）。"""
    env = (os.environ.get("WORLDLENS_HOST_NICKNAME") or "").strip()
    if env:
        return env[:NICKNAME_MAX]
    fp_nick = path_host_nickname()
    if fp_nick.is_file():
        line = fp_nick.read_text(encoding="utf-8").strip().splitlines()
        if line and line[0].strip():
            return line[0].strip()[:NICKNAME_MAX]
    if fallback_hostname:
        return fallback_hostname.split(".")[0][:NICKNAME_MAX]
    try:
        return socket.gethostname().split(".")[0][:NICKNAME_MAX]
    except OSError:
        return "unknown-host"


def set_local_host_nickname(nick: str) -> str:
    """寫本機 ops/host/local/<hostname>/host_nickname。"""
    n = (nick or "").strip()[:NICKNAME_MAX]
    if not n:
        raise SystemExit("nickname 不可空")
    fp = path_host_nickname()
    fp.parent.mkdir(parents=True, exist_ok=True)
    fp.write_text(n + "\n", encoding="utf-8")
    try:
        fp.chmod(0o600)
    except OSError:
        pass
    return n


def nickname_for_host_id(host_id: str) -> str | None:
    data = load_db()
    hosts = data.get("hosts") if isinstance(data.get("hosts"), dict) else {}
    rec = hosts.get(host_id.strip())
    if not isinstance(rec, dict):
        return None
    nick = str(rec.get("nickname") or rec.get("display_name") or "").strip()
    return nick or None


def host_identity() -> dict[str, str]:
    """上載／日誌用：uuid + 人眼 nickname + MAC（IP 會變）。"""
    hid = local_host_id()
    nick = local_host_nickname()
    macs = _collect_macs()
    mac = str(macs.get("mac_primary") or "").strip()
    out: dict[str, str] = {"host_id": hid, "host_nickname": nick}
    if mac:
        out["host_mac"] = mac
    return out


def local_host_id() -> str:
    """本機穩定 UUID（ops/host/local/<hostname>/host_id）。"""
    fp = path_host_id()
    fp.parent.mkdir(parents=True, exist_ok=True)
    if fp.is_file():
        tid = fp.read_text(encoding="utf-8").strip().splitlines()[0].strip()
        if HOST_ID_RE.match(tid):
            return tid.lower()
    tid = str(uuid.uuid4()).lower()
    fp.write_text(tid + "\n", encoding="utf-8")
    try:
        fp.chmod(0o600)
    except OSError:
        pass
    return tid


def ssh_target_for_role(role: str = "mini") -> str:
    """從 HOST_CATALOG／host-detail 取 SSH 目標（alias 或 user@ip）。"""
    want = (role or "mini").strip().lower()
    fleet = build_fleet_view()
    for h in fleet.get("hosts") or []:
        if not isinstance(h, dict):
            continue
        wh = str(h.get("worldlens_host") or "").upper()
        hn = str(h.get("hostname") or "").lower()
        is_mini = wh in ("MINI", "MINI_2014", "B", "PROD") or "mini" in hn
        prof = "mini" if is_mini else "mbp"
        if prof != want:
            continue
        remote = h.get("remote") if isinstance(h.get("remote"), dict) else {}
        alias = str(remote.get("ssh_alias") or "").strip()
        if alias:
            return alias
        user = str(remote.get("ssh_user") or h.get("username") or "").strip()
        ip = str(h.get("ip_primary") or "").strip()
        if user and ip:
            return f"{user}@{ip}"
        if ip:
            return ip
        if want == "mini":
            # 禁回退 llm@172.16.0.2（已廢）；正本＝~/.ssh Host MINI_2014
            return "MINI_2014"
    return ""


_MAC_RE = re.compile(
    r"^([0-9a-f]{2}(?::[0-9a-f]{2}){5})$",
    re.I,
)


def _normalize_mac(raw: str | None) -> str | None:
    s = (raw or "").strip().lower().replace("-", ":")
    if not s:
        return None
    parts = s.split(":")
    if len(parts) == 6 and all(len(p) <= 2 for p in parts):
        s = ":".join(p.zfill(2) for p in parts)
    if _MAC_RE.match(s) and s != "00:00:00:00:00:00":
        return s
    return None


def _collect_macs() -> dict[str, Any]:
    """本機網卡 MAC（定錨用；IP 會變）。"""
    by_iface: dict[str, str] = {}
    try:
        r = subprocess.run(
            ["ifconfig"],
            capture_output=True,
            text=True,
            timeout=8,
        )
        current: str | None = None
        for line in (r.stdout or "").splitlines():
            if line and not line.startswith(("\t", " ")):
                current = line.split(":")[0].strip() or None
            m = re.search(r"\bether\s+([0-9a-f:]+)", line, re.I)
            if m and current:
                mac = _normalize_mac(m.group(1))
                if mac:
                    by_iface[current] = mac
    except (OSError, subprocess.SubprocessError):
        pass
    macs = list(dict.fromkeys(by_iface.values()))
    primary = by_iface.get("en0") or by_iface.get("en1")
    if not primary and macs:
        primary = macs[0]
    return {"mac_primary": primary, "mac_addresses": macs, "mac_by_iface": by_iface}


def _collect_ips() -> dict[str, Any]:
    primary: str | None = None
    addrs: list[str] = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(0.3)
            s.connect(("8.8.8.8", 80))
            primary = s.getsockname()[0]
    except OSError:
        primary = None
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, family=socket.AF_INET):
            ip = str(info[4][0])
            if ip.startswith("127."):
                continue
            if ip not in addrs:
                addrs.append(ip)
    except OSError:
        pass
    if primary and primary not in addrs:
        addrs.insert(0, primary)
    elif primary:
        addrs = [primary] + [a for a in addrs if a != primary]
    return {"ip_primary": primary, "ip_addresses": addrs}


def _migrate_catalog_to_v3(data: dict[str, Any]) -> bool:
    """胖紀錄 → host-detail.json；庫內只留 host_id+status。"""
    hosts = data.get("hosts")
    if not isinstance(hosts, dict):
        return False
    stale = int(data.get("stale_minutes_default") or 90)
    changed = False
    if data.get("schema") != SCHEMA:
        changed = True
    for hid, rec in list(hosts.items()):
        if not isinstance(rec, dict) or not HOST_ID_RE.match(str(hid)):
            continue
        if not is_fat_catalog_entry(rec):
            if "status" not in rec:
                detail = load_host_detail(str(hid))
                hosts[hid] = slim_catalog_entry(str(hid), detail or {}, stale_min=stale)
                changed = True
            continue
        detail = catalog_to_detail(str(hid), rec)
        if not detail.get("last_seen_at") and rec.get("last_seen_at"):
            detail["last_seen_at"] = rec.get("last_seen_at")
        save_host_detail(str(hid), detail)
        hosts[hid] = slim_catalog_entry(str(hid), detail, stale_min=stale)
        changed = True
    if changed:
        data["schema"] = SCHEMA
        data["purpose"] = "各機 host_id+status；詳情 ops/host/<host_id>/host-detail.json"
    return changed


def host_record(host_id: str, *, stale_min: int | None = None) -> dict[str, Any] | None:
    data = load_db()
    stale = int(stale_min or data.get("stale_minutes_default") or 90)
    hosts = data.get("hosts") if isinstance(data.get("hosts"), dict) else {}
    cat = hosts.get(host_id) if isinstance(hosts.get(host_id), dict) else None
    detail = load_host_detail(host_id)
    if not cat and not detail:
        return None
    return merge_host_record(cat, detail, host_id=host_id, stale_min=stale)


def _prune_legacy_hosts(hosts: dict[str, Any]) -> None:
    """刪 v1 以 MBP/MINI 等非 UUID 為鍵的紀錄。"""
    for key in list(hosts.keys()):
        if HOST_ID_RE.match(str(key)):
            continue
        hosts.pop(key, None)


def load_db() -> dict[str, Any]:
    if not HOST_DB.is_file():
        return {
            "schema": SCHEMA,
            "updated_at": _now(),
            "purpose": "各機 host_id+status；詳情 ops/host/<host_id>/host-detail.json",
            "stale_minutes_default": 90,
            "hosts": {},
        }
    data = json.loads(HOST_DB.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit("HOST_CATALOG 須為 object")
    if not isinstance(data.get("hosts"), dict):
        data["hosts"] = {}
    data.pop("expected_hosts", None)
    _prune_legacy_hosts(data["hosts"])
    if _migrate_catalog_to_v3(data):
        save_db(data)
    return data


def save_db(data: dict[str, Any]) -> None:
    data = dict(data)
    data["schema"] = SCHEMA
    data["updated_at"] = _now()
    data.pop("expected_hosts", None)
    if isinstance(data.get("hosts"), dict):
        _prune_legacy_hosts(data["hosts"])
        _migrate_catalog_to_v3(data)
    HOST_DB.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    tmp = HOST_DB.with_suffix(".tmp")
    lock = HOST_DB.with_suffix(".lock")
    try:
        import fcntl  # type: ignore

        with lock.open("a+", encoding="utf-8") as lf:
            fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
            tmp.write_text(text, encoding="utf-8")
            tmp.replace(HOST_DB)
            fcntl.flock(lf.fileno(), fcntl.LOCK_UN)
    except OSError:
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(HOST_DB)


def _classify_cron_job(line: str) -> str:
    s = line or ""
    if "pipeline_status" in s or "mini_pipeline_status_cron" in s:
        return "產線管理"
    if "worldlens_queue_once" in s or "mbp_queue_once" in s or "queue_worker" in s:
        return "出版殘留"
    if (
        "flash_auto_full_cron" in s
        or "mini_auto_full_cron" in s
        or "mbp_auto_full_cron" in s
        or "flash_auto_topic" in s
        or "flash_auto_full" in s
    ):
        return "Cron製作"
    if "week_" in s and "cron" in s:
        return "匯報"
    return "其他"


def _flag_soft_pair(on_rel: str, off_rel: str) -> dict[str, str]:
    """讀 OUT 內軟停檔（登記當下本機視角）。"""
    if off_rel:
        off_p = OUT / off_rel
        if off_p.is_file():
            return {"state": "停", "basis": off_rel}
    if on_rel:
        on_p = OUT / on_rel
        if on_p.is_file():
            return {"state": "開", "basis": on_rel}
    if off_rel:
        return {"state": "開", "basis": f"無 {off_rel}"}
    return {"state": "停", "basis": "無旗標"}


def _local_flash_soft_from_crontab(text: str) -> dict[str, Any]:
    """各機自報：依本機 crontab 實際 job 對開關族；禁預設 profile。"""
    t = text or ""
    out: dict[str, Any] = {}
    hid = local_host_id()
    hbase = f"ops/host/{hid}"
    write_specs = (
        ("flash_auto_full_cron", "flash", f"{hbase}/write.on", f"{hbase}/write.off"),
        ("mini_auto_full_cron", "mini", f"{hbase}/write.on", f"{hbase}/write.off"),
        ("mbp_auto_full_cron", "mbp", f"{hbase}/write.on", f"{hbase}/write.off"),
    )
    for marker, family, on_rel, off_rel in write_specs:
        if marker in t:
            soft = _flag_soft_pair(on_rel, off_rel)
            if soft["state"] == "停" and not (OUT / off_rel).is_file():
                leg_on = (
                    "ops/cron/MINI_AUTO_TOPIC.on"
                    if family == "mini"
                    else "ops/cron/MBP_AUTO_TOPIC.on"
                )
                leg_off = (
                    "ops/cron/MINI_AUTO_TOPIC.off"
                    if family == "mini"
                    else "ops/cron/MBP_AUTO_TOPIC.off"
                )
                soft = _flag_soft_pair(leg_on, leg_off)
            out["flash_write"] = {"family": family, "marker": marker, **soft}
            break
    pub_markers = ("worldlens_queue_once", "mbp_queue_once")
    marker = next((m for m in pub_markers if m in t), "")
    family = _cron_profile()
    if marker or _publish_stop_flags_active(family, hid):
        if not marker:
            marker = "worldlens_queue_once" if family == "mini" else "mbp_queue_once"
        soft = _publish_soft_state(family, hid)
        out["flash_publish"] = {"family": family, "marker": marker, **soft}
    return out


def _publish_off_merged_c01(hid: str) -> bool:
    off = OUT / f"ops/host/{hid}/publish.off"
    if not off.is_file():
        return False
    try:
        body = off.read_text(encoding="utf-8")
    except OSError:
        return False
    return "併入全自動" in body or "併入 C01" in body


def _publish_stop_flags_active(family: str, hid: str) -> bool:
    if _publish_off_merged_c01(hid):
        return False
    if (OUT / f"ops/host/{hid}/publish.off").is_file():
        return True
    if family == "mini" and (OUT / "ops/launchd/MINI_QUEUE.off").is_file():
        return True
    if family == "mbp" and (OUT / "ops/cron/MBP_QUEUE.off").is_file():
        return True
    return False


def _publish_soft_state(family: str, hid: str) -> dict[str, str]:
    on_rel = f"ops/host/{hid}/publish.on"
    off_rel = f"ops/host/{hid}/publish.off"
    if (OUT / off_rel).is_file():
        return {"state": "停", "basis": off_rel}
    if family == "mini" and (OUT / "ops/launchd/MINI_QUEUE.off").is_file():
        return {"state": "停", "basis": "ops/launchd/MINI_QUEUE.off"}
    if family == "mbp" and (OUT / "ops/cron/MBP_QUEUE.off").is_file():
        return {"state": "停", "basis": "ops/cron/MBP_QUEUE.off"}
    return _flag_soft_pair(on_rel, off_rel)


def _local_crontab_summary() -> dict[str, Any]:
    """只讀本機 crontab（產線管理不遠端掃）。"""
    try:
        r = subprocess.run(
            ["crontab", "-l"],
            cwd=str(OUT),
            capture_output=True,
            text=True,
            timeout=12,
        )
    except Exception as e:  # noqa: BLE001
        return {
            "crontab_ok": False,
            "crontab_error": f"{type(e).__name__}: {e}",
            "timers_n": 0,
            "by_kind": {},
            "kinds_line": str(e)[:120],
        }
    text = (r.stdout or "").strip()
    err = (r.stderr or "").strip()
    if r.returncode != 0 and not text:
        if "no crontab" in (err + text).lower():
            return {
                "crontab_ok": True,
                "timers_n": 0,
                "by_kind": {},
                "kinds_line": "無定時器",
            }
        return {
            "crontab_ok": False,
            "crontab_error": (err or text or f"rc={r.returncode}")[:240],
            "timers_n": 0,
            "by_kind": {},
            "kinds_line": "讀取失敗",
        }
    jobs: list[str] = []
    for ln in text.splitlines():
        s = ln.strip()
        if s and not s.startswith("#"):
            jobs.append(s)
    counts: Counter[str] = Counter()
    for j in jobs:
        counts[_classify_cron_job(j)] += 1
    order = ("Cron製作", "出版殘留", "產線管理", "匯報", "其他")
    bits: list[str] = []
    by_kind: dict[str, int] = {}
    for k in order:
        n = int(counts.get(k) or 0)
        if n:
            by_kind[k] = n
            bits.append(f"{k}×{n}")
    kinds_line = "｜".join(bits) if bits else ("無定時器" if not jobs else "—")
    flash_soft = _local_flash_soft_from_crontab(text)
    return {
        "crontab_ok": True,
        "timers_n": len(jobs),
        "by_kind": by_kind,
        "kinds_line": kinds_line,
        "crontab_excerpt_len": min(len(text), 4000),
        **flash_soft,
    }


def assert_host_identity(hid: str, *, token_hash: str, hosts: dict[str, Any]) -> None:
    """只允許本機 token 綁定的 host_id 更新；禁腳本隨便寫假 UUID。"""
    prev_d = load_host_detail(hid) or {}
    want = str(prev_d.get("token_hash") or "")
    if want and want != token_hash:
        raise SystemExit("host_id 已綁定他機 token｜禁冒充")
    for other_id in hosts:
        if other_id == hid:
            continue
        od = load_host_detail(str(other_id)) or {}
        if str(od.get("token_hash") or "") == token_hash:
            raise SystemExit("本機 token 已綁定另一 host_id｜勿重裝 host_id 檔")


def register_host(*, source: str = "host_registry --register") -> dict[str, Any]:
    hid = local_host_id()
    token_hash = _token_hash(local_host_token())
    try:
        hostname = socket.gethostname()
    except OSError:
        hostname = "?"
    short = (hostname.split(".")[0] if hostname else "?")[:64]
    nickname = local_host_nickname(fallback_hostname=hostname)
    username = _local_username()
    ips = _collect_ips()
    macs = _collect_macs()
    wh = (os.environ.get("WORLDLENS_HOST") or "").strip() or None

    data = load_db()
    hosts = data.setdefault("hosts", {})
    assert_host_identity(hid, token_hash=token_hash, hosts=hosts)
    prev_d = load_host_detail(hid) or {}
    now = _now()

    src_tag = str(source or "")
    force_rescan = src_tag.startswith("cron_")
    rescan = True
    prev_scan = str(prev_d.get("cron_scanned_at") or "")
    if not force_rescan and prev_scan:
        t0 = _parse_ts(prev_scan)
        if t0:
            age = (datetime.now(timezone.utc) - t0.replace(tzinfo=timezone.utc)).total_seconds()
            if age < CRON_RESCAN_SEC:
                rescan = False

    if rescan:
        cron = _local_crontab_summary()
        cron["cron_scanned_at"] = now
    else:
        cron = {
            "crontab_ok": prev_d.get("crontab_ok", True),
            "crontab_error": prev_d.get("crontab_error"),
            "timers_n": int(prev_d.get("timers_n") or 0),
            "by_kind": dict(prev_d.get("by_kind") or {}),
            "kinds_line": str(prev_d.get("kinds_line") or "—"),
            "cron_scanned_at": prev_scan or now,
            "flash_write": prev_d.get("flash_write"),
            "flash_publish": prev_d.get("flash_publish"),
        }

    detail: dict[str, Any] = {
        "token_hash": token_hash,
        "nickname": nickname,
        "display_name": nickname,
        "hostname": hostname,
        "username": username,
        "ip_primary": ips.get("ip_primary"),
        "ip_addresses": list(ips.get("ip_addresses") or []),
        "mac_primary": macs.get("mac_primary"),
        "mac_addresses": list(macs.get("mac_addresses") or []),
        "platform": platform.system(),
        "arch": platform.machine(),
        "out_root": (os.environ.get("OUT_ROOT") or str(OUT)).strip(),
        "remote": _remote_for_register(username=username),
        "worldlens_host": wh,
        "first_seen_at": prev_d.get("first_seen_at") or now,
        "last_seen_at": now,
        "register_source": source,
        "cron_config_dir": f"ops/host/{hid}",
        **cron,
    }
    save_host_detail(hid, detail)
    stale = int(data.get("stale_minutes_default") or 90)
    hosts[hid] = slim_catalog_entry(hid, detail, stale_min=stale)
    save_db(data)
    return merge_host_record(hosts[hid], detail, host_id=hid, stale_min=stale)


def _display_label(rec: dict[str, Any], hid: str) -> str:
    nick = str(rec.get("nickname") or rec.get("display_name") or "").strip()
    if nick:
        return f"{nick} ({hid[:8]})"
    dn = str(rec.get("display_name") or "").strip()
    if dn:
        return f"{dn} ({hid[:8]})"
    hn = str(rec.get("hostname") or "").strip()
    if hn:
        return hn.split(".")[0]
    return hid[:8]


def build_fleet_view(*, stale_min: int | None = None) -> dict[str, Any]:
    """只列庫內主機；無預先占位、不寫死機名。"""
    data = load_db()
    stale_min = int(stale_min or data.get("stale_minutes_default") or 90)
    raw_hosts = data.get("hosts") if isinstance(data.get("hosts"), dict) else {}
    rows: list[dict[str, Any]] = []
    merged: Counter[str] = Counter()
    total_timers = 0
    alive_n = 0

    for hid, cat in sorted(raw_hosts.items()):
        if not isinstance(cat, dict):
            continue
        rec = merge_host_record(
            cat,
            load_host_detail(str(hid)),
            host_id=str(hid),
            stale_min=stale_min,
        )
        age = rec.get("age_min")
        if age is None:
            age = _age_minutes(str(rec.get("last_seen_at") or ""))
        alive = bool(rec.get("alive"))
        if alive:
            alive_n += 1
        stale = bool(rec.get("stale"))
        timers_n = int(rec.get("timers_n") or 0)
        if alive:
            total_timers += timers_n
        by_kind = rec.get("by_kind") if isinstance(rec.get("by_kind"), dict) else {}
        if alive:
            for k, v in by_kind.items():
                merged[str(k)] += int(v or 0)
        cr_ok = bool(rec.get("crontab_ok", True))
        kinds_line = str(rec.get("kinds_line") or "—")
        if not cr_ok:
            kinds_line = str(rec.get("crontab_error") or kinds_line)[:120]
        if stale:
            kinds_line = (
                f"離線 {age}m｜{kinds_line}" if age is not None else f"離線｜{kinds_line}"
            )
        label = _display_label(rec, str(hid))
        rows.append(
            {
                "host": label,
                "host_id": hid,
                "status": rec.get("status") or cat.get("status"),
                "ok": cr_ok and alive,
                "alive": alive,
                "stale": stale,
                "hostname": rec.get("hostname"),
                "username": rec.get("username"),
                "nickname": rec.get("nickname"),
                "display_name": rec.get("display_name"),
                "ip_primary": rec.get("ip_primary"),
                "ip_addresses": rec.get("ip_addresses"),
                "mac_primary": rec.get("mac_primary"),
                "mac_addresses": rec.get("mac_addresses"),
                "worldlens_host": rec.get("worldlens_host"),
                "slot": rec.get("slot"),
                "last_seen_at": rec.get("last_seen_at"),
                "age_min": age,
                "timers_n": timers_n if alive else int(rec.get("timers_n") or 0),
                "by_kind": by_kind if alive else {},
                "kinds_line": kinds_line,
                "cron_scanned_at": rec.get("cron_scanned_at"),
                "out_root": rec.get("out_root"),
                "remote": rec.get("remote") if isinstance(rec.get("remote"), dict) else {},
                "flash_write": rec.get("flash_write") if isinstance(rec.get("flash_write"), dict) else {},
                "flash_publish": rec.get("flash_publish") if isinstance(rec.get("flash_publish"), dict) else {},
                "register_source": rec.get("register_source"),
                "detail_path": f"ops/host/{hid}/host-detail.json",
            }
        )

    rows.sort(
        key=lambda r: (
            0 if r.get("alive") else 1,
            str(r.get("host") or ""),
        )
    )

    return {
        "checked_at": _now(),
        "source": "runs/HOST_CATALOG.json",
        "stale_minutes": stale_min,
        "hosts_online": alive_n,
        "hosts_in_db": len(raw_hosts),
        "timers_total": total_timers,
        "hosts": rows,
        "merged_by_kind": dict(merged),
        "cron_note": "定時器＝各機 register 時自報本機 crontab；產線管理不 SSH",
    }


def _cli_register(quiet: bool, *, source: str | None = None) -> int:
    rec = register_host(source=source or "host_registry --register")
    if not quiet:
        print(
            f"OK host_id={rec.get('host_id')} "
            f"nickname={rec.get('nickname')} "
            f"ip={rec.get('ip_primary')} "
            f"user={rec.get('username')} "
            f"mac={rec.get('mac_primary')} "
            f"cron={rec.get('timers_n')}"
        )
    return 0


def _cli_list() -> int:
    data = load_db()
    hosts = data.get("hosts") if isinstance(data.get("hosts"), dict) else {}
    print(
        "nickname\thost_id\tip\tusername\tmac\tlast_seen\tprofile\tcron\tremote\thostname"
    )
    for hid in sorted(hosts.keys()):
        rec = hosts[hid]
        if not isinstance(rec, dict):
            continue
        remote = rec.get("remote") if isinstance(rec.get("remote"), dict) else {}
        rtag = remote.get("ssh_alias") or remote.get("ssh_target") or "—"
        print(
            f"{rec.get('nickname')}\t{hid}\t{rec.get('ip_primary')}\t"
            f"{rec.get('username')}\t{rec.get('mac_primary')}\t{rec.get('last_seen_at')}\t"
            f"{rec.get('cron_profile')}\t{rec.get('timers_n')}\t{rtag}\t{rec.get('hostname')}"
        )
    return 0


def _cli_fleet() -> int:
    print(json.dumps(build_fleet_view(), ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="HOST_CATALOG 自登記／產線 fleet")
    ap.add_argument("--register", action="store_true", help="本機寫入／更新一筆")
    ap.add_argument("--list", action="store_true", help="stdout 表格式列庫")
    ap.add_argument("--fleet", action="store_true", help="stdout JSON fleet 摘要")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument(
        "--source",
        metavar="TAG",
        default="",
        help="register_source（開／關 cron 收尾）",
    )
    ap.add_argument(
        "--set-nickname",
        metavar="NAME",
        help="寫本機 ops/host/local/<hostname>/host_nickname 並 register",
    )
    args = ap.parse_args()
    if args.set_nickname:
        set_local_host_nickname(args.set_nickname)
        return _cli_register(quiet=False)
    if args.register:
        src = (args.source or "").strip() or None
        return _cli_register(args.quiet, source=src)
    if args.list:
        return _cli_list()
    if args.fleet:
        return _cli_fleet()
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())