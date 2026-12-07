#!/usr/bin/env python3
"""系統拓撲一覽（host＋頻道庫｜拓撲＋內外依賴｜軟硬體｜禁 AI 手排）。

用法：
  python3 ops/system_list_print.py          # stdout（口令「系統拓撲」）
  python3 ops/system_list_print.py --json
  python3 ops/system_list_print.py --check

管什麼：host_id；頻道庫；fleet 硬體；本機工具＋外部訂閱／API；secrets有無；軟停。
正本：docs/HOST_AND_GLOBAL.md＋runs/CHANNEL_CATALOG.json＋runs/OPS_CATALOG.json→rate_card。
禁：掃 runs/* 產線；貼 secrets 正文；寫死絕對 path；預設不 SSH。
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import socket
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from _paths import SYSTEM, OPS, OUT  # noqa: E402
ENV_FILE = OPS / "ENV"
CHANNEL_CATALOG = OUT / "runs" / "CHANNEL_CATALOG.json"
from secrets_env import secrets_base, secrets_root, secrets_display_rel  # noqa: E402

from host_local_store import path_host_id  # noqa: E402
SECRETS = secrets_root(OPS)
CRON = OPS / "cron"
LAUNCHD = OPS / "launchd"
REQ = OUT / "requirements.txt"
HOOKS = OUT / ".cursor" / "hooks.json"
OPS_DB = OUT / "runs" / "OPS_CATALOG.json"

# 環境層（軟體環境｜細節＝docs/HOST_AND_GLOBAL.md）
ENV_CARD: list[dict[str, str]] = [
    {
        "id": "A",
        "role": "完整產線（代號）",
        "root": "同 OUT 樹；槽 A↔xiaomishu（頻道 plugin）",
        "do": "入庫／出庫；上載看 upload_config；secrets `channels/xiaomishu`",
    },
    {
        "id": "B",
        "role": "完整產線（代號）",
        "root": "同 OUT 樹；槽 B↔dahang_kuaixun",
        "do": "入庫／出庫；上載看 upload_config；secrets `channels/dahang_kuaixun`",
    },
]

# 兩機硬體卡（庫存正本｜禁序列號；本機跑時可覆寫 live 欄）
HOST_CARD: list[dict[str, str]] = [
    {
        "id": "本機",
        "alias": "MBP",
        "hw": "MacBook Pro",
        "model_id": "MacBookPro13,2",
        "cpu": "Intel Core i5-6267U @ 2.9GHz｜雙核／4執行緒",
        "gpu": "Intel Iris Graphics 550",
        "ram": "8 GiB",
        "display": "內建 Retina 2560×1600",
        "os_note": "macOS 12.x（Darwin 21）／x86_64",
        "role": "測通／除錯／可人工口令",
        "do": "寫作測通；禁常態 run_episode；常態出庫交 Mini",
        "net": "區網｜SSH 控 Mini（Host MINI_2014）",
        "share": "Dropbox 同樹 link path OUT",
        "match_host": "MBP2016",
    },
    {
        "id": "MINI",
        "alias": "Mac mini",
        "hw": "Mac mini",
        "model_id": "Macmini7,1",
        "cpu": "Intel Core i5-4278U @ 2.6GHz｜雙核／4執行緒",
        "gpu": "Intel Iris",
        "ram": "8 GiB",
        "display": "無頭／外接視情況",
        "os_note": "macOS 12.7.x（Darwin 21）／x86_64",
        "disk_note": "Data 卷約 931 GiB 級（庫存）",
        "role": "無頭入庫＋出庫",
        "do": "選題／寫稿＝SDK；備資源＝工人；出版＝crontab→queue；禁 Desktop 入庫",
        "net": "區網｜SSH 別名 MINI_2014（IP 見 HOST；變則只改 HostName）",
        "share": "Home symlink→pwd -L＝OUT_ROOT｜Dropbox 同樹",
        "match_host": "ITRACE-MM",
        "tool_note": "庫存：系統 python3 有；ffmpeg 曾缺＝出版前必裝",
    },
]

# 內部依賴（OUT 內／同樹｜不燒第三方訂閱）
INTERNAL_DEPS: list[dict[str, str]] = [
    {
        "id": "Dropbox同樹",
        "layer": "共享檔",
        "use": "MBP↔Mini 唯一真相（runs／ops／DB／入庫單／secrets）",
        "meter": "同步｜禁當 SMB／另開 rsync 鏡像產線",
    },
    {
        "id": "runs/CHANNEL_CATALOG.json",
        "layer": "頻道／上載",
        "use": "頻道 plugin；upload_config.targets｜~~DEP_ENV 已廢~~",
        "meter": "$0",
    },
    {
        "id": "python3",
        "layer": "本機runtime",
        "use": "工人／SDK 腳本／產線",
        "meter": "$0",
    },
    {
        "id": "ffmpeg",
        "layer": "本機media",
        "use": "豎片／包裝／TTS 合流",
        "meter": "$0 開源",
    },
    {
        "id": "Edge TTS",
        "layer": "本機／線上免額",
        "use": "口播合成（現金 $0）",
        "meter": "免費 API",
    },
    {
        "id": "crontab／軟停",
        "layer": "排程",
        "use": "寫作／出版 tick；.on／.off 軟停",
        "meter": "$0｜禁雙開出版",
    },
    {
        "id": "hooks",
        "layer": "本 OUT",
        "use": "擋 >1MB／runs 提醒",
        "meter": "$0",
    },
    {
        "id": "肖像庫",
        "layer": "資產",
        "use": "ops/assets/portraits｜重用禁重燒",
        "meter": "庫內 $0",
    },
]

# 外部依賴卡（訂閱／API｜費用細節正本＝OPS_CATALOG.rate_card）
EXTERNAL_DEPS: list[dict[str, str]] = [
    {
        "id": "Cursor",
        "kind": "訂閱＋tokens",
        "use": "Desktop 口令／無頭 SDK 選題寫稿",
        "secret": "cursor_api_key",
        "meter_key": "cursor",
        "burn": "週／月額度池；超額＝on-demand／API／M tokens；chat≥50k 停",
    },
    {
        "id": "OpenArt",
        "kind": "訂閱＋credits",
        "use": "新人頭 i2i（庫無才燒）",
        "secret": "",
        "meter_key": "openart",
        "burn": "約 30 credits／張｜Plus 月池",
    },
    {
        "id": "YouTube Data API",
        "kind": "Google API｜quota",
        "use": "上載／封面／讀片（Studio 對應 Data API）",
        "secret": "token.json",
        "meter_key": "youtube_data_api",
        "burn": "現金 $0｜日桶 quota（insert／thumb units）",
    },
    {
        "id": "YouTube Analytics API",
        "kind": "Google API｜quota",
        "use": "報表／熱播／管家線上刷新",
        "secret": "token_analytics.json",
        "meter_key": "youtube_data_api",
        "burn": "現金 $0｜quota units",
    },
    {
        "id": "Google OAuth／Cloud Console",
        "kind": "Google 帳＋客戶端",
        "use": "OAuth 桌面客戶端→YT／Analytics／留言",
        "secret": "client_secret.json",
        "meter_key": "",
        "burn": "客戶端本身 $0；打 API 吃 YT quota",
    },
    {
        "id": "SMTP",
        "kind": "郵件",
        "use": "產品／廢品／報表信",
        "secret": "notify_smtp.json",
        "meter_key": "smtp_telegram",
        "burn": "通常 $0",
    },
    {
        "id": "Telegram Bot API",
        "kind": "訊息",
        "use": "客戶 public 通知／熱播",
        "secret": "telegram_bot_token",
        "meter_key": "smtp_telegram",
        "burn": "通常 $0",
    },
    {
        "id": "Wiki／Commons",
        "kind": "素材下載",
        "use": "公開大頭／符號（遵授權）",
        "secret": "",
        "meter_key": "wiki_commons",
        "burn": "下載 $0",
    },
    {
        "id": "webhook（選）",
        "kind": "HTTP hook",
        "use": "通用 POST 通知",
        "secret": "notify_webhook_url",
        "meter_key": "",
        "burn": "視端點",
    },
]

# 軟停／開關（相對 OUT；與 pipeline_status_print 對齊）
SWITCHES: list[dict[str, str]] = [
    {
        "line": "本機全自動",
        "on": "ops/cron/MBP_AUTO_TOPIC.on",
        "off": "ops/cron/MBP_AUTO_TOPIC.off",
        "open_cmd": "開 cron Cron製作一次",
        "close_cmd": "關 cron Cron製作一次",
    },
    {
        "line": "Mini全自動",
        "on": "ops/cron/MINI_AUTO_TOPIC.on",
        "off": "ops/cron/MINI_AUTO_TOPIC.off",
        "open_cmd": "開 cron Cron製作一次",
        "close_cmd": "關 cron Cron製作一次",
    },
]

SECRET_FILES: list[dict[str, str]] = [
    {"name": "client_secret.json", "need": "必", "use": "Google OAuth 客戶端"},
    {"name": "token.json", "need": "必", "use": "YT 上載"},
    {"name": "token_analytics.json", "need": "選", "use": "YT Analytics"},
    {"name": "token_comments.json", "need": "選", "use": "留言"},
    {"name": "cursor_api_key", "need": "選", "use": "無頭 SDK 現用（cursor_key_switch.py）"},
    {"name": "cursor_api_key_jobs", "need": "選", "use": "Cursor 庫存 jobs"},
    {"name": "cursor_api_key_waan", "need": "選", "use": "Cursor 庫存 waan"},
    {"name": "notify_smtp.json", "need": "必", "use": "SMTP 通知"},
    {"name": "telegram_bot_token", "need": "選", "use": "TG Bot"},
    {"name": "telegram_chat_id", "need": "選", "use": "TG client 端"},
    {"name": "notify_webhook_url", "need": "選", "use": "webhook"},
]

TOOLS: list[dict[str, str]] = [
    {"id": "python3", "bin": "python3", "kind": "runtime"},
    {"id": "ffmpeg", "bin": "ffmpeg", "kind": "media"},
]


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _out_root() -> str:
    env = (os.environ.get("OUT_ROOT") or "").strip()
    if env:
        return env
    try:
        r = subprocess.run(
            ["pwd", "-L"],
            cwd=str(OUT),
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except Exception:  # noqa: BLE001
        pass
    return str(OUT)


def _out_label(out_root: str) -> str:
    """人眼標：只 basename（禁把實樹絕對 path 當正本寫死）。"""
    base = Path(out_root.rstrip("/")).name or "(out)"
    return f"`…/{base}`（link path；禁寫死實樹）"


def _read_host_identity() -> tuple[str, str]:
    fp = path_host_id()
    if fp.is_file():
        hid = fp.read_text(encoding="utf-8").strip()
        if hid:
            rel = fp.relative_to(OUT).as_posix()
            return hid[:8] + "…", rel
    return "?", "未登記 host_id（O20 register）"


def _switch_state(sw: dict[str, str]) -> tuple[str, str]:
    off_rel = sw.get("off") or ""
    on_rel = sw.get("on") or ""
    off_p = OUT / off_rel if off_rel else None
    on_p = OUT / on_rel if on_rel else None
    off_yes = bool(off_p and off_p.is_file())
    on_yes = bool(on_p and on_p.is_file())
    if off_yes:
        return "停", f"`{off_rel}`"
    if on_rel:
        if on_yes:
            return "開", f"`{on_rel}`"
        return "停", f"無 `{on_rel}`"
    return "開", f"無 `{off_rel}`"


def _tool_row(spec: dict[str, str]) -> dict[str, Any]:
    path = shutil.which(spec["bin"])
    ver = ""
    if path:
        try:
            r = subprocess.run(
                [path, "-version" if spec["id"] == "ffmpeg" else "--version"],
                capture_output=True,
                text=True,
                check=False,
                timeout=5,
            )
            first = (r.stdout or r.stderr or "").splitlines()
            ver = (first[0] if first else "")[:80]
        except Exception as e:  # noqa: BLE001
            ver = f"version_err:{e}"
    return {
        "id": spec["id"],
        "kind": spec.get("kind") or "tool",
        "ok": bool(path),
        "path": path or "",
        "version": ver,
    }


def _sysctl(*keys: str) -> dict[str, str]:
    out: dict[str, str] = {}
    if platform.system() != "Darwin":
        return out
    for k in keys:
        try:
            r = subprocess.run(
                ["sysctl", "-n", k],
                capture_output=True,
                text=True,
                check=False,
                timeout=5,
            )
            if r.returncode == 0 and r.stdout.strip():
                out[k] = r.stdout.strip()
        except Exception:  # noqa: BLE001
            pass
    return out


def _mem_label(raw: str | None = None) -> str:
    try:
        if raw is None:
            d = _sysctl("hw.memsize")
            raw = d.get("hw.memsize")
        n = int((raw or "0").strip() or "0")
        if n <= 0:
            return "—"
        return f"{n / (1024**3):.0f} GiB"
    except Exception:  # noqa: BLE001
        return "—"


def _disk_label() -> str:
    try:
        u = shutil.disk_usage(str(OUT))
        free_g = u.free / (1024**3)
        total_g = u.total / (1024**3)
        return f"free {free_g:.0f}／total {total_g:.0f} GiB"
    except Exception:  # noqa: BLE001
        return "—"


def _sw_vers() -> str:
    try:
        r = subprocess.run(
            ["sw_vers", "-productVersion"],
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
        v = (r.stdout or "").strip()
        if v:
            return f"macOS {v}／{platform.release()}／{platform.machine()}"
    except Exception:  # noqa: BLE001
        pass
    return f"{platform.system()} {platform.release()}／{platform.machine()}"


def _cpu_label() -> str:
    d = _sysctl("machdep.cpu.brand_string", "hw.physicalcpu", "hw.logicalcpu")
    brand = d.get("machdep.cpu.brand_string") or ""
    phys = d.get("hw.physicalcpu") or "?"
    logi = d.get("hw.logicalcpu") or "?"
    if brand:
        return f"{brand}｜{phys}核／{logi}執行緒"
    return "—"


def _model_id() -> str:
    return _sysctl("hw.model").get("hw.model") or "—"


def _conflicted(dir_path: Path) -> list[str]:
    if not dir_path.is_dir():
        return []
    out: list[str] = []
    for p in sorted(dir_path.iterdir()):
        if p.is_file() and "conflicted copy" in p.name.lower():
            try:
                rel = p.relative_to(OUT).as_posix()
            except ValueError:
                rel = p.name
            out.append(rel)
    return out


def _load_rate_card() -> dict[str, Any]:
    if not OPS_DB.is_file():
        return {}
    try:
        data = json.loads(OPS_DB.read_text(encoding="utf-8"))
        cmds = data.get("commands") or {}
        rc = cmds.get("rate_card") or {}
        return rc if isinstance(rc, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def _rate_blurb(rc: dict[str, Any], key: str) -> str:
    if not key or key not in rc:
        return "—"
    block = rc.get(key) or {}
    if not isinstance(block, dict):
        return "—"
    if key == "cursor":
        plans = block.get("plans_usd_mo") or {}
        prem = plans.get("Premium", "?")
        return (
            f"方案例 Premium≈US${prem}/mo｜{block.get('meter') or ''}｜"
            f"閘＝{block.get('project_gate') or ''}"
        )[:120]
    if key == "openart":
        return (
            f"{block.get('account_plan') or '?'}≈US${block.get('plan_list_usd_mo')}/mo｜"
            f"{block.get('plan_credits_mo')} credits/mo｜"
            f"人頭 {((block.get('portrait_job') or {}).get('credits_per_image'))} cr／張｜"
            f"快照餘額 {block.get('balance_snapshot', '—')}"
        )[:120]
    if key == "youtube_data_api":
        day = block.get("default_day") or {}
        return (
            f"現金 US${block.get('cash_usd', 0)}｜"
            f"日桶 insert≈{day.get('videos_insert_calls')}／"
            f"other≈{day.get('other_units')} units｜"
            f"thumb＝{((block.get('per_call_units') or {}).get('thumbnails.set'))}u"
        )[:120]
    if "cash_usd" in block:
        return f"現金 US${block.get('cash_usd')}｜{block.get('meter') or ''}"[:100]
    return (block.get("meter") or "—")[:100]


def _which_host_live(hostname: str) -> str | None:
    hn = hostname.lower()
    for h in HOST_CARD:
        m = (h.get("match_host") or "").lower()
        if m and m.lower() in hn:
            return h["id"]
    return None


def _hosts_detailed(hostname: str) -> list[dict[str, Any]]:
    live_id = _which_host_live(hostname)
    live_bits: dict[str, str] = {}
    if live_id:
        live_bits = {
            "hostname_live": hostname,
            "model_id_live": _model_id(),
            "cpu_live": _cpu_label(),
            "ram_live": _mem_label(),
            "os_live": _sw_vers(),
            "disk_out_live": _disk_label(),
        }
    rows: list[dict[str, Any]] = []
    for h in HOST_CARD:
        row = dict(h)
        if h["id"] == live_id:
            row["probe"] = "本機 live"
            row.update(live_bits)
            if live_bits.get("model_id_live") and live_bits["model_id_live"] != "—":
                row["model_id"] = live_bits["model_id_live"]
            if live_bits.get("cpu_live") and live_bits["cpu_live"] != "—":
                row["cpu"] = live_bits["cpu_live"]
            if live_bits.get("ram_live") and live_bits["ram_live"] != "—":
                row["ram"] = live_bits["ram_live"]
            if live_bits.get("os_live"):
                row["os_note"] = live_bits["os_live"]
            if live_bits.get("disk_out_live"):
                row["disk_note"] = f"OUT 所在卷 {live_bits['disk_out_live']}"
        else:
            row["probe"] = "庫存卡（未在此機 live）"
        rows.append(row)
    return rows


def _external_rows(rc: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for e in EXTERNAL_DEPS:
        sec = e.get("secret") or ""
        present = None
        if sec:
            present = (SECRETS / sec).is_file()
        rows.append(
            {
                "id": e["id"],
                "kind": e["kind"],
                "use": e["use"],
                "burn": e["burn"],
                "secret": sec,
                "secret_present": present,
                "rate": _rate_blurb(rc, e.get("meter_key") or ""),
            }
        )
    return rows


def build_snapshot() -> dict[str, Any]:
    host = socket.gethostname()
    out_root = _out_root()
    env_id, env_src = _read_host_identity()
    rc = _load_rate_card()

    switches = []
    for sw in SWITCHES:
        state, evidence = _switch_state(sw)
        switches.append(
            {
                "line": sw["line"],
                "state": state,
                "evidence": evidence,
                "open_cmd": sw["open_cmd"],
                "close_cmd": sw["close_cmd"],
            }
        )

    secrets_rows = []
    for s in SECRET_FILES:
        p = SECRETS / s["name"]
        secrets_rows.append(
            {
                "name": s["name"],
                "need": s["need"],
                "use": s["use"],
                "present": p.is_file(),
            }
        )

    tools = [_tool_row(t) for t in TOOLS]
    conflicts = _conflicted(CRON) + _conflicted(LAUNCHD)
    hosts = _hosts_detailed(host)
    external = _external_rows(rc)

    software_meta = {
        "requirements": REQ.is_file(),
        "hooks": HOOKS.is_file(),
        "env_file": ENV_FILE.is_file(),
        "channel_catalog": CHANNEL_CATALOG.is_file(),
        "secrets_dir": secrets_base(OPS).is_dir(),
        "secrets_dir_rel": secrets_display_rel(OPS),
        "secrets_dir_ok": SECRETS.is_dir(),
        "ops_catalog": OPS_DB.is_file(),
    }

    hardware_here = {
        "hostname": host,
        "os": _sw_vers(),
        "arch": platform.machine(),
        "model": _model_id(),
        "cpu": _cpu_label(),
        "mem": _mem_label(),
        "disk_out": _disk_label(),
        "which": _which_host_live(host) or "未知機（對不上庫存 match_host）",
    }

    issues: list[dict[str, str]] = []
    if env_id == "?":
        issues.append(
            {
                "kind": "host_unregistered",
                "detail": f"本機未登記｜{env_src}｜`python3 ops/system/host_registry.py --register`",
            }
        )
    if not secrets_base(OPS).is_dir():
        issues.append({"kind": "missing", "detail": "缺 `ops/secrets/` 目錄"})
    if not SECRETS.is_dir():
        issues.append(
            {
                "kind": "missing",
                "detail": f"缺預設 secrets 目錄 `{secrets_display_rel(OPS)}/`（upload_config 首 target）",
            }
        )
    for row in secrets_rows:
        if row["need"] == "必" and not row["present"]:
            issues.append(
                {
                    "kind": "secret_missing",
                    "detail": f"缺必備 secrets `{row['name']}`（只報名｜禁貼正文）",
                }
            )
    for t in tools:
        if not t["ok"]:
            issues.append(
                {"kind": "tool_missing", "detail": f"缺工具 `{t['id']}`（本機 PATH）"}
            )
    if not REQ.is_file():
        issues.append({"kind": "soft_missing", "detail": "缺 `requirements.txt`"})
    if not HOOKS.is_file():
        issues.append({"kind": "soft_missing", "detail": "缺 `.cursor/hooks.json`"})
    if not OPS_DB.is_file():
        issues.append(
            {"kind": "soft_missing", "detail": "缺 `runs/OPS_CATALOG.json`（rate_card）"}
        )
    for c in conflicts:
        issues.append(
            {
                "kind": "conflicted_copy",
                "detail": f"衝突副本 `{c}`｜移出 ops／勿當正本軟停檔",
            }
        )

    pub = {s["line"]: s["state"] for s in switches}
    if pub.get("本機出版") == "開" and pub.get("Mini出版") == "開":
        issues.append(
            {
                "kind": "dual_publish",
                "detail": "本機＋Mini 出版皆開｜常態只開一邊",
            }
        )

    # Mini 庫存提醒：ffmpeg
    for h in hosts:
        note = h.get("tool_note") or ""
        if "ffmpeg" in note and "缺" in note:
            issues.append(
                {
                    "kind": "host_inventory",
                    "detail": f"{h['id']}｜{note}",
                }
            )

    return {
        "checked_at": _now(),
        "purpose": "管理 A／B 環境｜拓撲＋內外依賴＋軟硬體",
        "env": {
            "current": env_id,
            "source": env_src,
            "card": ENV_CARD,
            "out_label": _out_label(out_root),
            "out_root": out_root,
        },
        "topology": {
            "share": "Dropbox 同一雲端樹（禁 SMB）",
            "control": "本機→SSH→MINI（裝／卸 crontab）",
            "flow_write": "選題→寫稿→備資源（Cursor／視情況 OpenArt）",
            "flow_pub": "queue→製片→上載→封面（YT Data API）",
            "notify": "SMTP＋TG（產品／客戶）",
        },
        "hardware_here": hardware_here,
        "hosts": hosts,
        "internal": INTERNAL_DEPS,
        "external": external,
        "rate_card_as_of": (rc.get("as_of") if isinstance(rc, dict) else None),
        "software": {
            "meta": software_meta,
            "tools": tools,
            "secrets": secrets_rows,
            "switches": switches,
        },
        "docs": {
            "host": "docs/HOST_AND_GLOBAL.md",
            "topology": "docs/SYSTEM_TOPOLOGY.md",
            "topology_panorama": "docs/SYSTEM_TOPOLOGY_panorama.svg",
            "secrets": "ops/secrets/README.md",
            "env_marker": "runs/CHANNEL_CATALOG.json",
            "channel_registry_cli": "ops/system/channel_registry.py --check",
            "rate_card": "runs/OPS_CATALOG.json→commands.rate_card",
        },
        "issues": issues,
        "ban": [
            "讀錯套：ops/ENV 與實際放的 secrets 子目錄不一致",
            "寫死絕對 path／Dropbox 實樹／Home symlink 名",
            "貼 secrets 正文進 chat／commit",
            "掃 /Volumes／父層／其他 OUT 找金鑰",
            "本機＋Mini 同時開出版 cron",
            "Mini 開 Cursor Desktop 做選題／寫稿",
            "MBP 常態 run_episode",
            "衝突副本當軟停正本",
            "腳本禁硬讀 ops/secrets/ 根或對側 A|B 子目錄（只經 secrets_env）",
            "系統拓撲預設 SSH 探 Mini（改庫存卡；禁掃 secrets 正文）",
        ],
    }


def render_table(snap: dict[str, Any], *, check: bool) -> str:
    env = snap.get("env") or {}
    soft = snap.get("software") or {}
    meta = soft.get("meta") or {}
    topo = snap.get("topology") or {}
    here = snap.get("hardware_here") or {}

    lines = [
        "系統拓撲（A／B｜拓撲＋內外依賴｜軟硬體｜禁 AI 手排）",
        f"檢查於 {snap.get('checked_at')}",
        f"本 OUT 環境＝**{env.get('current')}**｜來源＝{env.get('source')}｜"
        f"{env.get('out_label')}",
        "",
        "### 拓撲｜A／B",
        "| 層 | 現況 |",
        "|---|---|",
        f"| 共享檔 | {topo.get('share')} |",
        f"| 遙控 | {topo.get('control')} |",
        f"| 寫作鏈 | {topo.get('flow_write')} |",
        f"| 出版鏈 | {topo.get('flow_pub')} |",
        f"| 通知 | {topo.get('notify')} |",
        "",
        "### 環境（軟體環境層）",
        "| 環境 | 角色 | 根 | 做啥 |",
        "|---|---|---|---|",
    ]
    for e in env.get("card") or []:
        mark = " ←本OUT" if e.get("id") == env.get("current") else ""
        lines.append(
            f"| **{e['id']}**{mark} | {e['role']} | {e['root']} | {e['do']} |"
        )

    lines.extend(
        [
            "",
            "### 硬體｜兩機詳細",
            f"此刻跑在：**{here.get('which')}**｜hostname=`{here.get('hostname')}`",
            "| 機 | 型號 | CPU | RAM | OS／備註 | 角色｜網絡｜共享 |",
            "|---|---|---|---|---|---|",
        ]
    )
    for h in snap.get("hosts") or []:
        disk = h.get("disk_note") or "—"
        tool = h.get("tool_note") or ""
        os_cell = f"{h.get('os_note') or '—'}｜{disk}"
        if tool:
            os_cell += f"｜{tool}"
        role_cell = (
            f"{h.get('role')}｜{h.get('do')}｜"
            f"{h.get('net')}｜{h.get('share')}｜probe={h.get('probe')}"
        )
        lines.append(
            f"| **{h.get('id')}**（{h.get('alias')}）｜{h.get('hw')} "
            f"`{h.get('model_id')}` | {h.get('cpu')} | {h.get('ram')} | "
            f"{os_cell} | {role_cell} |"
        )

    lines.extend(
        [
            "",
            "### 依賴｜內部（OUT／同樹／本機）",
            "| 項 | 層 | 用途 | 計量 |",
            "|---|---|---|---|",
        ]
    )
    for d in snap.get("internal") or []:
        lines.append(
            f"| **{d['id']}** | {d['layer']} | {d['use']} | {d['meter']} |"
        )

    lines.extend(
        [
            "",
            "### 依賴｜外部（訂閱／API｜燒 token／credits／quota）",
            f"rate_card as_of＝{snap.get('rate_card_as_of') or '—'}",
            "| 服務 | 類 | 用途｜燒什麼 | secret有無 | 價目一眼 |",
            "|---|---|---|---|---|",
        ]
    )
    for e in snap.get("external") or []:
        sec = e.get("secret") or ""
        if sec:
            if e.get("secret_present") is True:
                sec_s = f"`{sec}`＝有"
            elif e.get("secret_present") is False:
                sec_s = f"`{sec}`＝缺"
            else:
                sec_s = f"`{sec}`"
        else:
            sec_s = "—（MCP／帳密另管｜禁貼）"
        burn = f"{e.get('use')}｜{e.get('burn')}"
        rate = (e.get("rate") or "—").replace("|", "/")
        lines.append(
            f"| **{e['id']}** | {e.get('kind')} | {burn} | {sec_s} | {rate} |"
        )

    lines.extend(
        [
            "",
            "### 軟體｜本機 PATH 工具",
            "| 工具 | 類 | 現況 | 版本一眼 |",
            "|---|---|---|---|",
        ]
    )
    for t in soft.get("tools") or []:
        cur = "有" if t.get("ok") else "缺"
        ver = (t.get("version") or "—").replace("|", "/")
        lines.append(
            f"| **{t['id']}** | {t.get('kind') or '—'} | {cur} | {ver or '—'} |"
        )

    lines.extend(
        [
            "",
            "### 軟體｜環境標記／hooks／依賴",
            "| 項 | 現況 |",
            "|---|---|",
            f"| `runs/CHANNEL_CATALOG.json` | {'有' if meta.get('channel_catalog') else '缺'} |",
            f"| `ops/ENV`（鏡像） | {'有' if meta.get('env_file') else '缺'} |",
            f"| `ops/secrets/` | {'有' if meta.get('secrets_dir') else '缺'} |",
            f"| secrets（upload 預設）`{meta.get('secrets_dir_rel') or '?'}` | "
            f"{'有' if meta.get('secrets_dir_ok') else '缺'} |",
            f"| `requirements.txt` | {'有' if meta.get('requirements') else '缺'} |",
            f"| `.cursor/hooks.json` | {'有' if meta.get('hooks') else '缺'} |",
            f"| `runs/OPS_CATALOG.json` | {'有' if meta.get('ops_catalog') else '缺'} |",
        ]
    )

    lines.extend(
        [
            "",
            f"### 軟體｜secrets（只報有無｜禁貼正文｜目錄＝{meta.get('secrets_dir_rel') or '?'}）",
            "| 檔 | 必/選 | 用途 | 現況 |",
            "|---|---|---|---|",
        ]
    )
    for row in soft.get("secrets") or []:
        cur = "有" if row.get("present") else "缺"
        lines.append(
            f"| `{row['name']}` | {row['need']} | {row['use']} | {cur} |"
        )

    lines.extend(
        [
            "",
            "### 軟體｜軟停／cron 開關",
            "| 線 | 狀態 | 證據 | 開｜關口令 |",
            "|---|---|---|---|",
        ]
    )
    for s in soft.get("switches") or []:
        lines.append(
            f"| **{s['line']}** | {s['state']} | {s['evidence']} | "
            f"`{s['open_cmd']}`／`{s['close_cmd']}` |"
        )

    issues = snap.get("issues") or []
    lines.extend(["", "### 檢查"])
    if issues:
        lines.extend(["| kind | 明細 |", "|---|---|"])
        for iss in issues:
            lines.append(f"| {iss.get('kind')} | {iss.get('detail')} |")
    else:
        lines.append("通過：host 已登記｜必備 secrets／工具在｜無衝突副本｜出版未雙開")
    if check:
        lines.append("（`--check`）")

    bans = snap.get("ban") or []
    if bans:
        lines.extend(["", "### 禁", *[f"- {b}" for b in bans]])

    docs = snap.get("docs") or {}
    lines.extend(
        [
            "",
            "相關口令：`產線管理`（含機器庫／撞庫）｜`開／停 cron…`｜`菜單`。",
            f"正本：`{docs.get('host')}`｜拓撲硬拷：`{docs.get('topology')}`｜"
            f"全景圖：`{docs.get('topology_panorama')}`｜"
            f"環境標：`{docs.get('env_marker')}`｜secrets：`{docs.get('secrets')}`｜"
            f"價目：`{docs.get('rate_card')}`。",
            "主機＝HOST_CATALOG（O20）｜頻道＝`channel_registry --check`（O19）｜上載＝upload_config；"
            "換 Mini 硬體庫存＝改 HOST_CARD＋同步拓撲硬拷／全景 SVG。",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Print A|B topology + internal/external deps + hardware"
    )
    ap.add_argument("--json", action="store_true")
    ap.add_argument(
        "--check",
        action="store_true",
        help="強調檢查結果（預設仍列 issues）",
    )
    args = ap.parse_args()
    snap = build_snapshot()
    if args.json:
        print(json.dumps(snap, ensure_ascii=False, indent=2))
        return 0
    print(render_table(snap, check=args.check or bool(snap.get("issues"))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
