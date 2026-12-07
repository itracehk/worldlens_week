#!/usr/bin/env python3
"""匯報分鏡 → OpenArt：**一次只製一張**（`--doc` 指向目錄內任一描述檔）。

**產品目的（省錢）**：有限張分鏡靜幀 ＋ 時間軸 ＋ 淡入換鏡 ＝ 低成本橫板「動畫」。

分工：
  - **主路**：手贴／外加 `.md` → `batches/` → `--doc` 製圖
  - **分割旁路（非必須）**：`flash_storyboard_split.py` 大切小＋編號
  - **本工人**：只對 `--doc` 指到的檔製一張；禁代 split

用法：
  python3 ops/template/WEEK/flash_storyboard_openart.py --doc goods/week/<slug>/deliver/storyboard_openart_batches/<任意名>.md
  python3 ops/template/WEEK/flash_storyboard_openart.py --doc …/<檔>.md --plan
  python3 ops/template/WEEK/flash_storyboard_openart.py --doc …/<檔>.md --dry-run
  python3 ops/template/WEEK/flash_storyboard_openart.py --run goods/week/<slug> --json
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
# template 部件檔名（clone 後落在各集 deliver/）；工人只經 run 路徑讀
STORYBOARD_NAME = "storyboard_memo_v14.md"
SHOT_HEAD = re.compile(r"^##\s*分鏡\s*(\d+)\s*｜\s*(.+?)\s*$", re.M)
BATCH_SHOT_HEAD = re.compile(r"^##\s*分鏡\s*(\d+)\s*｜\s*(.+?)\s*$", re.M)
BATCH_FILE_RE = re.compile(r"^batch_(\d+)\.md$", re.I)
FRAME_SHOT_RE = re.compile(r"^shot_(\d+)(?:_|\.|$)", re.I)
PROMPT_BLOCK = re.compile(
    r"-\s*\*\*AI 視覺生成 Prompt\*\*：\s*\n\s*>\s*`([^`]+)`",
    re.M,
)
CREDIT_PER_SHOT_NANO2 = 30
CREDIT_PER_SHOT_PRO = 40
OPENART_MODEL_DEFAULT = os.environ.get("OPENART_STORYBOARD_MODEL", "nano-banana-pro").strip()
OPENART_MODEL = OPENART_MODEL_DEFAULT or "nano-banana-pro"
AI_VISUAL_PROMPT_RE = re.compile(
    r"-\s*\*\*AI 視覺生成 Prompt\*\*：\s*(.+?)(?=\n\s*-\s*\*\*|\n##\s|\Z)",
    re.S,
)


def _skip_calendar_line(line: str) -> bool:
    return any(
        k in line
        for k in (
            "七日曆",
            "日曆",
            "7 格",
            "7格",
            "週曆",
            "底欄",
            "歌詞",
            "字幕",
            "亮燈",
        )
    )
BATCH_MAX = 16
DEFAULT_BATCH_SIZE = 1


def _rel(p: Path) -> str:
    """邏輯 OUT 相對（goods symlink 實樹 → goods/week/…）。"""
    from flash_shot_pieces import out_rel  # noqa: WPS433

    return out_rel(p)


def _resolve_run(raw: str) -> Path:
    p = Path(raw.strip())
    if not p.is_absolute():
        p = OUT / p
    return p.resolve()


def work_order_from_item(slug: str) -> str:
    try:
        sys.path.insert(0, str(PKG))
        from flash_manifest import get_item  # noqa: WPS433

        item = get_item(slug)
        pl = (item.get("lifecycle") or {}).get("topic_payload") or {}
        if isinstance(pl, dict):
            wo = str(pl.get("work_order") or "").strip()
            if wo:
                return wo
    except Exception:  # noqa: BLE001
        pass
    return ""


def resolve_storyboard_path(
    run: Path | None,
    *,
    slug: str = "",
    work_order: str = "",
    doc: Path | None = None,
) -> Path | None:
    if doc is not None and doc.is_file():
        return doc.resolve()
    # 工人只認各集 goods；template 目錄結構＝clone 的事，此處不感知
    _ = work_order
    _ = slug
    if run is not None:
        cand = run / "deliver" / STORYBOARD_NAME
        return cand if cand.is_file() else cand
    return None


def _visual_prompt_zh_from_chunk(chunk: str) -> str:
    """優先抽 memo「AI 視覺生成 Prompt」中文正文（靜幀主 prompt）。"""
    m = AI_VISUAL_PROMPT_RE.search(chunk)
    if m:
        raw = m.group(1).strip()
        if raw.startswith(">"):
            raw = raw.lstrip(">").strip()
        if raw.startswith("`") and raw.endswith("`"):
            inner = raw.strip("`").strip()
            if re.search(r"[A-Za-z]{20,}", inner) and not re.search(
                r"[\u4e00-\u9fff]{8,}", inner
            ):
                return ""
            return inner
        lines: list[str] = []
        for ln in raw.splitlines():
            s = ln.strip().strip("`")
            if s.startswith(">"):
                s = s.lstrip(">").strip()
            if s:
                lines.append(s)
        return " ".join(lines).strip()
    pm = PROMPT_BLOCK.search(chunk)
    if pm:
        inner = pm.group(1).strip()
        if re.search(r"[\u4e00-\u9fff]{8,}", inner):
            return inner
    return ""


def _prompt_from_chunk(chunk: str) -> str:
    """相容舊欄位名：回中文視覺 prompt。"""
    return _visual_prompt_zh_from_chunk(chunk)


def _ui_copy_from_chunk(chunk: str) -> str:
    """結尾雙卡等「必須入畫」短文；中卡標題／要點預設不強制燒字。"""
    lines: list[str] = []
    for m in re.finditer(r"\*\*左\s*①\*\*：\s*(.+)", chunk):
        lines.append(f"左①：{m.group(1).strip()}")
    for m in re.finditer(r"\*\*右\s*②\*\*：\s*(.+)", chunk):
        lines.append(f"右②：{m.group(1).strip()}")
    for m in re.finditer(r"\*\*左卡（①）\*\*：\s*\*\*(.+?)\*\*", chunk):
        lines.append(f"左卡①：{m.group(1).strip()}")
    for m in re.finditer(r"\*\*右卡（②）\*\*：\s*\*\*(.+?)\*\*", chunk):
        lines.append(f"右卡②：{m.group(1).strip()}")
    seen: set[str] = set()
    out: list[str] = []
    for ln in lines:
        t = ln.strip()
        if t and t not in seen and not _skip_calendar_line(t):
            seen.add(t)
            out.append(t)
    return "\n".join(out)


def _ui_layout_lines_from_chunk(chunk: str) -> list[str]:
    """「UI 版面配置」底下每一條（去 Markdown，保留繁中）。"""
    rows: list[str] = []
    in_ui = False
    for line in chunk.splitlines():
        s = line.strip()
        if "UI 版面配置" in s:
            in_ui = True
            continue
        if in_ui and ("AI 視覺" in s or s.startswith("##")):
            break
        if not in_ui:
            continue
        if not s.startswith("- "):
            continue
        body = s[2:].strip()
        body = re.sub(r"`([^`]+)`", r"\1", body)
        body = re.sub(r"\*\*([^*]+)\*\*", r"\1", body)
        body = re.sub(r"\s+", " ", body).strip()
        if body and not _skip_calendar_line(body):
            rows.append(body)
    return rows


def _studio_header_from_memo(text: str) -> str:
    m = re.search(r"體面標題\s*\*\*`([^`]+)`", text)
    if m:
        return m.group(1).strip()
    m = re.search(r"Traditional Chinese title \"([^\"]+)\"", text)
    if m:
        return m.group(1).strip()
    return "黃仁勳｜國際視野匯報"


def _strip_compose_ref_urls(visual: str) -> str:
    """圖層 2＝compose 工人疊加；OpenArt 句禁燒 URI／嵌入參考圖（預設剝離）。"""
    if not visual.strip():
        return visual
    if os.environ.get("WEEK_OPENART_KEEP_COMPOSE_REFS", "").strip().lower() in (
        "1",
        "true",
        "yes",
    ):
        return visual
    out = visual
    out = re.sub(r"https?://upload\.wikimedia\.org/[^\s）)）]+", "", out)
    out = re.sub(r"https?://commons\.wikimedia\.org/[^\s）)）]+", "", out)
    out = re.sub(
        r"[；;]?\s*右上角嵌入[^。；\n]*",
        "",
        out,
    )
    out = re.sub(r"[；;]?\s*並附[^。；\n]*透明標誌[^。；\n]*", "", out)
    out = re.sub(r"\s{2,}", " ", out).strip()
    return out


# 禁寫 x∈／1920×1080 PNG 等規格字進 prompt｜模型會當成畫面文字畫出來
OPENART_PLATE_BOX_ZH = (
    "構圖硬規（必守｜勿把本段規格字畫進圖）：橫板滿幅資訊圖；"
    "滿幅實底畫布色 #F6F3EC（奶油米，禁透明／棋盤格／純白底）；"
    "主視覺偏上與中部、底部留白給字幕；勿縮成小方塊置中。"
    "畫面內只准畫題目與內容文案，禁畫座標、解析度、PNG、RGB 數字。"
)


def compose_openart_prompt_zh(
    *,
    shot_title: str,
    shot_num: int,
    ui_lines: list[str],
    ui_copy: str,
    studio_header: str,
    visual_prompt: str = "",
) -> str:
    """只送圖層 1 視覺句；URI／頭像／logo＝compose 工人（預設剝離 memo 內 wikimedia）。"""
    del studio_header, shot_title, shot_num  # 標籤不進生圖句
    visual = _strip_compose_ref_urls((visual_prompt or "").strip())
    if visual:
        return f"{visual}\n{OPENART_PLATE_BOX_ZH}"
    # 無視覺段才退回圖表欄（仍不加 CapCut／頂欄／底欄殼）
    bits: list[str] = []
    for ln in ui_lines:
        if ln.startswith(("成片底欄", "底欄", "中卡標題")):
            continue
        bits.append(ln)
    if ui_copy.strip():
        bits.append(ui_copy.strip())
    body = "\n".join(bits).strip()
    if not body:
        return OPENART_PLATE_BOX_ZH
    return f"{body}\n{OPENART_PLATE_BOX_ZH}"


def credit_per_shot(model: str) -> int:
    if "pro" in model.lower():
        return CREDIT_PER_SHOT_PRO
    return CREDIT_PER_SHOT_NANO2


def parse_storyboard(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    studio_header = _studio_header_from_memo(text)
    shots: list[dict[str, str]] = []
    for m in SHOT_HEAD.finditer(text):
        num = m.group(1).strip()
        title = m.group(2).strip()
        start = m.end()
        nxt = SHOT_HEAD.search(text, start)
        chunk = text[start : nxt.start() if nxt else len(text)]
        visual_zh = _visual_prompt_zh_from_chunk(chunk)
        ui_lines = _ui_layout_lines_from_chunk(chunk)
        ui_copy = _ui_copy_from_chunk(chunk)
        prompt = compose_openart_prompt_zh(
            shot_title=title,
            shot_num=int(num),
            ui_lines=ui_lines,
            ui_copy=ui_copy,
            studio_header=studio_header,
            visual_prompt=visual_zh,
        )
        shots.append(
            {
                "shot": num,
                "title": title,
                "prompt": prompt,
                "visual_prompt_en": visual_zh,
                "ui_copy": ui_copy,
                "label": f"分鏡{num}｜{title}",
            }
        )
    return shots


def chunk_batches(shots: list[dict[str, str]], size: int) -> list[list[dict[str, str]]]:
    size = max(1, min(size, BATCH_MAX))
    out: list[list[dict[str, str]]] = []
    for i in range(0, len(shots), size):
        out.append(shots[i : i + size])
    return out


def mcp_batch_note(
    slug: str,
    batch: list[dict[str, str]],
    *,
    batch_no: int,
    source_rel: str,
) -> str:
    lines = [
        f"# 匯報分鏡 batch {batch_no}｜產品ID {slug or '—'}｜{len(batch)} 張",
        f"# 正本分鏡：{source_rel}",
        f"# 模型：{OPENART_MODEL}｜prompt＝memo「AI 視覺生成 Prompt」原文（與外 AI 同句）",
        "# 硬｜本檔正文＝生圖句｜禁工人再包 CapCut／頂欄／底欄殼",
        "# 執行（終端 OpenArt CLI；一鏡一張）：",
        f"#   OUT_ROOT=\"$(pwd -L)\" python3 ops/template/WEEK/flash_storyboard_openart.py "
        f"--doc {source_rel if source_rel.endswith('.md') else '<本檔路徑>'}",
        "# 成品：goods/week/<slug>/deliver/storyboard_frames/shot_XX.jpg",
        "",
    ]
    for s in batch:
        lines.append(f"## {s['label']}")
        lines.append(s["prompt"])
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def write_batch_files(
    *,
    slug: str,
    work_order: str,
    batches: list[list[dict[str, str]]],
    source_rel: str,
    run: Path | None,
) -> list[dict]:
    """正路＝一鏡一夾 `shot_pieces/shot_NN/openart.md`；相容另寫 batches/batch_NN.md。"""
    _ = work_order
    if run is None or not run.is_dir():
        raise ValueError("NEED --run goods/week/<slug>")
    from flash_shot_pieces import piece_dir, piece_openart_path  # noqa: WPS433
    from goods_write_archive import write_text as _goods_write_text  # noqa: WPS433

    run_batch_dir = run / "deliver" / "storyboard_openart_batches"
    run_batch_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    for i, batch in enumerate(batches, start=1):
        note = mcp_batch_note(slug, batch, batch_no=i, source_rel=source_rel)
        # 正路：單鏡 → shot_pieces/shot_NN/openart.md
        primary: Path | None = None
        if len(batch) == 1:
            try:
                sid = int(str(batch[0].get("shot") or i))
            except ValueError:
                sid = i
            piece_dir(run, sid).mkdir(parents=True, exist_ok=True)
            primary = piece_openart_path(run, sid)
            archived_p = _goods_write_text(primary, note, note="split_openart_piece")
            if archived_p:
                print(f"archive ← {_rel(archived_p)}", flush=True)
        # 相容列表：batches/batch_NN.md（可與上同文）
        run_path = run_batch_dir / f"batch_{i:02d}.md"
        archived = _goods_write_text(run_path, note, note="split_batch")
        if archived:
            print(f"archive ← {_rel(archived)}", flush=True)
        doc_path = primary if primary is not None else run_path
        run_rel = _rel(doc_path)
        cli = openart_cli_for_doc(run_rel)
        rows.append(
            {
                "id": doc_path.stem if primary is None else f"shot_{int(batch[0]['shot']):02d}",
                "label": (
                    f"shot_{str(batch[0]['shot']).zfill(2)}/openart.md｜分鏡{batch[0]['shot']}"
                    if len(batch) == 1
                    else f"{run_path.name}｜分鏡{batch[0]['shot']}–{batch[-1]['shot']}"
                ),
                "shot_count": len(batch),
                "shots": [s["shot"] for s in batch],
                "mcp_note": note,
                "credit_est": len(batch) * credit_per_shot(OPENART_MODEL),
                "batch_doc_rel": run_rel,
                "template_doc_rel": "",
                "cli": cli,
                "cli_doc": cli,
            }
        )
    # 只清預設 batch_NN.md 超出鏡數者；**不**動人改名後的任意檔
    _archive_orphan_batch_docs(run_batch_dir, keep_n=len(batches))
    return rows


def _archive_file(src: Path, arch_dir: Path) -> str:
    """orphan 清理：移入指定 archive 目錄（與 goods_write_archive 同戳名）。"""
    if not src.is_file():
        return ""
    from goods_write_archive import archive_stamp  # noqa: WPS433

    arch_dir.mkdir(parents=True, exist_ok=True)
    dest = arch_dir / f"{src.stem}_REV_{archive_stamp()}{src.suffix}"
    if dest.exists():
        dest = arch_dir / f"{src.stem}_REV_{archive_stamp()}_{os.getpid()}{src.suffix}"
    shutil.move(str(src), str(dest))
    return _rel(dest)


def _archive_orphan_batch_docs(batch_dir: Path, *, keep_n: int) -> list[str]:
    """batch_NN.md 超過正本鏡數 → 同層 archive/（禁殘留舊 7／8 批誤導生圖）。"""
    if not batch_dir.is_dir():
        return []
    moved: list[str] = []
    arch = batch_dir / "archive"
    for p in sorted(batch_dir.glob("batch_*.md")):
        m = BATCH_FILE_RE.match(p.name)
        if not m:
            continue
        n = int(m.group(1))
        if n > keep_n:
            rel = _archive_file(p, arch)
            if rel:
                moved.append(rel)
    return moved


def _archive_orphan_frames(frames_dir: Path, *, keep_n: int) -> list[str]:
    """shot_NN* 超過正本鏡數 → 同層 archive/。"""
    if not frames_dir.is_dir():
        return []
    moved: list[str] = []
    arch = frames_dir / "archive"
    seen: set[Path] = set()
    for p in sorted(frames_dir.iterdir()):
        if not p.is_file() or p in seen:
            continue
        m = FRAME_SHOT_RE.match(p.name)
        if not m:
            continue
        n = int(m.group(1))
        if n > keep_n:
            rel = _archive_file(p, arch)
            if rel:
                moved.append(rel)
            seen.add(p)
    return moved


def archive_memo_downstream(run: Path) -> list[str]:
    """memo 改完／split 時：下游成品入同層 archive/（禁殘留舊圖／舊口播）。

    一鏡一夾：只 archive `shot_pieces/shot_NN/` 內下游媒體（openart／plate／audio／movie…）；
    **保留** narration／memo／compose／res／title_desc（文字件；隨後 --export 可覆寫）。
    另清舊散落路徑：storyboard_frames／storyboard_shots／audio/storyboard_shots／yt_upload。
    """
    from flash_shot_pieces import (  # noqa: WPS433
        DOWNSTREAM_NAMES,
        KEEP_ON_DOWNSTREAM_ARCHIVE,
    )
    from goods_write_archive import archive_existing  # noqa: WPS433

    moved: list[str] = []
    keep = set(KEEP_ON_DOWNSTREAM_ARCHIVE)

    def _move(p: Path) -> None:
        arch = archive_existing(p, note="memo_downstream")
        if arch:
            moved.append(_rel(arch))

    pieces = run / "deliver" / "shot_pieces"
    if pieces.is_dir():
        for d in sorted(pieces.glob("shot_*")):
            if not d.is_dir():
                continue
            for p in sorted(d.iterdir()):
                if not p.is_file() or p.name in keep:
                    continue
                if p.name in DOWNSTREAM_NAMES or FRAME_SHOT_RE.match(p.name):
                    _move(p)

    frames = run / "deliver" / "storyboard_frames"
    if frames.is_dir():
        for p in sorted(frames.iterdir()):
            if not p.is_file():
                continue
            if FRAME_SHOT_RE.match(p.name) or re.match(
                r"^batch_\d+_manifest\.json$", p.name, re.I
            ):
                _move(p)

    shots_v = run / "deliver" / "storyboard_shots"
    if shots_v.is_dir():
        for p in sorted(shots_v.iterdir()):
            if not p.is_file():
                continue
            n = p.name
            if re.match(r"^shot_\d+\.mp4$", n, re.I):
                _move(p)
            elif re.match(r"^shot_\d+_review\.ass$", n, re.I):
                _move(p)
            elif n == "compose_shots_manifest.json":
                _move(p)

    shots_a = run / "audio" / "storyboard_shots"
    if shots_a.is_dir():
        for p in sorted(shots_a.iterdir()):
            if not p.is_file():
                continue
            n = p.name
            if re.match(r"^shot_\d+\.mp3$", n, re.I):
                _move(p)
            elif n == "compose_audio_manifest.json":
                _move(p)

    for name in ("yt_upload.mp4", "lyrics_week.ass"):
        _move(run / "deliver" / name)

    return moved


def _batch_titles_from_doc(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    text = path.read_text(encoding="utf-8", errors="replace")
    out: dict[str, str] = {}
    for m in BATCH_SHOT_HEAD.finditer(text):
        out[m.group(1).strip()] = m.group(2).strip()
    return out


def verify_split_vs_memo(
    run: Path,
    shots: list[dict[str, str]],
    *,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> dict[str, Any]:
    """驗：正本分鏡 ↔ openart batches（題／鏡數）；frames 殘檔／過期僅警告或擋生圖。

    ok＝准生圖；issues 非空＝未過閘。
    """
    issues: list[str] = []
    warnings: list[str] = []
    expected = [(str(s["shot"]), str(s["title"])) for s in shots]
    n = len(expected)
    batches_dir = run / "deliver" / "storyboard_openart_batches"
    frames_dir = run / "deliver" / "storyboard_frames"
    memo = run / "deliver" / STORYBOARD_NAME
    memo_mtime = memo.stat().st_mtime if memo.is_file() else 0.0

    batch_files = sorted(batches_dir.glob("batch_*.md")) if batches_dir.is_dir() else []
    found_nums: set[int] = set()
    for p in batch_files:
        m = BATCH_FILE_RE.match(p.name)
        if not m:
            issues.append(f"非標準批次檔名：{p.name}")
            continue
        bn = int(m.group(1))
        found_nums.add(bn)
        if bn > n:
            issues.append(f"殘留舊批次 batch_{bn:02d}.md（正本僅 {n} 鏡）")
            continue
        titles = _batch_titles_from_doc(p)
        # 一分鏡一批時：檔內應剛好對應該鏡
        exp_shot, exp_title = expected[bn - 1]
        got = titles.get(exp_shot) or titles.get(str(int(exp_shot)))
        if not titles:
            issues.append(f"batch_{bn:02d}.md 無「## 分鏡N｜」標題")
        elif got is None:
            issues.append(
                f"batch_{bn:02d}.md 缺分鏡{exp_shot}（檔內={sorted(titles.keys())}）"
            )
        elif got != exp_title:
            issues.append(
                f"batch_{bn:02d}.md 題目不符正本：檔「{got}」≠ memo「{exp_title}」"
            )

    for i in range(1, n + 1):
        if i not in found_nums:
            issues.append(f"缺 batch_{i:02d}.md（先 --run 重切批）")

    orphan_frames: list[str] = []
    stale_frames: list[str] = []
    if frames_dir.is_dir():
        for p in sorted(frames_dir.iterdir()):
            if not p.is_file():
                continue
            m = FRAME_SHOT_RE.match(p.name)
            if not m:
                continue
            sn = int(m.group(1))
            if sn > n:
                orphan_frames.append(p.name)
            elif memo_mtime and p.stat().st_mtime + 1 < memo_mtime:
                # 正本比圖新＝導入後未重生
                if p.name.endswith(".jpg") and "_openart_raw" not in p.name:
                    stale_frames.append(p.name)

    if orphan_frames:
        issues.append(
            f"frames 殘留舊鏡號（>{n}）：{', '.join(orphan_frames[:8])}"
            + ("…" if len(orphan_frames) > 8 else "")
            + "｜加 --prune-stale 入 archive"
        )
    if stale_frames:
        # 只警告：擋生圖會雞生蛋（正要 --batch 重生）
        warnings.append(
            f"frames 早於正本 memo（內容仍舊）：{', '.join(stale_frames[:8])}"
            + ("…" if len(stale_frames) > 8 else "")
            + "｜切批過後用人眼確認題目，再 --batch 重生；勿直接當新圖用"
        )

    # batch_size>1 時題目對帳較鬆；仍擋殘批／缺檔
    _ = batch_size
    return {
        "ok": not issues,
        "shot_count": n,
        "shots": [{"shot": a, "title": b} for a, b in expected],
        "batch_dir": _rel(batches_dir) if batches_dir.is_dir() else "",
        "frames_dir": _rel(frames_dir) if frames_dir.is_dir() else "",
        "issues": issues,
        "warnings": warnings,
        "orphan_frames": orphan_frames,
        "stale_frames": stale_frames,
    }


def print_split_check(rep: dict[str, Any]) -> None:
    status = "OK" if rep.get("ok") else "待對齊"
    print(f"切批狀態 {status}｜正本 {rep.get('shot_count', 0)} 鏡", flush=True)
    for s in rep.get("shots") or []:
        print(f"  - 分鏡{s['shot']}｜{s['title']}", flush=True)
    for issue in rep.get("issues") or []:
        print(f"  ! {issue}", flush=True)
    for w in rep.get("warnings") or []:
        print(f"  ~ {w}", flush=True)
    if not rep.get("ok"):
        print(
            "建議：batches/ 放入描述 .md（手贴即可；split 旁路非必須）再用 --doc 製圖。",
            flush=True,
        )


def _is_batch_prompt_md(path: Path) -> bool:
    """可當 --doc 的描述檔｜排除說明／隱藏／空殼。"""
    if not path.is_file() or path.suffix.lower() != ".md":
        return False
    name = path.name
    if name.startswith("."):
        return False
    stem = path.stem.lower()
    if stem in {"readme", "license", "changelog", "notes", "index"}:
        return False
    return True


def list_batch_md_files(batch_dir: Path) -> list[Path]:
    """目錄內描述 .md（檔名隨意）；不含 README／隱藏檔。"""
    if not batch_dir.is_dir():
        return []
    return sorted(p for p in batch_dir.iterdir() if _is_batch_prompt_md(p))


def openart_cli_for_doc(doc_rel: str) -> str:
    return (
        f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_storyboard_openart.py '
        f"--doc {doc_rel}"
    )


def list_batch_rows_from_disk(
    run: Path,
    slug: str,
    *,
    shots: list[dict[str, str]] | None = None,
) -> list[dict[str, Any]]:
    """O25／kit：優先一鏡一夾 openart.md；否則 batches/*.md。"""
    _ = shots
    _ = slug
    rows: list[dict[str, Any]] = []
    pieces = run / "deliver" / "shot_pieces"
    if pieces.is_dir():
        for d in sorted(pieces.glob("shot_*")):
            if not d.is_dir():
                continue
            m = re.match(r"shot_(\d+)$", d.name)
            if not m:
                continue
            p = d / "openart.md"
            if not p.is_file() or p.stat().st_size < 40:
                continue
            sid = m.group(1)
            titles = _batch_titles_from_doc(p)
            title = titles.get(sid, "") or titles.get(str(int(sid)), "") or d.name
            rel = _rel(p)
            rows.append(
                {
                    "id": d.name,
                    "batch_no": int(sid),
                    "label": f"{d.name}/openart.md｜{title}",
                    "title": title,
                    "shot_count": 1,
                    "shots": [sid],
                    "mcp_note": "",
                    "credit_est": credit_per_shot(OPENART_MODEL),
                    "batch_doc_rel": rel,
                    "template_doc_rel": "",
                    "cli": openart_cli_for_doc(rel),
                    "cli_doc": openart_cli_for_doc(rel),
                }
            )
        if rows:
            return rows
    batch_dir = run / "deliver" / "storyboard_openart_batches"
    for p in list_batch_md_files(batch_dir):
        titles = _batch_titles_from_doc(p)
        shot_nums = sorted(titles.keys(), key=lambda x: int(x) if x.isdigit() else 0)
        title = titles.get(shot_nums[0], "") if shot_nums else ""
        if not title:
            title = p.stem
        rel = _rel(p)
        label = f"{p.name}" + (f"｜{title}" if title and title != p.stem else "")
        rows.append(
            {
                "id": p.stem,
                "batch_no": 0,
                "label": label,
                "title": title,
                "shot_count": max(1, len(titles)) if titles else 1,
                "shots": shot_nums or [],
                "mcp_note": "",
                "credit_est": credit_per_shot(OPENART_MODEL),
                "batch_doc_rel": rel,
                "template_doc_rel": "",
                "cli": openart_cli_for_doc(rel),
                "cli_doc": openart_cli_for_doc(rel),
            }
        )
    return rows


def mirror_full_storyboard_template(work_order: str, source: Path) -> str:
    """兼容舊呼叫｜回傳正本相對路徑；不碰 template 目錄。"""
    _ = work_order
    if source is not None and source.is_file():
        return _rel(source)
    return ""


def storyboard_openart_kit(
    run: Path,
    slug: str,
    *,
    batch_size: int = DEFAULT_BATCH_SIZE,
    model: str | None = None,
    materialize: bool = False,
) -> dict:
    """分鏡 kit（O25）。

    預設／報表：`materialize=False`＝只讀已切好的 batch 檔當列。
    列檔只讀目錄；split＝旁路（勿在刷 O25 時寫碟）。
    ``materialize=True``＝兼容舊呼叫，等同可選 split 寫入。
    """
    global OPENART_MODEL
    if model:
        OPENART_MODEL = model.strip()
    work_order = work_order_from_item(slug)
    sb = resolve_storyboard_path(run, slug=slug, work_order=work_order)
    sb_path = sb if sb and sb.is_file() else None
    shots = parse_storyboard(sb_path) if sb_path else []
    source_rel = _rel(sb_path) if sb_path else ""
    template_full_rel = ""
    if materialize and sb_path:
        if work_order:
            template_full_rel = mirror_full_storyboard_template(work_order, sb_path)
        batches = chunk_batches(shots, batch_size)
        batch_rows = write_batch_files(
            slug=slug,
            work_order=work_order,
            batches=batches,
            source_rel=source_rel,
            run=run if run.is_dir() else None,
        )
    else:
        # 只列目錄實檔；禁依正本臆造「尚未分割」假列／假 CLI
        batch_rows = list_batch_rows_from_disk(run, slug, shots=shots)
    total_credit = sum(int(b.get("credit_est") or 0) for b in batch_rows)
    display_name = f"{work_order}_分鏡.md" if work_order else STORYBOARD_NAME
    cli_split = (
        f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_storyboard_split.py '
        f"--run goods/week/{slug}"
    )
    return {
        "storyboard_rel": source_rel,
        "storyboard_template_rel": template_full_rel or source_rel,
        "storyboard_display_name": display_name,
        "storyboard_shot_count": len(shots) or len(batch_rows),
        "storyboard_credit_per_shot": credit_per_shot(OPENART_MODEL),
        "storyboard_openart_model": OPENART_MODEL,
        "storyboard_credit_est_total": total_credit,
        "storyboard_openart_batches": batch_rows,
        "storyboard_batches_dir": f"goods/week/{slug}/deliver/storyboard_openart_batches/",
        "storyboard_frames_dir": f"goods/week/{slug}/deliver/storyboard_frames/",
        "cli_storyboard_split": cli_split,
        "cli_storyboard_parse": cli_split,
        "cli_storyboard_all": (
            f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_storyboard_openart.py '
            f"--run goods/week/{slug} --json"
        ),
    }


def _is_batch_doc(path: Path) -> bool:
    name = path.name.lower()
    return "batch" in name or re.search(r"_batch\d", name, re.I) is not None


def _execute_batch(
    run: Path | None,
    slug: str,
    batch: list[dict[str, str]],
    *,
    batch_no: int,
    dry_run: bool,
    model: str,
) -> int:
    from openart_cli_runner import run_storyboard_batch  # noqa: WPS433

    if run is None or not run.is_dir():
        raise ValueError(
            "NEED --run goods/week/<slug>｜無法從 --doc 推集路徑"
            "（goods symlink 時請帶 --run，或用 goods/week/<slug>/… 相對路徑）"
        )
    from flash_shot_pieces import piece_dir  # noqa: WPS433

    # 一鏡一夾：輸出 plate 進 shot_pieces/shot_NN/
    if len(batch) == 1:
        try:
            sid = int(str(batch[0].get("shot") or "0"))
        except ValueError:
            sid = 0
        if sid > 0:
            frames_dir = piece_dir(run, sid)
            frames_dir.mkdir(parents=True, exist_ok=True)
        else:
            frames_dir = run / "deliver" / "storyboard_frames"
            frames_dir.mkdir(parents=True, exist_ok=True)
    else:
        frames_dir = run / "deliver" / "storyboard_frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
    manifest = run_storyboard_batch(
        batch,
        frames_dir=frames_dir,
        model=model,
        dry_run=dry_run,
        slug=slug,
        batch_no=batch_no,
    )
    ok = all(r.get("ok") for r in manifest.get("results") or [])
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def _shot_num_from_name(path: Path) -> str:
    m = re.search(r"(\d+)", path.stem)
    return str(int(m.group(1))) if m else "1"


def _shots_from_batch_doc(path: Path) -> list[dict[str, str]]:
    """從目錄內任一描述 .md 抽鏡（檔名隨意）。"""
    if not path.is_file() or path.stat().st_size < 40:
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    shots: list[dict[str, str]] = []
    for m in BATCH_SHOT_HEAD.finditer(text):
        num = m.group(1).strip()
        title = m.group(2).strip()
        start = m.end()
        nxt = BATCH_SHOT_HEAD.search(text, start)
        chunk = text[start : nxt.start() if nxt else len(text)].strip()
        prompt = chunk
        if not prompt or len(prompt) < 40:
            continue
        shots.append(
            {
                "shot": num,
                "title": title,
                "prompt": prompt,
                "visual_prompt_en": "",
                "ui_copy": "",
                "label": f"分鏡{num}｜{title}",
            }
        )
    if shots:
        return shots
    # 無「## 分鏡N｜」：整檔非註解正文當單鏡 prompt（檔名可隨意）
    body_lines = [
        ln
        for ln in text.splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    prompt = "\n".join(body_lines).strip()
    if not prompt or len(prompt) < 40:
        return []
    num = _shot_num_from_name(path)
    return [
        {
            "shot": num,
            "title": path.stem,
            "prompt": prompt,
            "visual_prompt_en": "",
            "ui_copy": "",
            "label": f"分鏡{num}｜{path.stem}",
        }
    ]


def _require_nonempty_shots(shots: list[dict[str, str]], *, where: str) -> str:
    """0 輸入／空 prompt＝錯誤字串；通過回空字串。"""
    if not shots:
        return f"MISS 0 鏡｜{where}"
    for s in shots:
        p = (s.get("prompt") or "").strip()
        if not p:
            return f"MISS empty_prompt｜分鏡{s.get('shot')}｜{where}"
        if len(p) < 40:
            return f"MISS prompt 過短｜分鏡{s.get('shot')}｜{where}"
    return ""


def main() -> int:
    ap = argparse.ArgumentParser(
        description="匯報分鏡 OpenArt：--doc 指向目錄內任一 .md（檔名隨意｜禁代 split）"
    )
    ap.add_argument("--run", default="", help="goods/week/<slug>（配合 --json 列目錄）")
    ap.add_argument("--doc", default="", help="單一描述 .md（目錄內檔名可隨意）")
    ap.add_argument(
        "--batch-size",
        type=int,
        default=DEFAULT_BATCH_SIZE,
        help="僅 kit／兼容",
    )
    ap.add_argument("--json", action="store_true", help="只列目錄內實檔＋CLI")
    ap.add_argument(
        "--execute",
        action="store_true",
        help="兼容舊旗標（有 --doc 且非 --plan 即製圖）",
    )
    ap.add_argument("--plan", action="store_true", help="只印本檔 prompt，不呼叫 openart")
    ap.add_argument("--dry-run", action="store_true", help="openart generate --dry-run")
    ap.add_argument(
        "--model",
        default=OPENART_MODEL_DEFAULT,
        help="OpenArt 模型 id（預設 nano-banana-pro）",
    )
    args = ap.parse_args()
    model = (args.model or OPENART_MODEL_DEFAULT).strip()
    global OPENART_MODEL
    OPENART_MODEL = model
    run: Path | None = None
    slug = ""
    doc: Path | None = None
    if args.doc.strip():
        doc = _resolve_run(args.doc)
    if args.run.strip():
        run = _resolve_run(args.run)
        slug = run.name

    if args.json:
        if run is None:
            print("NEED --run goods/week/<slug> --json", file=sys.stderr)
            return 2
        kit = storyboard_openart_kit(run, slug, batch_size=args.batch_size, model=model)
        print(json.dumps(kit, ensure_ascii=False, indent=2))
        return 0

    if doc is None:
        if run is not None:
            rows = list_batch_rows_from_disk(run, slug)
            print(
                "NEED --doc <目錄內某個.md>｜檔名隨意；目錄現有：",
                file=sys.stderr,
            )
            if not rows:
                print("  （空｜手贴 .md 進 batches/ 即可；split 非必須）", file=sys.stderr)
            for b in rows:
                print(f"  {b.get('batch_doc_rel')}｜{b.get('cli')}", file=sys.stderr)
            return 2
        ap.error("需要 --doc <描述.md> 或 --run … --json")

    if not _is_batch_prompt_md(doc):
        print(
            f"MISS 非製圖描述檔（例 README）｜{_rel(doc)}｜請 --doc 指向 batches/ 內 batch_*.md 等",
            file=sys.stderr,
        )
        return 2
    if not doc.is_file() or doc.stat().st_size < 40:
        print(f"MISS 空／過短｜{_rel(doc)}", file=sys.stderr)
        return 2

    # 推 run／slug（若未給 --run）
    # 硬｜goods 常為 symlink（resolve 後實樹無 "goods" 段）→ 禁只靠 resolve().parts 找 goods
    if run is None:
        infer_cands: list[Path] = []
        raw_doc = args.doc.strip()
        if raw_doc:
            rp = Path(raw_doc)
            infer_cands.append(rp if rp.is_absolute() else (OUT / rp))
        infer_cands.append(doc)
        for cand in infer_cands:
            parts = cand.parts
            if "week" not in parts:
                continue
            try:
                i = parts.index("week")
                if i + 1 >= len(parts):
                    continue
                cand_slug = parts[i + 1]
                cand_run = OUT / "goods" / "week" / cand_slug
                if cand_run.is_dir():
                    slug = cand_slug
                    run = cand_run
                    break
            except ValueError:
                continue

    shots = _shots_from_batch_doc(doc)
    err = _require_nonempty_shots(shots, where=_rel(doc))
    if err:
        print(err, file=sys.stderr)
        return 2
    if len(shots) != 1:
        print(
            f"NEED 單鏡描述檔｜{_rel(doc)} 內解析出 {len(shots)} 鏡｜請拆成單檔",
            file=sys.stderr,
        )
        return 2

    batch_no = int(str(shots[0].get("shot") or _shot_num_from_name(doc)) or 1)
    if args.plan:
        print(
            mcp_batch_note(
                slug, shots, batch_no=batch_no, source_rel=_rel(doc)
            )
        )
        return 0

    try:
        return _execute_batch(
            run if run and run.is_dir() else None,
            slug,
            shots,
            batch_no=batch_no,
            dry_run=args.dry_run,
            model=model,
        )
    except ValueError as e:
        msg = str(e)
        print(msg, file=sys.stderr)
        print(msg, flush=True)  # UI 若只收 stdout 也能見
        return 2


if __name__ == "__main__":
    raise SystemExit(main())