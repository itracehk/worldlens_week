#!/bin/bash
# 快訊 K03｜單集寫稿（已鎖題）｜必須 WEEK_RUN_SLUG＝產品ID
# 用法：OUT_ROOT="$(pwd -L)" WEEK_RUN_SLUG=2026-11-28_celeb-… /bin/bash ops/template/WEEK/cron/flash_auto_narration_once.sh
# 選模／金鑰 env：WORLDLENS_FACTORY_MODEL_ID｜WORLDLENS_FACTORY_API_KEY（見 factory_ai_model.py）
# ≠ W01（mbp_auto_full_once）：W01＝選題＋寫稿＋可入隊；本腳本只寫 narration＋emit
set -euo pipefail
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../../../.." && pwd -L)}"
SLUG="${WEEK_RUN_SLUG:-}"
if [[ -z "$SLUG" ]]; then
  echo "用法: OUT_ROOT=\"\$(pwd -L)\" WEEK_RUN_SLUG=<產品ID> /bin/bash ops/template/WEEK/cron/flash_auto_narration_once.sh" >&2
  exit 2
fi
LOG="${OUT_ROOT}/cronlogs/worldlens_auto_narration.log"
AGENT_PY="${OUT_ROOT}/ops/template/WEEK/cron/flash_auto_topic_agent.py"
PY3="/usr/local/bin/python3"
[[ -x "$PY3" ]] || PY3="$(command -v python3 || true)"
[[ -n "${PY3:-}" && -x "$PY3" ]] || { echo "MISS_PYTHON3" >&2; exit 1; }

mkdir -p "${OUT_ROOT}/cronlogs"
export FLASH_AGENT_LOG="$LOG"
# shellcheck source=/dev/null
source "$OUT_ROOT/ops/template/WEEK/cron/_flash_run_log.sh"
flash_run_log_init "$LOG" "快訊寫稿"
flash_notify "Worldlens 寫稿" "已啟動｜PROGRESS／HEARTBEAT／USAGE"

{
  echo "==== AUTO_NARRATION $(date '+%Y-%m-%d %H:%M:%S %z') slug=${SLUG} ===="
  export OUT_ROOT
  export WEEK_RUN_SLUG="$SLUG"
  cd "$OUT_ROOT" || exit 1
  RUN="goods/week/${SLUG}"
  if [[ ! -d "$OUT_ROOT/$RUN" ]]; then
    echo "FAIL: 無 run 目錄 $RUN"
    exit 3
  fi
  "$PY3" "${OUT_ROOT}/ops/template/WEEK/flash_manifest.py" --slug "$SLUG" --sync-from-run >/dev/null 2>&1 || true
  flash_stage "無頭寫稿 agent slug=${SLUG}"
  "$PY3" "$AGENT_PY"
  rc=$?
  echo "AGENT_RC=$rc"
  if [[ $rc -ne 0 ]]; then
    flash_notify "Worldlens 寫稿" "Agent 失敗" "Basso"
    exit "$rc"
  fi
  if ! ls "$OUT_ROOT/$RUN"/audio/narration_*.txt >/dev/null 2>&1; then
    echo "FAIL: 缺 audio/narration_*.txt"
    flash_notify "Worldlens 寫稿" "缺講稿檔" "Basso"
    exit 4
  fi
  EMIT_PY="${OUT_ROOT}/ops/template/WEEK/ai_stage_emit.py"
  flash_stage "emit narration_write"
  set +e
  "$PY3" "$EMIT_PY" --stage narration --slug "$SLUG" --note "文稿寫完"
  echo "EMIT_NARRATION_RC=$?"
  set -e
  echo "NARRATION_DONE $(date '+%Y-%m-%d %H:%M:%S %z')"
  flash_notify "Worldlens 寫稿" "文稿寫完 slug=${SLUG}" "Glass"
}