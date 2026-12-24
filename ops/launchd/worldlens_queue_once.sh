#!/bin/bash
# STUB → 正本 ops/template/WEEK/cron/flash_queue_once.sh
set -e
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -L)"
OUT_ROOT="${OUT_ROOT:-$(cd "${DIR}/../.." && pwd -L)}"
exec /bin/bash "$OUT_ROOT/ops/template/WEEK/cron/flash_queue_once.sh" "$@"