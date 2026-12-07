#!/usr/bin/env python3
"""確保目前 interpreter 有 YouTube／Google 套件；否則嘗試换 Python 再 exec。

雙機（MBP／Mini）安全：
  - 目前已有套件 → 直接 OK
  - 缺套件但 PATH 上有「另一個」含套件的 python3* → re-exec
  - 兩邊都沒有 → **軟略過**（return False），禁 FATAL 拖垮 Mini 出版／掃碟
  - 禁絕對 path／禁寫死 OUT／Users／Homebrew 安裝點；候選＝PATH＋sys.executable

迴圈防護：環境變數 WORLDLENS_YT_PYTHON_OK=1。
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

_ENV = "WORLDLENS_YT_PYTHON_OK"
_PROBE = "import googleapiclient.discovery, google.oauth2.credentials"


def _has_yt_libs() -> bool:
    try:
        import google.oauth2.credentials  # noqa: F401
        import googleapiclient.discovery  # noqa: F401

        return True
    except ImportError:
        return False


def _candidates() -> list[str]:
    """只認 PATH 目錄裡的 python3*／目前 interpreter；禁硬編碼安裝點。"""
    out: list[str] = []
    seen: set[str] = set()

    def add(raw: str | None) -> None:
        if not raw:
            return
        try:
            p = str(Path(raw).resolve())
        except OSError:
            return
        if p in seen:
            return
        path = Path(p)
        if not path.is_file() or not os.access(path, os.X_OK):
            return
        seen.add(p)
        out.append(p)

    add(sys.executable)
    for name in (
        "python3",
        "python3.13",
        "python3.12",
        "python3.11",
        "python3.10",
        "python3.9",
    ):
        add(shutil.which(name))
    # 掃 PATH 各目錄（同一名字可能多份；which 只回第一個）
    for dir_s in (os.environ.get("PATH") or "").split(os.pathsep):
        if not dir_s:
            continue
        d = Path(dir_s)
        if not d.is_dir():
            continue
        try:
            names = sorted(d.iterdir(), key=lambda x: x.name)
        except OSError:
            continue
        for child in names:
            n = child.name
            if n == "python3" or (n.startswith("python3.") and n[8:].replace(".", "").isdigit()):
                add(str(child))
    return out


def _probe(exe: str) -> bool:
    try:
        r = subprocess.run(
            [exe, "-c", _PROBE],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return r.returncode == 0


def ensure_yt_python(*, label: str = "yt-python", fatal: bool = False) -> bool:
    """True＝可用（或已 re-exec）；False＝本機無套件→呼叫端應軟略過線上。

    fatal=True 僅 CLI 自測用；產線預設 False（Mini 安全）。
    """
    if os.environ.get(_ENV) == "1" or _has_yt_libs():
        os.environ[_ENV] = "1"
        return True

    cur = ""
    try:
        cur = str(Path(sys.executable).resolve())
    except OSError:
        cur = sys.executable or ""

    for exe in _candidates():
        if exe == cur:
            continue
        if not _probe(exe):
            continue
        print(
            f"[{label}] re-exec → {exe}（原 {cur or sys.executable} 缺 googleapiclient）",
            flush=True,
        )
        env = os.environ.copy()
        env[_ENV] = "1"
        os.execve(exe, [exe, *sys.argv], env)

    msg = (
        f"[{label}] 無 googleapiclient｜目前={cur or sys.executable}｜"
        f"線上軟略過（掃碟／出版不因此失敗）"
    )
    if fatal:
        print(
            msg.replace("線上軟略過（掃碟／出版不因此失敗）", "FATAL"),
            file=sys.stderr,
            flush=True,
        )
        raise SystemExit(2)
    print(msg, flush=True)
    return False


if __name__ == "__main__":
    ok = ensure_yt_python(label="ensure_yt_python", fatal=False)
    print("ok" if ok else "missing", sys.executable)
    raise SystemExit(0 if ok else 1)
