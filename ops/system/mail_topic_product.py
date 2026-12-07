#!/usr/bin/env python3
"""選題產品寄 PM（硬｜2026-11-20）。

題目＝產品：鎖題收尾必須讓 PM 看到題目＋要點（大標／刀／vs public／貼簽）＋**名人大頭**。
收件：`product_owners.recipients_for("topic")`（pm；負責人不可空缺）。
SMTP：`ops/secrets/notify_smtp.json`。缺 SMTP → WARN；名單空缺 → OwnerVacant（禁 silently skip）。

用法：
  python3 ops/mail_topic_product.py --slug 2026-11-20_celeb-…
  python3 ops/mail_topic_product.py --slug … --note "鎖 #1｜…" --dry-run
"""
from __future__ import annotations

import argparse
import json
import os
import re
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

_BULLET = re.compile(r"^-\s*(.+?)[:：]\s*(.*)\s*$")


def _skip() -> bool:
    v = (os.environ.get("WORLDENS_SKIP_PM_MAIL") or "").strip().lower()
    return v in ("1", "true", "yes", "on")


def _smtp_cfg() -> dict:
    p = SECRETS / "notify_smtp.json"
    if not p.is_file():
        raise FileNotFoundError("缺 ops/secrets/notify_smtp.json")
    return json.loads(p.read_text(encoding="utf-8"))


def _recipients() -> list[str]:
    from product_owners import recipients_for  # noqa: WPS433

    return recipients_for("topic")


def _parse_readme(text: str) -> dict[str, str]:
    out: dict[str, str] = {"title": "", "fields": {}}
    fields: dict[str, str] = {}
    for i, ln in enumerate(text.splitlines()):
        s = ln.strip()
        if i == 0 and s.startswith("# "):
            out["title"] = s[2:].strip()
            continue
        m = _BULLET.match(s)
        if not m:
            continue
        key = m.group(1).strip()
        val = m.group(2).strip().strip("`")
        fields[key] = val
    out["fields"] = fields  # type: ignore[assignment]
    return out


def _field(fields: dict[str, str], *keys: str) -> str:
    for k in keys:
        if k in fields and fields[k]:
            return fields[k]
    # fuzzy contains
    for k, v in fields.items():
        for want in keys:
            if want in k and v:
                return v
    return ""


def build_bodies(slug: str, note: str = "") -> tuple[str, str, str, Path | None, str]:
    """PM 視角精簡：大頭＋大標＋刀；下一動＝寫文稿／文稿過。"""
    from mail_media import portrait_block  # noqa: WPS433
    from product_owners import owner_role_for, role_lens  # noqa: WPS433

    role = owner_role_for("topic")
    from product_run_paths import run_dir  # noqa: WPS433

    run = run_dir(slug)
    readme_p = run / "README.md"
    if not readme_p.is_file():
        raise FileNotFoundError(f"缺 README：{readme_p}")
    parsed = _parse_readme(readme_p.read_text(encoding="utf-8"))
    fields: dict[str, str] = parsed.get("fields") or {}  # type: ignore[assignment]
    title = (parsed.get("title") or "").strip() or _field(fields, "標題") or slug
    blade = (_field(fields, "新刀", "刀") or note or "").strip()
    if len(blade) > 160:
        blade = blade[:157] + "…"
    stamp = datetime.now(TZ8).strftime("%m-%d %H:%M")
    subj = f"PM｜選題｜{title}"
    if len(subj) > 90:
        subj = f"PM｜選題｜{title[:50]}…"

    port_html, port_path, port_cid = portrait_block(slug)
    plain = "\n".join(
        [
            f"給{role.upper()}｜選題",
            title,
            f"刀：{blade or '—'}",
            "下一動：寫文稿／文稿過",
            stamp,
        ]
    )
    blade_html = escape(blade or "—")
    html = f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{escape(title)}</title></head>
<body style="margin:0;background:#f3f4f6;font:16px/1.45 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;color:#111">
<div style="max-width:420px;margin:0 auto;padding:16px 12px 28px">
  <div style="background:#fff;border:1px solid #e5e7eb;border-radius:14px;padding:16px">
    <div style="font-size:11px;font-weight:700;color:#047857;letter-spacing:.04em">PM · 選題</div>
    <h1 style="margin:8px 0 10px;font-size:20px;line-height:1.3;font-weight:750">{escape(title)}</h1>
    {port_html}
    <p style="margin:0 0 8px;font-size:15px;line-height:1.45"><b>刀</b> {blade_html}</p>
    <p style="margin:0;font-size:13px;color:#6b7280">下一動：寫文稿／文稿過</p>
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

        require_send_allowed(who="mail_topic")
    except RuntimeError:
        raise
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(
            f"mail_topic：mail_gate 失敗｜{type(e).__name__}: {e}"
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


def mail_topic_product(slug: str, *, note: str = "", dry_run: bool = False) -> str:
    slug = (slug or "").strip()
    if not slug:
        return "topic_pm_mail: skip（無 slug）"
    if _skip():
        return "topic_pm_mail: skipped (WORLDENS_SKIP_PM_MAIL)"
    try:
        recipients = _recipients()
    except Exception as e:  # OwnerVacantError 等
        return f"topic_pm_mail: FAIL {type(e).__name__}: {e}"
    subj, plain, html, port, port_cid = build_bodies(slug, note=note)
    port_note = f"＋大頭 {port.name}" if port else "＋缺大頭"
    if dry_run:
        return f"topic_pm_mail: dry-run → {', '.join(recipients)}｜{subj}｜{port_note}"
    cfg = _smtp_cfg()
    for addr in recipients:
        _send(cfg, addr, subj, plain, html, port, port_cid)
    return f"topic_pm_mail: ok → {', '.join(recipients)}｜{subj}｜{port_note}"


def main() -> int:
    ap = argparse.ArgumentParser(description="選題產品寄 PM")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--note", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    try:
        msg = mail_topic_product(args.slug, note=args.note, dry_run=args.dry_run)
        print(msg, flush=True)
        return 0
    except Exception as e:  # noqa: BLE001
        print(f"topic_pm_mail: WARN {type(e).__name__}: {e}", flush=True)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
