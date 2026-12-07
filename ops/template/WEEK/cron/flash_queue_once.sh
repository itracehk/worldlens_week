#!/bin/bash
# 快訊發佈 cron 入口｜已廢 2026-11-30（禁無頭批量上載）
set -e
_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -L)"
OUT_ROOT="${OUT_ROOT:-$(cd "${_SCRIPT_DIR}/../../../.." && pwd -L)}"
cd "${HOME}" || exit 1
export PATH="/usr/local/bin:/opt/local/bin:${HOME}/Library/Python/3.11/bin:${HOME}/.local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
# shellcheck source=/dev/null
source "$OUT_ROOT/ops/cron/_host_out_env.sh"
LOG="${OUT_ROOT}/cronlogs/worldlens_queue.log"
LOCK="${OUT_ROOT}/cronlogs/worldlens_queue.lock"
WITH_LOCK="$OUT_ROOT/ops/cron/run_with_lock.sh"
mkdir -p "${OUT_ROOT}/cronlogs"

{
  echo "[flash_queue_once] start $(date '+%Y-%m-%d %H:%M:%S')"
  echo "[flash_queue_once] OUT_ROOT=$OUT_ROOT"
  echo "[flash_queue_once] WORLDLENS_HOST=${WORLDLENS_HOST:-<unset>}"
} >>"$LOG"

if [[ ! -d "$OUT_ROOT/ops" || ! -f "$OUT_ROOT/ops/template/WEEK/queue_worker.sh" ]]; then
  echo "[flash_queue_once] MISS OUT" >>"$LOG"
  exit 1
fi

# shellcheck source=../../cron/_queue_abolished.sh
source "$OUT_ROOT/ops/cron/_queue_abolished.sh"
queue_abolished_skip "flash_queue_once" >>"$LOG" 2>&1
exit 0

if [[ -f "$OUT_ROOT/ops/launchd/MINI_QUEUE.off" ]]; then
  echo "[flash_queue_once] SKIP: MINI_QUEUE.off" >>"$LOG"
  exit 0
fi

if [[ ! -f "$OUT_ROOT/ops/template/WEEK/WEEK_CATALOG.json" ]]; then
  echo "[flash_queue_once] MISS WEEK_CATALOG" >>"$LOG"
  exit 1
fi

if [[ ! -x "$WITH_LOCK" ]]; then
  echo "[flash_queue_once] MISS run_with_lock.sh" >>"$LOG"
  exit 1
fi

export OUT_ROOT
export MAX_JOBS=5
set +e
/bin/bash "$WITH_LOCK" "$LOCK" /bin/bash "$OUT_ROOT/ops/template/WEEK/queue_worker.sh" --upload >>"$LOG" 2>&1
rc=$?
set -e
if [[ "$rc" -eq 75 ]]; then
  echo "[flash_queue_once] skip: lock held" >>"$LOG"
  exit 0
fi
exit "$rc"