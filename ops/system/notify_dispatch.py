#!/usr/bin/env python3
"""通知出信執行工人（只讀 event_log｜內建｜2026-11-21）。

硬：
  - **禁止**直接當外寄入口；必須由 `notify_steward` 開閘（mail_gate）
  - 產線只寫 log；管家 `--send` 才呼叫本工人
  - 出信結果只 insert `deliveries.jsonl`

人用口令：`python3 ops/notify_steward.py --send --event-id <id>`
硬｜2026-11-22：禁裸 `--send`／禁 pending 批次；指定 id 可重發。
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from _paths import SYSTEM, OPS, OUT  # noqa: E402
from _paths import setup; setup()

from event_log import (  # noqa: E402
    append_delivery,
    delivered_ok_ids,
    iter_events,
    list_pending,
)

# 已廢 kind（不併入 pm／pjm；emit 仍可寫 log）
_RETIRED_NOTIFY_KINDS = frozenset(
    {
        "topic",
        "narration",
        "intake",
        "scrap",
        "public_new",
        "client_report",
        "investor_report",
        "eng",
        "arch",
    }
)


def _skip_admin() -> bool:
    v = (os.environ.get("WORLDENS_SKIP_ADMIN_MAIL") or "").strip().lower()
    return v in ("1", "true", "yes", "on")


def _skip_pm() -> bool:
    v = (os.environ.get("WORLDENS_SKIP_PM_MAIL") or "").strip().lower()
    return v in ("1", "true", "yes", "on")


def _mute_all() -> bool:
    """全域關 email／TG；log 照寫、游標照走。"""
    v = (os.environ.get("WORLDENS_MUTE_NOTIFY") or "").strip().lower()
    return v in ("1", "true", "yes", "on")


def _skip_for_role(role: str) -> bool:
    rid = (role or "").strip().lower()
    if rid in ("admin", "producer", "uploader"):
        return _skip_admin()
    if rid == "pm":
        return _skip_pm()
    return False


def _deliver(
    *,
    event_id: str,
    role: str,
    kind: str,
    channel: str,
    status: str,
    detail: str = "",
) -> None:
    append_delivery(
        event_id=event_id,
        role=role,
        kind=kind,
        channel=channel,
        status=status,
        detail=detail,
    )
    print(
        f"[notify_dispatch] {status}｜{event_id}｜{kind}→{role}/{channel}"
        f"{('｜'+detail[:120]) if detail else ''}",
        flush=True,
    )


def _mail_change_card(
    *, role: str, host: str, action: str, slug: str | None, note: str, dry_run: bool
) -> str:
    if dry_run:
        return f"dry-run mail_report_pack --audience {role}"
    change = f"{host}/{action}"
    if slug:
        change += f"｜{slug}"
    if note:
        change += f"｜{note[:120]}"
    cmd = [
        sys.executable,
        str(SYSTEM / "mail_report_pack.py"),
        "--audience",
        role,
        "--change",
        change,
    ]
    if slug:
        cmd.extend(["--slug", slug])
    r = subprocess.run(
        cmd,
        cwd=str(OUT),
        env=os.environ.copy(),
        capture_output=True,
        text=True,
        timeout=120,
    )
    if r.returncode == 0:
        tail = (r.stdout or "").strip().splitlines()[-1:] or [""]
        return tail[0] or "ok"
    err = (r.stderr or r.stdout or "").strip()[:240]
    raise RuntimeError(f"rc={r.returncode}｜{err}")


def _mail_pipeline_status_html(
    *,
    role: str,
    note: str,
    payload: dict,
    dry_run: bool,
) -> str:
    """產線／產品管理 → 一句＋Dropbox 連結（禁嵌整份 HTML）。"""
    from mail_report_pack import send_audience_link_mail  # noqa: WPS433
    from reports_layout import (  # noqa: WPS433
        PIPELINE_STATUS_SHARE_URL,
        PRODUCT_STATUS_SHARE_URL,
    )

    html_rel = str(payload.get("html_path") or "")
    default_url = (
        PRODUCT_STATUS_SHARE_URL
        if "PRODUCT_STATUS" in html_rel
        else PIPELINE_STATUS_SHARE_URL
    )
    url = str(payload.get("public_url") or "").strip() or default_url
    one = str(note or payload.get("one_liner") or "").strip()
    aud = role or "pjm"
    return send_audience_link_mail(
        audience=aud,
        url=url,
        note=one,
        dry_run=dry_run,
    )


def _tg_pipeline_status(
    *,
    note: str,
    payload: dict,
    dry_run: bool,
) -> str:
    """產線一句 → PjM TG（優先 telegram_pjm_chat_id｜否則 telegram_chat_id）。"""
    from secrets_env import secrets_root

    secrets = secrets_root(OPS)
    tok_p = secrets / "telegram_bot_token"
    chat_pjm = secrets / "telegram_pjm_chat_id"
    chat_p = chat_pjm if chat_pjm.is_file() else (secrets / "telegram_chat_id")
    if not tok_p.is_file() or not chat_p.is_file():
        return "telegram: skip（缺 telegram_bot_token／chat_id）"
    token = tok_p.read_text(encoding="utf-8").strip().splitlines()[0].strip()
    chat_id = chat_p.read_text(encoding="utf-8").strip().splitlines()[0].strip()
    if not token or not chat_id:
        return "telegram: skip（token／chat_id 空白）"
    from reports_layout import PIPELINE_STATUS_SHARE_URL  # noqa: WPS433

    one = str(payload.get("one_liner") or note or "產線現況").strip()[:400]
    url = str(payload.get("public_url") or "").strip() or PIPELINE_STATUS_SHARE_URL
    lines = ["【產線管理】", one, f"看板｜{url}"]
    text = "\n".join(lines)[:3500]
    if dry_run:
        return f"telegram: would pipeline_status｜{len(text)}"
    api = f"https://api.telegram.org/bot{token}/sendMessage"
    r = subprocess.run(
        [
            "curl",
            "-fsS",
            "--max-time",
            "20",
            "-X",
            "POST",
            api,
            "--data-urlencode",
            f"chat_id={chat_id}",
            "--data-urlencode",
            f"text={text}",
            "--data-urlencode",
            "disable_web_page_preview=0",
        ],
        capture_output=True,
        text=True,
        timeout=25,
        check=False,
    )
    raw = (r.stdout or "") + (r.stderr or "")
    ok = r.returncode == 0 and '"ok":true' in raw.replace(" ", "")
    if ok:
        return "telegram: ok pipeline_status"
    return f"telegram: FAIL｜{raw[:180]}"


def _dispatch_one(
    ev: dict[str, Any], *, dry_run: bool, allow_resend: bool = False
) -> None:
    eid = str(ev.get("id") or "")
    action = str(ev.get("action") or "")
    kind = str(ev.get("kind") or "ops")
    role = str(ev.get("role") or "pjm")
    slug = (ev.get("slug") or None) if ev.get("slug") else None
    note = str(ev.get("note") or "")
    host = str(ev.get("host") or "")
    if not eid:
        return
    if not ev.get("notify", True):
        # 只備查：不寄、不寫 delivery 噪音
        print(
            f"[notify_dispatch] log-only｜{eid}｜{kind}/{role}｜notify=false",
            flush=True,
        )
        return

    if (not allow_resend) and eid in delivered_ok_ids():
        print(
            f"[notify_dispatch] already-sent｜{eid}｜{kind}/{role}",
            flush=True,
        )
        return
    if allow_resend and eid in delivered_ok_ids():
        print(
            f"[notify_dispatch] resend｜{eid}｜{kind}/{role}",
            flush=True,
        )

    if _mute_all():
        _deliver(
            event_id=eid,
            role=role,
            kind=kind,
            channel="none",
            status="skip",
            detail="WORLDENS_MUTE_NOTIFY",
        )
        return

    if _skip_for_role(role):
        _deliver(
            event_id=eid,
            role=role,
            kind=kind,
            channel="email",
            status="skip",
            detail="WORLDENS_SKIP_*",
        )
        return

    if kind in _RETIRED_NOTIFY_KINDS:
        _deliver(
            event_id=eid,
            role=role or "—",
            kind=kind,
            channel="email",
            status="skip",
            detail="已廢｜通知刪除（不併入 pm／pjm）",
        )
        return

    try:
        if kind == "upload" and slug:
            from notify_upload import build_payload, channel_mail  # noqa: WPS433
            from product_run_paths import run_dir  # noqa: WPS433

            run = run_dir(slug)
            if not run.is_dir():
                raise RuntimeError(f"缺 episode：{slug}")
            priv = ""
            try:
                priv = str(
                    ((ev.get("payload") or {}).get("item") or {}).get("privacy")
                    or ""
                )
            except Exception:
                priv = ""
            st = "fail" if "fail" in action.lower() else "ok"
            p = build_payload(run, status=st, reason=note, privacy=priv)
            detail = (
                f"dry-run upload_card {slug}"
                if dry_run
                else channel_mail(p, dry_run=False)
            )
            _deliver(
                event_id=eid,
                role=role,
                kind=kind,
                channel="email",
                status="ok",
                detail=str(detail)[:240],
            )
        elif kind in ("produce", "portrait", "ops", "product"):
            if action == "pipeline_status":
                pl = (
                    ev.get("payload")
                    if isinstance(ev.get("payload"), dict)
                    else {}
                )
                mail_bit = _mail_pipeline_status_html(
                    role=role,
                    note=note,
                    payload=pl,
                    dry_run=dry_run,
                )
                tg_bit = _tg_pipeline_status(
                    note=note,
                    payload=pl,
                    dry_run=dry_run,
                )
                detail = f"{mail_bit}｜{tg_bit}"
                ch = "email+tg"
            elif action == "product_status":
                pl = (
                    ev.get("payload")
                    if isinstance(ev.get("payload"), dict)
                    else {}
                )
                if not pl.get("html_path"):
                    pl = {**pl, "html_path": "reports/PRODUCT_STATUS.html"}
                mail_bit = _mail_pipeline_status_html(
                    role=role or "pm",
                    note=note,
                    payload=pl,
                    dry_run=dry_run,
                )
                detail = mail_bit
                ch = "email"
            else:
                detail = _mail_change_card(
                    role=role,
                    host=host,
                    action=action,
                    slug=slug,
                    note=note,
                    dry_run=dry_run,
                )
                ch = "email"
            _deliver(
                event_id=eid,
                role=role,
                kind=kind,
                channel=ch,
                status="ok",
                detail=str(detail)[:240],
            )
        else:
            detail = _mail_change_card(
                role=role,
                host=host,
                action=action,
                slug=slug,
                note=note,
                dry_run=dry_run,
            )
            _deliver(
                event_id=eid,
                role=role,
                kind=kind,
                channel="email",
                status="ok",
                detail=str(detail)[:240],
            )
    except Exception as e:  # noqa: BLE001
        _deliver(
            event_id=eid,
            role=role,
            kind=kind,
            channel="email",
            status="fail",
            detail=f"{type(e).__name__}: {e}",
        )


def process_events(
    *,
    event_ids: list[str],
    dry_run: bool = False,
    mute: bool = False,
    allow_send: bool = False,
    allow_resend: bool = True,
) -> int:
    """只寄明確指定的 event id。allow_send＝僅發信管家可 True。可重發。"""
    from mail_gate import require_send_allowed, send_allowed  # noqa: WPS433

    if not allow_send and not send_allowed():
        raise RuntimeError(
            "notify_dispatch：拒寄｜只有發信管家可外寄"
            "（python3 ops/notify_steward.py --send --event-id <id>）"
        )
    if allow_send:
        require_send_allowed(who="notify_dispatch")
    if mute:
        os.environ["WORLDENS_MUTE_NOTIFY"] = "1"

    want = [str(x).strip() for x in event_ids if str(x).strip()]
    if not want:
        print(
            "[notify_dispatch] 拒｜必須明確 event_id（禁 pending 批次）",
            flush=True,
        )
        return 0

    by_id: dict[str, dict[str, Any]] = {}
    for ev in iter_events(after_id=None):
        eid = str(ev.get("id") or "")
        if eid in want:
            by_id[eid] = ev

    n = 0
    for eid in want:
        found = by_id.get(eid)
        if not found:
            print(f"[notify_dispatch] miss event_id={eid}", flush=True)
            continue
        _dispatch_one(found, dry_run=dry_run, allow_resend=allow_resend)
        n += 1
    print(f"[notify_dispatch] done｜n={n}", flush=True)
    return n


def process_pending(
    *,
    dry_run: bool = False,
    event_id: str | None = None,
    advance_cursor: bool = True,  # noqa: ARG001 — 廢；保留簽名相容
    mute: bool = False,
    allow_send: bool = False,
) -> int:
    """舊入口｜2026-11-22 起禁批次；僅轉呼叫 process_events（須 event_id）。"""
    if not event_id:
        print(
            "[notify_dispatch] 拒｜已廢 pending 批次出信｜"
            "改：notify_steward --send --event-id <id>",
            flush=True,
        )
        return 0
    return process_events(
        event_ids=[event_id],
        dry_run=dry_run,
        mute=mute,
        allow_send=allow_send,
        allow_resend=True,
    )


def main() -> int:
    ap = argparse.ArgumentParser(
        description="內建出信工人｜請改用 notify_steward（唯一外寄入口）"
    )
    ap.add_argument(
        "--list",
        action="store_true",
        help="只列可寄 id（不寄）",
    )
    args = ap.parse_args()
    if args.list:
        rows = list_pending(limit=100)
        print(
            f"可寄 n={len(rows)}｜出信："
            f"python3 ops/notify_steward.py --send --event-id <id>"
        )
        for ev in rows:
            print(
                f"| {ev.get('id')} | {ev.get('kind')}→{ev.get('role')} | "
                f"{ev.get('channels')} | {ev.get('slug') or '—'} |"
            )
        return 0
    print(
        "拒寄｜只有發信管家可外寄："
        "python3 ops/notify_steward.py --send --event-id <id>",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
