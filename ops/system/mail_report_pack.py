#!/usr/bin/env python3
"""報表寄信工人（精簡｜2026-11-26）。

  - pm／pjm：各用本角專屬看板（PRODUCT_STATUS／PIPELINE_STATUS）
  - --change：產線 DB 通知一屏（窄角）

已廢：分眾全景 HTML、投資人快覽、管理者包；不併入其他報表。

收件正本（會變動）：`runs/OPS_CATALOG.json` → `roles`／`mail_lists`
用法：
  python3 ops/mail_report_pack.py --audience pm --html-file reports/PRODUCT_STATUS.html
  python3 ops/mail_report_pack.py --audience pjm --html-file reports/PIPELINE_STATUS.html
"""
from __future__ import annotations

import argparse
import json
import smtplib
import sys
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

TZ8 = timezone(timedelta(hours=8))

from _paths import SYSTEM, OPS, OUT  # noqa: E402
from secrets_env import secrets_root  # noqa: E402
SECRETS = secrets_root(OPS)
REPORTS = OUT / "reports"

from _paths import setup; setup()

# 角色 →（主旨短標, 正文 html 檔名, 附件檔名…）
# all＝桌面全景「勿塞寄信包」→ 廣播時略過
def _is_week_out() -> bool:
    return (OUT / "ops" / "template" / "WEEK" / "WEEK_CATALOG.json").is_file()


def _lifecycle_http_path() -> str:
    return "week/LIFECYCLE.html" if _is_week_out() else "flash/LIFECYCLE.html"


def _report_body_path(name: str) -> Path:
    if name in ("flash/LIFECYCLE.html", "week/LIFECYCLE.html", "LIFECYCLE.html"):
        pkg = "WEEK" if name.startswith("week/") or _is_week_out() else "FLASH"
        sys.path.insert(0, str(OUT / "ops" / "template" / pkg))
        from flash_reports_layout import LIFECYCLE_HTML  # noqa: WPS433

        return LIFECYCLE_HTML
    p = REPORTS / name
    for prefix, pkg in (("week/", "WEEK"), ("flash/", "FLASH")):
        if name.startswith(prefix):
            inner = name[len(prefix) :]
            fr = OUT / "ops" / "template" / pkg / "reports" / inner
            if fr.is_file():
                return fr
    return p


_LIFECYCLE_HTTP = _lifecycle_http_path()
ROLE_PACK: dict[str, tuple[str, str, tuple[str, ...]]] = {
    "pm": ("影片列表", _LIFECYCLE_HTTP, (_LIFECYCLE_HTTP,)),
    "pjm": ("OPS控制台", "OPS_CONSOLE.html", ("OPS_CONSOLE.html",)),
}
SKIP_MAIL_ROLES: frozenset[str] = frozenset()
# 產線一屏（--change）可寄的窄角
CHANGE_CARD_ROLES = frozenset({"pm", "pjm"})
AUDIENCE_CHOICES = ("pm", "pjm")
REMOVED_AUDIENCES = frozenset(
    {
        "client",
        "investor",
        "admin",
        "ceo",
        "cfo",
        "cio",
        "cto",
        "producer",
        "uploader",
        "both",
        "all",
    }
)


def _smtp_cfg() -> dict:
    smtp_p = SECRETS / "notify_smtp.json"
    if not smtp_p.is_file():
        raise SystemExit("缺 ops/secrets/notify_smtp.json")
    return json.loads(smtp_p.read_text(encoding="utf-8"))


def _load_recipients() -> dict[str, list[str]]:
    from flash_manifest import get_mail_lists  # noqa: WPS433

    return get_mail_lists()


def _attach(msg: EmailMessage, path: Path) -> None:
    msg.add_attachment(
        path.read_bytes(),
        maintype="text",
        subtype="html",
        filename=path.name,
    )


def _esc(s: str) -> str:
    return (
        (s or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _ops_snapshot() -> dict[str, str]:
    """通知一屏要點：queue／集數／肖像／下一動（讀 DB，禁廣掃）。"""
    try:
        from flash_manifest import load_catalog  # noqa: WPS433

        cat = load_catalog()
    except Exception:
        return {
            "queue": "—",
            "episodes": "—",
            "portraits": "—",
            "next": "見 runs/HANDOFF.md",
        }
    q = cat.get("queue") if isinstance(cat.get("queue"), list) else []
    items = cat.get("items") if isinstance(cat.get("items"), dict) else {}
    ports = cat.get("portraits") if isinstance(cat.get("portraits"), dict) else {}
    n_q = len(q)
    if n_q == 0:
        nxt = "MBP「選題」｜或「開全自動｜＜時刻＞」"
    else:
        nxt = f"Mini「製片」→「上載」（queue={n_q}）"
    return {
        "queue": str(n_q),
        "episodes": str(len(items)),
        "portraits": str(len(ports)),
        "next": nxt,
    }


_FIRE_CAT_ZH = {
    "queue_blocked": "佇列阻塞",
    "youtube_api": "YouTube API／配額",
    "agent_fail": "無頭寫作失敗",
    "openart_credits": "OpenArt 額度",
    "queue_stuck": "佇列卡住",
    "intake_blocked": "入庫未齊",
    "produce_blocked": "產線卡關",
}


def _slug_deliver_ops(slug: str) -> dict[str, str]:
    """火警／人手收尾：封面 path、Studio、片狀態（禁廣掃）。"""
    out: dict[str, str] = {}
    if not slug:
        return out
    try:
        from flash_manifest import effective_youtube, get_item, rel_uri  # noqa: WPS433
        from product_run_paths import run_dir  # noqa: WPS433

        it = get_item(slug) or {}
        yt = effective_youtube(it)
        run = run_dir(slug)
        thumb = run / "deliver" / "thumb.jpg"
        cover = run / "deliver" / "cover_preview_topic.png"
        vert = run / "deliver" / "yt_upload_vertical.mp4"
        if thumb.is_file():
            out["thumb_path"] = rel_uri(thumb)
        if cover.is_file():
            out["cover_preview_path"] = rel_uri(cover)
        if vert.is_file():
            out["vertical_path"] = rel_uri(vert)
        vid = str(yt.get("video_id") or "").strip()
        if vid:
            out["video_id"] = vid
            out["watch"] = str(yt.get("watch_uri") or f"https://youtu.be/{vid}")
            out["studio"] = str(
                yt.get("studio_uri") or f"https://studio.youtube.com/video/{vid}/edit"
            )
        priv = str(yt.get("privacy") or "").strip()
        if priv:
            out["privacy"] = priv
        ts = str(yt.get("thumb_status") or "").strip()
        if ts:
            out["thumb_status"] = ts
        err = str(it.get("last_error") or "").strip()
        if err:
            out["last_error"] = err[:200]
    except Exception:
        pass
    return out


def _fire_alarm_summary(change: str, note_tail: str) -> tuple[str, str, str]:
    """回傳 (短標, 人話原因, 建議下一動)。"""
    raw = f"{change} {note_tail}".lower()
    if "quota" in raw or "配額" in raw:
        reason = "YouTube API 日配額用盡（常見＝自動上封面 thumbnails.set）"
        nxt = "片若已 public：Studio 手動上 cover｜或隔日「影片上封面 --thumb-only」"
    elif "queue_blocked" in raw or "queue_failed" in raw:
        reason = "出版佇列收尾失敗（可能片已上、封面未上）"
        nxt = "先開 Studio 確認 public；本機 thumb.jpg 可手動上"
    elif "openart" in raw:
        reason = "OpenArt 額度或肖像未齊"
        nxt = "補 credits 或換庫內肖像後「影片備資源」"
    else:
        reason = note_tail[:160] if note_tail else "見細節"
        nxt = "見 runs/event_log；勿盲目重跑全自動"
    headline = "產線火警"
    return headline, reason, nxt


def _db_change_bodies(
    change: str, stamp: str, *, slug: str = "", role: str = "admin"
) -> tuple[str, str, str, Path | None, str]:
    """產線／ops 通知一屏：要點先；有 slug 嵌大頭；禁空白一行卡。主旨＝角色碼｜…"""
    from mail_media import portrait_block  # noqa: WPS433

    try:
        from product_owners import role_subject_tag  # noqa: WPS433

        tag = role_subject_tag(role)
    except Exception:  # noqa: BLE001
        tag = str(role or "ADMIN").upper()
    report_name = {
        "admin": "ADMIN.html",
        "producer": "ADMIN.html",
        "uploader": "ADMIN.html",
        "pm": "PM.html",
        "pjm": "PjM.html",
    }.get((role or "").strip().lower(), f"{tag}.html")

    ch = (change or "").strip() or "—"
    slug = (slug or "").strip()
    snap = _ops_snapshot()
    bits = [b.strip() for b in ch.split("｜") if b.strip()]
    detail = bits[-1] if len(bits) >= 2 else ch
    action = bits[0] if bits else ch
    is_fire = "fire_alarm" in action or "fire_alarm" in ch or "火警" in detail

    port_html = ""
    port_path: Path | None = None
    port_cid = ""
    port_note = "無 slug"
    if slug:
        port_html, port_path, port_cid = portrait_block(slug)
        port_note = f"大頭 {port_path.name}" if port_path else "缺大頭"

    deliver = _slug_deliver_ops(slug) if slug else {}
    is_steward = "steward/" in ch or ch.startswith("steward")
    if is_fire:
        title = "🚨 產線火警"
        _, reason, fire_next = _fire_alarm_summary(ch, detail)
        if deliver.get("privacy") == "public" and deliver.get("video_id"):
            reason = "片已 public，但自動出版收尾失敗（常見＝封面 API 配額滿）"
            fire_next = (
                "你已手動上封面→口令「人眼看過封面 pass」鎖定；"
                "或更新庫 thumb_status=studio_manual"
            )
        pub = deliver.get("privacy", "")
        vid = deliver.get("video_id", "")
        pub_bit = f"｜片已{pub}" if pub else ""
        vid_bit = f"｜{vid}" if vid else ""
        subj = f"{tag}｜🚨火警{pub_bit}{vid_bit}｜{slug[-40:] if slug else stamp}｜{stamp}"
        ops_lines = []
        if deliver.get("thumb_path"):
            ops_lines.append(f"封面 thumb：{deliver['thumb_path']}")
        if deliver.get("cover_preview_path"):
            ops_lines.append(f"預覽 cover：{deliver['cover_preview_path']}")
        if deliver.get("studio"):
            ops_lines.append(f"Studio：{deliver['studio']}")
        if deliver.get("watch"):
            ops_lines.append(f"Watch：{deliver['watch']}")
        if deliver.get("thumb_status"):
            ops_lines.append(f"封面狀態：{deliver['thumb_status']}")
        ops_blk = "\n".join(ops_lines)
        plain = "\n".join(
            [
                subj,
                "",
                f"⚠ {reason}",
                "",
                f"集：{slug or '—'}",
                ops_blk or "（無 slug／缺 deliver）",
                "",
                f"建議：{fire_next}",
                f"queue={snap['queue']}｜集={snap['episodes']}｜頭={snap['portraits']}",
                f"產線看板：reports/{report_name}",
            ]
        )
        ops_html = "".join(
            f'<p style="margin:0 0 6px;font-size:14px">{_esc(ln)}</p>'
            for ln in ops_lines
        )
        html_body = f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{_esc(subj)}</title></head>
<body style="margin:0;background:#fef2f2;font:16px/1.45 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;color:#111">
<div style="max-width:440px;margin:0 auto;padding:16px 12px 28px">
  <div style="background:#fff;border:3px solid #dc2626;border-radius:14px;padding:16px;overflow:hidden">
    <div style="display:inline-block;padding:4px 10px;border-radius:999px;background:#dc2626;color:#fff;font-size:12px;font-weight:800">🚨 {_esc(tag)} · 產線火警</div>
    <h1 style="margin:10px 0 8px;font-size:22px;line-height:1.25;font-weight:800;color:#b91c1c">{_esc(reason)}</h1>
    <p style="margin:0 0 8px;font-size:15px"><b>集</b> <code>{_esc(slug or '—')}</code></p>
    <div style="margin:0 0 12px;padding:10px 12px;background:#f9fafb;border-radius:10px;border:1px solid #e5e7eb">
      {ops_html or '<p style="margin:0;font-size:14px;color:#6b7280">無 deliver 路徑</p>'}
    </div>
    <p style="margin:0 0 10px;font-size:14px;line-height:1.5"><b style="color:#b45309">建議</b> {_esc(fire_next)}</p>
    <p style="margin:0 0 8px;font-size:13px;color:#6b7280">queue {_esc(snap['queue'])} · 集 {_esc(snap['episodes'])} · 頭 {_esc(snap['portraits'])}</p>
    <p style="margin:0;font-size:12px;color:#9ca3af">{_esc(stamp)}</p>
    {port_html}
  </div>
</div>
</body></html>"""
        return subj, plain, html_body, port_path, port_cid

    title = "更新完成" if is_steward else ("產線改動" if slug else "DB／ops 改動")
    subj_core = ch if len(ch) <= 72 else ch[:69] + "…"
    subj = f"{tag}｜{subj_core}｜{stamp}"

    plain = "\n".join(
        [
            f"{tag}｜{title}｜{stamp}",
            f"動作：{action}",
            f"細節：{detail}",
            f"queue={snap['queue']}｜集={snap['episodes']}｜頭={snap['portraits']}",
            f"下一動：{snap['next']}",
            f"全景：reports/PROJECT_RESOURCES.md｜{report_name}",
            f"圖：{port_note}",
        ]
    )
    html_body = f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{_esc(tag)}｜{_esc(title)}</title></head>
<body style="margin:0;background:#f3f4f6;font:16px/1.45 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;color:#111">
<div style="max-width:420px;margin:0 auto;padding:16px 12px 28px">
  <div style="background:#fff;border:1px solid #e5e7eb;border-radius:14px;padding:16px;overflow:hidden">
    <div style="display:inline-block;padding:3px 8px;border-radius:999px;background:#eff6ff;color:#1d4ed8;font-size:11px;font-weight:700">{_esc(tag)} · {_esc(title)}</div>
    <h1 style="margin:8px 0 6px;font-size:20px;line-height:1.3;font-weight:750">{_esc(action)}</h1>
    <p style="margin:0 0 8px;font-size:15px;line-height:1.45"><b>細節</b> {_esc(detail)}</p>
    <p style="margin:0 0 4px;font-size:14px">
      <b>queue</b> {_esc(snap['queue'])}
      　<b>集</b> {_esc(snap['episodes'])}
      　<b>頭</b> {_esc(snap['portraits'])}
    </p>
    <p style="margin:0 0 10px;font-size:13px;color:#6b7280">下一動：{_esc(snap['next'])}</p>
    <p style="margin:0 0 8px;font-size:13px">
      全景：<code style="font-size:12px">reports/PROJECT_RESOURCES.md</code>
       · <code style="font-size:12px">reports/{_esc(report_name)}</code>
    </p>
    <p style="margin:0;font-size:12px;color:#9ca3af">{_esc(stamp)}</p>
    {port_html}
  </div>
</div>
</body></html>"""
    return subj, plain, html_body, port_path, port_cid


def send_audience_link_mail(
    *,
    audience: str,
    url: str,
    note: str = "",
    dry_run: bool = False,
) -> str:
    """PM／PjM 看板｜手機友善：一句＋連結（禁整页 HTML 正文）。"""
    aud = (audience or "pjm").strip().lower()
    if aud not in AUDIENCE_CHOICES:
        raise ValueError(f"audience={audience}")
    link = (url or "").strip()
    if not link:
        raise RuntimeError("缺分享連結")
    if dry_run:
        return f"dry-run link mail｜{aud}｜{len(link)}"
    cfg = _smtp_cfg()
    role_mail = _role_emails()
    stamp = datetime.now(TZ8).strftime("%Y-%m-%d %H:%M")
    label = ROLE_PACK.get(aud, ("產線", "", ()))[0]
    try:
        from product_owners import role_subject_tag  # noqa: WPS433

        tag = role_subject_tag(aud)
    except Exception:  # noqa: BLE001
        tag = "PjM" if aud == "pjm" else "PM"
    btn = "開產品看板" if aud == "pm" else "開產線看板"
    default_one = "產品現況" if aud == "pm" else "產線現況"
    one = (note or default_one).strip()[:320]
    subj = f"{tag}｜{label}｜{stamp}"
    plain = "\n".join(
        [
            subj,
            one,
            "",
            f"看板（手機請點）：{link}",
        ]
    )
    html_body = f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{_esc(subj)}</title></head>
<body style="margin:0;background:#f3f4f6;font:17px/1.5 -apple-system,BlinkMacSystemFont,sans-serif;color:#111">
<div style="max-width:420px;margin:0 auto;padding:20px 14px 32px">
  <p style="margin:0 0 14px;font-size:17px;line-height:1.45">{_esc(one)}</p>
  <p style="margin:0 0 8px"><a href="{_esc(link)}"
  style="display:block;text-align:center;padding:14px 16px;background:#1d4ed8;color:#fff;
  text-decoration:none;border-radius:12px;font-weight:700;font-size:17px">{_esc(btn)}</a></p>
  <p style="margin:8px 0 0;font-size:13px;word-break:break-all;color:#6b7280">{_esc(link)}</p>
  <p style="margin:12px 0 0;font-size:12px;color:#9ca3af">{_esc(stamp)}</p>
</div>
</body></html>"""
    addrs = list(role_mail.get(aud) or [])
    if not addrs:
        raise RuntimeError(f"無收件人｜audience={aud}")
    for addr in addrs:
        _send(
            cfg=cfg,
            to_addr=addr,
            subject=subj,
            plain=plain,
            html_body=html_body,
            attachments=[],
        )
    return f"mail link｜{aud}｜n={len(addrs)}"


def _send(
    *,
    cfg: dict,
    to_addr: str,
    subject: str,
    plain: str,
    html_body: str,
    attachments: list[Path],
    related_image: Path | None = None,
    related_cid: str = "",
    related_images: list[tuple[Path, str]] | None = None,
) -> None:
    try:
        from mail_gate import require_send_allowed  # noqa: WPS433

        require_send_allowed(who="mail_report_pack")
    except RuntimeError:
        raise
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(
            f"mail_report_pack：mail_gate 失敗｜{type(e).__name__}: {e}"
        ) from e
    host = str(cfg.get("host") or "").strip()
    port = int(cfg.get("port") or 587)
    user = str(cfg.get("user") or "").strip()
    password = str(cfg.get("pass") or cfg.get("password") or "")
    from_addr = str(cfg.get("from") or user).strip()
    from_name = str(cfg.get("from_name") or "國際視野").strip() or "國際視野"
    if not host or not user or not password or not from_addr:
        raise SystemExit("smtp 缺 host/user/pass/from")

    msg = EmailMessage()
    msg["From"] = formataddr((from_name, from_addr))
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content(plain)
    msg.add_alternative(html_body, subtype="html")
    from mail_media import attach_related_image  # noqa: WPS433

    rels: list[tuple[Path, str]] = list(related_images or [])
    if related_image is not None and related_cid:
        rels.append((related_image, related_cid))
    for path, cid in rels:
        if path.is_file() and cid:
            attach_related_image(msg, path, cid)
    for path in attachments:
        if path.is_file():
            _attach(msg, path)

    with smtplib.SMTP(host, port, timeout=60) as s:
        s.ehlo()
        s.starttls()
        s.ehlo()
        s.login(user, password)
        s.send_message(msg)
    print(f"[mail_report] ok → {to_addr}｜{subject}", flush=True)


def _role_emails() -> dict[str, list[str]]:
    """全角色 emails（正本 roles.items；mail_lists 僅四角鏡像）。"""
    try:
        from product_owners import load_roles_block  # noqa: WPS433

        items = (load_roles_block().get("items") or {})
    except Exception:
        items = {}
    out: dict[str, list[str]] = {}
    for rid, meta in items.items():
        if not isinstance(meta, dict):
            continue
        emails = [
            str(e).strip()
            for e in (meta.get("emails") or [])
            if str(e).strip() and "@" in str(e)
        ]
        if emails:
            out[str(rid)] = emails
    # 舊鏡像補洞
    for rid, addrs in _load_recipients().items():
        out.setdefault(rid, list(addrs))
    return out


def _hot48_title(yt: dict, slug: str) -> str:
    """名｜雙拍（去英文尾）。"""
    t = str(yt.get("title") or slug or "").strip()
    left, sep, right = t.partition("｜")
    name = (left.split()[0] if left.strip() else slug).strip()
    beat = (right.split()[0] if right.strip() else "").strip()
    return f"{name}｜{beat}" if sep and beat else name


def _refresh_all_product_online(*, label: str) -> dict:
    """全產品 online refresh（Data API）；數字正本＝當下 API，禁靠 Dropbox 舊庫／衝突副本。"""
    import importlib

    root = OPS / "products"
    total = {"queried": 0, "changed": 0, "same": 0, "deleted": 0, "skipped": 0}
    any_ok = False
    print(f"[mail_report] {label}：寄前即時全產品 online refresh", flush=True)
    if root.is_dir():
        for d in sorted(root.iterdir()):
            if not d.is_dir() or d.name.startswith("_"):
                continue
            if not list(d.glob("*CATALOG.json")):
                continue
            mod_name = f"{d.name.lower()}_online_refresh"
            try:
                mod = importlib.import_module(mod_name)
            except ImportError:
                print(f"[mail_report] skip online｜無 {mod_name}", flush=True)
                continue
            if not hasattr(mod, "refresh"):
                print(f"[mail_report] skip online｜{mod_name} 無 refresh", flush=True)
                continue
            print(f"[mail_report] {label} live｜{d.name}", flush=True)
            raw = mod.refresh(dry_run=False)
            # flash＝dict；舊 week 曾 return int（0=ok）→ 相容
            if isinstance(raw, dict):
                stats = raw
            elif isinstance(raw, int) and raw == 0:
                stats = {"queried": 1, "changed": 0, "same": 0, "deleted": 0, "skipped": 0}
            else:
                stats = {}
            for k in total:
                total[k] += int(stats.get(k) or 0)
            if int(stats.get("queried") or 0) > 0:
                any_ok = True
    if not any_ok:
        raise SystemExit(
            f"[mail_report] 拒寄｜{label}必須即時數據｜全產品 online 未查到｜"
            f"{total}｜先備 ops/secrets/token_analytics.json"
        )
    return total


def _ensure_hot48_live() -> dict:
    """近48h熱播硬｜2026-11-23：寄前必即時刷新**全部產品** online；禁用庫內舊 view_count。"""
    total = _refresh_all_product_online(label="hot48")
    print(
        f"[mail_report] hot48 live ok｜queried={total['queried']}"
        f" changed={total['changed']} same={total['same']}"
        f" deleted={total['deleted']}",
        flush=True,
    )
    return total


def _ensure_investor_live(*, skip_products: bool = False) -> dict:
    """投資人快覽硬｜2026-11-23：寄前必即時各集 online＋頻道訂閱；禁靠 Dropbox 舊數。"""
    from channel_status_refresh import refresh as channel_refresh  # noqa: WPS433

    total: dict = {"queried": 0, "changed": 0, "same": 0, "deleted": 0, "skipped": 0}
    if not skip_products:
        total = _refresh_all_product_online(label="investor")
    print("[mail_report] investor 硬：寄前即時 channel（訂閱）", flush=True)
    ch = channel_refresh(dry_run=False, emit_report=False)
    if not ch.get("ok"):
        raise SystemExit(
            "[mail_report] 拒寄｜投資人快覽必須即時訂閱｜channel_status 失敗｜"
            f"{ch}｜先備 ops/secrets/token_analytics.json"
        )
    print(
        f"[mail_report] investor live ok｜queried={total.get('queried')} "
        f"subs={ch.get('subscriber_count')} synced={ch.get('synced_at')}",
        flush=True,
    )
    return {"products": total, "channel": ch}


def _build_client_hot48_mail() -> tuple[str, str, str, list[tuple[Path, str]]]:
    """熱播信＝原大頭＋標題；信紙背景＝大頭照背景色（禁白底襯圓框｜全產品合榜）。"""
    from catalog_steward import (  # noqa: WPS433
        _client_hot48_rows,
        _watch_studio,
        product_label,
    )
    from mail_media import portrait_block  # noqa: WPS433

    stamp = datetime.now(TZ8).strftime("%m-%d %H:%M")
    hot = _client_hot48_rows()[:10]
    subj = f"國際視野 · 近48h熱播｜{stamp}"
    rows: list[str] = []
    plain_lines = [subj, ""]
    related: list[tuple[Path, str]] = []
    # 比例：字為主、臉為輔（臉≈字高×2，勿臉大於標題區）
    page_bg = "#f7f7f8"
    face_px = 56
    for i, (slug, it, _reason, views) in enumerate(hot, 1):
        yt = it.get("youtube") or {}
        title = _hot48_title(yt, slug)
        prod = product_label(str(it.get("_product") or ""))
        watch, _, _ = _watch_studio(yt)
        cid = f"wl-port-{i}-{slug}"
        img, path, use_cid = portrait_block(
            slug, cid=cid, px=face_px, inline=True, circle=False
        )
        if path is not None:
            related.append((path, use_cid))
        else:
            img = (
                f'<div style="width:{face_px}px;height:{face_px}px;background:#ddd"></div>'
            )
        play = (
            f'<a href="{_esc(watch)}" style="color:#0b57d0;font-weight:700;'
            f'text-decoration:none">▶</a>'
            if watch
            else ""
        )
        rows.append(
            '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
            f'style="margin:0 0 16px;border-collapse:collapse;background:{page_bg}">'
            "<tr>"
            f'<td width="{face_px + 12}" valign="middle" '
            f'style="width:{face_px + 12}px;padding:0 12px 0 0;background:{page_bg}">'
            f"{img}</td>"
            f'<td valign="middle" style="padding:0;background:{page_bg}">'
            f'<div style="font-size:20px;font-weight:750;line-height:1.35;color:#111">'
            f"{_esc(title)}</div>"
            f'<div style="font-size:14px;color:#555;margin-top:5px">'
            f"#{i} · {views} · {_esc(prod)}　{play}</div>"
            "</td></tr></table>"
        )
        plain_lines.append(f"#{i} {title} · {views} · {prod}")
        if watch:
            plain_lines.append(watch)
    if not hot:
        rows.append('<p style="color:#666;font-size:14px">近兩日無可播熱片。</p>')
        plain_lines.append("近兩日無可播熱片。")
    html = f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{_esc(subj)}</title></head>
<body style="margin:0;background:{page_bg};font:15px/1.4 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;color:#111">
<div style="max-width:440px;margin:0 auto;padding:16px 14px 28px;background:{page_bg}">
  <h1 style="margin:0 0 14px;font-size:18px;font-weight:800">近48h熱播</h1>
  {''.join(rows)}
</div></body></html>"""
    return subj, "\n".join(plain_lines), html, related


def _tg_hot48_digest(*, dry_run: bool = False) -> str:
    """客戶 TG：近 48h 熱播＝**一則**相簿（sendMediaGroup），禁連發多條。"""
    import subprocess

    tok_p = SECRETS / "telegram_bot_token"
    chat_p = SECRETS / "telegram_chat_id"
    if not tok_p.is_file() or not chat_p.is_file():
        return "telegram: skip（缺 telegram_bot_token／telegram_chat_id）"
    token = tok_p.read_text(encoding="utf-8").strip().splitlines()[0].strip()
    chat_id = chat_p.read_text(encoding="utf-8").strip().splitlines()[0].strip()
    if not token or not chat_id:
        return "telegram: skip（token／chat_id 空白）"

    from catalog_steward import (  # noqa: WPS433
        _client_hot48_rows,
        _watch_studio,
        product_label,
    )

    hot = _client_hot48_rows()[:10]
    if dry_run:
        return f"telegram: would hot48 text｜{len(hot)}"

    # 不用封面／不塞縮圖：一則純文（標題可讀）＋連結｜全產品合榜
    lines = ["近48h熱播（全產品）", ""]
    for i, (slug, it, _reason, views) in enumerate(hot, 1):
        yt = it.get("youtube") or {}
        title = _hot48_title(yt, slug)
        prod = product_label(str(it.get("_product") or ""))
        watch, _, _ = _watch_studio(yt)
        lines.append(f"#{i} {title} · {views} · {prod}")
        if watch:
            lines.append(watch)
        lines.append("")
    if not hot:
        lines = ["近48h熱播：暫無"]
    text = "\n".join(lines).strip()[:4000]

    url = f"https://api.telegram.org/bot{token}/sendMessage"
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
    ok = cp.returncode == 0 and '"ok":true' in raw.replace(" ", "")
    if ok:
        return f"telegram: ok text1｜{len(hot)}"
    return f"telegram: FAIL text rc={cp.returncode}｜{raw[:180]}"


def _send_role_pack(
    *,
    cfg: dict,
    role: str,
    addr: str,
    stamp: str,
    change: str = "",
    slug: str = "",
    html_file: Path | None = None,
) -> None:
    """依角色寄對應 reports/*.html；窄角＋--change 走產線一屏；--html-file＝指定正文。"""
    if role in SKIP_MAIL_ROLES:
        print(f"[mail_report] skip role={role}（勿塞寄信包）", flush=True)
        return
    if html_file is not None:
        p = Path(html_file)
        if not p.is_file():
            raise SystemExit(f"缺 html 正文：{p}")
        try:
            from product_owners import role_subject_tag  # noqa: WPS433

            tag = role_subject_tag(role)
        except Exception:  # noqa: BLE001
            tag = str(role or "ADMIN").upper()
        # html-file 主旨依檔／角色（產品管理≠產線管理）
        name = p.name
        if name == "PRODUCT_STATUS.html" or role == "pm":
            page = "產品管理"
        elif name.startswith("PIPELINE") or role == "pjm":
            page = "產線管理"
        else:
            page = p.stem
        subj = f"{tag}｜{page}｜{stamp}"
        plain = f"{subj}\n正文＝{p.name}｜角色={role}\n"
        _send(
            cfg=cfg,
            to_addr=addr,
            subject=subj,
            plain=plain,
            html_body=p.read_text(encoding="utf-8"),
            attachments=[],
        )
        return
    if role in CHANGE_CARD_ROLES and (change or "").strip():
        subj, plain, html_body, port, port_cid = _db_change_bodies(
            change, stamp, slug=(slug or "").strip(), role=role
        )
        _send(
            cfg=cfg,
            to_addr=addr,
            subject=subj,
            plain=plain,
            html_body=html_body,
            attachments=[],
            related_image=port,
            related_cid=port_cid if port else "",
        )
        return

    pack = ROLE_PACK.get(role)
    if not pack:
        print(f"[mail_report] skip unknown role={role}", flush=True)
        return
    title, body_name, attach_names = pack
    body_p = _report_body_path(body_name)
    if not body_p.is_file():
        raise SystemExit(f"缺報表 {body_name}（role={role}）")
    attachments = [
        _report_body_path(n) for n in attach_names if _report_body_path(n).is_file()
    ]
    subj = f"國際視野 · {title}｜{stamp}"
    plain = f"{subj}\n角色={role}｜正文={body_name}\n"
    _send(
        cfg=cfg,
        to_addr=addr,
        subject=subj,
        plain=plain,
        html_body=body_p.read_text(encoding="utf-8"),
        attachments=attachments,
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="寄報表（pm／pjm）")
    ap.add_argument(
        "--audience",
        choices=sorted(AUDIENCE_CHOICES),
        default="pm",
        help="pm｜pjm（或 --change 產線一屏）",
    )
    ap.add_argument("--to", default="", help="單測覆寫收件（須配單一 audience）")
    ap.add_argument(
        "--change",
        default="",
        help="產線一屏主旨附加：動了啥；emit 內建；audience=pm／pjm",
    )
    ap.add_argument(
        "--slug",
        default="",
        help="產線 DB 通知掛大頭用（emit 傳入；名人信硬規）",
    )
    ap.add_argument(
        "--html-file",
        default="",
        help="指定 HTML 正文（相對 OUT 或絕對；例 ops/PIPELINE_STATUS.html｜寄 PjM 產線畫面）",
    )
    args = ap.parse_args()
    if args.audience in REMOVED_AUDIENCES:
        raise SystemExit(
            f"已廢 audience={args.audience}（分眾／投資人報表刪除；不併入其他角）"
        )

    cfg = _smtp_cfg()
    role_mail = _role_emails()
    stamp = datetime.now(TZ8).strftime("%Y-%m-%d %H:%M")
    override = (args.to or "").strip()
    audience = args.audience

    jobs: list[tuple[str, str]] = []
    if override:
        jobs.append((audience, override))
    else:
        for a in role_mail.get(audience) or []:
            jobs.append((audience, a))

    if not jobs:
        raise SystemExit(
            "無收件人：先入庫 roles.*.emails"
            "（python3 ops/flash_manifest.py --mail-list --role … --add …）"
            "或 --to 單測"
        )

    html_file_arg = (args.html_file or "").strip()
    html_path: Path | None = None
    if html_file_arg:
        cand = Path(html_file_arg)
        if not cand.is_file():
            cand = OUT / html_file_arg
        if not cand.is_file():
            raise SystemExit(f"缺 --html-file：{html_file_arg}")
        html_path = cand

    change_only = bool((args.change or "").strip()) and args.audience in CHANGE_CARD_ROLES
    if (
        not change_only and html_path is None
    ):
        need_names = {"PIPELINE_STATUS.html", "PRODUCT_STATUS.html"}
        missing = [n for n in sorted(need_names) if not _report_body_path(n).is_file()]
        if missing:
            raise SystemExit(
                f"缺 reports：{', '.join(missing)}｜先口令「產線管理」／「產品管理」"
            )

    change = (args.change or "").strip()
    slug = (args.slug or "").strip()
    ok = 0
    for role, addr in jobs:
        _send_role_pack(
            cfg=cfg,
            role=role,
            addr=addr,
            stamp=stamp,
            change=change if role in CHANGE_CARD_ROLES and html_path is None else "",
            slug=slug if role in CHANGE_CARD_ROLES and html_path is None else "",
            html_file=html_path,
        )
        ok += 1
    print(f"[mail_report] done｜sent={ok}｜audience={audience}", flush=True)


if __name__ == "__main__":
    main()
