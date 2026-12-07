#!/bin/bash
# STUB → 正本 ops/template/WEEK/cron/flash_auto_full_cron.sh
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd -L)"
exec /bin/bash "$DIR/../template/WEEK/cron/flash_auto_full_cron.sh" "$@"