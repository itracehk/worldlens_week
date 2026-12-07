#!/usr/bin/env python3
"""
上載／客戶通知（通道實作＋CLI 入 log 閘門｜2026-11-21）。

硬｜閘門：
  - CLI／口令 **只** `event_log.append` → `notify_dispatch` 出信
  - **禁**產線工人繞過 log 直呼 `notify()` 寄角色
  - `notify()`／`notify_client_public()`＝出信工人內部通道（由 dispatch 叫）

通道：
  - uploader ← kind=upload（經 log）
  - **發放客戶通知**＝client_public → public_new；email＋TG；僅 public
  - 片子：有 thumb → mail CID＋TG sendPhoto

用法：
  python3 ops/notify_upload.py --run goods/week/<slug> --client-only   # → log → dispatch
  python3 ops/notify_upload.py --run goods/week/<slug> --status fail --reason "…"
  python3 ops/notify_upload.py --run goods/week/<slug> --status ok --dry-run
"""
from __future__ import annotations

import argparse
import json
import re
import smtplib
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

from _paths import SYSTEM, OPS, OUT  # noqa: E402
WS = OPS.parent
from secrets_env import secrets_root  # noqa: E402
SECRETS = secrets_root(OPS)
UPLOAD_LOG = WS / "runs" / "UPLOAD_LOG.md"
HANDOFF = WS / "runs" / "HANDOFF.md"
TZ8 = timezone(timedelta(hours=8))
HANDOFF_SECTION = "## 最近上載"
HANDOFF_KEEP = 10


def _read_text(path: Path) -> str:
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def _run_title(run: Path) -> str:
    path = run / "deliver" / "yt_title_desc.txt"
    if not path.is_file():
        return ""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    for i, line in enumerate(lines):
        if "標題" in line and i + 1 < len(lines):
            return lines[i + 1].strip()
    return ""


def _parse_result(run: Path) -> dict[str, str]:
    flash = OPS / "template" / "FLASH"
    if str(flash) not in sys.path:
        sys.path.insert(0, str(flash))
    from preflight_upload import read_upload_result_kv  # noqa: WPS433

    return read_upload_result_kv(run)


def build_payload(
    run: Path,
    *,
    status: str,
    reason: str = "",
    privacy: str = "",
) -> dict[str, str]:
    from product_run_paths import rel_from_run  # noqa: WPS433

    slug = run.name
    rel = rel_from_run(run)
    result = _parse_result(run)
    vid = result.get("video_id", "")
    priv = privacy or result.get("privacy", "")
    watch = result.get("watch") or (f"https://youtu.be/{vid}" if vid else "")
    studio = result.get("studio") or (
        f"https://studio.youtube.com/video/{vid}/edit" if vid else ""
    )
    now = datetime.now(TZ8).strftime("%Y-%m-%d %H:%M:%S %z")
    title = _run_title(run)
    return {
        "time": now,
        "slug": slug,
        "run": rel,
        "title": title,
        "privacy": priv,
        "video_id": vid,
        "watch": watch,
        "studio": studio,
        "status": status,
        "reason": (reason or "").strip()[:500],
    }


def _status_label(status: str) -> str:
    s = (status or "").strip().lower()
    if s == "ok":
        return "上載OK"
    if s == "fail":
        return "上載FAIL"
    return f"上載{(status or '?').upper()}"


def _esc(s: str) -> str:
    return (
        (s or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _upload_role_tag() -> str:
    """上載短卡主旨／角標＝kind_owner[upload]（現＝pm）。"""
    try:
        from product_owners import owner_role_for  # noqa: WPS433

        return str(owner_role_for("upload") or "pm").upper()
    except Exception:
        return "PM"


def format_subject(p: dict[str, str], *, audience: str = "uploader") -> str:
    title = (p.get("title") or p.get("slug") or "").strip() or "(無標題)"
    if audience == "client":
        return f"新片｜{title}"[:90]
    return f"{_upload_role_tag()}｜{_status_label(p.get('status') or '')}｜{title}"[:90]


def format_text(p: dict[str, str], *, audience: str = "uploader") -> str:
    """角色視角純文：上載短卡（寄 kind_owner[upload]，現＝pm）；client＝標題＋看片。"""
    title = (p.get("title") or p.get("slug") or "").strip() or "(無標題)"
    if audience == "client":
        lines = [title]
        if p.get("watch"):
            lines.append(p["watch"])
        return "\n".join(lines)
    priv = (p.get("privacy") or "").strip() or "—"
    vid = (p.get("video_id") or "").strip()
    lines = [
        f"{_upload_role_tag()}｜{_status_label(p.get('status') or '')}",
        title,
        f"{priv}" + (f"｜{vid}" if vid else ""),
    ]
    if p.get("studio"):
        lines.append(p["studio"])
    elif p.get("watch"):
        lines.append(p["watch"])
    if p.get("reason"):
        lines.append(f"因：{p['reason'][:120]}")
    return "\n".join(lines)


def format_html(
    p: dict[str, str], *, cover_html: str = "", audience: str = "uploader"
) -> str:
    """角色視角 HTML：uploader＝狀態／Studio／封面；client＝封面／標題／看片。"""
    ok = (p.get("status") or "").strip().lower() == "ok"
    title = (p.get("title") or p.get("slug") or "").strip() or "(無標題)"
    watch = (p.get("watch") or "").strip()
    studio = (p.get("studio") or "").strip()
    reason = (p.get("reason") or "").strip()
    accent = "#1a7f4b" if ok else "#b42318"
    btn = (
        "display:inline-block;padding:10px 14px;border-radius:8px;"
        "text-decoration:none;font-weight:600;font-size:14px;margin:0 6px 6px 0;"
    )
    if audience == "client":
        link = (
            f'<a href="{_esc(watch)}" style="{btn}background:#111;color:#fff">看片</a>'
            if watch
            else '<span style="color:#9ca3af">（無連結）</span>'
        )
        return f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{_esc(title)}</title></head>
<body style="margin:0;background:#f3f4f6;font:16px/1.45 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;color:#111">
<div style="max-width:400px;margin:0 auto;padding:16px 12px 28px">
  <div style="background:#fff;border:1px solid #e5e7eb;border-radius:14px;padding:16px;overflow:hidden">
    <div style="font-size:11px;font-weight:700;color:#374151">CLIENT · 新片</div>
    <h1 style="margin:8px 0 10px;font-size:20px;line-height:1.3;font-weight:750">{_esc(title)}</h1>
    <div style="margin:0 0 4px">{link}</div>
    {cover_html}
  </div>
</div>
</body></html>"""

    label = _status_label(p.get("status") or "")
    badge_bg = "#e8f6ee" if ok else "#fdecea"
    priv = (p.get("privacy") or "").strip() or "—"
    vid = (p.get("video_id") or "").strip()
    links = []
    if studio:
        links.append(
            f'<a href="{_esc(studio)}" style="{btn}background:#111;color:#fff">Studio</a>'
        )
    if watch:
        links.append(
            f'<a href="{_esc(watch)}" style="{btn}background:{accent};color:#fff">看片</a>'
        )
    meta = _esc(priv) + (f" · <code style=\"font-size:12px\">{_esc(vid)}</code>" if vid else "")
    reason_block = ""
    if reason:
        reason_block = (
            f'<p style="margin:10px 0 0;color:#9a3412;font-size:13px">'
            f"因：{_esc(reason[:160])}</p>"
        )
    return f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{_esc(label)}</title></head>
<body style="margin:0;background:#f3f4f6;font:16px/1.45 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;color:#111">
<div style="max-width:400px;margin:0 auto;padding:16px 12px 28px">
  <div style="background:#fff;border:1px solid #e5e7eb;border-radius:14px;padding:16px;overflow:hidden">
    <div style="display:inline-block;padding:3px 8px;border-radius:999px;background:{badge_bg};color:{accent};font-size:11px;font-weight:700">{_esc(_upload_role_tag())} · {_esc(label)}</div>
    <h1 style="margin:8px 0 6px;font-size:18px;line-height:1.3;font-weight:750">{_esc(title)}</h1>
    <p style="margin:0 0 8px;color:#4b5563;font-size:13px">{meta}</p>
    <div style="margin:0 0 4px">{''.join(links) or '<span style="color:#9ca3af">（無連結）</span>'}</div>
    {reason_block}
    {cover_html}
  </div>
</div>
</body></html>"""


def channel_log(p: dict[str, str], *, dry_run: bool) -> str:
    """通道 1：runs/UPLOAD_LOG.md + HANDOFF ## 最近上載"""
    bullet = (
        f"- `{p['time']}`｜**{p['status']}**｜{p['title'] or p['slug']}｜"
        f"`{p['video_id'] or 'n/a'}`｜{p['privacy'] or 'n/a'}"
        + (f"｜{p['watch']}" if p["watch"] else "")
        + (f"｜{p['reason']}" if p["reason"] else "")
    )
    if dry_run:
        return f"log: would append UPLOAD_LOG + HANDOFF\n  {bullet}"

    UPLOAD_LOG.parent.mkdir(parents=True, exist_ok=True)
    if not UPLOAD_LOG.is_file():
        UPLOAD_LOG.write_text(
            "# Worldlens 上載日誌\n\n"
            "> Mini／本機 `notify_upload` 自動 append；勿放 secrets。\n\n",
            encoding="utf-8",
        )
    with UPLOAD_LOG.open("a", encoding="utf-8") as f:
        f.write(bullet + "\n")

    _update_handoff(bullet)
    return f"log: ok → {UPLOAD_LOG.relative_to(WS)}"


def _update_handoff(bullet: str) -> None:
    """維護 HANDOFF ## 最近上載（最近 HANDOFF_KEEP 筆）。"""
    text = _read_text(HANDOFF)
    if not text.strip():
        # 無 HANDOFF 不硬建整份；只跳過
        return

    block_re = re.compile(
        rf"(^{re.escape(HANDOFF_SECTION)}\s*\n)(.*?)(?=^## |\Z)",
        re.MULTILINE | re.DOTALL,
    )
    m = block_re.search(text)
    if m:
        body = m.group(2)
        old_lines = [
            ln for ln in body.splitlines() if ln.strip().startswith("- ")
        ]
        new_lines = [bullet] + old_lines
        new_lines = new_lines[:HANDOFF_KEEP]
        new_body = (
            "\n".join(new_lines)
            + "\n\n（完整＝`runs/UPLOAD_LOG.md`）\n\n"
        )
        text = text[: m.start()] + m.group(1) + new_body + text[m.end() :]
    else:
        # 插在文末
        text = text.rstrip() + (
            f"\n\n{HANDOFF_SECTION}\n\n{bullet}\n\n"
            "（完整＝`runs/UPLOAD_LOG.md`）\n"
        )
    HANDOFF.write_text(text, encoding="utf-8")


def _cover_for_payload(p: dict[str, str]) -> tuple[str, Path | None, str]:
    from _paths import setup; setup()
    from mail_media import cover_block  # noqa: WPS433

    slug = (p.get("slug") or "").strip()
    if not slug:
        return "", None, ""
    return cover_block(slug)


def _smtp_send(
    recipients: list[str],
    p: dict[str, str],
    *,
    dry_run: bool,
    label: str,
    audience: str = "uploader",
) -> str:
    smtp_p = SECRETS / "notify_smtp.json"
    if not smtp_p.is_file():
        return f"{label}: skip（缺 ops/secrets/notify_smtp.json）"
    try:
        cfg = json.loads(smtp_p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return f"{label}: skip（notify_smtp.json 非 JSON）"

    host = str(cfg.get("host") or "").strip()
    port = int(cfg.get("port") or 587)
    user = str(cfg.get("user") or "").strip()
    password = str(cfg.get("pass") or cfg.get("password") or "")
    from_addr = str(cfg.get("from") or user).strip()
    from_name = str(cfg.get("from_name") or "國際視野").strip() or "國際視野"
    if not host or not user or not password or not from_addr:
        return f"{label}: skip（smtp 缺 host/user/pass/from）"

    # 外寄閘：只有發信管家可開
    from _paths import setup; setup()
    try:
        from mail_gate import require_send_allowed  # noqa: WPS433

        require_send_allowed(who="notify_upload")
    except Exception as e:  # noqa: BLE001
        return f"{label}: FAIL gate {type(e).__name__}: {e}"

    # 收件必有角色：upload→kind_owner（現 pm）；public_new→client
    try:
        from product_owners import owner_role_for  # noqa: WPS433

        kind = "public_new" if audience == "client" else "upload"
        owner_role_for(kind)
    except Exception as e:  # noqa: BLE001
        return f"{label}: FAIL role {type(e).__name__}: {e}"

    cover_html, cover_path, cover_cid = _cover_for_payload(p)
    subject = format_subject(p, audience=audience)
    plain = format_text(p, audience=audience)
    if audience != "client":
        plain = plain + ("\n封面：有" if cover_path else "\n封面：缺")
    html_body = format_html(p, cover_html=cover_html, audience=audience)
    to_joined = ", ".join(recipients)
    cover_note = f"＋封面 {cover_path.name}" if cover_path else "＋缺封面"
    if dry_run:
        return (
            f"{label}: would send → {to_joined} "
            f"audience={audience} subject={subject!r}｜{cover_note}"
        )

    from _paths import setup; setup()
    from mail_media import attach_related_image  # noqa: WPS433

    ok: list[str] = []
    errs: list[str] = []
    try:
        with smtplib.SMTP(host, port, timeout=30) as s:
            s.ehlo()
            if port != 25:
                s.starttls()
                s.ehlo()
            s.login(user, password)
            for to_addr in recipients:
                msg = EmailMessage()
                msg["Subject"] = subject
                msg["From"] = formataddr((from_name, from_addr))
                msg["To"] = to_addr
                msg.set_content(plain)
                msg.add_alternative(html_body, subtype="html")
                if cover_path is not None and cover_cid:
                    attach_related_image(msg, cover_path, cover_cid)
                try:
                    s.send_message(msg)
                    ok.append(to_addr)
                except Exception as e:  # noqa: BLE001
                    errs.append(f"{to_addr}:{type(e).__name__}")
    except Exception as e:  # noqa: BLE001
        return f"{label}: FAIL {type(e).__name__}: {e}"
    if ok and not errs:
        return f"{label}: ok → {', '.join(ok)}｜{cover_note}"
    if ok and errs:
        return f"{label}: partial ok → {', '.join(ok)}；FAIL {', '.join(errs)}｜{cover_note}"
    return f"{label}: FAIL {', '.join(errs) or 'unknown'}"


def channel_mail(p: dict[str, str], *, dry_run: bool) -> str:
    """上載 mail → kind_owner[upload]（現＝pm｜ok＋fail）。"""
    from _paths import setup; setup()
    try:
        from product_owners import recipients_for  # noqa: WPS433

        recipients = recipients_for("upload")
    except Exception as e:  # noqa: BLE001
        return f"mail_upload: FAIL owners {type(e).__name__}: {e}"
    return _smtp_send(
        recipients, p, dry_run=dry_run, label="mail_upload", audience="uploader"
    )


def channel_mail_client(p: dict[str, str], *, dry_run: bool) -> str:
    """client email；僅新片 public；內容＝觀眾視角（標題＋封面＋看片）。"""
    status = (p.get("status") or "").strip().lower()
    priv = (p.get("privacy") or "").strip().lower()
    if status != "ok":
        return "mail_client: skip（非 ok｜client 不收失敗）"
    if priv != "public":
        return f"mail_client: skip（privacy={priv or '—'}｜client 只收 public）"
    from _paths import setup; setup()
    try:
        from product_owners import recipients_for  # noqa: WPS433

        recipients = recipients_for("public_new")
    except Exception as e:  # noqa: BLE001
        return f"mail_client: FAIL owners {type(e).__name__}: {e}"
    if not recipients:
        return "mail_client: FAIL roles.client.emails 空｜client 不可 silently skip"
    return _smtp_send(
        recipients, p, dry_run=dry_run, label="mail_client", audience="client"
    )


def _tg_curl_ok(raw: str, rc: int) -> bool:
    return rc == 0 and '"ok":true' in raw.replace(" ", "")


def channel_telegram(p: dict[str, str], *, dry_run: bool) -> str:
    """TG＝client（與 mail_lists.client 同角色）：只收新片 public；有封面→sendPhoto。"""
    status = (p.get("status") or "").strip().lower()
    priv = (p.get("privacy") or "").strip().lower()
    if status != "ok":
        return "telegram: skip（非 ok｜TG＝client 不收失敗）"
    if priv != "public":
        return f"telegram: skip（privacy={priv or '—'}｜TG＝client 只收 public）"

    tok_p = SECRETS / "telegram_bot_token"
    chat_p = SECRETS / "telegram_chat_id"
    if not tok_p.is_file() or not chat_p.is_file():
        return "telegram: skip（缺 telegram_bot_token／telegram_chat_id）"
    token = tok_p.read_text(encoding="utf-8").strip().splitlines()[0].strip()
    chat_id = chat_p.read_text(encoding="utf-8").strip().splitlines()[0].strip()
    if not token or not chat_id:
        return "telegram: skip（token／chat_id 空白）"
    text = format_text(p, audience="client")
    _, cover_path, _ = _cover_for_payload(p)
    cover_note = f"＋封面 {cover_path.name}" if cover_path else "＋缺封面"
    if dry_run:
        return f"telegram: would send → chat_id={chat_id}｜{cover_note}"

    # 有封面優先 curl sendPhoto（multipart；Python urllib 易踩 SSL）
    if cover_path is not None and cover_path.is_file():
        url = f"https://api.telegram.org/bot{token}/sendPhoto"
        try:
            cp = subprocess.run(
                [
                    "curl",
                    "-fsS",
                    "--max-time",
                    "30",
                    "-X",
                    "POST",
                    url,
                    "-F",
                    f"chat_id={chat_id}",
                    "-F",
                    f"caption={text[:1024]}",
                    "-F",
                    f"photo=@{cover_path}",
                ],
                capture_output=True,
                text=True,
                timeout=35,
                check=False,
            )
            raw = (cp.stdout or "") + (cp.stderr or "")
            if _tg_curl_ok(raw, cp.returncode):
                return f"telegram: ok (sendPhoto)｜{cover_note}"
            # 圖失敗再降級純文
            photo_err = f"sendPhoto rc={cp.returncode} body={raw[:120]}"
        except Exception as e:  # noqa: BLE001
            photo_err = f"sendPhoto {type(e).__name__}: {e}"
    else:
        photo_err = "no cover"

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = urllib.parse.urlencode(
        {"chat_id": chat_id, "text": text, "disable_web_page_preview": "1"}
    ).encode()
    req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        ok = '"ok":true' in raw.replace(" ", "")
        if ok:
            return f"telegram: ok (text｜{photo_err})｜{cover_note}"
        return f"telegram: FAIL body={raw[:200]}"
    except Exception as e:  # noqa: BLE001
        # MBP Python 常遇公司代理／缺 CA → SSL 失敗；curl 吃系統憑證可過
        if "CERTIFICATE" in str(e).upper() or "SSL" in type(e).__name__.upper():
            try:
                cp = subprocess.run(
                    [
                        "curl",
                        "-fsS",
                        "--max-time",
                        "20",
                        "-X",
                        "POST",
                        url,
                        "--data-urlencode",
                        f"chat_id={chat_id}",
                        "--data-urlencode",
                        f"text={text}",
                        "--data-urlencode",
                        "disable_web_page_preview=1",
                    ],
                    capture_output=True,
                    text=True,
                    timeout=25,
                    check=False,
                )
                raw = (cp.stdout or "") + (cp.stderr or "")
                if _tg_curl_ok(raw, cp.returncode):
                    return f"telegram: ok (curl text｜{photo_err})｜{cover_note}"
                return f"telegram: FAIL curl rc={cp.returncode} body={raw[:200]}"
            except Exception as e2:  # noqa: BLE001
                return f"telegram: FAIL {type(e).__name__}: {e}｜curl {type(e2).__name__}: {e2}"
        return f"telegram: FAIL {type(e).__name__}: {e}"


def notify_client_public(p: dict[str, str], *, dry_run: bool = False) -> list[str]:
    """發放客戶通知（硬）：一次跑齊 email＋TG；缺一不可拆成只發一邊的預設路徑。

    條件：status=ok 且 privacy=public；否則兩渠道皆 skip。
    """
    lines = [
        channel_mail_client(p, dry_run=dry_run),
        channel_telegram(p, dry_run=dry_run),
    ]
    for line in lines:
        print(f"[notify_client] {line}", flush=True)
    return lines


def channel_webhook(p: dict[str, str], *, dry_run: bool) -> str:
    wh_p = SECRETS / "notify_webhook_url"
    if not wh_p.is_file():
        return "webhook: skip（缺 ops/secrets/notify_webhook_url）"
    url = wh_p.read_text(encoding="utf-8").strip().splitlines()[0].strip()
    if not url or url.startswith("#"):
        return "webhook: skip（url 空白）"
    if dry_run:
        return f"webhook: would POST → {url[:60]}…"
    body = json.dumps(p, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            code = getattr(resp, "status", 200)
        return f"webhook: ok HTTP {code}"
    except urllib.error.HTTPError as e:
        return f"webhook: FAIL HTTP {e.code}"
    except Exception as e:  # noqa: BLE001
        return f"webhook: FAIL {type(e).__name__}: {e}"


def notify(
    run: Path,
    *,
    status: str,
    reason: str = "",
    privacy: str = "",
    dry_run: bool = False,
    client_only: bool = False,
) -> list[str]:
    p = build_payload(run, status=status, reason=reason, privacy=privacy)
    if client_only:
        return notify_client_public(p, dry_run=dry_run)
    results = [
        channel_log(p, dry_run=dry_run),
        channel_mail(p, dry_run=dry_run),
        *notify_client_public(p, dry_run=dry_run),
        channel_webhook(p, dry_run=dry_run),
    ]
    for line in results:
        # client 兩行已由 notify_client_public 印過
        if line.startswith("mail_client:") or line.startswith("telegram:"):
            continue
        print(f"[notify_upload] {line}", flush=True)
    return results


def main() -> None:
    ap = argparse.ArgumentParser(
        description="上載／客戶通知｜CLI 只入 event_log 再 dispatch（閘門）"
    )
    ap.add_argument("--run", required=True, type=Path, help="goods/week/<slug>（舊 runs/ 仍可）")
    ap.add_argument(
        "--status",
        choices=("ok", "fail"),
        default="ok",
        help="ok＝上載成功；fail＝產片／上載失敗",
    )
    ap.add_argument("--reason", default="", help="失敗原因一行")
    ap.add_argument("--privacy", default="", help="覆蓋 privacy（可選）")
    ap.add_argument("--dry-run", action="store_true", help="入 log 但不出信")
    ap.add_argument(
        "--client-only",
        action="store_true",
        help="發放客戶通知：action=client_public → log → dispatch",
    )
    ap.add_argument(
        "--force",
        action="store_true",
        help="與正式發送相同（別名；煙測用，不上片）",
    )
    ap.add_argument(
        "--direct",
        action="store_true",
        help="危：繞過 log 直寄（僅緊急；預設禁）",
    )
    args = ap.parse_args()
    run = args.run
    if not run.is_absolute():
        run = (WS / run).resolve()
    if not run.is_dir():
        raise SystemExit(f"缺 run 目錄: {run}")
    _ = args.force

    if args.direct:
        print(
            "[notify_upload] 拒｜--direct 已廢｜工序只入 log；"
            "外寄：python3 ops/notify_steward.py --send --event-id <id>",
            flush=True,
        )
        raise SystemExit(2)

    # 閘門：只寫 log；外寄唯發信管家
    if str(OPS) not in sys.path:
        from _paths import setup; setup()
    from catalog_report_emit import emit as record_emit  # noqa: WPS433

    slug = run.name
    if args.client_only:
        action = "client_public"
    elif args.status == "fail":
        action = "upload_failed"
    else:
        action = "uploaded"
    note = (args.reason or "").strip()
    if args.privacy:
        note = (note + f"｜privacy={args.privacy}").strip("｜")
    p = build_payload(
        run, status=args.status, reason=args.reason, privacy=args.privacy
    )
    record_emit(
        host="CLI",
        action=action,
        slug=slug,
        note=note,
        payload={"notify_upload": p},
        notify=True,
        refresh=False,
    )
    print(
        "[notify_upload] routed→event_log｜外寄請：python3 ops/notify_steward.py --send --event-id <id>",
        flush=True,
    )


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001 — CLI 也不拖垮呼叫端
        print(f"[notify_upload] FATAL {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(0)
