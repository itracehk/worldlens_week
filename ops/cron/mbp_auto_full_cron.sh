#!/bin/bash
# 廢名｜轉發 flash_auto_full_cron.sh（舊 crontab 仍相容）
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd -L)"
OUT_ROOT="${OUT_ROOT:-$(cd "$DIR/../.." && pwd -L)}"
export OUT_ROOT
export WORLDLENS_HOST="${WORLDLENS_HOST:-MBP}"
exec /bin/bash "$DIR/flash_auto_full_cron.sh" "$@"