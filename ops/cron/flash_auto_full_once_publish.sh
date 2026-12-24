#!/bin/bash
# 廢口令殼（2026-11-29）｜「快訊全自動一次／C01」→ 改 Cron製作＋Cron發佈分軌
set -euo pipefail
OUT_ROOT="${OUT_ROOT:-$(pwd -L)}"
export OUT_ROOT
echo "WARN: 快訊全自動一次（C01）已廢｜改用："
echo "  製作＝OUT_ROOT=\"\$(pwd -L)\" /bin/bash ops/cron/flash_silent_produce_once.sh"
echo "  發佈＝OUT_ROOT=\"\$(pwd -L)\" /bin/bash ops/cron/flash_silent_publish_once.sh"
/bin/bash "$OUT_ROOT/ops/cron/flash_silent_produce_once.sh"
if [[ "${FLASH_FORCE_PUBLISH:-0}" == "1" ]]; then
  /bin/bash "$OUT_ROOT/ops/cron/flash_silent_publish_once.sh"
fi