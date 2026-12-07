#!/bin/bash
# STUB｜2026-11-22｜正名 flash_auto_topic.sh（快訊共用｜非 MBP 專屬）
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd -L)"
exec /bin/bash "$DIR/../template/WEEK/cron/flash_auto_topic.sh" "$@"
