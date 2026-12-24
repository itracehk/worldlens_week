#!/bin/bash
# Cron發佈＝已廢（2026-11-30｜禁無頭批量上載）
set -euo pipefail
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../../../.." && pwd -L)}"
export OUT_ROOT
LOG="${OUT_ROOT}/cronlogs/worldlens_silent_publish.log"
mkdir -p "${OUT_ROOT}/cronlogs"
# shellcheck source=../../cron/_queue_abolished.sh
source "${OUT_ROOT}/ops/cron/_queue_abolished.sh"
queue_abolished_skip "flash_silent_publish_once" >>"${LOG}" 2>&1
exit 0
LOCK="/tmp/worldlens_silent_publish.lock"
WITH_LOCK="${OUT_ROOT}/ops/cron/run_with_lock.sh"
mkdir -p "${OUT_ROOT}/cronlogs"
{
  echo "==== SILENT_PUBLISH $(date '+%Y-%m-%d %H:%M:%S %z') ===="
  set +e
  /bin/bash "$WITH_LOCK" "$LOCK" /bin/bash "$OUT_ROOT/ops/template/WEEK/queue_worker.sh" --upload
  rc=$?
  set -e
  echo "SILENT_PUBLISH_RC=$rc"
  exit "$rc"
} >>"$LOG" 2>&1