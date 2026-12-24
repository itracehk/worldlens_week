#!/usr/bin/env python3
"""快訊產線庫工人（產品前綴 flash_｜2026-11-21）。

部件正本＝`goods/week/<產品ID>/`；本檔＝**鏡像紀錄**（工序以 run 檔為準；寫庫失敗只 WARN、不擋製片／發佈）。
環境：`WEEK_CATALOG_RECORD=0` 可全略寫庫。
路徑：ops/template/WEEK/WEEK_CATALOG.json
≠ WEEK_CATALOG／week_*；≠ RD_CATALOG。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import time
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent  # ops/template/WEEK
OPS = PKG.parents[1]  # …/ops
OUT = PKG.parents[2]  # OUT
RUNS = OUT / "runs"  # 管理庫根；episode 實體見 product_run_paths


def episode_run_dir(slug: str, item: dict[str, Any] | None = None) -> Path:
    import sys as _sys

    _sys.path.insert(0, str(OPS))
    from product_run_paths import run_dir as _run_dir  # noqa: WPS433

    if item is None:
        it = get_item(slug)
        item = it if isinstance(it, dict) else None
    return _run_dir(slug, item)
CATALOG_NAME = "WEEK_CATALOG.json"
SCHEMA = "worldlens.flash_catalog/v1"

STAGES = (
    "draft",
    "blocked",  # 有生產已入庫，但備資源／肖像未齊（禁假 pending）
    "queued",
    "producing",
    "produced",
    "publish_queued",  # 相容舊庫；新線不再寫入
    "uploading",
    "uploaded",
    "failed",
    "skipped",
    "deleted",
)

# queue[] 幽靈：已出庫／終態仍占位 → 寫庫時剔除（online／產線寫回勿把幽靈寫回去）
QUEUE_STALE_STAGES = frozenset({"uploaded", "deleted", "skipped"})


def catalog_path() -> Path:
    """正本＝產品包內 WEEK_CATALOG（禁 PRODUCT 相容）。"""
    return PKG / CATALOG_NAME


def catalog_record_enabled() -> bool:
    """庫＝可選紀錄；預設寫入，設 WEEK_CATALOG_RECORD=0 則工人只讀 run、不寫庫。"""
    v = os.environ.get("WEEK_CATALOG_RECORD", "1").strip().lower()
    return v not in ("0", "false", "no", "off")


def goods_upload_scan_enabled() -> bool:
    """列待發清單預設**不**掃 goods 樹；明示 WEEK_UPLOAD_SCAN_GOODS=1 才補掃（工人用，非 AI）。"""
    v = os.environ.get("WEEK_UPLOAD_SCAN_GOODS", os.environ.get("FLASH_UPLOAD_SCAN_GOODS", "0")).strip().lower()
    return v in ("1", "true", "yes", "on")


def goods_scan_cap() -> int:
    try:
        return max(1, min(500, int(os.environ.get("WEEK_GOODS_SCAN_MAX", "48"))))
    except ValueError:
        return 48


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _archive_stamp() -> str:
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())


def archive_catalog_item_mirror(
    slug: str,
    *,
    note: str = "goods_to_db",
    run: Path | None = None,
) -> str | None:
    """覆寫 items[slug] 前：庫鏡像快照 → goods/…/db_mirror/archive/（同 ID 先留底）。"""
    if os.environ.get("WEEK_CATALOG_RECORD", "1").strip().lower() in ("0", "false", "no"):
        return None
    cat = load_catalog()
    prev = (cat.get("items") or {}).get(slug)
    if not isinstance(prev, dict) or not prev:
        return None
    run = run or episode_run_dir(slug, prev)
    try:
        run.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"WARN archive_catalog_item_mirror mkdir: {exc}", flush=True)
        return None
    arch = run / "db_mirror" / "archive"
    try:
        arch.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"WARN archive_catalog_item_mirror arch dir: {exc}", flush=True)
        return None
    dest = arch / f"item_REV_{_archive_stamp()}.json"
    snap = json.dumps(prev, ensure_ascii=False, indent=2, default=str) + "\n"
    try:
        dest.write_text(snap, encoding="utf-8")
    except OSError as exc:
        print(f"WARN archive_catalog_item_mirror write: {exc}", flush=True)
        return None
    rel = rel_uri(dest)
    tail = f" note={note[:48]}" if note else ""
    print(f"OK archive_catalog_item_mirror slug={slug} -> {rel}{tail}", flush=True)
    return rel


def rel_uri(path: Path, *, base: Path = OUT) -> str:
    try:
        return path.resolve().relative_to(base.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def empty_item(run_slug: str) -> dict[str, Any]:
    return {
        "run": run_slug,
        "stage": "draft",
        "updated_at": _now(),
        "narration_uri": None,
        "portrait": {
            "library_slug": None,
            "file_uri": None,
            "source_uri": None,
            "attribution_uri": None,
            "meta_uri": None,
            "prompt_uri": None,
            "openart_history_id": None,
            "openart_resource_id": None,
        },
        "deliver": {
            "vertical_uri": None,
            "thumb_uri": None,
            "title_desc_uri": None,
            "cover_preview_uri": None,
        },
        # youtube.stats 僅上架／線上刷新後才寫；未上架不造空殼（瘦｜2026-11-21）
        "youtube": {
            "video_id": None,
            "watch_uri": None,
            "studio_uri": None,
            "privacy": None,  # public｜private｜unlisted｜deleted（deleted＝Studio 已刪／API 查無）
            "upload_status": None,  # uploaded｜failed｜deleted｜…
            "thumb_status": None,  # pending_after_auto_cdn｜set｜human_pass｜failed
            "title": None,
            "studio_synced_at": None,
        },
        # video_id＝產品 ID（錢）：每次上載一筆；線上刪≠抹史；禁從本陣列拿掉
        "channel_key": None,
        "channel_keys": [],
        "channel_id": None,
        "youtube_by_channel": {},
        "upload_history": [],
        # 錯誤／舊講稿封存 URI（重做勿覆寫消失）
        "narration_archive": [],
        "topic_archive": [],
        "audio_archive": [],
        "video_archive": [],
        "portrait_run_archive": [],
        "last_error": None,
        # 單集狀態表（硬｜2026-11-28｜廢 ops/TOPIC_CANDIDATES.md）
        "lifecycle": {
            "cur_no": 1,
            "cur_key": "topic",
            "topic_payload": {
                "studio_title": None,
                "gate_check": None,
                "vs_public": None,
                "hooks": [],
                "risks": None,
                "k01_at": None,
                "k02_at": None,
            },
        },
    }


def empty_catalog() -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "updated_at": _now(),
        "product_sheet": "docs/PRODUCT_SHEET.md",
        "human_panorama": "reports/PROJECT_RESOURCES.md",
        "produce_queue": [],  # 待製片（K06 intake）｜錄音／錄像
        "publish_queue": [],  # 廢 2026-11-30｜發佈不經隊列
        "queue": [],  # 相容鏡像＝produce_queue（禁當正本）
        "items": {},  # episode slug → 片子列
        "portraits": {},  # portrait library_slug → 大頭資產列
        "channel": {},  # 頻道圖／浮水印等
        "docs": {},  # 規則／說明檔指針
        # 產品代號正本（口令「產品列表」；R&D 条目另見 RD_CATALOG）
        "product_codes": {},
        # roles／commands／mail_lists → runs/OPS_CATALOG.json（項目管理庫｜2026-11-21）
    }


def load_catalog() -> dict[str, Any]:
    p = catalog_path()
    if not p.is_file():
        return empty_catalog()
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return empty_catalog()
    base = empty_catalog()
    base["updated_at"] = data.get("updated_at") or base["updated_at"]
    base["product_sheet"] = data.get("product_sheet") or base["product_sheet"]
    base["human_panorama"] = data.get("human_panorama") or base["human_panorama"]
    pq = data.get("produce_queue")
    pub = data.get("publish_queue")
    leg = data.get("queue")
    if isinstance(pq, list):
        base["produce_queue"] = [str(x) for x in pq]
    elif isinstance(leg, list):
        base["produce_queue"] = [str(x) for x in leg]
    if isinstance(pub, list):
        base["publish_queue"] = [str(x) for x in pub]
    base["queue"] = list(base["produce_queue"])
    for key in ("items", "portraits", "channel", "docs", "product_codes"):
        if isinstance(data.get(key), dict):
            base[key] = data[key]
    _normalize_queue_fields(base)
    return base


def normalize_mail_lists(raw: dict[str, Any] | None) -> dict[str, list[str]]:
    """正規化 email 清單（去空白、去重、保序）。鍵＝admin／pm／client／investor。"""
    out: dict[str, list[str]] = {
        "client": [],
        "investor": [],
        "admin": [],
        "pm": [],
    }
    if not isinstance(raw, dict):
        return out
    for key in out:
        val = raw.get(key) or []
        if isinstance(val, str):
            val = [val]
        seen: set[str] = set()
        for x in val:
            if isinstance(x, dict):
                addr = str(x.get("email") or x.get("mail") or "").strip()
            else:
                addr = str(x).strip()
            if not addr or "@" not in addr:
                continue
            low = addr.lower()
            if low in seen:
                continue
            seen.add(low)
            out[key].append(addr)
    return out


def upsert_mail_list(
    role: str,
    emails: list[str],
    *,
    replace: bool = False,
    remove: bool = False,
) -> dict[str, list[str]]:
    """改收件＝寫入 roles.<role>.emails（正本）；mail_lists 自動鏡像。

    role＝client｜investor｜admin｜pm
    """
    from product_owners import set_role_emails  # noqa: WPS433

    return set_role_emails(role, emails, replace=replace, remove=remove)


def get_mail_lists() -> dict[str, list[str]]:
    """讀收件：優先 roles.*.emails，並回寫 mail_lists 鏡像。"""
    from product_owners import ensure_owners, mail_lists_from_roles, load_roles_block  # noqa: WPS433

    try:
        return ensure_owners(persist=True)
    except Exception:
        block = load_roles_block(persist_if_seed=True)
        return mail_lists_from_roles(block.get("items") or {})


def queue_slug_is_stale(
    slug: str,
    item: dict[str, Any] | None = None,
    *,
    runs: Path | None = None,
) -> bool:
    """真待產＝否。幽靈＝.queue_done／.queue_skip／終態 stage／已有 video_id／缺 run 目錄。"""
    s = str(slug or "").strip()
    if not s:
        return True
    run = episode_run_dir(s, item if isinstance(item, dict) else None)
    if not run.is_dir():
        return True
    if (run / ".queue_done").is_file() or (run / ".queue_skip").is_file():
        return True
    if isinstance(item, dict):
        stage = str(item.get("stage") or "").strip()
        if stage in QUEUE_STALE_STAGES:
            return True
        yt = item.get("youtube") if isinstance(item.get("youtube"), dict) else {}
        if yt.get("video_id"):
            st = str(yt.get("upload_status") or yt.get("privacy") or "").lower()
            if st not in ("deleted", "missing", "superseded"):
                return True
    return False


def _normalize_queue_fields(data: dict[str, Any]) -> None:
    """隊列已廢（2026-11-30）：製片／發佈皆對產品ID＋部件檔；庫不再維護隊列。"""
    data["produce_queue"] = []
    data["publish_queue"] = []
    data["queue"] = []


def publish_queue_slug_is_stale(
    slug: str,
    item: dict[str, Any] | None = None,
    *,
    runs: Path | None = None,
) -> bool:
    """publish_queue 已廢：一律視為 stale 以清空。"""
    return True


def _slug_m02_ready(slug: str, item: dict[str, Any] | None = None) -> bool:
    """M02 可上載：有成片、內容非空、尚未 video_id。"""
    run = episode_run_dir(slug, item if isinstance(item, dict) else None)
    if not run.is_dir():
        return False
    if (run / ".queue_skip").is_file() or (run / ".publish_done").is_file():
        return False
    try:
        from flash_product_scaffold import deliver_video_mp4  # noqa: WPS433

        if deliver_video_mp4(run) is None:
            return False
    except Exception:
        return False
    try:
        from flash_product_scaffold import upload_content_empty  # noqa: WPS433

        if upload_content_empty(run):
            return False
    except Exception:
        return False
    it = item if isinstance(item, dict) else get_item(slug)
    yt = (it.get("youtube") or {}) if isinstance(it, dict) else {}
    if str(yt.get("video_id") or "").strip():
        return False
    rec = run / "deliver" / "yt_upload_result.txt"
    if rec.is_file():
        try:
            if "video_id=" in rec.read_text(encoding="utf-8", errors="replace"):
                return False
        except OSError:
            pass
    return True


def list_upload_ready_slugs(*, limit: int = 20) -> list[str]:
    """Cron 待發：預設只驗 **庫 items**（快）；無庫或補孤兒＝限次掃 goods（工人，禁 AI 廣掃）。"""
    lim = max(1, int(limit))
    scored: list[tuple[str, str]] = []
    seen: set[str] = set()
    cat = load_catalog()
    items = cat.get("items") if isinstance(cat.get("items"), dict) else {}
    for slug, it in items.items():
        if not isinstance(it, dict):
            continue
        if _slug_m02_ready(slug, it):
            seen.add(str(slug))
            scored.append((str(it.get("updated_at") or ""), str(slug)))
    scored.sort(reverse=True)
    if len(scored) >= lim and catalog_path().is_file():
        return [s for _, s in scored[:lim]]

    goods = OUT / "goods" / "flash"
    allow_goods = goods_upload_scan_enabled() or not catalog_path().is_file()
    if not (allow_goods and goods.is_dir()):
        return [s for _, s in scored[:lim]]

    cap = goods_scan_cap()
    checked = 0
    for run in sorted(goods.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        if checked >= cap or len(scored) >= lim * 3:
            break
        if not run.is_dir():
            continue
        checked += 1
        slug = run.name
        if slug in seen:
            continue
        if _slug_m02_ready(slug, None):
            seen.add(slug)
            ts = time.strftime(
                "%Y-%m-%dT%H:%M:%SZ",
                time.gmtime(run.stat().st_mtime),
            )
            scored.append((ts, slug))
    scored.sort(reverse=True)
    return [s for _, s in scored[:lim]]


def _prune_one_queue(
    data: dict[str, Any],
    key: str,
    stale_fn,
    *,
    runs: Path | None = None,
) -> list[str]:
    q = data.get(key)
    if not isinstance(q, list):
        data[key] = []
        return []
    items = data.get("items") if isinstance(data.get("items"), dict) else {}
    kept: list[str] = []
    removed: list[str] = []
    for raw in q:
        slug = str(raw).strip()
        if not slug:
            continue
        it = items.get(slug) if isinstance(items.get(slug), dict) else None
        if stale_fn(slug, it, runs=runs):
            removed.append(slug)
        else:
            kept.append(slug)
    data[key] = kept
    return removed


def prune_stale_queue(data: dict[str, Any], *, runs: Path | None = None) -> list[str]:
    """製片隊＋發佈隊剔除幽靈；回傳被剔 slug（去重）。"""
    _normalize_queue_fields(data)
    removed = _prune_one_queue(
        data, "produce_queue", queue_slug_is_stale, runs=runs
    )
    removed_pub = _prune_one_queue(
        data, "publish_queue", publish_queue_slug_is_stale, runs=runs
    )
    out = removed + [s for s in removed_pub if s not in removed]
    data["queue"] = list(data.get("produce_queue") or [])
    return out


def save_catalog(data: dict[str, Any]) -> Path | None:
    """寫入產線鏡像；失敗不拋出（工序不得因庫卡住）。

    禁把 commands／roles／mail_lists 寫回本庫（正本＝OPS_CATALOG）。
    寫前硬：prune_stale_queue（online／產線寫回勿留 uploaded／.queue_done 幽靈）。
    """
    if not catalog_record_enabled():
        return catalog_path()
    existing = {}
    p = catalog_path()
    if p.is_file():
        try:
            existing = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            existing = {}
    data = dict(data)
    for key in ("portraits", "channel", "docs", "product_codes"):
        if key not in data or not data.get(key):
            if isinstance(existing.get(key), dict) and existing[key]:
                data[key] = existing[key]
    # 硬剝離項目管理欄（若舊碼仍塞進來）
    for key in ("commands", "roles", "mail_lists"):
        data.pop(key, None)
    _normalize_queue_fields(data)
    removed = prune_stale_queue(data)
    if removed:
        print(
            f"[flash_manifest] prune_stale_queue n={len(removed)}｜"
            + ",".join(removed[:8])
            + ("…" if len(removed) > 8 else ""),
            flush=True,
        )
    data["schema"] = SCHEMA
    data["updated_at"] = _now()
    data["product_sheet"] = "docs/PRODUCT_SHEET.md"
    data["human_panorama"] = data.get("human_panorama") or "reports/PROJECT_RESOURCES.md"
    docs = data.setdefault("docs", {})
    if isinstance(docs, dict):
        docs["ops_catalog"] = "runs/OPS_CATALOG.json"
        docs["machine_db"] = "ops/template/WEEK/WEEK_CATALOG.json"
    RUNS.mkdir(parents=True, exist_ok=True)
    # 原子寫：同目錄 tmp→replace；降 Dropbox 半寫／衝突副本誤當正本
    import os

    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    try:
        os.replace(tmp, p)
        _normalize_queue_fields(data)
        _sync_intake_queue_mirror(data.get("produce_queue") or [])
        return p
    except OSError as ex:
        print(f"WARN save_catalog: {type(ex).__name__}: {ex}", flush=True)
        try:
            if tmp.is_file():
                tmp.unlink()
        except OSError:
            pass
        return None


def _sync_intake_queue_mirror(queue: list[str]) -> None:
    """INTAKE_QUEUE.txt 已 deprecated（2026-11-21）：不再同步 queue 內容。

    真相＝WEEK_CATALOG.produce_queue[]／publish_queue[]；queue_worker 分隊
    本檔只留棄用說明，避免雙寫對帳。
    """
    del queue  # 不再寫入內容
    mirror = RUNS / "INTAKE_QUEUE.txt"
    mirror.write_text(
        "# DEPRECATED 2026-11-21｜勿當正本｜真相＝ops/template/WEEK/WEEK_CATALOG.json → queue[]\n"
        "# 本檔不再同步 slug；主路徑＝python3 ops/template/WEEK/flash_manifest.py --queue\n"
        "# 殘留兼容：僅當 product_manifest 不可用時 queue_worker 才可能讀舊格式\n",
        encoding="utf-8",
    )


def get_item(slug: str) -> dict[str, Any]:
    cat = load_catalog()
    item = cat["items"].get(slug)
    if isinstance(item, dict):
        base = empty_item(slug)
        base.update(
            {
                k: v
                for k, v in item.items()
                if k not in ("portrait", "deliver", "youtube", "lifecycle")
            }
        )
        for key in ("portrait", "deliver", "youtube", "lifecycle"):
            if isinstance(item.get(key), dict):
                base[key] = {**base[key], **item[key]}
        return base
    return empty_item(slug)


def upsert_item(
    slug: str,
    item: dict[str, Any],
    *,
    enqueue: bool = False,
    queue: str = "produce",
) -> dict[str, Any]:
    cat = load_catalog()
    _normalize_queue_fields(cat)
    item = dict(item)
    item["run"] = slug
    item["updated_at"] = _now()
    cat["items"][slug] = item
    _ = enqueue, queue  # 隊列已廢；僅寫 items
    save_catalog(cat)
    return item


def patch_item(slug: str, **updates: Any) -> dict[str, Any]:
    item = get_item(slug)
    for k, v in updates.items():
        if isinstance(v, dict) and isinstance(item.get(k), dict):
            item[k] = {**item[k], **v}
        else:
            item[k] = v
    item["updated_at"] = _now()
    cat = load_catalog()
    cat["items"][slug] = item
    save_catalog(cat)
    return item


def _write_topic_current_goods(
    slug: str,
    *,
    studio_title: str,
    knife_summary: str = "",
    vs_public: str = "",
    topic_brief: str = "",
    gate_check: str = "",
) -> None:
    """K01 正本：`goods/week/<id>/topic/CURRENT.md`（庫可選鏡像）。"""
    run = episode_run_dir(slug)
    if not run.is_dir():
        return
    topic = run / "topic"
    topic.mkdir(parents=True, exist_ok=True)
    cur = topic / "CURRENT.md"
    lines = [
        f"# 快訊選題｜產品ID={slug}",
        f"大標：{studio_title.strip()}",
        "",
        "## 要点",
    ]
    if knife_summary.strip():
        lines.extend(["", f"刀：{knife_summary.strip()}"])
    if vs_public.strip():
        lines.extend(["", f"vs public：{vs_public.strip()}"])
    if topic_brief.strip():
        lines.extend(["", topic_brief.strip()])
    if gate_check.strip():
        lines.extend(["", f"gate：{gate_check.strip()}"])
    try:
        cur.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError as ex:
        print(f"WARN topic/CURRENT.md: {type(ex).__name__}: {ex}", flush=True)


def apply_topic_k01(
    slug: str,
    *,
    studio_title: str,
    gate_check: str = "",
    vs_public: str = "",
    hooks: list[str] | None = None,
    risks: str = "",
    knife_summary: str = "",
    topic_brief: str = "",
    library_slug: str | None = None,
    note: str = "",
) -> dict[str, Any]:
    """K01：寫 `topic/CURRENT.md`；可選鏡像 WEEK_CATALOG.items[slug]。"""
    item = get_item(slug)
    item["stage"] = "draft"
    item["product_code"] = "快訊"
    lc = item.setdefault("lifecycle", {})
    if isinstance(lc, dict):
        lc["cur_no"] = 1
        lc["cur_key"] = "topic"
        pl = lc.setdefault("topic_payload", {})
        if isinstance(pl, dict):
            pl["studio_title"] = studio_title.strip()
            pl["gate_check"] = (gate_check or "").strip() or None
            pl["vs_public"] = (vs_public or "").strip() or None
            pl["hooks"] = list(hooks or [])
            pl["risks"] = (risks or "").strip() or None
            pl["knife_summary"] = (knife_summary or "").strip() or None
            pl["topic_brief"] = (topic_brief or "").strip() or None
            pl["k01_at"] = _now()
        lc["cur_no"] = 2
        lc["cur_key"] = "narration"
    day = slug[:10]
    title_full = studio_title if "年" in studio_title and "月" in studio_title else None
    if not title_full:
        parts = [p.strip() for p in studio_title.split("｜") if p.strip()]
        if len(parts) >= 2 and day[:4].isdigit():
            y, mo, d = day.split("-")
            title_full = f"{parts[0]}｜{parts[1]}｜{int(y)}年{int(mo)}月{int(d)}日"
        else:
            title_full = studio_title
    yt = item.setdefault("youtube", {})
    if isinstance(yt, dict):
        yt["title"] = title_full
    if library_slug:
        pr = item.setdefault("portrait", {})
        if isinstance(pr, dict):
            pr["library_slug"] = library_slug
    if note:
        item["topic_note"] = note[:480]
        m = re.search(r"#\s*(\d+)", note)
        if m and isinstance(lc, dict):
            rank = int(m.group(1))
            lc["topic_rank"] = rank
            lc["topic_recommend"] = rank == 1
    _write_topic_current_goods(
        slug,
        studio_title=studio_title,
        knife_summary=knife_summary,
        vs_public=vs_public,
        topic_brief=topic_brief,
        gate_check=gate_check,
    )
    item = upsert_item(slug, item, enqueue=False)
    try:
        from flash_week_title_desc import refresh_title_desc_draft  # noqa: WPS433

        refresh_title_desc_draft(slug, reason="k01")
    except Exception as exc:  # noqa: BLE001
        print(f"WARN title_desc_draft k01: {exc}", flush=True)
    return item


def apply_topic_k02_lock(slug: str) -> dict[str, Any]:
    """K02：①→②（鎖題）。"""
    item = get_item(slug)
    lc = item.setdefault("lifecycle", {})
    if isinstance(lc, dict):
        lc["cur_no"] = 2
        lc["cur_key"] = "narration"
        pl = lc.setdefault("topic_payload", {})
        if isinstance(pl, dict):
            pl["k02_at"] = _now()
    return patch_item(slug, lifecycle=lc)


def apply_wip_discard(slug: str, *, reason: str = "") -> dict[str, Any]:
    """**已廢**（2026-11-30）｜候選廢。"""
    _ = slug, reason
    raise ValueError("候選廢已撤（2026-11-30）｜請手改 catalog／run")


def apply_wip_revive(slug: str, *, note: str = "") -> dict[str, Any]:
    """**已廢**（2026-11-30）｜候選復活。"""
    _ = slug, note
    raise ValueError("候選復活已撤（2026-11-30）｜請手改 catalog")


def _pick_narration_file(audio: Path) -> Path | None:
    if not audio.is_dir():
        return None
    for name in ("narration_v2_hormone.txt", "narration_chunks.txt"):
        p = audio / name
        if p.is_file():
            return p
    cands = sorted(audio.glob("narration_*.txt"))
    return cands[0] if cands else None


def append_part_archive(slug: str, key: str, entry: dict[str, Any]) -> None:
    """寫入 items[slug].<key>[]；失敗不擋路。"""
    try:
        item = get_item(slug)
        arr = item.setdefault(key, [])
        if isinstance(arr, list):
            arr.append(entry)
            upsert_item(slug, item, enqueue=False)
    except Exception as exc:  # noqa: BLE001
        print(f"WARN append_part_archive: {exc}", flush=True)


def apply_narration_write_snapshot(slug: str, *, note: str = "") -> dict[str, Any]:
    """K03 每次寫稿收尾：複製講稿→audio/archive＋`narration_archive`（不論是否採用）。"""
    try:
        from flash_part_archive import archive_part  # noqa: WPS433

        archive_part(slug, "narration", note=note or "pre_write")
    except Exception:
        pass
    item = get_item(slug)
    run = episode_run_dir(slug, item)
    audio = run / "audio"
    src = _pick_narration_file(audio)
    if not src:
        return item
    arch = audio / "archive"
    arch.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    dest = arch / f"{src.stem}_REV_{stamp}{src.suffix}"
    shutil.copy2(src, dest)
    canon = rel_uri(src)
    snap = rel_uri(dest)
    na = item.setdefault("narration_archive", [])
    if isinstance(na, list):
        na.append(
            {
                "uri": snap,
                "saved_at": _now(),
                "note": (note or "").strip()[:280] or None,
                "kind": "write_snapshot",
                "source_uri": canon,
            }
        )
    item["narration_uri"] = canon
    item = upsert_item(slug, item, enqueue=False)
    try:
        from flash_week_title_desc import refresh_title_desc_draft  # noqa: WPS433

        refresh_title_desc_draft(slug, reason="k03")
    except Exception as exc:  # noqa: BLE001
        print(f"WARN title_desc_draft k03: {exc}", flush=True)
    return item


def apply_narration_discard(slug: str, *, reason: str = "") -> dict[str, Any]:
    """**已廢**（2026-11-30）｜講稿作廢。"""
    _ = slug, reason
    raise ValueError("作廢講稿已撤（2026-11-30）｜請手改 runs/…/audio")


def dequeue(slug: str, *, queue: str = "produce") -> None:
    cat = load_catalog()
    _normalize_queue_fields(cat)
    key = "publish_queue" if queue == "publish" else "produce_queue"
    cat[key] = [s for s in cat.get(key) or [] if s != slug]
    if queue == "produce":
        cat["queue"] = list(cat["produce_queue"])
    item = cat["items"].get(slug)
    if isinstance(item, dict):
        cat["items"][slug] = item
    save_catalog(cat)


def list_queue() -> list[str]:
    """製片隊（相容舊名 queue）。"""
    cat = load_catalog()
    _normalize_queue_fields(cat)
    return list(cat.get("produce_queue") or [])


def list_publish_queue() -> list[str]:
    cat = load_catalog()
    _normalize_queue_fields(cat)
    return list(cat.get("publish_queue") or [])


def enqueue_publish(slug: str) -> int:
    """相容舊 CLI：只驗 M02 就緒（以 goods 部件為準），不入 publish_queue。"""
    slug = str(slug).strip()
    if _slug_m02_ready(slug, None):
        it = get_item(slug) or {}
        if str(it.get("stage") or "") == "publish_queued":
            patch_item(slug, stage="produced")
        print(
            f"OK upload_ready（無隊列）: {slug}｜口令 快訊發佈／run_episode --upload-only",
            flush=True,
        )
        return 0
    run = episode_run_dir(slug)
    if not run.is_dir():
        print(f"FAIL: run 不存在 {run}", flush=True)
        return 1
    from flash_product_scaffold import upload_content_empty  # noqa: WPS433

    empty = upload_content_empty(run)
    if empty:
        print("FAIL: 上载内容未就绪: " + "; ".join(empty), flush=True)
        return 1
    print("FAIL: 未成片或已上載", flush=True)
    return 1


def resolve_out_uri(uri: str | None) -> Path | None:
    if not uri:
        return None
    p = Path(uri)
    if p.is_file():
        return p
    q = OUT / uri
    return q if q.is_file() else None


def portrait_file_from_catalog(slug: str) -> Path | None:
    return resolve_out_uri((get_item(slug).get("portrait") or {}).get("file_uri"))


def _first_narration(run: Path) -> Path | None:
    audio = run / "audio"
    if not audio.is_dir():
        return None
    for name in ("narration_v2_hormone.txt", "narration_chunks.txt"):
        p = audio / name
        if p.is_file():
            return p
    cands = sorted(audio.glob("narration_*.txt"))
    return cands[0] if cands else None


def _parse_meta_openart(meta: Path) -> tuple[str | None, str | None, str | None]:
    if not meta.is_file():
        return None, None, None
    text = meta.read_text(encoding="utf-8", errors="replace")
    hid = rid = src = None
    m = re.search(r"historyId[：:]\s*`?([A-Za-z0-9_-]+)`?", text)
    if m:
        hid = m.group(1)
    m = re.search(r"resourceId[：:]\s*`?([A-Za-z0-9_-]+)`?", text)
    if m:
        rid = m.group(1)
    m = re.search(r"https?://\S+", text)
    if m:
        src = m.group(0).rstrip("）)。,]")
    return hid, rid, src


def build_item_once(
    run: Path,
    *,
    portrait_file: Path,
    library_slug: str,
) -> dict[str, Any]:
    """備資源：只為本 slug 填一列進總表（可讀該 slug 庫目錄一次）。"""
    slug = run.name
    item = get_item(slug)
    narr = _first_narration(run)
    lib_dir = OPS / "assets" / "portraits" / library_slug
    attr = lib_dir / "ATTRIBUTION.txt"
    meta = lib_dir / "META.md"
    prompt = lib_dir / "PROMPT.txt"
    hid, rid, src_meta = _parse_meta_openart(meta)
    src_attr = None
    if attr.is_file():
        am = re.search(
            r"https?://\S+",
            attr.read_text(encoding="utf-8", errors="replace"),
        )
        if am:
            src_attr = am.group(0).rstrip("）)。,]")

    item["narration_uri"] = rel_uri(narr) if narr else None
    item["portrait"] = {
        "library_slug": library_slug,
        "file_uri": rel_uri(portrait_file),
        "source_uri": src_attr or src_meta,
        "attribution_uri": rel_uri(attr) if attr.is_file() else None,
        "meta_uri": rel_uri(meta) if meta.is_file() else None,
        "prompt_uri": rel_uri(prompt) if prompt.is_file() else None,
        "openart_history_id": hid,
        "openart_resource_id": rid,
    }
    from flash_product_scaffold import deliver_video_mp4  # noqa: WPS433

    mp4 = deliver_video_mp4(run)
    thumb = run / "deliver" / "week_thumb.jpg"
    if not thumb.is_file():
        thumb = run / "deliver" / "thumb.jpg"
    title = run / "deliver" / "week_yt_title_desc.txt"
    if not title.is_file():
        title = run / "deliver" / "yt_title_desc.txt"
    cover = run / "deliver" / "cover_preview_topic.png"
    vuri = rel_uri(mp4) if mp4 else item["deliver"].get("vertical_uri")
    item["deliver"] = {
        "video_uri": vuri,
        "vertical_uri": vuri,
        "thumb_uri": rel_uri(thumb) if thumb.is_file() else item["deliver"].get("thumb_uri"),
        "title_desc_uri": rel_uri(title) if title.is_file() else item["deliver"].get("title_desc_uri"),
        "cover_preview_uri": rel_uri(cover)
        if cover.is_file()
        else item["deliver"].get("cover_preview_uri"),
    }
    from preflight_upload import read_upload_result_kv  # noqa: WPS433

    kv = read_upload_result_kv(run)
    vid = str(kv.get("video_id") or "").strip()
    if vid:
        title_txt = None
        if title.is_file():
            lines = title.read_text(encoding="utf-8", errors="replace").splitlines()
            for i, line in enumerate(lines):
                if "標題" in line and i + 1 < len(lines):
                    title_txt = lines[i + 1].strip()
                    break
        thumb_v = str(kv.get("thumb") or "").strip() or None
        privacy_v = str(kv.get("privacy") or "").strip() or None
        prev_yt = item.get("youtube") or {}
        gone = {
            (prev_yt.get("privacy") or ""),
            (prev_yt.get("upload_status") or ""),
            (item.get("stage") or ""),
        }
        # 線上已確認刪除：禁被本地上傳收據覆寫回 private／uploaded
        if gone & {"deleted", "missing"}:
            item["stage"] = "deleted"
            item["youtube"] = {
                **prev_yt,
                "video_id": vid,
                "watch_uri": kv.get("watch") or f"https://youtu.be/{vid}",
                "studio_uri": kv.get("studio")
                or f"https://studio.youtube.com/video/{vid}/edit",
                "privacy": "deleted",
                "upload_status": "deleted",
                "thumb_status": thumb_v or prev_yt.get("thumb_status"),
                "title": title_txt or prev_yt.get("title"),
            }
        else:
            # 保留線上已寫的 stats／published_at（掃目錄收據禁抹）
            new_yt: dict[str, Any] = {
                **prev_yt,
                "video_id": vid,
                "watch_uri": kv.get("watch") or f"https://youtu.be/{vid}",
                "studio_uri": kv.get("studio")
                or f"https://studio.youtube.com/video/{vid}/edit",
                "privacy": privacy_v or prev_yt.get("privacy"),
                "upload_status": "uploaded",
                "thumb_status": thumb_v or prev_yt.get("thumb_status"),
                "title": title_txt or prev_yt.get("title"),
                "studio_synced_at": prev_yt.get("studio_synced_at") or _now(),
            }
            item["youtube"] = new_yt
            item["stage"] = "uploaded"
    return item


def _read_run_library_slug(run: Path) -> str:
    p = run / "assets" / "portrait_library_slug.txt"
    if not p.is_file():
        return ""
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            return s
    return ""


def _strip_studio_title_markup(raw: str) -> str:
    t = (raw or "").strip()
    t = t.replace("`", "").strip()
    t = re.sub(r"^\*\*|\*\*$", "", t).strip()
    return t


def _studio_title_from_topic_text(text: str) -> str:
    """CURRENT.md：Studio【標題】／大標／`- **studio_title:**`（外 AI 選題條列）。"""
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        m = re.match(
            r"^[-*•\s]*\*{0,2}studio_title\*{0,2}\s*[：:]\s*(.+)$",
            s,
            flags=re.I,
        )
        if m:
            t = _strip_studio_title_markup(m.group(1))
            if t and not t.startswith("（"):
                return t
        key_hit = (
            "Studio【標題】" in s
            or "Studio[標題]" in s
            or "大标" in s
            or "大標" in s
        )
        if not key_hit:
            continue
        if "：" in s:
            t = _strip_studio_title_markup(s.split("：", 1)[-1])
        elif ":" in s:
            t = _strip_studio_title_markup(s.split(":", 1)[-1])
        else:
            t = ""
        if t and not t.startswith("（"):
            return t
    return ""


def studio_title_from_run(run: Path) -> str:
    """從部件樹讀 Studio 大標（庫跟 run 時用｜goods 正本）。"""
    tpath = run / "topic" / "CURRENT.md"
    if tpath.is_file():
        try:
            t = _studio_title_from_topic_text(
                tpath.read_text(encoding="utf-8", errors="replace")
            )
            if t:
                return t
        except OSError:
            pass
    for name in ("week_yt_title_desc.txt", "yt_title_desc.txt"):
        ytd = run / "deliver" / name
        if not ytd.is_file():
            continue
        lines = ytd.read_text(encoding="utf-8", errors="replace").splitlines()
        for i, line in enumerate(lines):
            if line.strip() == "【標題】" and i + 1 < len(lines):
                t = _strip_studio_title_markup(lines[i + 1])
                if t:
                    return t
    readme = run / "README.md"
    if readme.is_file():
        from flash_run_readme import parse_readme_bullets  # noqa: WPS433

        bullets = parse_readme_bullets(
            readme.read_text(encoding="utf-8", errors="replace")
        )
        t = _strip_studio_title_markup(bullets.get("標題") or "")
        if t:
            return t
    return ""


def topic_fields_from_current_text(text: str) -> dict[str, str]:
    """從 topic/CURRENT.md 抽鏡像欄（導入後覆寫庫舊刀／要点）。"""
    out: dict[str, str] = {}
    studio = _studio_title_from_topic_text(text)
    if studio:
        out["studio_title"] = studio
    knife = ""
    vs = ""
    stage_name = ""
    for line in text.splitlines():
        s = line.strip()
        if "主線一句" in s and ("：" in s or ":" in s):
            knife = _strip_studio_title_markup(
                s.split("：" if "：" in s else ":", 1)[-1]
            )
        elif s.startswith("刀：") or s.startswith("刀:"):
            knife = _strip_studio_title_markup(s.split("：" if "：" in s else ":", 1)[-1])
        elif "階段名稱" in s and ("：" in s or ":" in s):
            stage_name = _strip_studio_title_markup(
                s.split("：" if "：" in s else ":", 1)[-1]
            )
        elif s.startswith("vs public") or s.startswith("vs public："):
            vs = _strip_studio_title_markup(
                s.split("：" if "：" in s else ":", 1)[-1]
            )
    if knife:
        out["knife_summary"] = knife
    elif stage_name:
        out["knife_summary"] = stage_name
    if vs:
        out["vs_public"] = vs
    # 要点＝階段要點清單段（無則留空，避免沿用庫舊 brief）
    brief_lines: list[str] = []
    in_brief = False
    for line in text.splitlines():
        if re.match(r"^##\s*階段要點", line.strip()) or re.match(
            r"^##\s*要点", line.strip()
        ):
            in_brief = True
            continue
        if in_brief and line.strip().startswith("##"):
            break
        if in_brief:
            brief_lines.append(line)
    brief = "\n".join(brief_lines).strip()
    if brief:
        out["topic_brief"] = brief[:4000]
    elif stage_name:
        out["topic_brief"] = stage_name
    return out


def apply_topic_payload_from_run(slug: str, run: Path | None = None) -> dict[str, Any]:
    """goods topic/CURRENT.md → 覆寫庫 topic_payload（禁留舊刀當選題）。"""
    run = run or episode_run_dir(slug)
    item = get_item(slug)
    tpath = run / "topic" / "CURRENT.md"
    if not tpath.is_file():
        return item
    try:
        text = tpath.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return item
    fields = topic_fields_from_current_text(text)
    if not fields:
        return item
    lc = item.setdefault("lifecycle", {})
    if not isinstance(lc, dict):
        return item
    pl = lc.setdefault("topic_payload", {})
    if not isinstance(pl, dict):
        return item
    for k, v in fields.items():
        if v:
            pl[k] = v
    if fields.get("studio_title"):
        item["title"] = fields["studio_title"]
    return upsert_item(slug, item, enqueue=False)


def sync_item_from_run(slug: str, run: Path | None = None) -> dict[str, Any]:
    """部件樹正本 → 鏡像寫回 items[slug]（手改 run 後跑此工人；庫不得擋工序）。"""
    run = run or episode_run_dir(slug)
    if not run.is_dir():
        return get_item(slug)
    archive_catalog_item_mirror(slug, note="sync_item_from_run", run=run)
    item = get_item(slug)
    studio = studio_title_from_run(run)
    lib = _read_run_library_slug(run)
    if lib:
        pr = item.setdefault("portrait", {})
        if isinstance(pr, dict):
            pr["library_slug"] = lib
    port = run / "assets" / "portrait.jpg"
    if port.is_file() and port.stat().st_size > 64 and lib:
        item = build_item_once(run, portrait_file=port, library_slug=lib)
    else:
        if port.is_file() and port.stat().st_size > 64:
            pr = item.setdefault("portrait", {})
            if isinstance(pr, dict):
                pr["file_uri"] = rel_uri(port)
        narr = _first_narration(run)
        if narr:
            item["narration_uri"] = rel_uri(narr)
        from flash_product_scaffold import deliver_video_mp4  # noqa: WPS433

        mp4 = deliver_video_mp4(run)
        thumb = run / "deliver" / "week_thumb.jpg"
        if not thumb.is_file():
            thumb = run / "deliver" / "thumb.jpg"
        title = run / "deliver" / "week_yt_title_desc.txt"
        if not title.is_file():
            title = run / "deliver" / "yt_title_desc.txt"
        cover = run / "deliver" / "cover_preview_topic.png"
        vuri = rel_uri(mp4) if mp4 else None
        item["deliver"] = {
            **(item.get("deliver") if isinstance(item.get("deliver"), dict) else {}),
            "video_uri": vuri,
            "vertical_uri": vuri,
            "thumb_uri": rel_uri(thumb) if thumb.is_file() else None,
            "title_desc_uri": rel_uri(title) if title.is_file() else None,
            "cover_preview_uri": rel_uri(cover) if cover.is_file() else None,
        }
    if studio:
        item["title"] = studio
        lc = item.setdefault("lifecycle", {})
        if isinstance(lc, dict):
            pl = lc.setdefault("topic_payload", {})
            if isinstance(pl, dict):
                pl["studio_title"] = studio
    # CURRENT 在則覆寫刀／要点（禁庫舊選題殘留）
    if (run / "topic" / "CURRENT.md").is_file():
        fields = topic_fields_from_current_text(
            (run / "topic" / "CURRENT.md").read_text(encoding="utf-8", errors="replace")
        )
        if fields:
            lc = item.setdefault("lifecycle", {})
            if isinstance(lc, dict):
                pl = lc.setdefault("topic_payload", {})
                if isinstance(pl, dict):
                    for k, v in fields.items():
                        if v:
                            pl[k] = v
            if fields.get("studio_title"):
                item["title"] = fields["studio_title"]
    try:
        from flash_upload_history_goods import apply_upload_history_from_goods  # noqa: WPS433

        item = apply_upload_history_from_goods(slug, run, item)
    except Exception:
        pass
    try:
        from flash_product_discard import (  # noqa: WPS433
            is_discarded_goods,
            sync_discard_from_goods,
        )

        sync_discard_from_goods(slug, run)
        fresh = get_item(slug)
        if is_discarded_goods(slug, run):
            return fresh
        if str(fresh.get("stage") or "") != str(item.get("stage") or ""):
            item["stage"] = fresh.get("stage")
            item["last_error"] = fresh.get("last_error")
            item["topic_note"] = fresh.get("topic_note")
    except Exception:
        pass
    return upsert_item(slug, item, enqueue=False)


def sync_deliver_uris(slug: str, run: Path | None = None) -> dict[str, Any]:
    """產片後：把本集 deliver／講稿 URI 寫回總表（不掃其他集）。"""
    run = run or episode_run_dir(slug)
    item = get_item(slug)
    narr = _first_narration(run)
    if narr:
        item["narration_uri"] = rel_uri(narr)
    from flash_product_scaffold import deliver_video_mp4  # noqa: WPS433

    mp4 = deliver_video_mp4(run)
    thumb = run / "deliver" / "week_thumb.jpg"
    if not thumb.is_file():
        thumb = run / "deliver" / "thumb.jpg"
    title = run / "deliver" / "week_yt_title_desc.txt"
    if not title.is_file():
        title = run / "deliver" / "yt_title_desc.txt"
    cover = run / "deliver" / "cover_preview_topic.png"
    vuri = rel_uri(mp4) if mp4 else (item.get("deliver") or {}).get("vertical_uri")
    item["deliver"] = {
        **item.get("deliver", {}),
        "video_uri": vuri,
        "vertical_uri": vuri,
        "thumb_uri": rel_uri(thumb) if thumb.is_file() else item["deliver"].get("thumb_uri"),
        "title_desc_uri": rel_uri(title) if title.is_file() else item["deliver"].get("title_desc_uri"),
        "cover_preview_uri": rel_uri(cover)
        if cover.is_file()
        else item["deliver"].get("cover_preview_uri"),
    }
    return upsert_item(slug, item, enqueue=False)


def effective_youtube(it: dict[str, Any]) -> dict[str, Any]:
    """合併 youtube／youtube_by_channel／upload_history｜報表與通知用。"""
    yt = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
    if str(yt.get("video_id") or "").strip():
        return dict(yt)
    ybc = it.get("youtube_by_channel")
    if isinstance(ybc, dict):
        keys = [str(k) for k in (it.get("channel_keys") or []) if str(k).strip()]
        scan_keys = keys + [k for k in ybc if k not in keys]
        for ck in scan_keys:
            ent = ybc.get(ck)
            if not isinstance(ent, dict):
                continue
            vid = str(ent.get("video_id") or "").strip()
            if vid:
                return {**yt, **ent}
        for ent in ybc.values():
            if isinstance(ent, dict) and str(ent.get("video_id") or "").strip():
                return {**yt, **ent}
    hist = it.get("upload_history") if isinstance(it.get("upload_history"), list) else []
    for h in reversed(hist):
        if not isinstance(h, dict):
            continue
        vid = str(h.get("video_id") or "").strip()
        if not vid:
            continue
        rec = h.get("receipt") if isinstance(h.get("receipt"), dict) else {}
        return {
            **yt,
            "video_id": vid,
            "privacy": h.get("privacy") or rec.get("privacy") or yt.get("privacy"),
            "watch_uri": rec.get("watch") or yt.get("watch_uri") or f"https://youtu.be/{vid}",
            "studio_uri": rec.get("studio")
            or yt.get("studio_uri")
            or f"https://studio.youtube.com/video/{vid}/edit",
            "upload_status": h.get("upload_status") or rec.get("upload_status") or "uploaded",
            "thumb_status": rec.get("thumb") or h.get("thumb_status") or yt.get("thumb_status"),
            "title": h.get("title") or rec.get("title") or yt.get("title"),
            "studio_synced_at": h.get("studio_synced_at") or yt.get("studio_synced_at"),
        }
    return dict(yt)


_THUMB_LEGACY_OK = frozenset({"api_set_studio_check", "api_set_cdn_fail"})
_THUMB_RECEIPT_OK = frozenset({"api_set", "human_pass", "verified", "user_done"})


def reconcile_thumb_ship_labels() -> dict[str, Any]:
    """產線出貨表前：收據 thumb 與庫對齊；舊 api_set_studio_check → api_set。"""
    import sys as _sys

    _sys.path.insert(0, str(PKG))
    from preflight_upload import read_upload_result_kv  # noqa: WPS433

    changed: list[str] = []
    cat = load_catalog()
    for slug, it in list((cat.get("items") or {}).items()):
        if not isinstance(it, dict) or str(it.get("stage") or "") != "uploaded":
            continue
        eff = effective_youtube(it)
        vid = str(eff.get("video_id") or "").strip()
        if not vid:
            continue
        cur = str(eff.get("thumb_status") or "").strip()
        new: str | None = None
        if cur in _THUMB_LEGACY_OK:
            new = "api_set"
        run = episode_run_dir(slug, it)
        if run.is_dir():
            rec = read_upload_result_kv(run)
            rt = str(rec.get("thumb") or "").strip()
            if rt in _THUMB_RECEIPT_OK and cur in (
                "",
                "pending_cover",
                "pending_after_auto_cdn",
                "pending",
            ):
                new = rt
        if not new or new == cur:
            continue
        record_studio(
            slug,
            video_id=vid,
            thumb_status=new,
            privacy=eff.get("privacy"),
            title=eff.get("title"),
            upload_status=str(eff.get("upload_status") or "uploaded"),
            stage="uploaded",
        )
        it2 = get_item(slug)
        err = str(it2.get("last_error") or "")
        if err.startswith("queue_worker rc=") and new in _THUMB_RECEIPT_OK:
            patch_item(slug, last_error=None)
        changed.append(slug)
    return {"n": len(changed), "slugs": changed[:30]}


def reconcile_upload_stages() -> dict[str, Any]:
    """修正 stage／primary youtube：已有上載卻誤標 failed／produced 或 youtube 空白。"""
    fixed: list[str] = []
    promoted: list[str] = []
    cat = load_catalog()
    for slug, it in (cat.get("items") or {}).items():
        if not isinstance(it, dict):
            continue
        stage = str(it.get("stage") or "")
        if stage in ("deleted", "skipped"):
            continue
        eff = effective_youtube(it)
        vid = str(eff.get("video_id") or "").strip()
        if not vid or str(eff.get("upload_status") or "") != "uploaded":
            continue
        prev = it.get("youtube") if isinstance(it.get("youtube"), dict) else {}
        if not str(prev.get("video_id") or "").strip():
            it["youtube"] = {**prev, **{k: v for k, v in eff.items() if v is not None}}
            promoted.append(slug)
        if stage not in ("uploaded",):
            it["stage"] = "uploaded"
            fixed.append(slug)
        upsert_item(slug, it, enqueue=False)
    if fixed or promoted:
        save_catalog(cat)
    return {
        "fixed_n": len(fixed),
        "promoted_n": len(promoted),
        "slugs": fixed[:50],
        "promoted": promoted[:50],
    }


def mark_failed(slug: str, reason: str) -> dict[str, Any]:
    item = get_item(slug)
    eff = effective_youtube(item)
    vid = str(eff.get("video_id") or "").strip()
    if vid and str(eff.get("upload_status") or "") == "uploaded":
        prev = item.get("youtube") if isinstance(item.get("youtube"), dict) else {}
        if not str(prev.get("video_id") or "").strip():
            item["youtube"] = {**prev, **{k: v for k, v in eff.items() if v is not None}}
        item["stage"] = "uploaded"
        item["last_error"] = reason[:500]
        item["updated_at"] = _now()
        return upsert_item(slug, item, enqueue=False)
    return patch_item(slug, stage="failed", last_error=reason[:500])


def _upsert_upload_history(
    hist: list[dict[str, Any]],
    *,
    video_id: str,
    privacy: str | None,
    upload_status: str | None,
    title: str | None,
    extra: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """產品 ID 史：同 video_id 合併更新；永不刪列。"""
    out: list[dict[str, Any]] = []
    found = False
    for row in hist:
        if not isinstance(row, dict):
            continue
        if row.get("video_id") == video_id:
            merged = dict(row)
            if privacy is not None:
                merged["privacy"] = privacy
            if upload_status is not None:
                merged["upload_status"] = upload_status
            if title is not None:
                merged["title"] = title
            merged["watch_uri"] = f"https://youtu.be/{video_id}"
            merged["studio_uri"] = f"https://studio.youtube.com/video/{video_id}/edit"
            merged["updated_at"] = _now()
            if extra:
                merged.update(extra)
            out.append(merged)
            found = True
        else:
            out.append(row)
    if not found:
        row = {
            "video_id": video_id,
            "privacy": privacy,
            "upload_status": upload_status,
            "title": title,
            "watch_uri": f"https://youtu.be/{video_id}",
            "studio_uri": f"https://studio.youtube.com/video/{video_id}/edit",
            "recorded_at": _now(),
            "updated_at": _now(),
        }
        if extra:
            row.update(extra)
        out.append(row)
    return out


def apply_studio_to_item(
    item: dict[str, Any],
    *,
    video_id: str,
    privacy: str | None = None,
    thumb_status: str | None = None,
    title: str | None = None,
    upload_status: str = "uploaded",
    stage: str | None = "uploaded",
    stats: dict[str, Any] | None = None,
    published_at: str | None = None,
    publish_channel_id: str | None = None,
    publish_youtube_channel_id: str | None = None,
    publish_secrets_slot: str | None = None,
    for_channel_key: str | None = None,
    primary_youtube: bool = True,
    product_code: str | None = None,
) -> dict[str, Any]:
    """就地回寫 Studio 欄（不 load／save 庫）。線上整批＝多次呼叫後一次 save_catalog。

    硬｜video_id＝該次上載 ID；upload_history／youtube_by_channel 釘 product_code＋channel。
    published_at＝YouTube snippet.publishedAt（與 Studio「日期」對齊｜首次寫入後禁被覆寫成同步戳）。
    """
    pcode = (product_code or item.get("product_code") or "快訊").strip() or "快訊"
    ck_publish = for_channel_key or publish_channel_id
    prev_yt = item.get("youtube") or {}
    prev_vid = (prev_yt.get("video_id") or "").strip()
    hist = list(item.get("upload_history") or [])

    # 現行欄即將被新 ID 覆寫時：先把舊產品 ID 釘進歷史（若尚不在）
    if prev_vid and prev_vid != video_id:
        hist = _upsert_upload_history(
            hist,
            video_id=prev_vid,
            privacy=prev_yt.get("privacy"),
            upload_status=prev_yt.get("upload_status") or "superseded",
            title=prev_yt.get("title"),
            extra={"superseded_by": video_id, "note": "replaced_by_new_upload"},
        )

    prev_hist = next(
        (
            r
            for r in hist
            if isinstance(r, dict) and str(r.get("video_id") or "").strip() == video_id
        ),
        None,
    )
    prev_receipt = (
        dict(prev_hist.get("receipt") or {}) if isinstance(prev_hist, dict) else {}
    )
    # 首次上載戳：有則保留；禁線上刷新每次改成 _now()（否則「最近上載」被同步戳污染）
    first_uploaded = str(prev_receipt.get("uploaded_at") or "").strip() or _now()
    receipt = {
        "video_id": video_id,
        "privacy": privacy,
        "studio": f"https://studio.youtube.com/video/{video_id}/edit",
        "watch": f"https://youtu.be/{video_id}",
        "thumb": thumb_status,
        "uploaded_at": first_uploaded,
        "upload_status": upload_status,
        "title": title if title is not None else prev_yt.get("title"),
    }
    hist_extra: dict[str, Any] = {
        "receipt": receipt,
        "product_code": pcode,
        "channel_key": ck_publish,
        "channel_id": publish_youtube_channel_id,
    }
    # 缺 recorded_at 時用 published_at／首次 uploaded_at 補（只
    if isinstance(prev_hist, dict) and not str(prev_hist.get("recorded_at") or "").strip():
        seed = (published_at or prev_yt.get("published_at") or first_uploaded or "").strip()
        if seed:
            hist_extra["recorded_at"] = seed
    hist = _upsert_upload_history(
        hist,
        video_id=video_id,
        privacy=privacy,
        upload_status=upload_status,
        title=title if title is not None else prev_yt.get("title"),
        extra=hist_extra,
    )

    # 合併寫入：保留既有 stats／published_at（除非本次顯式帶新值）
    yt: dict[str, Any] = {
        **prev_yt,
        "video_id": video_id,
        "watch_uri": f"https://youtu.be/{video_id}",
        "studio_uri": f"https://studio.youtube.com/video/{video_id}/edit",
        "upload_status": upload_status,
        "studio_synced_at": _now(),
    }
    if privacy is not None:
        yt["privacy"] = privacy
    if thumb_status is not None:
        yt["thumb_status"] = thumb_status
    if title is not None:
        yt["title"] = title
    elif not str(yt.get("title") or "").strip():
        for h in reversed(hist):
            if isinstance(h, dict):
                t = str(h.get("title") or "").strip()
                if t:
                    yt["title"] = t
                    break
    # published_at：新值優先；否則保留舊值
    pub = (published_at or "").strip() or str(prev_yt.get("published_at") or "").strip()
    if pub:
        yt["published_at"] = pub
    if stats is not None:
        st = dict(stats)
        st.setdefault("synced_at", _now())
        yt["stats"] = st
    ck = ck_publish
    if ck:
        by = item.get("youtube_by_channel")
        if not isinstance(by, dict):
            by = {}
        by[str(ck)] = {
            "product_code": pcode,
            "channel_key": str(ck),
            "channel_id": publish_youtube_channel_id,
            "video_id": video_id,
            "watch_uri": f"https://youtu.be/{video_id}",
            "studio_uri": f"https://studio.youtube.com/video/{video_id}/edit",
            "privacy": privacy,
            "upload_status": upload_status,
            "thumb_status": thumb_status,
            "title": title if title is not None else prev_yt.get("title"),
            "studio_synced_at": _now(),
        }
        item["youtube_by_channel"] = by
        keys = [str(k) for k in (item.get("channel_keys") or []) if str(k).strip()]
        if not keys and ck:
            keys = [str(ck)]
        if ck and str(ck) not in keys:
            keys.append(str(ck))
        item["channel_keys"] = keys

    if primary_youtube:
        item["youtube"] = yt
    item["upload_history"] = hist
    item["updated_at"] = _now()
    if stage:
        item["stage"] = stage
    if publish_channel_id or publish_youtube_channel_id or publish_secrets_slot:
        from channel_registry import stamp_item_channel_fields  # noqa: WPS433

        stamp_item_channel_fields(
            item,
            channel_key=publish_channel_id,
            youtube_channel_id=publish_youtube_channel_id,
            secrets_slot=publish_secrets_slot,
        )
    return item


def record_studio(
    slug: str,
    *,
    video_id: str,
    privacy: str | None = None,
    thumb_status: str | None = None,
    title: str | None = None,
    upload_status: str = "uploaded",
    stage: str | None = "uploaded",
    stats: dict[str, Any] | None = None,
    published_at: str | None = None,
    publish_channel_id: str | None = None,
    publish_youtube_channel_id: str | None = None,
    publish_secrets_slot: str | None = None,
    for_channel_key: str | None = None,
    primary_youtube: bool = True,
    product_code: str | None = None,
) -> dict[str, Any]:
    """單集回寫（load→apply→save）。線上刷新請用 apply_studio_to_item＋一次 save。"""
    item = get_item(slug)
    apply_studio_to_item(
        item,
        video_id=video_id,
        privacy=privacy,
        thumb_status=thumb_status,
        title=title,
        upload_status=upload_status,
        stage=stage,
        stats=stats,
        published_at=published_at,
        publish_channel_id=publish_channel_id,
        publish_youtube_channel_id=publish_youtube_channel_id,
        publish_secrets_slot=publish_secrets_slot,
        for_channel_key=for_channel_key,
        primary_youtube=primary_youtube,
        product_code=product_code,
    )
    try:
        cat = load_catalog()
        cat.setdefault("items", {})[slug] = item
        save_catalog(cat)
    except Exception as ex:  # noqa: BLE001
        print(f"WARN record_studio catalog: {type(ex).__name__}: {ex}", flush=True)
    try:
        ck = for_channel_key or publish_channel_id
        if ck and video_id:
            from upload_record import record_channel_upload  # noqa: WPS433

            pcode = (product_code or item.get("product_code") or "快訊").strip() or "快訊"
            record_channel_upload(
                product_ref=pcode,
                slug=slug,
                channel_key=str(ck),
                channel_id=publish_youtube_channel_id,
                video_id=video_id,
                privacy=privacy,
                title=title,
            )
    except Exception as e:
        print(f"WARN upload_record: {type(e).__name__}: {e}", flush=True)
    try:
        from flash_upload_history_goods import mirror_upload_history_to_goods  # noqa: WPS433

        mirror_upload_history_to_goods(slug, item=item, note="record_studio")
    except Exception as ex:  # noqa: BLE001
        print(f"WARN mirror_upload_history: {type(ex).__name__}: {ex}", flush=True)
    return item


def record_video_deleted(
    slug: str,
    *,
    video_id: str,
    reason: str = "",
    result_archive_uri: str | None = None,
    receipt: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """線上刪片：只標 deleted；產品 ID 史／索引列禁抹。收據正本＝history.receipt。"""
    item = get_item(slug)
    prev_row = next(
        (
            r
            for r in (item.get("upload_history") or [])
            if isinstance(r, dict) and r.get("video_id") == video_id
        ),
        {},
    )
    prev_receipt = dict(prev_row.get("receipt") or {})
    if receipt:
        prev_receipt.update(receipt)
    prev_receipt.update(
        {
            "video_id": video_id,
            "privacy": "deleted",
            "upload_status": "deleted",
            "deleted_at": _now(),
            "delete_reason": (reason or "")[:500] or prev_receipt.get("delete_reason"),
            "studio": f"https://studio.youtube.com/video/{video_id}/edit",
            "watch": f"https://youtu.be/{video_id}",
        }
    )
    hist = _upsert_upload_history(
        list(item.get("upload_history") or []),
        video_id=video_id,
        privacy="deleted",
        upload_status="deleted",
        title=(item.get("youtube") or {}).get("title"),
        extra={
            "deleted_at": _now(),
            "reason": (reason or "")[:500] or None,
            "result_archive_uri": result_archive_uri,
            "receipt": prev_receipt,
        },
    )
    yt = dict(item.get("youtube") or {})
    if (yt.get("video_id") or "") == video_id or not yt.get("video_id"):
        yt.update(
            {
                "video_id": video_id,
                "watch_uri": f"https://youtu.be/{video_id}",
                "studio_uri": f"https://studio.youtube.com/video/{video_id}/edit",
                "privacy": "deleted",
                "upload_status": "deleted",
            }
        )
    out = patch_item(
        slug,
        youtube=yt,
        upload_history=hist,
        stage="deleted" if (yt.get("video_id") or "") == video_id else item.get("stage"),
    )
    try:
        from flash_upload_history_goods import mirror_upload_history_to_goods  # noqa: WPS433

        mirror_upload_history_to_goods(slug, item=out, note=f"record_video_deleted {video_id}")
    except Exception as ex:  # noqa: BLE001
        print(f"WARN mirror_upload_history: {type(ex).__name__}: {ex}", flush=True)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(
        description="項目資源 DB｜工序前讀後寫｜郵件名單異動"
    )
    ap.add_argument("--show", action="store_true", help="印整份 catalog")
    ap.add_argument("--slug", type=str, help="集 slug")
    ap.add_argument("--stage", choices=STAGES, help="回寫 stage")
    ap.add_argument("--queue", action="store_true", help="印製片隊 produce_queue（相容）")
    ap.add_argument("--produce-queue", action="store_true", help="印製片隊")
    ap.add_argument("--publish-queue", action="store_true", help="（廢）永遠 empty")
    ap.add_argument(
        "--upload-ready",
        action="store_true",
        help="印 M02 就緒 slug（queue_worker --upload）",
    )
    ap.add_argument(
        "--sync-deliver",
        action="store_true",
        help="把該集 deliver／narration URI 寫回總表",
    )
    ap.add_argument(
        "--sync-from-run",
        action="store_true",
        help="部件樹正本 → 鏡像寫回 items[slug]（手改 run 後用）",
    )
    ap.add_argument("--fail-reason", type=str, default="", help="標記 failed")
    ap.add_argument(
        "--mail-list",
        action="store_true",
        help="印／改收件（寫入 roles.*.emails；mail_lists 自動鏡像）",
    )
    ap.add_argument(
        "--role",
        choices=(
            "pm",
            "pjm",
        ),
        help="角色 id（寫 roles.<id>.emails；全角色可設；同一 email 可掛多角）",
    )
    ap.add_argument(
        "--roles",
        action="store_true",
        help="印／同步 OPS_CATALOG.roles（登錄＋emails 一體）",
    )
    ap.add_argument(
        "--sync-roles",
        action="store_true",
        help="強制 roles 整理＋mail_lists 鏡像",
    )
    ap.add_argument("--add", nargs="+", metavar="EMAIL", help="追加 email")
    ap.add_argument("--rm", nargs="+", metavar="EMAIL", help="刪除 email")
    ap.add_argument(
        "--set",
        nargs="*",
        metavar="EMAIL",
        help="整表覆寫該角色（可空＝清空）",
    )
    args = ap.parse_args()
    if args.roles or args.sync_roles:
        from product_owners import sync_roles_to_db, load_roles_block  # noqa: WPS433

        if args.sync_roles or args.roles:
            sync_roles_to_db()
        print(json.dumps(load_roles_block(persist_if_seed=False), ensure_ascii=False, indent=2))
        return
    if args.mail_list:
        if args.role and args.set is not None:
            print(
                json.dumps(
                    upsert_mail_list(args.role, list(args.set), replace=True),
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return
        if args.role and args.add:
            print(
                json.dumps(
                    upsert_mail_list(args.role, list(args.add)),
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return
        if args.role and args.rm:
            print(
                json.dumps(
                    upsert_mail_list(args.role, list(args.rm), remove=True),
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return
        print(json.dumps(get_mail_lists(), ensure_ascii=False, indent=2))
        return
    if args.queue or args.produce_queue:
        print("\n".join(list_queue()) or "(empty)")
        return
    if args.publish_queue:
        print("(empty)")
        return
    if args.upload_ready:
        print("\n".join(list_upload_ready_slugs()) or "(empty)")
        return
    if args.slug and args.fail_reason:
        print(json.dumps(mark_failed(args.slug, args.fail_reason), ensure_ascii=False, indent=2))
        return
    if args.slug and getattr(args, "sync_from_run", False):
        data = sync_item_from_run(args.slug)
        print(
            json.dumps(
                {
                    "run": args.slug,
                    "title": data.get("title"),
                    "narration_uri": data.get("narration_uri"),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    if args.slug and args.sync_deliver:
        data = sync_deliver_uris(args.slug)
        if args.stage:
            data = patch_item(args.slug, stage=args.stage)
        print(json.dumps({"run": args.slug, "stage": data.get("stage"), "deliver": data.get("deliver")}, ensure_ascii=False, indent=2))
        return
    if args.slug and args.stage:
        print(json.dumps(patch_item(args.slug, stage=args.stage), ensure_ascii=False, indent=2))
        return
    if args.slug:
        print(json.dumps(get_item(args.slug), ensure_ascii=False, indent=2))
        return
    print(json.dumps(load_catalog(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
