#!/bin/bash
# 本機（MBP）cron 入口｜已廢 2026-11-30（隊列／無頭批量發佈）
# 單集：run_episode.sh goods/week/<slug> --upload-only
# 鎖：ops/cron/run_with_lock.sh（Python fcntl｜禁 /usr/bin/flock）
# 軟停：ops/cron/MBP_QUEUE.off
# 常態交 Mini；本機＝測通／除錯。禁與 Mini 出版 cron 同時開（同一 queue[]）。

set -e
_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -L)"
OUT_ROOT="${OUT_ROOT:-$(cd "${_SCRIPT_DIR}/../.." && pwd -L)}"
cd "${HOME}" || exit 1
export PATH="/usr/local/bin:/opt/local/bin:${HOME}/Library/Python/3.11/bin:${HOME}/.local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
# shellcheck source=_host_out_env.sh
source "$OUT_ROOT/ops/cron/_host_out_env.sh"
LOG="${OUT_ROOT}/cronlogs/worldlens_mbp_queue.log"
LOCK="${OUT_ROOT}/cronlogs/worldlens_mbp_queue.lock"
WITH_LOCK="$OUT_ROOT/ops/cron/run_with_lock.sh"
OFF="$OUT_ROOT/ops/cron/MBP_QUEUE.off"
mkdir -p "${HOME}/Library/Logs"

{
  echo "[mbp_queue_once] start $(date '+%Y-%m-%d %H:%M:%S')"
  echo "[mbp_queue_once] OUT_ROOT=$OUT_ROOT -> $(readlink "$OUT_ROOT" 2>/dev/null || echo '(not symlink)')"
  echo "[mbp_queue_once] WORLDLENS_HOST=${WORLDLENS_HOST:-<unset>}"
} >>"$LOG"

if [[ ! -d "$OUT_ROOT/ops" || ! -f "$OUT_ROOT/ops/template/WEEK/queue_worker.sh" ]]; then
  echo "[mbp_queue_once] MISS OUT — 檢查 Open Folder／link path" >>"$LOG"
  exit 1
fi

if [[ -f "$OFF" ]]; then
  echo "[mbp_queue_once] SKIP: MBP_QUEUE.off $(date '+%Y-%m-%d %H:%M:%S')" >>"$LOG"
  exit 0
fi

# shellcheck source=_queue_abolished.sh
source "$OUT_ROOT/ops/cron/_queue_abolished.sh"
queue_abolished_skip "mbp_queue_once" | tee -a "$LOG"
exit 0

# --- 以下 unreachable（隊列已廢）---
# 血淚 2026-11-23：同 Mini once — 須＝queue_worker 正本路；禁舊 runs/WEEK_CATALOG
if [[ ! -f "$OUT_ROOT/ops/template/WEEK/WEEK_CATALOG.json" ]]; then
  echo "[mbp_queue_once] MISS WEEK_CATALOG — 缺 ops/template/WEEK/WEEK_CATALOG.json" >>"$LOG"
  exit 1
fi

if [[ ! -x "$WITH_LOCK" ]]; then
  echo "[mbp_queue_once] MISS run_with_lock.sh: $WITH_LOCK" >>"$LOG"
  exit 1
fi

export OUT_ROOT
export MAX_JOBS=5
set +e
if [[ -t 1 && "${WORLDLENS_PIPELINE_QUIET:-}" != "1" ]]; then
  echo "快訊發佈｜即時＋${LOG}｜tail -f ${LOG}" >&2
  /bin/bash "$WITH_LOCK" "$LOCK" /bin/bash "$OUT_ROOT/ops/template/WEEK/queue_worker.sh" --upload 2>&1 | tee -a "$LOG"
  rc="${PIPESTATUS[0]}"
else
  /bin/bash "$WITH_LOCK" "$LOCK" /bin/bash "$OUT_ROOT/ops/template/WEEK/queue_worker.sh" --upload >>"$LOG" 2>&1
  rc=$?
fi
set -e
if [[ "$rc" -eq 75 ]]; then
  echo "[mbp_queue_once] skip：另一工人持鎖 $LOCK" >>"$LOG"
  exit 0
fi
exit "$rc"
