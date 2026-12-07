#!/usr/bin/env python3
"""影片產品目錄：K00 從 product_template **完整 clone** 到 goods/week/<产品ID>/。

模板正本（手改）＝ops/template/WEEK/product_template/
  python3 ops/template/WEEK/flash_product_scaffold.py --slug <产品ID> --studio-title "名｜双拍"
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
GOODS = OUT / "goods" / "flash"
PRODUCT_TEMPLATE = PKG / "product_template"
TEXT_SUFFIXES = frozenset({".md", ".txt", ".json", ".srt", ".ass"})
TOKEN_KEYS = (
    "PRODUCT_ID",
    "STUDIO_TITLE",
    "LIBRARY_SLUG",
    "WORK_ORDER",
    "SUBJECT",
    "SUBJECT_EN",
)
PROMOTE_SKIP_TOP = frozenset({"db_mirror", "upload"})
PROMOTE_SKIP_ANYWHERE = frozenset(
    {"storyboard_frames", "storyboard_openart_batches", "storyboard_shots", "_plates_tmp"}
)
PROMOTE_SKIP_BINARY_SUFFIXES = frozenset(
    {".mp4", ".mp3", ".wav", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ass", ".svg"}
)
# 整檔組裝物（正路＝shot_pieces 逐鏡；K00 不帶實例全片 memo／compose）
_PROMOTE_SKIP_ASSEMBLED_DELIVER = frozenset(
    {
        "storyboard_memo_v14.md",
        "storyboard_compose.v1.json",
        "capcut_compose.json",
        "capcut_compose_preview.json",
        "week_memo_render.json",
        "thumb.jpg",
    }
)
_SHOT_PIECE_MODEL_FILES = (
    "narration.txt",
    "memo.md",
    "compose.json",
    "res.md",
    "openart.md",
    "title.txt",
    "desc.txt",
)
PROMOTE_SKIP_FILES = frozenset(
    {
        "_PRODUCT_DISCARDED.md",
        ".DS_Store",
        "PRODUCT_PARTS.json",
    }
)
PROMOTE_SKIP_NAME_PREFIXES = ("lyrics",)
_STORYBOARD_DIR = "分鏡項目"
_INSTANCE_STORYBOARD = re.compile(r"^\d{4}-\d{2}-\d{2}_[\w.-]+\.(md|txt)$", re.I)
_INSTANCE_STORYBOARD_BATCH = re.compile(
    r"^\d{4}-\d{2}-\d{2}_[\w.-]+_batch\d+\.md$",
    re.I,
)
_ARCHIVE_GITKEEP = (
    "topic/archive",
    "audio/archive",
    "deliver/archive",
    "assets/archive",
    "out_source/archive",
    "upload/archive",
    "manual_ai/archive",
    "db_mirror/archive",
)
# 產品樹必有空殼目錄（promote 略過實例內容後仍要建）
_REQUIRED_EMPTY_DIRS = (
    "deliver/storyboard_frames",
    "deliver/storyboard_openart_batches",
    "deliver/shot_pieces/shot_01/archive",
    "out_source/shot_pieces/shot_01",
    "db_mirror",
    "manual_ai",
)
_OUT_SOURCE_README = "\n".join(
    [
        "# out_source｜外 AI 匯入等候",
        "",
        "先把 Gemini／Google AI 產出的檔 **放本目錄**（勿直接覆寫 topic／audio／deliver 正本）。",
        "",
        "建議檔名：",
        "- `CURRENT.md`",
        "- `narration_v2_hormone.txt`",
        "- `week_yt_title_desc.txt`",
        "",
        "## P05｜一鏡一電影（硬｜正路）",
        "",
        "`shot_pieces/shot_NN/{narration.txt,memo.md,compose.json,res.md}` → 匯入後組裝 memo／compose。",
        "模板範例：`shot_pieces/shot_01/`（K00 clone 會帶入 deliver 同型）。",
        "",
        "完成後在 O25【導入】按「从 out_source 匯入」。",
        "覆寫正本前會自動 archive **正本** 舊版；匯入成功後 **來源檔** 會移入 `out_source/archive/`。",
        "",
    ]
)


def deliver_video_mp4(run: Path) -> Path | None:
    """匯報規格橫板優先；相容舊豎片。"""
    from flash_video_spec import resolve_deliver_mp4  # noqa: WPS433

    return resolve_deliver_mp4(run)


# minimal 1×1 JPEG
_MIN_JPEG = bytes(
    [
        0xFF,
        0xD8,
        0xFF,
        0xDB,
        0x00,
        0x43,
        0x00,
        0x03,
        0x02,
        0x02,
        0x02,
        0x02,
        0x02,
        0x03,
        0x02,
        0x02,
        0x02,
        0x03,
        0x03,
        0x03,
        0x03,
        0x02,
        0x02,
        0x03,
        0x04,
        0x05,
        0x04,
        0x04,
        0x03,
        0x04,
        0x05,
        0x05,
        0x05,
        0x04,
        0x04,
        0x05,
        0x06,
        0x07,
        0x06,
        0x05,
        0x05,
        0x07,
        0x06,
        0x05,
        0x05,
        0x06,
        0x06,
        0x09,
        0x0A,
        0x09,
        0x06,
        0x07,
        0x09,
        0x08,
        0x07,
        0x08,
        0x06,
        0x08,
        0x0A,
        0x0C,
        0x0A,
        0x0A,
        0x0B,
        0x0B,
        0x0C,
        0x0C,
        0x0C,
        0x0B,
        0x0B,
        0x0C,
        0x0C,
        0x0D,
        0x0E,
        0x0E,
        0x0D,
        0x0C,
        0x0D,
        0x0E,
        0x0E,
        0x0D,
        0x0E,
        0x0E,
        0x0E,
        0x0C,
        0x0D,
        0x0E,
        0x0E,
        0x0E,
        0x0E,
        0x0D,
        0xFF,
        0xC0,
        0x00,
        0x0B,
        0x08,
        0x00,
        0x01,
        0x00,
        0x01,
        0x01,
        0x01,
        0x11,
        0x00,
        0xFF,
        0xC4,
        0x00,
        0x14,
        0x00,
        0x01,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x09,
        0xFF,
        0xC4,
        0x00,
        0x14,
        0x10,
        0x01,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0x00,
        0xFF,
        0xDA,
        0x00,
        0x08,
        0x01,
        0x01,
        0x00,
        0x00,
        0x3F,
        0x00,
        0x7F,
        0xFF,
        0xD9,
    ]
)

PLACEHOLDER_HEADER = "schema=worldlens.flash.part_placeholder/v1\n"

_PARTS_META: list[tuple[str, str, str]] = [
    ("topic/CURRENT.md", "topic", "选题正本"),
    ("audio/narration_v2_hormone.txt", "narration", "讲稿"),
    ("assets/portrait.jpg", "portrait", "圆框头像"),
    ("audio/ep_auto_1p2x.mp3", "audio", "TTS 音档"),
    ("deliver/yt_upload.mp4", "video", "横板成片"),
    ("deliver/week_thumb.jpg", "thumb", "匯報封面"),
    ("deliver/yt_title_desc.txt", "title_desc", "标题说明"),
]


def placeholder_sidecar_path(part_file: Path) -> Path:
    return Path(f"{part_file}.PLACEHOLDER")


def is_placeholder_marked(part_file: Path) -> bool:
    """仅提示；不用于挡工序。"""
    return placeholder_sidecar_path(part_file).is_file()


def write_placeholder_sidecar(part_file: Path, *, part: str, product_id: str) -> None:
    """廢｜僅相容舊調用；新 K00 不再寫 sidecar。"""
    _ = part_file, part, product_id


def _clear_legacy_placeholder_sidecar(part_file: Path) -> None:
    sc = placeholder_sidecar_path(part_file)
    if sc.is_file():
        sc.unlink()


def _apply_tokens(text: str, tokens: dict[str, str]) -> str:
    for key in TOKEN_KEYS:
        text = text.replace(f"{{{{{key}}}}}", tokens.get(key, ""))
    return text


def _is_instance_storyboard_name(name: str) -> bool:
    if name in ("README.md", ".gitkeep"):
        return False
    if name.startswith("匯報-"):
        return False
    return bool(_INSTANCE_STORYBOARD.match(name) or _INSTANCE_STORYBOARD_BATCH.match(name))


def purge_storyboard_instance_files(root: Path, *, dry_run: bool = False) -> int:
    """刪除誤入模板／產品樹的各 slug 分鏡實例（保留 README、匯報- 範例）。"""
    sb = root / _STORYBOARD_DIR
    if not sb.is_dir():
        return 0
    n = 0
    for p in sorted(sb.iterdir()):
        if not p.is_file():
            continue
        if not _is_instance_storyboard_name(p.name):
            continue
        n += 1
        if not dry_run:
            p.unlink()
    return n


def _skip_template_clone_file(rel: Path) -> bool:
    if rel.parts and rel.parts[0] == _STORYBOARD_DIR and rel.name:
        return _is_instance_storyboard_name(rel.name)
    return False


def _promote_rel_skip(rel: Path) -> bool:
    parts = rel.parts
    if not parts:
        return False
    if parts[0] == _STORYBOARD_DIR and _is_instance_storyboard_name(rel.name):
        return True
    if parts[0] in PROMOTE_SKIP_TOP:
        return True
    if parts[0] == "out_source" and len(parts) > 1:
        if parts[1] == "archive":
            return len(parts) > 2
        return parts[1] != "README.md"
    if parts[0] == "manual_ai" and len(parts) > 1:
        return True
    if any(p in PROMOTE_SKIP_ANYWHERE for p in parts):
        return True
    if parts and parts[0] == "deliver" and rel.name in _PROMOTE_SKIP_ASSEMBLED_DELIVER:
        return True
    if "archive" in parts:
        idx = parts.index("archive")
        # 不複製 archive 內舊版實例；目錄本身由後處理 .gitkeep
        return len(parts) > idx + 1
    return False


def _extract_subject_label(studio_title: str, work_order: str) -> tuple[str, str]:
    subject = ""
    if work_order and "-" in work_order:
        subject = work_order.split("-", 1)[-1].strip()
    if not subject and "｜" in studio_title:
        subject = studio_title.split("｜", 1)[0].strip()
    subj_en = "Subject EN" if subject else ""
    return subject, subj_en


def _write_template_topic_shell(tpl: Path) -> None:
    body = "\n".join(
        [
            "# 選題｜{{PRODUCT_ID}}",
            "- **主角:** {{SUBJECT}}（{{SUBJECT_EN}}）｜`{{LIBRARY_SLUG}}`",
            "- **studio_title:** {{STUDIO_TITLE}}",
            "- **階段名稱:** （短標｜階段收束）",
            "- **階段起訖:** 起點事件 — **收束日／裁示日**",
            "- **主線一句:** （體面詞｜禁刀字）",
            "- **帶走候選:**",
            "  - 一、…",
            "  - 二、…",
            "- **行業標籤:** …",
            "- **階段要點清單:**",
            "  - …（3～5 條）",
            "- **gate:** ①～④⑥ 自檢",
            "",
        ]
    )
    p = tpl / "topic" / "CURRENT.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(body, encoding="utf-8")


def _sanitize_template_texts(
    tpl: Path,
    *,
    product_id: str,
    studio_title: str,
    library_slug: str,
    work_order: str,
    subject: str,
) -> None:
    """模板禁真人名：整樹文本換占位符。"""
    display_strip = ""
    if "｜" in studio_title:
        display_strip = f"{studio_title.split('｜', 1)[0]}｜國際視野匯報"
    reps: list[tuple[str, str]] = [
        (product_id, "{{PRODUCT_ID}}"),
        (f"goods/week/{product_id}", "goods/week/{{PRODUCT_ID}}"),
        (studio_title, "{{STUDIO_TITLE}}"),
        (library_slug, "{{LIBRARY_SLUG}}"),
        (work_order, "{{WORK_ORDER}}"),
        (subject, "{{SUBJECT}}"),
        ("Jensen Huang", "{{SUBJECT_EN}}"),
        (display_strip, "{{SUBJECT}}｜國際視野匯報"),
    ]
    if work_order and subject:
        reps.append((f"匯報-{subject}", "{{WORK_ORDER}}"))
        reps.append((f"匯報｜{subject}", "匯報｜{{SUBJECT}}"))
    if library_slug:
        reps.append((library_slug, "{{LIBRARY_SLUG}}"))
    if subject:
        reps.append((subject, "{{SUBJECT}}"))
    for p in sorted(tpl.rglob("*")):
        if p.name == "README.md" and "out_source" in p.parts:
            continue
        if p.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for old, new in reps:
            if old and len(old) > 1:
                text = text.replace(old, new)
        p.write_text(text, encoding="utf-8")


def _detokenize_for_template(
    text: str,
    *,
    product_id: str,
    studio_title: str,
    library_slug: str,
    work_order: str,
) -> str:
    reps = [
        (product_id, "{{PRODUCT_ID}}"),
        (f"goods/week/{product_id}", "goods/week/{{PRODUCT_ID}}"),
        (studio_title, "{{STUDIO_TITLE}}"),
        (library_slug, "{{LIBRARY_SLUG}}"),
        (work_order, "{{WORK_ORDER}}"),
    ]
    for old, new in reps:
        if old:
            text = text.replace(old, new)
    return text


def _write_shot_pieces_model_readme(tpl: Path) -> None:
    p = tpl / "deliver" / "shot_pieces" / "README.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        "\n".join(
            [
                "# shot_pieces｜一鏡一電影（硬）",
                "",
                "YouTube `yt_upload.mp4` ＝ 多支 **`shot_NN/movie.mp4` 串接**（`--merge-shots`）。",
                "每一鏡自洽：`narration.txt`＋`memo.md`＋`compose.json`＋`res.md`＋`openart.md` → 工人產 `audio`／`plate`／`movie`。",
                "",
                "**模板範例：** 僅保留 `shot_01/` 文字規格；K00 clone 後複製目錄結構新增 `shot_02`…",
                "外 AI 交件：`out_source/shot_pieces/shot_NN/`（與本目錄對齊）。",
                "",
            ]
        ),
        encoding="utf-8",
    )


def _finalize_one_shot_movie_template(tpl: Path) -> None:
    """promote 後：只留 shot_01 模型檔；鏡像 out_source；清二進位產物。"""
    sp = tpl / "deliver" / "shot_pieces"
    if sp.is_dir():
        for d in sorted(sp.iterdir()):
            if d.is_dir() and d.name.startswith("shot_") and d.name != "shot_01":
                shutil.rmtree(d)
            if d.is_dir() and d.name == "archive":
                shutil.rmtree(d, ignore_errors=True)
        for tmp in list(sp.rglob("_plates_tmp")):
            if tmp.is_dir():
                shutil.rmtree(tmp, ignore_errors=True)
        shot1 = sp / "shot_01"
        if shot1.is_dir():
            for f in list(shot1.iterdir()):
                if f.is_file() and (
                    f.suffix.lower() in PROMOTE_SKIP_BINARY_SUFFIXES
                    or f.name == "openart_manifest.json"
                ):
                    f.unlink(missing_ok=True)
                if f.is_dir() and f.name in ("archive", "_plates_tmp"):
                    shutil.rmtree(f, ignore_errors=True)
    osrc = tpl / "out_source" / "shot_pieces"
    osrc.mkdir(parents=True, exist_ok=True)
    (osrc / "archive").mkdir(parents=True, exist_ok=True)
    (osrc / "archive" / ".gitkeep").touch(exist_ok=True)
    shot1 = tpl / "deliver" / "shot_pieces" / "shot_01"
    if shot1.is_dir():
        dst1 = osrc / "shot_01"
        dst1.mkdir(parents=True, exist_ok=True)
        for name in _SHOT_PIECE_MODEL_FILES:
            src = shot1 / name
            if src.is_file():
                (dst1 / name).write_text(
                    src.read_text(encoding="utf-8", errors="replace"), encoding="utf-8"
                )
    hdr = osrc / "_memo_header.md"
    if not hdr.is_file():
        hdr.write_text(
            "\n".join(
                [
                    "# P05 分鏡｜RES 總表頭（可選）",
                    "- **產品ID**：`{{PRODUCT_ID}}`",
                    "- **肖像掛庫**：`{{LIBRARY_SLUG}}`",
                    "",
                ]
            ),
            encoding="utf-8",
        )
    _write_shot_pieces_model_readme(tpl)


def _ensure_template_min_binary_parts(tpl: Path) -> None:
    port = tpl / "assets" / "portrait.jpg"
    if not port.is_file() or port.stat().st_size < 128:
        port.parent.mkdir(parents=True, exist_ok=True)
        port.write_bytes(_MIN_JPEG)
    vid = tpl / "deliver" / "yt_upload.mp4"
    if vid.is_file() and vid.stat().st_size > 65536:
        vid.unlink(missing_ok=True)


def _read_library_slug(run: Path) -> str:
    p = run / "assets" / "portrait_library_slug.txt"
    if not p.is_file():
        return ""
    return p.read_text(encoding="utf-8", errors="replace").strip().splitlines()[0].strip()


def _write_template_runtime_skeletons(tpl: Path) -> None:
    """補齊 product_template 必有目錄（README 僅在缺檔時寫）。"""
    for rel in _REQUIRED_EMPTY_DIRS:
        d = tpl / rel
        d.mkdir(parents=True, exist_ok=True)
        (d / ".gitkeep").touch(exist_ok=True)
    for sub in _ARCHIVE_GITKEEP:
        d = tpl / sub
        d.mkdir(parents=True, exist_ok=True)
        (d / ".gitkeep").touch(exist_ok=True)

    frames = tpl / "deliver" / "storyboard_frames"
    if not (frames / "README.md").is_file():
        (frames / "README.md").write_text(
            "\n".join(
                [
                    "# storyboard_frames｜分鏡靜幀",
                    "",
                    "OpenArt／外 AI 產出圖放入本目錄；模板僅空殼。",
                    "",
                ]
            ),
            encoding="utf-8",
        )
    batches = tpl / "deliver" / "storyboard_openart_batches"
    if not (batches / "README.md").is_file():
        (batches / "README.md").write_text(
            "\n".join(
                [
                    "# storyboard_openart_batches｜OpenArt batch 文檔",
                    "",
                    "目錄有哪個 `.md` 就跑哪行 CLI；模板僅空殼（禁鎖死檔名）。",
                    "",
                ]
            ),
            encoding="utf-8",
        )

    osrc = tpl / "out_source"
    osrc.mkdir(parents=True, exist_ok=True)
    if not (osrc / "README.md").is_file():
        (osrc / "README.md").write_text(_OUT_SOURCE_README, encoding="utf-8")
    arch = osrc / "archive"
    arch.mkdir(parents=True, exist_ok=True)
    (arch / ".gitkeep").touch(exist_ok=True)

    upl = tpl / "upload"
    upl.mkdir(parents=True, exist_ok=True)
    upl_readme = upl / "README.md"
    if not upl_readme.is_file():
        upl_readme.write_text(
            "\n".join(
                [
                    "# upload｜營運／上載收據",
                    "",
                    "正本：`yt_upload_result.txt` 或 `yt_upload_result.<channel_key>.txt`",
                    "（`preflight_upload`／上載工人寫入；**同步 goods→DB** 優先讀本目錄）",
                    "",
                ]
            ),
            encoding="utf-8",
        )

    mai = tpl / "manual_ai"
    mai.mkdir(parents=True, exist_ok=True)
    if not (mai / "README.md").is_file():
        (mai / "README.md").write_text(
            "\n".join(
                [
                    "# manual_ai｜外 AI bundle",
                    "",
                    "工序產物（例 `K01_bundle.md`）；由 `flash_manual_ai_bundle` 等工人寫入。",
                    "K00 開產品僅複製空目錄＋本說明。",
                    "",
                ]
            ),
            encoding="utf-8",
        )

    dbm = tpl / "db_mirror"
    dbm.mkdir(parents=True, exist_ok=True)
    if not (dbm / "README.md").is_file():
        (dbm / "README.md").write_text(
            "\n".join(
                [
                    "# db_mirror｜可選庫鏡像",
                    "",
                    "goods→DB 鏡像落點；模板僅空殼。**禁** DB→goods 自動回寫。",
                    "",
                ]
            ),
            encoding="utf-8",
        )


def _read_work_order(slug: str, item: dict[str, Any], run: Path | None = None) -> str:
    lc = item.get("lifecycle") if isinstance(item.get("lifecycle"), dict) else {}
    sb = lc.get("storyboard") if isinstance(lc.get("storyboard"), dict) else {}
    wo = str(sb.get("work_order") or "").strip()
    if wo:
        return wo
    pl = lc.get("topic_payload") if isinstance(lc.get("topic_payload"), dict) else {}
    wo = str(pl.get("work_order") or "").strip()
    if wo:
        return wo
    run = run or episode_run_dir(slug, item)
    cur = run / "topic" / "CURRENT.md"
    if cur.is_file():
        import re

        m = re.search(r"跨工單名[`']?\s*[|｜]\s*[`']?([^`'\n]+)", cur.read_text(encoding="utf-8", errors="replace"))
        if m:
            return m.group(1).strip()
    return ""


def promote_run_to_product_template(
    slug: str,
    *,
    confirm: bool = False,
) -> dict[str, Any]:
    """實例 run → product_template（先 archive 舊模板；文本替占位符）。"""
    if not confirm:
        raise ValueError("須 confirm=True")
    sys.path.insert(0, str(PKG))
    from flash_manifest import episode_run_dir, get_item, studio_title_from_run  # noqa: WPS433

    run = episode_run_dir(slug)
    if not run.is_dir():
        raise FileNotFoundError(f"無 run：{run}")
    item = get_item(slug)
    studio_title = studio_title_from_run(run) or slug
    library_slug = _read_library_slug(run)
    work_order = _read_work_order(slug, item if isinstance(item, dict) else {}, run)

    tpl = PRODUCT_TEMPLATE
    if tpl.is_dir():
        stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
        arch = PKG / "product_template_promote_archive" / f"REV_{stamp}"
        arch.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(tpl, arch)
        shutil.rmtree(tpl)
        print(f"OK archive old product_template -> {arch.relative_to(OUT)}", flush=True)
    tpl.mkdir(parents=True, exist_ok=True)

    n_files = 0
    for src in sorted(run.rglob("*")):
        if src.name in PROMOTE_SKIP_FILES or ".bak." in src.name:
            continue
        if src.suffix.lower() == ".ass" or src.name.startswith(PROMOTE_SKIP_NAME_PREFIXES):
            continue
        rel = src.relative_to(run)
        if _promote_rel_skip(rel):
            continue
        if src.is_file() and src.suffix.lower() in PROMOTE_SKIP_BINARY_SUFFIXES:
            continue
        dest = tpl / rel
        if work_order and work_order in src.name:
            dest = tpl / rel.parent / src.name.replace(work_order, "{{WORK_ORDER}}")
        if src.is_dir():
            dest.mkdir(parents=True, exist_ok=True)
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix.lower() in TEXT_SUFFIXES or src.name == ".gitkeep":
            raw = src.read_text(encoding="utf-8", errors="replace")
            body = _detokenize_for_template(
                raw,
                product_id=slug,
                studio_title=studio_title,
                library_slug=library_slug,
                work_order=work_order,
            )
            dest.write_text(body, encoding="utf-8")
        else:
            shutil.copy2(src, dest)
        n_files += 1

    for sub in _ARCHIVE_GITKEEP:
        d = tpl / sub
        d.mkdir(parents=True, exist_ok=True)
        (d / ".gitkeep").touch(exist_ok=True)

    _write_template_runtime_skeletons(tpl)  # 補缺目錄；promote 已帶正文則不覆寫 README
    purged = purge_storyboard_instance_files(tpl)
    if purged:
        print(f"OK purge template storyboard instances removed={purged}", flush=True)

    subject, _ = _extract_subject_label(studio_title, work_order)
    _write_template_topic_shell(tpl)
    _sanitize_template_texts(
        tpl,
        product_id=slug,
        studio_title=studio_title,
        library_slug=library_slug,
        work_order=work_order,
        subject=subject,
    )
    for junk in list((tpl / "out_source").glob("*")):
        if junk.name in ("README.md", "archive", "shot_pieces"):
            continue
        if junk.is_file():
            junk.unlink()
    for junk in list((tpl / "manual_ai").glob("*")):
        if junk.name == "README.md":
            continue
        if junk.is_file():
            junk.unlink()
    _finalize_one_shot_movie_template(tpl)
    _ensure_template_min_binary_parts(tpl)
    refs = tpl / "assets" / "storyboard_refs"
    if refs.is_dir():
        for f in list(refs.iterdir()):
            if f.is_file() and f.suffix.lower() in PROMOTE_SKIP_BINARY_SUFFIXES:
                f.unlink(missing_ok=True)
    deliver = tpl / "deliver"
    if deliver.is_dir():
        for p in deliver.glob("lyrics*"):
            if p.is_file():
                p.unlink(missing_ok=True)

    pls = tpl / "assets" / "portrait_library_slug.txt"
    if library_slug:
        pls.parent.mkdir(parents=True, exist_ok=True)
        pls.write_text("{{LIBRARY_SLUG}}\n", encoding="utf-8")

    readme = tpl / "README.md"
    readme.write_text(
        "\n".join(
            [
                "# 影片產品樹模板（K00｜開產品）",
                "",
                f"來源：`goods/week/{slug}/`（promote {time.strftime('%Y-%m-%d')}）",
                "",
                "占位符：`{{PRODUCT_ID}}`｜`{{STUDIO_TITLE}}`｜`{{LIBRARY_SLUG}}`｜`{{WORK_ORDER}}`｜`{{SUBJECT}}`｜`{{SUBJECT_EN}}`",
                "模板禁真人名；不含實例 mp4／png（一鏡一電影文字模型在 `deliver/shot_pieces/shot_01/`）。",
                "",
                "**製片模型（硬）：** 一鏡＝一支自洽電影｜`shot_NN/{narration,memo,compose,res,openart}` → `movie.mp4` → 串接 `yt_upload.mp4`。",
                "",
                "工人：`flash_product_scaffold.py`｜K00＝完整 clone",
                "",
            ]
        ),
        encoding="utf-8",
    )
    _write_product_parts_json(tpl, "{{PRODUCT_ID}}")
    print(
        f"OK promote_run_to_product_template slug={slug} files={n_files} -> {tpl.relative_to(OUT)}",
        flush=True,
    )
    return {"slug": slug, "files": n_files, "template": str(tpl.relative_to(OUT))}


def _dest_nonempty(dest: Path) -> bool:
    if not dest.is_file():
        return False
    if dest.suffix.lower() in TEXT_SUFFIXES:
        return dest.stat().st_size > 0
    return dest.stat().st_size > 64


def _write_product_parts_json(run: Path, product_id: str) -> None:
    parts: dict[str, Any] = {
        "schema": "worldlens.flash.product_parts/v1",
        "product_id": product_id,
        "parts": {},
    }
    for rel, key, label in _PARTS_META:
        pf = run / rel
        parts["parts"][key] = {
            "path": rel,
            "label": label,
            "present": pf.is_file() and pf.stat().st_size > 0,
        }
    (run / "PRODUCT_PARTS.json").write_text(
        json.dumps(parts, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def clone_product_from_template(
    run: Path,
    product_id: str,
    *,
    studio_title: str,
    library_slug: str | None = None,
    force: bool = False,
) -> None:
    """從 product_template 複製；force＝覆寫既有檔。"""
    tpl = PRODUCT_TEMPLATE
    if not tpl.is_dir():
        raise FileNotFoundError(
            f"缺產品模板目錄：{tpl}（請建立或從備份還原 product_template）"
        )
    tokens = {
        "PRODUCT_ID": product_id,
        "STUDIO_TITLE": studio_title.strip(),
        "LIBRARY_SLUG": (library_slug or "").strip(),
    }
    run.mkdir(parents=True, exist_ok=True)
    for src in sorted(tpl.rglob("*")):
        if src.name == ".DS_Store":
            continue
        rel = src.relative_to(tpl)
        if _skip_template_clone_file(rel):
            continue
        if src.is_dir():
            (run / rel).mkdir(parents=True, exist_ok=True)
            continue
        dest = run / rel
        if not force and _dest_nonempty(dest):
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix.lower() in TEXT_SUFFIXES or src.name == ".gitkeep":
            body = _apply_tokens(
                src.read_text(encoding="utf-8", errors="replace"), tokens
            )
            dest.write_text(body, encoding="utf-8")
        else:
            shutil.copy2(src, dest)
        _clear_legacy_placeholder_sidecar(dest)
    if library_slug and str(library_slug).strip():
        pls = run / "assets" / "portrait_library_slug.txt"
        pls.write_text(f"{library_slug.strip()}\n", encoding="utf-8")
    # LIFECYCLE 製片 workshop ③ 鏈：須 deliver/storyboard_compose.v1.json（由 shot_pieces 組裝）
    _assemble_storyboard_from_shot_pieces(run, product_id, force=force)
    _write_product_parts_json(run, product_id)


def _assemble_storyboard_from_shot_pieces(
    run: Path, product_id: str, *, force: bool = False
) -> None:
    compose_p = run / "deliver" / "storyboard_compose.v1.json"
    if compose_p.is_file() and not force:
        return
    try:
        from flash_shot_pieces import assemble_pieces, list_piece_shot_ids  # noqa: WPS433
    except ImportError:
        return
    if not list_piece_shot_ids(run):
        return
    try:
        assemble_pieces(product_id)
    except SystemExit:
        # 模板／半成品集缺 memo／compose 四件時不阻 K00
        pass


def ensure_product_scaffold(
    run: Path,
    product_id: str,
    *,
    studio_title: str,
    library_slug: str | None = None,
    force_placeholders: bool = False,
) -> None:
    """K00：從 product_template 複製完整部件樹（force_placeholders＝整樹覆寫）。"""
    clone_product_from_template(
        run,
        product_id,
        studio_title=studio_title,
        library_slug=library_slug,
        force=force_placeholders,
    )


def _text_effectively_empty(path: Path) -> bool:
    if not path.is_file():
        return True
    raw = path.read_text(encoding="utf-8", errors="replace")
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    if not lines:
        return True
    substantive = [
        ln
        for ln in lines
        if not ln.startswith("#")
        and ln != "【標題】"
        and ln != "【說明】"
    ]
    return len(substantive) == 0


def upload_content_empty(run: Path) -> list[str]:
    """M02 唯一硬闸：要上载的内容是否为空。返回原因列表（空=可尝试上传）。"""
    reasons: list[str] = []
    if deliver_video_mp4(run) is None:
        reasons.append("成片 mp4 缺失或过短")
    ytd = run / "deliver" / "yt_title_desc.txt"
    if _text_effectively_empty(ytd):
        reasons.append("标题说明为空")
    title = ""
    if ytd.is_file():
        ylines = ytd.read_text(encoding="utf-8", errors="replace").splitlines()
        for i, line in enumerate(ylines):
            if "標題" in line and i + 1 < len(ylines):
                title = ylines[i + 1].strip()
                break
    if not title.strip():
        reasons.append("【標題】下一行无效")
    return reasons


def _studio_title_for_item(slug: str, item: dict[str, Any] | None) -> str:
    if not isinstance(item, dict):
        return slug
    lc = item.get("lifecycle") if isinstance(item.get("lifecycle"), dict) else {}
    pl = lc.get("topic_payload") if isinstance(lc.get("topic_payload"), dict) else {}
    t = str(pl.get("studio_title") or item.get("studio_title") or "").strip()
    if t:
        return t
    yt = item.get("youtube") if isinstance(item.get("youtube"), dict) else {}
    t2 = str(yt.get("title") or "").strip()
    return t2 or slug


def _library_slug_for_item(item: dict[str, Any] | None) -> str | None:
    if not isinstance(item, dict):
        return None
    pls = str(item.get("portrait_library_slug") or "").strip()
    return pls or None


def backfill_catalog(*, dry_run: bool = False) -> tuple[int, int]:
    """為 WEEK_CATALOG 既有項補部件樹（不覆蓋正式檔）。"""
    sys.path.insert(0, str(PKG))
    from flash_manifest import load_catalog  # noqa: WPS433

    cat = load_catalog()
    items = cat.get("items") if isinstance(cat.get("items"), dict) else {}
    done, skip = 0, 0
    for slug, item in sorted(items.items()):
        run = GOODS / slug
        title = _studio_title_for_item(slug, item if isinstance(item, dict) else None)
        lib = _library_slug_for_item(item if isinstance(item, dict) else None)
        if dry_run:
            print(f"DRY backfill {slug} title={title[:40]!r}", flush=True)
            done += 1
            continue
        before = (run / "PRODUCT_PARTS.json").is_file()
        ensure_product_scaffold(
            run,
            slug,
            studio_title=title,
            library_slug=lib,
            force_placeholders=False,
        )
        if before or (run / "PRODUCT_PARTS.json").is_file():
            done += 1
            print(f"OK backfill {slug}", flush=True)
        else:
            skip += 1
    return done, skip


def main() -> None:
    ap = argparse.ArgumentParser(description="快讯产品部件 scaffold")
    ap.add_argument("--slug", default="")
    ap.add_argument("--studio-title", default="")
    ap.add_argument("--library-slug", default="")
    ap.add_argument("--force-placeholders", action="store_true")
    ap.add_argument("--backfill-all", action="store_true", help="補齊庫內全部 slug 部件樹")
    ap.add_argument(
        "--promote-from-slug",
        default="",
        help="實例 goods/week/<slug> → product_template（須 --confirm）",
    )
    ap.add_argument("--confirm", action="store_true", help="確認覆寫 product_template")
    ap.add_argument(
        "--template-skeletons",
        action="store_true",
        help="僅補 product_template 缺漏的 out_source／upload／manual_ai（缺 README 才寫）",
    )
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument(
        "--purge-template-storyboard",
        action="store_true",
        help="刪 product_template/分鏡項目 誤入的各 slug 實例 batch",
    )
    args = ap.parse_args()
    if args.purge_template_storyboard:
        n = purge_storyboard_instance_files(PRODUCT_TEMPLATE, dry_run=args.dry_run)
        print(f"OK purge-template-storyboard removed={n} dry_run={args.dry_run}", flush=True)
        return
    if args.template_skeletons:
        PRODUCT_TEMPLATE.mkdir(parents=True, exist_ok=True)
        _write_template_runtime_skeletons(PRODUCT_TEMPLATE)
        print("OK template-skeletons", flush=True)
        return
    if args.promote_from_slug.strip():
        if not args.confirm:
            ap.error("promote 須 --confirm")
        promote_run_to_product_template(args.promote_from_slug.strip(), confirm=True)
        return
    if args.backfill_all:
        done, skip = backfill_catalog(dry_run=args.dry_run)
        print(f"OK backfill-all done={done} skip={skip}", flush=True)
        return
    if not args.slug.strip() or not args.studio_title.strip():
        ap.error("需要 --slug 與 --studio-title（或 --backfill-all）")
    run = GOODS / args.slug.strip()
    ensure_product_scaffold(
        run,
        args.slug.strip(),
        studio_title=args.studio_title.strip(),
        library_slug=args.library_slug.strip() or None,
        force_placeholders=args.force_placeholders,
    )
    print(f"OK flash_product_scaffold slug={args.slug}", flush=True)


if __name__ == "__main__":
    main()