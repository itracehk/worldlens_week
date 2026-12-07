#!/usr/bin/env python3
"""頻道 secrets：ops/secrets/channels/<channel_key>/（上載 target／upload_config 決定；非 host）。

硬：未帶 channel_key 時只讀 CHANNEL_CATALOG.upload_config 首 target；**禁** hostname 選頻道。

CLI：
  python3 ops/system/secrets_env.py --print-dir [--channel KEY]
  python3 ops/system/secrets_env.py --print-env   # 已廢；改用 --print-dir
  python3 ops/system/secrets_env.py --print-file NAME [--channel KEY]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from _paths import OPS  # noqa: E402
from host_env import normalize_slot  # noqa: E402

_CLI_CHANNEL: str | None = None


def secrets_base(ops: Path | None = None) -> Path:
    return (ops or OPS) / "secrets"


def secrets_root(
    ops: Path | None = None,
    *,
    channel_key: str | None = None,
    slot: str | None = None,
) -> Path:
    from channel_registry import (  # noqa: WPS433
        channel_for_slot,
        default_channel_key_for_secrets,
        secrets_dir_for_channel,
    )

    ck = (channel_key or _CLI_CHANNEL or "").strip()
    if ck:
        return secrets_dir_for_channel(ck, ops)
    if slot:
        s = normalize_slot(slot)
        if s:
            ch = channel_for_slot(s)
            if ch:
                return secrets_dir_for_channel(str(ch["id"]), ops)
    return secrets_dir_for_channel(default_channel_key_for_secrets(), ops)


def resolve_secret_file(
    name: str,
    ops: Path | None = None,
    *,
    channel_key: str | None = None,
    slot: str | None = None,
) -> Path:
    """channels/<channel_key>/{name}；slot 僅 A|B 鍵別名。"""
    root = secrets_root(ops, channel_key=channel_key, slot=slot)
    return root / name


def ensure_secrets_root(ops: Path | None = None, *, channel_key: str | None = None) -> Path:
    root = secrets_root(ops, channel_key=channel_key)
    root.mkdir(parents=True, exist_ok=True)
    return root


def secrets_display_rel(ops: Path | None = None, *, channel_key: str | None = None) -> str:
    root = secrets_root(ops, channel_key=channel_key)
    try:
        return str(root.relative_to((ops or OPS).parent))
    except ValueError:
        return str(root)


def _cli() -> int:
    global _CLI_CHANNEL
    ap = argparse.ArgumentParser(description="Resolve ops/secrets/channels/<key>/")
    ap.add_argument(
        "--channel",
        metavar="KEY",
        default="",
        help="channel_key（建議上載／對帳必帶）",
    )
    ap.add_argument("--print-dir", action="store_true", help="stdout: active secrets directory")
    ap.add_argument(
        "--print-env",
        action="store_true",
        help="已廢：請 --print-dir；勿用 hostname 槽",
    )
    ap.add_argument("--print-file", metavar="NAME", help="stdout: path to one secret file")
    args = ap.parse_args()
    if args.channel.strip():
        _CLI_CHANNEL = args.channel.strip()
    if args.print_env:
        print(
            "ERR: --print-env 已廢（禁 hostname 選槽）→ 用 --print-dir [--channel KEY]",
            file=sys.stderr,
        )
        return 2
    if args.print_dir:
        print(secrets_root(OPS))
        return 0
    if args.print_file:
        print(resolve_secret_file(args.print_file, OPS, channel_key=_CLI_CHANNEL or None))
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())