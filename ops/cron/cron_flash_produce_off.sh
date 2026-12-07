#!/bin/bash
# 關 Cron製作
set -euo pipefail
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../.." && pwd -L)}"
exec env OUT_ROOT="$OUT_ROOT" /bin/bash "$OUT_ROOT/ops/cron/cron_flash_full_auto_off.sh" "$@"