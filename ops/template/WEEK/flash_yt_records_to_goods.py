#!/usr/bin/env python3
"""YouTube **長片（>180s）紀錄** → goods/week（**只**認 goods 樹上的 video_id）。

硬範圍（2026-12-06｜scope 2026-12-13）：
- **候選 id**＝``goods/week/*/upload/``（收據、`upload_history.json`、`deleted/`、archive）
  ＋ ``WEEK_UPLOAD_ID_INDEX.txt``｜**禁**用 ``WEEK_CATALOG`` 列舉要跟 YT 查的 id
- **只**同步匯報長片 meta／收據 → ``goods/week/<slug>/``（>180s）
- **禁**掃頻道 playlist／Shorts｜**禁**下載片檔

優先級（硬）：**YT 回傳 ＞ 寫入 goods 收據**；本機庫僅 **goods 寫完後**可選鏡像（`record_studio`），
**不是** sync 的輸入。跨機＝G01 goods，不是 catalog。

人手 only：``--human`` 或 O25 按鈕。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

LOCAL_TZ = ZoneInfo("Asia/Taipei")

PKG = Path(__file__).resolve().parent
OPS = PKG.parents[1]
OUT = PKG.parents[2]
GOODS_WEEK = OUT / "goods" / "week"
_SKIP_DIR = frozenset({"template", ".ds_store"})
_SLUG_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_")
_DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OPS))
sys.path.insert(0, str(OPS / "system"))

from flash_goods_to_catalog_sync import list_goods_run_slugs  # noqa: E402
from flash_manifest import (  # noqa: E402
    get_item,
    record_studio,
    rel_uri,
    upsert_item,
)

from flash_product_scaffold import ensure_product_scaffold  # noqa: E402
from flash_run_slug_allocate import _valid_slug  # noqa: E402
from flash_video_spec import WEEK_MIN_SEC  # noqa: E402

# 長片門檻｜與匯報規格同｜≤ 此秒＝當 Shorts／短片略過（禁寫入 goods）
_LONG_FORM_MIN_SEC = float(WEEK_MIN_SEC)


def _parse_iso8601_duration_sec(raw: str | None) -> float | None:
    """YT contentDetails.duration（ISO 8601）→ 秒；無法解析＝None。"""
    s = (raw or "").strip()
    if not s:
        return None
    m = re.match(
        r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)(?:\.\d+)?S)?)?$",
        s,
    )
    if not m:
        return None
    days = int(m.group(1) or 0)
    hours = int(m.group(2) or 0)
    mins = int(m.group(3) or 0)
    secs = float(m.group(4) or 0)
    return float(days * 86400 + hours * 3600 + mins * 60) + secs


def _is_long_form_duration(sec: float | None) -> bool:
    """True＝長片（>180s）；None＝未知（准過，不因缺 duration 卡死）。"""
    if sec is None:
        return True
    return float(sec) > _LONG_FORM_MIN_SEC


def _ensure_week_tree(slug: str, *, studio_title: str) -> tuple[Path, bool]:
    run = GOODS_WEEK / slug
    created = False
    if not run.is_dir():
        ensure_product_scaffold(
            run,
            slug,
            studio_title=studio_title or slug,
            force_placeholders=False,
        )
        created = True
    elif not _SLUG_RE.match(slug):
        raise ValueError(f"非法 slug：{slug}")
    return run, created
from preflight_upload import read_upload_result_kv  # noqa: E402

SCOPE_READONLY = "https://www.googleapis.com/auth/youtube.readonly"
_DEFAULT_UC = "UCk5HsRpgBAfxgthEmhzJM3g"
_DEFAULT_MAX_VIDEOS = 0


def _sync_yt_channel_ref() -> str:
    return (os.environ.get("SYNC_YT_CHANNEL") or "dahang_kuaixun").strip() or "dahang_kuaixun"


def _clamp_int(val: Any, default: int, lo: int, hi: int) -> int:
    if val is None or val == "":
        return default
    try:
        n = int(val)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, n))


def resolve_sync_day_filter(sync_date: str | None = None) -> str | None:
    """同步範圍：``None``＝**全部** goods 樹已知 video_id；``YYYY-MM-DD``＝只該日前綴。

    空／``all``／``*``／「全部」＝全量（硬預設｜2026-12-07）。
    """
    raw = (sync_date if sync_date is not None else os.environ.get("SYNC_YT_DATE") or "")
    raw = str(raw).strip()
    if not raw or raw.lower() in {"all", "*", "全部"}:
        return None
    if not _DAY_RE.match(raw):
        raise ValueError(f"sync_date 須 YYYY-MM-DD｜all｜空，收到 {raw!r}")
    return raw


def resolve_sync_date(sync_date: str | None = None) -> str:
    """相容舊呼叫：無日則回今日（新碼請用 ``resolve_sync_day_filter``）。"""
    day = resolve_sync_day_filter(sync_date)
    if day:
        return day
    return datetime.now(LOCAL_TZ).date().isoformat()


def _parse_utc_day(raw: str | None) -> str | None:
    s = (raw or "").strip()
    if not s:
        return None
    try:
        if s.endswith("Z"):
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        else:
            dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(LOCAL_TZ).date().isoformat()


def resolve_sync_limits(*, max_videos: int | None = None) -> int:
    """0＝處理全部已知 id；>0＝每輪最多處理 N 筆（控 quota／工時）。"""
    env_mv = _clamp_int(os.environ.get("SYNC_YT_MAX_VIDEOS"), _DEFAULT_MAX_VIDEOS, 0, 2000)
    return _clamp_int(max_videos, env_mv, 0, 2000)


def _video_id_from_kv_file(path: Path) -> str:
    if not path.is_file():
        return ""
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("video_id="):
            return line.split("=", 1)[1].strip()
    return ""


def _video_ids_from_upload_history_json(path: Path) -> list[str]:
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (json.JSONDecodeError, OSError):
        return []
    ids: list[str] = []
    if isinstance(data, dict):
        yt = data.get("youtube")
        if isinstance(yt, dict):
            v = str(yt.get("video_id") or "").strip()
            if v:
                ids.append(v)
        for row in data.get("upload_history") or []:
            if isinstance(row, dict):
                v = str(row.get("video_id") or "").strip()
                if v:
                    ids.append(v)
    return ids


def _vid_slug_from_goods(*, sync_day: str | None = None) -> dict[str, str]:
    """正本：goods/week 樹（upload 營運檔）；**不讀** WEEK_CATALOG。"""
    out: dict[str, str] = {}

    def _add(slug: str, vid: str) -> None:
        v = (vid or "").strip()
        if v and v != "—":
            out.setdefault(v, slug)

    for slug in list_goods_run_slugs():
        if sync_day and (len(slug) < 10 or slug[:10] != sync_day):
            continue
        run = GOODS_WEEK / slug
        upload = run / "upload"
        kv = read_upload_result_kv(run)
        _add(slug, str(kv.get("video_id") or ""))
        for vid in _video_ids_from_upload_history_json(upload / "upload_history.json"):
            _add(slug, vid)
        deleted = upload / "deleted"
        if deleted.is_dir():
            for p in sorted(deleted.glob("*.txt")):
                _add(slug, _video_id_from_kv_file(p) or p.stem)
        arch = upload / "archive"
        if arch.is_dir():
            for p in sorted(arch.glob("yt_upload_result*.txt")):
                _add(slug, _video_id_from_kv_file(p))
    return out


def _vid_slug_from_upload_index(*, sync_day: str | None = None) -> dict[str, str]:
    idx = PKG / "WEEK_UPLOAD_ID_INDEX.txt"
    out: dict[str, str] = {}
    if not idx.is_file():
        return out
    for ln in idx.read_text(encoding="utf-8", errors="replace").splitlines():
        row = ln.strip()
        if not row or row.startswith("#"):
            continue
        parts = row.split("\t")
        if len(parts) < 2:
            continue
        vid, slug = parts[0].strip(), parts[1].strip()
        if not vid or not _valid_slug(slug):
            continue
        if sync_day and slug[:10] != sync_day:
            continue
        if (GOODS_WEEK / slug).is_dir():
            out.setdefault(vid, slug)
    return out


def _merge_vid_slug_maps(*maps: dict[str, str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for m in maps:
        for vid, slug in m.items():
            out.setdefault(vid, slug)
    return out


def _choose_slug(vid: str, goods_map: dict[str, str]) -> str | None:
    s = goods_map.get(vid)
    if s and _valid_slug(s) and (GOODS_WEEK / s).is_dir():
        return s
    return goods_map.get(vid)


def _sort_vids_newest_slug(vids: list[str], goods_map: dict[str, str]) -> list[str]:
    return sorted(vids, key=lambda vid: goods_map.get(vid) or "", reverse=True)


def _resolve_sync_channel() -> dict[str, str]:
    from channel_registry import channel_meta_for_key, secrets_dir_for_channel  # noqa: WPS433

    ref = _sync_yt_channel_ref()
    meta = channel_meta_for_key(ref)
    uc = str(meta.get("channel_id") or "").strip() or _DEFAULT_UC
    sdir = secrets_dir_for_channel(str(meta.get("channel_key") or "dahang_kuaixun"), OPS)
    try:
        srel = str(sdir.relative_to(OUT))
    except ValueError:
        srel = str(sdir)
    return {
        "channel_key": str(meta.get("channel_key") or "dahang_kuaixun"),
        "channel_id": uc,
        "secrets_dir": srel,
        "label": str(meta.get("channel_label") or ""),
    }


def _ensure_upload_index(video_id: str, slug: str, title: str) -> None:
    """補 WEEK_UPLOAD_ID_INDEX（G01 push-all 正本）；已有同 video_id 不重複。"""
    vid = (video_id or "").strip()
    s = (slug or "").strip()
    if not vid or not s:
        return
    idx = PKG / "WEEK_UPLOAD_ID_INDEX.txt"
    try:
        if idx.is_file():
            for ln in idx.read_text(encoding="utf-8", errors="replace").splitlines():
                row = ln.strip()
                if not row or row.startswith("#"):
                    continue
                if row.split("\t", 1)[0].strip() == vid:
                    return
        else:
            idx.write_text(
                "# video_id\\tslug\\ttitle｜上載／YT sync 追加；preflight／G01 讀此檔\n",
                encoding="utf-8",
            )
        safe_title = (title or "").replace("\t", " ").replace("\n", " ").strip()
        with idx.open("a", encoding="utf-8") as f:
            f.write(f"{vid}\t{s}\t{safe_title}\n")
        print(f"[sync_yt] index+ {vid}\t{s}", flush=True)
    except OSError as exc:
        print(f"[sync_yt] index skip｜{type(exc).__name__}: {exc}", flush=True)


_PRIVACY_OK = frozenset({"public", "private", "unlisted"})


def _write_upload_receipt(
    run: Path,
    *,
    video_id: str,
    privacy: str,
    title: str,
    watch: str,
    studio: str,
    channel_id: str = "",
    channel_key: str = "",
) -> Path | None:
    """YT status 覆寫 goods 收據（硬｜YT＞goods＞DB）。

    無合格 privacy（空／—）＝**不覆寫**本機收據（避免缺 token 時把 public 蓋成 —）。
    """
    from preflight_upload import read_upload_result_kv, write_upload_result  # noqa: WPS433

    old = read_upload_result_kv(run)
    yt_priv = (privacy or "").strip().lower()
    if yt_priv not in _PRIVACY_OK:
        print(
            f"[sync_yt] skip receipt｜無 YT privacy｜{run.name}｜{video_id}｜kept={old.get('privacy') or '—'}",
            flush=True,
        )
        return None
    ch_id = (channel_id or old.get("channel_id") or "").strip()
    ch_key = (channel_key or old.get("channel_key") or "").strip()
    ttl = (title or "").strip() or (old.get("title") or "")
    lines = [
        f"video_id={video_id}",
        f"privacy={yt_priv}",
        f"studio={studio}",
        f"watch={watch}",
        "source=sync_yt_to_goods",
        f"synced_at={datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}",
    ]
    if ch_id:
        lines.append(f"channel_id={ch_id}")
    if ch_key:
        lines.append(f"channel_key={ch_key}")
    if ttl:
        lines.append(f"title={ttl}")
    prev_priv = (old.get("privacy") or "").strip()
    if prev_priv and prev_priv != yt_priv:
        print(
            f"[sync_yt] privacy {prev_priv}→{yt_priv}｜{run.name}｜{video_id}",
            flush=True,
        )
    return write_upload_result(
        run,
        "\n".join(lines) + "\n",
        channel_key=ch_key or None,
        note="sync_yt_to_goods",
    )


def _apply_uri_only_deliver(slug: str, run: Path, video_id: str) -> None:
    item = get_item(slug)
    deliver = dict(item.get("deliver") if isinstance(item.get("deliver"), dict) else {})
    mp4_rel = f"goods/week/{slug}/deliver/yt_upload.mp4"
    thumb_cdn = f"https://i.ytimg.com/vi/{video_id}/maxresdefault.jpg"
    if not deliver.get("vertical_uri"):
        deliver["vertical_uri"] = mp4_rel
    if not deliver.get("video_uri"):
        deliver["video_uri"] = mp4_rel
    if not deliver.get("thumb_uri"):
        deliver["thumb_uri"] = thumb_cdn
    narr = next(iter(sorted((run / "audio").glob("narration_*.txt"))), None) if (run / "audio").is_dir() else None
    if narr and narr.is_file():
        item["narration_uri"] = rel_uri(narr)
    portrait = run / "assets" / "portrait.jpg"
    if portrait.is_file() and portrait.stat().st_size > 64:
        pr = item.setdefault("portrait", {})
        if isinstance(pr, dict):
            pr["file_uri"] = rel_uri(portrait)
    item["deliver"] = deliver
    item["product_code"] = item.get("product_code") or "匯報"
    upsert_item(slug, item, enqueue=False)


def _yt_service_for_sync() -> tuple[Any | None, dict[str, str]]:
    from flash_online_refresh import _creds  # noqa: WPS433

    ctx = _resolve_sync_channel()
    # secrets_dir 相對 OUT（例 ops/secrets/…）；禁 OPS/ 再疊一層 → ops/ops/secrets
    sdir = OUT / ctx["secrets_dir"]
    for name in ("token_analytics.json", "token.json"):
        path = sdir / name
        creds = _creds(path, [SCOPE_READONLY])
        if creds is None:
            continue
        try:
            from googleapiclient.discovery import build  # noqa: WPS433

            yt = build("youtube", "v3", credentials=creds)
            print(
                f"[sync_yt] token={path.name} dir={ctx['secrets_dir']} "
                f"channel={ctx['channel_key']} uc={ctx['channel_id']}",
                flush=True,
            )
            return yt, ctx
        except Exception as exc:  # noqa: BLE001
            print(f"[sync_yt] build yt failed: {type(exc).__name__}: {exc}", flush=True)
            return None, ctx
    print(
        f"[sync_yt] skip meta：缺 {ctx['secrets_dir']} token"
        f"（實路徑 {sdir}｜videos.list 略過）",
        flush=True,
    )
    return None, ctx


def _fetch_video_meta(yt: Any, video_ids: list[str]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for i in range(0, len(video_ids), 50):
        chunk = video_ids[i : i + 50]
        if not chunk:
            continue
        try:
            resp = (
                yt.videos()
                .list(part="snippet,status,contentDetails", id=",".join(chunk))
                .execute()
            )
        except Exception as exc:  # noqa: BLE001
            print(f"[sync_yt] videos.list 失敗：{type(exc).__name__}: {exc}", flush=True)
            break
        for it in resp.get("items") or []:
            vid = str(it.get("id") or "").strip()
            if not vid:
                continue
            snip = it.get("snippet") or {}
            st = it.get("status") or {}
            cd = it.get("contentDetails") or {}
            dur_raw = str(cd.get("duration") or "").strip()
            dur_sec = _parse_iso8601_duration_sec(dur_raw)
            out[vid] = {
                "title": (snip.get("title") or "").strip(),
                "privacy": (st.get("privacyStatus") or "").strip() or "—",
                "published_at": (snip.get("publishedAt") or "").strip() or None,
                "duration_raw": dur_raw or None,
                "duration_sec": dur_sec,
            }
    return out


def sync_yt_records_to_goods(
    *,
    sync_date: str | None = None,
    max_videos: int | None = None,
    human: bool = False,
) -> dict[str, Any]:
    """O25【同步YT長片紀錄>goods】｜goods 樹 **全部**已知 id（可選日過濾）；>180s；不下片／不掃 Shorts。

    預設全量。``sync_date=YYYY-MM-DD`` 才限該日前綴。
    ``human=True`` 必填（人手確認）；禁 cron／emit／無頭省略。
    """
    if not human:
        raise SystemExit(
            "REFUSE｜DB→goods 禁自動｜須人手：CLI 加 --human，或 O25「同步YT紀錄>goods」確認"
        )
    sync_day = resolve_sync_day_filter(sync_date)
    scope_label = sync_day or "ALL"
    mv = resolve_sync_limits(max_videos=max_videos)
    chctx = _resolve_sync_channel()
    goods_map = _merge_vid_slug_maps(
        _vid_slug_from_goods(sync_day=sync_day),
        _vid_slug_from_upload_index(sync_day=sync_day),
    )
    vids = _sort_vids_newest_slug(sorted(goods_map.keys()), goods_map)
    total_candidates = len(vids)
    if mv > 0 and len(vids) > mv:
        vids = vids[:mv]

    print(
        f"[sync_yt] SCOPE=長片紀錄>goods/week｜min_sec>{_LONG_FORM_MIN_SEC:.0f}｜"
        f"禁掃 Shorts／禁下載片檔｜day={scope_label} candidates={total_candidates} "
        f"processing={len(vids)} max={mv} ch={chctx.get('channel_key')}",
        flush=True,
    )
    for i, vid in enumerate(vids, start=1):
        slug_hint = goods_map.get(vid) or "—"
        print(f"[sync_yt] queue {i}/{len(vids)} {slug_hint} vid={vid}", flush=True)

    yt, _ = _yt_service_for_sync()
    meta: dict[str, dict[str, Any]] = {}
    if vids and yt is not None:
        meta = _fetch_video_meta(yt, vids)
    if yt is None:
        print(
            "[sync_yt] HARD｜無可用 youtube.readonly token"
            "（token_analytics 失效／缺 scope）→ **不覆寫** privacy 收據；"
            "請重授權 ops/secrets/…/token_analytics.json 後再同步",
            flush=True,
        )

    created = 0
    receipt_written = 0
    skipped_no_meta = 0
    errors: list[dict[str, str]] = []

    skipped_no_slug = 0
    skipped_short = 0
    n_vids = len(vids)
    for idx, vid in enumerate(vids, start=1):
        try:
            slug = _choose_slug(vid, goods_map)
            m = meta.get(vid) or {}
            title = m.get("title") or ""
            dur_sec = m.get("duration_sec")
            # 無 YT meta＝不可覆寫 status（缺 token／list 失敗）
            if not m:
                skipped_no_meta += 1
                print(
                    f"[sync_yt] skip_no_meta｜{slug or '—'}｜{vid}｜不覆寫收據",
                    flush=True,
                )
                continue
            if not _is_long_form_duration(
                float(dur_sec) if dur_sec is not None else None
            ):
                skipped_short += 1
                print(
                    f"[sync_yt] skip_short vid={vid} dur={dur_sec}s "
                    f"(≤{_LONG_FORM_MIN_SEC:.0f}s｜非長片｜不下寫 goods)",
                    flush=True,
                )
                continue
            if not slug:
                skipped_no_slug += 1
                continue
            if sync_day and slug[:10] != sync_day:
                skipped_no_slug += 1
                continue
            if not _valid_slug(slug):
                raise ValueError(f"slug 非法：{slug}")
            studio_title = title or str(get_item(slug).get("title") or slug)
            run, was_new = _ensure_week_tree(slug, studio_title=studio_title)
            if was_new:
                created += 1
            print(
                f"[sync_yt] {idx}/{n_vids} ok_long slug={slug} "
                f"new_tree={was_new} vid={vid} dur={dur_sec}",
                flush=True,
            )
            watch = f"https://youtu.be/{vid}"
            studio = f"https://studio.youtube.com/video/{vid}/edit"
            privacy = str(m.get("privacy") or "").strip()
            wrote = _write_upload_receipt(
                run,
                video_id=vid,
                privacy=privacy,
                title=title,
                watch=watch,
                studio=studio,
                channel_id=chctx["channel_id"],
                channel_key=chctx["channel_key"],
            )
            if wrote is None:
                skipped_no_meta += 1
                continue
            receipt_written += 1
            _ensure_upload_index(vid, slug, title)
            record_studio(
                slug,
                video_id=vid,
                privacy=privacy if privacy in _PRIVACY_OK else None,
                title=title or None,
                upload_status="uploaded",
                stage="uploaded",
                published_at=m.get("published_at"),
                publish_channel_id=chctx["channel_key"],
                publish_youtube_channel_id=chctx["channel_id"],
                for_channel_key=chctx["channel_key"],
                product_code="匯報",
            )
            _apply_uri_only_deliver(slug, run, vid)
        except Exception as exc:  # noqa: BLE001
            errors.append({"video_id": vid, "error": f"{type(exc).__name__}: {exc}"[:240]})

    subprocess.run(
        [sys.executable, str(PKG / "flash_lifecycle_print.py")],
        cwd=OUT,
        check=False,
    )
    print(
        f"OK sync_yt_records_to_goods LONG_FORM_ONLY day={scope_label} "
        f"vids={len(vids)} max={mv} ch={chctx.get('channel_key')} "
        f"created={created} receipts={receipt_written} "
        f"skip_short={skipped_short} skip_no_meta={skipped_no_meta} "
        f"errs={len(errors)}｜不下片檔",
        flush=True,
    )
    return {
        "sync_date": sync_day or "ALL",
        "scope": "long_form_gt_180s_records_to_goods_week",
        "all_records": sync_day is None,
        "min_duration_sec": _LONG_FORM_MIN_SEC,
        "download_media": False,
        "scan_shorts": False,
        "videos": len(vids),
        "max_videos": mv,
        "skipped_no_slug": skipped_no_slug,
        "skipped_short_or_le_180s": skipped_short,
        "skipped_no_meta": skipped_no_meta,
        "yt_meta_ok": yt is not None,
        "youtube_channel_id": chctx.get("channel_id"),
        "channel_key": chctx.get("channel_key"),
        "created_trees": created,
        "receipts": receipt_written,
        "errors": errors[:30],
    }


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(
        description=(
            "YT 長片（>180s）紀錄→goods/week（人手 only｜**goods** 已知 id；"
            "禁掃／下載 Shorts；禁下片檔；禁自動）"
        )
    )
    ap.add_argument(
        "--sync-date",
        default="",
        metavar="YYYY-MM-DD|all",
        help="可選過濾日；預設／all／空＝**全部** goods 樹已知 video_id",
    )
    ap.add_argument(
        "--max-videos",
        type=int,
        default=None,
        help="每輪最多處理幾筆已知 id（0＝全；預設 env／0）",
    )
    ap.add_argument(
        "--human",
        action="store_true",
        help="人手確認（硬｜無此旗＝拒；禁 cron／emit／Agent 自跑）",
    )
    args = ap.parse_args()
    r = sync_yt_records_to_goods(
        sync_date=(args.sync_date or None),
        max_videos=args.max_videos,
        human=bool(args.human),
    )
    return 0 if not r.get("errors") else 1


if __name__ == "__main__":
    raise SystemExit(main())