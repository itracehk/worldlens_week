#!/usr/bin/env bash
# 單集一鍵（B｜2026-11-17）
# 預設：TTS（若缺）→ 包裝 → 橫板匯報規格（不上載；等「上載」口令）
# 用法:
#   ops/run_episode.sh goods/week/<slug>              # 產片
#   ops/run_episode.sh goods/week/<slug> --upload     # 產片後上載
#   ops/run_episode.sh goods/week/<slug> --upload-only  # 只上載（成片已過）
# 測流: PRIVACY=private ops/run_episode.sh goods/week/<slug> --upload
# 重傳: ops/run_episode.sh goods/week/<slug> --upload-only --force-reupload
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd -L)"  # FLASH→OUT
PRIVACY="${PRIVACY:-private}"
DO_PRODUCE=1
DO_UPLOAD=0
FORCE_REUPLOAD=0
PRODUCE_MODE=full
PUBLISH_CHANNEL=""
RUN=""

usage() {
  cat <<'EOF'
單集一鍵：預設 TTS（若缺）→包裝→橫板（匯報規格；不上載）
  ops/run_episode.sh goods/week/<slug>
  ops/run_episode.sh goods/week/<slug> --upload
  ops/run_episode.sh goods/week/<slug> --upload-only --channel dahang_kuaixun
  ops/run_episode.sh goods/week/<slug> --upload-only   # upload_config 全部目標（可多頻道）
  PRIVACY=private ops/run_episode.sh goods/week/<slug> --upload
  ops/run_episode.sh goods/week/<slug> --upload-only --channel dahang_kuaixun,xiaomishu
EOF
  exit "${1:-0}"
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help) usage 0 ;;
    --upload) DO_UPLOAD=1; shift ;;
    --upload-only) DO_PRODUCE=0; DO_UPLOAD=1; shift ;;
    --audio-only) DO_PRODUCE=1; PRODUCE_MODE=audio; shift ;;
    --video-only) DO_PRODUCE=1; PRODUCE_MODE=video; shift ;;
    --force-reupload) FORCE_REUPLOAD=1; shift ;;
    --channel)
      PUBLISH_CHANNEL="${2:?--channel 需要頻道鍵}"
      shift 2
      ;;
    --channel=*) PUBLISH_CHANNEL="${1#*=}"; shift ;;
    --privacy)
      PRIVACY="${2:?--privacy 需要 public|private|unlisted}"
      shift 2
      ;;
    --privacy=*) PRIVACY="${1#*=}"; shift ;;
    -*)
      echo "未知參數: $1" >&2
      usage 1
      ;;
    *)
      if [[ -n "$RUN" ]]; then
        echo "多餘參數: $1（run 已是 $RUN）" >&2
        exit 1
      fi
      RUN="$1"
      shift
      ;;
  esac
done

[[ -n "$RUN" ]] || { echo "需要 run 路徑，如 goods/week/2026-11-13_celeb-musk-probe" >&2; usage 1; }

cd "$ROOT"
OUT_ROOT="${OUT_ROOT:-$ROOT}"
_CRON_SH="${ROOT}/ops/template/WEEK/cron/_flash_run_log.sh"
if [[ -f "$_CRON_SH" ]]; then
  # shellcheck source=/dev/null
  source "$_CRON_SH"
  if [[ -n "${WORLDLENS_O25_EXEC:-}" ]]; then
    flash_run_log_init_o25 "${OUT_ROOT}/cronlogs/worldlens_run_episode.log" "快訊 run_episode"
  elif [[ -t 1 && "${WORLDLENS_PIPELINE_QUIET:-}" != "1" && "${FLASH_RUN_EPISODE_LIVE:-}" != "1" ]]; then
    export FLASH_RUN_EPISODE_LIVE=1
    flash_run_log_init "${OUT_ROOT}/cronlogs/worldlens_run_episode.log" "快訊 run_episode"
  fi
fi
_RUN_LOG_STAGE() {
  if declare -F flash_stage >/dev/null 2>&1; then
    flash_stage "$@"
  else
    echo "==== STAGE $(date '+%Y-%m-%d %H:%M:%S')｜$* ===="
  fi
}

_mp3_ready() {
  local f="${1:-}"
  [[ -n "$f" ]] || return 1
  [[ -f "$f" ]] || return 1
  [[ -f "${f}.PLACEHOLDER" ]] && return 1
  local sz
  sz="$(wc -c <"$f" | tr -d ' ')"
  [[ "${sz:-0}" -ge 500 ]] || return 1
  return 0
}
RUN_PATH="$RUN"
[[ "$RUN" = /* ]] || RUN_PATH="$ROOT/$RUN"
[[ -d "$RUN_PATH" ]] || { echo "run 不存在: $RUN_PATH" >&2; exit 1; }
SLUG="$(basename "$RUN_PATH")"
# 部件正本＝run 目錄；庫跟 run（手改檔不被舊庫卡住）
python3 ops/template/WEEK/flash_manifest.py --slug "$SLUG" --sync-from-run >/dev/null 2>&1 || true
# 產品總表：工序後寫回鏡像（docs/PRODUCT_SHEET.md）
catalog_stage() {
  python3 ops/template/WEEK/flash_manifest.py --slug "$SLUG" --stage "$1" >/dev/null || true
}
catalog_fail() {
  python3 ops/template/WEEK/flash_manifest.py --slug "$SLUG" --fail-reason "$1" >/dev/null || true
}

if [[ "$DO_PRODUCE" -eq 1 ]]; then
  catalog_stage producing
  _RUN_LOG_STAGE "portrait_gate"
  # portrait_gate 全表驗（無隊列／無 .intake_pass）
  python3 ops/template/WEEK/portrait_gate.py --run "$RUN_PATH" || {
    catalog_fail "portrait_gate"
    exit 1
  }

  NARR=""
  for c in narration_v2_hormone.txt narration_chunks.txt; do
    if [[ -f "$RUN_PATH/audio/$c" ]]; then NARR="$RUN_PATH/audio/$c"; break; fi
  done
  if [[ -z "$NARR" ]]; then
    NARR=$(ls "$RUN_PATH"/audio/narration_*.txt 2>/dev/null | head -1 || true)
  fi
  MP3=""
  while IFS= read -r cand; do
    [[ -n "$cand" ]] || continue
    if _mp3_ready "$cand"; then
      MP3="$cand"
      break
    fi
  done < <(ls "$RUN_PATH"/audio/*hormone*.mp3 "$RUN_PATH"/audio/*1p2x.mp3 2>/dev/null || true)

  # --audio-only＝人點口播必重錄（禁因舊 mp3 自跳過）。
  # full＝僅當講稿不比現成 mp3 新才可跳過 TTS。
  MP3_SKIP_TTS=""
  if [[ "$PRODUCE_MODE" != "audio" ]] && [[ -n "${MP3:-}" ]] && _mp3_ready "$MP3"; then
    if [[ -z "${NARR:-}" ]] || [[ ! "$NARR" -nt "$MP3" ]]; then
      MP3_SKIP_TTS="$MP3"
    else
      echo "快訊錄音：講稿新於 mp3 → 重跑 TTS（$NARR）"
    fi
  fi

  if [[ "$PRODUCE_MODE" == "audio" || "$PRODUCE_MODE" == "full" ]]; then
    if [[ -z "${MP3_SKIP_TTS:-}" ]]; then
      [[ -n "$NARR" ]] || { catalog_fail "缺 narration"; echo "缺講稿 narration_*.txt 且無 mp3：$RUN_PATH/audio" >&2; exit 1; }
      OUT_MP3="$RUN_PATH/audio/ep_auto_1p2x.mp3"
      if [[ -f "$OUT_MP3" ]] && [[ "$(wc -c <"$OUT_MP3" | tr -d ' ')" -gt 0 ]]; then
        python3 ops/template/WEEK/flash_part_archive.py --slug "$SLUG" --part audio --note "pre_tts" 2>/dev/null || true
      fi
      _RUN_LOG_STAGE "匯報錄音 tts_chunks｜$NARR"
      echo "匯報錄音：TTS ← $NARR → $OUT_MP3"
      python3 ops/template/WEEK/tts_chunks.py --input "$NARR" --output "$OUT_MP3" || { catalog_fail "tts"; exit 1; }
      if [[ -f "${OUT_MP3}.PLACEHOLDER" ]]; then
        rm -f "${OUT_MP3}.PLACEHOLDER"
      fi
      MP3="$OUT_MP3"
    fi
    if [[ "$PRODUCE_MODE" == "audio" ]]; then
      if [[ -n "${MP3_SKIP_TTS:-}" ]]; then
        echo "匯報錄音：已有 mp3 且講稿未更新，跳過 TTS → ${MP3_SKIP_TTS}"
      fi
      if ! _mp3_ready "${MP3:-$RUN_PATH/audio/ep_auto_1p2x.mp3}"; then
        catalog_fail "tts_empty"
        echo "匯報錄音失敗：mp3 未就緒（占位或 0 字節）" >&2
        exit 1
      fi
      python3 ops/system/catalog_report_emit.py --host Mini --action produced --slug "$SLUG" --note "stage=audio" || true
      echo "匯報錄音完成：$RUN_PATH/audio｜輸入=$(basename "${NARR:-}")｜下一步「影片錄像」"
      exit 0
    fi
  fi

  if [[ "$PRODUCE_MODE" == "video" || "$PRODUCE_MODE" == "full" ]]; then
    MP3=$(ls "$RUN_PATH"/audio/*hormone*.mp3 "$RUN_PATH"/audio/*1p2x.mp3 2>/dev/null | head -1 || true)
    [[ -n "${MP3:-}" ]] || { catalog_fail "缺 mp3"; echo "快訊錄像需先「快訊錄音」：$RUN_PATH/audio" >&2; exit 1; }
    _RUN_LOG_STAGE "包裝 package_episode"
    python3 ops/template/WEEK/package_episode.py --run "$RUN_PATH" || { catalog_fail "package"; exit 1; }
    LABEL=""
    if [[ -f "$RUN_PATH/README.md" ]]; then
      LABEL=$(sed -nE 's/.*貼簽：`([^`]+)`.*/\1/p' "$RUN_PATH/README.md" | head -1 || true)
    fi
    MAKE_ARGS=(--run "$RUN_PATH" --lyrics)
    if [[ -n "$LABEL" ]]; then
      MAKE_ARGS+=(--portrait-label "$LABEL")
    fi
    MP4="$RUN_PATH/deliver/yt_upload.mp4"
    if [[ -f "$MP4" ]] && [[ "$(wc -c <"$MP4" | tr -d ' ')" -gt 0 ]]; then
      python3 ops/template/WEEK/flash_part_archive.py --slug "$SLUG" --part video --note "pre_ffmpeg" 2>/dev/null || true
    fi
    if [[ -f "$RUN_PATH/deliver/storyboard_frames/shot_01.jpg" ]] \
      && [[ -f "$RUN_PATH/deliver/storyboard_memo_v14.md" ]]; then
      _RUN_LOG_STAGE "橫板 week_memo_video（P05 分鏡 v14）"
      python3 ops/template/WEEK/week_memo_video.py --run "$RUN_PATH" \
        || { catalog_fail "week_memo_video"; exit 1; }
    else
      _RUN_LOG_STAGE "橫板 make_yt_video（遺留 FLASH 底圖）"
      python3 ops/template/WEEK/make_yt_video.py "${MAKE_ARGS[@]}" \
        || { catalog_fail "make_yt_video"; exit 1; }
    fi
    python3 ops/template/WEEK/flash_manifest.py --slug "$SLUG" --sync-deliver --stage produced >/dev/null || true
  fi
  if [[ "$DO_UPLOAD" -eq 1 ]]; then
    if [[ -f ops/template/WEEK/week_make_thumb.py ]]; then
      python3 ops/template/WEEK/week_make_thumb.py --run "$RUN_PATH" 2>/dev/null || true
    fi
    echo "產片完成：$RUN_PATH/deliver/yt_upload.mp4 → 接著上載"
  else
    if [[ -f ops/template/WEEK/week_make_thumb.py ]]; then
      python3 ops/template/WEEK/week_make_thumb.py --run "$RUN_PATH" 2>/dev/null || true
    fi
    echo "產片完成（未上載）：$RUN_PATH/deliver/yt_upload.mp4｜庫鏡像可選 sync"
    # Mini／本機製片收尾：及時改動報表（不打線上）
    python3 ops/system/catalog_report_emit.py --host Mini --action produced --slug "$SLUG" || true
  fi
fi

if [[ "$DO_UPLOAD" -eq 1 ]]; then
  catalog_stage uploading
  _RUN_LOG_STAGE "YouTube 上載 flash_youtube_upload privacy=${PRIVACY}"
  UP_ARGS=(--run "$RUN_PATH" --privacy "$PRIVACY")
  if [[ -n "${PUBLISH_CHANNEL:-}" ]]; then
    UP_ARGS+=(--channel "${PUBLISH_CHANNEL}")
  fi
  if [[ "$FORCE_REUPLOAD" -eq 1 ]]; then
    UP_ARGS+=(--force-reupload)
  fi
  python3 ops/template/WEEK/flash_youtube_upload.py "${UP_ARGS[@]}" || { catalog_fail "youtube_upload"; exit 1; }
  echo "上載完成：${PRIVACY}｜結果見 upload/yt_upload_result.txt（正本 goods＞DB）"
  cat "$RUN_PATH/upload/yt_upload_result.txt" 2>/dev/null \
    || cat "$RUN_PATH/deliver/yt_upload_result.txt" 2>/dev/null || true
  # uploaded／thumb_* → flash_youtube_upload 工人分步 emit（禁此處重複登記）
elif [[ "$DO_PRODUCE" -eq 1 ]]; then
  echo "下一步：口令「快訊發佈」→ ops/run_episode.sh $RUN --upload-only"
fi
