# 快訊產線｜終端即時輸出＋寫 OUT/cronlogs（source；勿 exec 本檔）
# 用法：
#   source …/_flash_run_log.sh
#   flash_run_log_init "$LOG" "快訊寫稿"
#   flash_notify "Worldlens" "已啟動" "Glass"

flash_run_log_init() {
  local log_file="${1:?log path}"
  local label="${2:-Worldlens 產線}"
  local log_dir
  log_dir="$(dirname "$log_file")"
  mkdir -p "$log_dir"
  export FLASH_RUN_LOG="$log_file"
  if [[ -t 1 && "${WORLDLENS_PIPELINE_QUIET:-}" != "1" ]]; then
    echo "${label}｜即時輸出＋${log_file}｜可另開：tail -f ${log_file}" >&2
    exec > >(tee -a "$log_file") 2>&1
  else
    exec >>"$log_file" 2>&1
  fi
}

# O25 本機執行（無 TTY）：cronlog ＋ stdout 雙寫，供 sidecar 輪詢
flash_run_log_init_o25() {
  local log_file="${1:?log path}"
  local label="${2:-Worldlens 產線}"
  mkdir -p "$(dirname "$log_file")"
  export FLASH_RUN_LOG="$log_file"
  echo "${label}｜${log_file}｜O25 即時輸出" >&2
  exec > >(tee -a "$log_file") 2>&1
}

flash_notify() {
  local title="${1:-Worldlens}"
  local body="${2:-}"
  local sound="${3:-}"
  [[ -n "$body" ]] || return 0
  if [[ -n "$sound" ]]; then
    /usr/bin/osascript -e "display notification \"${body}\" with title \"${title}\" sound name \"${sound}\"" 2>/dev/null || true
  else
    /usr/bin/osascript -e "display notification \"${body}\" with title \"${title}\"" 2>/dev/null || true
  fi
}

flash_stage() {
  # shellcheck disable=SC2016
  echo "==== STAGE $(date '+%Y-%m-%d %H:%M:%S')｜$* ===="
}