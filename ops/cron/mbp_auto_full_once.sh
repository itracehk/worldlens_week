#!/bin/bash
# 廢名｜轉發 flash_auto_full_once.sh（W01）
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd -L)"
exec /bin/bash "$DIR/flash_auto_full_once.sh" "$@"