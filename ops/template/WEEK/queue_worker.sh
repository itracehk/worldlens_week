#!/bin/bash
# 工人：點名 goods/week/<slug> 跑 run_episode（2026-11-30）
#   製片：produce_queue[] 已廢 → 須 FLASH_PRODUCE_SLUG 或空跑 exit
#   發佈：--upload 已廢 batch → 須 FLASH_UPLOAD_SLUG 或 exit
# 正本＝run_episode.sh goods/week/<slug> [--audio-only|--video-only|--upload-only]
#
# 用法:
#   /bin/bash ops/queue_worker.sh --check
#   OUT_ROOT=<當前 OUT／link path> /bin/bash ops/queue_worker.sh --once --upload
#
set -eo pipefail
# 不用 set -u：舊 bash／不完整拷貝時錯誤訊息難讀；改為顯式檢查

# launchd／非登入 SSH 的 PATH 往往只有 /usr/bin —— 補本機常見路徑（Mini 2014）
export PATH="/usr/local/bin:/opt/local/bin:${HOME}/Library/Python/3.11/bin:${HOME}/Library/Python/3.9/bin:${HOME}/.local/bin:${PATH}"

# 預設＝本腳本所在 OUT 的邏輯／link path（pwd -L；經 symlink 進則保留 link）
ROOT_SCRIPT="$(cd "$(dirname "$0")/../../.." && pwd -L)"  # FLASH→products→ops→OUT
OUT_ROOT="${OUT_ROOT:-$ROOT_SCRIPT}"
RUNS=""
DRY_RUN=0
CHECK_ONLY=0
ONCE=0
DO_UPLOAD=0
PRODUCE_AUDIO=0
PRODUCE_VIDEO=0
MAX_JOBS="${MAX_JOBS:-20}"

usage() {
  sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'
  exit "${1:-0}"
}

INTAKE_QUEUE=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help) usage 0 ;;
    --dry-run) DRY_RUN=1; shift ;;
    --check) CHECK_ONLY=1; shift ;;
    --once) ONCE=1; shift ;;
    --upload) DO_UPLOAD=1; shift ;;
    --audio-only) PRODUCE_AUDIO=1; shift ;;
    --video-only) PRODUCE_VIDEO=1; shift ;;
    --out)
      if [[ $# -lt 2 || -z "${2}" ]]; then
        echo "FAIL: --out 需要路徑" >&2
        exit 1
      fi
      OUT_ROOT="$2"
      shift 2
      ;;
    *)
      echo "未知參數: $1" >&2
      usage 1
      ;;
  esac
done

if [[ "$DO_UPLOAD" -eq 1 ]]; then
  QUEUE_KIND="publish"
else
  QUEUE_KIND="produce"
fi
export FLASH_DEQUEUE_QUEUE="$QUEUE_KIND"

log() { printf '[queue_worker] %s\n' "$*"; }

if [[ "$DO_UPLOAD" -eq 1 && -z "${FLASH_UPLOAD_SLUG:-}" ]]; then
  log "SKIP: 禁 batch 發佈（無隊列）｜點名 FLASH_UPLOAD_SLUG=<slug> 或 run_episode --upload-only"
  exit 0
fi
if [[ "$DO_UPLOAD" -eq 0 && -z "${FLASH_PRODUCE_SLUG:-}" ]]; then
  log "SKIP: 禁 batch 製片（無隊列）｜點名 FLASH_PRODUCE_SLUG=<slug> 或 run_episode 點名路徑"
  exit 0
fi
fail() { log "FAIL: $*"; exit 1; }

if [[ -z "$OUT_ROOT" ]]; then
  fail "OUT_ROOT 空白。例: OUT_ROOT=<當前 OUT／link path>"
fi
if [[ ! -d "$OUT_ROOT" ]]; then
  fail "OUT_ROOT 不存在或不是目錄: $OUT_ROOT"
fi
# 保留邏輯／link path（勿 pwd -P 解成 Dropbox 實路徑）
OUT_ROOT="$(cd "$OUT_ROOT" && pwd -L)"
RUNS="${OUT_ROOT}/runs"
INTAKE_QUEUE="${RUNS}/INTAKE_QUEUE.txt"

resolve_episode_run() {
  local slug="$1"
  python3 -c "import sys; sys.path.insert(0, '${OUT_ROOT}/ops'); from product_run_paths import run_dir; print(run_dir('${slug}'))"
}

episode_run_relpath() {
  local slug="$1"
  python3 -c "import sys; sys.path.insert(0, '${OUT_ROOT}/ops'); from product_run_paths import run_relpath; print(run_relpath('${slug}'))"
}
PRODUCT_CATALOG="${OUT_ROOT}/ops/template/WEEK/WEEK_CATALOG.json"

if [[ -L "$RUNS" && ! -d "$RUNS" ]]; then
  fail "runs 是壞掉的 symlink: $RUNS -> $(readlink "$RUNS" 2>/dev/null || echo '?') （先掛好共享再跑）"
fi
if [[ ! -d "$RUNS" ]]; then
  fail "缺 runs 目錄: $RUNS — 先執行: ln -s /path/to/share/runs \"$RUNS\""
fi

_CRON_DIR="${OUT_ROOT}/ops/template/WEEK/cron"
if [[ -t 1 && "${WORLDLENS_PIPELINE_QUIET:-}" != "1" && "${FLASH_QUEUE_LIVE_LOG:-}" != "1" ]]; then
  export FLASH_QUEUE_LIVE_LOG=1
  _QLOG="${OUT_ROOT}/cronlogs/worldlens_queue_worker.log"
  if [[ "$DO_UPLOAD" -eq 1 ]]; then
    _QLABEL="快訊發佈（YouTube 上載）"
  elif [[ "$PRODUCE_AUDIO" -eq 1 ]]; then
    _QLABEL="快訊錄音"
  elif [[ "$PRODUCE_VIDEO" -eq 1 ]]; then
    _QLABEL="快訊錄像"
  else
    _QLABEL="快訊製片（queue_worker）"
  fi
  # shellcheck source=/dev/null
  source "${_CRON_DIR}/_flash_run_log.sh"
  flash_run_log_init "$_QLOG" "$_QLABEL"
  flash_notify "Worldlens" "${_QLABEL}｜STAGE／進度"
fi

# 發現閘：缺快訊文件包／門牌＝軟下線 → 安靜停（禁空轉）
GATE_PY="${OUT_ROOT}/ops/system/product_prompt_gate.py"
if [[ -f "$GATE_PY" ]]; then
  if ! python3 "$GATE_PY" --check week >/dev/null 2>&1; then
    log "SKIP: 產品軟下線｜匯報｜缺文件包 ops/template/WEEK/"
    exit 0
  fi
fi

has_narration() {
  local d="$1"
  [[ -d "$d/audio" ]] || return 1
  ls "$d"/audio/narration_*.txt >/dev/null 2>&1
}

# 頭像就緒（portrait_gate 或實檔；非【過】薄章）
has_portrait_ready() {
  local d="$1"
  [[ -f "$d/assets/portrait.jpg" ]] && return 0
  local gate="$OUT_ROOT/ops/template/WEEK/portrait_gate.py"
  if [[ -f "$gate" ]]; then
    python3 "$gate" --run "$d" --stamp-only >/dev/null 2>&1 && return 0
  fi
  return 1
}

has_deliver_mp4() {
  local d="$1"
  [[ -f "$d/deliver/yt_upload.mp4" ]] && return 0
  [[ -f "$d/deliver/yt_upload_vertical.mp4" ]] && return 0
  return 1
}

is_pending() {
  # 待產：尚無橫板成片
  local d="$1"
  has_narration "$d" || return 1
  has_portrait_ready "$d" || return 1
  [[ -f "$d/.queue_skip" ]] && return 1
  [[ -f "$d/.queue_done" ]] && return 1
  [[ -f "$d/.queue_lock" ]] && return 1
  has_deliver_mp4 "$d" && return 1
  return 0
}

is_publish_pending() {
  local d="$1"
  [[ -f "$d/.queue_lock" ]] && return 1
  [[ -f "$d/.publish_done" ]] && return 1
  [[ -f "$d/.queue_skip" ]] && return 1
  has_deliver_mp4 "$d" || return 1
  if [[ -f "$d/deliver/yt_upload_result.txt" ]] && grep -q '^video_id=' "$d/deliver/yt_upload_result.txt" 2>/dev/null; then
    return 1
  fi
  return 0
}

needs_upload_retry() {
  # 發佈隊：已過片、上載失敗／尚無收據 → 只重上載
  local d="$1"
  is_publish_pending "$d" && return 0
  [[ -f "$d/.queue_skip" ]] && return 1
  [[ -f "$d/.publish_done" ]] && return 1
  [[ -f "$d/.queue_lock" ]] && return 1
  has_deliver_mp4 "$d" || return 1
  if [[ -f "$d/deliver/yt_upload_result.txt" ]] && grep -q '^video_id=' "$d/deliver/yt_upload_result.txt" 2>/dev/null; then
    return 1
  fi
  return 0
}

is_workable() {
  local d="$1"
  if [[ "$QUEUE_KIND" == "publish" ]]; then
    is_publish_pending "$d" && return 0
    needs_upload_retry "$d" && return 0
    return 1
  fi
  is_pending "$d" && return 0
  return 1
}

# 只讀總表隊列（禁 for runs/*）
read_intake_slugs() {
  local py="$OUT_ROOT/ops/template/WEEK/flash_manifest.py"
  local qflag="--produce-queue"
  [[ "$QUEUE_KIND" == "publish" ]] && qflag="--upload-ready"
  if [[ -f "$py" ]]; then
    python3 "$py" "$qflag" 2>/dev/null | while IFS= read -r line; do
      [[ -z "$line" || "$line" == "(empty)" ]] && continue
      case "$line" in
        */*|.*|*..*) continue ;;
      esac
      printf '%s\n' "$line"
    done
    return 0
  fi
  # 無 manifest 模組時退回鏡像檔
  [[ -f "$INTAKE_QUEUE" ]] || return 0
  local line
  while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line%%#*}"
    line="$(printf '%s' "$line" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
    [[ -z "$line" ]] && continue
    case "$line" in
      */*|.*|*..*) continue ;;
    esac
    printf '%s\n' "$line"
  done <"$INTAKE_QUEUE"
}

dequeue_slug() {
  local slug="$1"
  # argv: [1]=FLASH ops dir｜[2]=slug（硬：勿再插 system path，否則 argv[2] 錯位→出隊失敗）
  python3 - "$OUT_ROOT/ops/template/WEEK" "$slug" <<'PY'
import sys
from pathlib import Path
ops = Path(sys.argv[1])
sys.path.insert(0, str(ops))
import os
from flash_manifest import dequeue, sync_deliver_uris, get_item, patch_item
slug = sys.argv[2]
queue = os.environ.get("FLASH_DEQUEUE_QUEUE", "produce")
dequeue(slug, queue=queue)
sync_deliver_uris(slug)
item = get_item(slug) or {}
yt = (item.get("youtube") or {}).get("video_id")
if not yt:
    hist = item.get("upload_history") or []
    if hist and isinstance(hist[-1], dict):
        yt = hist[-1].get("video_id")
if queue == "publish" and yt:
    patch_item(slug, stage="uploaded")
elif queue == "produce" and not yt:
    patch_item(slug, stage="produced")
PY
}

check_feasibility() {
  local ok=1
  log "OUT_ROOT=$OUT_ROOT"
  log "點名工人 queue_kind=$QUEUE_KIND（無隊列）"
  log "產品總表: $PRODUCT_CATALOG（全部片子一份；禁掃 runs/）"
  if [[ -L "$RUNS" ]]; then
    log "runs: symlink → $(readlink "$RUNS")"
  else
    log "runs: 一般目錄 $RUNS"
  fi
  if [[ -d "$RUNS" ]]; then
    log "runs 可進: ok"
  else
    log "runs 不可進（掛載掉了？）"; ok=0
  fi
  if [[ -w "$RUNS" ]]; then
    log "runs 可寫: ok（產片會寫 deliver／.queue_*）"
  else
    log "runs 不可寫"; ok=0
  fi
  if [[ -e "$OUT_ROOT/ops/template/WEEK/run_episode.sh" ]]; then
    log "ops/template/WEEK/run_episode.sh: ok"
  else
    log "缺 ops/template/WEEK/run_episode.sh（ops 應在本機 OUT，勿只靠共享）"; ok=0
  fi
  if [[ -f "$PRODUCT_CATALOG" ]]; then
    log "WEEK_CATALOG: ok"
  else
    log "WEEK_CATALOG: 尚無（MBP intake_enqueue 會建）"
  fi
  command -v python3 >/dev/null || { log "缺 python3"; ok=0; }
  command -v ffmpeg >/dev/null || { log "缺 ffmpeg"; ok=0; }
  if python3 -c "import edge_tts" 2>/dev/null || command -v edge-tts >/dev/null; then
    log "edge_tts: ok"
  else
    log "缺 edge_tts"; ok=0
  fi
  if [[ "$DO_UPLOAD" -eq 1 ]]; then
    SECRETS_DIR="$(python3 "$OUT_ROOT/ops/system/secrets_env.py" --print-dir 2>/dev/null || true)"
    if [[ -n "$SECRETS_DIR" && ( -f "$SECRETS_DIR/token.json" || -f "$SECRETS_DIR/client_secret.json" ) ]]; then
      log "secrets: 本環境槽可見（${SECRETS_DIR#$OUT_ROOT/}）"
    else
      log "--upload 但缺本環境 secrets 槽（ops/ENV→ops/secrets/A|B）"; ok=0
    fi
  else
    log "上載: 關閉（預設只產片）"
  fi
  # 只對隊列表內 slug 驗單（不掃全碟）
  local n=0 blocked=0 stale=0 base j
  while IFS= read -r base; do
    [[ -z "$base" ]] && continue
    j="$(resolve_episode_run "$base")"
    if [[ ! -d "$j" ]]; then
      stale=$((stale + 1))
      log "queue_missing_dir: $base"
      continue
    fi
    if [[ "$QUEUE_KIND" == "publish" ]]; then
      if is_publish_pending "$j" || needs_upload_retry "$j"; then
        n=$((n + 1))
        log "publish_pending: $base"
      else
        stale=$((stale + 1))
        log "publish_stale: $base（未就緒／已上）"
      fi
    elif is_pending "$j"; then
      n=$((n + 1))
      log "produce_pending: $base"
    elif has_narration "$j" && ! has_portrait_ready "$j"; then
      blocked=$((blocked + 1))
      log "blocked_intake: $base（缺 portrait／庫掛載｜請 K05/K06）"
    else
      stale=$((stale + 1))
      log "produce_stale: $base（已 done／skip／有豎片已上／缺稿）"
    fi
  done < <(read_intake_slugs)
  log "待處理 job 數: $n｜入庫未齊: $blocked｜隊列過期/缺目錄: $stale"
  [[ "$ok" -eq 1 ]] || fail "可行性檢查未過"
  log "CHECK PASS"
}

# 上載收據 thumb=pending_cover｜片已 public 但 API 封面失敗時禁 HEAL 吞失敗
receipt_thumb_pending() {
  local run="$1"
  local f
  [[ -d "$run/deliver" ]] || return 1
  for f in "$run/deliver/yt_upload_result.txt" "$run/deliver"/yt_upload_result.*.txt; do
    [[ -f "$f" ]] || continue
    if grep -qE '^thumb=(pending_cover|failed)$' "$f" 2>/dev/null; then
      return 0
    fi
  done
  return 1
}

list_pending() {
  if [[ -n "${FLASH_UPLOAD_SLUG:-}" ]]; then
    printf '%s\n' "$FLASH_UPLOAD_SLUG"
    return 0
  fi
  if [[ -n "${FLASH_PRODUCE_SLUG:-}" ]]; then
    printf '%s\n' "$FLASH_PRODUCE_SLUG"
    return 0
  fi
  local n=0 base j
  while IFS= read -r base; do
    [[ -z "$base" ]] && continue
    j="$(resolve_episode_run "$base")"
    [[ -d "$j" ]] || continue
    is_workable "$j" || continue
    printf '%s\n' "$base"
    n=$((n + 1))
    [[ "$n" -ge "$MAX_JOBS" ]] && break
  done < <(read_intake_slugs)
}

process_one() {
  local slug="$1"
  local run
  run="$(resolve_episode_run "$slug")"
  local run_rel
  run_rel="$(episode_run_relpath "$slug")"
  local stamp
  local upload_only=0
  stamp="$(date -u +%Y%m%dT%H%M%SZ)"

  [[ -d "$run" ]] || fail "run 消失: $slug"
  is_workable "$run" || fail "已非 pending/upload_retry: $slug"
  if [[ "$QUEUE_KIND" == "publish" ]]; then
    if needs_upload_retry "$run"; then
      upload_only=1
    fi
  fi

  if [[ "$DRY_RUN" -eq 1 ]]; then
    if [[ "$upload_only" -eq 1 && "$DO_UPLOAD" -eq 1 ]]; then
      log "DRY-RUN: $slug → run_episode.sh --upload-only"
    elif [[ "$DO_UPLOAD" -eq 1 ]]; then
      log "DRY-RUN: $slug → run_episode.sh --upload"
    else
      log "DRY-RUN: $slug → run_episode.sh（不上載）"
    fi
    return 0
  fi

  printf 'locked_at=%s\n' "$stamp" >"$run/.queue_lock"
  # 做事前記總表
  if [[ "$upload_only" -eq 1 ]]; then
    python3 "$OUT_ROOT/ops/template/WEEK/flash_manifest.py" --slug "$slug" --stage uploading >/dev/null 2>&1 || true
  else
    python3 "$OUT_ROOT/ops/template/WEEK/flash_manifest.py" --slug "$slug" --stage producing >/dev/null 2>&1 || true
  fi

  local rc=0
  (
    cd "$OUT_ROOT"
    if [[ "$DO_UPLOAD" -eq 1 ]]; then
      if [[ "$upload_only" -eq 1 ]] || has_deliver_mp4 "$run"; then
        bash ops/template/WEEK/run_episode.sh "$run_rel" --upload-only
      else
        log "FAIL: 快訊發佈需先製片（缺 deliver/yt_upload.mp4）: $slug"
        exit 2
      fi
    elif [[ "$PRODUCE_AUDIO" -eq 1 ]]; then
      bash ops/template/WEEK/run_episode.sh "$run_rel" --audio-only
    elif [[ "$PRODUCE_VIDEO" -eq 1 ]]; then
      bash ops/template/WEEK/run_episode.sh "$run_rel" --video-only
    else
      bash ops/template/WEEK/run_episode.sh "$run_rel"
    fi
  ) || rc=$?

  rm -f "$run/.queue_lock"
  # 雙跑／半成功：rc≠0 但已有 video_id 或豎片 → 當成功收尾（勿假 FAIL 通知）
  if [[ "$rc" -ne 0 ]]; then
    local heal=0
    if [[ -f "$run/deliver/yt_upload_result.txt" ]] && grep -q '^video_id=' "$run/deliver/yt_upload_result.txt" 2>/dev/null; then
      heal=1
    elif compgen -G "$run/deliver/yt_upload_result"*.txt >/dev/null 2>&1; then
      for _ur in "$run/deliver"/yt_upload_result*.txt; do
        if [[ -f "$_ur" ]] && grep -q '^video_id=' "$_ur" 2>/dev/null; then
          heal=1
          break
        fi
      done
    elif has_deliver_mp4 "$run" && [[ "$DO_UPLOAD" -eq 0 ]]; then
      heal=1
    fi
    if [[ "$heal" -eq 1 ]]; then
      if [[ "$DO_UPLOAD" -eq 1 ]] && receipt_thumb_pending "$run"; then
        log "PARTIAL: $slug 片已上但封面未完成→禁 HEAL（保留 rc ＋火警）"
        heal=0
      fi
    fi
    if [[ "$heal" -eq 1 ]]; then
      log "HEAL: $slug rc=$rc 但交付已在 → 當 DONE（疑雙跑）"
      rc=0
    fi
  fi
  if [[ "$rc" -eq 0 ]]; then
    {
      echo "finished_at=$stamp"
      echo "upload=$DO_UPLOAD"
      echo "queue=$QUEUE_KIND"
    } >"$run/.queue_done"
    if [[ "$DO_UPLOAD" -eq 1 ]]; then
      echo "finished_at=$stamp" >"$run/.publish_done"
    fi
    rm -f "$run/.queue_failed"
    dequeue_slug "$slug" || true
    log "DONE: $slug（已回寫 WEEK_CATALOG 鏡像；無隊列）"
    # run_episode 內已 emit；此處補 queue 層備註（避免漏 upload=0／1）
    python3 "$OUT_ROOT/ops/system/catalog_report_emit.py" --host Mini \
      --action queue_done --slug "$slug" --note "upload=$DO_UPLOAD" \
      --no-refresh >/dev/null 2>&1 || true
  else
    echo "finished_at=$stamp rc=$rc" >"$run/.queue_failed"
    python3 "$OUT_ROOT/ops/template/WEEK/flash_manifest.py" --slug "$slug" \
      --fail-reason "queue_worker rc=$rc upload=$DO_UPLOAD" >/dev/null 2>&1 || true
    log "FAILED: $slug rc=$rc｜已標 catalog failed"
    # 通知閘門：只 emit→event_log（登記）；禁直呼 notify_upload／禁主動叫管家
    local fail_note="rc=$rc upload=$DO_UPLOAD"
    if [[ "$DO_UPLOAD" -eq 1 ]] && receipt_thumb_pending "$run"; then
      fail_note="${fail_note} thumb=pending｜片已public｜API封面失敗"
    fi
    python3 "$OUT_ROOT/ops/system/catalog_report_emit.py" --host Mini \
      --action queue_failed --slug "$slug" --note "$fail_note" || true
    return "$rc"
  fi
}

check_feasibility
[[ "$CHECK_ONLY" -eq 1 ]] && exit 0

JOBS=()
while IFS= read -r _slug; do
  [[ -n "$_slug" ]] && JOBS+=("$_slug")
done < <(list_pending)

if [[ ${#JOBS[@]} -eq 0 ]]; then
  if [[ "$QUEUE_KIND" == "publish" ]]; then
    log "無待發佈 job（未設 FLASH_UPLOAD_SLUG 或部件未齊）"
  else
    log "無待製片 job（未設 FLASH_PRODUCE_SLUG 或部件未齊）"
  fi
  exit 0
fi

if [[ "$ONCE" -eq 1 ]]; then
  process_one "${JOBS[0]}"
  exit 0
fi

for slug in "${JOBS[@]}"; do
  process_one "$slug" || log "繼續下一支（本支已標 .queue_failed）"
done
