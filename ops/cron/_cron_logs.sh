#!/bin/bash
# Cron／產線日誌正本：${OUT_ROOT}/cronlogs/<檔名>
# 須已 export OUT_ROOT
wl_cron_log() {
  local name="${1:?log filename}"
  mkdir -p "${OUT_ROOT}/cronlogs"
  printf '%s/cronlogs/%s' "$OUT_ROOT" "$name"
}
wl_cron_lock() {
  local base="${1:?log filename}"
  wl_cron_log "${base%.log}.lock"
}