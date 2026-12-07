#!/bin/bash
# 快訊製片一槽：備資源入隊 → 錄音＋錄像（queue_worker --once）
set -euo pipefail
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../../../.." && pwd -L)}"
export OUT_ROOT
LOG="${OUT_ROOT}/cronlogs/worldlens_auto_produce.log"
# shellcheck source=_flash_marker.sh
source "$OUT_ROOT/ops/template/WEEK/cron/_flash_marker.sh"
MARKER="$(_flash_marker_path)"
PY3="/usr/local/bin/python3"
[[ -x "$PY3" ]] || PY3="$(command -v python3 || true)"
[[ -n "${PY3:-}" && -x "$PY3" ]] || { echo "MISS_PYTHON3" >&2; exit 1; }

mkdir -p "${OUT_ROOT}/cronlogs"
# shellcheck source=_flash_run_log.sh
source "$OUT_ROOT/ops/template/WEEK/cron/_flash_run_log.sh"
flash_run_log_init "$LOG" "快訊製片（備資源＋錄音錄像）"
flash_notify "Worldlens 製片" "已啟動｜STAGE 輸出"

{
  echo "==== AUTO_PRODUCE $(date '+%Y-%m-%d %H:%M:%S %z') ===="
  [[ -f "$MARKER" ]] || { echo "FAIL: 缺 $MARKER（先跑快訊寫作）"; exit 3; }
  RUN=$(head -1 "$MARKER" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')
  [[ -n "$RUN" && -d "$OUT_ROOT/$RUN" ]] || { echo "FAIL: bad marker ${RUN:-empty}"; exit 3; }
  echo "RUN=$RUN"
  flash_stage "備公開資源 flash_prepare_public"
  "$PY3" "$OUT_ROOT/ops/template/WEEK/flash_prepare_public.py" --run "$OUT_ROOT/$RUN"
  flash_stage "備自製資源（頭像 gate＋入隊；OpenArt 須已 portrait_intake）"
  "$PY3" "$OUT_ROOT/ops/template/WEEK/flash_prepare_custom.py" --run "$OUT_ROOT/$RUN"
  flash_stage "queue_worker --once（TTS／包裝／豎片）"
  OUT_ROOT="$OUT_ROOT" /bin/bash "$OUT_ROOT/ops/template/WEEK/queue_worker.sh" --once
  echo "PRODUCE_DONE $(date '+%Y-%m-%d %H:%M:%S %z')"
  flash_notify "Worldlens 製片" "本槽結束｜見 WEEK_CATALOG" "Glass"
}