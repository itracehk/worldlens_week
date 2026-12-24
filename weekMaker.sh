#!/usr/bin/env bash
# 從任意 cwd 啟動本 OUT 的 week Maker（生產／發佈 UI）
# 設定：ops/template/WEEK/weekMaker.config.json
# 覆寫設定檔：WEEKMAKER_CONFIG=/path/to.json ./weekMaker.sh
# 停埠：./weekMaker.sh --stop（reports-http + o25-exec，埠見 weekMaker.config.json）
set -euo pipefail

_SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd -L)"
export OUT_ROOT="$_SCRIPT_DIR"

_CFG_DEFAULT="$_SCRIPT_DIR/ops/template/WEEK/weekMaker.config.json"
export WEEKMAKER_CONFIG="${WEEKMAKER_CONFIG:-$_CFG_DEFAULT}"

_WEEK_PY="python3"
if [ -x "$_SCRIPT_DIR/.venv/bin/python3" ]; then
  _WEEK_PY="$_SCRIPT_DIR/.venv/bin/python3"
fi

exec "$_WEEK_PY" "$_SCRIPT_DIR/ops/template/WEEK/weekMaker.py" --launch "$@"