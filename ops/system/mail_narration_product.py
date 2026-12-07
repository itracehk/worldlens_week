#!/usr/bin/env python3
"""文稿產品寄 PM（選用｜2026-11-28）。

正本留稿＝`ai_stage_emit --stage narration` 複製至 `audio/archive`＋庫 `narration_archive`（每寫必留）。
本工人**不**接在 emit 後自動跑；人要PM信時單跑即可。
收件：`product_owners.recipients_for("narration")`（pm；負責人不可空缺）。
SMTP：`ops/secrets/notify_smtp.json`。缺 SMTP → WARN；名單空缺 → OwnerVacant（禁 silently skip）。

用法：
  python3 ops/mail_narration_product.py --slug 2026-11-20_celeb-…
  python3 ops/mail_narration_product.py --slug … --dry-run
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

_HORMONE = re.compile(r"^(?:\[[A-Za-z$￥＄]+\])+")
_PAUSE = re.compile(r"\|\d+\s*$")
_KEEP = re.compile(r"〔([^〕]+)〕")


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

    return recipients_for("narration")


def _read(path: Path) -> str:
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8")


def _title_from_desc(text: str) -> str:
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if ln.strip() == "【標題】" and i + 1 < len(lines):
            return lines[i + 1].strip()
    return ""


def _desc_blurb(text: str) -> str:
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if ln.strip() == "【說明】" and i + 1 < len(lines):
            # first non-empty after 【說明】 until blank or 【
            chunk: list[str] = []
            for j in range(i + 1, len(lines)):
                s = lines[j].strip()
                if not s or s.startswith("【"):
                    break
                chunk.append(s)
            return "\n".join(chunk)
    return ""


def _spoken_lines(raw: str) -> list[str]:
    out: list[str] = []
    for ln in raw.splitlines():
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        s = _HORMONE.sub("", s).strip()
        s = _PAUSE.sub("", s).strip()
        # keep-markup → plain for mail readability
        s = _KEEP.sub(r"\1", s)
        if s:
            out.append(s)
    return out


def _resolve_paths(slug: str) -> tuple[Path, Path, Path]:
    from product_run_paths import run_dir  # noqa: WPS433

    run = run_dir(slug)
    narr = run / "audio" / "narration_v2_hormone.txt"
    if not narr.is_file():
        # fallback any narration_*.txt
        cands = sorted((run / "audio").glob("narration_*.txt")) if (run / "audio").is_dir() else []
        narr = cands[0] if cands else narr
    title_p = run / "deliver" / "yt_title_desc.txt"
    readme = run / "README.md"
    return narr, title_p, readme


def build_bodies(slug: str) -> tuple[str, str, str, Path | None, str]:
    """PM 視角：大標＋口播全文（重點）；頭像縮小僅辨識。"""
    from mail_media import portrait_block  # noqa: WPS433
    from product_owners import owner_role_for, role_lens  # noqa: WPS433

    role = owner_role_for("narration")
    narr_p, title_p, readme_p = _resolve_paths(slug)
    raw = _read(narr_p)
    if not raw.strip():
        raise FileNotFoundError(f"缺講稿：{narr_p.parent}/narration_*.txt")
    title_txt = _read(title_p)
    title = _title_from_desc(title_txt)
    if not title:
        for ln in _read(readme_p).splitlines():
            if ln.startswith("# "):
                title = ln[2:].strip()
                break
    if not title:
        title = slug
    blurb = _desc_blurb(title_txt).strip()
    if len(blurb) > 120:
        blurb = blurb[:117] + "…"
    spoken = _spoken_lines(raw)

    stamp = datetime.now(TZ8).strftime("%m-%d %H:%M")
    subj = f"PM｜文稿｜{title}"
    if len(subj) > 90:
        subj = f"PM｜文稿｜{title[:50]}…"

    # 頭像非重點：小圓標即可（預設 96 → 48）
    port_html, port_path, port_cid = portrait_block(slug, px=48)
    plain_lines = [f"給{role.upper()}｜文稿", title]
    if blurb:
        plain_lines.append(f"說明：{blurb}")
    if spoken:
        plain_lines.append("— 口播全文 —")
        plain_lines.extend(spoken)
    else:
        plain_lines.append("（無口播句）")
    plain_lines.extend(
        [
            "下一動：文稿過 → 備資源",
            stamp,
        ]
    )
    plain = "\n".join(plain_lines)

    body_html = "".join(
        f"<p style='margin:0 0 10px;font-size:15px;line-height:1.5'>{escape(x)}</p>"
        for x in spoken
    ) or "<p style='margin:0 0 10px;color:#6b7280'>（無口播句）</p>"
    blurb_html = (
        f"<p style='margin:0 0 10px;color:#4b5563;font-size:13px'>{escape(blurb)}</p>"
        if blurb
        else ""
    )
    html = f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{escape(title)}</title></head>
<body style="margin:0;background:#f3f4f6;font:16px/1.45 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;color:#111">
<div style="max-width:480px;margin:0 auto;padding:16px 12px 28px">
  <div style="background:#fff;border:1px solid #e5e7eb;border-radius:14px;padding:16px">
    <div style="font-size:11px;font-weight:700;color:#3730a3;letter-spacing:.04em">PM · 文稿</div>
    <h1 style="margin:8px 0 8px;font-size:20px;line-height:1.3;font-weight:750">{escape(title)}</h1>
    {port_html}
    {blurb_html}
    {body_html}
    <p style="margin:8px 0 0;font-size:13px;color:#6b7280">下一動：文稿過 → 備資源</p>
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
    attach: Path | None,
    portrait: Path | None,
    portrait_cid: str = "",
) -> None:
    try:
        from mail_gate import require_send_allowed  # noqa: WPS433

        require_send_allowed(who="mail_narration")
    except RuntimeError:
        raise
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(
            f"mail_narration：mail_gate 失敗｜{type(e).__name__}: {e}"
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
    if attach and attach.is_file():
        msg.add_attachment(
            attach.read_bytes(),
            maintype="text",
            subtype="plain",
            filename=attach.name,
        )
    with smtplib.SMTP(host, port, timeout=60) as s:
        s.ehlo()
        s.starttls()
        s.ehlo()
        s.login(user, password)
        s.send_message(msg)


def mail_narration_product(slug: str, *, dry_run: bool = False) -> str:
    slug = (slug or "").strip()
    if not slug:
        return "pm_mail: skip（無 slug）"
    if _skip():
        return "pm_mail: skipped (WORLDENS_SKIP_PM_MAIL)"
    try:
        recipients = _recipients()
    except Exception as e:  # OwnerVacantError 等
        return f"pm_mail: FAIL {type(e).__name__}: {e}"
    subj, plain, html, port, port_cid = build_bodies(slug)
    narr_p, _, _ = _resolve_paths(slug)
    port_note = f"＋大頭 {port.name}" if port else "＋缺大頭"
    if dry_run:
        return f"pm_mail: dry-run → {', '.join(recipients)}｜{subj}｜{port_note}"
    cfg = _smtp_cfg()
    for addr in recipients:
        _send(cfg, addr, subj, plain, html, narr_p, port, port_cid)
    return f"pm_mail: ok → {', '.join(recipients)}｜{subj}｜{port_note}"


def main() -> int:
    ap = argparse.ArgumentParser(description="文稿產品寄 PM")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    try:
        msg = mail_narration_product(args.slug, dry_run=args.dry_run)
        print(msg, flush=True)
        return 0
    except Exception as e:  # noqa: BLE001 — 產線不擋
        print(f"pm_mail: WARN {type(e).__name__}: {e}", flush=True)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
