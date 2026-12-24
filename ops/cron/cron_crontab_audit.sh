#!/bin/bash
# 本機＋Mini worldlens crontab 實裝對照（禁改；只讀）
set -euo pipefail

OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../.." && pwd -L)}"
source "${OUT_ROOT}/ops/cron/_cron_common.sh"

echo "==== cron_crontab_audit OUT=${OUT_ROOT} ===="
echo "soft_flags: $(_cron_soft_flags_line)"
echo ""
echo "--- conf 摘要 ---"
python3 "${OUT_ROOT}/ops/cron/flash_write_schedule.py" --out-root "${OUT_ROOT}" --print 2>/dev/null | head -4
python3 "${OUT_ROOT}/ops/cron/flash_publish_schedule.py" --out-root "${OUT_ROOT}" --print 2>/dev/null
python3 "${OUT_ROOT}/ops/cron/mini_pipeline_status_schedule.py" --out-root "${OUT_ROOT}" --print 2>/dev/null
echo ""
echo "--- 本機 crontab（worldlens 行）---"
crontab -l 2>/dev/null | grep -E "${_WL_MARKERS}" || echo "(none)"
mbp_n="$(_cron_wl_line_count_local)"
echo "count=${mbp_n}"
echo ""
echo "--- 本機 snippet 非註解行數 ---"
for s in MBP_CRONTAB.snippet MBP_QUEUE_CRONTAB.snippet MINI_AUTO_CRONTAB.snippet \
  MINI_CRONTAB.snippet MINI_PIPELINE_STATUS_CRONTAB.snippet; do
  p="${OUT_ROOT}/ops/cron/${s}"
  if [[ -f "$p" ]]; then
    n="$(grep -v '^#' "$p" | grep -vc '^[[:space:]]*$' || true)"
    echo "${s}: ${n} job(s)"
  fi
done

mini_out="$(_cron_mini_out_link 2>/dev/null || true)"
if command -v ssh >/dev/null 2>&1 && [[ -n "${mini_out}" ]]; then
  echo ""
  echo "--- Mini OUT=${mini_out} crontab ---"
  ssh -o BatchMode=yes -o ConnectTimeout=12 "$MINI_SSH_HOST" \
    "crontab -l 2>/dev/null | grep -E '${_WL_MARKERS}' || echo '(none)'"
  mini_n="$(_cron_wl_line_count_mini)"
  echo "Mini count=${mini_n}"
  echo "--- Mini 寫作行 vs 本機 snippet ---"
  exp="$(grep -c 'mini_auto_full_cron' "${OUT_ROOT}/ops/cron/MINI_AUTO_CRONTAB.snippet" 2>/dev/null || echo 0)"
  act="$(ssh -o BatchMode=yes -o ConnectTimeout=12 "$MINI_SSH_HOST" \
    "crontab -l 2>/dev/null | grep -c mini_auto_full_cron || echo 0" 2>/dev/null || echo "?")"
  echo "expect_write_lines=${exp} mini_actual=${act}"
else
  echo ""
  echo "WARN: skip Mini（無 ssh 或無法解析 MINI OUT）"
fi
echo "==== audit DONE ===="