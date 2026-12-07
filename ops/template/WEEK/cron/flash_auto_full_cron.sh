#!/bin/bash
# Cron製作定時 → flash_silent_produce_once（正本｜快訊包內）
set -euo pipefail
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../../../.." && pwd -L)}"
# shellcheck source=/dev/null
source "$OUT_ROOT/ops/cron/_host_out_env.sh"
LOG="${OUT_ROOT}/cronlogs/worldlens_auto_topic.log"
ONCE="${OUT_ROOT}/ops/template/WEEK/cron/flash_silent_produce_once.sh"
WITH_LOCK="${OUT_ROOT}/ops/cron/run_with_lock.sh"

case "${WORLDLENS_HOST:-MBP}" in
  MINI)
    LOCK="/tmp/worldlens_mini_auto_full.lock"
    FALLBACK_ON="${OUT_ROOT}/ops/cron/MINI_AUTO_TOPIC.on"
    FALLBACK_OFF="${OUT_ROOT}/ops/cron/MINI_AUTO_TOPIC.off"
    TICK_LABEL=MINI_FULL_CRON
    OFF_MSG="MINI_AUTO_TOPIC.off（無 .on）"
    MISS_MSG="缺 MINI_AUTO_TOPIC.on"
    ;;
  *)
    LOCK="/tmp/worldlens_auto_full.lock"
    FALLBACK_ON="${OUT_ROOT}/ops/cron/MBP_AUTO_TOPIC.on"
    FALLBACK_OFF="${OUT_ROOT}/ops/cron/MBP_AUTO_TOPIC.off"
    TICK_LABEL=FULL_CRON
    OFF_MSG="MBP_AUTO_TOPIC.off（無 .on）"
    MISS_MSG="缺 MBP_AUTO_TOPIC.on"
    ;;
esac

HID="$(python3 -c "import sys; sys.path.insert(0,'${OUT_ROOT}/ops/system'); from host_registry import local_host_id; print(local_host_id())" 2>/dev/null || echo "")"
if [[ -n "$HID" && -f "${OUT_ROOT}/ops/host/${HID}/write.on" ]]; then
  ON="${OUT_ROOT}/ops/host/${HID}/write.on"
  OFF="${OUT_ROOT}/ops/host/${HID}/write.off"
else
  ON="$FALLBACK_ON"
  OFF="$FALLBACK_OFF"
fi

mkdir -p "${OUT_ROOT}/cronlogs"
{
  echo "==== ${TICK_LABEL}_TICK $(date '+%Y-%m-%d %H:%M:%S %z') pid=$$ ===="
  if [[ -f "$OFF" && ! -f "$ON" ]]; then
    echo "SKIP: ${OFF_MSG}"
    exit 0
  fi
  if [[ ! -f "$ON" ]]; then
    echo "SKIP: ${MISS_MSG}"
    exit 0
  fi
  if [[ -f "$OUT_ROOT/ops/cron/FLASH_W01_FULL_PIPELINE.off" ]]; then
    echo "SKIP: FLASH_W01_FULL_PIPELINE.off（C01/W01 已關）"
    exit 0
  fi
  daily_cap=2
  if [[ -f "$ON" ]]; then
    dc="$(grep -E '^daily_cap=' "$ON" 2>/dev/null | head -1 | cut -d= -f2- | tr -d '[:space:]')"
    [[ -n "$dc" && "$dc" =~ ^[0-9]+$ ]] && daily_cap="$dc"
  fi
  today="$(date '+%Y-%m-%d')"
  done_pat="${TICK_LABEL}_DONE ${today}"
  done_n=0
  if [[ -f "$LOG" ]]; then
    done_n="$(grep -cF "$done_pat" "$LOG" 2>/dev/null || true)"
    [[ -z "$done_n" || ! "$done_n" =~ ^[0-9]+$ ]] && done_n=0
  fi
  if [[ "$done_n" -ge "$daily_cap" ]]; then
    echo "SKIP: daily_cap=${daily_cap} 已滿（今日成功槽=${done_n}）"
    exit 0
  fi
  export FORCE_AUTO_TOPIC=1 FULL_PIPELINE=1 OUT_ROOT
  echo "WORLDLENS_HOST=${WORLDLENS_HOST:-<unset>}"
  if [[ "${WORLDLENS_HOST:-}" == MINI ]]; then
    export PATH="${HOME}/Library/Python/3.11/bin:/usr/local/bin:/opt/homebrew/bin:${HOME}/.local/bin:/usr/bin:/bin:${PATH:-}"
  fi
  set +e
  /bin/bash "$WITH_LOCK" "$LOCK" /bin/bash "$ONCE"
  rc=$?
  set -e
  if [[ $rc -eq 75 ]]; then
    echo "SKIP_BUSY: lock held rc=75"
    exit 0
  fi
  if [[ $rc -ne 0 ]]; then
    echo "SKIP_BUSY_OR_FAIL: once rc=$rc"
    exit 0
  fi
  echo "==== ${TICK_LABEL}_DONE $(date '+%Y-%m-%d %H:%M:%S %z') ===="
} >>"$LOG" 2>&1