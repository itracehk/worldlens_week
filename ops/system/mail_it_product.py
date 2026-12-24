#!/usr/bin/env python3
"""IT 角色通知（硬｜2026-11-20｜IT 標準視角精簡）。

  - cio  ← kind=arch ：integrity／health／重大治理
  - cto  ← kind=eng  ：工程失敗／產線卡點

已廢（2026-11-26）：sec／CISO／憑證 action → 不寄、不併入 CIO。
"""
from __future__ import annotations

import argparse
import json
import os
import smtplib
import sys
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import formataddr
from html import escape
from pathlib import Path

TZ8 = timezone(timedelta(hours=8))
from _paths import SYSTEM, OPS, OUT  # noqa: E402
from secrets_env import secrets_root  # noqa: E402
SECRETS = secrets_root(OPS)

from _paths import setup; setup()

ROLE_KIND = {"cio": "arch", "cto": "eng"}

ENG_ACTIONS = frozenset(
    {
        "intake_blocked",
        "queue_failed",
        "failed",
        "mark_failed",
        "portrait_gate_fail",
        "produce_failed",
        "upload_failed",
        "eng_fail",
    }
)

ARCH_ACTIONS = frozenset({"integrity", "arch_alert", "health"})

REMOVED_IT_ACTIONS = frozenset(
    {
        "sec_gap",
        "token_missing",
        "secret_missing",
        "auth_fail",
        "credential_fail",
    }
)


def _skip() -> bool:
    v = (os.environ.get("WORLDENS_SKIP_IT_MAIL") or "").strip().lower()
    return v in ("1", "true", "yes", "on")


def _smtp_cfg() -> dict:
    p = SECRETS / "notify_smtp.json"
    if not p.is_file():
        raise FileNotFoundError("缺 ops/secrets/notify_smtp.json")
    return json.loads(p.read_text(encoding="utf-8"))


def _title(slug: str) -> str:
    if not slug:
        return ""
    from product_run_paths import run_dir  # noqa: WPS433

    readme = run_dir(slug) / "README.md"
    if readme.is_file():
        for ln in readme.read_text(encoding="utf-8", errors="replace").splitlines():
            if ln.startswith("# "):
                return ln[2:].strip()
    return slug


def _short(s: str, n: int = 140) -> str:
    s = (s or "").strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def classify_role(action: str, note: str = "") -> list[str]:
    a = (action or "").strip()
    if a in REMOVED_IT_ACTIONS:
        return []
    roles: list[str] = []
    if a in ENG_ACTIONS:
        roles.append("cto")
    if a in ARCH_ACTIONS:
        roles.append("cio")
    elif a in ENG_ACTIONS and a in ("failed", "mark_failed", "queue_failed"):
        roles.append("cio")
    seen: set[str] = set()
    out: list[str] = []
    for r in roles:
        if r not in seen:
            seen.add(r)
            out.append(r)
    return out


def build_bodies(
    role: str, *, action: str, slug: str = "", note: str = ""
) -> tuple[str, str, str]:
    from product_owners import owner_role_for  # noqa: WPS433

    role = (role or "").strip().lower()
    if role not in ROLE_KIND:
        raise ValueError(f"IT role 僅 cio｜cto｜got={role}")
    kind = ROLE_KIND[role]
    owner_role_for(kind)
    stamp = datetime.now(TZ8).strftime("%m-%d %H:%M")
    title = _title(slug) if slug else ""
    head = title or action or kind
    fail = _short(note or action or "—")

    if role == "cto":
        subj = f"CTO｜工程｜{action or 'fail'}｜{head}"[:90]
        lines = [
            "給CTO｜工程",
            head,
            f"{action or 'fail'}：{fail}",
            "視角：可修？卡在哪一段？",
            stamp,
        ]
        badge, color = "CTO · 工程", "#1d4ed8"
        body_html = (
            f"<p style='margin:0 0 8px;font-size:14px;line-height:1.45'>"
            f"<b>{escape(action or 'fail')}</b> {escape(fail)}</p>"
            f"<p style='margin:0;font-size:13px;color:#6b7280'>下一動：修工程卡點／重跑工人</p>"
        )
    else:
        subj = f"CIO｜架構｜{action or 'arch'}｜{head}"[:90]
        lines = [
            "給CIO｜架構／治理",
            head,
            f"{action or 'arch'}：{fail}",
            "視角：系統是否健康｜要不要升級治理",
            stamp,
        ]
        badge, color = "CIO · 架構", "#047857"
        body_html = (
            f"<p style='margin:0 0 8px;font-size:14px;line-height:1.45'>"
            f"<b>{escape(action or 'arch')}</b> {escape(fail)}</p>"
            f"<p style='margin:0;font-size:13px;color:#6b7280'>PROJECT_RESOURCES.md｜產線／產品口令</p>"
        )

    plain = "\n".join(lines)
    html = f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{escape(subj)}</title></head>
<body style="font-family:system-ui,sans-serif;margin:16px;color:#111">
<p style="margin:0 0 10px"><span style="display:inline-block;padding:4px 10px;border-radius:6px;background:{color};color:#fff;font-size:12px;font-weight:600">{escape(badge)}</span></p>
{body_html}
<p style="margin:12px 0 0;font-size:11px;color:#9ca3af">{escape(stamp)}</p>
</body></html>"""
    return subj, plain, html


def _send(cfg: dict, to: str, subj: str, plain: str, html: str) -> None:
    frm = cfg.get("from") or cfg.get("user") or ""
    msg = EmailMessage()
    msg["Subject"] = subj
    msg["From"] = formataddr((cfg.get("from_name") or "Worldlens", frm))
    msg["To"] = to
    msg.set_content(plain)
    msg.add_alternative(html, subtype="html")
    with smtplib.SMTP(cfg["host"], int(cfg.get("port", 587))) as smtp:
        smtp.starttls()
        smtp.login(cfg["user"], cfg["password"])
        smtp.send_message(msg)


def mail_it_product(
    role: str,
    *,
    action: str = "",
    slug: str = "",
    note: str = "",
    dry_run: bool = False,
) -> str:
    role = (role or "").strip().lower()
    if role not in ROLE_KIND:
        return f"it_mail: skip（未知 role={role}）"
    if _skip():
        return f"it_mail: skipped (WORLDENS_SKIP_IT_MAIL)｜{role}"
    kind = ROLE_KIND[role]
    try:
        from product_owners import recipients_for  # noqa: WPS433

        recipients = recipients_for(kind)
    except Exception as e:  # noqa: BLE001
        return f"it_mail[{role}]: FAIL {type(e).__name__}: {e}"
    subj, plain, html = build_bodies(role, action=action, slug=slug, note=note)
    if dry_run:
        return f"it_mail[{role}]: dry-run → {', '.join(recipients)}｜{subj}"
    cfg = _smtp_cfg()
    for addr in recipients:
        _send(cfg, addr, subj, plain, html)
    return f"it_mail[{role}]: ok → {', '.join(recipients)}｜{subj}"


def mail_it_auto(
    *, action: str, slug: str = "", note: str = "", dry_run: bool = False
) -> list[str]:
    roles = classify_role(action, note)
    if not roles:
        return [f"it_mail: skip（無 IT 角色命中｜action={action}）"]
    return [
        mail_it_product(r, action=action, slug=slug, note=note, dry_run=dry_run)
        for r in roles
    ]


def main() -> int:
    ap = argparse.ArgumentParser(description="IT 角色通知（cio／cto）")
    ap.add_argument("--role", choices=("cio", "cto", "auto"), default="auto")
    ap.add_argument("--action", default="")
    ap.add_argument("--slug", default="")
    ap.add_argument("--note", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    try:
        if args.role == "auto":
            for line in mail_it_auto(
                action=args.action,
                slug=args.slug,
                note=args.note,
                dry_run=args.dry_run,
            ):
                print(line, flush=True)
        else:
            print(
                mail_it_product(
                    args.role,
                    action=args.action,
                    slug=args.slug,
                    note=args.note,
                    dry_run=args.dry_run,
                ),
                flush=True,
            )
        return 0
    except Exception as e:  # noqa: BLE001
        print(f"it_mail: WARN {type(e).__name__}: {e}", flush=True)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())