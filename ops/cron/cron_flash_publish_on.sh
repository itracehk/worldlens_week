#!/bin/bash
# 開 Cron發佈（已廢 2026-11-30｜禁隊列／禁無頭批量上載）
set -euo pipefail
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../.." && pwd -L)}"
source "${OUT_ROOT}/ops/cron/_cron_common.sh"
export WL_HOST_SKIP_REGISTER=1
# shellcheck source=_host_out_env.sh
source "${OUT_ROOT}/ops/cron/_host_out_env.sh"
DRY_RUN=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=1; shift ;;
    -h | --help) echo "用法: OUT_ROOT=\"\$(pwd -L)\" $0 [--dry-run]"; exit 0 ;;
    *) echo "未知參數: $1" >&2; exit 2 ;;
  esac
done
PROFILE="$(_cron_detect_profile)"
HOST_LABEL="$(_cron_host_label)"
REASON="開 Cron發佈（靜默發佈）"
echo "==== cron_flash_publish_on host=$HOST_LABEL dry=$DRY_RUN ===="
if [[ "$DRY_RUN" == 1 ]]; then
  python3 "${OUT_ROOT}/ops/cron/flash_publish_schedule.py" \
    --out-root "${OUT_ROOT}" --print 2>/dev/null || \
    cat "${OUT_ROOT}/ops/cron/WEEK_PUBLISH_SCHEDULE.conf"
  echo "[dry] Cron發佈已廢已廢｜單集 M02：run_episode.sh goods/week/<slug> --upload-only"
  exit 0
fi
# shellcheck source=_queue_abolished.sh
source "${OUT_ROOT}/ops/cron/_queue_abolished.sh"
queue_abolished_die_open "開 Cron發佈"
exit $?