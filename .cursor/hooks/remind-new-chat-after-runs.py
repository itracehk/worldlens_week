#!/usr/bin/env python3
"""postToolUse Write: after writing under runs/, remind to open a new chat."""
import json, sys

try:
    data = json.load(sys.stdin)
except Exception:
    print("{}")
    sys.exit(0)

tool_input = data.get("tool_input") or {}
path = (
    tool_input.get("path")
    or tool_input.get("file_path")
    or tool_input.get("filePath")
    or ""
)
blob = path if path else json.dumps(tool_input, ensure_ascii=False)
norm = blob.replace("\\", "/")

if "/runs/" in norm or norm.rstrip("/").endswith("/runs"):
    print(json.dumps({
        "additional_context": (
            "TOKEN_AND_ACCESS 硬提醒：本輪已寫入 runs/（廣掃／分析落盤）。"
            "請在回覆結尾用一兩句告訴用戶：本主題結束，請開新 chat 續做；"
            "勿在同一 chat 再開下一輪廣掃或重讀大檔。"
        )
    }, ensure_ascii=False))
else:
    print("{}")
