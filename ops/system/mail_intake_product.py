#!/usr/bin/env python3
"""備資源產品寄 PM（硬｜2026-11-20）。

入庫／入隊＝產品：gate 齊＋queue 後必須讓人眼一眼看到
  大頭＋大標＋stage＋庫頭 slug＋下一動（Mini 製片）。
收件：`product_owners.recipients_for("intake")`（pm）。
主旨：`PM｜備資源｜{大標}`（角色前綴＝分類搜尋）。

用法：
  python3 ops/mail_intake_product.py --slug 2026-11-20_celeb-…
  python3 ops/mail_intake_product.py --slug … --note "library=…" --dry-run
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

    return recipients_for("intake")


def _parse_readme(text: str) -> dict:
    out: dict = {"title": "", "fields": {}}
    fields: dict[str, str] = {}
    for i, ln in enumerate(text.splitlines()):
        s = ln.strip()
        if i == 0 and s.startswith("# "):
            out["title"] = s[2:].strip()
            continue
        m = _BULLET.match(s)
        if not m:
            continue
        fields[m.group(1).strip()] = m.group(2).strip().strip("`")
    out["fields"] = fields
    return out


def _catalog_bits(slug: str) -> tuple[str, str]:
    """回傳 (stage, library_slug)。"""
    from flash_manifest import load_catalog  # noqa: WPS433

    cat = load_catalog()
    item = (cat.get("items") or {}).get(slug) or {}
    stage = str(item.get("stage") or "").strip() or "—"
    lib = str((item.get("portrait") or {}).get("library_slug") or "").strip()
    if not lib:
        from product_run_paths import run_dir  # noqa: WPS433

        p = run_dir(slug) / "assets" / "portrait_library_slug.txt"
        if p.is_file():
            lib = p.read_text(encoding="utf-8", errors="replace").strip().splitlines()
            lib = (lib[0] if lib else "").strip()
    return stage, lib or "—"


def build_bodies(slug: str, note: str = "") -> tuple[str, str, str, Path | None, str]:
    """PM 視角：大頭＋大標＋stage／庫頭＋下一動。"""
    from mail_media import portrait_block  # noqa: WPS433
    from product_owners import owner_role_for, role_lens, role_subject_tag  # noqa: WPS433

    role = owner_role_for("intake")
    tag = role_subject_tag(role)
    from product_run_paths import run_dir  # noqa: WPS433

    readme_p = run_dir(slug) / "README.md"
    title = slug
    if readme_p.is_file():
        parsed = _parse_readme(readme_p.read_text(encoding="utf-8"))
        title = (parsed.get("title") or "").strip() or slug
    stage, lib = _catalog_bits(slug)
    stamp = datetime.now(TZ8).strftime("%m-%d %H:%M")
    subj = f"{tag}｜備資源｜{title}"
    if len(subj) > 90:
        subj = f"{tag}｜備資源｜{title[:50]}…"

    port_html, port_path, port_cid = portrait_block(slug)
    status_line = f"stage={stage}｜庫頭={lib}"
    if note:
        status_line += f"｜{note[:80]}"
    plain = "\n".join(
        [
            f"給{tag}｜備資源",
            title,
            status_line,
            "下一動：Mini「製片」→「上載」",
            stamp,
        ]
    )
    html = f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{escape(title)}</title></head>
<body style="margin:0;background:#f3f4f6;font:16px/1.45 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;color:#111">
<div style="max-width:420px;margin:0 auto;padding:16px 12px 28px">
  <div style="background:#fff;border:1px solid #e5e7eb;border-radius:14px;padding:16px;overflow:hidden">
    <div style="font-size:11px;font-weight:700;color:#047857;letter-spacing:.04em">{escape(tag)} · 備資源</div>
    <h1 style="margin:8px 0 8px;font-size:20px;line-height:1.3;font-weight:750">{escape(title)}</h1>
    <p style="margin:0 0 4px;font-size:15px;line-height:1.45">
      <b>狀態</b> {escape(stage)}　<b>庫頭</b> {escape(lib)}
    </p>
    <p style="margin:0 0 4px;font-size:13px;color:#6b7280">下一動：Mini「製片」→「上載」</p>
    {port_html}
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

        require_send_allowed(who="mail_intake")
    except RuntimeError:
        raise
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(
            f"mail_intake：mail_gate 失敗｜{type(e).__name__}: {e}"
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


def mail_intake_product(slug: str, *, note: str = "", dry_run: bool = False) -> str:
    slug = (slug or "").strip()
    if not slug:
        return "intake_pm_mail: skip（無 slug）"
    if _skip():
        return "intake_pm_mail: skipped (WORLDENS_SKIP_PM_MAIL)"
    try:
        recipients = _recipients()
    except Exception as e:  # OwnerVacantError 等
        return f"intake_pm_mail: FAIL {type(e).__name__}: {e}"
    subj, plain, html, port, port_cid = build_bodies(slug, note=note)
    port_note = f"＋大頭 {port.name}" if port else "＋缺大頭"
    if dry_run:
        return f"intake_pm_mail: dry-run → {', '.join(recipients)}｜{subj}｜{port_note}"
    cfg = _smtp_cfg()
    for addr in recipients:
        _send(cfg, addr, subj, plain, html, port, port_cid)
    return f"intake_pm_mail: ok → {', '.join(recipients)}｜{subj}｜{port_note}"


def main() -> int:
    ap = argparse.ArgumentParser(description="備資源產品寄 PM")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--note", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    try:
        print(
            mail_intake_product(args.slug, note=args.note, dry_run=args.dry_run),
            flush=True,
        )
        return 0
    except Exception as e:  # noqa: BLE001
        print(f"intake_pm_mail: WARN {type(e).__name__}: {e}", flush=True)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
