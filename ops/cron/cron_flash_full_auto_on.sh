#!/bin/bash
# 開 Cron製作（舊：開 cron 快訊全自動一次｜A02）＝定時靜默鏈至靜默審核；發佈＝另開 Cron發佈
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
    --host)
      echo "WARN: --host 已廢；請在本機執行或 host_cron_remote.py" >&2
      shift 2 || shift
      ;;
    -h | --help)
      echo "用法: OUT_ROOT=\"\$(pwd -L)\" $0 [--dry-run] [--no-event]"
      exit 0
      ;;
    *) echo "未知參數: $1" >&2; exit 2 ;;
  esac
done

PROFILE="$(_cron_detect_profile)"
HOST_LABEL="$(_cron_host_label)"
REASON="開 Cron製作"
echo "==== cron_flash_full_auto_on host=$HOST_LABEL dry=$DRY_RUN ===="

if [[ "$DRY_RUN" == 1 ]]; then
  python3 "${OUT_ROOT}/ops/cron/flash_write_schedule.py" --out-root "${OUT_ROOT}" --print || exit $?
  echo "[dry] Cron製作＝flash_auto_full_cron→flash_silent_produce_once"
  echo "[dry] conf=ops/host/<host_id>/HOST_JOBS.conf [job.flash_full_auto]"
  exit 0
fi

_cron_apply_flash_write_schedule "$REASON" || exit $?
REASON="${REASON}｜host=${HOST_LABEL}｜${FLASH_WRITE_REASON}"

_cron_write_local_auto_topic_on "$REASON"
_cron_install_local_write_crontab

echo "OK 本機 Cron製作已裝（${FLASH_WRITE_REASON}｜slots=${FLASH_WRITE_SLOTS}｜每槽一題＝寫作＋圖像＋錄製＋靜默審核）"
echo "NOTE: 發佈另開（分頻）｜OUT_ROOT=\"\$(pwd -L)\" /bin/bash ops/cron/cron_flash_publish_on.sh"

n="$(_cron_wl_line_count_local)"
note="${REASON}｜$(_cron_soft_flags_line)｜本機 worldlens行=${n}"
echo "CHECK $note"
_cron_emit cron_start "$note"
_cron_register_host "cron_flash_full_auto_on"
echo "==== cron_flash_full_auto_on DONE ===="