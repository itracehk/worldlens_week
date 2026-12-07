#!/usr/bin/env python3
"""廢品／失敗產品寄 PM（硬｜2026-11-20）。

廢品也是產品：blocked／queue_failed／failed 必須通知 PM（負責人不可空缺）。
收件：`product_owners.recipients_for("scrap")`。

用法：
  python3 ops/mail_scrap_product.py --slug … --action intake_blocked --note "…"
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


def _skip() -> bool:
    v = (os.environ.get("WORLDENS_SKIP_PM_MAIL") or "").strip().lower()
    return v in ("1", "true", "yes", "on")


def _smtp_cfg() -> dict:
    p = SECRETS / "notify_smtp.json"
    if not p.is_file():
        raise FileNotFoundError("缺 ops/secrets/notify_smtp.json")
    return json.loads(p.read_text(encoding="utf-8"))


def _snapshot(slug: str) -> dict:
    from flash_manifest import get_item  # noqa: WPS433

    it = get_item(slug) or {}
    title = ""
    from product_run_paths import run_dir  # noqa: WPS433

    readme = run_dir(slug) / "README.md"
    if readme.is_file():
        for ln in readme.read_text(encoding="utf-8", errors="replace").splitlines():
            if ln.startswith("# "):
                title = ln[2:].strip()
                break
    return {
        "title": title or slug,
        "stage": str(it.get("stage") or "—"),
        "last_error": str(it.get("last_error") or "")[:500],
        "narration_uri": str(it.get("narration_uri") or "") or "—",
    }


def build_bodies(slug: str, *, action: str, note: str) -> tuple[str, str, str, Path | None, str]:
    """PM 視角精簡：大頭＋大標＋失敗一句。"""
    from mail_media import portrait_block  # noqa: WPS433
    from product_owners import owner_role_for, role_lens  # noqa: WPS433

    role = owner_role_for("scrap")
    snap = _snapshot(slug)
    stamp = datetime.now(TZ8).strftime("%m-%d %H:%M")
    title = snap["title"]
    fail = (snap["last_error"] or note or action or "failed").strip()
    if len(fail) > 140:
        fail = fail[:137] + "…"
    subj = f"PM｜廢品｜{action or 'fail'}｜{title}"
    if len(subj) > 90:
        subj = f"PM｜廢品｜{title[:40]}…"
    port_html, port_path, port_cid = portrait_block(slug)
    plain = "\n".join(
        [
            f"給{role.upper()}｜廢品",
            title,
            f"{action or 'fail'}：{fail}",
            stamp,
        ]
    )
    html = f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{escape(title)}</title></head>
<body style="margin:0;background:#f3f4f6;font:16px/1.45 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;color:#111">
<div style="max-width:420px;margin:0 auto;padding:16px 12px 28px">
  <div style="background:#fff;border:1px solid #fecaca;border-radius:14px;padding:16px">
    <div style="font-size:11px;font-weight:700;color:#b91c1c;letter-spacing:.04em">PM · 廢品</div>
    <h1 style="margin:8px 0 10px;font-size:20px;line-height:1.3;font-weight:750">{escape(title)}</h1>
    {port_html}
    <p style="margin:0;font-size:14px;line-height:1.45;color:#9a3412"><b>{escape(action or 'fail')}</b> {escape(fail)}</p>
  </div>
  <p style="margin:10px 6px 0;color:#9ca3af;font-size:11px">{escape(role_lens(role)[:80])}</p>
</div>
</body></html>"""
    return subj, plain, html, port_path, port_cid


def _send(
    cfg: dict,
    to_addr: str,
    subject: str,
    plain: str,
    html_body: str,
    portrait: Path | None,
    portrait_cid: str = "",
) -> None:
    try:
        from mail_gate import require_send_allowed  # noqa: WPS433

        require_send_allowed(who="mail_scrap")
    except RuntimeError:
        raise
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(
            f"mail_scrap：mail_gate 失敗｜{type(e).__name__}: {e}"
        ) from e
    from mail_media import attach_related_image  # noqa: WPS433

    host = str(cfg.get("host") or "").strip()
    port = int(cfg.get("port") or 587)
    user = str(cfg.get("user") or "").strip()
    password = str(cfg.get("pass") or cfg.get("password") or "")
    from_addr = str(cfg.get("from") or user).strip()
    from_name = str(cfg.get("from_name") or "國際視野").strip() or "國際視野"
    if not host or not user or not password or not from_addr:
        raise RuntimeError("smtp 缺 host/user/pass/from")
    msg = EmailMessage()
    msg["From"] = formataddr((from_name, from_addr))
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content(plain)
    msg.add_alternative(html_body, subtype="html")
    if portrait is not None and portrait_cid:
        attach_related_image(msg, portrait, portrait_cid)
    with smtplib.SMTP(host, port, timeout=60) as s:
        s.ehlo()
        s.starttls()
        s.ehlo()
        s.login(user, password)
        s.send_message(msg)


def mail_scrap_product(
    slug: str, *, action: str = "failed", note: str = "", dry_run: bool = False
) -> str:
    slug = (slug or "").strip()
    if not slug:
        return "scrap_pm_mail: skip（無 slug）"
    if _skip():
        return "scrap_pm_mail: skipped (WORLDENS_SKIP_PM_MAIL)"
    try:
        from product_owners import recipients_for  # noqa: WPS433

        recipients = recipients_for("scrap")
    except Exception as e:  # noqa: BLE001
        return f"scrap_pm_mail: FAIL {type(e).__name__}: {e}"
    subj, plain, html, port, port_cid = build_bodies(slug, action=action, note=note)
    port_note = f"＋大頭 {port.name}" if port else "＋缺大頭"
    if dry_run:
        return f"scrap_pm_mail: dry-run → {', '.join(recipients)}｜{subj}｜{port_note}"
    cfg = _smtp_cfg()
    for addr in recipients:
        _send(cfg, addr, subj, plain, html, port, port_cid)
    return f"scrap_pm_mail: ok → {', '.join(recipients)}｜{subj}｜{port_note}"


def main() -> int:
    ap = argparse.ArgumentParser(description="廢品產品寄 PM")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--action", default="failed")
    ap.add_argument("--note", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    try:
        print(
            mail_scrap_product(
                args.slug, action=args.action, note=args.note, dry_run=args.dry_run
            ),
            flush=True,
        )
        return 0
    except Exception as e:  # noqa: BLE001
        print(f"scrap_pm_mail: WARN {type(e).__name__}: {e}", flush=True)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
