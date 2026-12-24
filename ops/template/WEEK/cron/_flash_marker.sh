# 快訊靜默鏈 marker（正本＝包內 AUTO_LAST_RUN.txt）
_flash_marker_path() {
  local root="${OUT_ROOT:?}"
  local canon="${root}/ops/template/WEEK/AUTO_LAST_RUN.txt"
  local leg="${root}/runs/.auto_full_last_run.txt"
  if [[ -f "$canon" ]]; then
    echo "$canon"
  elif [[ -f "$leg" ]]; then
    echo "$leg"
  else
    echo "$canon"
  fi
}