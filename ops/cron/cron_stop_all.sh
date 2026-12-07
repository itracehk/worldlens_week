#!/bin/bash
# 關停全部背景 cron｜僅本機（禁 SSH 他機）
set -euo pipefail

OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../.." && pwd -L)}"
DRY_RUN=0
NO_EVENT=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=1 ;;
    --no-event) NO_EVENT=1 ;;
    --no-ssh) echo "WARN: --no-ssh 已廢（向來只本機）" >&2 ;;
    -h | --help)
      echo "用法: OUT_ROOT=\"\$(pwd -L)\" $0 [--dry-run] [--no-event]"
      exit 0
      ;;
    *) echo "未知參數: $1" >&2; exit 2 ;;
  esac
  shift
done

source "${OUT_ROOT}/ops/cron/_cron_common.sh"
PROFILE="$(_cron_detect_profile)"

_WL_MARKERS='worldlens|flash_auto_full_cron|mini_auto_full_cron|mbp_auto_full_cron|worldlens_queue_once|mbp_queue_once|mini_pipeline_status_cron|mini_write_cron_off_once'

_now() { date '+%Y-%m-%d %H:%M %z'; }
_stamp() { date '+%Y%m%d_%H%M%S'; }
_host() { _cron_host_local; }

_filter_crontab_text() {
  while IFS= read -r line || [[ -n "$line" ]]; do
    if [[ "$line" =~ ${_WL_MARKERS} ]]; then
      continue
    fi
    printf '%s\n' "$line"
  done
}

_write_off_from_on() {
  local rel_on="$1" rel_off="$2" sublabel="$3"
  local on="${OUT_ROOT}/${rel_on}"
  local off="${OUT_ROOT}/${rel_off}"
  local ts now h was
  ts="$(_stamp)"
  now="$(_now)"
  h="$(_host)"
  was="was=no_$(basename "$rel_on")"
  [[ -f "$on" ]] && { was="was=$(basename "$rel_on")"; [[ "$DRY_RUN" != 1 ]] && mv "$on" "${on}.closed_${ts}"; }
  [[ "$DRY_RUN" == 1 ]] && return 0
  mkdir -p "$(dirname "$off")"
  printf '%s\n' off "stopped_at=${now}" "reason=關停全部背景 cron｜${sublabel}" "host=${h}" "$was" >"$off"
}

_strip_local_crontab() {
  command -v crontab >/dev/null 2>&1 || return 0
  local tmp
  tmp="$(mktemp)"
  crontab -l 2>/dev/null | _filter_crontab_text >"$tmp" || true
  [[ "$DRY_RUN" == 1 ]] && { rm -f "$tmp"; return 0; }
  crontab "$tmp" 2>/dev/null || true
  rm -f "$tmp"
}

echo "==== cron_stop_all OUT_ROOT=$OUT_ROOT profile=$PROFILE dry=$DRY_RUN ===="

_write_off_from_on "ops/cron/MBP_AUTO_TOPIC.on" "ops/cron/MBP_AUTO_TOPIC.off" "寫作/MBP旗"
_write_off_from_on "ops/cron/MINI_AUTO_TOPIC.on" "ops/cron/MINI_AUTO_TOPIC.off" "寫作/MINI旗"
printf '%s\n' off "stopped_at=$(_now)" "host=$(_host)" >"${OUT_ROOT}/ops/cron/MBP_QUEUE.off" 2>/dev/null || true
_write_off_from_on "ops/launchd/MINI_QUEUE.on" "ops/launchd/MINI_QUEUE.off" "出版/MINI旗"
_write_off_from_on "ops/cron/MINI_PIPELINE_STATUS.on" "ops/cron/MINI_PIPELINE_STATUS.off" "產線管理"

_strip_local_crontab

summary="$(crontab -l 2>/dev/null | grep -E "${_WL_MARKERS}" | wc -l | tr -d ' ' || echo 0)"
echo "CHECK 本機 worldlens crontab 行=${summary}"

if [[ "$NO_EVENT" != 1 && "$DRY_RUN" != 1 ]]; then
  CRON_NO_EVENT=0
  _cron_emit cron_stop "關停全部背景 cron｜profile=${PROFILE}｜本機行=${summary}"
fi

echo "==== cron_stop_all DONE ===="