#!/usr/bin/env python3
"""G02 工作區版控（硬｜2026-12-07｜week）。

遠端：itracehk/worldlens_week（SSH Host github.worldlens-week）。
≠ G01 文稿庫。私密＝PRIVATE 外置樹；**構思禁區**＝chatlogs／thinkings／notes／runs/HANDOFF.md／RETRAIN／SESSION_*（底層邏輯絕禁外傳）｜另 ops/secrets、docs、cronlogs、migration_pack、flash_system_migration｜見 .gitignore。
失敗只印 [G02] skip，不擋產線。
"""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

CODE = "G02"
GIT_TIMEOUT_SEC = 60
_REMOTE_OK = re.compile(
    r"^(?:git@github(?:\.com|\.worldlens-[A-Za-z0-9-]+):[\w.-]+/[\w.-]+(?:\.git)?|"
    r"https://github\.com/[\w.-]+/[\w.-]+(?:\.git)?)$"
)
_ARCHIVE_BAN_MARKERS = (
    "_PRIVATE-ARCHIVE-OUTSIDE",
    "worldlens_week_PRIVATE-ARCHIVE-OUTSIDE",
)

# 底層邏輯／構思（硬｜絕禁 commit／push）
_LOGIC_BAN_EXACT = frozenset(
    {
        "runs/HANDOFF.md",
        "runs/RETRAIN.md",
        "chatlogs",
        "thinkings",
        "notes",
    }
)
_LOGIC_BAN_PREFIXES = (
    "chatlogs/",
    "thinkings/",
    "notes/",
    "runs/SESSION_",
)

_BAN_PATHS = (
    "ops/secrets/",
    "_PRIVATE-ARCHIVE-OUTSIDE/",
    "worldlens_week_PRIVATE-ARCHIVE-OUTSIDE/",
    "docs/",
    "notes/",
    "chatlogs/",
    "thinkings/",
    "runs/HANDOFF.md",
    "runs/RETRAIN.md",
    "runs/SESSION_",
    "cronlogs/",
    "migration_pack/",
    "flash_system_migration/",
    "exports/g01_public/",
)


def _out_root() -> Path:
    env = (os.environ.get("OUT_ROOT") or "").strip()
    if env:
        return Path(env)
    return Path(__file__).resolve().parents[3]


def _remote_file(out: Path) -> Path:
    return out / "ops" / "template" / "WEEK" / "G02_REMOTE.txt"


def read_remote(out: Path | None = None) -> str:
    root = out or _out_root()
    path = _remote_file(root)
    if not path.is_file():
        return ""
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if "@" in s and s.startswith("https://") and s.split("@", 1)[0].count(":") >= 1:
            print(f"[{CODE}] skip｜遠端含帳密，拒絕", flush=True)
            return ""
        if _REMOTE_OK.match(s):
            return s
        print(f"[{CODE}] skip｜遠端格式不收", flush=True)
        return ""
    return ""


def _git(out: Path, args: list[str], *, timeout: int = GIT_TIMEOUT_SEC) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(out), *args],
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _ensure_repo(out: Path, remote: str) -> bool:
    git_dir = out / ".git"
    try:
        if not git_dir.is_dir():
            init = _git(out, ["init", "-b", "main"])
            if init.returncode != 0:
                print(f"[{CODE}] skip｜git init {init.stderr.strip()[:180]}", flush=True)
                return False
            print(f"[{CODE}] git init main", flush=True)
        remotes = _git(out, ["remote"])
        names = {ln.strip() for ln in (remotes.stdout or "").splitlines() if ln.strip()}
        if "origin" not in names:
            _git(out, ["remote", "add", "origin", remote])
        else:
            _git(out, ["remote", "set-url", "origin", remote])
        return True
    except subprocess.TimeoutExpired:
        print(f"[{CODE}] skip｜git 逾時", flush=True)
        return False
    except OSError as exc:
        print(f"[{CODE}] skip｜{type(exc).__name__}: {exc}", flush=True)
        return False


def _path_hits_logic_ban(path: str) -> bool:
    """底層邏輯／構思／chatlogs／thinkings／notes — 絕禁上遠端。"""
    p = (path or "").strip().replace("\\", "/")
    if not p:
        return False
    if p in _LOGIC_BAN_EXACT:
        return True
    for prefix in _LOGIC_BAN_PREFIXES:
        if p.startswith(prefix):
            return True
    base = p.rsplit("/", 1)[-1]
    if base.startswith("HANDOFF") and p.startswith("runs/"):
        return True
    if base.startswith("RETRAIN") and p.startswith("runs/"):
        return True
    return False


def _path_hits_archive_ban(path: str) -> bool:
    p = (path or "").strip().replace("\\", "/")
    if not p:
        return False
    for marker in _ARCHIVE_BAN_MARKERS:
        if p == marker or p.startswith(marker + "/") or f"/{marker}/" in f"/{p}/":
            return True
    return False


def _staged_or_cached_ban(out: Path) -> list[str]:
    """已追蹤／將提交路徑若撞禁區→列出。"""
    hits: list[str] = []
    ls = _git(out, ["ls-files"])
    for line in (ls.stdout or "").splitlines():
        p = line.strip().replace("\\", "/")
        if _path_hits_archive_ban(p) or _path_hits_logic_ban(p):
            hits.append(p)
            continue
        for ban in _BAN_PATHS:
            if p == ban.rstrip("/") or p.startswith(ban):
                hits.append(p)
                break
        if "/secrets/" in f"/{p}/" or p.endswith(".mp4") or p.endswith(".mp3"):
            hits.append(p)
    return sorted(set(hits))[:40]


def status() -> None:
    try:
        out = _out_root()
        remote = read_remote(out)
        print(f"[{CODE}] OUT={out.name}", flush=True)
        print(f"[{CODE}] remote={remote or '（未設定）'}", flush=True)
        print(f"[{CODE}] goods_symlink={int((out / 'goods').is_symlink())}", flush=True)
        print(f"[{CODE}] docs_symlink={int((out / 'docs').is_symlink())}", flush=True)
        print(
            f"[{CODE}] archive_symlink={int((out / '_PRIVATE-ARCHIVE-OUTSIDE').is_symlink())}",
            flush=True,
        )
        print(
            f"[{CODE}] archive_named_symlink="
            f"{int((out / 'worldlens_week_PRIVATE-ARCHIVE-OUTSIDE').is_symlink())}",
            flush=True,
        )
        if not remote:
            return
        if not _ensure_repo(out, remote):
            return
        ban = _staged_or_cached_ban(out)
        if ban:
            print(f"[{CODE}] WARN tracked_ban={ban}", flush=True)
        else:
            print(f"[{CODE}] tracked_ban=0", flush=True)
        st = _git(out, ["status", "-sb"])
        print((st.stdout or st.stderr or "").rstrip() or f"[{CODE}] status empty", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[{CODE}] skip｜{type(exc).__name__}: {exc}", flush=True)


def push(*, message: str = "G02 workspace") -> None:
    try:
        out = _out_root()
        remote = read_remote(out)
        if not remote:
            print(f"[{CODE}] skip｜未設定遠端", flush=True)
            return
        if not (out / ".gitignore").is_file():
            print(f"[{CODE}] skip｜缺 .gitignore", flush=True)
            return
        if not _ensure_repo(out, remote):
            return
        _git(out, ["add", "-A"])
        ban = _staged_or_cached_ban(out)
        cached = _git(out, ["diff", "--cached", "--name-only"])
        for line in (cached.stdout or "").splitlines():
            p = line.strip().replace("\\", "/")
            if p.startswith("ops/secrets/") or p.endswith(".mp4") or p.endswith(".mp3"):
                ban.append(p)
            if (
                _path_hits_archive_ban(p)
                or _path_hits_logic_ban(p)
                or p in {
                "docs",
                "notes",
                "chatlogs",
                "thinkings",
                "cronlogs",
                "migration_pack",
                "flash_system_migration",
            }
            ) or p.startswith(
                (
                    "docs/",
                    "notes/",
                    "chatlogs/",
                    "thinkings/",
                    "cronlogs/",
                    "migration_pack/",
                    "flash_system_migration/",
                )
            ):
                ban.append(p)
        ban = sorted(set(ban))
        if ban:
            print(f"[{CODE}] skip｜禁區進暫存 {ban[:20]}", flush=True)
            _git(out, ["reset", "HEAD"])
            return
        diff = _git(out, ["diff", "--cached", "--quiet"])
        if diff.returncode == 0:
            print(f"[{CODE}] 無新提交內容", flush=True)
        else:
            commit = _git(
                out,
                [
                    "-c",
                    "user.name=itracehk",
                    "-c",
                    "user.email=itracehk@users.noreply.github.com",
                    "commit",
                    "-m",
                    message,
                ],
            )
            if commit.returncode != 0:
                err = (commit.stderr or commit.stdout or "").strip()[:200]
                print(f"[{CODE}] skip｜commit {err}", flush=True)
                return
            print(f"[{CODE}] commit ok", flush=True)
        push_r = _git(out, ["push", "-u", "origin", "HEAD:main"], timeout=180)
        if push_r.returncode != 0:
            err = (push_r.stderr or push_r.stdout or "").strip().replace("\n", " ")[:220]
            print(f"[{CODE}] skip｜push {err}", flush=True)
            return
        print(f"[{CODE}] push ok → {remote}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[{CODE}] skip｜{type(exc).__name__}: {exc}", flush=True)


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="G02 工作區版控（≠ G01 文稿）")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--push", action="store_true")
    ap.add_argument("--message", default="G02 workspace")
    args = ap.parse_args()
    if args.push:
        push(message=args.message)
        return 0
    if args.status:
        status()
        return 0
    print(f"[{CODE}] 待命｜--status｜--push｜遠端見 G02_REMOTE.txt", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
