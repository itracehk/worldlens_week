#!/usr/bin/env python3
"""各機定時工作正本 ops/host/<host_id>/HOST_JOBS.conf（[job.*] 區塊）。"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

from _paths import OUT  # noqa: E402

JOBS_CONF = "HOST_JOBS.conf"
FLASH_FULL_AUTO_JOB = "flash_full_auto"
LEGACY_FLASH_WRITE_JOB = "flash_write"
SECTION_RE = re.compile(r"^\s*\[job\.([^\]]+)\]\s*$")
GLOBAL_CRON = OUT / "ops" / "cron"


def parse_jobs_conf(path: Path) -> dict[str, dict[str, str]]:
    jobs: dict[str, dict[str, str]] = {}
    if not path.is_file():
        return jobs
    cur: str | None = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        m = SECTION_RE.match(raw.strip())
        if m:
            cur = m.group(1).strip()
            jobs.setdefault(cur, {})
            continue
        if not cur:
            continue
        line = raw.split("#", 1)[0].strip()
        if not line or "=" not in line:
            continue
        k, v = line.split("=", 1)
        jobs[cur][k.strip()] = v.strip()
    return jobs


def job_section(path: Path, job_id: str) -> dict[str, str]:
    return dict(parse_jobs_conf(path).get(job_id) or {})


def job_flash_full_auto_section(path: Path) -> dict[str, str]:
    """C01 定時正本區塊；相容舊 [job.flash_write]。"""
    s = job_section(path, FLASH_FULL_AUTO_JOB)
    if s:
        return s
    return job_section(path, LEGACY_FLASH_WRITE_JOB)


def job_enabled(section: dict[str, str], *, default: bool = True) -> bool:
    raw = (section.get("enabled") or "").strip().lower()
    if raw in ("0", "off", "false", "no"):
        return False
    if raw in ("1", "on", "true", "yes"):
        return True
    return default


def jobs_conf_path(host_dir: Path) -> Path:
    return host_dir / JOBS_CONF


def seed_jobs_conf(host_dir: Path) -> Path:
    """缺則從全域範本或舊雙 conf 合併。"""
    host_dir.mkdir(parents=True, exist_ok=True)
    dst = jobs_conf_path(host_dir)
    if dst.is_file():
        return dst
    tmpl = GLOBAL_CRON / JOBS_CONF
    if tmpl.is_file():
        shutil.copyfile(tmpl, dst)
        return dst
    _build_jobs_from_legacy(host_dir, dst)
    return dst


def _read_flat_kv(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def _build_jobs_from_legacy(host_dir: Path, dst: Path) -> None:
    w = _read_flat_kv(host_dir / "FLASH_WRITE_SCHEDULE.conf")
    p = _read_flat_kv(host_dir / "WEEK_PUBLISH_SCHEDULE.conf")
    if not w:
        w = _read_flat_kv(GLOBAL_CRON / "FLASH_WRITE_SCHEDULE.conf")
    if not p:
        p = _read_flat_kv(GLOBAL_CRON / "WEEK_PUBLISH_SCHEDULE.conf")
    lines = [
        "# 各機定時工作正本｜Asia/Taipei",
        "# 改 job 區塊後跑「開 cron Cron製作一次」",
        "",
        f"[job.{FLASH_FULL_AUTO_JOB}]",
        f"worker={FLASH_FULL_AUTO_JOB}",
        "enabled=1",
    ]
    for k, v in w.items():
        lines.append(f"{k}={v}")
    lines += [
        "",
        "# 範例：頻道上載（預設關；須對應 worker 上線後開）",
        "[job.upload_p007]",
        "worker=product_upload",
        "enabled=0",
        "product=P007",
        "channel=dahang_kuaixun",
        "interval_minutes=30",
        "",
    ]
    dst.write_text("\n".join(lines), encoding="utf-8")


def rel_jobs_conf(host_id: str) -> str:
    return f"ops/host/{host_id}/{JOBS_CONF}"