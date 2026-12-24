#!/usr/bin/env python3
"""讀 WEEK_PUBLISH_SCHEDULE.conf → 重寫 MBP/MINI 出版 snippet。"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cron_conf_util import load_kv_conf

CONF_NAME = "WEEK_PUBLISH_SCHEDULE.conf"
JOBS_CONF = "HOST_JOBS.conf"
DEFAULT_MIN = 10


def load_publish_conf(root: Path, *, conf_path: Path | None = None) -> dict[str, str]:
    path = conf_path if conf_path is not None else root / "ops" / "cron" / CONF_NAME
    if path.name == JOBS_CONF:
        import sys

        sys.path.insert(0, str(root / "ops" / "system"))
        from host_jobs_conf import job_section  # noqa: WPS433

        return job_section(path, "flash_publish")
    return load_kv_conf(path)


def load_daily_cap(root: Path, *, conf_path: Path | None = None) -> int:
    kv = load_publish_conf(root, conf_path=conf_path)
    raw = kv.get("daily_cap") or "2"
    try:
        cap = int(raw)
    except ValueError as e:
        raise ValueError(f"daily_cap 須整數（得 {raw!r}）") from e
    if cap < 0 or cap > 24:
        raise ValueError(f"daily_cap 須 0–24（得 {cap}）")
    return cap


def load_interval(root: Path, *, conf_path: Path | None = None) -> int:
    path = conf_path if conf_path is not None else root / "ops" / "cron" / CONF_NAME
    kv: dict[str, str]
    if path.name == JOBS_CONF:
        import sys

        sys.path.insert(0, str(root / "ops" / "system"))
        from host_jobs_conf import job_section  # noqa: WPS433

        kv = job_section(path, "flash_publish")
    else:
        kv = load_publish_conf(root, conf_path=conf_path)
    raw = kv.get("interval_minutes") or str(DEFAULT_MIN)
    try:
        m = int(raw)
    except ValueError as e:
        raise ValueError(f"interval_minutes 須整數（得 {raw!r}）") from e
    if not (1 <= m <= 59):
        raise ValueError(f"interval_minutes 須 1–59（得 {m}）")
    return m


def apply_host_snippet(
    root: Path, host_id: str, *, profile: str, minutes: int, reason: str
) -> None:
    """各機 ops/host/<host_id>/snippets/*_publish.crontab"""
    import sys

    sys.path.insert(0, str(root / "ops" / "system"))
    from host_cron_store import ensure_host_cron_tree, publish_snippet_path  # noqa: WPS433

    ensure_host_cron_tree(host_id, out_root=root)
    prof = (profile or "mbp").lower()
    snip = publish_snippet_path(host_id, profile=prof, out_root=root)
    cron_expr = f"*/{minutes} * * * *"
    snip.parent.mkdir(parents=True, exist_ok=True)
    if prof == "mini":
        line = (
            f"{cron_expr} /bin/bash -lc '__OUT_LINK__/ops/launchd/worldlens_queue_once.sh "
            f'>>"$OUT_ROOT/cronlogs/worldlens_queue.log" 2>&1\''
        )
        head = f"# Worldlens Mini 出庫｜host={host_id[:8]}…｜每 {minutes} 分\n"
        body = head + line + "\n"
    else:
        line = (
            f'{cron_expr} /bin/bash "__OUT__/ops/cron/mbp_queue_once.sh" '
            f'>>"$OUT_ROOT/cronlogs/worldlens_mbp_queue.log" 2>&1'
        )
        head = f"# Worldlens 本機出庫｜host={host_id[:8]}…｜每 {minutes} 分\n"
        body = head + line + "\n"
    snip.write_text(body, encoding="utf-8")


def apply_snippets(root: Path, minutes: int, reason: str) -> None:
    cron_expr = f"*/{minutes} * * * *"
    mbp = root / "ops" / "cron" / "MBP_QUEUE_CRONTAB.snippet"
    mini = root / "ops" / "cron" / "MINI_CRONTAB.snippet"
    head_mbp = f"""# Worldlens 本機（MBP）出庫 cron｜快訊出版｜每 {minutes} 分
# 正本間隔：ops/cron/{CONF_NAME}｜{cron_expr}
# 對齊 Mini：ops/cron/MINI_CRONTAB.snippet
# 正本入口：ops/cron/mbp_queue_once.sh → queue_worker --upload
# 分軌出版 cron 已廢｜併入 cron_flash_full_auto_on.sh
#
"""
    head_mini = f"""# Worldlens Mini 出庫 cron｜每 {minutes} 分
# 正本間隔：ops/cron/{CONF_NAME}｜{cron_expr}｜__OUT_LINK__ 安裝時替換
# 正本入口：ops/launchd/worldlens_queue_once.sh
# 殘留 queue cron 請用關 cron 快訊全自動一次 清卸
#
"""
    line_mbp = (
        f'{cron_expr} /bin/bash "__OUT__/ops/cron/mbp_queue_once.sh" '
        f'>>"$OUT_ROOT/cronlogs/worldlens_mbp_queue.log" 2>&1'
    )
    line_mini = (
        f"{cron_expr} /bin/bash -lc '__OUT_LINK__/ops/launchd/worldlens_queue_once.sh "
        f'>>"$OUT_ROOT/cronlogs/worldlens_queue.log" 2>&1\''
    )
    mbp.write_text(head_mbp + line_mbp + "\n", encoding="utf-8")
    mini.write_text(head_mini + line_mini + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=f"快訊出版 cron（{CONF_NAME}）")
    ap.add_argument("--out-root", type=Path, default=None)
    ap.add_argument("--host-id", default="")
    ap.add_argument("--profile", default="", choices=("mbp", "mini", ""))
    ap.add_argument("--apply-snippets", action="store_true")
    ap.add_argument("--print", action="store_true")
    ap.add_argument("--reason", default="")
    args = ap.parse_args()
    root = args.out_root or Path(__file__).resolve().parent.parent.parent
    host_id = (args.host_id or "").strip()
    prof = (args.profile or "").strip().lower()
    conf_path: Path | None = None
    if host_id:
        sys.path.insert(0, str(root / "ops" / "system"))
        from host_cron_store import ensure_host_cron_tree, publish_conf_path  # noqa: WPS433

        ensure_host_cron_tree(host_id, out_root=root)
        conf_path = publish_conf_path(host_id, out_root=root)
    try:
        minutes = load_interval(root, conf_path=conf_path)
    except ValueError as e:
        print(f"ERR: {e}", file=sys.stderr)
        return 2
    if args.apply_snippets:
        reason = args.reason or f"間隔 {minutes} 分"
        if host_id and prof:
            apply_host_snippet(root, host_id, profile=prof, minutes=minutes, reason=reason)
        else:
            apply_snippets(root, minutes, reason)
    if conf_path:
        from host_cron_store import rel_path_under_out  # noqa: WPS433

        conf_note = rel_path_under_out(conf_path, root)
    else:
        conf_note = f"ops/cron/{CONF_NAME}"
    try:
        daily_cap = load_daily_cap(root, conf_path=conf_path)
    except ValueError as e:
        print(f"ERR: {e}", file=sys.stderr)
        return 2
    if args.print or not args.apply_snippets:
        print(f"conf={conf_note}")
        print(f"daily_cap={daily_cap}")
        print(f"publish_range=0..{daily_cap}")
        print(f"interval_minutes={minutes}")
        print(f"cron=*/{minutes} * * * * (Cron發佈 tick 已廢；cap 供人工 M02)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())