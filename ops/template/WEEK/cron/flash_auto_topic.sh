#!/bin/bash
# 無頭自動選題（MBP 測過後可 Mini；禁 Mini Cursor Desktop）｜排程時刻＝口令再定，勿擅自裝每日
# 手動／測試：OUT_ROOT=… FORCE_AUTO_TOPIC=1 /bin/bash ops/cron/flash_auto_topic.sh
# 需：ops/secrets/{A|B}/cursor_api_key 或 CURSOR_API_KEY；python3 cursor-sdk
# 週池燒光／chat 不可用：可 export WORLDLENS_FACTORY_API_KEY=…（另帳或 on-demand）
#   ＋可選 WORLDLENS_FACTORY_MODEL_ID → ops/system/factory_ai_model.py
# Mini 例：OUT_ROOT="$(pwd -L)" FORCE_AUTO_TOPIC=1 /bin/bash "$OUT_ROOT/ops/cron/flash_auto_topic.sh"
set -euo pipefail

# 預設＝本腳本所在 OUT 的邏輯／link path（pwd -L）；可被環境變數覆寫
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../../../.." && pwd -L)}"
LOG="${OUT_ROOT}/cronlogs/worldlens_auto_topic.log"
AGENT_PY="${OUT_ROOT}/ops/template/WEEK/cron/flash_auto_topic_agent.py"
SECRETS_DIR="$(python3 "$OUT_ROOT/ops/system/secrets_env.py" --print-dir 2>/dev/null || true)"
KEY_FILE="${SECRETS_DIR}/cursor_api_key"

mkdir -p "${OUT_ROOT}/cronlogs"
export FLASH_AGENT_LOG="$LOG"
# shellcheck source=/dev/null
source "$OUT_ROOT/ops/template/WEEK/cron/_flash_run_log.sh"
flash_run_log_init "$LOG" "快訊選題"
{
  echo "==== AUTO_TOPIC_AGENT $(date '+%Y-%m-%d %H:%M:%S %z') ===="
  if [[ ! -d "$OUT_ROOT/ops" ]]; then
    echo "MISS_OUT: $OUT_ROOT"
    exit 1
  fi
  if [[ ! -f "$AGENT_PY" ]]; then
    echo "MISS_AGENT_PY: $AGENT_PY"
    exit 1
  fi
  if [[ -z "${CURSOR_API_KEY:-}" && ! -f "$KEY_FILE" ]]; then
    echo "MISS_KEY: 放本 ENV 槽 cursor_api_key（secrets_env）或 export CURSOR_API_KEY"
    /usr/bin/osascript -e 'display notification "缺 CURSOR_API_KEY，無法無頭選題" with title "Worldlens 選題" sound name "Basso"' 2>/dev/null || true
    exit 2
  fi
  export PATH="/usr/local/bin:/opt/homebrew/bin:${HOME}/Library/Python/3.14/bin:${HOME}/Library/Python/3.12/bin:${HOME}/.local/bin:/usr/bin:/bin"
  # cron 的 /usr/bin/python3＝CLT 3.9（無 cursor-sdk）；用 Homebrew／usr/local 3.x
  PY3="/usr/local/bin/python3"
  [[ -x "$PY3" ]] || PY3="$(command -v python3 || true)"
  [[ -n "${PY3:-}" && -x "$PY3" ]] || { echo "MISS_PYTHON3"; exit 1; }
  cd "$OUT_ROOT" || exit 1
  # shellcheck source=/dev/null
  source "$OUT_ROOT/ops/template/WEEK/cron/_flash_run_slug_bootstrap.sh"
  _flash_run_slug_bootstrap "$PY3" "$OUT_ROOT"
  echo "PY3=$PY3 WEEK_RUN_SLUG=${WEEK_RUN_SLUG}"
  flash_notify "Worldlens 選題" "已啟動｜PROGRESS／HEARTBEAT／USAGE"
  "$PY3" "$AGENT_PY"
  rc=$?
  if [[ $rc -eq 0 ]]; then
    # K01 結束必刷 O25（agent 若漏 ai_stage_emit 仍會更新 HTML／JSON）
    "${PY3:-python3}" "${OUT_ROOT}/ops/template/WEEK/flash_lifecycle_refresh.py" >/dev/null 2>&1 || true
    flash_notify "Worldlens 選題" "跑完（見 O25／HANDOFF）" "Glass"
  else
    flash_notify "Worldlens 選題" "失敗｜見 ${LOG}" "Basso"
  fi
  echo "RC=$rc"
  exit $rc
}
