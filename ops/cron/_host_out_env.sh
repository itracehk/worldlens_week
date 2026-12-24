#!/bin/bash
# 本機主機標記（禁 OUT_ENV｜2026-11-26）
# 若未設 WORLDLENS_HOST：hostname 推斷 Mini→MINI，其餘→MBP
# 用法：source "$OUT_ROOT/ops/cron/_host_out_env.sh"
# 上載 OAuth 不看本檔；見 upload_config + secrets/channels/<key>/

_wl_host_worldlens_apply() {
  if [[ -n "${WORLDLENS_HOST:-}" ]]; then
    return 0
  fi
  local hn
  hn="$(hostname -s 2>/dev/null || hostname 2>/dev/null || echo unknown)"
  hn="$(printf '%s' "$hn" | tr '[:upper:]' '[:lower:]')"
  case "$hn" in
    *mini* | llm | itrace-mm*) export WORLDLENS_HOST=MINI ;;
    *) export WORLDLENS_HOST=MBP ;;
  esac
}
_wl_host_worldlens_apply
unset -f _wl_host_worldlens_apply

_wl_host_catalog_register() {
  if [[ -n "${OUT_ROOT:-}" && -f "$OUT_ROOT/ops/system/host_registry.py" ]]; then
    command -v python3 >/dev/null 2>&1 || return 0
    (cd "$OUT_ROOT" && python3 ops/system/host_registry.py --register --quiet) 2>/dev/null || true
  fi
}
# 開／關 cron 腳本：設 WL_HOST_SKIP_REGISTER=1，收尾用 _cron_register_host
if [[ -n "${OUT_ROOT:-}" && "${WL_HOST_SKIP_REGISTER:-}" != 1 ]]; then
  _wl_host_catalog_register
fi
unset -f _wl_host_catalog_register