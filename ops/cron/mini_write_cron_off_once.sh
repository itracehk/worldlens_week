#!/bin/bash
# 單次：關 Mini cron 快訊寫作（軟停旗＋卸 mini_auto_full_cron）後自拆 crontab 標記行
# 用法：由 crontab 單行觸發（標記＝mini_write_cron_off_once）；禁常駐。
set -euo pipefail
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../.." && pwd -L)}"
LOG="${OUT_ROOT}/cronlogs/worldlens_auto_topic.log"
ON="${OUT_ROOT}/ops/cron/MINI_AUTO_TOPIC.on"
OFF="${OUT_ROOT}/ops/cron/MINI_AUTO_TOPIC.off"
TAG="mini_write_cron_off_once"
NOW="$(date '+%Y-%m-%d %H:%M %z')"
STAMP="$(date '+%Y%m%d_%H%M%S')"

mkdir -p "$(dirname "$LOG")"
{
  echo "==== MINI_WRITE_OFF_ONCE ${NOW} pid=$$ ===="
  if [[ -f "$ON" ]]; then
    mv "$ON" "${ON}.closed_${STAMP}" || rm -f "$ON"
  fi
  printf '%s\n' \
    "off" \
    "stopped_at=${NOW}" \
    "reason=scheduled_auto_off｜15:05｜mini_write_cron_off_once" \
    "host=$(hostname -s 2>/dev/null || hostname)" \
    "was=MINI_AUTO_TOPIC.on" \
    >"$OFF"
  # 硬卸寫作 crontab；保留出版 worldlens_queue_once
  if command -v crontab >/dev/null 2>&1; then
    TMP="$(mktemp)"
    crontab -l 2>/dev/null | grep -v "mini_auto_full_cron" | grep -v "${TAG}" >"$TMP" || true
    crontab "$TMP" || true
    rm -f "$TMP"
  fi
  echo "DONE: wrote .off；卸 mini_auto_full_cron＋自拆 ${TAG}"
  echo "==== MINI_WRITE_OFF_ONCE_DONE $(date '+%Y-%m-%d %H:%M:%S %z') ===="
} >>"$LOG" 2>&1
