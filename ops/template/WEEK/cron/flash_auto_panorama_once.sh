#!/bin/bash
# P04 故事全景｜單集｜write_ai → cursor_sdk（同 K03／P05）
# 用法：OUT_ROOT="$(pwd -L)" WEEK_RUN_SLUG=<slug> /bin/bash ops/template/WEEK/cron/flash_auto_panorama_once.sh
set -euo pipefail
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../../../.." && pwd -L)}"
SLUG="${WEEK_RUN_SLUG:-}"
if [[ -z "$SLUG" ]]; then
  echo "用法: OUT_ROOT=\"\$(pwd -L)\" WEEK_RUN_SLUG=<產品ID> /bin/bash ops/template/WEEK/cron/flash_auto_panorama_once.sh" >&2
  exit 2
fi
LOG="${OUT_ROOT}/cronlogs/worldlens_auto_panorama.log"
AGENT_PY="${OUT_ROOT}/ops/template/WEEK/cron/flash_auto_topic_agent.py"
PY3="/usr/local/bin/python3"
[[ -x "$PY3" ]] || PY3="$(command -v python3 || true)"
[[ -n "${PY3:-}" && -x "$PY3" ]] || { echo "MISS_PYTHON3" >&2; exit 1; }

mkdir -p "${OUT_ROOT}/cronlogs"
export FLASH_AGENT_LOG="$LOG"
# shellcheck source=/dev/null
source "$OUT_ROOT/ops/template/WEEK/cron/_flash_run_log.sh"
flash_run_log_init "$LOG" "匯報全景"
flash_notify "Worldlens P04" "已啟動｜故事全景腦圖"

{
  echo "==== AUTO_PANORAMA $(date '+%Y-%m-%d %H:%M:%S %z') slug=${SLUG} ===="
  export OUT_ROOT
  export WEEK_RUN_SLUG="$SLUG"
  export FLASH_STAGE=panorama
  cd "$OUT_ROOT" || exit 1
  RUN="goods/week/${SLUG}"
  if [[ ! -d "$OUT_ROOT/$RUN" ]]; then
    echo "FAIL: 無 run 目錄 $RUN"
    exit 3
  fi
  if ! ls "$OUT_ROOT/$RUN"/audio/narration_*.txt >/dev/null 2>&1; then
    echo "FAIL: 缺講稿（先 K03）"
    exit 4
  fi
  flash_stage "無頭 P04 agent slug=${SLUG}"
  "$PY3" "$AGENT_PY"
  rc=$?
  echo "AGENT_RC=$rc"
  if [[ $rc -ne 0 ]]; then
    flash_notify "Worldlens P04" "Agent 失敗" "Basso"
    exit "$rc"
  fi
  JSON="$OUT_ROOT/$RUN/deliver/story_panorama.v1.json"
  if [[ ! -f "$JSON" ]]; then
    echo "FAIL: Agent 未寫 $JSON"
    flash_notify "Worldlens P04" "缺全景 JSON" "Basso"
    exit 5
  fi
  flash_stage "render svg + fancy prompt"
  "$PY3" "${OUT_ROOT}/ops/template/WEEK/flash_story_panorama.py" \
    --run "$RUN" --render-svg
  "$PY3" "${OUT_ROOT}/ops/template/WEEK/flash_story_panorama.py" \
    --run "$RUN" --export-fancy-prompt
  echo "PANORAMA_DONE $(date '+%Y-%m-%d %H:%M:%S %z')"
  flash_notify "Worldlens P04" "全景腦圖完成 slug=${SLUG}" "Glass"
} 2>&1 | tee -a "$LOG"