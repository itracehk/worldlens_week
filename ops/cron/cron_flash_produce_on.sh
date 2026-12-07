#!/bin/bash
# 開 Cron製作（靜默寫作＋圖像＋錄製＋靜默審核｜一題）｜正名 2026-11-29
set -euo pipefail
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../.." && pwd -L)}"
exec env OUT_ROOT="$OUT_ROOT" /bin/bash "$OUT_ROOT/ops/cron/cron_flash_full_auto_on.sh" "$@"