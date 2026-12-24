#!/bin/bash
# 關 Cron發佈
set -euo pipefail
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../.." && pwd -L)}"
source "${OUT_ROOT}/ops/cron/_cron_common.sh"
export WL_HOST_SKIP_REGISTER=1
source "${OUT_ROOT}/ops/cron/_host_out_env.sh"
PROFILE="$(_cron_detect_profile)"
HOST_LABEL="$(_cron_host_label)"
REASON="關 Cron發佈｜host=${HOST_LABEL}"
now="$(_cron_stamp)"
hdir="$(_cron_host_tree)"
echo "==== cron_flash_publish_off ===="
if [[ -f "${hdir}/publish.on" ]]; then
  mv "${hdir}/publish.on" "${hdir}/publish.on.closed_${now}"
fi
printf '%s\n' off "stopped_at=$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "reason=${REASON}" "host=$(_cron_host_local)" \
  >"${hdir}/publish.off"
printf '%s\n' off "reason=${REASON}" >"${OUT_ROOT}/ops/cron/MBP_QUEUE.off"
tmp="$(mktemp)"
if [[ "$PROFILE" == "mini" ]]; then
  crontab -l 2>/dev/null | _cron_strip_marker 'worldlens_queue_once' >"$tmp" || true
else
  crontab -l 2>/dev/null | _cron_strip_marker 'mbp_queue_once' >"$tmp" || true
fi
crontab "$tmp" 2>/dev/null || true
rm -f "$tmp"
_cron_emit cron_stop "${REASON}"
_cron_register_host "cron_flash_publish_off"
echo "==== cron_flash_publish_off DONE ===="