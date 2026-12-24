#!/usr/bin/env python3
"""項目資源管家工人（MBP｜人眼全景＋機器 DB｜2026-11-19｜匯報 2026-11-22）。

管家＝工人（不是 AI）：口令「同步線上數據」才跑本腳本。
粗活全由工人幹，禁叫 AI 逐步掃／查線上：
  1) 本腳＝掃約定目錄（runs／portraits／channel）→ 登記 FLASH
  2) flash_online_refresh＝flash video_id → privacy／stats／封面 CDN
  3) week_online_refresh＝匯報 WEEK_CATALOG video_id → privacy／stats（分軌｜禁寫 FLASH）
  4) 重寫人眼全景 PROJECT_RESOURCES.md（含匯報表；**不**再生成分眾角色 HTML）

用法：
  python3 ops/system/catalog_steward.py           # 口令「同步線上數據」（含flash＋匯報線上）
  python3 ops/system/catalog_steward.py --offline # 只掃目錄、不打 API
  python3 ops/system/catalog_steward.py --summary # 只依現有 DB 重寫 MD
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

TZ8 = timezone(timedelta(hours=8))

from _paths import SYSTEM, OPS, OUT  # noqa: E402
RUNS = OUT / "runs"
PORTRAITS = OUT / "resources"
PORTRAITS_ARCHIVE = OUT / "resources" / "portraits" / "_archive"
CHANNEL = OPS / "assets" / "channel"
from reports_layout import (  # noqa: E402
    HUMAN_MD,
    HUMAN_PANORAMA_REL,
    PIPELINE_STATUS_REL,
)

ROOT_STUB_MD = OUT / "PROJECT_RESOURCES.md"
from secrets_env import secrets_root  # noqa: E402
SECRETS = secrets_root(OPS)

from _paths import setup; setup()
from portrait_gate import (  # noqa: E402
    read_run_library_slug,
    resolve_library_portrait,
    resolve_portraits,
    write_intake_pass,
)
from flash_manifest import (  # noqa: E402
    build_item_once,
    catalog_path,
    empty_item,
    load_catalog,
    record_studio,
    rel_uri,
    save_catalog,
    sync_deliver_uris,
    upsert_item,
)
from ensure_yt_python import ensure_yt_python  # noqa: E402


def _list_run_dirs() -> list[Path]:
    if not RUNS.is_dir():
        return []
    out: list[Path] = []
    for p in sorted(RUNS.iterdir()):
        if p.is_dir() and re.match(r"^\d{4}-\d{2}-\d{2}_", p.name):
            out.append(p)
    return out


def _parse_ids_blob(text: str) -> tuple[str | None, str | None]:
    hid = rid = None
    m = re.search(r"historyId\s*[：:]\s*`?([A-Za-z0-9_-]+)`?", text, re.I)
    if m:
        hid = m.group(1)
    m = re.search(r"resourceId\s*[：:]\s*`?([A-Za-z0-9_-]+)`?", text, re.I)
    if m:
        rid = m.group(1)
    return hid, rid


def _parse_meta(meta: Path, attr: Path | None = None) -> dict:
    text = meta.read_text(encoding="utf-8", errors="replace") if meta.is_file() else ""
    attr_text = (
        attr.read_text(encoding="utf-8", errors="replace") if attr and attr.is_file() else ""
    )
    blob = text + "\n" + attr_text
    out: dict = {
        "method": None,
        "aliases": None,
        "history_id": None,
        "resource_id": None,
        "model": None,
        "source_uri": None,
        "first_run": None,
    }
    from resource_meta_parse import (  # noqa: WPS433
        meta_acquisition_is_download,
        meta_acquisition_is_made,
        meta_alias,
        meta_field,
        meta_openart_ids,
    )

    if meta_acquisition_is_made(text):
        out["method"] = "製作"
    elif meta_acquisition_is_download(text):
        out["method"] = "下載"
    elif re.search(r"\*\*製作\*\*|Method:\s*製作|取得方式[^\n]*製作", text):
        out["method"] = "製作"
    elif re.search(r"\*\*下載\*\*|Method:\s*下載|取得方式[^\n]*下載", text):
        out["method"] = "下載"
    alias = meta_alias(text)
    if alias:
        out["aliases"] = alias.replace("|", "/")
    else:
        m = re.search(r"別名[：:]\s*(.+)", text)
        if m:
            out["aliases"] = m.group(1).strip().replace("|", "/")
    hid, rid = meta_openart_ids(text)
    if not hid and not rid:
        hid, rid = _parse_ids_blob(blob)
    out["history_id"] = hid
    out["resource_id"] = rid
    m = re.search(r"模型[：:]\s*`?([^`\n]+)`?", text)
    if m:
        out["model"] = m.group(1).strip()
    elif re.search(r"Model:\s*(.+)", attr_text):
        out["model"] = re.search(r"Model:\s*(.+)", attr_text).group(1).strip()
    m = re.search(r"https?://\S+", blob)
    if m:
        out["source_uri"] = m.group(0).rstrip("）)。,]")
    fr = meta_field(text, "first_run") or meta_field(text, "added_at")
    if fr:
        out["first_run"] = fr
    else:
        m = re.search(r"首次用於[：:]\s*`([^`]+)`", text)
        if m:
            out["first_run"] = m.group(1).strip()
    return out


def register_portraits(cat: dict) -> int:
    portraits: dict = {}
    if not PORTRAITS.is_dir():
        cat["portraits"] = portraits
        return 0
    # 哪些集用了哪個頭
    used_by: dict[str, list[str]] = {}
    for run in _list_run_dirs():
        slug = read_run_library_slug(run)
        if slug:
            used_by.setdefault(slug, []).append(run.name)

    from resource_meta_parse import meta_field  # noqa: WPS433

    for folder in sorted(PORTRAITS.iterdir()):
        if not folder.is_dir() or folder.name.startswith(".") or folder.name.startswith("_"):
            continue
        from resources_scan import normalize_lib_id  # noqa: WPS433

        if not normalize_lib_id(folder.name):
            continue
        meta = folder / "META.md"
        meta_text = meta.read_text(encoding="utf-8", errors="replace") if meta.is_file() else ""
        kind = (meta_field(meta_text, "kind") or "").lower()
        if kind and kind not in ("portrait",):
            continue
        lib = (meta_field(meta_text, "library_slug") or meta_field(meta_text, "related_slug") or "").strip()
        if not lib:
            continue
        port = resolve_library_portrait(lib)
        attr = folder / "ATTRIBUTION.txt"
        prompt = folder / "PROMPT.md"
        if not prompt.is_file():
            prompt = folder / "PROMPT.txt"
        parsed = _parse_meta(meta, attr if attr.is_file() else None)
        files = sorted(
            rel_uri(p)
            for p in folder.iterdir()
            if p.is_file() and not p.name.startswith(".")
        )
        portraits[lib] = {
            "library_slug": lib,
            "folder_uri": rel_uri(folder),
            "file_uri": rel_uri(port) if port else None,
            "meta_uri": rel_uri(meta) if meta.is_file() else None,
            "attribution_uri": rel_uri(attr) if attr.is_file() else None,
            "prompt_uri": rel_uri(prompt) if prompt.is_file() else None,
            "method": parsed.get("method"),
            "aliases": parsed.get("aliases"),
            "model": parsed.get("model"),
            "source_uri": parsed.get("source_uri"),
            "openart_history_id": parsed.get("history_id"),
            "openart_resource_id": parsed.get("resource_id"),
            "first_run": parsed.get("first_run"),
            "used_by_runs": used_by.get(lib, []),
            "files": files,
        }
    cat["portraits"] = portraits
    return len(portraits)


def register_channel(cat: dict) -> None:
    # 保留線上工人寫入的 youtube_live／ypp 等非資產鍵（禁掃碟重算）
    prev = cat.get("channel") if isinstance(cat.get("channel"), dict) else {}
    asset_names = {
        "profile_avatar_icon_only.png",
        "video_watermark.png",
        "channel_banner_text_only.png",
        "channel_banner.png",
        "folder_uri",
    }
    keep = {k: v for k, v in prev.items() if k not in asset_names}
    ch: dict = {}
    if CHANNEL.is_dir():
        for name in (
            "profile_avatar_icon_only.png",
            "video_watermark.png",
            "channel_banner_text_only.png",
            "channel_banner.png",
        ):
            p = CHANNEL / name
            if p.is_file():
                ch[name] = rel_uri(p)
        ch["folder_uri"] = rel_uri(CHANNEL)
    ch.update(keep)
    cat["channel"] = ch


def register_docs(cat: dict) -> None:
    cat["docs"] = {
        "product_sheet": "docs/PRODUCT_SHEET.md",
        "rules_canon": "docs/RULES_CANON.md",
        "content_direction": "docs/CONTENT_DIRECTION.md",
        "host_and_global": "docs/HOST_AND_GLOBAL.md",
        "automation_pipeline": "ops/system/docs/AUTOMATION_PIPELINE.md",
        "banned_words": "ops/system/docs/BANNED_WORDS.md",
        "resources_readme": "resources/README.md",
        "openart_toolchain": "resources/portraits/OPENART_TOOLCHAIN.md",
        "handoff": "runs/HANDOFF.md",
        "command_menu": "ops/COMMAND_MENU.md",
        "human_panorama": HUMAN_PANORAMA_REL,
        "machine_db": "ops/template/WEEK/WEEK_CATALOG.json",
        "ops_catalog": "runs/OPS_CATALOG.json",
        "rd_catalog": "runs/RD_CATALOG.json",
        "week_catalog": "ops/template/WEEK/WEEK_CATALOG.json",
    }


def register_mail_lists(cat: dict) -> None:
    """郵件名單正本＝OPS_CATALOG.roles（2026-11-21）；產線庫不再存 mail_lists。

    管家只觸發 roles 整理；不掃外部名單檔覆寫。
    """
    from product_owners import sync_roles_to_db  # noqa: WPS433

    cat.pop("mail_lists", None)
    cat.pop("roles", None)
    cat.pop("commands", None)
    try:
        sync_roles_to_db()
    except Exception as e:  # noqa: BLE001
        print(f"[mail_lists] OPS sync skip: {type(e).__name__}: {e}")


def _read_video_id(run: Path) -> tuple[str | None, str | None, str | None]:
    meta = run / "deliver" / "yt_upload_result.txt"
    if not meta.is_file():
        return None, None, None
    text = meta.read_text(encoding="utf-8", errors="replace")
    vid = priv = thumb = None
    m = re.search(r"video_id=(\S+)", text)
    if m:
        vid = m.group(1)
    m = re.search(r"privacy=(\S+)", text)
    if m:
        priv = m.group(1)
    m = re.search(r"thumb=(\S+)", text)
    if m:
        thumb = m.group(1)
    return vid, priv, thumb


def _title(run: Path) -> str | None:
    td = run / "deliver" / "yt_title_desc.txt"
    if not td.is_file():
        return None
    lines = td.read_text(encoding="utf-8", errors="replace").splitlines()
    for i, line in enumerate(lines):
        if "標題" in line and i + 1 < len(lines):
            return lines[i + 1].strip()
    return None


def _infer_stage(run: Path, vid: str | None) -> str:
    if (run / ".queue_skip").is_file() and not vid:
        return "skipped"
    if (run / ".queue_failed").is_file() and not vid:
        return "failed"
    if vid:
        return "uploaded"
    if (run / "deliver" / "yt_upload_vertical.mp4").is_file() or (
        run / ".queue_done"
    ).is_file():
        return "produced"
    return "draft"


def _side_catalog_slugs(*names: str) -> set[str]:
    """旁線庫 slug（WEEK／RD…）→ 勿回寫產線 PRODUCT。"""
    out: set[str] = set()
    for name in names:
        raw = Path(name)
        if raw.is_absolute():
            path = raw
        elif name.startswith("ops/"):
            path = OUT / name
        else:
            path = RUNS / name
        # 匯報全包正本
        if name in ("WEEK_CATALOG.json", "ops/template/WEEK/WEEK_CATALOG.json"):
            path = OPS / "template" / "WEEK" / "WEEK_CATALOG.json"
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        items = data.get("items")
        if isinstance(items, dict):
            out.update(str(k) for k in items.keys())
    return out


def load_week_catalog() -> dict:
    """只讀 WEEK（分軌｜禁寫入 FLASH）。"""
    path = OPS / "template" / "WEEK" / "WEEK_CATALOG.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def week_panorama_lines(week: dict | None = None) -> list[str]:
    """人眼全景｜匯報段（正本 WEEK｜≠ flash queue）。"""
    week = week if isinstance(week, dict) else load_week_catalog()
    if not week:
        return [
            "---",
            "",
            "## 匯報",
            "",
            "> 產品包已自本 OUT 移除（2026-11-30）｜見 `runs/WEEK_DECOMMISSION.md`。",
            "",
        ]
    items = week.get("items") if isinstance(week.get("items"), dict) else {}
    lines = [
        "---",
        "",
        f"## 匯報（{len(items)}）｜正本 `ops/template/WEEK/WEEK_CATALOG.json`｜≠ flash queue",
        "",
        f"> 更新：`{week.get('updated_at') or '—'}` ｜ 線上工人：`ops/week_online_refresh.py` ｜ 看庫＝**報表／更新**（口令「匯報庫」已撤）",
        "",
        "| 跨 chat | run | 狀態 | 試聽秒 | video_id | privacy | views | 下一步 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    if not items:
        lines.append("| （空） | — | — | — | — | — | — | — |")
    else:
        for slug, it in sorted(items.items(), key=lambda kv: kv[0], reverse=True):
            if not isinstance(it, dict):
                continue
            yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
            stt = yt.get("stats") if isinstance(yt.get("stats"), dict) else {}
            nxt = it.get("next_cmds") or []
            nxt_s = (
                "／".join(str(x) for x in nxt) if isinstance(nxt, list) else str(nxt)
            )
            sec = it.get("listen_sec")
            views = stt.get("views")
            lines.append(
                f"| **{it.get('cross_chat') or '—'}** | `{slug}` | "
                f"{it.get('status') or '—'} | "
                f"{sec if sec is not None else '—'} | "
                f"`{yt.get('video_id') or '—'}` | {yt.get('privacy') or '—'} | "
                f"{views if views is not None else '—'} | {nxt_s or '—'} |"
            )
    lines.extend(
        [
            "",
            "文稿過／登錄：`week_narration_pass.py`／`week_topic_register.py`（禁舊 `week_list_print`）。",
            "",
        ]
    )
    return lines


def register_episodes() -> int:
    n = 0
    side_skip = _side_catalog_slugs("ops/template/WEEK/WEEK_CATALOG.json", "RD_CATALOG.json")
    for run in _list_run_dirs():
        slug = run.name
        if slug in side_skip:
            print(f"[ep] skip 旁線庫｜{slug}｜見 WEEK_CATALOG／RD_CATALOG")
            continue
        lib = read_run_library_slug(run)
        ports = resolve_portraits(run)
        if not ports and lib:
            p = resolve_library_portrait(lib)
            if p is not None:
                ports = [p]
        from flash_manifest import dequeue, get_item

        prev = get_item(slug)
        pyt = prev.get("youtube") or {}
        vid_disk, priv_disk, thumb_disk = _read_video_id(run)
        catalog_vid = str(pyt.get("video_id") or "").strip() or None
        vid = vid_disk or catalog_vid
        priv = priv_disk or str(pyt.get("privacy") or "").strip() or None
        thumb = thumb_disk or pyt.get("thumb_status")
        title = _title(run)
        stage = _infer_stage(run, vid)
        if (prev.get("stage") == "deleted") or (
            {(pyt.get("privacy") or ""), (pyt.get("upload_status") or "")}
            & {"deleted", "missing"}
        ):
            stage = "deleted"
        if not ports:
            item = empty_item(slug)
            narr_dir = run / "audio"
            if narr_dir.is_dir():
                narrs = sorted(narr_dir.glob("narration_*.txt"))
                if narrs:
                    item["narration_uri"] = rel_uri(narrs[0])
            item["stage"] = stage
            item["portrait"]["library_slug"] = lib
            item["last_error"] = "no_portrait"
            upsert_item(slug, item, enqueue=False)
        else:
            library_slug = lib or "unknown"
            item = build_item_once(
                run, portrait_file=ports[0], library_slug=library_slug
            )
            eff_vid = str((item.get("youtube") or {}).get("video_id") or vid or "").strip()
            if eff_vid and stage not in ("deleted", "skipped", "failed"):
                stage = "uploaded"
            item["stage"] = stage
            item["last_error"] = None
            upsert_item(slug, item, enqueue=False)
            write_intake_pass(run, slug=library_slug, portrait=ports[0])
        sync_deliver_uris(slug)

        if vid and stage != "deleted":
            record_studio(
                slug,
                video_id=vid,
                privacy=priv or "unknown",
                thumb_status=thumb,
                title=title,
                upload_status="uploaded",
                stage="uploaded",
            )

        if get_item(slug).get("stage") in (
            "uploaded",
            "produced",
            "skipped",
            "failed",
            "deleted",
        ):
            dequeue(slug)
        n += 1
        print(
            f"[ep] {slug}｜{stage}｜{lib or '—'}｜{vid or '—'}",
            flush=True,
        )
    return n


def _ypp_pm_summary(live: dict) -> list[str]:
    """頻道線上狀態＋YPP 試探（給 PM｜人眼段）。"""
    yl = live if isinstance(live, dict) else {}
    ch = yl.get("channel") if isinstance(yl.get("channel"), dict) else {}
    ypp = yl.get("ypp_probe") if isinstance(yl.get("ypp_probe"), dict) else {}
    gate = yl.get("ypp_gate") if isinstance(yl.get("ypp_gate"), dict) else {}
    aud = yl.get("audience") if isinstance(yl.get("audience"), dict) else {}
    synced = str(yl.get("synced_at") or "—")
    status = str(ypp.get("status") or "unknown")

    def _top_aud(key: str, n: int = 2) -> str:
        bits = []
        for it in (aud.get(key) or [])[:n]:
            if not isinstance(it, dict):
                continue
            lab = it.get("label") or it.get("code") or "—"
            pct = it.get("pct")
            if pct is not None:
                bits.append(f"{lab} {float(pct):.1f}%")
            else:
                bits.append(str(lab))
        return "／".join(bits) if bits else "—"

    lines = [
        "### 頻道線上（同步線上數據）",
        "",
        f"- **同步**：`{synced}` ｜ token：`{ch.get('token') or '—'}`",
        f"- **頻道**：{ch.get('title') or '—'}（`{ch.get('custom_url') or '—'}`）",
        f"- **訂閱**：{ch.get('subscriber_count', '—')} ｜ **總觀看**：{ch.get('view_count', '—')} ｜ **上架片數**：{ch.get('video_count', '—')}",
        "",
        "### YPP／收益試探（給 PM）",
        "",
        "管家同步時會**試探**能否讀 YouTube Analytics 的 `estimatedRevenue`（**不是** Studio 正式 YPP 審核 API）。",
        "若頻道**尚未開通收益化／未入 YPP**，Google 常回 **401 Insufficient permission**——與 token 壞掉無關。",
        "",
    ]
    subs = gate.get("subscriber_count", ch.get("subscriber_count"))
    th_subs = gate.get("classic_or_shorts_subs_threshold", 1000)
    gap = gate.get("subs_gap")
    if gap is None and isinstance(subs, int) and isinstance(th_subs, int):
        gap = max(0, th_subs - subs)
    th_shorts = gate.get("shorts_views_90d_threshold", 10_000_000)

    if status == "ypp_metrics_readable":
        rev = ypp.get("estimated_revenue_usd")
        lines.append(
            f"- **試探結果**：**可讀收益**（近 {ypp.get('window_days') or 28} 日 "
            f"estimatedRevenue≈{rev if rev is not None else '—'} USD）"
        )
    elif status == "ypp_readable_but_zero_or_empty":
        lines.append(
            f"- **試探結果**：收益 API **可查**但近 {ypp.get('window_days') or 28} 日無列／為零。"
        )
    elif status == "likely_not_ypp_or_no_access":
        lines.extend(
            [
                "- **試探結果**：`likely_not_ypp_or_no_access`（**預期中**）",
                "- **對 PM**：國際視野（B 頻道）現況＝**尚未達 YPP／未開收益**時的正常訊號；**不影響**逐片 views 與受眾同步。",
                "- **怎麼確認**：Studio → **收益化**頁看是否已申請／審核中；達標後再跑 **同步線上數據** 試探應會變綠。",
                "- **API 原文（節錄）**：401｜Insufficient permission to access this report（收益類指標）。",
            ]
        )
    elif status == "unknown":
        lines.append(
            f"- **試探結果**：未知（{ypp.get('reason') or '缺 token 或 Analytics 套件'}）"
        )
    else:
        lines.append(f"- **試探結果**：`{status}`")

    lines.extend(
        [
            "",
            "**公開門檻備註**（工人估算｜以 YouTube 官方當時規則為準）：",
            f"- 訂閱：現有 **{subs if subs is not None else '—'}** ｜常見 Shorts 路徑參考 **{th_subs}**（尚差 **{gap if gap is not None else '—'}**）",
            f"- 90 天 Shorts 觀看參考門檻：**{th_shorts:,}**（本工人不代查 Studio 申請狀態）",
            f"- {gate.get('note') or ''}".rstrip(),
            "",
        ]
    )
    if aud.get("ok"):
        lines.extend(
            [
                "**受眾近 28 日（摘要）**：",
                f"- 地區：{_top_aud('countries', 3)}",
                f"- 年齡：{_top_aud('age_groups', 2)}",
                f"- 流量：{_top_aud('traffic', 2)}",
                "",
            ]
        )
    lines.extend(
        [
            "<details><summary>機器欄位（youtube_live 完整 JSON｜除錯用）</summary>",
            "",
            "```json",
            json.dumps(yl, ensure_ascii=False, indent=2),
            "```",
            "",
            "</details>",
            "",
        ]
    )
    return lines


def channel_panorama_lines(channel: dict) -> list[str]:
    """頻道資產＋線上狀態（取代整包 dict 直出）。"""
    if not channel:
        return ["- （無）"]
    lines: list[str] = []
    asset_keys = sorted(k for k in channel.keys() if k != "youtube_live")
    for k in asset_keys:
        lines.append(f"- **{k}**：`{channel[k]}`")
    live = channel.get("youtube_live")
    if live:
        lines.append("")
        lines.extend(_ypp_pm_summary(live))
    return lines


def write_human_panorama(cat: dict) -> Path:
    portraits = cat.get("portraits") or {}
    items = cat.get("items") or {}
    channel = cat.get("channel") or {}
    docs = cat.get("docs") or {}
    queue = cat.get("queue") or []
    lines = [
        "# 項目資源全景（給人看｜打開即知｜不必問 AI）",
        "",
        f"> 機器 DB：`{rel_uri(catalog_path())}` ｜ 更新：`{cat.get('updated_at')}` ｜ 管家：`ops/catalog_steward.py`",
        "",
        "## 怎麼用",
        "",
        "- **代辦／卡在哪** → 最上「代辦」＋「卡點／阻塞」（讀 DB，不必問 AI）",
        "- **找大頭照／來源／OpenArt id** → 下面「大頭庫」",
        "- **找某集片子／Studio 狀態** → 「各集片子」（flash）",
        "- **頻道圖／浮水印** → 「頻道資產」",
        "- **規則正本** → 「文件指針」",
        f"- 口令 **讀本地報表**＝只讀本檔＋註「本輪未跑同步線上數據｜檔戳＝…」；"
        "要刷新說 **同步線上數據**（管家｜含flash＋匯報）；"
        f"產線＝`{PIPELINE_STATUS_REL}`｜生命週期＝`ops/template/WEEK/reports/LIFECYCLE.html`",
        "",
    ]
    # 卡點一眼（blocked／failed／queue）——人眼優先，免問 AI
    blocked_rows = [
        (s, it)
        for s, it in sorted(items.items())
        if isinstance(it, dict) and (it.get("stage") or "") == "blocked"
    ]
    failed_rows = [
        (s, it)
        for s, it in sorted(items.items())
        if isinstance(it, dict) and (it.get("stage") or "") == "failed"
    ]
    lines.extend(
        [
            "---",
            "",
            "## 代辦（一眼｜不必問 AI）",
            "",
        ]
    )
    todos_md: list[str] = []
    if blocked_rows:
        todos_md.append(
            f"1. **MBP 清 blocked ×{len(blocked_rows)}**（補肖像→備資源入隊）"
        )
    if failed_rows:
        todos_md.append(
            f"{len(todos_md)+1}. **修 failed ×{len(failed_rows)}**（本機審後再上載）"
        )
    if queue:
        todos_md.append(
            f"{len(todos_md)+1}. **Mini 製片→上載**（queue ×{len(queue)}）"
        )
    else:
        todos_md.append(
            f"{len(todos_md)+1}. queue 空 → **MBP 選題**開新一輪（或先清 blocked）"
        )
    lines.extend(todos_md or ["1. （無急件）"])
    lines.extend(
        [
            "",
            "## 卡點／阻塞",
            "",
            f"- **queue 待產**：{len(queue)}"
            + (
                " → " + ", ".join(f"`{s}`" for s in queue[:8])
                + (" …" if len(queue) > 8 else "")
                if queue
                else "（空）"
            ),
            f"- **blocked**（已入庫、未入隊）×{len(blocked_rows)}",
        ]
    )
    if blocked_rows:
        lines.append("")
        lines.append("| run | last_error（卡因） |")
        lines.append("|-----|-------------------|")
        for s, it in blocked_rows:
            err = (it.get("last_error") or "—").replace("|", "/").replace("\n", " ")
            lines.append(f"| `{s}` | {err[:180]} |")
    lines.append(f"- **failed** ×{len(failed_rows)}")
    if failed_rows:
        lines.append("")
        lines.append("| run | last_error |")
        lines.append("|-----|------------|")
        for s, it in failed_rows:
            err = (it.get("last_error") or "—").replace("|", "/").replace("\n", " ")
            lines.append(f"| `{s}` | {err[:180]} |")
    lines.extend(
        [
            "",
            "---",
            "",
            f"## 大頭庫（{len(portraits)}）",
            "",
            "| slug | 方式 | 檔 | 來源／OpenArt | 被哪些集用 |",
            "|------|------|----|---------------|------------|",
        ]
    )
    for slug in sorted(portraits.keys()):
        p = portraits[slug]
        oa = []
        if p.get("openart_history_id"):
            oa.append(f"hist `{p['openart_history_id']}`")
        if p.get("openart_resource_id"):
            oa.append(f"res `{p['openart_resource_id']}`")
        if p.get("source_uri"):
            oa.append(p["source_uri"])
        used = ", ".join(f"`{x}`" for x in (p.get("used_by_runs") or [])[:5])
        more = len(p.get("used_by_runs") or [])
        if more > 5:
            used += f" …+{more - 5}"
        method = (p.get("method") or "—").replace("|", "/").replace("\n", " ")
        src = (" · ".join(oa) if oa else "—").replace("|", "/")
        lines.append(
            f"| `{slug}` | {method} | `{p.get('file_uri') or '—'}` | {src} | {used or '—'} |"
        )
    lines.extend(
        [
            "",
            "### 大頭明細（路徑）",
            "",
        ]
    )
    for slug in sorted(portraits.keys()):
        p = portraits[slug]
        lines.append(f"#### `{slug}`")
        lines.append(f"- 目錄：`{p.get('folder_uri')}`")
        lines.append(f"- 出片檔：`{p.get('file_uri')}`")
        lines.append(f"- META：`{p.get('meta_uri')}`")
        lines.append(f"- ATTRIBUTION：`{p.get('attribution_uri')}`")
        lines.append(f"- PROMPT：`{p.get('prompt_uri')}`")
        if p.get("aliases"):
            lines.append(f"- 別名：{p['aliases']}")
        if p.get("model"):
            lines.append(f"- 模型：{p['model']}")
        lines.append("")

    lines.extend(
        [
            "---",
            "",
            f"## 各集片子（{len(items)}）｜queue={len(queue)}",
            "",
            "| run | stage | 頭 | video_id | privacy | thumb |",
            "|-----|-------|----|----------|---------|-------|",
        ]
    )
    by_stage: dict[str, int] = {}
    for slug in sorted(items.keys()):
        it = items[slug]
        st = it.get("stage") or "?"
        by_stage[st] = by_stage.get(st, 0) + 1
        yt = it.get("youtube") or {}
        por = it.get("portrait") or {}
        lines.append(
            f"| `{slug}` | {st} | `{por.get('library_slug') or '—'}` | "
            f"`{yt.get('video_id') or '—'}` | {yt.get('privacy') or '—'} | "
            f"{yt.get('thumb_status') or '—'} |"
        )
    lines.extend(["", "### 按 stage", ""])
    for st, n in sorted(by_stage.items()):
        lines.append(f"- **{st}** ×{n}")
    if queue:
        lines.extend(["", "### 待產 queue", ""])
        for s in queue:
            lines.append(f"- `{s}`")

    lines.extend(week_panorama_lines())

    lines.extend(["", "---", "", "## 頻道資產", ""])
    lines.extend(channel_panorama_lines(channel) if channel else ["- （無）"])

    ml = cat.get("mail_lists") or {}
    lines.extend(
        [
            "",
            "---",
            "",
            "## 郵件名單（DB｜會變動｜只改庫）",
            "",
            "正本：`runs/OPS_CATALOG.json` → `roles`／`mail_lists`。"
            "改法：`python3 ops/flash_manifest.py --mail-list --role client --add a@b.com`",
            "",
            f"- **client**（客戶快覽）：{', '.join(f'`{e}`' for e in (ml.get('client') or [])) or '（空）'}",
            f"- **investor**（投資人快覽）：{', '.join(f'`{e}`' for e in (ml.get('investor') or [])) or '（空）'}",
            f"- **admin**（管理者報表／上載通知）：{', '.join(f'`{e}`' for e in (ml.get('admin') or [])) or '（空）'}",
            "",
        ]
    )

    lines.extend(["", "---", "", "## 文件指針", ""])
    for k, v in sorted((docs or {}).items()):
        lines.append(f"- **{k}**：`{v}`")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 機器讀寫",
            "",
            "影片工序只認 `ops/template/WEEK/WEEK_CATALOG.json`；匯報只認 `ops/template/WEEK/WEEK_CATALOG.json`"
            "（分軌｜禁混 queue）。本 MD 給人掃讀；"
            f"產線 `{PIPELINE_STATUS_REL}`｜生命週期 `ops/template/WEEK/reports/LIFECYCLE.html`；"
            "產品管理已撤。重跑管家會覆寫。",
            "",
            "## 報表（口令刷新）",
            "",
            f"| 口令 | 檔 |",
            f"|------|-----|",
            f"| 影片產品｜產線 | `{PIPELINE_STATUS_REL}` |",
            f"| 影片列表（O25） | `ops/template/WEEK/reports/LIFECYCLE.html` |",
            f"| 市場研究｜YT 成效 | `reports/MARKET_YT_PERFORMANCE.html` |",
            f"| 市場研究｜頻道洞察 | `reports/MARKET_YT_INSIGHTS.html` |",
            "",
        ]
    )
    HUMAN_MD.write_text("\n".join(lines), encoding="utf-8")
    _write_root_report_stub()
    # 兼容舊檔名
    (RUNS / "PRODUCT_CATALOG_PANORAMA.md").write_text(
        f"全景 MD：`{HUMAN_PANORAMA_REL}`｜產線 `{PIPELINE_STATUS_REL}`｜生命週期 week/LIFECYCLE.html\n",
        encoding="utf-8",
    )
    # 分眾角色 HTML 已刪（2026-11-26）
    return HUMAN_MD


def _reports_catalog() -> dict[str, str]:
    return {
        "panorama_md": HUMAN_PANORAMA_REL,
        "pipeline": PIPELINE_STATUS_REL,
        "lifecycle": "ops/template/WEEK/reports/LIFECYCLE.html",
        "market_yt": "reports/MARKET_YT_PERFORMANCE.html",
        "market_insights": "reports/MARKET_YT_INSIGHTS.html",
    }


def _write_root_report_stub() -> None:
    """根目錄只留 MD 指標（禁再寫 HTML 跳轉 stub）。"""
    ROOT_STUB_MD.write_text(
        "\n".join(
            [
                "# 報表已集中於 `reports/`",
                "",
                f"- [{HUMAN_PANORAMA_REL}]({HUMAN_PANORAMA_REL})",
                f"- [{PIPELINE_STATUS_REL}]({PIPELINE_STATUS_REL})",
                "- [影片列表](week/LIFECYCLE.html)（碟上 `ops/template/WEEK/reports/LIFECYCLE.html`）",
                "",
            ]
        ),
        encoding="utf-8",
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="項目資源管家")
    ap.add_argument("--summary", action="store_true", help="只依現有 DB 重寫人眼全景")
    ap.add_argument(
        "--offline",
        action="store_true",
        help="只掃目錄寫庫，不跑線上刷新工人",
    )
    args = ap.parse_args()

    if args.summary:
        cat = load_catalog()
        path = write_human_panorama(cat)
        print(f"[steward] panorama → {path}", flush=True)
        print(f"[steward] panorama md only（分眾 HTML 已廢）", flush=True)
        n_week = len((load_week_catalog().get("items") or {}))
        print(
            f"portraits={len(cat.get('portraits') or {})} "
            f"episodes={len(cat.get('items') or {})} week={n_week}"
        )
        return

    # 線上需 googleapiclient：有別的 python 才 re-exec；都沒有＝軟略過（Mini／缺套件不掛整段）
    if not args.offline:
        ensure_yt_python(label="steward", fatal=False)

    print(f"[steward] DB → {catalog_path()}", flush=True)
    # 1) 掃目錄工人（本腳）
    n_ep = register_episodes()
    cat = load_catalog()
    n_por = register_portraits(cat)
    register_channel(cat)
    register_docs(cat)
    register_mail_lists(cat)
    cat["human_panorama"] = HUMAN_PANORAMA_REL
    cat["reports"] = _reports_catalog()
    save_catalog(cat)
    # 2) 線上工人（flash＋匯報分軌；缺 secrets 則軟略過；封面 CDN 重驗不需 OAuth）
    n_week = len((load_week_catalog().get("items") or {}))
    if not args.offline:
        from flash_online_refresh import (  # noqa: WPS433
            refresh as online_refresh,
            refresh_pending_thumbs,
        )

        import os as _os

        _os.environ["WORLDLENS_MARKET_STATS_SEPARATE"] = "1"
        print("[steward] → online worker（flash｜整批一次寫庫）", flush=True)
        online_refresh(dry_run=False)
        # 硬｜默認對齊訂閱：頻道 youtube_live（API 即時｜禁靠 Dropbox 舊數）
        try:
            from channel_status_refresh import refresh as channel_refresh  # noqa: WPS433

            print("[steward] → channel status（訂閱／youtube_live）", flush=True)
            channel_refresh(dry_run=False, emit_report=False)
        except Exception as e:  # noqa: BLE001
            print(
                f"[steward] WARN channel_status: {type(e).__name__}: {e}",
                flush=True,
            )
        print("[steward] → thumb CDN recheck（整批一次寫庫）", flush=True)
        refresh_pending_thumbs(dry_run=False)
        print("[steward] SKIP week_online：匯報產品包已移除", flush=True)
        # 硬｜全景正本＝線上寫完後重載；禁用掃目錄當下的舊 cat 覆寫 stats／published_at
        cat = load_catalog()
        n_week = len((load_week_catalog().get("items") or {}))
        print(
            f"[steward] post-online reload｜flash.updated_at={cat.get('updated_at')}",
            flush=True,
        )
        try:
            from market_yt_performance import sync_market_performance  # noqa: WPS433

            sync_market_performance(dry_run=False)
            print(
                "[steward] → runs/MARKET_YT_PERFORMANCE.json｜reports/MARKET_YT_PERFORMANCE.html",
                flush=True,
            )
        except Exception as e:  # noqa: BLE001
            print(f"[steward] WARN market_yt: {type(e).__name__}: {e}", flush=True)
        try:
            from market_yt_insights import sync_market_insights  # noqa: WPS433

            sync_market_insights(dry_run=False)
            print(
                "[steward] → runs/MARKET_YT_INSIGHTS.json｜reports/MARKET_YT_INSIGHTS.html",
                flush=True,
            )
        except Exception as e:  # noqa: BLE001
            print(f"[steward] WARN market_insights: {type(e).__name__}: {e}", flush=True)
            try:
                from market_yt_insights import write_insights_html  # noqa: WPS433

                write_insights_html()
            except Exception as e2:  # noqa: BLE001
                print(f"[steward] WARN insights_html: {type(e2).__name__}: {e2}", flush=True)
    else:
        print("[steward] offline：略過線上工人（flash＋匯報）", flush=True)
    # 3) 人眼全景（MD＋可點擊 HTML｜含匯報段｜必用 post-online cat）
    path = write_human_panorama(cat)
    print(
        f"[steward] portraits={n_por} episodes={n_ep} week={n_week} → {path}",
        flush=True,
    )
    print(f"[steward] panorama md only（分眾 HTML 已廢）", flush=True)
    try:
        from public_views_by_person_print import main as views_by_person_main

        views_by_person_main()
        print("[steward] → runs/PUBLIC_VIEWS_BY_PERSON.md", flush=True)
    except Exception as e:  # noqa: BLE001
        print(f"[steward] WARN views_by_person: {type(e).__name__}: {e}", flush=True)
    try:
        from catalog_report_emit import emit as report_emit

        qn = len(cat.get("queue") or []) if isinstance(cat.get("queue"), list) else 0
        nxt = "選題" if qn == 0 else f"製片×{qn}"
        report_emit(
            host="steward",
            action="update" if not args.offline else "update_offline",
            note=(
                f"episodes={n_ep} portraits={n_por} week={n_week} "
                f"queue={qn} next={nxt}"
            ),
            refresh=False,  # 全景剛寫過
        )
    except Exception as e:
        print(f"[steward] WARN report_emit: {type(e).__name__}: {e}", flush=True)


if __name__ == "__main__":
    main()
