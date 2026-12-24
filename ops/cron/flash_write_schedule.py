#!/usr/bin/env python3
"""讀 ops/cron/FLASH_WRITE_SCHEDULE.conf → 產出 crontab snippet 與 .on 用欄位。"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path


CONF_NAME = "FLASH_WRITE_SCHEDULE.conf"
DEFAULT_INTERVAL_H = 2
DEFAULT_CAP = 12
DEFAULT_SAME_PERSON = 2


@dataclass
class Schedule:
    window_start: str
    window_end: str
    interval_hours: int | None
    slots: list[str]
    extra_n: int
    daily_cap: int
    same_person_daily_cap: int

    @property
    def window_on_field(self) -> str:
        if self.interval_hours is None and not self.extra_n:
            return f"slots×{len(self.slots)}"
        ih = self.interval_hours or DEFAULT_INTERVAL_H
        base = f"{self.window_start}-{self.window_end}/{ih}h"
        if self.extra_n:
            return f"{base}+{self.extra_n}extra"
        return base

    @property
    def reason_label(self) -> str:
        if self.interval_hours is None and not self.extra_n:
            return f"slots×{len(self.slots)}"
        ih = self.interval_hours or DEFAULT_INTERVAL_H
        base = f"{self.window_start}-{self.window_end}／{ih}h"
        if self.extra_n:
            return f"{base}＋密{self.extra_n}槽"
        return base

    @property
    def slots_csv(self) -> str:
        return ",".join(self.slots)


_TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")


def _parse_time(s: str) -> tuple[int, int]:
    s = (s or "").strip()
    m = _TIME_RE.match(s)
    if not m:
        raise ValueError(f"時間格式須 H:MM 或 HH:MM（得 {s!r}）")
    hh, mm = int(m.group(1)), int(m.group(2))
    if not (0 <= hh <= 24 and 0 <= mm <= 59):
        raise ValueError(f"時間越界 {s!r}")
    if hh == 24 and mm != 0:
        raise ValueError("24:00 以外不可用 24 時")
    if hh == 24:
        hh, mm = 23, 59  # end marker → include through 23:xx
    return hh, mm


def _minutes_since_midnight(h: int, m: int) -> int:
    return h * 60 + m


def _load_conf(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def _expand_interval(start: str, end: str, step_h: int) -> list[str]:
    sh, sm = _parse_time(start)
    eh, em = _parse_time(end)
    t0 = _minutes_since_midnight(sh, sm)
    if end.strip() in ("24:00", "24:0", "24:00:00"):
        t1 = 24 * 60
    else:
        t1 = _minutes_since_midnight(eh, em)
    if t1 < t0:
        raise ValueError(f"window_end 須 ≥ window_start（{start}–{end}）")
    step = max(1, int(step_h)) * 60
    slots: list[str] = []
    t = t0
    while t < t1:
        h, m = divmod(t, 60)
        slots.append(f"{h:02d}:{m:02d}")
        t += step
    if not slots:
        raise ValueError("時窗無槽（檢查 window_* / interval_hours）")
    return slots


def _fmt_time(s: str) -> str:
    h, m = _parse_time(s)
    return f"{h:02d}:{m:02d}"


def _parse_slot_list(raw: str) -> list[str]:
    return [_fmt_time(p.strip()) for p in re.split(r"[,，]+", raw) if p.strip()]


def _merge_slot_lists(*groups: list[str]) -> list[str]:
    seen: set[tuple[int, int]] = set()
    out: list[tuple[int, int, str]] = []
    for group in groups:
        for slot in group:
            h, m = _parse_time(slot)
            key = (h, m)
            if key in seen:
                continue
            seen.add(key)
            out.append((h, m, f"{h:02d}:{m:02d}"))
    out.sort(key=lambda x: (x[0], x[1]))
    return [t[2] for t in out]


JOBS_CONF = "HOST_JOBS.conf"


def _kv_for_write(conf_path: Path | None, out_root: Path) -> dict[str, str]:
    if conf_path is not None and conf_path.name == JOBS_CONF:
        sys.path.insert(0, str(out_root / "ops" / "system"))
        from host_jobs_conf import job_flash_full_auto_section  # noqa: WPS433

        return job_flash_full_auto_section(conf_path)
    return _load_conf(conf_path) if conf_path else _load_conf(out_root / "ops" / "cron" / CONF_NAME)


def load_schedule(out_root: Path, *, conf_path: Path | None = None) -> Schedule:
    path = conf_path if conf_path is not None else out_root / "ops" / "cron" / CONF_NAME
    if path.name == JOBS_CONF:
        conf = _kv_for_write(path, out_root)
    else:
        conf = _load_conf(path)
    slots_raw = (conf.get("slots") or "").strip()
    extra_raw = (conf.get("extra_slots") or "").strip()
    ws = conf.get("window_start") or "0:00"
    we = conf.get("window_end") or "24:00"
    interval: int | None = None
    extra_only: list[str] = []
    if extra_raw:
        extra_only = _parse_slot_list(extra_raw)
        if not extra_only:
            raise ValueError("extra_slots= 已填但無有效時間")

    if slots_raw:
        slots = _parse_slot_list(slots_raw)
        if not slots:
            raise ValueError("slots= 已填但無有效時間")
        if extra_raw:
            raise ValueError("slots= 與 extra_slots= 不可同時用（全手動請只用 slots=）")
        window_start = _fmt_time(conf.get("window_start") or slots[0])
        window_end = we if (conf.get("window_end") or "").strip() else slots[-1]
        if conf.get("window_end"):
            window_end = we
        extra_n = 0
    else:
        ih = int(conf.get("interval_hours") or DEFAULT_INTERVAL_H)
        interval = ih
        base = _expand_interval(ws, we, ih)
        before = len(base)
        slots = _merge_slot_lists(base, extra_only)
        extra_n = len(slots) - before if extra_only else 0
        window_start = _fmt_time(ws)
        window_end = we

    daily_cap = int(conf.get("daily_cap") or len(slots) or DEFAULT_CAP)
    same = int(conf.get("same_person_daily_cap") or DEFAULT_SAME_PERSON)
    return Schedule(
        window_start=window_start,
        window_end=window_end,
        interval_hours=interval,
        slots=slots,
        extra_n=extra_n,
        daily_cap=daily_cap,
        same_person_daily_cap=same,
    )


def _cron_line(h: int, m: int, *, mini: bool) -> str:
    if mini:
        if m == 0:
            sched = f"0 {h} * * *"
        else:
            sched = f"{m} {h} * * *"
        return (
            f'{sched} /bin/bash -lc \'OUT_ROOT="__OUT_LINK__"; '
            f'/bin/bash "$OUT_ROOT/ops/cron/mini_auto_full_cron.sh" '
            f'>>"$OUT_ROOT/cronlogs/worldlens_auto_topic.log" 2>&1\''
        )
    if m == 0:
        sched = f"0 {h} * * *"
    else:
        sched = f"{m} {h} * * *"
    return (
        f'{sched} /bin/bash "__OUT__/ops/cron/flash_auto_full_cron.sh" '
        f'>>"$OUT_ROOT/cronlogs/worldlens_auto_topic.log" 2>&1'
    )


def apply_host_snippet(
    out_root: Path,
    host_id: str,
    *,
    profile: str,
    reason: str,
) -> Schedule:
    """各機正本：ops/host/<host_id>/snippets/*.crontab（禁覆寫全域 snippet）。"""
    sys.path.insert(0, str(out_root / "ops" / "system"))
    from host_cron_store import (  # noqa: WPS433
        ensure_host_cron_tree,
        rel_path_under_out,
        write_conf_path,
        write_snippet_path,
    )

    ensure_host_cron_tree(host_id, out_root=out_root)
    conf = write_conf_path(host_id, out_root=out_root)
    sch = load_schedule(out_root, conf_path=conf)
    prof = (profile or "mbp").lower()
    snip = write_snippet_path(host_id, profile=prof, out_root=out_root)
    snip.parent.mkdir(parents=True, exist_ok=True)
    slot_list = "｜".join(sch.slots[:24])
    if len(sch.slots) > 24:
        slot_list += "｜…"
    conf_rel = rel_path_under_out(conf, out_root)
    head = f"""# Worldlens 快訊寫作｜host={host_id[:8]}…｜profile={prof}
# 正本時窗：{conf_rel}｜槽｜{slot_list}
# 開關：ops/host/{host_id}/write.on
"""
    lines = [head]
    mini = prof == "mini"
    for slot in sch.slots:
        h, m = _parse_time(slot)
        lines.append(_cron_line(h, m, mini=mini))
    snip.write_text("".join(l + "\n" for l in lines), encoding="utf-8")
    return sch


def apply_snippets(out_root: Path, reason: str) -> Schedule:
    sch = load_schedule(out_root)
    mbp = out_root / "ops" / "cron" / "MBP_CRONTAB.snippet"
    mini = out_root / "ops" / "cron" / "MINI_AUTO_CRONTAB.snippet"
    slot_list = "｜".join(sch.slots[:24])
    if len(sch.slots) > 24:
        slot_list += "｜…"
    head_mbp = f"""# Worldlens MBP cron 選題寫稿備資源｜{reason}
# 正本時窗：ops/cron/{CONF_NAME}｜槽｜{slot_list}
# 開關：write.on｜安裝：cron_flash_full_auto_on.sh
"""
    head_mini = f"""# Worldlens Mini cron 選題寫稿備資源｜{reason}
# 正本時窗：ops/cron/{CONF_NAME}｜槽｜{slot_list}｜__OUT_LINK__ 安裝時替換
# 開關：ops/cron/MINI_AUTO_TOPIC.on
"""
    lines_mbp = [head_mbp]
    lines_mini = [head_mini]
    for slot in sch.slots:
        h, m = _parse_time(slot)
        lines_mbp.append(_cron_line(h, m, mini=False))
        lines_mini.append(_cron_line(h, m, mini=True))
    mbp.write_text("".join(l + "\n" for l in lines_mbp), encoding="utf-8")
    mini.write_text("".join(l + "\n" for l in lines_mini), encoding="utf-8")
    return sch


def _shell_quote(s: str) -> str:
    return "'" + s.replace("'", "'\"'\"'") + "'"


def main() -> int:
    ap = argparse.ArgumentParser(description="快訊寫作 cron 時窗（FLASH_WRITE_SCHEDULE.conf）")
    ap.add_argument("--out-root", type=Path, default=None)
    ap.add_argument("--host-id", default="", help="各機目錄 ops/host/<host_id>")
    ap.add_argument(
        "--profile",
        default="",
        choices=("mbp", "mini", ""),
        help="mini|mbp（與 --host-id 併用）",
    )
    ap.add_argument("--apply-snippets", action="store_true", help="依設定重寫 MBP/MINI snippet")
    ap.add_argument("--emit-shell", action="store_true", help="輸出 bash 可 eval 的變數")
    ap.add_argument("--print", action="store_true", help="人讀摘要")
    ap.add_argument("--reason", default="", help="寫入 snippet 註解用")
    args = ap.parse_args()
    root = args.out_root
    if root is None:
        root = Path(__file__).resolve().parent.parent.parent
    host_id = (args.host_id or "").strip()
    prof = (args.profile or "").strip().lower()
    conf_path: Path | None = None
    if host_id:
        sys.path.insert(0, str(root / "ops" / "system"))
        from host_cron_store import (  # noqa: WPS433
            ensure_host_cron_tree,
            rel_path_under_out,
            write_conf_path,
        )

        ensure_host_cron_tree(host_id, out_root=root)
        conf_path = write_conf_path(host_id, out_root=root)
    try:
        sch = load_schedule(root, conf_path=conf_path)
    except ValueError as e:
        print(f"ERR: {e}", file=sys.stderr)
        return 2
    if args.apply_snippets:
        reason = args.reason or f"設定檔｜{sch.reason_label}"
        if host_id and prof:
            sch = apply_host_snippet(root, host_id, profile=prof, reason=reason)
        else:
            sch = apply_snippets(root, reason)
    if conf_path:
        from host_cron_store import rel_path_under_out  # noqa: WPS433

        conf_note = rel_path_under_out(conf_path, root)
    else:
        conf_note = f"ops/cron/{CONF_NAME}"
    if args.print or (not args.apply_snippets and not args.emit_shell):
        print(f"conf={conf_note}")
        print(f"window={sch.window_start}-{sch.window_end}")
        print(f"label={sch.reason_label}")
        print(f"slots_n={len(sch.slots)}")
        print(f"slots={sch.slots_csv}")
        print(f"daily_cap={sch.daily_cap}")
    if args.emit_shell:
        print(f"FLASH_WRITE_WINDOW={_shell_quote(sch.window_on_field)}")
        print(f"FLASH_WRITE_SLOTS={_shell_quote(sch.slots_csv)}")
        print(f"FLASH_WRITE_DAILY_CAP={sch.daily_cap}")
        print(f"FLASH_WRITE_SAME_PERSON_DAILY_CAP={sch.same_person_daily_cap}")
        print(f"FLASH_WRITE_REASON={_shell_quote(sch.reason_label)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())