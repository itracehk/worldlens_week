#!/bin/bash
# 若未設 WEEK_RUN_SLUG → 配產品ID 並 export（多機可先配號再同名 export 接力）
_flash_run_slug_bootstrap() {
  local py3="$1"
  local out="$2"
  local alloc_py="${out}/ops/template/WEEK/flash_run_slug_allocate.py"
  if [[ -z "${WEEK_RUN_SLUG:-}" ]]; then
    local _alloc_raw _tail
    _alloc_raw="$("$py3" "$alloc_py")"
    _tail="$(printf '%s\n' "$_alloc_raw" | tail -1 | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
    if [[ ! "$_tail" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}_ ]]; then
      echo "FAIL: flash_run_slug_allocate 末行非產品ID（got=${_tail:-空}）" >&2
      printf '%s\n' "$_alloc_raw" >&2
      return 1
    fi
    WEEK_RUN_SLUG="$_tail"
    export WEEK_RUN_SLUG
    echo "ALLOC_WEEK_RUN_SLUG=${WEEK_RUN_SLUG}"
  else
    _tail="$(printf '%s\n' "${WEEK_RUN_SLUG}" | tail -1 | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
    if [[ ! "$_tail" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}_ ]]; then
      echo "FAIL: WEEK_RUN_SLUG 非法（多行／含日誌？）— 勿整段貼方式 B+B2；僅一行產品ID" >&2
      return 1
    fi
    WEEK_RUN_SLUG="$_tail"
    export WEEK_RUN_SLUG
    "$py3" "$alloc_py" --slug "$WEEK_RUN_SLUG" --note "bootstrap" >/dev/null || true
    echo "WEEK_RUN_SLUG=${WEEK_RUN_SLUG}（沿用）"
  fi
}