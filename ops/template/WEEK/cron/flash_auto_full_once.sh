#!/bin/bash
# 快訊｜寫作單次（W01 預設）：選題→寫稿→scaffold｜預設 FLASH_WRITE_ONLY=1（不入隊；製片另槽）
# FLASH_WRITE_ONLY=0 → 舊行為：收尾 intake_enqueue 入隊
# 用法（新題）：FORCE_AUTO_TOPIC=1 FULL_PIPELINE=1 /bin/bash ops/cron/flash_auto_full_once.sh
# 用法（已定題｜O25 多題並行必填產品ID）：
#   WEEK_RUN_SLUG=2026-11-28_celeb-… FORCE_AUTO_TOPIC=1 FULL_PIPELINE=1 FLASH_WRITE_ONLY=1 …
# 指定人（可選，無 WEEK_RUN_SLUG 時）：FORCE_PERSON='…'
# 硬：齊表→queue[]；不齊→DB stage=blocked（仍入庫＋emit；禁假 pending）
set -euo pipefail

# 預設＝本腳本所在 OUT 的邏輯／link path（pwd -L）
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../../../.." && pwd -L)}"  # cron→FLASH→products→ops→OUT
LOG="${OUT_ROOT}/cronlogs/worldlens_auto_full.log"
AGENT_PY="${OUT_ROOT}/ops/template/WEEK/cron/flash_auto_topic_agent.py"
MARKER="${OUT_ROOT}/ops/template/WEEK/AUTO_LAST_RUN.txt"
ENQUEUE_PY="${OUT_ROOT}/ops/template/WEEK/intake_enqueue.py"

mkdir -p "${OUT_ROOT}/cronlogs"
export FLASH_AGENT_LOG="$LOG"
# shellcheck source=/dev/null
source "$OUT_ROOT/ops/template/WEEK/cron/_flash_run_log.sh"
flash_run_log_init "$LOG" "快訊寫作（選題＋寫稿＋OpenArt MCP）"
flash_notify "Worldlens 寫作" "已啟動｜PROGRESS／STAGE／USAGE"

{
  echo "==== AUTO_FULL $(date '+%Y-%m-%d %H:%M:%S %z') ===="
  export FORCE_AUTO_TOPIC="${FORCE_AUTO_TOPIC:-1}"
  export FULL_PIPELINE=1
  export PATH="/usr/local/bin:/opt/homebrew/bin:${HOME}/Library/Python/3.14/bin:${HOME}/Library/Python/3.12/bin:${HOME}/.local/bin:/usr/bin:/bin"
  # cron 的 /usr/bin/python3＝CLT 3.9（無 cursor-sdk）；用 Homebrew／usr/local 3.x
  PY3="/usr/local/bin/python3"
  [[ -x "$PY3" ]] || PY3="$(command -v python3 || true)"
  [[ -n "${PY3:-}" && -x "$PY3" ]] || { echo "MISS_PYTHON3"; exit 1; }
  cd "$OUT_ROOT" || exit 1
  # shellcheck source=/dev/null
  source "$OUT_ROOT/ops/template/WEEK/cron/_flash_run_slug_bootstrap.sh"
  _flash_run_slug_bootstrap "$PY3" "$OUT_ROOT"
  echo "PY3=$PY3 PIPELINE_WEEK_RUN_SLUG=${WEEK_RUN_SLUG}"
  flash_stage "Agent：選題／寫稿／OpenArt MCP（FULL_PIPELINE=1）"
  # 凡 emit 動 DB → 內建寄 admin（主旨帶 action／slug）；禁 SKIP 蓋掉「不知道改了啥」
  "$PY3" "$AGENT_PY"
  rc=$?
  echo "AGENT_RC=$rc"
  if [[ $rc -ne 0 ]]; then
    echo "AGENT_FAIL → admin mail（兜底；若中段已 emit 過則 inbox 已有）"
    H="$("$PY3" -c "import sys;sys.path.insert(0,'$OUT_ROOT/ops/system');from host_registry import host_identity;print(host_identity().get('nickname') or host_identity().get('hostname') or 'MBP')")"
    "$PY3" "$OUT_ROOT/ops/system/catalog_report_emit.py" --host "$H" \
      --action agent_fail --slug "${WEEK_RUN_SLUG:-}" \
      --note "flash_auto_full_once AGENT_RC=$rc" --no-refresh || true
    "$PY3" "$OUT_ROOT/ops/system/mail_report_pack.py" --audience admin \
      --change "flash/auto_full_agent_fail｜rc=$rc" || echo "WARN admin mail after agent fail"
    /usr/bin/osascript -e 'display notification "全流程 Agent 失敗（見 auto_topic.log）" with title "Worldlens 全流程" sound name "Basso"' 2>/dev/null || true
    exit $rc
  fi
  if [[ -n "${WEEK_RUN_SLUG:-}" ]]; then
    RUN="goods/week/${WEEK_RUN_SLUG}"
    echo "RESOLVE slug=${WEEK_RUN_SLUG} → ${RUN}"
    if [[ ! -d "$OUT_ROOT/$RUN" ]]; then
      echo "FAIL: WEEK_RUN_SLUG 無目錄 ${RUN}"
      exit 3
    fi
    if [[ ! -f "$MARKER" ]]; then
      printf '%s\n' "$RUN" >"$MARKER"
      echo "MARKER_FALLBACK=${RUN}"
    fi
  elif [[ ! -f "$MARKER" ]]; then
    echo "FAIL: 缺 $MARKER（Agent 未寫 run 路徑）｜燒腦未入庫"
    H="$("$PY3" -c "import sys;sys.path.insert(0,'$OUT_ROOT/ops/system');from host_registry import host_identity;print(host_identity().get('nickname') or host_identity().get('hostname') or 'MBP')")"
    "$PY3" "$OUT_ROOT/ops/system/catalog_report_emit.py" --host "$H" \
      --action agent_fail --note "flash_auto_full_once MISS_MARKER" --no-refresh || true
    "$PY3" "$OUT_ROOT/ops/system/mail_report_pack.py" --audience admin \
      --change "flash/auto_full_miss_marker" || true
    /usr/bin/osascript -e 'display notification "全流程缺 marker，未入庫" with title "Worldlens 全流程" sound name "Basso"' 2>/dev/null || true
    exit 3
  else
    RUN=$(head -1 "$MARKER" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')
  fi
  if [[ -z "${RUN:-}" ]]; then
    RUN=$(head -1 "$MARKER" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')
  fi
  echo "MARKER=${RUN}"
  if [[ "$RUN" == runs/* ]]; then
    echo "WARN: marker 仍在舊樹 runs/（應 goods/week/）；入庫仍跑，建議 python3 ops/system/product_run_migrate.py --apply"
  fi
  if [[ -z "$RUN" || ! -d "$OUT_ROOT/$RUN" ]]; then
    echo "FAIL: bad marker or missing dir: ${RUN:-empty}"
    "$PY3" "$OUT_ROOT/ops/system/mail_report_pack.py" --audience admin \
      --change "flash/auto_full_bad_marker｜${RUN:-empty}" || true
    exit 3
  fi
  # slug＝goods/week/<slug> 末段；文稿 emit＝event_log＋narration_archive（不寄 PM）
  # 硬：echo 禁把全形括號貼在 $VAR 後（bash set -u 會把 $SLUG（… 當未知變數名 → SLUG� unbound）
  SLUG="${RUN##*/}"
  GATE_PY="${OUT_ROOT}/ops/template/WEEK/topic_auto_gate.py"
  echo "TOPIC_AUTO_GATE slug=${SLUG}"
  set +e
  "$PY3" "$GATE_PY" --run "$OUT_ROOT/$RUN"
  gate_rc=$?
  set -e
  echo "TOPIC_AUTO_GATE_RC=$gate_rc"
  if [[ $gate_rc -ne 0 ]]; then
    H="$("$PY3" -c "import sys;sys.path.insert(0,'$OUT_ROOT/ops/system');from host_registry import host_identity;print(host_identity().get('nickname') or host_identity().get('hostname') or 'MBP')")"
    "$PY3" "$OUT_ROOT/ops/system/catalog_report_emit.py" --host "$H" \
      --action agent_fail --note "flash_auto_full_once TOPIC_AUTO_GATE_RC=$gate_rc slug=$SLUG" --no-refresh || true
  fi
  if [[ $gate_rc -ne 0 ]]; then
    echo "STOP: topic_auto_gate（未 emit 入隊）"
    exit "$gate_rc"
  fi
  EMIT_PY="${OUT_ROOT}/ops/template/WEEK/ai_stage_emit.py"
  echo "AI_STAGE_EMIT topic+narration slug=${SLUG} (worker SMTP; no token)"
  set +e
  SILENT_PASS="${FLASH_SILENT_LIFECYCLE_PASSES:-0}"
  if [[ "${FLASH_SILENT_CRON:-0}" == "1" ]]; then
    SILENT_PASS=1
  fi
  if [[ "$SILENT_PASS" == "1" ]]; then
    "$PY3" "$EMIT_PY" --stage topic --slug "$SLUG" --note "auto_full｜K01"
    echo "EMIT_TOPIC_K01_RC=$?"
    "$PY3" "$EMIT_PY" --stage narration --slug "$SLUG" --note "auto_full｜narration_write"
    echo "EMIT_NARRATION_K03_RC=$?"
    "$PY3" "$OUT_ROOT/ops/template/WEEK/flash_silent_lifecycle_passes.py" \
      --slug "$SLUG" --phase write --note "靜默寫作"
    echo "SILENT_WRITE_PASS_RC=$?"
  else
    "$PY3" "$EMIT_PY" --stage topic --slug "$SLUG" --note "auto_full｜K01"
    echo "EMIT_TOPIC_RC=$?"
    "$PY3" "$EMIT_PY" --stage narration --slug "$SLUG" --note "auto_full｜narration_write"
    echo "EMIT_NARRATION_RC=$?"
  fi
  set -e
  if [[ "${FLASH_WRITE_ONLY:-1}" == "1" ]]; then
    echo "FLASH_WRITE_ONLY=1 → 寫作結束（製片＝另跑 flash_auto_produce_once）"
    echo "WRITE_DONE $(date '+%Y-%m-%d %H:%M:%S %z')"
    exit 0
  fi
  # 硬收尾：備資源＝必寫 DB；齊表才 queue；intake emit → admin mail（主旨含 slug）
  echo "INTAKE_ENQUEUE → ${RUN}"
  set +e
  "$PY3" "$ENQUEUE_PY" --run "$OUT_ROOT/$RUN"
  enq=$?
  set -e
  echo "ENQUEUE_RC=$enq"
  if [[ $enq -eq 0 ]]; then
    echo "ENQUEUED_OK: ${RUN}"
    if [[ "${PRODUCE_LOCAL:-0}" == "1" ]]; then
      echo "PRODUCE_LOCAL=1 → run_episode.sh ${RUN}"
      /bin/bash "$OUT_ROOT/ops/run_episode.sh" "$RUN" || exit $?
    else
      echo "LEAVE_PENDING_FOR_MINI: ${RUN} (in WEEK_CATALOG.queue[])"
    fi
    /usr/bin/osascript -e "display notification \"已入庫待 Mini：${RUN}\" with title \"Worldlens 全流程\" sound name \"Glass\"" 2>/dev/null || true
  elif [[ $enq -eq 2 ]]; then
    echo "REGISTERED_BLOCKED: ${RUN} (blocked in DB; not queued)"
    /usr/bin/osascript -e "display notification \"已入庫 blocked：${RUN}（未入隊）\" with title \"Worldlens 全流程\" sound name \"Basso\"" 2>/dev/null || true
  else
    SLUG="${SLUG:-$(basename "$RUN")}"
    H="$("$PY3" -c "import sys;sys.path.insert(0,'$OUT_ROOT/ops/system');from host_registry import host_identity;print(host_identity().get('nickname') or host_identity().get('hostname') or 'MBP')")"
    "$PY3" "$OUT_ROOT/ops/system/catalog_report_emit.py" --host "$H" \
      --action intake_blocked --slug "$SLUG" \
      --note "INTAKE_ENQUEUE_RC=${enq} run=${RUN}" --no-refresh || true
    echo "FAIL: intake_enqueue rc=${enq} (blocked write failed too)"
    /usr/bin/osascript -e 'display notification "入庫腳本硬失敗（見 log）" with title "Worldlens 全流程" sound name "Basso"' 2>/dev/null || true
    exit "$enq"
  fi
  echo "FULL_DONE $(date '+%Y-%m-%d %H:%M:%S %z')"
  flash_notify "Worldlens 寫作" "全流程結束｜見 O25" "Glass"
}
