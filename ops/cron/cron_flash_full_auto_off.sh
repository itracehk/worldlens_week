#!/bin/bash
# 關 Cron製作｜只卸製作定時（禁連帶卸 Cron發佈）
set -euo pipefail

OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../.." && pwd -L)}"
source "${OUT_ROOT}/ops/cron/_cron_common.sh"
export WL_HOST_SKIP_REGISTER=1
# shellcheck source=_host_out_env.sh
source "${OUT_ROOT}/ops/cron/_host_out_env.sh"

DRY_RUN=0
CRON_NO_EVENT=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=1; shift ;;
    --no-event) CRON_NO_EVENT=1; shift ;;
    --host) shift 2 || shift ;;
    -h | --help)
      echo "用法: OUT_ROOT=\"\$(pwd -L)\" $0 [--dry-run] [--no-event]"
      exit 0
      ;;
    *) echo "未知參數: $1" >&2; exit 2 ;;
  esac
done

PROFILE="$(_cron_detect_profile)"
HOST_LABEL="$(_cron_host_label)"
REASON="關 Cron製作｜host=${HOST_LABEL}"
now="$(_cron_now)"
ts="$(_cron_stamp)"
h="$(_cron_host_local)"

echo "==== cron_flash_full_auto_off host=$HOST_LABEL ===="

if [[ "$DRY_RUN" == 1 ]]; then
  echo "[dry] $REASON"
  exit 0
fi

hdir="$(_cron_host_tree)"
on="${hdir}/write.on"
off="${hdir}/write.off"
was="was=no_write.on"
[[ -f "$on" ]] && { was="was=$(basename "$on")"; mv "$on" "${on}.closed_${ts}"; }
printf '%s\n' off "stopped_at=${now}" "reason=${REASON}" "host=${h}" "$was" >"$off"
_cron_strip_local_profile_write

n="$(_cron_wl_line_count_local)"
note="${REASON}｜$(_cron_soft_flags_line)｜本機行=${n}"
echo "CHECK $note"
_cron_emit cron_stop "$note"
_cron_register_host "cron_flash_full_auto_off"
echo "==== cron_flash_full_auto_off DONE ===="