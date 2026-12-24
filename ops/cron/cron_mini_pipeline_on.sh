#!/bin/bash
# 開 cron 產線管理｜只裝本機 crontab
set -euo pipefail

OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../.." && pwd -L)}"
source "${OUT_ROOT}/ops/cron/_cron_common.sh"

DRY_RUN=0
CRON_NO_EVENT=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=1; shift ;;
    --no-event) CRON_NO_EVENT=1; shift ;;
    --no-ssh) shift ;;
    -h | --help) sed -n '1,5p' "$0"; exit 0 ;;
    *) echo "ERR: $1" >&2; exit 2 ;;
  esac
done

PROFILE="$(_cron_detect_profile)"
REASON="開 cron 產線管理｜profile=${PROFILE}"
now="$(_cron_now)"
h="$(_cron_host_local)"

echo "==== cron_mini_pipeline_on profile=$PROFILE dry=$DRY_RUN ===="

if [[ "$DRY_RUN" == 1 ]]; then
  python3 "${OUT_ROOT}/ops/cron/mini_pipeline_status_schedule.py" \
    --out-root "${OUT_ROOT}" --print || exit $?
  exit 0
fi

_cron_apply_mini_pipeline_schedule || exit $?
off="${OUT_ROOT}/ops/cron/MINI_PIPELINE_STATUS.off"
on="${OUT_ROOT}/ops/cron/MINI_PIPELINE_STATUS.on"
rm -f "$off"
cat >"$on" <<EOF
on
enabled_at=${now}
reason=${REASON}
host=${h}
script=ops/cron/mini_pipeline_status_cron.sh
EOF

_cron_install_local_pipeline_crontab

flags="$(_cron_soft_flags_line)"
echo "CHECK ${REASON}｜${flags}"
_cron_emit cron_start "${REASON}｜${flags}"
echo "==== cron_mini_pipeline_on DONE ===="