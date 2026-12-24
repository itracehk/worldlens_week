#!/usr/bin/env python3
"""G01 文稿倉版控（硬｜2026-12-09｜week｜跨機共享）。

遠端：itracehk/worldlens_flash_goods_text — **機與機之間共享 goods 文字＋營運狀態**（pull／push）。
含：`topic`／講稿／`_PRODUCT_DISCARDED.md`／`upload/yt_upload_result*`／`upload/upload_history.json`／`upload/deleted/`。
本機：OUT/goods → symlink 進該倉 goods/；push 後他機 pull → OUT「同步 goods→DB」鏡像上載史。
≠ G02 工作區。禁媒體／secrets。失敗只印 [G01] skip，不擋產線。
"""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

CODE = "G01"
GIT_TIMEOUT_SEC = 60
_REMOTE_OK = re.compile(
    r"^(?:git@github(?:\.com|\.worldlens[-_][A-Za-z0-9_-]+):[\w.-]+/[\w.-]+(?:\.git)?|"
    r"https://github\.com/[\w.-]+/[\w.-]+(?:\.git)?)$"
)
_MEDIA_EXT = (
    ".mp4",
    ".mp3",
    ".wav",
    ".mov",
    ".m4a",
    ".aac",
    ".flac",
    ".ogg",
    ".webm",
    ".mkv",
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".gif",
    ".tif",
    ".tiff",
    ".bmp",
    ".ico",
    ".psd",
    ".ass",
    ".srt",
    ".vtt",
)
_BAN_PREFIX = (
    "ops/secrets/",
    "_PRIVATE-ARCHIVE-OUTSIDE/",
    "worldlens_week_PRIVATE-ARCHIVE-OUTSIDE/",
)


def _out_root() -> Path:
    env = (os.environ.get("OUT_ROOT") or "").strip()
    if env:
        return Path(env)
    return Path(__file__).resolve().parents[3]


def _remote_file(out: Path) -> Path:
    return out / "ops" / "template" / "WEEK" / "G01_REMOTE.txt"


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


def resolve_goods_repo(out: Path | None = None) -> Path | None:
    """OUT/goods symlink → goods_text 倉根；否則 sibling worldlens_flash_goods_text。"""
    root = out or _out_root()
    goods = root / "goods"
    try:
        if goods.is_symlink() or goods.is_dir():
            real = goods.resolve()
            if real.name == "goods" and (real.parent / ".git").exists():
                return real.parent
    except OSError:
        pass
    sibling = root.parent / "worldlens_flash_goods_text"
    if (sibling / ".git").exists():
        return sibling
    return None


def _git(repo: Path, args: list[str], *, timeout: int = GIT_TIMEOUT_SEC) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _ensure_origin(repo: Path, remote: str) -> bool:
    try:
        remotes = _git(repo, ["remote"])
        names = {ln.strip() for ln in (remotes.stdout or "").splitlines() if ln.strip()}
        if "origin" not in names:
            add = _git(repo, ["remote", "add", "origin", remote])
            if add.returncode != 0:
                print(f"[{CODE}] skip｜remote add {(add.stderr or '')[:160]}", flush=True)
                return False
        else:
            _git(repo, ["remote", "set-url", "origin", remote])
        return True
    except subprocess.TimeoutExpired:
        print(f"[{CODE}] skip｜git 逾時", flush=True)
        return False
    except OSError as exc:
        print(f"[{CODE}] skip｜{type(exc).__name__}: {exc}", flush=True)
        return False


def _path_banned(p: str) -> bool:
    n = p.replace("\\", "/")
    for ban in _BAN_PREFIX:
        if n == ban.rstrip("/") or n.startswith(ban):
            return True
    low = n.casefold()
    for ext in _MEDIA_EXT:
        if low.endswith(ext):
            return True
    if "/secrets/" in f"/{n}/":
        return True
    return False


def _banned_paths(repo: Path) -> list[str]:
    hits: list[str] = []
    ls = _git(repo, ["ls-files"])
    for line in (ls.stdout or "").splitlines():
        p = line.strip()
        if p and _path_banned(p):
            hits.append(p)
    cached = _git(repo, ["diff", "--cached", "--name-only"])
    for line in (cached.stdout or "").splitlines():
        p = line.strip()
        if p and _path_banned(p):
            hits.append(p)
    return sorted(set(hits))[:40]


def status() -> None:
    try:
        out = _out_root()
        remote = read_remote(out)
        repo = resolve_goods_repo(out)
        print(f"[{CODE}] OUT={out.name}", flush=True)
        print(f"[{CODE}] remote={remote or '（未設定）'}", flush=True)
        print(f"[{CODE}] repo={repo or '（未找到 goods_text）'}", flush=True)
        print(f"[{CODE}] goods_symlink={int((out / 'goods').is_symlink())}", flush=True)
        if not repo:
            return
        if remote and not _ensure_origin(repo, remote):
            return
        ban = _banned_paths(repo)
        if ban:
            print(f"[{CODE}] WARN tracked_ban={ban}", flush=True)
        else:
            print(f"[{CODE}] tracked_ban=0", flush=True)
        st = _git(repo, ["status", "-sb"])
        print((st.stdout or st.stderr or "").rstrip() or f"[{CODE}] status empty", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[{CODE}] skip｜{type(exc).__name__}: {exc}", flush=True)


def pull() -> None:
    try:
        out = _out_root()
        remote = read_remote(out)
        repo = resolve_goods_repo(out)
        if not repo:
            print(f"[{CODE}] skip｜找不到 worldlens_flash_goods_text", flush=True)
            return
        if not remote:
            print(f"[{CODE}] skip｜未設定遠端（G01_REMOTE.txt）", flush=True)
            return
        if not _ensure_origin(repo, remote):
            return
        r = _git(repo, ["pull", "--ff-only", "origin", "main"], timeout=180)
        if r.returncode != 0:
            err = (r.stderr or r.stdout or "").strip().replace("\n", " ")[:220]
            print(f"[{CODE}] skip｜pull {err}", flush=True)
            return
        print(f"[{CODE}] pull ok ← {remote}", flush=True)
        print(
            f"[{CODE}] 跨機狀態＝goods/week/*/upload/（history／deleted／yt_upload_result）｜勿靠 WEEK_CATALOG 傳機",
            flush=True,
        )
        print(
            f"[{CODE}] 可選本機 O25：python3 ops/template/WEEK/flash_upload_history_goods.py --refresh-local-catalog-all",
            flush=True,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"[{CODE}] skip｜{type(exc).__name__}: {exc}", flush=True)


def push(*, message: str = "G01 goods_text") -> None:
    try:
        out = _out_root()
        remote = read_remote(out)
        repo = resolve_goods_repo(out)
        if not repo:
            print(f"[{CODE}] skip｜找不到 worldlens_flash_goods_text", flush=True)
            return
        if not remote:
            print(f"[{CODE}] skip｜未設定遠端（G01_REMOTE.txt）", flush=True)
            return
        if not (repo / ".gitignore").is_file():
            print(f"[{CODE}] skip｜缺 .gitignore", flush=True)
            return
        if not _ensure_origin(repo, remote):
            return
        _git(repo, ["add", "-A"])
        ban = _banned_paths(repo)
        if ban:
            print(f"[{CODE}] skip｜禁區進暫存 {ban[:20]}", flush=True)
            _git(repo, ["reset", "HEAD"])
            return
        diff = _git(repo, ["diff", "--cached", "--quiet"])
        if diff.returncode == 0:
            print(f"[{CODE}] 無新提交內容", flush=True)
        else:
            commit = _git(
                repo,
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
        push_r = _git(repo, ["push", "-u", "origin", "HEAD:main"], timeout=180)
        if push_r.returncode != 0:
            err = (push_r.stderr or push_r.stdout or "").strip().replace("\n", " ")[:220]
            print(f"[{CODE}] skip｜push {err}", flush=True)
            return
        print(f"[{CODE}] push ok → {remote}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[{CODE}] skip｜{type(exc).__name__}: {exc}", flush=True)


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="G01 文稿倉版控（goods_text｜≠ G02）")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--push", action="store_true")
    ap.add_argument("--pull", action="store_true")
    ap.add_argument("--message", default="G01 goods_text")
    args = ap.parse_args()
    if args.push:
        push(message=args.message)
        return 0
    if args.pull:
        pull()
        return 0
    if args.status:
        status()
        return 0
    print(f"[{CODE}] 待命｜--status｜--push｜--pull｜遠端見 G01_REMOTE.txt", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())