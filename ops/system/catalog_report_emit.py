#!/usr/bin/env python3
"""**紀錄工人**（全系統唯一｜MBP／Mini／產線／管理｜2026-11-27）。

**硬：** 凡要進事件 DB 的動作（產品／產線／cron／檢查／失敗／成功）→ **只准**本模組 `emit()`（或 CLI 本腳）。
`event_log.append_event`＝儲存層；**禁**工人直調（例外：`ops_fire_alert` 子事件 `fire_alarm`＋`skip_fire_dispatch`）。

收尾鏈：
  1) **append-only** 入 `runs/event_log/events.jsonl` → `append_event` → **火警路由** `ops_fire_alert.after_event_logged`
  2) 追加 reports/CHANGES.jsonl（人眼近況；可由 log 衍生）
  3) 可選重寫 PROJECT_RESOURCES.md（refresh；不打線上；**不**再寫 CHANGES.html）
  4) 預設**只登記**；**不**自動寄
  5) **硬｜全部產品：** action＝上載族＋privacy=public → **必**管家寄 PM
     （等同內建 `--steward-send`｜仍經 notify_steward｜禁直 SMTP）
  6) 其餘僅當人／口令明確「做完→通知某人」才 `--steward-send`：
     完工 → 登記本筆 → 管家只寄**剛登記的 event-id**
     （禁裸批次／禁 pending 清佇列；禁直 SMTP；禁開 mail_gate）

用法：
  python3 ops/catalog_report_emit.py --host MBP --action intake_enqueue --slug <slug>
  python3 ops/catalog_report_emit.py --host Mini --action uploaded --slug <slug>
  # public 上載：可不帶 --steward-send（工人內建必寄 PM）
  # 人明確要通知時：
  python3 ops/catalog_report_emit.py --host Mini --action uploaded --slug <slug> --steward-send
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# 上載族：public → 必寄 PM（全產品）
UPLOAD_PM_ACTIONS = frozenset({"uploaded", "week_upload"})

from _paths import SYSTEM, OPS, OUT  # noqa: E402
REPORTS = OUT / "reports"
CHANGES_JSONL = REPORTS / "CHANGES.jsonl"
KEEP = 80

# 影響 O25 工序態的 emit → 重寫 flash 包 LIFECYCLE.*（側車 JSON 供頁面同步）
O25_REFRESH_ACTIONS = frozenset(
    {
        "res_custom_pass",
        "audio_pass",
        "video_pass",
        "publish_pass",
        "narration_pass",
        "narration_discard",
        "topic_discard",
        "topic_revive",
        "topic_lock",
        "topic_candidates",  # K01 影片選題入庫
        "narration_write",
        "intake_enqueue",
    }
)

from _paths import setup; setup()


def _diag_print(*args: object, **kwargs: object) -> None:
    """人眼日誌→stderr（stdout 留給可作為 $() 的機器輸出）。"""
    kwargs.setdefault("flush", True)
    kwargs["file"] = sys.stderr
    print(*args, **kwargs)  # type: ignore[arg-type]


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _skip_admin_mail() -> bool:
    v = (os.environ.get("WORLDENS_SKIP_ADMIN_MAIL") or "").strip().lower()
    return v in ("1", "true", "yes", "on")


def _skip_pm_mail() -> bool:
    v = (os.environ.get("WORLDENS_SKIP_PM_MAIL") or "").strip().lower()
    return v in ("1", "true", "yes", "on")


def _skip_role_mail(role: str) -> bool:
    rid = (role or "").strip().lower()
    # 舊 SKIP_ADMIN＝出庫兩角（producer／uploader）一併跳
    if rid in ("admin", "producer", "uploader"):
        return _skip_admin_mail()
    if rid == "pm":
        return _skip_pm_mail()
    return False


def _refuse_direct_mail(*, who: str, host: str = "", action: str = "", slug: str | None = None) -> None:
    """硬：emit 禁直寄；外寄必經 notify_steward。"""
    _diag_print(
        f"[report_emit] REFUSE direct mail｜{who}"
        f"｜改走 notify_steward"
        f"{'｜'+host+'/'+action if host or action else ''}"
        f"{'｜'+slug if slug else ''}",
        flush=True,
    )


def _maybe_mail_owner(
    *, role: str, host: str, action: str, slug: str | None, note: str
) -> None:
    _ = note
    _refuse_direct_mail(who=f"owner:{role}", host=host, action=action, slug=slug)


def _maybe_mail_admin(*, host: str, action: str, slug: str | None, note: str) -> None:
    _ = note
    _refuse_direct_mail(who="admin-compat", host=host, action=action, slug=slug)


def _maybe_mail_intake(*, slug: str | None, note: str) -> None:
    _ = note
    _refuse_direct_mail(who="intake", slug=slug)


def _maybe_mail_scrap(*, action: str, slug: str | None, note: str) -> None:
    _ = note
    _refuse_direct_mail(who="scrap", action=action, slug=slug)


def _maybe_mail_it(*, action: str, slug: str | None, note: str) -> None:
    _ = note
    _refuse_direct_mail(who="it", action=action, slug=slug)


def _maybe_mail_by_owner(
    *, host: str, action: str, slug: str | None, note: str
) -> None:
    _ = note
    _refuse_direct_mail(who="by_owner", host=host, action=action, slug=slug)


def _h(s: object) -> str:
    return html.escape("" if s is None else str(s), quote=True)


def _week_item_snap(slug: str) -> dict | None:
    """匯報庫快照（分軌｜禁寫入）；供 privacy／title 補洞。"""
    week_db = OUT / "ops" / "products" / "WEEK" / "WEEK_CATALOG.json"
    if not week_db.is_file():
        return None
    try:
        data = json.loads(week_db.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, dict):
        return None
    it = items.get(slug)
    if not isinstance(it, dict):
        return None
    yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
    stt = yt.get("stats") if isinstance(yt.get("stats"), dict) else {}
    return {
        "slug": slug,
        "stage": it.get("status") or it.get("stage"),
        "last_error": it.get("last_error"),
        "library_slug": None,
        "video_id": yt.get("video_id"),
        "privacy": yt.get("privacy"),
        "thumb_status": yt.get("thumb_status"),
        "title": yt.get("title") or it.get("cross_chat"),
        "watch_uri": yt.get("watch") or yt.get("watch_uri"),
        "view_count": stt.get("view_count"),
        "like_count": stt.get("like_count"),
        "comment_count": stt.get("comment_count"),
        "studio_synced_at": yt.get("studio_synced_at"),
        "product": "匯報",
    }


def _privacy_of(note: str, after: dict) -> str:
    item = (after or {}).get("item") if isinstance(after, dict) else None
    if isinstance(item, dict):
        p = str(item.get("privacy") or "").strip().lower()
        if p:
            return p
    m = re.search(r"privacy[=＝:\s]+(\w+)", note or "", re.I)
    if m:
        return m.group(1).strip().lower()
    # 匯報舊 note：匯報｜public｜vid
    m2 = re.search(r"匯報\s*[｜|]\s*(public|private|unlisted)\b", note or "", re.I)
    if m2:
        return m2.group(1).strip().lower()
    return ""


def _slug_snapshot(slug: str | None) -> dict:
    from flash_manifest import get_item, load_catalog  # noqa: E402

    cat = load_catalog()
    out: dict = {
        "queue_len": len(cat.get("queue") or []),
        "queue_head": (cat.get("queue") or [None])[0],
        "episodes": len(cat.get("items") or {}),
        "portraits": len(cat.get("portraits") or {}),
    }
    if not slug:
        return out
    it = get_item(slug)
    try:
        from flash_manifest import effective_youtube  # noqa: WPS433

        yt = effective_youtube(it)
    except Exception:
        yt = it.get("youtube") or {}
    stt = yt.get("stats") or {}
    por = it.get("portrait") or {}
    out["item"] = {
        "slug": slug,
        "stage": it.get("stage"),
        "last_error": it.get("last_error"),
        "library_slug": por.get("library_slug"),
        "video_id": yt.get("video_id"),
        "privacy": yt.get("privacy"),
        "thumb_status": yt.get("thumb_status"),
        "title": yt.get("title"),
        "watch_uri": yt.get("watch_uri"),
        "view_count": stt.get("view_count"),
        "like_count": stt.get("like_count"),
        "comment_count": stt.get("comment_count"),
        "studio_synced_at": yt.get("studio_synced_at"),
    }
    # flash 庫無 privacy／video → 試匯報庫（分軌只讀）
    if not out["item"].get("privacy") and not out["item"].get("video_id"):
        w = _week_item_snap(slug)
        if w:
            out["item"] = w
            out["product"] = "匯報"
    return out


def _append_jsonl(event: dict) -> None:
    try:
        from production_survive import db_optional  # noqa: WPS433
    except ImportError:
        db_optional = lambda: True  # noqa: E731
    try:
        REPORTS.mkdir(parents=True, exist_ok=True)
        with CHANGES_JSONL.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")
    except OSError as ex:
        if db_optional():
            _diag_print(f"[report_emit] WARN CHANGES.jsonl: {type(ex).__name__}: {ex}", flush=True)
            return
        raise


def _read_recent(n: int = KEEP) -> list[dict]:
    if not CHANGES_JSONL.is_file():
        return []
    lines = CHANGES_JSONL.read_text(encoding="utf-8", errors="replace").splitlines()
    rows: list[dict] = []
    for line in lines[-n:]:
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return list(reversed(rows))


def refresh_role_reports() -> Path:
    """依現有 DB 重寫 MD＋分眾 HTML（不掃碟、不打線上）。"""
    from catalog_steward import write_human_panorama  # noqa: E402
    from flash_manifest import load_catalog  # noqa: E402

    cat = load_catalog()
    return write_human_panorama(cat)


def _refresh_o25_after_emit(action: str) -> None:
    if os.environ.get("WORLDLENS_SKIP_O25_REFRESH") == "1":
        return
    if (action or "").strip() not in O25_REFRESH_ACTIONS:
        return
    flash_pkg = OPS / "template" / "FLASH"
    if str(flash_pkg) not in sys.path:
        sys.path.insert(0, str(flash_pkg))
    try:
        from flash_lifecycle_refresh import refresh_o25  # noqa: WPS433

        refresh_o25(quiet=True)
    except Exception as e:  # noqa: BLE001
        _diag_print(f"[report_emit] WARN o25 refresh: {type(e).__name__}: {e}", flush=True)


def emit(
    *,
    host: str,
    action: str,
    slug: str | None = None,
    note: str = "",
    refresh: bool = True,
    dispatch: bool = False,  # 已廢｜勿用
    steward_send: bool = False,  # 人明確「做完→通知」｜或 public 上載內建
    payload: dict | None = None,
    notify: bool | None = None,
) -> dict:
    after = payload if isinstance(payload, dict) else _slug_snapshot(slug)
    priv = _privacy_of(note or "", after)
    # 硬｜全部產品：上載族＋public → 必寄 PM（仍經管家；可 WORLDENS_SKIP_PM_MAIL 跳）
    auto_pm = False
    if action in UPLOAD_PM_ACTIONS and priv == "public":
        if _skip_pm_mail():
            _diag_print(
                "[report_emit] SKIP PM｜WORLDENS_SKIP_PM_MAIL｜"
                f"uploaded public {slug or ''}",
                flush=True,
            )
        else:
            auto_pm = True
            steward_send = True
            _diag_print(
                "[report_emit] 硬｜上載 public→必寄 PM（steward-send）"
                f"{'｜'+slug if slug else ''}",
                flush=True,
            )
    # 1) append-only event log（通知正本）
    log_ev: dict = {}
    try:
        from event_log import append_event  # noqa: WPS433

        log_ev = append_event(
            host=host,
            action=action,
            slug=slug,
            note=note or "",
            payload=after,
            notify=notify,
        )
    except Exception as e:  # noqa: BLE001
        _diag_print(f"[report_emit] WARN event_log: {type(e).__name__}: {e}", flush=True)

    # 2) 人眼 CHANGES（相容）
    eid = log_ev.get("id")
    event = {
        "at": _now(),
        "host": host,
        "action": action,
        "slug": slug,
        "note": note or None,
        "after": after,
        "event_id": eid,
        "id": eid,
    }
    _append_jsonl(event)
    hub = None
    if refresh:
        hub = refresh_role_reports()
        _refresh_o25_after_emit(action)
    _diag_print(
        f"[report_emit] {host}/{action}"
        f"{'｜'+slug if slug else ''}"
        f" → {CHANGES_JSONL.relative_to(OUT)}"
        f"{'｜panorama refreshed' if hub else ''}"
        f"{'｜event='+str(log_ev.get('id')) if log_ev.get('id') else ''}",
        flush=True,
    )
    # 3) 預設只登記；public 上載／--steward-send → 管家只寄剛登記 id
    if dispatch and not steward_send:
        _diag_print(
            "[report_emit] WARN --dispatch 已廢｜人要通知請 --steward-send"
            "（管家只寄本筆 id）或口令「管家出信」--event-id",
            flush=True,
        )
    eid = str(log_ev.get("id") or "").strip()
    tag = "notify=true" if log_ev.get("notify") else "log-only"
    why = (
        "上載 public→必寄 PM"
        if auto_pm
        else ("steward-send" if steward_send else "預設不寄｜要寄須明確叫管家")
    )
    _diag_print(
        f"[report_emit] routed→event_log｜{tag}"
        f"{'｜id='+eid if eid else ''}"
        f"（{why}）",
        flush=True,
    )
    if steward_send:
        if not eid:
            _diag_print("[report_emit] WARN steward-send｜無 event_id", flush=True)
        elif not log_ev.get("notify"):
            _diag_print(
                f"[report_emit] steward-send skip｜log-only｜{eid}",
                flush=True,
            )
        else:
            # 硬：只叫管家寄「剛登記」這筆；禁直 SMTP／禁開 mail_gate
            try:
                r = subprocess.run(
                    [
                        sys.executable,
                        str(SYSTEM / "notify_steward.py"),
                        "--send",
                        "--event-id",
                        eid,
                    ],
                    cwd=str(OUT),
                    env=os.environ.copy(),
                    capture_output=True,
                    text=True,
                    timeout=180,
                )
                tail = (r.stdout or "").strip().splitlines()[-2:] or [""]
                if r.returncode == 0:
                    _diag_print(
                        f"[report_emit] steward-send｜剛登記 id={eid}｜"
                        + "｜".join(tail),
                        flush=True,
                    )
                else:
                    err = (r.stderr or r.stdout or "").strip()[:240]
                    _diag_print(
                        f"[report_emit] WARN steward-send rc={r.returncode}｜{err}",
                        flush=True,
                    )
            except Exception as e:  # noqa: BLE001
                _diag_print(
                    f"[report_emit] WARN steward-send｜{type(e).__name__}: {e}",
                    flush=True,
                )
    if os.environ.get("WORLDLENS_SKIP_RESOURCE_MIRROR") != "1":
        try:
            from resource_minister import mirror_from_emit  # noqa: WPS433

            mirror_from_emit(
                action=action,
                slug=slug,
                note=note or "",
                host=host,
            )
        except Exception as e:  # noqa: BLE001
            _diag_print(
                f"[report_emit] WARN resource_minister: {type(e).__name__}: {e}",
                flush=True,
            )
    return event


# 別名：口令／文件稱「紀錄工人」
record_event = emit


def main() -> None:
    ap = argparse.ArgumentParser(description="產線改動後及時輸出報表")
    ap.add_argument("--host", required=True, help="MBP｜Mini｜steward｜…")
    ap.add_argument("--action", required=True, help="intake_enqueue｜produced｜uploaded｜…")
    ap.add_argument("--slug", default="", help="集 slug（可空＝只刷全表）")
    ap.add_argument("--note", default="")
    ap.add_argument(
        "--no-refresh",
        action="store_true",
        help="不重寫 PROJECT_RESOURCES.md",
    )
    ap.add_argument(
        "--dispatch",
        action="store_true",
        help="已廢｜改 --steward-send（人明確要通知時）",
    )
    ap.add_argument(
        "--no-dispatch",
        action="store_true",
        help="相容舊旗標",
    )
    ap.add_argument(
        "--steward-send",
        action="store_true",
        help="人明確「做完→通知」｜登記後管家寄剛登記 id；"
        "上載 privacy=public 時工人內建必寄（可省略本旗）",
    )
    args = ap.parse_args()
    _ = args.no_dispatch
    emit(
        host=args.host.strip(),
        action=args.action.strip(),
        slug=(args.slug.strip() or None),
        note=args.note.strip(),
        refresh=not args.no_refresh,
        dispatch=bool(args.dispatch),
        steward_send=bool(args.steward_send),
    )


if __name__ == "__main__":
    main()
