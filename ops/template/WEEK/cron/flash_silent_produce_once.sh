#!/bin/bash
# Cron製作＝靜默寫作＋圖像準備＋錄製＋靜默審核（一題｜禁 M02 上載）
# 正本｜ops/template/WEEK/cron/
set -euo pipefail
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../../../.." && pwd -L)}"
export OUT_ROOT
# shellcheck source=_flash_marker.sh
source "$OUT_ROOT/ops/template/WEEK/cron/_flash_marker.sh"
MARKER="$(_flash_marker_path)"
PASS_PY="${OUT_ROOT}/ops/template/WEEK/flash_silent_lifecycle_passes.py"
PY3="/usr/local/bin/python3"
[[ -x "$PY3" ]] || PY3="$(command -v python3 || true)"
# shellcheck source=_flash_w01_gate.sh
source "$OUT_ROOT/ops/template/WEEK/cron/_flash_w01_gate.sh"
flash_w01_gate_or_exit
export FORCE_AUTO_TOPIC="${FORCE_AUTO_TOPIC:-1}"
export FULL_PIPELINE=1
export FLASH_WRITE_ONLY=1
export FLASH_SILENT_CRON=1
export FLASH_SILENT_LIFECYCLE_PASSES=1

/bin/bash "$OUT_ROOT/ops/template/WEEK/cron/flash_auto_full_once.sh"

[[ -f "$MARKER" ]] || { echo "FAIL: 缺 marker（寫作後）"; exit 3; }
RUN=$(head -1 "$MARKER" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')
SLUG="${RUN##*/}"
[[ -n "$SLUG" ]] || { echo "FAIL: 缺 slug"; exit 3; }

"$PY3" "$PASS_PY" --slug "$SLUG" --verify write

/bin/bash "$OUT_ROOT/ops/template/WEEK/cron/flash_auto_produce_once.sh"

"$PY3" "$PASS_PY" --slug "$SLUG" --phase produce --note "Cron製作"
"$PY3" "$PASS_PY" --slug "$SLUG" --verify produce

MP4="${OUT_ROOT}/${RUN}/deliver/yt_upload.mp4"
[[ -f "$MP4" ]] || { echo "FAIL: 缺成片 mp4"; exit 4; }

"$PY3" "$PASS_PY" --slug "$SLUG" --verify cron_make

echo "Cron製作完成｜待 Cron發佈（靜默發佈）讀 --upload-ready"