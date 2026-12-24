#!/usr/bin/env python3
"""外 AI（Google AI／Gemini）產物匯入｜覆寫前 archive 舊正本。

**單工（硬）：** 只把 `--dir`／`--week-full` 拆出的 staging **複製進** `goods/week/<slug>/`
正本（含可選 `shot_pieces` → `deliver/shot_pieces` 拷貝）。**禁**代跑 export／assemble／split。

**脫離系統（硬｜預設）：** 只寫 goods；**不**要求 slug 在 `WEEK_CATALOG`。
庫／emit／lifecycle＝`--sync-catalog` 或 `WORLDLENS_WORKER_SYNC_SYSTEM=1`。
後續見 `ops/template/WEEK/WORKER_JOBS.md`。

硬：
- ⑧營運已掛 video_id → 拒絕（禁覆寫上線集）
- 每次覆寫 topic／narration／分鏡／標題說明前先 archive
- 產品ID 僅來自參數；修正檔內錯誤 slug 路徑頭

用法（二選一）：

  **A｜分檔** — `--dir`（通常 goods/week/<slug>/out_source/）：
    python3 ops/template/WEEK/flash_external_ai_import.py \\
      --slug <產品ID> --dir goods/week/<slug>/out_source --confirm-overwrite

  **B｜WEEK_FULL** — 先 `flash_week_full_unpack` 或本腳本 `--week-full`：
    python3 ops/template/WEEK/flash_external_ai_import.py \\
      --slug <產品ID> --week-full goods/week/<id>/out_source/WEEK_FULL_….md \\
      --confirm-overwrite

  A2 整檔 memo+compose 匯入後：**另跑** `flash_shot_pieces.py --slug <id> --export`
  件包匯入後：**另跑** `flash_shot_pieces.py --slug <id> --assemble`

  單檔覆寫：--file CURRENT.md（可重複）＋--dir <路徑>
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
sys.path.insert(0, str(PKG))

from flash_manifest import (  # noqa: E402
    apply_narration_write_snapshot,
    effective_youtube,
    get_item,
    sync_item_from_run,
    upsert_item,
    _now,
)
from flash_part_archive import archive_part  # noqa: E402

OUT_SOURCE_SUBDIR = "out_source"

IMPORT_FILES: dict[str, str] = {
    "CURRENT.md": "topic/CURRENT.md",
    "narration_v2_hormone.txt": "audio/narration_v2_hormone.txt",
    "storyboard_memo_v14.md": "deliver/storyboard_memo_v14.md",
    "storyboard_compose.v1.json": "deliver/storyboard_compose.v1.json",
    "week_yt_title_desc.txt": "deliver/week_yt_title_desc.txt",
}

ARCHIVE_PART_FOR_DEST: dict[str, str] = {
    "topic/CURRENT.md": "topic",
    "audio/narration_v2_hormone.txt": "narration",
    "deliver/yt_title_desc.txt": "title_desc",
}


def _stamp() -> str:
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())


def out_source_dir(slug: str, item: dict[str, Any] | None = None) -> Path:
    from worker_standalone import goods_run_dir  # noqa: WPS433

    return goods_run_dir(slug, item) / OUT_SOURCE_SUBDIR


def _out_source_readme_body() -> str:
    return "\n".join(
        [
            "# out_source｜外 AI 匯入等候",
            "",
            "**手改正本（隨時）：** Finder／編輯器直接改 `goods/week/<slug>/` 下任一檔",
            "（O25 編輯器儲存前自動 archive）＝合法；不必先匯入。",
            "",
            "**經匯入工人：** 外 AI 件先放本夾，再 `flash_external_ai_import.py --dir …/out_source`。",
            "",
            "## 路徑 A｜分檔（正路・仍支援）",
            "",
            "本目錄根檔（檔名固定）：",
            "- `CURRENT.md` → topic/CURRENT.md",
            "- `narration_v2_hormone.txt` → audio/",
            "- `week_yt_title_desc.txt` → deliver/",
            "- `storyboard_memo_v14.md`（整檔分鏡 memo｜可與下二擇一）",
            "- `storyboard_compose.v1.json`（整檔 compose｜與上成對）",
            "",
            "**路徑 A2｜整檔再拆：** 整檔 memo＋整檔 compose（主檔仍分）→ **匯入** → **`flash_shot_pieces --export`**",
            "→ **`flash_storyboard_split`** 產 `openart.md`（標竿 f27b4d）。",
            "若同時有舊 `out_source/shot_pieces/` → 匯入前**自動整夾**移入 `out_source/archive/shot_pieces_A2_*`（A2 優先）。",
            "",
            "子目錄 **P05 分鏡件：** `shot_pieces/shot_NN/{narration.txt,memo.md,compose.json,res.md}`",
            "（與 A2 二擇一；匯入後另跑 `--assemble`，不與 A2 export 混用）＋可選 `_memo_header.md`",
            "",
            "匯入：",
            "```bash",
            "python3 ops/template/WEEK/flash_external_ai_import.py \\",
            "  --slug <產品ID> --dir goods/week/<slug>/out_source --confirm-overwrite",
            "```",
            "或 O25【導入】「从 out_source 匯入」。",
            "",
            "## 路徑 B｜WEEK_FULL 總包（單檔多段｜全流程）",
            "",
            "放 `WEEK_FULL_<slug>….md`（段首 `## FILE: \\`goods/week/…\\``）→ 先拆再匯：",
            "```bash",
            "python3 ops/template/WEEK/flash_week_full_unpack.py \\",
            "  --slug <產品ID> --file …/out_source/WEEK_FULL_….md --import",
            "```",
            "或 `flash_external_ai_import.py --week-full <總包.md> --confirm-overwrite`",
            "（拆完總包移入 `archive/`；其餘同路徑 A 的 run_import）。",
            "",
            "A 與 B **可混用目錄慣例**，但**不要**同一部件只留總包又不拆、又期待自動匯入。",
            "",
            "覆寫正本前 archive；分檔根檔匯入成功後移入 `out_source/archive/`。",
            "",
        ]
    ) + "\n"


def resolve_staging_dir(slug: str, dir_arg: str = "", *, item: dict[str, Any] | None = None) -> Path:
    """匯入等候目錄：顯式 --dir；省略時＝goods/week/<slug>/out_source。"""
    raw = (dir_arg or "").strip()
    if raw:
        p = Path(raw).expanduser()
        if not p.is_absolute():
            p = OUT / p
        return p.resolve()
    return out_source_dir(slug, item).resolve()


def import_cli(slug: str, staging_dir: Path | str) -> str:
    p = Path(staging_dir).resolve()
    try:
        rel = p.relative_to(OUT.resolve()).as_posix()
    except ValueError:
        rel = str(p)
    return (
        f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_external_ai_import.py '
        f"--slug {slug} --dir {rel} --confirm-overwrite"
    )


def ensure_out_source(slug: str, item: dict[str, Any] | None = None) -> Path:
    """外 AI 產物等候夾（硬：匯入前先把檔放這裡）。"""
    item = item if item is not None else get_item(slug)
    d = out_source_dir(slug, item)
    d.mkdir(parents=True, exist_ok=True)
    readme = d / "README.md"
    body = _out_source_readme_body()
    if not readme.is_file() or readme.read_text(encoding="utf-8", errors="replace") != body:
        readme.write_text(body, encoding="utf-8")
    return d


def _shot_pieces_pending(staging: Path) -> list[dict[str, Any]]:
    root = staging / "shot_pieces"
    if not root.is_dir():
        return []
    rows: list[dict[str, Any]] = []
    total = 0
    n_shots = 0
    for shot_d in sorted(root.glob("shot_*")):
        if not shot_d.is_dir():
            continue
        n_shots += 1
        for name in ("narration.txt", "memo.md", "compose.json", "res.md"):
            p = shot_d / name
            if p.is_file() and p.stat().st_size > 0:
                total += p.stat().st_size
                rows.append(
                    {
                        "name": f"shot_pieces/{shot_d.name}/{name}",
                        "bytes": p.stat().st_size,
                    }
                )
    hdr = root / "_memo_header.md"
    if hdr.is_file() and hdr.stat().st_size > 0:
        rows.insert(
            0,
            {"name": "shot_pieces/_memo_header.md", "bytes": hdr.stat().st_size},
        )
        total += hdr.stat().st_size
    if n_shots and not rows:
        rows.append({"name": f"shot_pieces/（{n_shots} 鏡空）", "bytes": 0})
    _ = total
    return rows


def list_out_source_pending(
    slug: str,
    *,
    create: bool = False,
    item: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """等候匯入的檔（允許檔名集合＋shot_pieces）。

    ``create=False``（預設｜報表）：**不** mkdir／不建 goods 樹。
    """
    d = ensure_out_source(slug, item) if create else out_source_dir(slug, item)
    if not d.is_dir():
        return []
    pending: list[dict[str, Any]] = []
    for base in IMPORT_FILES:
        p = d / base
        if p.is_file() and p.stat().st_size > 0:
            pending.append(
                {
                    "name": base,
                    "bytes": p.stat().st_size,
                }
            )
    pending.extend(_shot_pieces_pending(d))
    return pending


def import_allowed(
    slug: str,
    item: dict[str, Any] | None = None,
    *,
    sync_system: bool | None = None,
) -> tuple[bool, str]:
    from flash_product_discard import is_discarded_goods  # noqa: WPS433
    from worker_standalone import (  # noqa: WPS433
        goods_has_published_video,
        goods_run_dir,
        resolve_sync_system,
    )

    sync = resolve_sync_system(sync_system)
    run = goods_run_dir(slug, item if sync else None)
    if is_discarded_goods(slug, run):
        return False, "goods _PRODUCT_DISCARDED.md｜禁匯入"
    if goods_has_published_video(run):
        return False, "⑧營運 deliver 已掛 video_id（goods）｜禁匯入覆寫"
    if sync:
        it = item if item is not None else get_item(slug)
        yt = effective_youtube(it)
        if str(yt.get("video_id") or "").strip():
            return False, "⑧營運已掛片（庫 video_id）｜禁匯入覆寫"
    return True, ""


def _archive_imported_source(run: Path, src: Path, *, note: str) -> str | None:
    """匯入成功後：來源檔留底於 out_source/archive/；若原在等候根目錄則移走。"""
    osrc = run / OUT_SOURCE_SUBDIR
    arch = osrc / "archive"
    arch.mkdir(parents=True, exist_ok=True)
    if not src.is_file() or src.stat().st_size == 0:
        return None
    if src.resolve().parent == arch.resolve():
        return None
    stem = src.stem if src.stem else src.name
    dest = arch / f"{stem}_REV_{_stamp()}{src.suffix}"
    shutil.copy2(src, dest)
    from flash_shot_pieces import out_rel  # noqa: WPS433

    rel = out_rel(dest)
    try:
        rel_os = src.resolve().relative_to(osrc.resolve())
        in_waiter = (
            len(rel_os.parts) == 1
            and src.name != "README.md"
            and (
                src.name in IMPORT_FILES
                or src.name.startswith("WEEK_FULL_")
            )
        )
    except ValueError:
        in_waiter = False
    if in_waiter:
        try:
            src.unlink()
        except OSError:
            pass
    print(
        f"OK archive import source -> {rel}"
        + (f" note={note[:40]}" if note else ""),
        flush=True,
    )
    return rel


def _a2_whole_storyboard_pending(staging_dir: Path) -> bool:
    memo = staging_dir / "storyboard_memo_v14.md"
    comp = staging_dir / "storyboard_compose.v1.json"
    return (
        memo.is_file()
        and memo.stat().st_size > 80
        and comp.is_file()
        and comp.stat().st_size > 40
    )


def _archive_conflicting_out_source_shot_pieces(
    staging_dir: Path,
    *,
    note: str = "",
) -> str | None:
    """A2 整檔待匯入時，舊 `out_source/shot_pieces` 會走 assemble → 整夾挪 archive。"""
    _ = note
    pieces = staging_dir / "shot_pieces"
    if not pieces.is_dir():
        return None
    if not _a2_whole_storyboard_pending(staging_dir):
        return None
    arch = staging_dir / "archive"
    arch.mkdir(parents=True, exist_ok=True)
    dest = arch / f"shot_pieces_A2_{_stamp()}"
    if dest.exists():
        dest = arch / f"shot_pieces_A2_{_stamp()}_{os.getpid()}"
    shutil.move(str(pieces), str(dest))
    from flash_shot_pieces import out_rel  # noqa: WPS433

    rel = out_rel(dest)
    print(f"OK A2｜archive 舊 out_source/shot_pieces -> {rel}", flush=True)
    return rel


def _archive_deliver_named(run: Path, filename: str, *, note: str) -> str | None:
    src = run / "deliver" / filename
    if not src.is_file() or src.stat().st_size == 0:
        return None
    arch = run / "deliver" / "archive"
    arch.mkdir(parents=True, exist_ok=True)
    dest = arch / f"{src.stem}_REV_{_stamp()}{src.suffix}"
    shutil.copy2(src, dest)
    from flash_shot_pieces import out_rel  # noqa: WPS433

    rel = out_rel(dest)
    print(f"OK archive deliver/{filename} -> {rel}", flush=True)
    _ = note
    return rel


_SLUG_TOKEN_RE = re.compile(
    r"(?<![\w/-])(\d{4}-\d{2}-\d{2}_(?:week|celeb)-[\w.-]+)(?![\w.-])"
)


def _fix_import_body(text: str, slug: str) -> str:
    text = text.replace("2026-12-01_jensen-huang-return", slug)  # 常見 Gemini 誤 id
    lines = text.splitlines()
    while lines and re.match(r"^goods/week/\S+$", lines[0].strip()):
        lines = lines[1:]
        while lines and not lines[0].strip():
            lines = lines[1:]
    text = "\n".join(lines)
    text = re.sub(
        r"goods/week/\d{4}-\d{2}-\d{2}_[\w.-]+",
        f"goods/week/{slug}",
        text,
    )

    def _slug_sub(m: re.Match[str]) -> str:
        return slug if m.group(1) != slug else m.group(1)

    text = _SLUG_TOKEN_RE.sub(_slug_sub, text)
    return text.strip() + "\n"


def _pick_library_slug(text: str) -> str:
    m = re.search(r"library_slug[`']?\s*[:：]\s*[`']?([\w-]+)", text, re.I)
    if m:
        return m.group(1).strip()
    m = re.search(r"肖像掛庫[`']?\s*[:：]\s*`?([\w-]+)`?", text)
    if m:
        return m.group(1).strip()
    m = re.search(r"主角:.*[`'」]([a-z0-9][\w-]{2,})[`'「]", text, re.I)
    if m:
        return m.group(1).strip()
    return ""


def _normalize_topic_current(body: str, slug: str) -> str:
    body = _fix_import_body(body, slug)
    # 標題／產品ID 行強制對齊本集 slug；正文版型（條列／表格）原文落庫
    lines = body.splitlines()
    out: list[str] = []
    for i, line in enumerate(lines):
        if i == 0 and re.match(r"^#\s*選題[｜|]", line):
            line = re.sub(
                r"^(#\s*選題[｜|])\S+",
                rf"\g<1>{slug}",
                line,
                count=1,
            )
        if i == 0 and line.startswith("#") and "匯報選題" in line:
            line = re.sub(
                r"(匯報選題｜)(\S+)",
                rf"\g<1>{slug}",
                line,
                count=1,
            )
        if "產品ID" in line:
            line = re.sub(
                r"(`?)(\d{4}-\d{2}-\d{2}_(?:week|celeb)-[\w.-]+)(`?)",
                lambda m: f"{m.group(1)}{slug}{m.group(3)}",
                line,
                count=1,
            )
        out.append(line)
    body = "\n".join(out)

    if body.startswith("# 鎖題表") and "匯報選題｜產品ID=" not in body[:400]:
        knife = ""
        for line in body.splitlines():
            if "主線一句" in line:
                knife = re.sub(r"^-\s*\*\*主線一句\*\*[:：]?", "", line).strip()
                break
        studio = (
            "黃仁勳｜全票復職與合規定錨"
            if "黃仁勳" in body
            else "（匯入待改標題）"
        )
        if knife and "｜" in knife:
            studio = knife.split("，")[0][:48] or studio
        header = [
            f"# 匯報選題｜產品ID={slug}",
            f"大標：{studio}",
            "",
            "## 要点",
            "",
            f"刀：{knife[:220]}" if knife else "",
            "",
            "vs public：外 AI 匯入（O25【導入】）｜可過",
            "",
            "---",
            "",
        ]
        return "\n".join(x for x in header if x is not None) + body
    return body if body.endswith("\n") else body + "\n"


def _collect_sources(
    *,
    staging_dir: Path | None,
    explicit: list[Path],
) -> dict[str, Path]:
    found: dict[str, Path] = {}
    if staging_dir and staging_dir.is_dir():
        for base, dest in IMPORT_FILES.items():
            direct = staging_dir / base
            if direct.is_file():
                found[dest] = direct
                continue
            for p in staging_dir.rglob(base):
                if not p.is_file():
                    continue
                if OUT_SOURCE_SUBDIR in p.parts and "archive" in p.parts:
                    continue
                found[dest] = p
                break
    for p in explicit:
        if not p.is_file():
            continue
        key = p.name
        if key in IMPORT_FILES:
            found[IMPORT_FILES[key]] = p
    return found


def run_import(
    slug: str,
    sources: dict[str, Path],
    *,
    note: str = "",
    staging_dir: Path | None = None,
    sync_system: bool | None = None,
) -> dict[str, Any]:
    from worker_standalone import goods_run_dir, resolve_sync_system  # noqa: WPS433

    sync = resolve_sync_system(sync_system)
    ok, reason = import_allowed(slug, sync_system=sync)
    if not ok:
        raise ValueError(reason)
    item: dict[str, Any] = get_item(slug) if sync else {}
    run = goods_run_dir(slug, item if sync else None)
    run.mkdir(parents=True, exist_ok=True)
    imported: list[str] = []
    source_archived: list[str] = []
    note = (note or "external_ai_import")[:280]
    pieces_info: dict[str, Any] | None = None
    a2_archived_pieces: str | None = None

    if staging_dir and staging_dir.is_dir():
        a2_archived_pieces = _archive_conflicting_out_source_shot_pieces(
            staging_dir, note=note
        )

    # 分鏡獨立件：只 copy → deliver/shot_pieces（assemble＝另工人）
    if staging_dir and (staging_dir / "shot_pieces").is_dir():
        from flash_shot_pieces import copy_out_source_pieces_into_deliver  # noqa: WPS433

        pieces_info = copy_out_source_pieces_into_deliver(slug, staging_dir)
        if pieces_info.get("ok"):
            imported.append("deliver/shot_pieces/")
            print(
                f"OK shot_pieces copy｜shots={pieces_info.get('shots')}",
                flush=True,
            )
            print(
                f"HINT 下一步：python3 ops/template/WEEK/flash_shot_pieces.py "
                f"--slug {slug} --assemble",
                flush=True,
            )
            for shot_d in sorted((staging_dir / "shot_pieces").glob("shot_*")):
                memo_src = shot_d / "memo.md"
                if memo_src.is_file():
                    snap = _archive_imported_source(run, memo_src, note=note)
                    if snap:
                        source_archived.append(snap)

    if not sources and not (pieces_info and pieces_info.get("ok")):
        raise ValueError("no_import_files")

    if "topic/CURRENT.md" in sources:
        archive_part(slug, "topic", note=f"pre_import {note}")
    if "audio/narration_v2_hormone.txt" in sources:
        archive_part(slug, "narration", note=f"pre_import {note}")
    if "deliver/storyboard_memo_v14.md" in sources:
        _archive_deliver_named(run, "storyboard_memo_v14.md", note=note)
    if "deliver/storyboard_compose.v1.json" in sources:
        _archive_deliver_named(run, "storyboard_compose.v1.json", note=note)
    if "deliver/week_yt_title_desc.txt" in sources:
        _archive_deliver_named(run, "week_yt_title_desc.txt", note=note)
        archive_part(slug, "title_desc", note=f"pre_import {note}")

    lib_slug = ""
    saved_week_yt: str | None = None
    for dest_rel, src in sources.items():
        dest = run / dest_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        body = _fix_import_body(src.read_text(encoding="utf-8", errors="replace"), slug)
        if dest_rel == "topic/CURRENT.md":
            body = _normalize_topic_current(body, slug)
            lib_slug = _pick_library_slug(body) or lib_slug
        if dest_rel == "audio/narration_v2_hormone.txt":
            from narration_format import normalize_narration_text  # noqa: WPS433

            body = normalize_narration_text(body)
        from goods_write_archive import write_text as _goods_write_text  # noqa: WPS433

        # 若上段已 copy-archive，此處再 move-archive 僅當檔仍在；禁裸覆寫
        arch = _goods_write_text(dest, body, note=f"import {dest_rel}")
        from flash_shot_pieces import out_rel  # noqa: WPS433

        if arch:
            print(f"archive ← {out_rel(arch)}", flush=True)
        imported.append(dest_rel)
        print(f"OK wrote {out_rel(dest)}", flush=True)
        if dest_rel == "deliver/week_yt_title_desc.txt":
            saved_week_yt = body
        snap = _archive_imported_source(run, src, note=note)
        if snap:
            source_archived.append(snap)

    if "deliver/week_yt_title_desc.txt" in sources:
        wyd = run / "deliver" / "week_yt_title_desc.txt"
        ytd = run / "deliver" / "yt_title_desc.txt"
        if wyd.is_file():
            ytd.write_text(wyd.read_text(encoding="utf-8"), encoding="utf-8")
        try:
            from flash_week_title_desc import mark_title_desc_imported  # noqa: WPS433

            mark_title_desc_imported(slug, path=ytd)
        except Exception as exc:  # noqa: BLE001
            print(f"WARN title_desc import mark: {exc}", flush=True)

    if lib_slug:
        assets = run / "assets"
        assets.mkdir(parents=True, exist_ok=True)
        (assets / "portrait_library_slug.txt").write_text(lib_slug + "\n", encoding="utf-8")

    if sync and "topic/CURRENT.md" in sources:
        lc = item.setdefault("lifecycle", {})
        if isinstance(lc, dict):
            pl = lc.setdefault("topic_payload", {})
            if isinstance(pl, dict):
                pl["k01_at"] = _now()
                if "deliver/storyboard_memo_v14.md" in imported:
                    pl["storyboard_uri"] = f"goods/week/{slug}/deliver/storyboard_memo_v14.md"
            lc["cur_no"] = max(int(lc.get("cur_no") or 1), 2)
            lc["cur_key"] = "narration"
        item["product_code"] = "匯報"
        item["topic_note"] = note[:480]
        item = upsert_item(slug, item)

    if sync and "audio/narration_v2_hormone.txt" in sources:
        apply_narration_write_snapshot(slug, note=note)

    if sync:
        item = sync_item_from_run(slug, run)

    a2_whole_imported = (
        "deliver/storyboard_memo_v14.md" in sources
        and "deliver/storyboard_compose.v1.json" in sources
        and not (pieces_info and pieces_info.get("ok"))
    )
    if a2_whole_imported:
        print(
            f"HINT A2 下一步：python3 ops/template/WEEK/flash_shot_pieces.py "
            f"--slug {slug} --export",
            flush=True,
        )

    if sync:
        if any(
            k in sources
            for k in (
                "topic/CURRENT.md",
                "deliver/week_yt_title_desc.txt",
                "audio/narration_v2_hormone.txt",
            )
        ):
            subprocess.run(
                [
                    sys.executable,
                    str(PKG / "flash_run_readme.py"),
                    "--slug",
                    slug,
                    "--from-catalog",
                    "--merge",
                ],
                cwd=OUT,
                check=False,
            )

        if "topic/CURRENT.md" in sources:
            subprocess.run(
                [
                    sys.executable,
                    str(PKG / "ai_stage_emit.py"),
                    "--stage",
                    "topic",
                    "--slug",
                    slug,
                    "--note",
                    note[:120],
                ],
                cwd=OUT,
                check=False,
            )
        if "audio/narration_v2_hormone.txt" in sources:
            subprocess.run(
                [
                    sys.executable,
                    str(PKG / "ai_stage_emit.py"),
                    "--stage",
                    "narration",
                    "--slug",
                    slug,
                    "--note",
                    "external_ai_import",
                ],
                cwd=OUT,
                check=False,
            )

        if saved_week_yt:
            from flash_week_title_desc import (  # noqa: WPS433
                mark_title_desc_imported,
                studio_copy_ready,
            )
            from flash_manifest import studio_title_from_run  # noqa: WPS433

            exp = studio_title_from_run(run)
            if studio_copy_ready(saved_week_yt, expected_title=exp):
                from goods_write_archive import write_text as _restore_yt  # noqa: WPS433

                wyd = run / "deliver" / "week_yt_title_desc.txt"
                _restore_yt(wyd, saved_week_yt, note="restore week_yt post-emit")
                ytd = run / "deliver" / "yt_title_desc.txt"
                ytd.write_text(saved_week_yt, encoding="utf-8")
                try:
                    mark_title_desc_imported(slug, path=ytd)
                except Exception as exc:  # noqa: BLE001
                    print(f"WARN title_desc restore mark: {exc}", flush=True)
            else:
                print(
                    "SKIP week_yt restore post-emit (placeholder｜topic hydrate wins)",
                    flush=True,
                )

        if (run / "topic" / "CURRENT.md").is_file():
            try:
                from flash_week_title_desc import ensure_title_desc_from_topic  # noqa: WPS433

                ensure_title_desc_from_topic(slug, reason="external_ai_import")
            except Exception as exc:  # noqa: BLE001
                print(f"WARN title_desc hydrate: {exc}", flush=True)
            else:
                try:
                    from flash_week_title_desc import mark_title_desc_imported  # noqa: WPS433

                    mark_title_desc_imported(slug)
                except Exception as exc:  # noqa: BLE001
                    print(f"WARN title_desc hydrate mark: {exc}", flush=True)

        subprocess.run(
            [sys.executable, str(PKG / "flash_lifecycle_print.py")],
            cwd=OUT,
            check=False,
        )
    return {
        "ok": True,
        "slug": slug,
        "imported": imported,
        "source_archived": source_archived,
        "library_slug": lib_slug or None,
        "shot_pieces": pieces_info,
        "a2_archived_out_source_shot_pieces": a2_archived_pieces,
        "hint_export": a2_whole_imported,
        "hint_assemble": bool(pieces_info and pieces_info.get("ok")),
        "sync_system": sync,
    }


def run_week_full_import(
    slug: str,
    md_path: Path,
    *,
    note: str = "",
    sync_system: bool | None = None,
    do_assemble: bool = True,
) -> dict[str, Any]:
    """WEEK_FULL 總包一鍵：unpack → run_import →（預設）assemble｜O25／`--week-full`。"""
    from flash_week_full_unpack import unpack_week_full  # noqa: WPS433
    from worker_standalone import goods_run_dir, resolve_sync_system  # noqa: WPS433

    sync = resolve_sync_system(sync_system)
    wf = md_path.expanduser().resolve()
    unpack_out = unpack_week_full(slug, wf, note=note)
    if not unpack_out.get("ok"):
        return {"ok": False, "slug": slug, "error": "unpack_failed", "unpack": unpack_out}
    item = get_item(slug) if sync else None
    staging = ensure_out_source(slug, item)
    sources = _collect_sources(staging_dir=staging, explicit=[])
    try:
        imp = run_import(
            slug,
            sources,
            note=note,
            staging_dir=staging,
            sync_system=sync,
        )
    except ValueError as exc:
        return {"ok": False, "slug": slug, "error": str(exc), "unpack": unpack_out}
    assemble_out: dict[str, Any] | None = None
    ok = bool(imp.get("ok"))
    if do_assemble and imp.get("hint_assemble"):
        from flash_shot_pieces import assemble_pieces  # noqa: WPS433

        try:
            assemble_out = assemble_pieces(slug)
        except SystemExit as exc:
            assemble_out = {"ok": False, "error": str(exc) or "assemble_failed"}
            ok = False
        else:
            imp["hint_assemble"] = False
            if sync:
                item = get_item(slug)
                run = goods_run_dir(slug, item)
                sync_item_from_run(slug, run)
                if item:
                    lc = item.setdefault("lifecycle", {})
                    if isinstance(lc, dict):
                        pl = lc.setdefault("topic_payload", {})
                        if isinstance(pl, dict):
                            pl["storyboard_uri"] = (
                                f"goods/week/{slug}/deliver/storyboard_memo_v14.md"
                            )
                    upsert_item(slug, item)
                subprocess.run(
                    [sys.executable, str(PKG / "flash_lifecycle_print.py")],
                    cwd=OUT,
                    check=False,
                )
    return {
        "ok": ok,
        "slug": slug,
        "unpack": unpack_out,
        "import": imp,
        "assemble": assemble_out,
        "sync_system": sync,
        "pipeline": "week_full",
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="外 AI 產物匯入（覆寫前 archive）")
    ap.add_argument("--slug", required=True)
    ap.add_argument(
        "--dir",
        default="",
        metavar="PATH",
        help=f"匯入等候資料夾（例 goods/week/<slug>/{OUT_SOURCE_SUBDIR}/）；省略＝該集 out_source",
    )
    ap.add_argument(
        "--week-full",
        default="",
        metavar="PATH",
        help="路徑 B：WEEK_FULL_*.md 總包（先 unpack 再同 run_import）",
    )
    ap.add_argument("--file", action="append", default=[], help="單檔（可重複）")
    ap.add_argument("--note", default="O25 外 AI 匯入")
    ap.add_argument(
        "--confirm-overwrite",
        action="store_true",
        help="必須：確認已知會覆寫並先 archive",
    )
    ap.add_argument(
        "--sync-catalog",
        action="store_true",
        help="匯入後寫 WEEK_CATALOG、emit、lifecycle（預設只改 goods）",
    )
    args = ap.parse_args()
    if not args.confirm_overwrite:
        print("ERROR: 須 --confirm-overwrite", file=sys.stderr)
        raise SystemExit(2)
    slug = args.slug.strip()
    if args.week_full.strip():
        from worker_standalone import sync_system_enabled  # noqa: WPS433

        sync = args.sync_catalog or sync_system_enabled()
        wf = Path(args.week_full.strip()).expanduser()
        out = run_week_full_import(
            slug,
            wf,
            note=args.note,
            sync_system=sync,
            do_assemble=True,
        )
        print(json_dumps(out))
        raise SystemExit(0 if out.get("ok") else 1)
    from worker_standalone import sync_system_enabled  # noqa: WPS433

    sync = args.sync_catalog or sync_system_enabled()
    item = get_item(slug) if sync else None
    staging: Path | None = None
    if args.week_full.strip():
        staging = ensure_out_source(slug, item)
    else:
        staging = resolve_staging_dir(slug, args.dir, item=item)
    explicit = [Path(p).expanduser() for p in args.file]
    sources = _collect_sources(staging_dir=staging, explicit=explicit)
    has_pieces = bool(
        staging
        and (staging / "shot_pieces").is_dir()
        and any((staging / "shot_pieces").glob("shot_*"))
    )
    week_full_only = bool(
        staging
        and not sources
        and not has_pieces
        and any(staging.glob("WEEK_FULL_*.md"))
    )
    if not args.week_full.strip() and not sources and not has_pieces:
        from flash_shot_pieces import out_rel  # noqa: WPS433

        rel_st = out_rel(staging) if staging else ""
        print(
            f"ERROR: {rel_st or '(no dir)'} 尚無可匯入分檔（含 shot_pieces）",
            file=sys.stderr,
        )
        if week_full_only:
            print(
                "HINT: 僅有 WEEK_FULL 總包 → "
                "flash_week_full_unpack.py --file <總包> --import "
                "或 flash_external_ai_import.py --week-full <總包.md>",
                file=sys.stderr,
            )
        else:
            print(
                f"HINT: python3 …/flash_external_ai_import.py --slug {slug} "
                f"--dir goods/week/{slug}/{OUT_SOURCE_SUBDIR} --confirm-overwrite",
                file=sys.stderr,
            )
        raise SystemExit(1)
    try:
        out = run_import(
            slug,
            sources,
            note=args.note,
            staging_dir=staging,
            sync_system=sync,
        )
        if staging is not None:
            out["cli"] = import_cli(slug, staging)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    print(json_dumps(out))


def json_dumps(obj: Any) -> str:
    import json

    return json.dumps(obj, ensure_ascii=False)


if __name__ == "__main__":
    main()