#!/bin/bash
# 驗證無頭 cron（Mini／MBP）是否鎖 Composer 2.5 Standard（fast=off），非 Fast 預設。
#
# Token 漏洞（硬）：Cursor SDK／API 傳裸 model="composer-2.5" 時 default variant 為 fast=true
#   → 計費約 Standard 6×（input $3 vs $0.50／M；output $15 vs $2.50／M）。智力相同，多燒 token 額度。
# 修補：flash_auto_topic_agent.py 必須 ModelSelection(id=composer-2.5, params fast=false)。
#
# 用法：
#   OUT_ROOT="$(pwd -L)" /bin/bash ops/cron/verify_composer_standard.sh              # 本機
#   OUT_ROOT="$(pwd -L)" /bin/bash ops/cron/verify_composer_standard.sh --host MINI  # SSH Mini
#   OUT_ROOT="$(pwd -L)" /bin/bash ops/cron/verify_composer_standard.sh --host mbp
# 可選：MINI_SSH_HOST=…  VERIFY_LOG_LINES=30
set -euo pipefail

OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../.." && pwd -L)}"
HOST="${VERIFY_HOST:-mbp}"
MINI_SSH_HOST="${MINI_SSH_HOST:-MINI_2014}"
LOG_LINES="${VERIFY_LOG_LINES:-40}"
LOCAL_ONLY=0
AGENT_REL="ops/template/WEEK/cron/flash_auto_topic_agent.py"
LOG="${OUT_ROOT}/cronlogs/worldlens_auto_topic.log"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --host)
      HOST="${2:-}"
      shift 2
      ;;
    --lines)
      LOG_LINES="${2:-40}"
      shift 2
      ;;
    --local-only)
      LOCAL_ONLY=1
      shift
      ;;
    -h | --help)
      sed -n '1,22p' "$0"
      exit 0
      ;;
    *)
      echo "ERR: unknown arg: $1" >&2
      exit 2
      ;;
  esac
done

_host_lc="$(printf '%s' "$HOST" | tr '[:upper:]' '[:lower:]')"
case "$_host_lc" in
  mbp | 本機 | 本机 | local | "") HOST=mbp ;;
  mini) HOST=mini ;;
  *)
    echo "ERR: --host 須 mbp|mini（得 $HOST）" >&2
    exit 2
    ;;
esac

# 計數：禁 pipefail + "|| echo 0"（會變成 wc 輸出 0 再 echo 0 →「0\n0」搞爛 [[ -eq ]]）
_count_log_stats() {
  local log="$1" max_lines="$2"
  local slice n_start n_off n_vuln
  slice="$( { grep 'START local agent' "$log" 2>/dev/null || true; } | tail -n "$max_lines")"
  if [[ -z "$slice" ]]; then
    printf '%s %s %s\n' 0 0 0
    return
  fi
  n_start="$(printf '%s\n' "$slice" | wc -l | awk '{print $1}')"
  n_off="$(printf '%s\n' "$slice" | grep -c 'fast=off' 2>/dev/null || true)"
  n_off="${n_off:-0}"
  n_vuln=$((n_start - n_off))
  printf '%s %s %s\n' "$n_start" "$n_off" "$n_vuln"
}

_print_token_vuln() {
  cat <<'VULN'

══ TOKEN 漏洞（Composer 2.5 Fast 預設）══
裸 model="composer-2.5"（字串）＝ API default variant → fast=true（Fast）。
  Standard：≈ $0.50/M in · $2.50/M out
  Fast：    ≈ $3.00/M in · $15/M out（約 6×）
cron 全流程（選題→寫稿）每槽燒一輪 agent → 長期用 Fast ＝白燒週池／on-demand。
修補標記：agent 原始碼含 fast + value="false"；log START 行含「fast=off」。

VULN
}

_run_body() {
  local out_root="$1"
  local agent="${out_root}/${AGENT_REL}"
  local rc=0 n_start n_off n_vuln stats

  _print_token_vuln
  echo "host=$(hostname -s 2>/dev/null || hostname) OUT_ROOT=${out_root}"

  if [[ ! -f "$agent" ]]; then
    echo "FAIL_SRC: 缺 ${AGENT_REL}"
    return 3
  fi

  py3="/usr/local/bin/python3"
  [[ -x "$py3" ]] || py3="$(command -v python3 || true)"
  if [[ -n "${py3:-}" && -x "$py3" ]]; then
  if OUT_ROOT="$out_root" "$py3" "$out_root/ops/system/factory_ai_model.py"; then
    echo "OK_SRC: factory_ai_model 生效配置安全"
  else
    echo "FAIL_SRC: factory_ai_model 配置或 agent 未接軟體選模"
    rc=1
  fi
  else
    echo "FAIL_SRC: 缺 python3"
    rc=1
  fi

  if [[ ! -f "$LOG" ]]; then
    echo "WARN_LOG: 缺 ${LOG}（尚未跑過 cron／手動 full）"
    [[ $rc -eq 0 ]] && echo "VERDICT: SRC_OK_LOG_MISSING（待下一槽驗 fast=off）"
    return "$rc"
  fi

  read -r n_start n_off n_vuln <<<"$(_count_log_stats "$LOG" "$LOG_LINES")"
  n_start="${n_start:-0}"
  n_off="${n_off:-0}"
  n_vuln="${n_vuln:-0}"

  echo "LOG: ${LOG}（最近 ${LOG_LINES} 條 START 統計）"
  echo "  start_lines=${n_start} fast=off=${n_off} 無_fast=off=${n_vuln}"

  if [[ "$n_start" -eq 0 ]]; then
    echo "WARN_LOG: 無 START 行（未跑 agent）"
    [[ $rc -eq 0 ]] && echo "VERDICT: SRC_OK（log 待證）"
    return "$rc"
  fi

  if [[ "$n_off" -gt 0 ]] && [[ "$n_vuln" -eq 0 ]]; then
    echo "OK_LOG: 近期 START 皆 fast=off"
    grep 'START local agent.*fast=off' "$LOG" 2>/dev/null | tail -n 3 | sed 's/^/  /' || true
  elif [[ "$n_off" -gt 0 ]] && [[ "$n_vuln" -gt 0 ]]; then
    echo "WARN_LOG: 混有舊版 START（無 fast=off）與新版；新槽應只出現 fast=off"
    grep 'START local agent' "$LOG" 2>/dev/null | tail -n 5 | sed 's/^/  /' || true
    [[ $rc -eq 0 ]] && rc=2
  else
    echo "FAIL_LOG: 近期 START 皆無 fast=off → 歷史槽位走 Fast 預設（TOKEN 漏洞）"
    echo "  （源碼已修時：等下一個 cron 槽跑完再驗，應出現 fast=off）"
    grep 'START local agent' "$LOG" 2>/dev/null | tail -n 5 | sed 's/^/  /' || true
    [[ $rc -eq 0 ]] && rc=1
  fi

  if [[ $rc -eq 0 ]]; then
    echo "VERDICT: PASS（Standard；非 Fast 計費面）"
  elif [[ $rc -eq 2 ]]; then
    echo "VERDICT: WARN（源碼 OK；log 過渡期）"
  else
    echo "VERDICT: FAIL（修 agent 或等下一槽後重驗）"
  fi
  return "$rc"
}

if [[ "$LOCAL_ONLY" -eq 1 ]]; then
  _run_body "$OUT_ROOT"
  exit $?
fi

if [[ "$HOST" == "mini" ]]; then
  if ! command -v ssh >/dev/null 2>&1; then
    echo "ERR: 缺 ssh" >&2
    exit 2
  fi
  mini_out="${MINI_OUT_LINK:-}"
  if [[ -z "$mini_out" ]]; then
    # shellcheck source=ops/cron/_cron_common.sh
    source "${OUT_ROOT}/ops/cron/_cron_common.sh"
    mini_out="$(_cron_mini_out_link 2>/dev/null || true)"
  fi
  if [[ -z "$mini_out" ]]; then
    echo "ERR: 無法解析 Mini OUT（設 MINI_OUT_LINK 或 Mini crontab）" >&2
    exit 2
  fi
  remote_script="${mini_out}/ops/cron/verify_composer_standard.sh"
  echo "SSH=${MINI_SSH_HOST} MINI_OUT=${mini_out}"
  ssh -o BatchMode=yes -o ConnectTimeout=12 "$MINI_SSH_HOST" \
    "OUT_ROOT='${mini_out}' LOG_LINES='${LOG_LINES}' /bin/bash '${remote_script}' --local-only --lines '${LOG_LINES}'"
  exit $?
fi

_run_body "$OUT_ROOT"