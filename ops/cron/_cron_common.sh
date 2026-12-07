#!/bin/bash
# 共用：快訊 cron 開／關（MBP＋MINI｜可被 source）
# 禁單獨執行。
set -euo pipefail

: "${OUT_ROOT:?OUT_ROOT required}"

_cron_resolve_mini_ssh() {
  if [[ -z "${OUT_ROOT:-}" || ! -f "${OUT_ROOT}/ops/system/host_registry.py" ]]; then
    echo "MINI_2014"
    return
  fi
  python3 -c "import sys; sys.path.insert(0,'${OUT_ROOT}/ops/system'); from host_registry import ssh_target_for_role; print(ssh_target_for_role('mini') or 'MINI_2014')" 2>/dev/null \
    || echo "MINI_2014"
}

_cron_mini_ssh() {
  printf '%s' "${MINI_SSH_HOST:-$(_cron_resolve_mini_ssh)}"
}

_WL_MARKERS='worldlens|flash_auto_full_cron|mini_auto_full_cron|mbp_auto_full_cron|worldlens_queue_once|mbp_queue_once|mini_pipeline_status_cron|mini_write_cron_off_once'

_cron_now() { date '+%Y-%m-%d %H:%M %z'; }
_cron_stamp() { date '+%Y%m%d_%H%M%S'; }
_cron_host_local() { hostname -s 2>/dev/null || hostname; }

_cron_local_host_id() {
  python3 -c "import sys; sys.path.insert(0,'${OUT_ROOT}/ops/system'); from host_registry import local_host_id; print(local_host_id())" 2>/dev/null \
    || echo "unknown"
}

_cron_host_tree() {
  local hid
  hid="$(_cron_local_host_id)"
  python3 "${OUT_ROOT}/ops/system/host_cron_store.py" --ensure --host-id "$hid" >/dev/null 2>&1 || true
  echo "${OUT_ROOT}/ops/host/${hid}"
}

# 人讀標籤：暱稱｜hostname（禁 profile=mbp/mini 當主顯示）
_cron_host_label() {
  local hn nick nkl hnl
  hn="$(_cron_host_local)"
  nick=""
  local _nickf="${OUT_ROOT}/ops/host/local/$(_cron_host_local)/host_nickname"
  if [[ -f "$_nickf" ]]; then
    nick="$(tr -d '\r\n' < "$_nickf" | head -c 80)"
  fi
  if [[ -n "$nick" ]]; then
    nkl="$(printf '%s' "$nick" | tr '[:upper:]' '[:lower:]')"
    hnl="$(printf '%s' "$hn" | tr '[:upper:]' '[:lower:]')"
    if [[ "$nkl" != "$hnl" ]]; then
      printf '%s｜%s' "$nick" "$hn"
      return
    fi
    printf '%s' "$nick"
    return
  fi
  printf '%s' "$hn"
}

# 本機硬體輪廓（非 MBP/MINI 口令；只選 snippet 族）
_cron_detect_profile() {
  local wh hn
  wh="$(printf '%s' "${WORLDLENS_HOST:-}" | tr '[:upper:]' '[:lower:]')"
  case "$wh" in
    mini | mini_2014 | b | prod) echo "mini"; return ;;
    mbp | a | dev) echo "mbp"; return ;;
  esac
  hn="$(_cron_host_local | tr '[:upper:]' '[:lower:]')"
  if [[ "$hn" == *mini* || "$hn" == llm || "$hn" == itrace-mm* ]]; then
    echo "mini"
  else
    echo "mbp"
  fi
}

_cron_normalize_host() {
  # 廢：--host 本機|MINI｜改在本機跑，用 _cron_detect_profile
  _cron_detect_profile
}

_cron_line_is_wl() {
  local line="$1"
  [[ "$line" =~ ${_WL_MARKERS} ]]
}

_cron_filter_crontab() {
  while IFS= read -r line || [[ -n "$line" ]]; do
    if _cron_line_is_wl "$line"; then
      continue
    fi
    printf '%s\n' "$line"
  done
}

_cron_strip_marker() {
  local marker="$1"
  while IFS= read -r line || [[ -n "$line" ]]; do
  if [[ "$line" == *"$marker"* ]]; then
      continue
    fi
    printf '%s\n' "$line"
  done
}

_cron_mini_out_link() {
  if [[ -n "${MINI_OUT_LINK:-}" ]]; then
    echo "$MINI_OUT_LINK"
    return 0
  fi
  local line out
  if ! command -v ssh >/dev/null 2>&1; then
    return 1
  fi
  line="$(ssh -o BatchMode=yes -o ConnectTimeout=8 "$(_cron_mini_ssh)" \
    "crontab -l 2>/dev/null | grep -E 'mini_auto_full_cron|worldlens_queue_once' | head -1" 2>/dev/null || true)"
  if [[ -n "$line" ]]; then
    if [[ "$line" =~ OUT_ROOT=\"([^\"]+)\" ]]; then
      echo "${BASH_REMATCH[1]}"
      return 0
    fi
    if [[ "$line" =~ ^[^/]*(/[^[:space:]]+)/ops/ ]]; then
      out="${BASH_REMATCH[1]}"
      echo "$out"
      return 0
    fi
    if [[ "$line" =~ ([^[:space:]\']+)/ops/launchd/worldlens_queue_once ]]; then
      echo "${BASH_REMATCH[1]}"
      return 0
    fi
  fi
  out="$(ssh -o BatchMode=yes -o ConnectTimeout=12 "$(_cron_mini_ssh)" \
    'shopt -s nullglob 2>/dev/null; for d in "$HOME"/*; do
      if [[ -f "$d/ops/ENV" && -f "$d/ops/cron/mini_auto_full_cron.sh" ]]; then
        (cd "$d" && pwd -L); exit 0
      fi
    done; exit 1' 2>/dev/null || true)"
  if [[ -n "$out" ]]; then
    echo "$out"
    return 0
  fi
  return 1
}

_cron_write_mbp_auto_topic_on() {
  local reason="$1"
  local hdir on off
  hdir="$(_cron_host_tree)"
  on="${hdir}/write.on"
  off="${hdir}/write.off"
  local now h
  now="$(_cron_now)"
  h="$(_cron_host_local)"
  rm -f "$off"
  cat >"$on" <<EOF
on
enabled_at=${now}
reason=${reason}
mode=cron_full_pipeline
force=1
openart_auto=1
noreview=1
window=${FLASH_WRITE_WINDOW:-0:00-24:00/2h}
slots=${FLASH_WRITE_SLOTS:-00:00,02:00,04:00,06:00,08:00,10:00,12:00,14:00,16:00,18:00,20:00,22:00}
daily_cap=${FLASH_WRITE_DAILY_CAP:-12}
same_person_daily_cap=${FLASH_WRITE_SAME_PERSON_DAILY_CAP:-2}
script=ops/template/WEEK/cron/flash_auto_full_cron.sh
log=cronlogs/worldlens_auto_topic.log
host=${h}
EOF
}

_cron_write_mini_auto_topic_on() {
  local reason="$1"
  local hdir on off
  hdir="$(_cron_host_tree)"
  on="${hdir}/write.on"
  off="${hdir}/write.off"
  local now h
  now="$(_cron_now)"
  h="$(_cron_host_local)"
  rm -f "$off"
  cat >"$on" <<EOF
on
enabled_at=${now}
reason=${reason}
mode=cron_full_pipeline
force=1
openart_auto=1
noreview=1
window=${FLASH_WRITE_WINDOW:-0:00-24:00/2h}
slots=${FLASH_WRITE_SLOTS:-00:00,02:00,04:00,06:00,08:00,10:00,12:00,14:00,16:00,18:00,20:00,22:00}
daily_cap=${FLASH_WRITE_DAILY_CAP:-12}
same_person_daily_cap=${FLASH_WRITE_SAME_PERSON_DAILY_CAP:-2}
script=ops/cron/mini_auto_full_cron.sh
log=cronlogs/worldlens_auto_topic.log
host=${h}
EOF
}

_cron_apply_flash_write_schedule() {
  local reason="$1"
  local hid profile
  hid="$(_cron_local_host_id)"
  profile="$(_cron_detect_profile)"
  python3 "${OUT_ROOT}/ops/cron/flash_write_schedule.py" \
    --out-root "${OUT_ROOT}" --host-id "$hid" --profile "$profile" \
    --apply-snippets --reason "${reason}" || return $?
  # shellcheck disable=SC1090
  eval "$(python3 "${OUT_ROOT}/ops/cron/flash_write_schedule.py" \
    --out-root "${OUT_ROOT}" --host-id "$hid" --emit-shell)"
  export FLASH_WRITE_WINDOW FLASH_WRITE_SLOTS FLASH_WRITE_DAILY_CAP
  export FLASH_WRITE_SAME_PERSON_DAILY_CAP FLASH_WRITE_REASON
}

_cron_install_local_write_crontab() {
  local profile out tmp snip marker hid hdir
  profile="$(_cron_detect_profile)"
  out="$(pwd -L)"
  hid="$(_cron_local_host_id)"
  hdir="$(_cron_host_tree)"
  tmp="$(mktemp)"
  if [[ "$profile" == "mini" ]]; then
    snip="${hdir}/snippets/mini_auto.crontab"
    marker='mini_auto_full_cron'
    [[ -f "$snip" ]] || snip="${OUT_ROOT}/ops/cron/MINI_AUTO_CRONTAB.snippet"
    {
      crontab -l 2>/dev/null | _cron_strip_marker "$marker" || true
      grep -v '^#' "$snip" | grep -v '^[[:space:]]*$' | sed "s|__OUT_LINK__|${out}|g"
    } >"$tmp"
  else
    snip="${hdir}/snippets/mbp_auto.crontab"
    marker='mbp_auto_full_cron'
    [[ -f "$snip" ]] || snip="${OUT_ROOT}/ops/cron/MBP_CRONTAB.snippet"
    {
      crontab -l 2>/dev/null | _cron_strip_marker 'flash_auto_full_cron' \
        | _cron_strip_marker 'mbp_auto_full_cron' || true
      grep -v '^#' "$snip" | grep -v '^[[:space:]]*$' | sed "s|__OUT__|${out}|g"
    } >"$tmp"
  fi
  crontab "$tmp"
  rm -f "$tmp"
}

_cron_install_local_publish_crontab() {
  _cron_apply_flash_publish_schedule || return $?
  local profile out tmp snip
  profile="$(_cron_detect_profile)"
  out="$(pwd -L)"
  tmp="$(mktemp)"
  hid="$(_cron_local_host_id)"
  hdir="$(_cron_host_tree)"
  if [[ "$profile" == "mini" ]]; then
    snip="${hdir}/snippets/mini_publish.crontab"
    [[ -f "$snip" ]] || snip="${OUT_ROOT}/ops/cron/MINI_CRONTAB.snippet"
    {
      crontab -l 2>/dev/null | _cron_strip_marker 'worldlens_queue_once' || true
      grep -v '^#' "$snip" | grep -v '^[[:space:]]*$' | sed "s|__OUT_LINK__|${out}|g"
    } >"$tmp"
    rm -f "${OUT_ROOT}/ops/launchd/MINI_QUEUE.off" "${hdir}/publish.off"
  else
    snip="${hdir}/snippets/mbp_publish.crontab"
    [[ -f "$snip" ]] || snip="${OUT_ROOT}/ops/cron/MBP_QUEUE_CRONTAB.snippet"
    {
      crontab -l 2>/dev/null | _cron_strip_marker 'mbp_queue_once' || true
      grep -v '^#' "$snip" | grep -v '^[[:space:]]*$' | sed "s|__OUT__|${out}|g"
    } >"$tmp"
    rm -f "${OUT_ROOT}/ops/cron/MBP_QUEUE.off" "${hdir}/publish.off"
  fi
  crontab "$tmp"
  rm -f "$tmp"
}

_cron_install_local_pipeline_crontab() {
  _cron_apply_mini_pipeline_schedule || return $?
  local out tmp snip
  out="$(pwd -L)"
  snip="${OUT_ROOT}/ops/cron/MINI_PIPELINE_STATUS_CRONTAB.snippet"
  [[ -f "$snip" ]] || {
    echo "ERR: 缺 ${snip}" >&2
    return 4
  }
  tmp="$(mktemp)"
  {
    crontab -l 2>/dev/null | _cron_strip_marker 'mini_pipeline_status_cron' || true
    grep -v '^#' "$snip" | grep -v '^[[:space:]]*$' | sed "s|__OUT_LINK__|${out}|g"
  } >"$tmp"
  crontab "$tmp"
  rm -f "$tmp"
}

_cron_write_local_auto_topic_on() {
  local reason="$1"
  if [[ "$(_cron_detect_profile)" == "mini" ]]; then
    _cron_write_mini_auto_topic_on "$reason"
  else
    _cron_write_mbp_auto_topic_on "$reason"
  fi
}

_cron_strip_local_profile_write() {
  local marker
  if [[ "$(_cron_detect_profile)" == "mini" ]]; then
    marker='mini_auto_full_cron'
  else
    marker='flash_auto_full_cron'
  fi
  local tmp
  tmp="$(mktemp)"
  if [[ "$(_cron_detect_profile)" == "mini" ]]; then
    crontab -l 2>/dev/null | _cron_strip_marker "$marker" >"$tmp" || true
  else
    crontab -l 2>/dev/null | _cron_strip_marker 'flash_auto_full_cron' \
      | _cron_strip_marker 'mbp_auto_full_cron' >"$tmp" || true
  fi
  crontab "$tmp" 2>/dev/null || true
  rm -f "$tmp"
}

_cron_install_mbp_write_crontab() {
  local snip="${OUT_ROOT}/ops/cron/MBP_CRONTAB.snippet"
  local tmp out
  out="$(pwd -L)"
  tmp="$(mktemp)"
  {
    crontab -l 2>/dev/null | _cron_strip_marker 'flash_auto_full_cron' \
      | _cron_strip_marker 'mbp_auto_full_cron' || true
    grep -v '^#' "$snip" | grep -v '^[[:space:]]*$' | sed "s|__OUT__|${out}|g"
  } >"$tmp"
  crontab "$tmp"
  rm -f "$tmp"
}

_cron_scp_to_mini() {
  # 硬：裝 Mini crontab 前必先推檔；禁只靠 Dropbox 延遲讀 Mini 本機舊 snippet
  local mini_out="$1"
  shift
  local rel
  ssh -o BatchMode=yes -o ConnectTimeout=20 "$(_cron_mini_ssh)" \
    "mkdir -p \"${mini_out}/ops/cron\"" || return $?
  for rel in "$@"; do
    local src="${OUT_ROOT}/${rel}"
    [[ -f "$src" ]] || {
      echo "ERR: 缺本機 ${rel}（先 flash_write_schedule --apply-snippets）" >&2
      return 4
    }
    scp -o BatchMode=yes -o ConnectTimeout=20 -q \
      "$src" "$(_cron_mini_ssh):${mini_out}/${rel}" || return $?
  done
}

_cron_install_mini_write_crontab() {
  local mini_out snip_local expected
  snip_local="${OUT_ROOT}/ops/cron/MINI_AUTO_CRONTAB.snippet"
  [[ -f "$snip_local" ]] || {
    echo "ERR: 缺 ${snip_local}（先 _cron_apply_flash_write_schedule）" >&2
    return 4
  }
  expected="$(grep -c 'mini_auto_full_cron' "$snip_local" 2>/dev/null || echo 0)"
  if [[ "${expected}" -lt 1 ]]; then
    echo "ERR: snippet 無寫作行（slots=0？）" >&2
    return 4
  fi
  mini_out="$(_cron_mini_out_link)" || {
    echo "ERR: 無法解析 Mini OUT（設 MINI_OUT_LINK 或先在 Mini 裝過 worldlens crontab）" >&2
    return 3
  }
  local hid jobs_rel
  hid="$(_cron_local_host_id)"
  jobs_rel="ops/host/${hid}/HOST_JOBS.conf"
  [[ -f "${OUT_ROOT}/${jobs_rel}" ]] || jobs_rel="ops/cron/HOST_JOBS.conf"
  _cron_scp_to_mini "$mini_out" \
    ops/cron/MINI_AUTO_CRONTAB.snippet \
    "${jobs_rel}" || return $?
  ssh -o BatchMode=yes -o ConnectTimeout=20 "$(_cron_mini_ssh)" \
    "OUT='${mini_out}'; SNIP=\"\${OUT}/ops/cron/MINI_AUTO_CRONTAB.snippet\";
     test -f \"\$SNIP\" || { echo MISSING snippet >&2; exit 4; };
     TMP=\$(mktemp);
     { crontab -l 2>/dev/null | grep -v mini_auto_full_cron || true;
       grep -v '^#' \"\$SNIP\" | grep -v '^[[:space:]]*\$' | sed \"s|__OUT_LINK__|\${OUT}|g\";
     } >\"\$TMP\";
     crontab \"\$TMP\"; rm -f \"\$TMP\";
     n=\$(crontab -l 2>/dev/null | grep -c mini_auto_full_cron || echo 0);
     echo \"OK Mini write crontab lines=\$n expect=${expected} OUT=\$OUT\";
     test \"\$n\" -eq \"${expected}\" || { echo \"ERR slot_mismatch\" >&2; exit 5; }"
}

_cron_open_mini_queue_flags() {
  local reason="$1"
  local on="${OUT_ROOT}/ops/launchd/MINI_QUEUE.on"
  local off="${OUT_ROOT}/ops/launchd/MINI_QUEUE.off"
  local hdir pub_off
  hdir="$(_cron_host_tree)"
  pub_off="${hdir}/publish.off"
  local now
  now="$(_cron_now)"
  rm -f "$off" "$pub_off"
  cat >"$on" <<EOF
on
enabled_at=${now}
reason=${reason}
host=$(_cron_host_local)
EOF
}

_cron_apply_flash_publish_schedule() {
  local hid profile
  hid="$(_cron_local_host_id)"
  profile="$(_cron_detect_profile)"
  python3 "${OUT_ROOT}/ops/cron/flash_publish_schedule.py" \
    --out-root "${OUT_ROOT}" --host-id "$hid" --profile "$profile" \
    --apply-snippets || return $?
}

_cron_apply_mini_pipeline_schedule() {
  python3 "${OUT_ROOT}/ops/cron/mini_pipeline_status_schedule.py" \
    --out-root "${OUT_ROOT}" --apply-snippets || return $?
}

_cron_install_mbp_publish_crontab() {
  _cron_apply_flash_publish_schedule || return $?
  local snip="${OUT_ROOT}/ops/cron/MBP_QUEUE_CRONTAB.snippet"
  local tmp out
  out="$(pwd -L)"
  tmp="$(mktemp)"
  {
    crontab -l 2>/dev/null | _cron_strip_marker 'mbp_queue_once' || true
    grep -v '^#' "$snip" | grep -v '^[[:space:]]*$' | sed "s|__OUT__|${out}|g"
  } >"$tmp"
  crontab "$tmp"
  rm -f "$tmp"
  rm -f "${OUT_ROOT}/ops/cron/MBP_QUEUE.off"
}

_cron_install_mini_publish_crontab() {
  _cron_apply_flash_publish_schedule || return $?
  local mini_out
  mini_out="$(_cron_mini_out_link)" || {
    echo "ERR: 無法解析 Mini OUT（設 MINI_OUT_LINK）" >&2
    return 3
  }
  local hid jobs_rel
  hid="$(_cron_local_host_id)"
  jobs_rel="ops/host/${hid}/HOST_JOBS.conf"
  [[ -f "${OUT_ROOT}/${jobs_rel}" ]] || jobs_rel="ops/cron/HOST_JOBS.conf"
  _cron_scp_to_mini "$mini_out" \
    ops/cron/MINI_CRONTAB.snippet \
    "${jobs_rel}" || return $?
  ssh -o BatchMode=yes -o ConnectTimeout=20 "$(_cron_mini_ssh)" \
    "OUT='${mini_out}'; SNIP=\"\${OUT}/ops/cron/MINI_CRONTAB.snippet\";
     test -f \"\$SNIP\" || { echo MISSING snippet >&2; exit 4; };
     TMP=\$(mktemp);
     { crontab -l 2>/dev/null | grep -v worldlens_queue_once || true;
       grep -v '^#' \"\$SNIP\" | grep -v '^[[:space:]]*\$' | sed \"s|__OUT_LINK__|\${OUT}|g\";
     } >\"\$TMP\";
     crontab \"\$TMP\"; rm -f \"\$TMP\";
     n=\$(crontab -l 2>/dev/null | grep -c worldlens_queue_once || echo 0);
     echo \"OK Mini publish crontab lines=\$n OUT=\$OUT\""
}

_cron_install_mini_pipeline_crontab() {
  _cron_apply_mini_pipeline_schedule || return $?
  local mini_out snip_local
  snip_local="${OUT_ROOT}/ops/cron/MINI_PIPELINE_STATUS_CRONTAB.snippet"
  [[ -f "$snip_local" ]] || {
    echo "ERR: 缺 ${snip_local}（先 mini_pipeline_status_schedule --apply-snippets）" >&2
    return 4
  }
  mini_out="$(_cron_mini_out_link)" || {
    echo "ERR: 無法解析 Mini OUT（設 MINI_OUT_LINK）" >&2
    return 3
  }
  _cron_scp_to_mini "$mini_out" \
    ops/cron/MINI_PIPELINE_STATUS_CRONTAB.snippet \
    ops/cron/MINI_PIPELINE_STATUS_SCHEDULE.conf || return $?
  ssh -o BatchMode=yes -o ConnectTimeout=20 "$(_cron_mini_ssh)" \
    "OUT='${mini_out}'; SNIP=\"\${OUT}/ops/cron/MINI_PIPELINE_STATUS_CRONTAB.snippet\";
     test -f \"\$SNIP\" || { echo MISSING snippet >&2; exit 4; };
     TMP=\$(mktemp);
     { crontab -l 2>/dev/null | grep -v mini_pipeline_status_cron || true;
       grep -v '^#' \"\$SNIP\" | grep -v '^[[:space:]]*\$' | sed \"s|__OUT_LINK__|\${OUT}|g\";
     } >\"\$TMP\";
     crontab \"\$TMP\"; rm -f \"\$TMP\";
     n=\$(crontab -l 2>/dev/null | grep -c mini_pipeline_status_cron || echo 0);
     echo \"OK Mini pipeline crontab lines=\$n OUT=\$OUT\";
     test \"\$n\" -ge 1 || { echo \"ERR pipeline_missing\" >&2; exit 5; }"
}

_cron_wl_line_count_local() {
  crontab -l 2>/dev/null | grep -E "${_WL_MARKERS}" | wc -l | tr -d ' ' || echo 0
}

_cron_wl_line_count_mini() {
  ssh -o BatchMode=yes -o ConnectTimeout=8 "$(_cron_mini_ssh)" \
    "crontab -l 2>/dev/null | grep -E '${_WL_MARKERS}' | wc -l | tr -d ' '" 2>/dev/null || echo "?"
}

_cron_soft_flags_line() {
  local prof w_on pub
  prof="$(_cron_detect_profile)"
  local hdir
  hdir="$(_cron_host_tree)"
  if [[ "$prof" == "mini" ]]; then
    w_on="$([[ -f "${hdir}/write.on" ]] && echo 寫作=on || echo 寫作=off)"
    pub="$([[ -f "${hdir}/publish.off" || -f "${OUT_ROOT}/ops/launchd/MINI_QUEUE.off" ]] && echo 出版=停 || echo 出版=開)"
  else
    w_on="$([[ -f "${hdir}/write.on" ]] && echo 寫作=on || echo 寫作=off)"
    pub="$([[ -f "${hdir}/publish.off" || -f "${OUT_ROOT}/ops/cron/MBP_QUEUE.off" ]] && echo 出版=停 || echo 出版=開)"
  fi
  echo "host=$(_cron_host_label)｜${w_on}｜${pub}"
}

# 開／關 cron 後重刷產線管理 HTML＋meta（Dropbox 同步同步｜瀏覽器輪詢 meta 自動 reload）
_cron_refresh_pipeline_status() {
  if [[ "${CRON_NO_PIPELINE_REFRESH:-0}" == 1 ]]; then
    return 0
  fi
  if [[ -z "${OUT_ROOT:-}" || ! -f "${OUT_ROOT}/ops/system/pipeline_status_print.py" ]]; then
    return 0
  fi
  command -v python3 >/dev/null 2>&1 || return 0
  local log="${OUT_ROOT}/cronlogs/worldlens_pipeline_refresh.log"
  mkdir -p "$(dirname "$log")"
  (
    cd "$OUT_ROOT" || exit 0
    python3 ops/system/pipeline_status_print.py --no-open --no-event --no-sync
  ) >>"$log" 2>&1 &
}

# 登記 HOST_CATALOG（硬｜開／關 cron 收尾；含 crontab＋flash_*）
_cron_register_host() {
  local src="${1:-cron}"
  if [[ -n "${OUT_ROOT:-}" && -f "${OUT_ROOT}/ops/system/host_registry.py" ]]; then
    command -v python3 >/dev/null 2>&1 || return 0
    (cd "$OUT_ROOT" && python3 ops/system/host_registry.py --register --quiet --source "$src") \
      2>/dev/null || true
  fi
  _cron_refresh_pipeline_status
}

_cron_emit() {
  local action="$1" note="$2"
  if [[ "${CRON_NO_EVENT:-0}" == 1 ]]; then
    return 0
  fi
  python3 "${OUT_ROOT}/ops/system/event_log.py" --append --host "$(_cron_host_local)" \
    --action "$action" --note "$note" --no-notify 2>/dev/null \
    || echo "WARN: event_log failed" >&2
}