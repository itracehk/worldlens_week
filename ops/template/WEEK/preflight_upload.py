#!/usr/bin/env python3
"""
上傳前檢查流程（油價重複上架血淚）。

檢查項（全過才准上傳）：
  0. 頭像可選（portrait_gate 硬閘已廢｜2026-12-10）
  1. 去重：同 run 已有 video_id → 擋（除非 --force-reupload）
  1b. 重發閘門：本機索引同標題必擋；標題含發布日→不 API 掃全清單；否則僅近 N 頁
  2. 檔案存在且夠大（擋編碼中斷殘檔）
  3. 讀得到 Duration＋有 Video 軌（擋缺 moov／壞容器）
  4. 橫板匯報規格 → 時長＞WEEK_MIN_SEC（180s）；遺留豎片檔名 → <120s

用法：
  python3 ops/preflight_upload.py --run goods/week/<slug> [--video path] [--force-reupload]
  # 或由 flash_youtube_upload.py 自動呼叫
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

# 舊稿標題末段發布日（相容重發閘門；新稿禁寫）
_TITLE_DATE_SUFFIX = re.compile(r"20\d{2}年\d{1,2}月\d{1,2}日\s*$")
# 線上 uploads 清單掃描已廢（2026-12-01）；重發閘門＝本機 INDEX ＋庫
_ONLINE_MAX_PAGES = 0

# 正常豎片約數 MB；48B／幾百 KB＝編碼被殺殘檔
MIN_BYTES = 1_500_000
PKG = Path(__file__).resolve().parent
OPS = PKG.parents[1]
OUT = PKG.parents[2]
import sys
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OPS / "system"))
sys.path.insert(0, str(OPS))
WS = OUT
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OPS))
from flash_video_spec import (  # noqa: E402
    SHORTS_MAX_SEC,
    WEEK_MIN_SEC,
    is_legacy_vertical_mp4,
    resolve_deliver_mp4,
)
from portrait_gate import require_portrait  # noqa: E402


def _ffmpeg_info(mp4: Path) -> str:
    r = subprocess.run(
        ["ffmpeg", "-i", str(mp4)],
        capture_output=True,
        text=True,
    )
    return r.stderr or ""


def parse_duration(blob: str) -> float | None:
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", blob)
    if not m:
        return None
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def _run_title(run: Path) -> str:
    deliver = run / "deliver"
    for name in ("week_yt_title_desc.txt", "yt_title_desc.txt"):
        path = deliver / name
        if not path.is_file():
            continue
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        for i, line in enumerate(lines):
            if line.strip() == "【標題】" and i + 1 < len(lines):
                return lines[i + 1].strip()
        for i, line in enumerate(lines):
            if "標題" in line and i + 1 < len(lines):
                return lines[i + 1].strip()
    return ""


# 快訊去重索引（正本＝產品包內｜禁 runs/／UPLOAD_ID_INDEX 舊名）
WEEK_UPLOAD_ID_INDEX = PKG / "WEEK_UPLOAD_ID_INDEX.txt"
UPLOAD_ID_INDEX = WEEK_UPLOAD_ID_INDEX  # 相容舊符號


def _local_known_ids() -> dict[str, str]:
    """video_id → slug；只讀中央索引（禁 glob runs/*/deliver）。"""
    out: dict[str, str] = {}
    if not UPLOAD_ID_INDEX.is_file():
        return out
    for line in UPLOAD_ID_INDEX.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        # video_id \t slug \t title
        parts = s.split("\t")
        if len(parts) >= 2 and parts[0]:
            out[parts[0].strip()] = parts[1].strip()
    return out


def _local_title_hits(title: str) -> list[tuple[str, str]]:
    """同標題 → [(video_id, slug), ...]；只讀中央索引。"""
    hits: list[tuple[str, str]] = []
    if not title or not UPLOAD_ID_INDEX.is_file():
        return hits
    for line in UPLOAD_ID_INDEX.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        parts = s.split("\t")
        if len(parts) < 3:
            continue
        vid, slug, t = parts[0].strip(), parts[1].strip(), parts[2].strip()
        if t == title and vid:
            hits.append((vid, slug))
    return hits


def _video_id_retired(video_id: str, *, for_slug: str) -> bool:
    """產品 ID 仍保留，但已 deleted／被 remade_as 指向本 run → 同標題可上新 slug。"""
    if not video_id:
        return False
    try:
        from flash_manifest import load_catalog  # noqa: WPS433

        cat = load_catalog()
    except Exception:
        return False
    for slug, item in (cat.get("items") or {}).items():
        if not isinstance(item, dict):
            continue
        # 舊集標 remade_as＝本 run：舊標題產品已退役
        if (item.get("remade_as") or "") == for_slug:
            yt = item.get("youtube") or {}
            if (yt.get("video_id") or "") == video_id:
                return True
            for row in item.get("upload_history") or []:
                if isinstance(row, dict) and row.get("video_id") == video_id:
                    return True
        yt = item.get("youtube") or {}
        if (yt.get("video_id") or "") == video_id:
            st = (yt.get("upload_status") or yt.get("privacy") or item.get("stage") or "")
            if st in ("deleted", "missing"):
                return True
        for row in item.get("upload_history") or []:
            if not isinstance(row, dict) or row.get("video_id") != video_id:
                continue
            st = (row.get("upload_status") or row.get("privacy") or "")
            if st in ("deleted", "missing", "superseded"):
                return True
    return False


def check_online_public_gate(
    run: Path,
    *,
    force_reupload: bool = False,
    secrets_slot: str | None = None,
) -> str:
    """
    重發閘門：線上已 public 的片 ID／同標題 → 禁止再傳。
    本機側只讀 ops/template/WEEK/WEEK_UPLOAD_ID_INDEX.txt（禁全盤掃 runs/）。
    硬｜產品 ID 不抹：索引列保留；若 DB 已標 deleted／remade_as→本 run，同標題不擋新 slug。
    """
    if force_reupload:
        return "線上閘門：FORCE 跳過"

    title = _run_title(run)
    local_ids = _local_known_ids()
    this_id = (read_upload_result_kv(run).get("video_id") or "").strip()

    # 本機中央索引：同標題已上架（deleted 產品 ID 不擋重做新 slug）
    if title:
        for vid, slug in _local_title_hits(title):
            if slug == run.name and (not this_id or vid == this_id):
                continue
            if _video_id_retired(vid, for_slug=run.name):
                continue
            raise SystemExit(
                f"檢查失敗［重發閘門／本機索引］：同標題「{title}」已有 "
                f"video_id={vid}（{slug}）。"
                "禁止再傳；要換片須明確重傳＋--force-reupload。"
            )

    n_local = len(local_ids)
    # 標題已含唯一發布日 → 同標題撞車靠本機 WEEK_UPLOAD_ID_INDEX 即可（禁狂掃清單）
    if title and _TITLE_DATE_SUFFIX.search(title.strip()):
        return f"線上閘門：標題含發布日→略過 API 全掃｜本機索引×{n_local}"

    return f"線上閘門：禁 API 掃清單｜僅本機索引×{n_local}"


def upload_result_path(run: Path, channel_key: str | None = None) -> Path:
    """每頻道獨立收據｜正本＝goods/…/upload/（事實權 goods＞DB；deliver 僅相容舊檔）。"""
    upload = run / "upload"
    upload.mkdir(parents=True, exist_ok=True)
    if channel_key:
        safe = re.sub(r"[^\w.-]+", "_", channel_key.strip())
        return upload / f"yt_upload_result.{safe}.txt"
    return upload / "yt_upload_result.txt"


def write_upload_result(
    run: Path,
    body: str,
    *,
    channel_key: str | None = None,
    note: str = "upload",
) -> Path:
    """上載後寫 goods/…/upload/ 收據（頻道檔＋主檔）；覆寫前 archive。"""
    from goods_write_archive import prepare_replace, write_text  # noqa: WPS433

    text = body if body.endswith("\n") else body + "\n"
    primary = upload_result_path(run, None)
    channel_path = upload_result_path(run, channel_key) if channel_key else primary
    for path in dict.fromkeys([channel_path, primary]):
        arch = prepare_replace(path, note=note)
        if arch:
            print(f"archive ← {arch}", flush=True)
        write_text(path, text, note=note)
    return channel_path


def read_upload_result_kv(run: Path) -> dict[str, str]:
    """讀本集上載收據｜正本優先 goods/…/upload/，相容 deliver/。"""
    candidates: list[Path] = []
    upload = run / "upload"
    if upload.is_dir():
        candidates.append(upload / "yt_upload_result.txt")
        candidates.extend(sorted(upload.glob("yt_upload_result.*.txt")))
    deliver = run / "deliver"
    candidates.append(deliver / "yt_upload_result.txt")
    candidates.extend(sorted(deliver.glob("yt_upload_result.*.txt")))
    out: dict[str, str] = {}
    for meta in candidates:
        if not meta.is_file():
            continue
        chunk: dict[str, str] = {}
        for line in meta.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            chunk[k.strip()] = v.strip()
        if chunk.get("video_id"):
            out = chunk
            break
        out = {**out, **chunk}
    return out


def preflight(
    run: Path,
    mp4: Path,
    *,
    force_reupload: bool = False,
    shorts_max: float = SHORTS_MAX_SEC,
    secrets_slot: str | None = None,
    channel_key: str | None = None,
) -> None:
    """不過就 SystemExit；通過則 print 摘要。"""
    checks: list[str] = []

    from flash_product_scaffold import upload_content_empty  # noqa: WPS433

    empty = upload_content_empty(run)
    if empty:
        raise SystemExit(
            "檢查失敗［內容為空］（產線唯一硬閘｜M02）：" + "；".join(empty)
        )
    checks.append("內容：非空")

    title_line = _run_title(run)
    if title_line:
        from title_layout import studio_title_weak_reason  # noqa: WPS433

        weak = studio_title_weak_reason(title_line)
        if weak:
            raise SystemExit(
                "檢查失敗［標題信息不足｜匯報］："
                f"{weak}｜標題應信息密（誰+本階收束）｜見 發佈prompt"
            )
        checks.append(f"標題：信息 OK（{len(title_line)} 字）")

    # 0) 頭像可選（硬閘已廢）
    ports = require_portrait(run, context=f"preflight {run}")
    if ports:
        checks.append(f"頭像：{ports[0].name} OK（可選）")
    else:
        checks.append("頭像：無（可選｜不擋上載）")

    # 1) 去重（每頻道獨立收據）
    result = upload_result_path(run, channel_key)
    if result.is_file():
        text = result.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"video_id=(\S+)", text)
        if m and not force_reupload:
            raise SystemExit(
                f"檢查失敗［去重］：本 run 已上傳 video_id={m.group(1)}。"
                "禁止同題再傳（油價曾因此 Studio 出現多列）。"
                "若要換片：用戶須明確說重傳，並加 --force-reupload。"
            )
        if m and force_reupload:
            checks.append(f"去重：FORCE 重傳（舊 id={m.group(1)}）")
        else:
            checks.append("去重：尚無 video_id")
    else:
        checks.append("去重：尚無 yt_upload_result.txt")

    # 1b) 線上 public ID／同標題
    checks.append(
        check_online_public_gate(
            run,
            force_reupload=force_reupload,
            secrets_slot=secrets_slot,
        )
    )
    # 2) 檔案／殘檔
    if not mp4.is_file():
        raise SystemExit(f"檢查失敗［檔案］：找不到 {mp4}")
    size = mp4.stat().st_size
    if size < MIN_BYTES:
        raise SystemExit(
            f"檢查失敗［壞檔／殘檔］：{mp4.name} 僅 {size} bytes "
            f"（<{MIN_BYTES}）。多半是編碼被中斷，禁止上傳。"
        )
    checks.append(f"檔案：{size} bytes OK")

    # 3) Duration／視訊軌（輕量：只 ffmpeg -i，不做全片 -f null 解碼）
    blob = _ffmpeg_info(mp4)
    if "Invalid data" in blob or "moov atom not found" in blob.lower() or "does not contain any stream" in blob:
        raise SystemExit(
            "檢查失敗［壞檔］：容器異常（常見缺 moov）。禁止上傳。"
        )
    dur = parse_duration(blob)
    if dur is None:
        raise SystemExit("檢查失敗［壞檔］：讀不到 Duration。禁止上傳。")
    if "Video:" not in blob:
        raise SystemExit("檢查失敗［壞檔］：無視訊軌。禁止上傳。")
    checks.append(f"Duration：{dur:.2f}s＋Video 軌 OK")

    # 4) 匯報橫板時長（＞180s）或遺留豎片（<120s）
    if is_legacy_vertical_mp4(mp4):
        if dur >= shorts_max:
            raise SystemExit(
                f"檢查失敗［遺留豎片超長］：{dur:.2f}s ≥ {shorts_max:.0f}s。"
                "請改橫板匯報規格或縮講稿。"
            )
        checks.append(f"遺留豎片：{dur:.2f}s < {shorts_max:.0f}s OK")
    elif dur <= WEEK_MIN_SEC:
        raise SystemExit(
            f"檢查失敗［時長不足］：{dur:.2f}s ≤ {WEEK_MIN_SEC:.0f}s。"
            "匯報橫板須＞180s；請加厚講稿重編後再傳。"
        )
    else:
        checks.append(f"匯報橫板：{dur:.2f}s > {WEEK_MIN_SEC:.0f}s OK")

    print("preflight OK:", " | ".join(checks), flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="上傳前檢查流程")
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--video", type=Path, default=None)
    ap.add_argument(
        "--force-reupload",
        action="store_true",
        help="用戶明確要求重傳時才開；否則已有 video_id 即擋",
    )
    args = ap.parse_args()
    run = args.run
    mp4 = resolve_deliver_mp4(run, args.video)
    if mp4 is None:
        raise SystemExit(f"找不到成片：{run / 'deliver'}/yt_upload.mp4（先跑 make_yt_video）")
    preflight(run, mp4, force_reupload=args.force_reupload)


if __name__ == "__main__":
    main()
