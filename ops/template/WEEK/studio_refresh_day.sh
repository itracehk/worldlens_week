#!/bin/bash
# 依 slug 日期批次（不重傳片）：
#   預設：package → 封面三行 → --studio-refresh（標題＋封面）
#   --meta-only：package → Studio 只改標題／說明（不 thumbnails.set）
#       占位標題（基本公式／單集｜）不覆寫線上；請先改正本機 deliver 再批量
#   --thumb-only：重生 thumb.jpg → --thumb-only（標題已對齊後用）
#
# 篩選：WEEK_CATALOG stage=uploaded + privacy=public + 有 video_id
#
# 用法（在 OUT 根）：
#   單日：…/studio_refresh_day.sh 2026-11-25 [--dry-run]
#   區間：…/studio_refresh_day.sh 2026-11-13 2026-11-23 [--dry-run]
#   區間：…/studio_refresh_day.sh 2026-11-13..2026-11-23 [--dry-run]
#   分階：…/studio_refresh_day.sh 2026-11-23 --meta-only
#         THUMB_BATCH_PAUSE_SEC=60 …/studio_refresh_day.sh 2026-11-23 --thumb-only
#
set -euo pipefail
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "$0")/../../.." && pwd -L)}"
ARG1="${1:-}"
ARG2="${2:-}"
ARG3="${3:-}"
DRY=0
MODE="refresh"
FROM=""
TO=""

usage() {
  echo "用法: OUT_ROOT=\"\$(pwd -L)\" $0 YYYY-MM-DD [YYYY-MM-DD] [--dry-run]" >&2
  echo "      OUT_ROOT=\"\$(pwd -L)\" $0 YYYY-MM-DD..YYYY-MM-DD [--dry-run]" >&2
  echo "      模式擇一：--meta-only | --thumb-only（預設=標題+封面）" >&2
  exit 2
}

for _a in "$@"; do
  case "$_a" in
    --dry-run) DRY=1 ;;
    --meta-only) MODE="meta-only" ;;
    --thumb-only) MODE="thumb-only" ;;
  esac
done

date_ok() { [[ "$1" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; }

[[ -n "$ARG1" ]] || usage
if [[ "$ARG1" == *".."* ]]; then
  FROM="${ARG1%%..*}"
  TO="${ARG1#*..}"
  [[ "${ARG2:-}" == "--dry-run" ]] && DRY=1
elif date_ok "$ARG2"; then
  FROM="$ARG1"
  TO="$ARG2"
  [[ "${ARG3:-}" == "--dry-run" ]] && DRY=1
else
  FROM="$ARG1"
  TO="$ARG1"
  [[ "${ARG2:-}" == "--dry-run" ]] && DRY=1
fi

date_ok "$FROM" && date_ok "$TO" || usage

cd "$OUT_ROOT"
PY3="$(command -v python3)"
PKG="ops/template/WEEK"
MAP_FILE="$(mktemp)"
"$PY3" <<PY >"$MAP_FILE"
import json
from datetime import datetime
from pathlib import Path

start = datetime.strptime("$FROM", "%Y-%m-%d").date()
end = datetime.strptime("$TO", "%Y-%m-%d").date()
if start > end:
    start, end = end, start
data = json.loads(Path("ops/template/WEEK/WEEK_CATALOG.json").read_text(encoding="utf-8"))
for slug, item in sorted((data.get("items") or {}).items()):
    if len(slug) < 10:
        continue
    try:
        d = datetime.strptime(slug[:10], "%Y-%m-%d").date()
    except ValueError:
        continue
    if not (start <= d <= end):
        continue
    yt = item.get("youtube") or {}
    if item.get("stage") != "uploaded":
        continue
    if yt.get("privacy") != "public":
        continue
    vid = (yt.get("video_id") or "").strip()
    if not vid:
        continue
    print(f"{slug}\t{vid}")
PY

n="$(wc -l <"$MAP_FILE" | tr -d ' ')"
if [[ "$n" -eq 0 ]]; then
  echo "無符合：${FROM}..${TO} public uploaded"
  rm -f "$MAP_FILE"
  exit 0
fi
THUMB_PAUSE="${THUMB_BATCH_PAUSE_SEC:-40}"
if [[ "$MODE" == "thumb-only" || "$MODE" == "refresh" ]]; then
  echo "RANGE=$FROM..$TO count=$n mode=$MODE dry=$DRY thumb_pause=${THUMB_PAUSE}s"
else
  echo "RANGE=$FROM..$TO count=$n mode=$MODE dry=$DRY"
fi

REGEN='from pathlib import Path
from PIL import Image
from make_yt_video import find_title, make_cover_png, detect_series, require_portrait
from portrait_gate import resolve_portrait_label
import sys
run = Path(sys.argv[1])
title = find_title(run)
portraits = require_portrait(run, context=str(run))
label = resolve_portrait_label(run)
series = detect_series(run)
preview = run / "deliver/cover_preview_topic.png"
thumb = run / "deliver/thumb.jpg"
preview.parent.mkdir(parents=True, exist_ok=True)
make_cover_png(title, preview, 1080, 1920, lyrics_mode=True, series=series, hero_topic=True, portraits=portraits, portrait_label=label)
Image.open(preview).convert("RGB").save(thumb, "JPEG", quality=92, optimize=True)
print("thumb", title)'

ok=0 fail=0 i=0
while IFS=$'\t' read -r slug vid; do
  [[ -z "$slug" ]] && continue
  i=$((i + 1))
  run="goods/week/$slug"
  echo "=== [$i/$n] $slug ==="
  if [[ "$DRY" -eq 1 ]]; then
    echo "dry-run: mode=$MODE $run video_id=${vid:-?}"
    ok=$((ok + 1))
    continue
  fi
  case "$MODE" in
    meta-only)
      if ! "$PY3" "$PKG/package_episode.py" --run "$run"; then fail=$((fail + 1)); continue; fi
      if ! "$PY3" "$PKG/flash_youtube_upload.py" --run "$run" --meta-only; then fail=$((fail + 1)); continue; fi
      ;;
    thumb-only)
      if ! PYTHONPATH="$PKG:ops:ops/system" "$PY3" -c "$REGEN" "$run"; then fail=$((fail + 1)); continue; fi
      if ! "$PY3" "$PKG/flash_youtube_upload.py" --run "$run" --thumb-only; then fail=$((fail + 1)); continue; fi
      ;;
    refresh|*)
      if ! "$PY3" "$PKG/package_episode.py" --run "$run"; then fail=$((fail + 1)); continue; fi
      if ! PYTHONPATH="$PKG:ops:ops/system" "$PY3" -c "$REGEN" "$run"; then fail=$((fail + 1)); continue; fi
      if ! "$PY3" "$PKG/flash_youtube_upload.py" --run "$run" --studio-refresh; then fail=$((fail + 1)); continue; fi
      ;;
  esac
  ok=$((ok + 1))
  if [[ "$MODE" == "thumb-only" || "$MODE" == "refresh" ]]; then
    if [[ "$i" -lt "$n" && "$THUMB_PAUSE" -gt 0 ]]; then
      echo "thumb batch pause ${THUMB_PAUSE}s…"
      sleep "$THUMB_PAUSE"
    fi
  fi
done <"$MAP_FILE"
rm -f "$MAP_FILE"
echo "DONE ok=$ok fail=$fail"
[[ "$fail" -eq 0 ]]