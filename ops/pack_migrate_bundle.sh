#!/usr/bin/env bash
# 遷移／完整復現包：不含 secrets、巢狀 exports 產物；預設不含影音。
# 用法（在 OUT 根）:
#   bash ops/pack_migrate_bundle.sh
#   bash ops/pack_migrate_bundle.sh --with-media   # 含 mp4/mp3/wav/m4a/mov/webm
# 產出: exports/worldlens_full_repro_YYYYMMDD_HHMM.tar.gz ＋ 同名目錄說明覆寫進包內根。
set -euo pipefail

WITH_MEDIA=0
for arg in "$@"; do
  case "$arg" in
    --with-media) WITH_MEDIA=1 ;;
    -h|--help)
      sed -n '2,6p' "$0"
      exit 0
      ;;
    *)
      echo "unknown arg: $arg (use --with-media)" >&2
      exit 2
      ;;
  esac
done

OUT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
STAMP="$(date +%Y%m%d_%H%M)"
NAME="worldlens_full_repro_${STAMP}"
EXPORTS="${OUT_ROOT}/exports"
STAGE="${EXPORTS}/.${NAME}.stage"
DEST_TGZ="${EXPORTS}/${NAME}.tar.gz"

mkdir -p "$EXPORTS"
rm -rf "$STAGE"
mkdir -p "$STAGE/$NAME"

RSYNC_EXCLUDES=(
  --exclude '.DS_Store'
  --exclude '.git/'
  --exclude 'exports/'
  --exclude 'ops/secrets/'
  --exclude '__pycache__/'
  --exclude '*.pyc'
  --exclude '.Python'
  --exclude 'ops/pack_migrate_bundle.sh~'
)
if [[ "$WITH_MEDIA" -eq 0 ]]; then
  RSYNC_EXCLUDES+=(
    --exclude '*.mp4'
    --exclude '*.mp3'
    --exclude '*.wav'
    --exclude '*.m4a'
    --exclude '*.mov'
    --exclude '*.webm'
  )
fi

# 同步白名單樹；刻意排除憑證／本目錄產物／快取（影音見 --with-media）
rsync -a \
  "${RSYNC_EXCLUDES[@]}" \
  "$OUT_ROOT/" "$STAGE/$NAME/"

# 包內保留空 secrets 目錄提示（不帶檔）
mkdir -p "$STAGE/$NAME/ops/secrets"
printf '%s\n' \
  '# 本包刻意不含憑證。' \
  '# 放入 client_secret.json 等後依 ops/YOUTUBE_AUTH.md 授權。' \
  '# 勿把 secrets 提交／貼 chat。' \
  >"$STAGE/$NAME/ops/secrets/README_PUT_SECRETS_HERE.txt"

# 刷新短卡時間戳（包內）
if [[ -f "$STAGE/$NAME/MIGRATE_README.txt" ]]; then
  sed -i.bak "1s/.*/完整復現包遷移說明｜${STAMP:0:4}-${STAMP:4:2}-${STAMP:6:2}/" \
    "$STAGE/$NAME/MIGRATE_README.txt" 2>/dev/null \
    || true
  rm -f "$STAGE/$NAME/MIGRATE_README.txt.bak"
fi

mkdir -p "$STAGE/$NAME/exports"
printf '%s\n' "本目錄為遷移產物落點；復現包本身不含巢狀舊 exports。" \
  >"$STAGE/$NAME/exports/README.txt"

(
  cd "$STAGE"
  tar -czf "$DEST_TGZ" "$NAME"
)

# 旁放解壓用目錄清單（小檔）
EXCLUDES_NOTE="ops/secrets/* exports/ __pycache__"
if [[ "$WITH_MEDIA" -eq 0 ]]; then
  EXCLUDES_NOTE="${EXCLUDES_NOTE} *.mp4 *.mp3 *.wav *.m4a *.mov *.webm"
else
  EXCLUDES_NOTE="${EXCLUDES_NOTE} (media included)"
fi
{
  echo "bundle=$NAME"
  echo "tgz=$DEST_TGZ"
  echo "stamp=$STAMP"
  echo "with_media=$WITH_MEDIA"
  echo "excludes=$EXCLUDES_NOTE"
  du -sh "$DEST_TGZ" | awk '{print "size="$1}'
  find "$STAGE/$NAME" -type f | wc -l | awk '{print "files="$1}'
} >"${EXPORTS}/${NAME}.manifest.txt"

rm -rf "$STAGE"

echo "OK $DEST_TGZ"
echo "manifest ${EXPORTS}/${NAME}.manifest.txt"
