#!/bin/bash
# 廢名｜轉發 flash_auto_full_once_publish.sh（C01）
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd -L)"
OUT_ROOT="${OUT_ROOT:-$(cd "$DIR/../.." && pwd -L)}"
exec /bin/bash "$DIR/flash_auto_full_once_publish.sh" "$@"