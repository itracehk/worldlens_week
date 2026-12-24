#!/bin/bash
# 匯報 P05｜單集分鏡整檔（memo＋compose）｜Cursor SDK 靜默｜必須 WEEK_RUN_SLUG＝產品ID
# 用法：OUT_ROOT="$(pwd -L)" WEEK_RUN_SLUG=2026-12-08_celeb-… /bin/bash ops/template/WEEK/cron/flash_auto_storyboard_once.sh
# 選模／金鑰 env：WORLDLENS_FACTORY_MODEL_ID｜WORLDLENS_FACTORY_API_KEY（見 factory_ai_model.py）
# write_ai：flash_write_ai_run --stage storyboard provider=cursor_sdk → 本殼
set -euo pipefail
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../../../.." && pwd -L)}"
SLUG="${WEEK_RUN_SLUG:-}"
if [[ -z "$SLUG" ]]; then
  echo "用法: OUT_ROOT=\"\$(pwd -L)\" WEEK_RUN_SLUG=<產品ID> /bin/bash ops/template/WEEK/cron/flash_auto_storyboard_once.sh" >&2
  exit 2
fi
LOG="${OUT_ROOT}/cronlogs/worldlens_auto_storyboard.log"
AGENT_PY="${OUT_ROOT}/ops/template/WEEK/cron/flash_auto_topic_agent.py"
PY3="/usr/local/bin/python3"
[[ -x "$PY3" ]] || PY3="$(command -v python3 || true)"
[[ -n "${PY3:-}" && -x "$PY3" ]] || { echo "MISS_PYTHON3" >&2; exit 1; }

mkdir -p "${OUT_ROOT}/cronlogs"
export FLASH_AGENT_LOG="$LOG"
# shellcheck source=/dev/null
source "$OUT_ROOT/ops/template/WEEK/cron/_flash_run_log.sh"
flash_run_log_init "$LOG" "匯報分鏡"
flash_notify "Worldlens 分鏡" "已啟動｜PROGRESS／HEARTBEAT／USAGE"

{
  echo "==== AUTO_STORYBOARD $(date '+%Y-%m-%d %H:%M:%S %z') slug=${SLUG} ===="
  export OUT_ROOT
  export WEEK_RUN_SLUG="$SLUG"
  export FLASH_STAGE=storyboard
  cd "$OUT_ROOT" || exit 1
  RUN="goods/week/${SLUG}"
  if [[ ! -d "$OUT_ROOT/$RUN" ]]; then
    echo "FAIL: 無 run 目錄 $RUN"
    exit 3
  fi
  NARR="$OUT_ROOT/$RUN/audio/narration_v2_hormone.txt"
  if [[ ! -f "$NARR" ]] || [[ ! -s "$NARR" ]]; then
    echo "MISS_NARRATION: $NARR（先寫稿）"
    flash_notify "Worldlens 分鏡" "缺講稿" "Basso"
    exit 4
  fi
  "$PY3" "${OUT_ROOT}/ops/template/WEEK/flash_manifest.py" --slug "$SLUG" --sync-from-run >/dev/null 2>&1 || true
  flash_stage "無頭分鏡 agent slug=${SLUG}"
  "$PY3" "$AGENT_PY"
  rc=$?
  echo "AGENT_RC=$rc"
  if [[ $rc -ne 0 ]]; then
    flash_notify "Worldlens 分鏡" "Agent 失敗" "Basso"
    exit "$rc"
  fi
  MEMO="$OUT_ROOT/$RUN/deliver/storyboard_memo_v14.md"
  COMPOSE="$OUT_ROOT/$RUN/deliver/storyboard_compose.v1.json"
  if [[ ! -f "$MEMO" ]] || [[ "$(wc -c < "$MEMO" | tr -d ' ')" -lt 80 ]]; then
    echo "FAIL: 缺／空 memo $MEMO"
    flash_notify "Worldlens 分鏡" "缺 memo" "Basso"
    exit 5
  fi
  if [[ ! -f "$COMPOSE" ]] || [[ "$(wc -c < "$COMPOSE" | tr -d ' ')" -lt 40 ]]; then
    echo "FAIL: 缺／空 compose $COMPOSE"
    flash_notify "Worldlens 分鏡" "缺 compose" "Basso"
    exit 5
  fi
  echo "STORYBOARD_DONE $(date '+%Y-%m-%d %H:%M:%S %z') memo=$(wc -c < "$MEMO" | tr -d ' ') compose=$(wc -c < "$COMPOSE" | tr -d ' ')"
  flash_notify "Worldlens 分鏡" "整檔寫完 slug=${SLUG}" "Glass"
}
