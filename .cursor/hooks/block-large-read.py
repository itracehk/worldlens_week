#!/usr/bin/env python3
"""beforeReadFile: deny >1MB and entire local Mail store paths (本 OUT)."""
import json, os, sys

LIMIT = 1 * 1024 * 1024  # 1 MiB — rules/TOKEN_AND_ACCESS.md

try:
    data = json.load(sys.stdin)
except Exception:
    print("{}")
    sys.exit(0)

path = data.get("file_path") or data.get("path") or ""
size = None
try:
    if path and os.path.isfile(path):
        size = os.path.getsize(path)
except OSError:
    size = None

name = os.path.basename(path).lower()
banned_names = ("export.xml", "export.zip")
norm = path.replace("\\", "/")
mail_markers = (
    "/Library/Mail",
    "com.apple.mail",
    "group.com.apple.mail",
    ".emlx",
    ".mbox",
    "Envelope Index",
)
is_mail = any(m.lower() in norm.lower() for m in mail_markers)

if is_mail or (size is not None and size > LIMIT) or name in banned_names:
    mb = f"{size / (1024 * 1024):.1f}" if size else "?"
    why = "entire Mail store (hard gate)" if is_mail else f"large file ({mb}MB)"
    msg = (
        f"TOKEN_AND_ACCESS: blocked read of {why}: {path}. "
        "整庫 Mail 一律擋. Stay in accessible/; "
        "use ops that write small runs/ SUMMARY only."
    )
    label = "已擋整庫 Mail" if is_mail else f"已擋大檔（>1MB）：{os.path.basename(path) or path}"
    print(json.dumps({
        "permission": "deny",
        "user_message": label,
        "agent_message": msg,
    }))
else:
    print(json.dumps({"permission": "allow"}))
