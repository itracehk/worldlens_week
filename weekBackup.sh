#!/usr/bin/env bash
# 壓縮整個 OUT 到旅行碟；檔名含動態時間戳（Asia/Taipei，到分）。
# 用法：./weekBackup.sh（OUT 根；與 weekMaker.sh 同層）
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd -L)"
OUT_NAME="$(basename "$ROOT")"

BACKUP_ROOT="${BACKUP_ROOT:-/Volumes/travel/TRANSFER_FOLDER/_BACKUP_DAYLY}"
LABEL="${LABEL:-weekMaker}"
TZ_NAME="${TZ_NAME:-Asia/Taipei}"

for arg in "$@"; do
  case "$arg" in
    -h|--help)
      echo "用法: $0"
      echo "環境變數: BACKUP_ROOT LABEL TZ_NAME"
      exit 0
      ;;
    *)
      echo "未知參數: $arg" >&2
      exit 1
      ;;
  esac
done

TS="$(TZ="$TZ_NAME" date +%Y%m%d%H%M)"
ZIP_PATH="${BACKUP_ROOT}/${OUT_NAME}-BACKUP-${LABEL}-${TS}.zip"

[[ -d "$ROOT" ]] || { echo "FAIL: OUT 目錄不存在: $ROOT" >&2; exit 1; }
[[ -d "$BACKUP_ROOT" ]] || {
  echo "FAIL: 備份目錄不存在（旅行碟未掛？）: $BACKUP_ROOT" >&2
  exit 1
}

PARENT="$(cd "$ROOT/.." && pwd -L)"
echo "ZIP → $ZIP_PATH"
cd "$PARENT"
zip -ry "$ZIP_PATH" "$OUT_NAME"
echo "OK: $ZIP_PATH"