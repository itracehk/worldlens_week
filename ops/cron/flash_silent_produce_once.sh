#!/bin/bash
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd -L)"
exec /bin/bash "$DIR/../template/WEEK/cron/flash_silent_produce_once.sh" "$@"