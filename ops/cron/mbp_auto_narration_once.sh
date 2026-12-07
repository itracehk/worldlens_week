#!/bin/bash
# 快訊 K03｜轉發 flash_auto_narration_once.sh
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd -L)"
exec /bin/bash "$DIR/../template/WEEK/cron/flash_auto_narration_once.sh" "$@"