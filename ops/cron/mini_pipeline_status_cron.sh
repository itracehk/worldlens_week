#!/bin/bash
# 當前 OUT｜產線管理定時（信＋TG｜每小時 :15｜Cloudflare Pages 已下線）
# crontab：ops/cron/MINI_PIPELINE_STATUS_CRONTAB.snippet
# 軟停：ops/cron/MINI_PIPELINE_STATUS.off（無 .on）／缺 .on＝SKIP
# 硬：預設不打 YT（pipeline_status_print 用 DB｜全庫線上＝口令「同步線上數據」）
set -euo pipefail
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../.." && pwd -L)}"
# shellcheck source=_host_out_env.sh
source "$OUT_ROOT/ops/cron/_host_out_env.sh"
LOG="${OUT_ROOT}/cronlogs/worldlens_pipeline_status.log"
LOCK="/tmp/worldlens_mini_pipeline_status.lock"
ON="${OUT_ROOT}/ops/cron/MINI_PIPELINE_STATUS.on"
OFF="${OUT_ROOT}/ops/cron/MINI_PIPELINE_STATUS.off"
WITH_LOCK="${OUT_ROOT}/ops/cron/run_with_lock.sh"
PY3="/usr/local/bin/python3"
[[ -x "$PY3" ]] || PY3="$(command -v python3 || true)"

mkdir -p "$(dirname "$LOG")"
{
  echo "==== MINI_PIPELINE_STATUS_TICK $(date '+%Y-%m-%d %H:%M:%S %z') pid=$$ ===="
  if [[ -f "$OFF" && ! -f "$ON" ]]; then
    echo "SKIP: MINI_PIPELINE_STATUS.off（無 .on）"
    exit 0
  fi
  if [[ ! -f "$ON" ]]; then
    echo "SKIP: 缺 MINI_PIPELINE_STATUS.on"
    exit 0
  fi
  if [[ -z "${PY3:-}" || ! -x "$PY3" ]]; then
    echo "FAIL: 缺 python3"
    exit 1
  fi
  export OUT_ROOT
  export PATH="${HOME}/Library/Python/3.11/bin:/usr/local/bin:/opt/homebrew/bin:${HOME}/.local/bin:/usr/bin:/bin:${PATH:-}"

  echo "online=skip（產線管理預設 DB｜不打 YT）"
  set +e
  /bin/bash "$WITH_LOCK" "$LOCK" \
    "$PY3" "${OUT_ROOT}/ops/system/pipeline_status_print.py" --cron
  rc=$?
  set -e
  if [[ $rc -eq 75 ]]; then
    echo "SKIP_BUSY: lock held rc=75"
    exit 0
  fi
  if [[ $rc -ne 0 ]]; then
    echo "FAIL: pipeline_status_print rc=$rc"
    exit 0
  fi
  echo "==== MINI_PIPELINE_STATUS_DONE $(date '+%Y-%m-%d %H:%M:%S %z') ===="
} >>"$LOG" 2>&1
