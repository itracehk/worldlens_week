#!/usr/bin/env bash
# 發佈版同步：本 OUT → deploy OUT（他機 week Maker／產線）
# 口令代號：O26｜同步DEPLOY（OPS_CATALOG.commands）
# 硬口徑：不攜帶 goods/ 舊產品、不攜帶產品／事件 DB（空殼可跑；WORLDLENS_DB_STRICT=0）。
# O26 前置任務：開發中間目錄收入 _PRIVATE-ARCHIVE-OUTSIDE（實體外置＋OUT 內 symlink）。
# 另不含：chatlogs／thinkings／backup／exports／migration；secrets 僅頻道（國際視野-大亨）。
# Maker 埠：deploy／Mini＝923x（reports-http 9238｜o25-exec 9237），與 MBP 主庫 9038／9037 錯開。
#
# 用法（在 OUT 根）:
#   OUT_ROOT="$(pwd -L)" /bin/bash ops/system/week_deploy_sync.sh "$DEST"
#   OUT_ROOT="$(pwd -L)" /bin/bash ops/system/week_deploy_sync.sh "$DEST" --dry-run
#   OUT_ROOT="$(pwd -L)" /bin/bash ops/system/week_deploy_sync.sh "$DEST" --zip
#   OUT_ROOT="$(pwd -L)" /bin/bash ops/system/week_deploy_sync.sh "$DEST.zip"   # 只產 zip（暫存目錄建完即打）
# 預設 DEST（本機發佈目錄）: ../worldlens_week_DEPLOY
set -euo pipefail

# 開發期中間／私密目錄 → _PRIVATE-ARCHIVE-OUTSIDE（O26 任務之一；DEPLOY 不帶）
_PRIVATE_ARCHIVE_NAMES=(
  docs
  notes
  chatlogs
  thinkings
  cronlogs
  migration_pack
  flash_system_migration
  backup
  trash
  exports
  resources
  temp
)

DRY=0
WANT_ZIP=0
ZIP_ONLY=0
DEST=""
ZIP_OUT=""
STAGE_TMP=""

usage() {
  sed -n '2,12p' "$0"
  exit 0
}

cleanup_stage() {
  if [[ -n "${STAGE_TMP:-}" && -d "${STAGE_TMP:-}" ]]; then
    rm -rf "$STAGE_TMP"
  fi
}
trap cleanup_stage EXIT

for arg in "$@"; do
  case "$arg" in
    -h|--help) usage ;;
    --dry-run) DRY=1 ;;
    --zip) WANT_ZIP=1 ;;
    --no-media|--with-media)
      echo "note: goods/ 永不攜帶；忽略 $arg" >&2
      ;;
    -*)
      echo "unknown arg: $arg" >&2
      exit 2
      ;;
    *)
      if [[ -z "$DEST" ]]; then
        DEST="$arg"
      else
        echo "extra path: $arg" >&2
        exit 2
      fi
      ;;
  esac
done

OUT_ROOT="${OUT_ROOT:-}"
if [[ -z "$OUT_ROOT" ]]; then
  OUT_ROOT="$(cd "$(dirname "$0")/../.." && pwd -L)"
fi
OUT_ROOT="$(cd "$OUT_ROOT" && pwd -L)"

if [[ -z "$DEST" ]]; then
  echo "usage: $0 <DEST_DIR|DEST.zip> [--zip] [--dry-run]" >&2
  exit 2
fi

# DEST 以 .zip 結尾＝只產包（方便 copy）；否則＝目錄同步，可加 --zip 再打一份
case "$DEST" in
  *.zip|*.ZIP)
    WANT_ZIP=1
    ZIP_ONLY=1
    ZIP_OUT="$DEST"
    STAGE_TMP="$(mktemp -d "${TMPDIR:-/tmp}/week_deploy_XXXXXX")"
    DEST="$STAGE_TMP/worldlens_week_DEPLOY"
    ;;
esac

mkdir -p "$DEST"
DEST_ABS="$(cd "$DEST" && pwd -L)"
if [[ "$DEST_ABS" == "$OUT_ROOT" ]]; then
  echo "DEST must differ from OUT_ROOT" >&2
  exit 2
fi

if [[ "$WANT_ZIP" -eq 1 && -z "$ZIP_OUT" ]]; then
  STAMP_FILE="$(date +%Y%m%d_%H%M%S)"
  ZIP_OUT="$(dirname "$DEST_ABS")/$(basename "$DEST_ABS")_${STAMP_FILE}.zip"
fi

if [[ -n "$ZIP_OUT" ]]; then
  ZIP_PARENT="$(dirname "$ZIP_OUT")"
  mkdir -p "$ZIP_PARENT"
  ZIP_OUT="$(cd "$ZIP_PARENT" && pwd -L)/$(basename "$ZIP_OUT")"
fi

# O26 前置：開發中間目錄收入私有封存（相對 symlink；禁寫死外層絕對 path）
ensure_private_archive() {
  local arch="$OUT_ROOT/_PRIVATE-ARCHIVE-OUTSIDE"
  if [[ ! -e "$arch" ]]; then
    echo "FAIL: missing OUT/_PRIVATE-ARCHIVE-OUTSIDE（先建外置封存 symlink）" >&2
    exit 2
  fi
  if [[ "$DRY" -eq 0 ]]; then
    mkdir -p "$arch"
  fi
  local name src dest
  for name in "${_PRIVATE_ARCHIVE_NAMES[@]}"; do
    src="$OUT_ROOT/$name"
    dest="$arch/$name"
    if [[ -L "$src" ]]; then
      echo "private_ok $name=symlink"
      continue
    fi
    if [[ ! -e "$src" ]]; then
      if [[ -d "$dest" || -L "$dest" ]]; then
        if [[ "$DRY" -eq 1 ]]; then
          echo "dry: would link $name -> _PRIVATE-ARCHIVE-OUTSIDE/$name"
        else
          ln -sfn "_PRIVATE-ARCHIVE-OUTSIDE/$name" "$src"
          echo "private_link $name"
        fi
      else
        echo "private_skip $name=absent"
      fi
      continue
    fi
    if [[ -d "$src" ]]; then
      if [[ "$DRY" -eq 1 ]]; then
        echo "dry: would move $name -> _PRIVATE-ARCHIVE-OUTSIDE/$name"
        continue
      fi
      mkdir -p "$dest"
      rsync -a --exclude '.DS_Store' "$src/" "$dest/"
      rm -rf "$src"
      ln -sfn "_PRIVATE-ARCHIVE-OUTSIDE/$name" "$src"
      echo "private_moved $name"
    else
      echo "private_skip $name=not_dir" >&2
    fi
  done
}

ensure_private_archive

RSYNC_BASE=(
  -a
  --delete
  --exclude '.DS_Store'
  --exclude '.git/'
  --exclude '__pycache__/'
  --exclude '*.pyc'
  --exclude '.Python'
  --exclude '_PRIVATE-ARCHIVE-OUTSIDE'
  --exclude '_PRIVATE-ARCHIVE-OUTSIDE/'
  --exclude 'chatlogs/'
  --exclude 'chatlogs'
  --exclude 'thinkings/'
  --exclude 'thinkings'
  --exclude 'backup/'
  --exclude 'backup'
  --exclude 'exports/'
  --exclude 'flash_system_migration/'
  --exclude 'flash_system_migration'
  --exclude 'migration_pack/'
  --exclude 'migration_pack'
  --exclude 'trash/'
  --exclude 'trash'
  --exclude 'cronlogs/'
  --exclude 'cronlogs'
  --exclude 'notes/'
  --exclude 'notes'
  --exclude 'exports'
  --exclude 'resources/'
  --exclude 'resources'
  --exclude 'temp/'
  --exclude 'temp'
  --exclude 'accessible/'
  --exclude 'goods'
  --exclude 'docs'
  --exclude 'docs/'
  --exclude 'ops/secrets/小秘書007/'
  --exclude 'ops/secrets/channels/xiaomishu/'
  --exclude 'ops/archive/'
  # 產品／事件 DB（舊數據）— 同步後寫空殼
  --exclude 'ops/template/WEEK/WEEK_CATALOG.json'
  --exclude 'ops/template/WEEK/WEEK_UPLOAD_ID_INDEX.txt'
  --exclude 'ops/template/WEEK/reports/LIFECYCLE.data.json'
  --exclude 'runs/UPLOAD_CATALOG.json'
  --exclude 'runs/RD_CATALOG.json'
  --exclude 'runs/WEEK_CATALOG_TOMBSTONES.jsonl'
  --exclude 'runs/event_log/'
  --exclude 'runs/INTAKE_QUEUE.txt'
  --exclude 'runs/UPLOAD_LOG.md'
  --exclude 'runs/o25_exec_jobs/'
  --exclude 'runs/download_from_youtube_studio/'
  --exclude 'runs/resource_minister/'
  --exclude 'runs/_save/'
  --exclude 'runs/*.log'
  --exclude 'runs/*.nohup'
  --exclude 'runs/*.pid'
  --exclude 'runs/*.lock'
  --exclude 'runs/HOST_CATALOG (*'
  --exclude 'runs/LATEST_NEWS_BRIEF.txt'
  --exclude 'runs/PUBLIC_VIEWS_*.md'
  --exclude 'runs/PRODUCT_CATALOG_PANORAMA.md'
  --exclude 'runs/SESSION_QA_*.md'
)

if [[ "$DRY" -eq 1 ]]; then
  RSYNC_BASE+=(--dry-run --itemize-changes)
fi

echo "OUT_ROOT=$OUT_ROOT"
echo "DEST=$DEST_ABS"
echo "goods=NEVER db_product=EMPTY dry=$DRY zip=$WANT_ZIP zip_only=$ZIP_ONLY"
[[ -n "$ZIP_OUT" ]] && echo "ZIP_OUT=$ZIP_OUT"

# 1) 主樹（不含 goods／產品 DB）
rsync "${RSYNC_BASE[@]}" "$OUT_ROOT/" "$DEST_ABS/"

if [[ "$DRY" -eq 1 ]]; then
  echo "OK dry-run → $DEST_ABS"
  [[ -n "$ZIP_OUT" ]] && echo "OK dry-run would zip → $ZIP_OUT"
  exit 0
fi

# 2) goods：只留空殼（刪已同步進來的舊集）
rm -rf "$DEST_ABS/goods"
mkdir -p "$DEST_ABS/goods/week"
printf '%s\n' \
  '# deploy：禁攜帶主庫 goods／舊集。' \
  '# 本機新產 → 寫入 goods/week/<產品ID>/（系統不依賴舊數據）。' \
  >"$DEST_ABS/goods/README.md"

# 2b) 私密／中間目錄（主庫封存；rsync --exclude 不刪 DEST 舊檔 → 強制清）
rm -rf \
  "$DEST_ABS/_PRIVATE-ARCHIVE-OUTSIDE" \
  "$DEST_ABS/docs" \
  "$DEST_ABS/notes" \
  "$DEST_ABS/chatlogs" \
  "$DEST_ABS/thinkings" \
  "$DEST_ABS/cronlogs" \
  "$DEST_ABS/migration_pack" \
  "$DEST_ABS/flash_system_migration" \
  "$DEST_ABS/backup" \
  "$DEST_ABS/trash" \
  "$DEST_ABS/exports" \
  "$DEST_ABS/resources" \
  "$DEST_ABS/temp"

# 3) 產品／事件 DB 空殼（OPS／CHANNEL／HOST 屬系統配線，保留）
mkdir -p "$DEST_ABS/ops/template/WEEK/reports" "$DEST_ABS/runs/event_log"
python3 - <<PY
import json
from pathlib import Path
from datetime import datetime, timezone
dest = Path(r"""$DEST_ABS""")
now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
week = {
    "schema": "worldlens.flash_catalog/v1",
    "updated_at": now,
    "product_sheet": "docs/PRODUCT_SHEET.md",
    "human_panorama": "reports/PROJECT_RESOURCES.md",
    "produce_queue": [],
    "publish_queue": [],
    "queue": [],
    "items": {},
}
(week_path := dest / "ops/template/WEEK/WEEK_CATALOG.json").write_text(
    json.dumps(week, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
(dest / "ops/template/WEEK/WEEK_UPLOAD_ID_INDEX.txt").write_text("", encoding="utf-8")
# 刪快照；Maker 開頁會重建
(dest / "ops/template/WEEK/reports/LIFECYCLE.data.json").unlink(missing_ok=True)
upload = {"schema": "worldlens.upload_catalog/v1", "updated_at": now, "items": {}}
(dest / "runs/UPLOAD_CATALOG.json").write_text(
    json.dumps(upload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
rd = {"schema": "worldlens.rd_catalog/v1", "updated_at": now, "items": {}}
(dest / "runs/RD_CATALOG.json").write_text(
    json.dumps(rd, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
(dest / "runs/WEEK_CATALOG_TOMBSTONES.jsonl").write_text("", encoding="utf-8")
(dest / "runs/INTAKE_QUEUE.txt").write_text("", encoding="utf-8")
(dest / "runs/UPLOAD_LOG.md").write_text("# UPLOAD_LOG｜deploy 空殼\n", encoding="utf-8")
print("empty_dbs_ok")
cfg_p = dest / "ops/template/WEEK/weekMaker.config.json"
cfg = {}
if cfg_p.is_file():
    try:
        cfg = json.loads(cfg_p.read_text(encoding="utf-8"))
        if not isinstance(cfg, dict):
            cfg = {}
    except (OSError, json.JSONDecodeError):
        cfg = {}
cfg["schema"] = cfg.get("schema") or "worldlens.week_maker.config/v1"
cfg["reports_http_port"] = 9238
cfg["o25_port"] = 9237
cfg["comment"] = "deploy｜923x（reports 9238｜o25 9237）；MBP 主庫＝9038／9037"
cfg_p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("maker_ports=9238,9237")
PY

# 清殘留 runtime／舊事件（若先前 deploy 曾帶入）
rm -rf \
  "$DEST_ABS/runs/event_log" \
  "$DEST_ABS/runs/o25_exec_jobs" \
  "$DEST_ABS/runs/download_from_youtube_studio" \
  "$DEST_ABS/runs/resource_minister" \
  "$DEST_ABS/runs/_save"
mkdir -p "$DEST_ABS/runs/event_log"
rm -f "$DEST_ABS/runs/"*.pid "$DEST_ABS/runs/"*.lock "$DEST_ABS/runs/"*.log "$DEST_ABS/runs/"*.nohup 2>/dev/null || true

# 4) 頻道 symlink（deploy 內相對）
mkdir -p "$DEST_ABS/ops/secrets/channels"
if [[ -d "$DEST_ABS/ops/secrets/國際視野-大亨" ]]; then
  ln -sfn ../國際視野-大亨 "$DEST_ABS/ops/secrets/channels/dahang_kuaixun"
fi
if [[ -L "$DEST_ABS/goods" ]]; then
  echo "ERROR: DEST/goods still symlink" >&2
  exit 1
fi

# 5) 發佈說明＋瘦身 HANDOFF
STAMP="$(date +%Y-%m-%d\ %H:%M)"
cat >"$DEST_ABS/DEPLOY.md" <<EOF
# week 發佈版（deploy）

同步時間：${STAMP}  
來源：主庫 \`ops/system/week_deploy_sync.sh\`  
用途：他機 **Open Folder** 本目錄 → \`./weekMaker.sh\`

## 開機

1. \`pip3 install --user -r requirements.txt\`（需 \`python3\`、\`ffmpeg\`、Opera／Safari）
2. 確認 \`ops/secrets/國際視野-大亨/\` 有 OAuth（\`channels/dahang_kuaixun\` → 相對 symlink）
3. \`./weekMaker.sh\`（埠 **923x**：頁 9238／o25 9237；與 MBP 主庫 9038／9037 錯開）
   區網：\`./weekMaker.sh --lan\`｜停：\`./weekMaker.sh --stop\`

## 硬排除（不攜帶舊數據）

- **O26 前置**：主庫開發中間／私密目錄收入 \`_PRIVATE-ARCHIVE-OUTSIDE\`（docs／notes／chatlogs／thinkings／cronlogs／migration_*／backup／trash／exports／resources／temp）
- **\`goods/\`**：僅空殼 \`goods/week/\`；新集在本機產出
- **產品／事件 DB**：\`WEEK_CATALOG\`／\`LIFECYCLE.data\`／\`UPLOAD_*\`／\`event_log\` 等＝空殼（\`WORLDLENS_DB_STRICT=0\`）
- 另無：上列封存目錄／\`exports/\`／小秘書 secrets／\`_PRIVATE-ARCHIVE-OUTSIDE\`

## 保留（系統配線，非舊集）

- \`runs/OPS_CATALOG.json\`（口令菜單）
- \`runs/CHANNEL_CATALOG.json\`／\`HOST_CATALOG.json\`
- \`ops/assets/\`、產線程式、\`.cursor/rules\`

## 再同步（主庫改程式後）

\`\`\`bash
OUT_ROOT="\$(pwd -L)" /bin/bash ops/system/week_deploy_sync.sh "\$DEST"
# 目錄＋zip：加 --zip｜只要 zip：目標寫成 *.zip
OUT_ROOT="\$(pwd -L)" /bin/bash ops/system/week_deploy_sync.sh "\$DEST.zip"
\`\`\`

\`\$DEST\`＝本發佈目錄；勿寫進規則正本。解壓 zip 後 Open Folder＝解壓根。
EOF

cat >"$DEST_ABS/runs/HANDOFF.md" <<EOF
# 交接｜deploy 發佈版

> **主菜單：** \`./weekMaker.sh\`  
> **說明：** \`DEPLOY.md\`｜**無**主庫 goods／產品 DB。

## 下一 chat｜複製開場

\`\`\`
Open Folder＝本 deploy 根｜讀 DEPLOY.md｜./weekMaker.sh
\`\`\`

## 產線現況

- goods：空殼 \`goods/week/\`（禁舊集）
- DB：產品／事件庫空殼；OPS／CHANNEL／HOST 保留
- 頻道：\`dahang_kuaixun\` → \`ops/secrets/國際視野-大亨\`
- 同步工人（主庫）：\`ops/system/week_deploy_sync.sh\`（可 \`--zip\`／\`*.zip\`）
- Maker 埠：9238（reports-http）／9237（o25-exec）
- 同步戳：${STAMP}
EOF

chmod +x "$DEST_ABS/weekMaker.sh" 2>/dev/null || true
chmod +x "$DEST_ABS/ops/system/week_deploy_sync.sh" 2>/dev/null || true

pack_zip() {
  local src_dir="$1"
  local zip_path="$2"
  local parent base
  parent="$(dirname "$src_dir")"
  base="$(basename "$src_dir")"
  rm -f "$zip_path"
  # -y＝保留 symlink（頻道 secrets 相對鏈）
  (cd "$parent" && zip -qry "$zip_path" "$base")
}

if [[ "$WANT_ZIP" -eq 1 ]]; then
  pack_zip "$DEST_ABS" "$ZIP_OUT"
  echo "OK zip → $ZIP_OUT"
  ls -lh "$ZIP_OUT" | awk '{print "zip_size="$5}'
fi

if [[ "$ZIP_ONLY" -eq 1 ]]; then
  echo "OK deploy zip-only → $ZIP_OUT"
else
  echo "OK deploy → $DEST_ABS"
  du -sh "$DEST_ABS" 2>/dev/null || true
  find "$DEST_ABS/goods/week" -mindepth 1 -maxdepth 1 2>/dev/null | wc -l | awk '{print "goods_week_children="$1}'
fi
