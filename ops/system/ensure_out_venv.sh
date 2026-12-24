#!/usr/bin/env bash
# 本 OUT 的 Python 依賴（正本 requirements.txt）→ .venv｜Mini uv／MBP 皆可。
set -euo pipefail
OUT_ROOT="${OUT_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/../.." && pwd -L)}"
REQ="${OUT_ROOT}/requirements.txt"
VENV_PY="${OUT_ROOT}/.venv/bin/python3"
if [ ! -f "$REQ" ]; then
  echo "FAIL: 缺 ${REQ}" >&2
  exit 1
fi
cd "$OUT_ROOT"
if [ -x "$VENV_PY" ] && "$VENV_PY" -c "from PIL import Image" 2>/dev/null; then
  echo "OK .venv 已有 Pillow｜${VENV_PY}"
  exit 0
fi
if command -v uv >/dev/null 2>&1; then
  uv venv .venv
  uv pip install -r requirements.txt --python .venv/bin/python3
else
  python3 -m venv .venv
  .venv/bin/python3 -m pip install -U pip
  .venv/bin/python3 -m pip install -r requirements.txt
fi
"$VENV_PY" -c "from PIL import Image; print('OK', __import__('PIL').__version__)"