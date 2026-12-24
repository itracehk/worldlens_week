#!/bin/bash
# 非阻塞互斥鎖（macOS｜無 util-linux flock）→ 跑一次指令
# 用法：run_with_lock.sh <lockfile> <cmd> [args…]
# 出口：0＝cmd ok｜75＝鎖忙｜其餘＝cmd rc
set -euo pipefail

LOCK="${1:?lockfile}"
shift
[[ $# -ge 1 ]] || { echo "usage: $0 <lockfile> <cmd> [args…]" >&2; exit 2; }

PY3="/usr/local/bin/python3"
[[ -x "$PY3" ]] || PY3="$(command -v python3 || true)"
[[ -n "${PY3:-}" && -x "$PY3" ]] || { echo "MISS_PYTHON3" >&2; exit 1; }

# 傳 lock + argv 給 Python（fcntl 跨平台；Busy＝75）
export _WL_LOCK="$LOCK"
exec "$PY3" - "$@" <<'PY'
import fcntl, os, subprocess, sys

lock_path = os.environ["_WL_LOCK"]
cmd = sys.argv[1:]
fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o644)
try:
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    sys.exit(75)
# 鎖隨 fd／行程結束釋放；子行程跑完才 exit
rc = subprocess.call(cmd)
sys.exit(rc)
PY
