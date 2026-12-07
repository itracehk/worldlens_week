#!/bin/bash
# 關 cron 產線管理｜只卸本機 crontab
set -euo pipefail

OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../.." && pwd -L)}"
source "${OUT_ROOT}/ops/cron/_cron_common.sh"

DRY_RUN=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=1; shift ;;
    --no-ssh) shift ;;
    -h | --help) sed -n '1,5p' "$0"; exit 0 ;;
    *) echo "ERR: $1" >&2; exit 2 ;;
  esac
done

REASON="關 cron 產線管理"
now="$(_cron_now)"
ts="$(_cron_stamp)"
h="$(_cron_host_local)"

echo "==== cron_mini_pipeline_off ===="

if [[ "$DRY_RUN" == 1 ]]; then
  echo "[dry] $REASON"
  exit 0
fi

on="${OUT_ROOT}/ops/cron/MINI_PIPELINE_STATUS.on"
off="${OUT_ROOT}/ops/cron/MINI_PIPELINE_STATUS.off"
[[ -f "$on" ]] && mv "$on" "${on}.closed_${ts}"
{
  echo off
  echo "stopped_at=${now}"
  echo "reason=${REASON}"
  echo "host=${h}"
} >"$off"

tmp="$(mktemp)"
crontab -l 2>/dev/null | _cron_strip_marker 'mini_pipeline_status_cron' >"$tmp" || true
crontab "$tmp" 2>/dev/null || true
rm -f "$tmp"

echo "CHECK $(_cron_soft_flags_line)"
echo "==== cron_mini_pipeline_off DONE ===="