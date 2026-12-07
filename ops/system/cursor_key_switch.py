#!/usr/bin/env python3
"""切換 Cursor 無頭預設 API key（jobs ↔ waan）＋驗 /v1/me。

用法（OUT 根）：
  python3 ops/system/cursor_key_switch.py           # 現況
  python3 ops/system/cursor_key_switch.py status
  python3 ops/system/cursor_key_switch.py jobs      # → worldlens.jobs
  python3 ops/system/cursor_key_switch.py waan      # → waanjehk

正本檔（讀取＝僅本槽 ops/secrets/A|B/）：
  cursor_api_key｜cursor_api_key_jobs｜cursor_api_key_waan
  寫入「現用」cursor_api_key → 僅本槽 ops/secrets/{A|B}/（並行兩機可不同現用）

禁：stdout／LOG 貼 key 正文。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from _paths import OPS, OUT  # noqa: E402
from secrets_env import resolve_secret_file, secrets_root  # noqa: E402

SECRETS = secrets_root(OPS)
ACTIVE_NAME = "cursor_api_key"
BANK_NAMES = {
    "jobs": "cursor_api_key_jobs",
    "waan": "cursor_api_key_waan",
}
ALIASES = {
    "jobs": "jobs",
    "job": "jobs",
    "worldlens": "jobs",
    "worldlensjobs": "jobs",
    "waan": "waan",
    "mini": "waan",
}


def _read_key(path: Path) -> str:
    if not path.is_file():
        raise SystemExit(f"MISS: {path.relative_to(OUT)}")
    key = path.read_text(encoding="utf-8").strip()
    if not key:
        raise SystemExit(f"EMPTY: {path.relative_to(OUT)}")
    return key


def _sha12(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _probe(key: str) -> dict:
    """GET /v1/me；失敗回 error 欄，不拋。"""
    try:
        proc = subprocess.run(
            [
                "curl",
                "-sS",
                "-H",
                f"Authorization: Bearer {key}",
                "-H",
                "Accept: application/json",
                "--max-time",
                "20",
                "https://api.cursor.com/v1/me",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return {"ok": False, "error": "curl missing"}
    if proc.returncode != 0:
        return {"ok": False, "error": (proc.stderr or proc.stdout or "curl fail")[:160]}
    try:
        data = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError:
        return {"ok": False, "error": f"bad json: {(proc.stdout or '')[:120]}"}
    if not isinstance(data, dict) or "userEmail" not in data and "apiKeyName" not in data:
        return {"ok": False, "error": f"unexpected: {json.dumps(data, ensure_ascii=False)[:160]}"}
    return {
        "ok": True,
        "apiKeyName": data.get("apiKeyName") or "",
        "userEmail": data.get("userEmail") or "",
        "userId": data.get("userId"),
        "createdAt": data.get("createdAt") or "",
    }


def _active_write_path() -> Path:
    return SECRETS / ACTIVE_NAME


def _bank_path(name: str) -> Path:
    return resolve_secret_file(BANK_NAMES[name], OPS)


def _match_slot(active_key: str) -> str:
    dig = _sha12(active_key)
    for slot in BANK_NAMES:
        path = _bank_path(slot)
        if path.is_file() and _sha12(_read_key(path)) == dig:
            return slot
    return "custom"


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".cursor_key_", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text.rstrip("\n") + "\n")
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.unlink(tmp)
            except OSError:
                pass


def _print_probe(label: str, info: dict) -> None:
    if info.get("ok"):
        print(
            f"{label}: OK  email={info.get('userEmail')}  "
            f"keyName={info.get('apiKeyName')}  userId={info.get('userId')}"
        )
    else:
        print(f"{label}: FAIL  {info.get('error')}")


def cmd_status() -> int:
    active = _active_write_path()
    active_read = resolve_secret_file(ACTIVE_NAME, OPS)
    print(f"active(write): {active.relative_to(OUT)}")
    if active_read.is_file():
        print(f"active(read):  {active_read.relative_to(OUT)}")
    if not active_read.is_file():
        print("active: MISSING")
        for name in BANK_NAMES:
            path = _bank_path(name)
            mark = "OK" if path.is_file() else "MISS"
            print(f"  bank {name}: {mark}  {path.relative_to(OUT)}")
        return 1
    key = _read_key(active_read)
    slot = _match_slot(key)
    mode = oct(active_read.stat().st_mode & 0o777) if active_read.is_file() else "?"
    print(f"slot:   {slot}  sha256[:12]={_sha12(key)}  perms={mode}")
    for name in BANK_NAMES:
        path = _bank_path(name)
        if not path.is_file():
            print(f"  bank {name}: MISS")
            continue
        same = "←ACTIVE" if _sha12(_read_key(path)) == _sha12(key) else ""
        off = OPS / "cron" / f"CURSOR_WEEKLY.{name}.off"
        weekly = "⚠WEEKLY_EMPTY" if off.is_file() else "pool?"
        print(f"  bank {name}: OK  {path.relative_to(OUT)}  {same}  {weekly}")
    _print_probe("probe", _probe(key))
    return 0


def cmd_switch(slot: str) -> int:
    src = _bank_path(slot)
    key = _read_key(src)
    active = _active_write_path()
    before = None
    active_read = resolve_secret_file(ACTIVE_NAME, OPS)
    if active_read.is_file():
        try:
            before = _match_slot(_read_key(active_read))
        except SystemExit:
            before = "broken"
    _atomic_write(active, key)
    info = _probe(key)
    _print_probe("probe", info)
    if not info.get("ok"):
        print(f"SWITCHED file→{slot} but /v1/me failed｜check key", file=sys.stderr)
        return 2
    print(f"switched: {before or '∅'} → {slot}  email={info.get('userEmail')}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="切換 Cursor 預設 API key（jobs/waan）")
    ap.add_argument(
        "target",
        nargs="?",
        default="status",
        help="status｜jobs｜waan（預設 status）",
    )
    args = ap.parse_args()
    raw = (args.target or "status").strip().lower()
    if raw in ("status", "who", "me", "?"):
        return cmd_status()
    slot = ALIASES.get(raw)
    if not slot:
        print(f"unknown target: {args.target!r}｜用 status｜jobs｜waan", file=sys.stderr)
        return 2
    return cmd_switch(slot)


if __name__ == "__main__":
    raise SystemExit(main())
