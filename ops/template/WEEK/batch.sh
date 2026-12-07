#!/bin/bash
# 【旁路｜非必須】掃目錄一次印多行 openart CLI，方便批次複製。
# 主路：人直接對單一檔跑
#   OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_storyboard_openart.py --doc <某.md>
#
# 用法：
#   OUT_ROOT="$(pwd -L)" /bin/bash ops/template/WEEK/batch.sh goods/week/<slug>
#   … --exec          # 可選：逐檔真的跑 openart（仍一次一檔）
#   … --dir <path>    # 可選：直接指 batches 目錄
set -euo pipefail

OUT_ROOT="${OUT_ROOT:-$(pwd -L)}"
EXEC=0
DIR=""
RUN=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --exec) EXEC=1; shift ;;
    --dir)
      DIR="${2:-}"
      shift 2
      ;;
    -h|--help)
      sed -n '2,12p' "$0"
      exit 0
      ;;
    *)
      if [[ -z "$RUN" ]]; then
        RUN="$1"
        shift
      else
        echo "未知參數：$1" >&2
        exit 2
      fi
      ;;
  esac
done

if [[ -z "$DIR" ]]; then
  if [[ -z "$RUN" ]]; then
    echo "NEED goods/week/<slug> 或 --dir <batches目錄>" >&2
    exit 2
  fi
  case "$RUN" in
    /*) RUN_ABS="$RUN" ;;
    *) RUN_ABS="$OUT_ROOT/$RUN" ;;
  esac
  DIR="$RUN_ABS/deliver/storyboard_openart_batches"
fi

case "$DIR" in
  /*) DIR_ABS="$DIR" ;;
  *) DIR_ABS="$OUT_ROOT/$DIR" ;;
esac

if [[ ! -d "$DIR_ABS" ]]; then
  echo "MISS 目錄：$DIR_ABS（自行放入 .md，或可選跑旁路 flash_storyboard_split）" >&2
  exit 2
fi

shopt -s nullglob
files=("$DIR_ABS"/*.md)
if [[ ${#files[@]} -eq 0 ]]; then
  echo "MISS 目錄內無 .md：$DIR_ABS（手贴描述檔即可；split 非必須）" >&2
  exit 2
fi

n=0
for f in "${files[@]}"; do
  [[ -f "$f" ]] || continue
  base="$(basename "$f")"
  [[ "$base" == .* ]] && continue
  # 相對 OUT
  rel="${f#"$OUT_ROOT"/}"
  if [[ "$rel" == "$f" ]]; then
    rel="$f"
  fi
  cli="OUT_ROOT=\"\$(pwd -L)\" python3 ops/template/WEEK/flash_storyboard_openart.py --doc ${rel}"
  echo "$cli"
  n=$((n + 1))
  if [[ "$EXEC" -eq 1 ]]; then
    OUT_ROOT="$OUT_ROOT" python3 "$OUT_ROOT/ops/template/WEEK/flash_storyboard_openart.py" --doc "$rel"
  fi
done

echo "# 共 ${n} 行｜目錄：$DIR_ABS" >&2
exit 0
