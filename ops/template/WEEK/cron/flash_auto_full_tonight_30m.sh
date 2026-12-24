#!/bin/bash
# 今夜時程：21:30→00:00 每 30 分跑一次全流程（選題→寫稿→缺頭 OpenArt 免審→intake）
# 關 chat 可跑：nohup 本腳本；log → cronlogs/worldlens_auto_topic.log
set -euo pipefail

# 預設＝本腳本所在 OUT 的邏輯／link path（pwd -L；禁寫死本機絕對 path）
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../../../.." && pwd -L)}"
LOG="${OUT_ROOT}/cronlogs/worldlens_auto_topic.log"
LOCK="/tmp/worldlens_auto_full.lock"
ONCE="${OUT_ROOT}/ops/cron/flash_auto_full_once.sh"
WITH_LOCK="${OUT_ROOT}/ops/cron/run_with_lock.sh"
# 本地日：2026-11-19 21:30 … 23:30 ＋ 2026-11-20 00:00
SLOTS=(
  "2026-11-19 21:30:00"
  "2026-11-19 22:00:00"
  "2026-11-19 22:30:00"
  "2026-11-19 23:00:00"
  "2026-11-19 23:30:00"
  "2026-11-20 00:00:00"
)

mkdir -p "$(dirname "$LOG")"
export FORCE_AUTO_TOPIC=1 FULL_PIPELINE=1 OUT_ROOT

# 排序時槽（上面刻意可亂序）
IFS=$'\n' SLOTS_SORTED=($(printf '%s\n' "${SLOTS[@]}" | sort))
unset IFS

{
  echo "==== FULL_NIGHT_ARM $(date '+%Y-%m-%d %H:%M:%S %z') slots=${#SLOTS_SORTED[@]} pid=$$ ===="
  for slot in "${SLOTS_SORTED[@]}"; do
    target=$(date -j -f "%Y-%m-%d %H:%M:%S" "$slot" "+%s" 2>/dev/null || true)
    if [[ -z "${target:-}" ]]; then
      echo "BAD_SLOT: $slot"
      continue
    fi
    now=$(date "+%s")
    if (( now >= target )); then
      echo "SKIP_PAST_SLOT: $slot"
      continue
    fi
    wait=$((target - now))
    echo "==== FULL_NIGHT_WAIT $(date '+%Y-%m-%d %H:%M:%S %z') sleep=${wait}s fire_at=${slot} ===="
    sleep "$wait"
    echo "==== FULL_NIGHT_FIRE $(date '+%Y-%m-%d %H:%M:%S %z') slot=${slot} ===="
    # 禁重疊：上一輪未完則跳過本槽（勿雙 Agent）；鎖＝run_with_lock（fcntl）
    set +e
    /bin/bash "$WITH_LOCK" "$LOCK" /bin/bash "$ONCE"
    rc=$?
    set -e
    if [[ $rc -eq 75 ]]; then
      echo "SKIP_BUSY: lock held slot=${slot}"
    elif [[ $rc -ne 0 ]]; then
      echo "SKIP_BUSY_OR_FAIL: once slot=${slot} rc=$rc"
    else
      echo "==== FULL_NIGHT_SLOT_DONE $(date '+%Y-%m-%d %H:%M:%S %z') slot=${slot} ===="
    fi
  done
  echo "==== FULL_NIGHT_DONE $(date '+%Y-%m-%d %H:%M:%S %z') pid=$$ ===="
} >>"$LOG" 2>&1
