#!/usr/bin/env python3
"""week Maker（O25｜每格＝部件實態；K00＝完整產品樹可發佈）｜口令別名：week maker／影片列表。

正本 HTML：ops/template/WEEK/reports/LIFECYCLE.html（week OUT／MBP：9038 week/LIFECYCLE.html；deploy：9238）
側車 JSON：同目錄 LIFECYCLE.data.json（表體／kits 動態 fetch｜禁靜態嵌 3MB）
製片 workshop：獨立 WORKSHOP.html?slug= → LIFECYCLE?workshop=｜fragment＝reports/workshop/<slug>.html
舊 reports/FLASH_LIFECYCLE.html＝redirect stub｜產線區＝reports/PIPELINE_STATUS.html
O25 瀏覽：`--open`＝file:// 碟上正本 + o25-exec（8766）｜選配 `--http`／`--http --lan`＝8765；側車 JSON 禁 timer 輪詢（會打斷播放器）
數據：WEEK_CATALOG ＋ run 薄章 ＋ event_log（禁掃 goods/*）
工序【過】或 K01 `topic_candidates` 若經 report_emit → 自動重寫 HTML＋JSON（可 WORLDLENS_SKIP_O25_REFRESH=1 關）

用法：
  python3 ops/template/WEEK/flash_lifecycle_print.py
  python3 ops/template/WEEK/flash_lifecycle_print.py --open
  python3 ops/system/o25_local_exec.py   # 選配｜O25 本機執行 sidecar
  python3 ops/template/WEEK/flash_lifecycle_print.py --json
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None  # type: ignore[misc, assignment]

_TPE = ZoneInfo("Asia/Taipei") if ZoneInfo else None

_CATALOG_SLUG_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_[a-zA-Z0-9_-]+$")
_SLOT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_celeb-slot-[a-z0-9]+-[a-f0-9]+$", re.I)


def _sane_catalog_items(raw: dict[str, Any]) -> dict[str, Any]:
    """略過誤入庫的髒鍵（例：$() 吃進 event_log 多行）。"""
    out: dict[str, Any] = {}
    for k, v in raw.items():
        if not isinstance(v, dict):
            continue
        ks = str(k).strip()
        if "\n" in ks or "[event_log]" in ks or not _CATALOG_SLUG_RE.match(ks):
            continue
        out[ks] = v
    return out


PKG = Path(__file__).resolve().parent
OPS = PKG.parents[1]
OUT = PKG.parents[2]
for p in (PKG, OPS, OPS / "system"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from video_ui_labels import O25_PAGE_TITLE  # noqa: E402
from flash_manifest import effective_youtube, episode_run_dir, get_item, load_catalog  # noqa: E402
from flash_product_id import (  # noqa: E402
    chat_cmd,
    chat_open_product,
    cli_g01_pull_all,
    cli_g01_push_all,
    cli_g02_push,
    cli_g02_status,
    cli_k01_for_slug,
    cli_manual_ai_bundle,
    cli_open_product,
    local_cli_topic,
    local_cli_topic_multi,
    cli_k03,
    cli_k04_pass,
    cli_k05_public,
    cli_l36_split,
    cli_l37_assemble,
    cli_l38_plates,
    cli_plate_render,
    cli_p05_storyboard,
    cli_resources_sync_goods,
    cli_k06_custom,
    cli_k07_publish_pass,
    cli_m00_produce,
    cli_m01_audio,
    cli_m02_publish,
    cli_m02_publish_force,
    cli_m02_publish_config_targets,
    cli_studio_reupload_prepare,
    m02_default_channel_key,
    publish_channel_key,
    publish_channel_preview,
    cli_m10_video,
    cli_week_capcut,
    cli_week_keywords_render,
    cli_week_video_remake,
    cli_week_shot_audio,
    cli_story_panorama,
    cli_p04_panorama_ai,
    cli_portrait_intake,
    cli_produce_pass,
    cli_w01,
    run_rel,
    write_note,
)
from product_run_paths import run_dir  # noqa: E402

_CRON_PKG = PKG / "cron"
if str(_CRON_PKG) not in sys.path:
    sys.path.insert(0, str(_CRON_PKG))
from flash_auto_topic_agent import k01_prompt_promt_body, k01_prompt_shell  # noqa: E402

def _out_rel(path: Path) -> str:
    """邏輯 OUT 相對（goods symlink 實樹 → goods/week/…）。"""
    from flash_shot_pieces import out_rel  # noqa: WPS433

    return out_rel(path)



def _strip_title_markdown(raw: str) -> str:
    """去庫／手貼殘留 **、`…`（O25 表頭／彈層用）。"""
    t = (raw or "").strip()
    if not t:
        return ""
    m = re.search(r"`([^`]+)`", t)
    if m:
        t = m.group(1).strip()
    t = re.sub(r"\*+", "", t).strip()
    t = re.sub(r"\s+", " ", t)
    return t


def _scaffold_studio_title(run: Path) -> str:
    """K00 完整樹：deliver／topic 標題正本（若有｜goods＞DB）。"""
    try:
        from flash_manifest import studio_title_from_run  # noqa: WPS433

        return _strip_title_markdown(studio_title_from_run(run) or "")
    except Exception:  # noqa: BLE001
        return ""


def _lifecycle_row_title(
    item: dict[str, Any],
    slug: str,
    *,
    vid: str = "",
    run: Path | None = None,
) -> tuple[str, str]:
    """表頭標題｜產品ID 不變；未上載＝goods 部件優先（DB 只鏡像）。"""
    tip = (
        f"產品ID＝{slug}（不變）｜"
        "K00＝全套部件正本｜可手改任一 run 檔後發佈，不必先跑選題／寫稿口令"
    )
    yt = effective_youtube(item)
    yt_title = str(yt.get("title") or "").strip()
    if vid and yt_title:
        return yt_title, tip + "｜已上載以 Studio 為準"
    lc = item.get("lifecycle") if isinstance(item.get("lifecycle"), dict) else {}
    pl = lc.get("topic_payload") if isinstance(lc.get("topic_payload"), dict) else {}
    studio = str(pl.get("studio_title") or "").strip()
    cat = str(item.get("title") or "").strip()
    scaffold = _scaffold_studio_title(run) if run and run.is_dir() else ""
    # 硬｜goods＞DB：run 大標優先於庫 title／payload
    if scaffold:
        disp = scaffold
    elif studio:
        disp = studio
    elif cat and cat != slug:
        disp = cat
    else:
        disp = slug
    return _strip_title_markdown(disp), tip


from flash_reports_layout import (  # noqa: E402
    LEGACY_LIFECYCLE,
    LIFECYCLE_DATA as FLASH_LIFECYCLE_DATA,
    LIFECYCLE_DATA_SIBLING,
    LIFECYCLE_DATA_REL as FLASH_LIFECYCLE_DATA_REL,
    LIFECYCLE_HTML as FLASH_LIFECYCLE,
    LIFECYCLE_HTTP,
    LIFECYCLE_REL as FLASH_LIFECYCLE_REL,
    WORKSHOP_DIR,
    WORKSHOP_DIR_SIBLING,
    WORKSHOP_HTML,
    WORKSHOP_HTML_SIBLING,
    WORKSHOP_REL,
)

EVENTS = OUT / "runs" / "event_log" / "events.jsonl"
_DAY_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})")
_TOPIC_RANK_RE = re.compile(r"#\s*(\d+)")
MAX_WIP = 0  # 0＝O25 在製列不截斷（全 ACTIVE_STAGES）
MAX_RECENT_UPLOADED = 24
MAX_RECENT_OFFLINE = 12
RECENT_SLUG_WINDOW_DAYS = 14
MAX_RECENT_UPLOADED_HARD = 120
OFFLINE_SLUG_WINDOW_DAYS = 14
MAX_RECENT_OFFLINE_HARD = 64
MAX_DISCARDED_WIP = 24
EVENT_TAIL_BYTES = 2_000_000
# O25 動作鈕：凡列進表的軌道皆掛 kit（覆寫＝工人自動 archive；禁 UI「重做」）
ACTION_KIT_TRACKS = frozenset({"wip", "recent", "offline"})
# 向後相容（舊名）
REVIEW_KIT_TRACKS = ACTION_KIT_TRACKS

STEPS: list[tuple[str, str, str]] = [
    ("topic", "①選題", "K01"),
    ("narration", "②寫稿", "K03"),
    ("produce", "③製片", "P05"),
    ("publish", "④發佈", "M02"),
    ("thumb", "⑤封面", "M03"),
    ("ops", "⑥營運", "—"),
]

# 寫作 1–2｜製片 3｜發佈 4–5｜⑥封面＝旁路（不卡態）｜營運｜死亡
STEP_NO: dict[str, int] = {key: i + 1 for i, (key, *_r) in enumerate(STEPS)}
STEP_KEYS = [k for k, *_ in STEPS]
# 格內最短提示（≤3 字；全表常駐，勿只靠 hover）
STEP_HINT: dict[str, str] = {
    "topic": "選題",
    "narration": "寫稿",
    "produce": "製片",
    "publish": "發佈",
    "thumb": "封面",
    "ops": "營運",
}
LIFECYCLE_CUR_SKIP = frozenset({"thumb", "ops"})
# 門檻自檢展示用（禁在 O25 彈層露 ①② 圓圈）
_GATE_HUMAN: dict[str, str] = {
    "①": "帝國席（CEO／創辦人面孔）",
    "②": "鎖喉帝國（路人離不開其產品）",
    "③": "華語熟臉（免科普即懂誰＋哪家）",
    "④": "肖像已入庫",
    "⑥": "創辦人狠（或降權管家型 CEO）",
}
# 工序欄排序：小＝卡關／未到，大＝已過／在線
_STEP_SORT_RANK: dict[str, int] = {
    "block": 0,
    "lock": 1,
    "skip": 2,
    "todo": 3,
    "pass": 4,
    "priv": 4,
    "live": 5,
    "off": 6,
}


def _next_lifecycle_index(i: int) -> int | None:
    for j in range(i + 1, len(STEPS)):
        if STEPS[j][0] == "thumb":
            continue
        return j
    return None


def _step_ab_table() -> dict[str, tuple[str, str]]:
    """第 n 道：失敗＝仍在第 n 道（A）；成功＝進入下一道工序格（跳過⑨封面）。"""
    out: dict[str, tuple[str, str]] = {}
    for i, (key, label, _pick) in enumerate(STEPS):
        ni = _next_lifecycle_index(i)
        if ni is None:
            out[key] = (label, label)
        else:
            out[key] = (label, STEPS[ni][1])
    return out


STEP_AB = _step_ab_table()

NEXT_CMD = {
    "topic": "—",
    "narration": "—",
    "produce": "影片製片",
    "publish": "影片發佈",
    "thumb": "影片上封面",
}


@dataclass
class StepCell:
    key: str
    label: str
    pick: str
    state: str  # lock|todo|pass|block|skip|live|off|priv
    detail: str = ""


def _lit_step_index(cells: list[StepCell]) -> int:
    """目前關卡＝要點亮的格（每列僅一格；⑪僅 off 下架）。"""
    for i, c in enumerate(cells):
        if c.state == "block":
            return i
    for i, c in enumerate(cells):
        if c.state == "todo":
            return i
    for i, c in enumerate(cells):
        if c.key == "ops" and c.state in ("live", "priv", "pass"):
            return i
    for i in range(len(cells) - 1, -1, -1):
        c = cells[i]
        if c.state in ("pass", "live", "priv", "skip"):
            return i
    return 0


def _lifecycle_badge(cells: list[StepCell]) -> str:
    i = _lit_step_index(cells)
    c = cells[i]
    n = STEP_NO.get(c.key, i + 1)
    if c.key == "ops" and c.detail:
        return f"{n}{c.detail}"
    if c.state == "todo":
        short = (c.detail or "待")[:6]
        return f"{n}{short}"
    if c.state == "block":
        return f"{n}阻"
    if c.state == "lock":
        return f"{n}鎖"
    return f"{n}✓"


def _humanize_gate_lines(raw: str) -> list[str]:
    if not (raw or "").strip():
        return []
    out: list[str] = []
    for part in re.split(r"[|｜]", raw):
        p = part.strip()
        if not p or p.startswith("門檻"):
            continue
        for sym, label in _GATE_HUMAN.items():
            if p.startswith(sym):
                rest = p[len(sym) :].lstrip("：: ").strip()
                out.append(f"{label}：{rest}")
                break
        else:
            out.append(p)
    return out


def _portrait_lib_line(run: Path, item: dict[str, Any]) -> str:
    lib = ""
    p = run / "assets" / "portrait_library_slug.txt"
    if p.is_file():
        try:
            lines = [ln.strip() for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
            lib = lines[0] if lines else ""
        except OSError:
            lib = ""
    if not lib:
        port = item.get("portrait") if isinstance(item.get("portrait"), dict) else {}
        lib = str(port.get("library_slug") or "").strip()
    if not lib:
        return "肖像：未掛庫"
    lib_jpg = OUT / "ops" / "assets" / "portraits" / lib / "portrait.jpg"
    if lib_jpg.is_file():
        st = "肖像庫有檔"
    elif _run_portrait_ready(run):
        st = "本集 run 有檔"
    elif (run / "assets" / "portrait.jpg").is_file():
        st = "本集占位（K05 覆寫）"
    else:
        st = "⚠ 庫／run 尚無 jpg"
    return f"肖像：`{lib}`（{st}）"


def _topic_knife_body(
    pl: dict[str, Any],
    *,
    slug: str,
    item: dict[str, Any],
    run: Path,
    topic_rank: int | None,
    topic_recommend: bool,
) -> str:
    """O25「刀」彈層：庫 topic 欄位 ＋ run README。"""
    studio = str(pl.get("studio_title") or "").strip()
    disp = str(effective_youtube(item).get("title") or item.get("title") or slug).strip()
    meta: list[str] = ["【抬頭｜判定用】"]
    meta.append(f"大標：{studio or disp}")
    if studio and disp and studio not in disp and disp != studio:
        meta.append(f"展示標題：{disp}")
    meta.append(f"產品ID：`{slug}`")
    rank_bits: list[str] = []
    if topic_recommend:
        rank_bits.append("本輪建議 #1")
    elif topic_rank is not None:
        rank_bits.append(f"候選 #{topic_rank}")
    note = str(item.get("topic_note") or "").strip()
    if note:
        rank_bits.append(note)
    if rank_bits:
        meta.append("序／備註：" + "｜".join(rank_bits))
    k01 = str(pl.get("k01_at") or "").strip()
    if k01:
        meta.append(f"K01 入庫：{k01}")
    meta.append(_portrait_lib_line(run, item))

    blocks: list[str] = ["\n".join(meta)]
    # 硬｜goods＞DB：有 CURRENT 先列正本；庫刀／要点僅鏡像備註（防舊選題蓋過新文稿）
    topic_path = run / "topic" / "CURRENT.md"
    has_current = False
    if topic_path.is_file():
        try:
            tbody = topic_path.read_text(encoding="utf-8", errors="replace").strip()
            if tbody:
                has_current = True
                if len(tbody) > 14_000:
                    tbody = tbody[:14_000] + "\n…（截斷）"
                blocks.append(f"【選題正本 topic/CURRENT.md】\n{tbody}")
        except OSError:
            pass

    summary = str(pl.get("knife_summary") or "").strip()
    brief = str(pl.get("topic_brief") or "").strip()
    if not has_current:
        if summary:
            blocks.append(f"【刀（摘要）】\n{summary}")
        if brief:
            blocks.append(f"【選題要点】\n{brief}")
    hooks = pl.get("hooks") if isinstance(pl.get("hooks"), list) else []
    hook_lines = [str(h).strip() for h in hooks if str(h or "").strip()]
    if hook_lines:
        blocks.append("【鉤子】\n" + "\n".join(f"· {h}" for h in hook_lines))
    vs = str(pl.get("vs_public") or "").strip()
    if vs:
        blocks.append(f"【vs 已上片】\n{vs}")
    risks = str(pl.get("risks") or "").strip()
    if risks:
        blocks.append(f"【風險】\n{risks}")
    gate_raw = str(pl.get("gate_check") or "").strip()
    gate_lines = _humanize_gate_lines(gate_raw)
    if gate_lines:
        blocks.append("【門檻自檢】\n" + "\n".join(f"· {ln}" for ln in gate_lines))
    if gate_raw:
        blocks.append(f"【門檻原文】\n{gate_raw}")

    readme = run / "README.md"
    if readme.is_file() and not has_current:
        try:
            body = readme.read_text(encoding="utf-8").strip()
            if body:
                blocks.append(f"【集 README】\n{body}")
        except OSError:
            pass

    if len(blocks) <= 1:
        blocks.append("（尚無選題刀；見 topic/CURRENT.md 或選題寫入）")
    return "\n\n".join(blocks)


def _build_topic_kit(
    slug: str,
    item: dict[str, Any],
    *,
    topic_rank: int | None,
    topic_recommend: bool,
    run: Path | None = None,
) -> dict[str, Any]:
    lc = item.get("lifecycle") if isinstance(item.get("lifecycle"), dict) else {}
    pl = lc.get("topic_payload") if isinstance(lc.get("topic_payload"), dict) else {}
    run_p = run if run is not None else run_dir(slug)
    knife = _topic_knife_body(
        pl if isinstance(pl, dict) else {},
        slug=slug,
        item=item,
        run=run_p,
        topic_rank=topic_rank,
        topic_recommend=topic_recommend,
    )
    disp_title, _ = _lifecycle_row_title(item, slug, run=run_p)
    studio = _strip_title_markdown(str(pl.get("studio_title") or "")) or disp_title
    rank_bits: list[str] = []
    if topic_recommend:
        rank_bits.append("建議 #1")
    elif topic_rank:
        rank_bits.append(f"候選 #{topic_rank}")
    note = str(item.get("topic_note") or "").strip()
    if note:
        rank_bits.append(note)
    rank_lbl = "｜".join(rank_bits)
    run_rel = _out_rel(run_p)
    k01_shell = k01_prompt_shell(run_slug=slug, run_rel=run_rel)
    return {
        "slug": slug,
        "title": disp_title,
        "display_title": disp_title,
        "studio_title": studio,
        "knife": knife,
        "knife_html": _topic_knife_html(knife),
        "topic_current_rel": f"goods/week/{slug}/topic/CURRENT.md",
        "k01_shell": k01_shell,
        "rank_label": rank_lbl,
        "chat_k01": chat_cmd("影片選題", slug),
        "cli_k01": cli_k01_for_slug(slug),
        "cli_manual_ai_k01": cli_manual_ai_bundle(slug, step="K01"),
        "cli_manual_ai_k03": cli_manual_ai_bundle(slug, step="K03"),
    }


def _topic_preview(run: Path, *, limit: int = 8_000) -> tuple[str, str]:
    """選題正本 topic/CURRENT.md → (相對 OUT、正文預覽)。"""
    path = run / "topic" / "CURRENT.md"
    if not path.is_file():
        return "", "（尚無 topic/CURRENT.md）"
    try:
        text = path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        rel = _out_rel(path)
        return rel, "（讀檔失敗）"
    rel = _out_rel(path)
    if not text:
        return rel, "（選題檔空白）"
    if len(text) > limit:
        text = text[:limit] + "\n…（截斷）"
    return rel, text


def _narration_preview(run: Path, *, limit: int = 12_000) -> tuple[str, str]:
    """(路徑相對 OUT、正文預覽)。"""
    audio = run / "audio"
    if not audio.is_dir():
        return "", "（尚無 audio/）"
    names = ("narration_v2_hormone.txt", "narration_chunks.txt")
    path = None
    for name in names:
        p = audio / name
        if p.is_file():
            path = p
            break
    if path is None:
        cands = sorted(audio.glob("narration_*.txt"))
        path = cands[0] if cands else None
    if path is None:
        return "", "（尚無 narration_*.txt）"
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return _out_rel(path), "（讀檔失敗）"
    rel = _out_rel(path)
    if len(text) > limit:
        text = text[:limit] + "\n…（截斷）"
    return rel, text


def _memo_script_preview(run: Path, *, limit: int = 16_000) -> tuple[str, str]:
    """分鏡 memo 劇本（deliver/storyboard_memo_v14.md）。"""
    memo = run / "deliver" / "storyboard_memo_v14.md"
    if not memo.is_file():
        return "", "（尚無 storyboard_memo_v14.md）"
    rel = _out_rel(memo)
    text = memo.read_text(encoding="utf-8", errors="replace")
    if len(text) > limit:
        text = text[:limit] + "\n…（截斷）"
    return rel, text


def _build_narration_kit(
    slug: str,
    item: dict[str, Any],
    run: Path,
    *,
    has_narration: bool,
) -> dict[str, Any]:
    disp_title, _ = _lifecycle_row_title(item, slug, run=run)
    narr_path, narr_body = _narration_preview(run)
    memo_path, memo_body = _memo_script_preview(run)
    memo_p = run / "deliver" / "storyboard_memo_v14.md"
    has_memo = memo_p.is_file() and memo_p.stat().st_size >= 80
    rel = run_rel(slug)
    return {
        "slug": slug,
        "title": disp_title,
        "display_title": disp_title,
        "run_rel": rel,
        "has_narration": has_narration,
        "narration_path": narr_path,
        "narration_body": narr_body,
        "has_memo_script": has_memo,
        "memo_script_path": memo_path,
        "memo_script_body": memo_body,
        "chat_write": chat_cmd("影片寫文稿", slug),
        "chat_memo_script": chat_cmd("影片造劇本", slug),
        "cli_manual_ai_p05": cli_manual_ai_bundle(slug, step="P05"),
        "cli_storyboard_write": cli_p05_storyboard(slug, export=False),
        "cli_shot_pieces_export": cli_l36_split(slug),
        "cli_shot_pieces_assemble": cli_l37_assemble(slug),
        "cli_plates": cli_l38_plates(slug),
        "cli_plates_render": cli_plate_render(slug),
        "cli_storyboard_bundle": (
            f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_storyboard_cmd.py '
            f"--slug {slug} --bundle --write"
        ),
        "cli_write": cli_k03(slug),
        "cli_write_w01": cli_w01(slug=slug, write_only=True),
        "cli_write_w01_queue": cli_w01(slug=slug, write_only=False),
        "cli_write_note": write_note(slug),
        "chat_k04": chat_cmd("影片文稿過", slug),
        "cli_k04": cli_k04_pass(slug),
    }


def _portrait_library_slug(run: Path, item: dict[str, Any]) -> str:
    ptxt = run / "assets" / "portrait_library_slug.txt"
    if ptxt.is_file():
        try:
            line = ptxt.read_text(encoding="utf-8", errors="replace").strip().splitlines()
            if line and line[0].strip():
                return line[0].strip()
        except OSError:
            pass
    port = item.get("portrait") if isinstance(item.get("portrait"), dict) else {}
    return str(port.get("library_slug") or "").strip()


def _build_produce_kit(
    slug: str,
    item: dict[str, Any],
    run: Path,
    *,
    has_tts: bool,
    in_queue: bool,
    in_publish: bool,
) -> dict[str, Any]:
    disp_title, _ = _lifecycle_row_title(item, slug, run=run)
    lib = _portrait_library_slug(run, item)
    run_portrait = run / "assets" / "portrait.jpg"
    has_run_portrait = _run_portrait_ready(run)
    lib_portrait = (
        OUT / "ops" / "assets" / "portraits" / lib / "portrait.jpg" if lib else None
    )
    has_lib_portrait = bool(lib_portrait and lib_portrait.is_file())
    has_portrait = has_run_portrait or has_lib_portrait
    has_public = (run / "assets" / "portrait_library_slug.txt").is_file()
    rel = run_rel(slug)
    intake_lib = lib or "<lib>"
    tts_p = _find_tts_mp3(run)
    tts_rel = (
        _out_rel(tts_p) if tts_p else ""
    )
    mp4_p = _find_deliver_mp4(run)
    has_mp4 = mp4_p is not None
    mp4_rel = (
        _out_rel(mp4_p)
        if has_mp4 and mp4_p and OUT in mp4_p.parents
        else ""
    )
    try:
        from week_compose_keywords_render import keywords_full_out_path  # noqa: WPS433

        kf_p = keywords_full_out_path(run)
    except Exception:  # noqa: BLE001
        kf_p = run / "deliver" / "phase1_keywords_shots" / "keywords_full_shots.mp4"
    has_keywords_full = kf_p.is_file() and kf_p.stat().st_size > 500
    keywords_full_rel = (
        _out_rel(kf_p)
        if has_keywords_full and OUT in kf_p.parents
        else ""
    )

    def _href(canon: str) -> str:
        if not canon:
            return ""
        p = canon.replace("\\", "/").lstrip("/")
        if p.startswith(("goods/", "ops/assets/")):
            return "/" + p
        return f"../{p}"

    yt = effective_youtube(item)
    vid = str(yt.get("video_id") or "").strip()
    watch_uri = str(yt.get("watch_uri") or "").strip()
    if not watch_uri and vid:
        watch_uri = f"https://www.youtube.com/watch?v={vid}"
    local_href = _href(mp4_rel)
    lc0 = item.get("lifecycle") if isinstance(item.get("lifecycle"), dict) else {}
    pl0 = lc0.get("topic_payload") if isinstance(lc0.get("topic_payload"), dict) else {}
    exp_studio_title = str(
        pl0.get("studio_title") or yt.get("title") or disp_title or ""
    ).strip()
    yt_studio_title, yt_desc, has_yt_desc = _read_yt_studio_meta(
        run, expected_title=exp_studio_title
    )
    title_desc_stale = bool(pl0.get("title_desc_stale")) or (
        (run / "deliver" / "title_desc_STALE.txt").is_file() and not has_yt_desc
    )
    can_view_video = has_mp4 or has_keywords_full or bool(watch_uri)
    video_view_href = local_href or watch_uri
    video_view_online = not has_mp4 and bool(watch_uri)
    video_view_label = mp4_rel or watch_uri
    thumb_p = run / "deliver" / "thumb.jpg"
    cover_prev_p = run / "deliver" / "cover_preview_topic.png"
    has_thumb_file = thumb_p.is_file()
    has_cover_preview = cover_prev_p.is_file()
    thumb_rel = (
        _out_rel(thumb_p)
        if has_thumb_file and OUT in thumb_p.parents
        else ""
    )
    cover_prev_rel = (
        _out_rel(cover_prev_p)
        if has_cover_preview and OUT in cover_prev_p.parents
        else ""
    )
    yt_thumb_href = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg" if vid else ""
    thumb_status = str(yt.get("thumb_status") or "").strip()
    port_rel = ""
    portrait_source = "none"
    if has_run_portrait:
        port_rel = _out_rel(run_portrait)
        portrait_source = "run"
    elif has_lib_portrait and lib_portrait is not None:
        port_rel = _out_rel(lib_portrait)
        portrait_source = "library"

    refs_dir = run / "assets" / "storyboard_refs"
    sb_ref_items: list[dict[str, str]] = []
    idx_p = refs_dir / "INDEX.json"
    if idx_p.is_file():
        try:
            raw = json.loads(idx_p.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                for row in raw:
                    if isinstance(row, dict) and row.get("rid"):
                        sb_ref_items.append(
                            {
                                "rid": str(row.get("rid") or ""),
                                "local_ref": str(row.get("local_ref") or ""),
                                "lib_id": str(row.get("lib_id") or ""),
                            }
                        )
        except (OSError, json.JSONDecodeError):
            pass
    if not sb_ref_items and refs_dir.is_dir():
        for p in sorted(refs_dir.iterdir()):
            if p.is_file() and p.suffix.lower() in {
                ".jpg",
                ".jpeg",
                ".png",
                ".svg",
                ".webp",
            }:
                rel_ref = f"assets/storyboard_refs/{p.name}"
                sb_ref_items.append(
                    {
                        "rid": p.stem,
                        "local_ref": rel_ref,
                        "lib_id": "",
                    }
                )
    for row in sb_ref_items:
        loc = str(row.get("local_ref") or "").strip()
        if loc:
            canon = f"{rel}/{loc}".replace("\\", "/")
            row["canon_rel"] = canon
            row["href"] = _href(canon)
    frames_dir = run / "deliver" / "storyboard_frames"
    sb_frame_items: list[dict[str, str]] = []
    # 正路：deliver/shot_pieces/shot_NN/plate.png（優先於舊 storyboard_frames）
    try:
        from flash_shot_pieces import piece_plate_path  # noqa: WPS433
    except Exception:  # noqa: BLE001
        piece_plate_path = None  # type: ignore[assignment]
    piece_frame_by_sid: dict[int, dict[str, str]] = {}
    pieces_root = run / "deliver" / "shot_pieces"
    if piece_plate_path is not None and pieces_root.is_dir():
        for d in sorted(pieces_root.glob("shot_*")):
            m = re.match(r"^shot_(\d+)$", d.name)
            if not m:
                continue
            sid_i = int(m.group(1))
            p = piece_plate_path(run, sid_i)
            if p is None or not p.is_file() or OUT not in p.parents:
                continue
            nn = f"{sid_i:02d}"
            canon = _out_rel(p)
            piece_frame_by_sid[sid_i] = {
                "id": str(sid_i),
                "name": f"shot_{nn}{p.suffix.lower()}",
                "canon_rel": canon,
                "href": _href(canon),
                "label": f"鏡 {nn}",
            }
    if frames_dir.is_dir():
        for p in sorted(frames_dir.iterdir()):
            if not p.is_file():
                continue
            if p.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
                continue
            if p.name.startswith("."):
                continue
            sid = ""
            m = re.match(r"^shot_(\d+)", p.stem, re.I)
            if m:
                sid = m.group(1)
            if sid.isdigit() and int(sid) in piece_frame_by_sid:
                continue
            canon = f"{rel}/deliver/storyboard_frames/{p.name}".replace("\\", "/")
            sb_frame_items.append(
                {
                    "id": sid or p.stem,
                    "name": p.name,
                    "canon_rel": canon,
                    "href": _href(canon),
                    "label": f"鏡 {int(sid):02d}" if sid.isdigit() else p.stem,
                }
            )
    sb_frame_items = list(piece_frame_by_sid.values()) + sb_frame_items
    sb_frame_items.sort(
        key=lambda x: int(x["id"]) if str(x.get("id") or "").isdigit() else 999
    )
    compose_p = run / "deliver" / "storyboard_compose.v1.json"
    compose_rel = ""
    if compose_p.is_file() and OUT in compose_p.parents:
        compose_rel = _out_rel(compose_p)

    has_story_panorama = False
    has_fancy_panorama = False
    has_fancy_panorama_pending = False
    story_panorama_logic_weight = "simple"
    sp_json_rel = ""
    sp_svg_rel = ""
    sp_svg_html_rel = ""
    sp_fancy_rel = ""
    sp_prompt_rel = ""
    sp_draw_prompt_rel = ""
    sp_google_jpg_rel = ""
    outsource_media_dir_rel = f"goods/week/{slug}/deliver/outsource_media"
    outsource_media_files: list[dict[str, str]] = []
    outsource_media_prompt_files: list[dict[str, str]] = []
    outsource_media_primary_prompt_rel = ""
    try:
        from story_panorama import (  # noqa: WPS433
            draw_prompt_path,
            fancy_png_path,
            fancy_prompt_path,
            has_fancy_panorama as _has_fancy_pano,
            has_fancy_png as _has_fancy_png,
            has_local_panorama,
            json_path as sp_json_path,
            load_doc as sp_load_doc,
            svg_html_path,
            svg_path as sp_svg_path,
        )

        has_story_panorama = has_local_panorama(run)
        has_fancy_panorama = _has_fancy_pano(run)
        has_fancy_panorama_pending = _has_fancy_png(run) and not has_fancy_panorama
        sp_doc = sp_load_doc(run) if has_story_panorama else None
        if sp_doc:
            story_panorama_logic_weight = str(sp_doc.get("logic_weight") or "simple")
        sp_j = sp_json_path(run)
        sp_s = sp_svg_path(run)
        sp_sh = svg_html_path(run)
        if has_story_panorama and sp_j.is_file():
            sp_json_rel = _out_rel(sp_j)
        if sp_s.is_file():
            sp_svg_rel = _out_rel(sp_s)
        sp_svg_html_rel = _out_rel(sp_sh) if sp_sh.is_file() else ""
        fp = fancy_png_path(run)
        if has_fancy_panorama and fp.is_file():
            sp_fancy_rel = _out_rel(fp)
        pp = fancy_prompt_path(run)
        if pp.is_file():
            sp_prompt_rel = _out_rel(pp)
        dp = draw_prompt_path(run)
        sp_draw_prompt_rel = _out_rel(dp) if dp.is_file() else ""
        from story_panorama import (  # noqa: WPS433
            list_outsource_panorama_media,
            list_outsource_prompt_files,
            outsource_media_dir,
            resolve_google_panorama_image,
            resolve_google_prompt_file,
        )

        om = outsource_media_dir(run)
        if om.is_dir():
            outsource_media_dir_rel = _out_rel(om)
        for pp in list_outsource_prompt_files(run):
            rel = _out_rel(pp)
            outsource_media_prompt_files.append(
                {"rel": rel, "href": _href(rel), "name": pp.name},
            )
        prim_p = resolve_google_prompt_file(run)
        if prim_p:
            outsource_media_primary_prompt_rel = _out_rel(prim_p)
        for mp in list_outsource_panorama_media(run):
            rel = _out_rel(mp)
            outsource_media_files.append(
                {"rel": rel, "href": _href(rel), "name": mp.name},
            )
        gj = resolve_google_panorama_image(run)
        if gj:
            sp_google_jpg_rel = _out_rel(gj)
    except Exception:  # noqa: BLE001
        has_fancy_panorama_pending = False
        pass

    memo_path, memo_body = _memo_script_preview(run)
    memo_p = run / "deliver" / "storyboard_memo_v14.md"
    has_memo_script = memo_p.is_file() and memo_p.stat().st_size >= 80
    topic_preview_path, topic_preview_body = _topic_preview(run, limit=6000)
    narr_preview_path, narr_preview_body = _narration_preview(run, limit=8000)
    narr_hormone_rel = ""
    try:
        from make_yt_video import find_narration  # noqa: WPS433

        narr_hp = find_narration(run) if run.is_dir() else None
        if narr_hp and OUT in narr_hp.parents:
            narr_hormone_rel = _out_rel(narr_hp)
    except Exception:  # noqa: BLE001
        narr_hormone_rel = f"{rel}/audio/narration_v2_hormone.txt"

    out: dict[str, Any] = {
        "slug": slug,
        "title": disp_title,
        "display_title": disp_title,
        "run_rel": rel,
        "library_slug": lib,
        "has_portrait": has_portrait,
        "has_run_portrait": has_run_portrait,
        "has_lib_portrait": has_lib_portrait,
        "portrait_source": portrait_source,
        "has_public": has_public,
        "has_tts": has_tts,
        "has_mp4": has_mp4,
        "has_intake_pass": _marker(run, ".intake_pass"),
        "in_queue": in_queue,
        "in_publish": in_publish,
        "portrait_relpath": port_rel,
        "portrait_href": _href(port_rel),
        "tts_relpath": tts_rel,
        "tts_href": _href(tts_rel),
        "mp4_relpath": mp4_rel,
        "mp4_href": local_href,
        "has_keywords_full": has_keywords_full,
        "keywords_full_relpath": keywords_full_rel,
        "keywords_full_href": _href(keywords_full_rel),
        "can_view_video": can_view_video,
        "video_view_href": video_view_href,
        "video_view_online": video_view_online,
        "video_view_label": video_view_label,
        "video_shots": _collect_video_shots(run, href_fn=_href),
        "audio_shots": _collect_audio_shots(run, href_fn=_href),
        "has_storyboard_compose": compose_p.is_file(),
        "has_story_panorama": has_story_panorama,
        "has_fancy_panorama": has_fancy_panorama,
        "has_fancy_panorama_pending": has_fancy_panorama_pending,
        "story_panorama_logic_weight": story_panorama_logic_weight,
        "story_panorama_json_relpath": sp_json_rel,
        "story_panorama_svg_relpath": sp_svg_rel,
        "story_panorama_svg_href": _href(sp_svg_rel),
        "story_panorama_svg_html_relpath": sp_svg_html_rel,
        "story_panorama_svg_view_href": _href(sp_svg_html_rel or sp_svg_rel),
        "story_panorama_draw_prompt_relpath": sp_draw_prompt_rel,
        "story_panorama_fancy_relpath": sp_fancy_rel,
        "story_panorama_fancy_href": _href(sp_fancy_rel),
        "story_panorama_google_jpg_relpath": sp_google_jpg_rel,
        "story_panorama_google_jpg_href": _href(sp_google_jpg_rel),
        "outsource_media_dir_rel": outsource_media_dir_rel,
        "outsource_media_files": outsource_media_files,
        "outsource_media_prompt_files": outsource_media_prompt_files,
        "outsource_media_primary_prompt_rel": outsource_media_primary_prompt_rel,
        "story_panorama_google_prompt_doc": "ops/template/WEEK/prompts/故事全景Google講稿問法.md",
        "story_panorama_prompt_relpath": sp_prompt_rel,
        "cli_p04_panorama_ai": cli_p04_panorama_ai(slug),
        "cli_panorama_bootstrap": cli_story_panorama(slug, "--bootstrap"),
        "cli_panorama_render_svg": cli_story_panorama(slug, "--render-svg"),
        "cli_panorama_fancy_prompt": cli_story_panorama(slug, "--export-fancy-prompt"),
        "cli_panorama_draw_prompt": cli_story_panorama(slug, "--export-draw-prompt"),
        "cli_panorama_google_export": cli_story_panorama(slug, "--export-google-prompt"),
        "compose_shot_ids": _compose_shot_ids(run),
        "piece_shot_ids": _piece_shot_ids(run),
        "ui_shot_ids": _ui_shot_ids(run),
        "cli_shot_audio_render_shots": cli_week_shot_audio(slug, "--render-shots"),
        "cli_shot_audio_merge_shots": cli_week_shot_audio(slug, "--merge-shots"),
        "cli_capcut_render_shots": cli_week_capcut(slug, "--render-shots"),
        "cli_keywords_render_shots": cli_week_keywords_render(slug, "--all-shots"),
        "cli_keywords_merge_shots": cli_week_keywords_render(slug, "--merge-keywords-shots"),
        "cli_keywords_full_shots": cli_week_keywords_render(slug, "--merge-keywords-shots"),
        "cli_capcut_merge_shots": cli_week_capcut(slug, "--merge-shots"),
        "cli_capcut_preview_3s": cli_week_capcut(
            slug, "--preview-sec", "3", "--compose-overlays"
        ),
        "cli_capcut_plan": cli_week_capcut(slug, "--plan"),
        "cli_shot_audio_plan": cli_week_shot_audio(slug, "--plan"),
        "yt_studio_title": yt_studio_title,
        "yt_desc": yt_desc,
        "has_yt_desc": has_yt_desc,
        "title_desc_stale": title_desc_stale,
        "chat_public": chat_cmd("影片備公開資源", slug),
        "cli_public": cli_k05_public(slug),
        "cli_resources_sync": cli_resources_sync_goods(slug),
        "cli_resources_sync_refresh": cli_resources_sync_goods(slug, refresh=True),
        "has_storyboard_refs": _storyboard_refs_ready(run),
        "storyboard_refs_count": len(sb_ref_items),
        "storyboard_refs": sb_ref_items,
        "storyboard_frames_dir": f"{rel}/deliver/storyboard_frames/",
        "storyboard_frames_count": len(sb_frame_items),
        "storyboard_frames": sb_frame_items,
        "storyboard_compose_rel": compose_rel,
        "has_memo_script": has_memo_script,
        "memo_script_path": memo_path,
        "memo_script_body": memo_body,
        "topic_preview": topic_preview_body,
        "topic_preview_path": topic_preview_path,
        "topic_current_rel": f"goods/week/{slug}/topic/CURRENT.md",
        "narration_preview": narr_preview_body,
        "narration_preview_path": narr_preview_path,
        "narration_hormone_rel": narr_hormone_rel,
        "pipeline_chain_note": (
            "能進 workshop＝P05＋L36 件齊（memo／compose／旁白／plate）｜"
            "正鏈：①M01 → ②M11 程式關鍵字（mp3＋compose）→ 併 keywords｜"
            "成片＝CapCut｜底軌＝M11 有聲 keywords_shot（或 M10 movie）｜滿幅可疊 Google 全景｜禁 plate_layout"
        ),
        "chat_memo_script": chat_cmd("影片造劇本", slug),
        "chat_custom": chat_cmd("影片備自製資源", slug),
        "cli_custom": cli_k06_custom(slug),
        "cli_intake": cli_portrait_intake(slug, intake_lib),
        "chat_record": chat_cmd("影片錄音", slug),
        "cli_record": cli_m01_audio(slug),
        "chat_video": chat_cmd("影片錄像", slug),
        "cli_video": cli_m10_video(slug),
        "chat_publish_pass": chat_cmd("影片成片過", slug),
        "cli_publish_pass": cli_k07_publish_pass(slug),
        "chat_publish": chat_cmd("影片發佈", slug),
        "publish_channel_key": (pub_key := m02_default_channel_key(slug, item)),
        "publish_ch": publish_channel_preview(pub_key),
        "cli_publish": cli_m02_publish(slug, pub_key),
        "cli_publish_force": cli_m02_publish_force(slug, pub_key),
        "cli_publish_config": cli_m02_publish_config_targets(slug),
        "chat_produce": chat_cmd("影片製片", slug),
        "cli_produce": cli_m00_produce(slug),
        "video_id": vid,
        "thumb_status": thumb_status,
        "has_thumb": has_thumb_file,
        "has_cover_preview": has_cover_preview,
        "thumb_relpath": thumb_rel,
        "thumb_href": _href(thumb_rel),
        "cover_preview_relpath": cover_prev_rel,
        "cover_preview_href": _href(cover_prev_rel),
        "yt_thumb_href": yt_thumb_href,
        "show_thumb_actions": True,
        "chat_cover": chat_cmd("影片上封面", slug),
        "cli_cover": (
            f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_youtube_upload.py '
            f"--run goods/week/{slug} --thumb-only"
        ),
        "cli_thumb_human": (
            f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_thumb_human_pass.py '
            f"--slug goods/week/{slug}"
        ),
        "cli_m09": (
            'OUT_ROOT="$(pwd -L)" /bin/bash ops/template/WEEK/studio_refresh_day.sh '
            "<YYYY-MM-DD>..<YYYY-MM-DD>"
        ),
        "chat_k04": chat_cmd("影片文稿過", slug),
        "cli_k04": cli_k04_pass(slug),
        "cli_manual_ai_p05": cli_manual_ai_bundle(slug, step="P05"),
        "cli_manual_ai_k06": cli_manual_ai_bundle(slug, step="K06"),
        "cli_storyboard_write": cli_p05_storyboard(slug, export=False),
        "cli_shot_pieces_export": cli_l36_split(slug),
        "cli_shot_pieces_assemble": cli_l37_assemble(slug),
        "cli_plates": cli_l38_plates(slug),
        "cli_plates_render": cli_plate_render(slug),
        "cli_storyboard_bundle": (
            f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_storyboard_cmd.py '
            f"--slug {slug} --bundle --write"
        ),
    }
    imp_ok, imp_block = _external_import_gate(item, slug=slug, run=run)
    out["import_allowed"] = imp_ok
    out["import_block_reason"] = imp_block
    out["import_expected"] = [
        "CURRENT.md",
        "narration_v2_hormone.txt",
        "storyboard_memo_v14.md",
        "storyboard_compose.v1.json",
        "week_yt_title_desc.txt",
        "shot_pieces/shot_NN/（件包｜與 A2 二擇一）",
    ]
    # 報表硬｜禁因刷 O25 建 goods 樹（DB 列≠自動 mkdir）
    try:
        from flash_external_ai_import import (  # noqa: WPS433
            import_cli,
            list_out_source_pending,
            out_source_dir,
        )
        from flash_product_discard import (  # noqa: WPS433
            discard_blocked,
            is_discarded_goods,
            sync_discard_from_goods,
        )

        if run.is_dir():
            sync_discard_from_goods(slug, run)
            item = get_item(slug)
            osrc = out_source_dir(slug, item)
            out["import_out_source_rel"] = _out_rel(osrc)
            out["cli_external_ai_import"] = (
                import_cli(slug, osrc) + " --confirm-overwrite"
            )
            out["cli_shot_pieces_export"] = (
                f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_shot_pieces.py '
                f"--slug {slug} --export"
            )
            out["cli_shot_pieces_assemble"] = (
                f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_shot_pieces.py '
                f"--slug {slug} --assemble"
            )
            out["cli_week_full_unpack"] = (
                f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_week_full_unpack.py '
                f"--slug {slug} "
                f'--file goods/week/{slug}/out_source/WEEK_FULL_<….md> --import'
            )
            out["import_out_source_pending"] = list_out_source_pending(
                slug, create=False, item=item
            )
            d_ok, d_br = discard_blocked(slug, item, run=run)
            out["discard_allowed"] = d_ok
            out["discard_block_reason"] = d_br
            out["is_discarded"] = is_discarded_goods(slug, run)
        else:
            out["import_out_source_rel"] = f"{rel}/out_source"
            out["import_out_source_pending"] = []
            out["discard_allowed"] = False
            out["discard_block_reason"] = "無 goods 樹｜報表不建夾"
            out["is_discarded"] = False
        out["cli_sync_discard_from_goods"] = (
            f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_product_discard.py '
            f"--slug {slug} --sync-from-goods"
        )
        out["cli_product_discard"] = (
            f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_product_discard.py '
            f"--slug {slug} --confirm"
        )
    except Exception:  # noqa: BLE001
        out["import_out_source_rel"] = f"{rel}/out_source"
        out["import_out_source_pending"] = []
        out["discard_allowed"] = False
        out["discard_block_reason"] = ""
        out["is_discarded"] = False
    try:
        from flash_storyboard_openart import storyboard_openart_kit  # noqa: WPS433

        if run.is_dir():
            out.update(storyboard_openart_kit(run, slug, materialize=False))
    except Exception:  # noqa: BLE001
        pass
    for sh in out.get("video_shots") or []:
        if isinstance(sh, dict):
            sid = int(sh.get("id") or 0)
            if sid > 0:
                sh["cli_render"] = cli_week_capcut(slug, "--render-shot", str(sid))
    for sh in out.get("audio_shots") or []:
        if isinstance(sh, dict):
            sid = int(sh.get("id") or 0)
            if sid > 0:
                sh["cli_render"] = cli_week_shot_audio(slug, "--render-shot", str(sid))
    if run.is_dir():
        sync = _compose_piece_sync_note(run, slug=slug)
        out["piece_shot_ids"] = list(sync.get("piece_shot_ids") or [])
        out["ui_shot_ids"] = list(sync.get("ui_shot_ids") or [])
        out["compose_piece_mismatch"] = bool(sync.get("compose_piece_mismatch"))
        out["compose_piece_hint"] = str(sync.get("compose_piece_hint") or "")
        if sync.get("cli_shot_pieces_assemble") and not out.get("cli_shot_pieces_assemble"):
            out["cli_shot_pieces_assemble"] = sync["cli_shot_pieces_assemble"]
    else:
        out.setdefault("compose_piece_mismatch", False)
        out.setdefault("compose_piece_hint", "")
    out["flow_shots"] = _enrich_flow_shots(run, slug, out)
    try:
        from week_video_remake import is_remake_mode  # noqa: WPS433

        out["remake_mode"] = is_remake_mode(run) if run.is_dir() else False
    except Exception:  # noqa: BLE001
        out["remake_mode"] = False
    out["remake_on_rel"] = f"{rel}/deliver/remake.on"
    out["wip_locked_public"] = _wip_locked_public(item)
    out["cli_video_remake_on"] = cli_week_video_remake(slug, "--on")
    out["cli_video_remake_off"] = cli_week_video_remake(slug, "--off")
    receipt_vid = _upload_receipt_video_id(run)
    hist_vid = _last_upload_history_video_id(item)
    known_vid = str(out.get("video_id") or receipt_vid or hist_vid).strip()
    out["upload_receipt_video_id"] = receipt_vid
    out["last_upload_history_video_id"] = hist_vid
    out["studio_reupload_video_id"] = known_vid
    discarded = bool(out.get("is_discarded"))
    out["studio_reupload_allowed"] = bool(known_vid) and not discarded
    out["force_reupload_allowed"] = (
        bool(out.get("has_mp4"))
        and bool(receipt_vid or hist_vid or known_vid)
        and not discarded
    )
    out["cli_studio_reupload_prepare"] = cli_studio_reupload_prepare(
        slug,
        video_id=known_vid,
        reason="O25 Studio刪片登記",
    )
    uh_entries = _upload_history_entries_from_goods(run)
    out["upload_history_entries"] = uh_entries
    out["upload_history_workshop_html"] = _upload_history_workshop_html(
        uh_entries, active_video_id=known_vid or vid
    )
    return out


def _topic_rank_meta(item: dict[str, Any]) -> tuple[int | None, bool]:
    """候選序／本輪建議 #1（K01 topic_note 或 lifecycle）。"""
    lc = item.get("lifecycle") if isinstance(item.get("lifecycle"), dict) else {}
    rank: int | None = None
    if isinstance(lc, dict) and lc.get("topic_rank") is not None:
        try:
            rank = int(lc["topic_rank"])
        except (TypeError, ValueError):
            rank = None
    rec = bool(lc.get("topic_recommend")) if isinstance(lc, dict) else False
    if rank is None:
        note = str(item.get("topic_note") or "")
        m = _TOPIC_RANK_RE.search(note)
        if m:
            rank = int(m.group(1))
    if rank is not None and not rec:
        rec = rank == 1
    return rank, rec


def _parse_iso_ts(raw: str) -> datetime | None:
    ts = (raw or "").strip()
    if not ts:
        return None
    if ts.endswith("Z"):
        ts = ts[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(ts)
    except ValueError:
        return None


def _episode_stamp(slug: str, item: dict[str, Any]) -> tuple[str, str, str, str]:
    """(顯示 MM-DD HH:MM:SS, sort UTC, 分組日, 完整時間 title)。"""
    lc = item.get("lifecycle") if isinstance(item.get("lifecycle"), dict) else {}
    pl = lc.get("topic_payload") if isinstance(lc.get("topic_payload"), dict) else {}
    yt = effective_youtube(item)
    vid = str(yt.get("video_id") or "").strip()

    probes: list[str] = []
    if vid:
        for key in ("published_at", "studio_synced_at"):
            raw = str(yt.get(key) or "").strip()
            if raw:
                probes.append(raw)
        hist = item.get("upload_history") if isinstance(item.get("upload_history"), list) else []
        for h in reversed(hist):
            if not isinstance(h, dict):
                continue
            if str(h.get("video_id") or "").strip() != vid:
                continue
            rec = h.get("receipt") if isinstance(h.get("receipt"), dict) else {}
            for key in ("uploaded_at", "published_at", "recorded_at"):
                raw = str(h.get(key) or rec.get(key) or "").strip()
                if raw:
                    probes.append(raw)
            break
    if isinstance(pl, dict):
        for key in ("k02_at", "k01_at"):
            raw = str(pl.get(key) or "").strip()
            if raw:
                probes.append(raw)

    cal = _DAY_RE.match(slug)
    cal_day = cal.group(1) if cal else ""

    dt: datetime | None = None
    for p in probes:
        dt = _parse_iso_ts(p)
        if dt:
            break
    if not dt and cal_day:
        try:
            dt = datetime.strptime(cal_day, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            dt = None
    if not dt:
        raw = str(item.get("updated_at") or "").strip()
        dt = _parse_iso_ts(raw)

    if not dt:
        return "—", "0000-00-00T00:00:00Z", cal_day or "0000-00-00", "—"

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    utc = dt.astimezone(timezone.utc)
    local = dt.astimezone(_TPE) if _TPE else dt
    full = local.strftime("%Y-%m-%d %H:%M:%S")
    display = local.strftime("%m-%d %H:%M:%S")
    sort_key = utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    group_day = local.strftime("%Y-%m-%d")
    return display, sort_key, group_day, full


def _slug_calendar_day(slug: str) -> str:
    """產品日＝slug 前綴 YYYY-MM-DD（日曆鈕篩選用）。"""
    m = _DAY_RE.match((slug or "").strip())
    return m.group(1) if m else ""


def _has_narration(run: Path) -> bool:
    audio = run / "audio"
    return audio.is_dir() and bool(list(audio.glob("narration_*.txt")))


def _load_event_tail(
    slugs: set[str],
) -> tuple[dict[str, set[str]], dict[str, list[str]], dict[str, list[str]]]:
    """slug → actions；slug → 近期 event note／host（製造欄推斷）。"""
    actions: dict[str, set[str]] = defaultdict(set)
    notes: dict[str, list[str]] = defaultdict(list)
    hosts: dict[str, list[str]] = defaultdict(list)
    if not EVENTS.is_file() or not slugs:
        return actions, notes, hosts
    try:
        size = EVENTS.stat().st_size
        with EVENTS.open("rb") as f:
            f.seek(max(0, size - EVENT_TAIL_BYTES))
            chunk = f.read().decode("utf-8", errors="replace")
    except OSError:
        return actions, notes, hosts
    for line in chunk.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        slug = str(ev.get("slug") or "").strip()
        if slug not in slugs:
            continue
        act = str(ev.get("action") or "").strip()
        if act:
            actions[slug].add(act)
        note = str(ev.get("note") or "").strip()
        if note:
            notes[slug].append(note)
        host = str(ev.get("host") or "").strip()
        if host:
            hosts[slug].append(host)
    return actions, notes, hosts


def _load_event_actions(slugs: set[str]) -> dict[str, set[str]]:
    acts, _, _ = _load_event_tail(slugs)
    return acts


def _manufacture_lane(
    item: dict[str, Any], ev: set[str], ev_notes: list[str]
) -> tuple[str, str, str]:
    """(顯示, title 說明, sort key) — Cron 靜默鏈 vs 人手 O25。"""
    topic_note = str(item.get("topic_note") or "").strip()
    blob = " ".join([topic_note, *ev_notes[-40:]])
    cron_markers = (
        "無頭",
        "K01無頭",
        "auto_full",
        "靜默",
        "Cron製作",
        "靜默寫作",
        "靜默審核",
        "flash_silent",
    )
    if any(m in topic_note or m in blob for m in cron_markers):
        return "Cron", "靜默／Cron 製作鏈", "01"
    if "slot_reserve" in ev and ("produced" in ev or "publish_enqueue" in ev):
        if not any(m in blob for m in ("靜默", "auto_full")):
            return "人手", "日槽＋口令製片", "02"
    if ev & {
        "topic_candidates",
        "topic_lock",
        "narration_write",
        "narration_pass",
        "produced",
    }:
        return "人手", "口令／O25 畫面", "02"
    return "—", "尚無工序登記", "50"


def _host_nick_short(nickname: str, host_id: str = "") -> str:
    """人眼暱稱 → 表列短名（MBP｜MINI）。"""
    nick = (nickname or "").strip()
    if not nick and host_id:
        try:
            from host_registry import nickname_for_host_id  # noqa: WPS433

            nick = str(nickname_for_host_id(host_id) or "").strip()
        except Exception:
            pass
    if not nick:
        return ""
    u = nick.upper()
    if "MINI" in u or "ITRACE" in u or u.startswith("LLM"):
        return "MINI"
    if "MBP" in u:
        return "MBP"
    low = nick.lower()
    if low.startswith("itrace") or "mini" in low:
        return "MINI"
    if "mbp" in low:
        return "MBP"
    for token in nick.replace("｜", " ").replace("|", " ").split():
        t = token.strip().upper()
        if t in ("MBP", "MINI"):
            return t
    return nick.split(".")[0][:16] or "—"


def _by_whom_label(manufacture_lane: str) -> str:
    """製造方式：人手口令＝UI；靜默鏈＝Cron。"""
    lane = (manufacture_lane or "").strip()
    if lane == "Cron":
        return "Cron"
    if lane == "人手":
        return "UI"
    return "—"


def _host_from_event_hosts(hosts: list[str]) -> str:
    """event_log.host 序列 → 最近一次 MBP／MINI。"""
    for raw in reversed(hosts):
        short = _host_nick_short(raw, "")
        if short in ("MBP", "MINI"):
            return short
    if hosts:
        return _host_nick_short(hosts[-1], "") or ""
    return ""


def _ui_detail_tip(ev_notes: list[str], topic_note: str) -> str:
    blob = f"{topic_note} {' '.join(ev_notes[-40:])}"
    up = blob.upper()
    if "PROMPT" in up or "產品門牌" in blob or "門牌" in blob:
        return "調整產品 prompt／門牌"
    if "8765" in blob or "FLASH_LIFECYCLE" in up or "HTTP" in up:
        return "HTTP 頁（O25）"
    return "口令／O25 畫面"


def _upload_record_host_ent(
    slug: str, item: dict[str, Any]
) -> dict[str, Any] | None:
    try:
        from upload_record import get_episode  # noqa: WPS433

        ep = get_episode("flash", slug)
        by = ep.get("by_channel") if isinstance(ep.get("by_channel"), dict) else {}
        ent: dict[str, Any] | None = None
        yt = effective_youtube(item)
        vid = str(yt.get("video_id") or "").strip()
        if vid:
            for e in by.values():
                if isinstance(e, dict) and str(e.get("video_id") or "").strip() == vid:
                    ent = e
                    break
        if ent is None:
            for e in by.values():
                if isinstance(e, dict) and str(e.get("video_id") or "").strip():
                    ent = e
                    break
        return ent
    except Exception:
        return None


def _host_bywhom_display(
    slug: str,
    item: dict[str, Any],
    manufacture_lane: str,
    manufacture_tip: str,
    ev_hosts: list[str],
    ev_notes: list[str],
) -> tuple[str, str, str]:
    """(顯示 host | by whom, tooltip, sort key)。"""
    whom = _by_whom_label(manufacture_lane)
    host = _host_from_event_hosts(ev_hosts)
    if not host:
        ent = _upload_record_host_ent(slug, item)
        if ent:
            host = _host_nick_short(
                str(ent.get("host_nickname") or ""),
                str(ent.get("host_id") or ""),
            )
    host = host or "—"
    if host != "—" and whom != "—":
        display = f"{host} | {whom}"
    elif host != "—":
        display = host
    elif whom != "—":
        display = f"— | {whom}"
    else:
        display = "—"
    if whom == "UI":
        detail = _ui_detail_tip(ev_notes, str(item.get("topic_note") or ""))
        tip = f"{display}｜{detail}"
    elif whom == "Cron":
        tip = f"{display}｜靜默模式｜{manufacture_tip}"
    else:
        tip = f"{display}｜{manufacture_tip}"
    sort_w = {"Cron": "01", "UI": "02"}.get(whom, "50")
    sort_h = {"MINI": "01", "MBP": "02"}.get(host, "50")
    return display, tip, sort_h + sort_w


ACTIVE_STAGES = frozenset(
    {
        "draft",
        "blocked",
        "queued",
        "producing",
        "produced",
        "publish_queued",
        "uploading",
        "failed",
        "skipped",
    }
)


def _is_live_uploaded(item: dict[str, Any]) -> bool:
    if str(item.get("stage") or "") != "uploaded":
        return False
    yt = effective_youtube(item)
    priv = str(yt.get("privacy") or "").lower()
    return priv not in ("deleted", "missing", "superseded")


def _upload_receipt_video_id(run: Path) -> str:
    """goods/…/upload/yt_upload_result*.txt 內 video_id（去重閘用）。"""
    if not run.is_dir():
        return ""
    try:
        from preflight_upload import read_upload_result_kv  # noqa: WPS433

        return (read_upload_result_kv(run).get("video_id") or "").strip()
    except Exception:  # noqa: BLE001
        return ""


def _last_upload_history_video_id(item: dict[str, Any]) -> str:
    hist = item.get("upload_history") if isinstance(item.get("upload_history"), list) else []
    for h in reversed(hist):
        if not isinstance(h, dict):
            continue
        vid = str(h.get("video_id") or "").strip()
        if vid:
            return vid
    return ""


def _upload_history_entries_from_goods(run: Path) -> list[dict[str, Any]]:
    """上載史正本＝goods/upload（json＋收據＋deleted/）；禁只讀庫。"""
    if not run.is_dir():
        return []
    try:
        from flash_upload_history_goods import (  # noqa: WPS433
            _payload_from_goods_files,
            load_upload_history_goods,
        )

        data = load_upload_history_goods(run)
        if isinstance(data, dict):
            hist = [
                dict(r)
                for r in (data.get("upload_history") or [])
                if isinstance(r, dict) and str(r.get("video_id") or "").strip()
            ]
        else:
            hist = []
        if not hist:
            hist, _, _ = _payload_from_goods_files(run, run.name)
        return _sort_upload_history_entries(hist)
    except Exception:  # noqa: BLE001
        return []


def _sort_upload_history_entries(hist: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def _key(row: dict[str, Any]) -> str:
        rec = row.get("receipt") if isinstance(row.get("receipt"), dict) else {}
        for k in (
            "recorded_at",
            "updated_at",
            "deleted_at",
            "uploaded_at",
        ):
            v = str(row.get(k) or rec.get(k) or "").strip()
            if v:
                return v
        return str(row.get("video_id") or "")

    return sorted(hist, key=_key)


def _upload_history_state(row: dict[str, Any]) -> tuple[str, str]:
    """(css_class_suffix, 中文狀態)。"""
    priv = str(row.get("privacy") or "").strip().lower()
    us = str(row.get("upload_status") or "").strip().lower()
    if priv == "deleted" or us == "deleted":
        return "deleted", "已刪"
    if priv == "public":
        return "public", "公開"
    if priv == "private":
        return "private", "私人"
    if priv == "unlisted":
        return "unlisted", "不公開連結"
    return "other", priv or us or "—"


def _upload_history_row_summary_html(
    entries: list[dict[str, Any]],
    *,
    active_video_id: str = "",
) -> str:
    if not entries:
        return ""
    active = (active_video_id or "").strip()
    chips: list[str] = []
    for row in entries:
        vid = str(row.get("video_id") or "").strip()
        if not vid:
            continue
        css, lab = _upload_history_state(row)
        watch = str(row.get("watch_uri") or "").strip()
        if not watch:
            watch = f"https://youtu.be/{vid}"
        rec = row.get("receipt") if isinstance(row.get("receipt"), dict) else {}
        extra = str(row.get("deleted_at") or rec.get("deleted_at") or "").strip()
        if extra and css == "deleted":
            tip = f"{vid}｜{lab}｜{extra}"
        else:
            tip = f"{vid}｜{lab}"
        active_mark = " lc-uh-active" if active and vid == active else ""
        chip = (
            f'<a class="lc-uh-chip lc-uh-{css}{active_mark}" href="{html.escape(watch, quote=True)}" '
            f'target="_blank" rel="noopener" title="{html.escape(tip, quote=True)}">'
            f"{html.escape(vid)} <span class=\"lc-uh-st\">{html.escape(lab)}</span></a>"
        )
        chips.append(chip)
    if not chips:
        return ""
    return (
        '<div class="lc-upload-hist" title="goods/upload 上載史（含已刪）">'
        '<span class="lc-uh-lab">上載史</span>'
        + "".join(chips)
        + "</div>"
    )


def _upload_history_workshop_html(entries: list[dict[str, Any]], *, active_video_id: str = "") -> str:
    if not entries:
        return (
            '<div class="lc-ws-upload-hist">'
            '<p class="lc-ws-meta-line"><span class="lab">上載史</span>'
            '<span class="muted">（goods/upload 尚無紀錄）</span></p></div>'
        )
    active = (active_video_id or "").strip()
    rows_html: list[str] = []
    for row in entries:
        vid = str(row.get("video_id") or "").strip()
        if not vid:
            continue
        css, lab = _upload_history_state(row)
        watch = str(row.get("watch_uri") or "").strip() or f"https://youtu.be/{vid}"
        rec = row.get("receipt") if isinstance(row.get("receipt"), dict) else {}
        when = (
            str(row.get("deleted_at") or rec.get("deleted_at") or "").strip()
            or str(row.get("recorded_at") or rec.get("uploaded_at") or "").strip()
            or str(row.get("updated_at") or "").strip()
            or "—"
        )
        reason = str(
            row.get("reason")
            or row.get("delete_reason")
            or rec.get("delete_reason")
            or ""
        ).strip()
        cur = "現行" if active and vid == active else ""
        title = str(row.get("title") or rec.get("title") or "").strip()
        rows_html.append(
            "<tr>"
            f'<td class="lc-uh-vid"><a href="{html.escape(watch, quote=True)}" target="_blank" '
            f'rel="noopener">{html.escape(vid)}</a></td>'
            f'<td class="lc-uh-st lc-uh-{css}">{html.escape(lab)}</td>'
            f"<td>{html.escape(cur)}</td>"
            f'<td class="lc-uh-when" title="{html.escape(when, quote=True)}">{html.escape(when[:19])}</td>'
            f'<td class="lc-uh-reason" title="{html.escape(reason or title, quote=True)}">'
            f"{html.escape((reason or title)[:48] or '—')}</td>"
            "</tr>"
        )
    body = "".join(rows_html)
    return (
        '<div class="lc-ws-upload-hist">'
        '<p class="lab">上載史</p>'
        '<table class="lc-uh-table"><thead><tr>'
        "<th>video_id</th><th>狀態</th><th></th><th>時間</th><th>備註</th>"
        f"</tr></thead><tbody>{body}</tbody></table>"
        '<p class="hint muted">正本＝goods/week/…/upload/upload_history.json＋deleted/</p>'
        "</div>"
    )


def _wip_locked_public(item: dict[str, Any]) -> bool:
    """已 public 上片 → 禁覆寫工序＋手動發（部件閘；對齊 flash Maker）。"""
    yt = effective_youtube(item)
    if not str(yt.get("video_id") or "").strip():
        return False
    if _is_dead(item):
        return False
    priv = str(yt.get("privacy") or "").lower()
    if priv in ("deleted", "missing", "superseded"):
        return False
    return priv == "public"


def _is_offline_uploaded(item: dict[str, Any]) -> bool:
    return _is_dead(item)


def _is_dead(item: dict[str, Any]) -> bool:
    """⑪死亡＝Studio 已下架；public／unlisted／private 仍算⑩營運。"""
    yt = effective_youtube(item)
    if not str(yt.get("video_id") or "").strip():
        return False
    priv = str(yt.get("privacy") or "").lower()
    if priv in ("public", "unlisted", "private"):
        return False
    us = str(yt.get("upload_status") or "").lower()
    if priv in ("deleted",) or us == "deleted":
        return True
    stage = str(item.get("stage") or "").lower()
    return stage == "deleted"


def _external_import_gate(item: dict[str, Any], *, slug: str = "", run: Path | None = None) -> tuple[bool, str]:
    """O25【導入】：僅未上載；⑧營運已掛片禁覆寫。"""
    try:
        from flash_product_discard import is_discarded_goods  # noqa: WPS433

        if slug and is_discarded_goods(slug, run):
            return False, "goods _PRODUCT_DISCARDED.md"
    except Exception:  # noqa: BLE001
        pass
    yt = effective_youtube(item)
    vid = str(yt.get("video_id") or "").strip()
    if vid:
        _on, label, _st = _ops_state(item)
        return False, f"⑧營運已掛片（{label}）｜禁匯入"
    if _is_dead(item):
        return False, "⑪已死亡／下架｜禁匯入"
    return True, ""


def _ops_state(item: dict[str, Any]) -> tuple[bool, str, str]:
    """⑩營運格：在線／非公開等（不含死亡）。"""
    yt = effective_youtube(item)
    vid = str(yt.get("video_id") or "").strip()
    if not vid:
        return False, "未發佈", "lock"
    if _is_dead(item):
        return True, "已結束", "pass"
    priv = str(yt.get("privacy") or "").lower()
    if priv == "public":
        return True, "在線", "live"
    if priv == "unlisted":
        return True, "不公開連結", "live"
    if priv == "private":
        return True, "非公開", "priv"
    return True, priv or "已上", "pass"


def _uploaded_channel_key(item: dict[str, Any]) -> str:
    """已上載片所在頻道登錄鍵（對齊 effective_youtube video_id）。"""
    yt = effective_youtube(item)
    vid = str(yt.get("video_id") or "").strip()
    if not vid:
        return ""
    ybc = item.get("youtube_by_channel")
    if isinstance(ybc, dict):
        for ck, ent in ybc.items():
            if not isinstance(ent, dict):
                continue
            if str(ent.get("video_id") or "").strip() == vid:
                return str(ck).strip()
        for ck, ent in ybc.items():
            if isinstance(ent, dict) and str(ent.get("video_id") or "").strip():
                return str(ck).strip()
    hist = item.get("upload_history")
    if isinstance(hist, list):
        for h in reversed(hist):
            if not isinstance(h, dict):
                continue
            if str(h.get("video_id") or "").strip() != vid:
                continue
            ck = str(h.get("channel_key") or "").strip()
            if ck:
                return ck
            rec = h.get("receipt") if isinstance(h.get("receipt"), dict) else {}
            ck = str(rec.get("channel_key") or "").strip()
            if ck:
                return ck
            break
    try:
        from channel_registry import item_channel_key_list  # noqa: WPS433

        keys = item_channel_key_list(item)
        if keys:
            return keys[0]
    except Exception:
        pass
    for field in ("channel_key", "publish_channel_id"):
        v = str(item.get(field) or "").strip()
        if v:
            return v
    return ""


_OEMBED_AUTHOR_CACHE: dict[str, str] = {}


def _youtube_oembed_author_name(video_id: str) -> str:
    """YouTube 公開 oembed → 片所在頻道對外名（例 大亨快訊）；有快取。"""
    vid = (video_id or "").strip()
    if not vid:
        return ""
    if vid in _OEMBED_AUTHOR_CACHE:
        return _OEMBED_AUTHOR_CACHE[vid]
    if os.environ.get("WORLDLENS_SKIP_O25_YT_CHANNEL", "").strip():
        _OEMBED_AUTHOR_CACHE[vid] = ""
        return ""
    import ssl
    import urllib.parse
    import urllib.request

    url = (
        "https://www.youtube.com/oembed?url="
        + urllib.parse.quote(f"https://youtu.be/{vid}", safe="")
        + "&format=json"
    )
    name = ""
    try:
        try:
            import certifi

            ctx = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            ctx = ssl.create_default_context()
        with urllib.request.urlopen(url, timeout=5, context=ctx) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        name = str(data.get("author_name") or "").strip()
    except Exception:
        name = ""
    _OEMBED_AUTHOR_CACHE[vid] = name
    return name


def _prefetch_youtube_channel_authors(slugs: list[str]) -> None:
    """重生報表前批次拉 oembed（避免格內逐列卡網）。"""
    if os.environ.get("WORLDLENS_SKIP_O25_YT_CHANNEL", "").strip():
        return
    vids: list[str] = []
    seen: set[str] = set()
    for slug in slugs:
        item = get_item(slug) or {}
        vid = str(effective_youtube(item).get("video_id") or "").strip()
        if vid and vid not in seen and vid not in _OEMBED_AUTHOR_CACHE:
            seen.add(vid)
            vids.append(vid)
    if not vids:
        return
    if len(vids) == 1:
        _youtube_oembed_author_name(vids[0])
        return
    from concurrent.futures import ThreadPoolExecutor, as_completed

    workers = min(12, len(vids))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(_youtube_oembed_author_name, v) for v in vids]
        for _ in as_completed(futures):
            pass


def _ops_channel_short_label(item: dict[str, Any]) -> str:
    """營運格：YouTube 線上頻道名；離線 fallback＝登錄庫 ops label。"""
    yt = effective_youtube(item)
    vid = str(yt.get("video_id") or "").strip()
    if vid:
        live = _youtube_oembed_author_name(vid)
        if live:
            return live
    ck = _uploaded_channel_key(item)
    if not ck:
        return ""
    try:
        from channel_registry import channel_ops_label  # noqa: WPS433

        return channel_ops_label(ck)
    except Exception:
        return ck


def _slug_window_cutoff(days: int, *, anchor: datetime | None = None) -> str:
    """slug 前綴 YYYY-MM-DD ≥ 此日 → 納入近線／下架窗（台北日）。"""
    now = anchor or datetime.now(_TPE or timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=_TPE or timezone.utc)
    local = now.astimezone(_TPE) if _TPE else now
    start = (local.date() - timedelta(days=max(1, days) - 1)).isoformat()
    return start


def _candidate_slugs(cat: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
    """(slug 順序, slug→track 類型 wip|recent)。在製優先；無在製則含近線 uploaded。"""
    items = _sane_catalog_items(
        cat.get("items") if isinstance(cat.get("items"), dict) else {}
    )
    wip: list[str] = []
    seen: set[str] = set()
    track: dict[str, str] = {}

    for raw in cat.get("produce_queue") or cat.get("queue") or []:
        slug = str(raw).strip()
        if slug and slug not in seen:
            seen.add(slug)
            wip.append(slug)
            track[slug] = "wip"
    wip_scored: list[tuple[str, str]] = []
    for slug in list(wip):
        it = items.get(slug) if isinstance(items.get(slug), dict) else {}
        wip_scored.append((str(it.get("updated_at") or ""), slug))
    for slug, it in items.items():
        if not isinstance(it, dict) or slug in seen:
            continue
        if str(it.get("stage") or "") in ACTIVE_STAGES:
            seen.add(slug)
            wip_scored.append((str(it.get("updated_at") or ""), slug))
            track[slug] = "wip"
    wip_scored.sort(reverse=True)
    if MAX_WIP > 0:
        wip_ordered = [s for _, s in wip_scored[:MAX_WIP]]
    else:
        wip_ordered = [s for _, s in wip_scored]

    recent_cut = _slug_window_cutoff(RECENT_SLUG_WINDOW_DAYS)
    recent_slugs: list[str] = []
    recent_in_window: list[str] = []
    for slug, it in items.items():
        if not isinstance(it, dict) or slug in seen:
            continue
        if _is_live_uploaded(it) and slug[:10] >= recent_cut:
            recent_in_window.append(slug)
    recent_in_window.sort(reverse=True)
    recent_slugs.extend(recent_in_window)
    recent_scored: list[tuple[str, str]] = []
    for slug, it in items.items():
        if not isinstance(it, dict) or slug in seen or slug in recent_slugs:
            continue
        if _is_live_uploaded(it):
            recent_scored.append((str(it.get("updated_at") or ""), slug))
    recent_scored.sort(reverse=True)
    for _, slug in recent_scored:
        if len(recent_slugs) >= MAX_RECENT_UPLOADED_HARD:
            break
        recent_slugs.append(slug)
    for slug in recent_slugs:
        track[slug] = "recent"

    off_cut = _slug_window_cutoff(OFFLINE_SLUG_WINDOW_DAYS)
    off_slugs: list[str] = []
    off_in_window: list[str] = []
    for slug, it in items.items():
        if not isinstance(it, dict) or slug in seen:
            continue
        if _is_offline_uploaded(it) and slug[:10] >= off_cut:
            off_in_window.append(slug)
    off_in_window.sort(reverse=True)
    off_slugs.extend(off_in_window)
    off_scored: list[tuple[str, str]] = []
    for slug, it in items.items():
        if not isinstance(it, dict) or slug in seen or slug in off_slugs:
            continue
        if _is_offline_uploaded(it):
            off_scored.append((str(it.get("updated_at") or ""), slug))
    off_scored.sort(reverse=True)
    for _, slug in off_scored:
        if len(off_slugs) >= MAX_RECENT_OFFLINE_HARD:
            break
        off_slugs.append(slug)
    for slug in off_slugs:
        track[slug] = "offline"

    ordered = wip_ordered + recent_slugs + off_slugs
    return ordered, track


def _find_deliver_mp4(run: Path) -> Path | None:
    try:
        from flash_product_scaffold import deliver_video_mp4  # noqa: WPS433

        return deliver_video_mp4(run)
    except Exception:  # noqa: BLE001
        d = run / "deliver"
        if not d.is_dir():
            return None
        cands = sorted(d.glob("*.mp4"))
        return cands[0] if cands else None


def _has_mp4(run: Path) -> bool:
    return _find_deliver_mp4(run) is not None


def _compose_shot_ids(run: Path) -> list[int]:
    """整檔 storyboard_compose.v1.json 的 shots[].id（可能落後於件包）。"""
    compose_p = run / "deliver" / "storyboard_compose.v1.json"
    if not compose_p.is_file():
        return []
    try:
        raw = json.loads(compose_p.read_text(encoding="utf-8"))
        ids: list[int] = []
        for sh in raw.get("shots") or []:
            if not isinstance(sh, dict):
                continue
            sid = int(sh.get("id") or 0)
            if sid > 0:
                ids.append(sid)
        return sorted(set(ids))
    except (OSError, json.JSONDecodeError, ValueError, TypeError):
        return []


def _piece_shot_ids(run: Path) -> list[int]:
    """deliver/shot_pieces/shot_NN／實目錄＝UI 列鏡正路（禁被整檔 compose 鎖死）。"""
    try:
        from flash_shot_pieces import list_piece_shot_ids  # noqa: WPS433

        return list(list_piece_shot_ids(run))
    except Exception:  # noqa: BLE001
        root = run / "deliver" / "shot_pieces"
        if not root.is_dir():
            return []
        ids: list[int] = []
        for p in sorted(root.glob("shot_*")):
            if not p.is_dir():
                continue
            m = re.match(r"shot_(\d+)$", p.name)
            if m:
                ids.append(int(m.group(1)))
        return ids


def _ui_shot_ids(run: Path) -> list[int]:
    """列鏡＝件包 ∪ 整檔 compose（件包優先；compose 僅補缺號）。"""
    return sorted(set(_piece_shot_ids(run)) | set(_compose_shot_ids(run)))


def _compose_piece_sync_note(
    run: Path, *, slug: str = ""
) -> dict[str, Any]:
    """整檔 compose 與 shot_pieces 筆數／集合不一致 → 操作建議（assemble）。"""
    piece_ids = _piece_shot_ids(run)
    compose_ids = _compose_shot_ids(run)
    mismatch = bool(piece_ids) and (
        set(piece_ids) != set(compose_ids) or len(compose_ids) != len(piece_ids)
    )
    sid = (slug or run.name or "").strip()
    cli = (
        f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_shot_pieces.py '
        f"--slug {sid} --assemble"
        if sid
        else ""
    )
    if not piece_ids and not compose_ids:
        hint = (
            "尚無鏡表｜請先有 deliver/shot_pieces/shot_NN/ "
            "或 storyboard_compose.v1.json（件包優先，非整檔鎖死）"
        )
    elif not piece_ids and compose_ids:
        hint = (
            f"整檔 compose 有 {len(compose_ids)} 鏡｜尚無 shot_pieces；"
            "可 --export 拆件，或逐鏡手放件包"
        )
    elif mismatch:
        hint = (
            f"⚠ 鏡表不同步：shot_pieces＝{len(piece_ids)} 鏡｜"
            f"整檔 compose＝{len(compose_ids)} 鏡。"
            "UI 已按件包列鏡；要讓整檔跟上請跑 assemble（覆寫前 archive）"
        )
    else:
        hint = ""
    return {
        "piece_shot_ids": piece_ids,
        "compose_shot_ids": compose_ids,
        "ui_shot_ids": sorted(set(piece_ids) | set(compose_ids)),
        "compose_piece_mismatch": mismatch,
        "compose_piece_hint": hint,
        "cli_shot_pieces_assemble": cli,
    }


def _collect_video_shots(
    run: Path, *, href_fn: Any
) -> list[dict[str, Any]]:
    """正路 deliver/shot_pieces/shot_NN/movie.mp4；相容 video.mp4／舊 storyboard_shots。"""
    from flash_shot_pieces import piece_video_path, resolve_shot_video  # noqa: WPS433

    shots_dir = run / "deliver" / "storyboard_shots"
    manifest_p = shots_dir / "compose_shots_manifest.json"
    rows: list[dict[str, Any]] = []

    def _row_from_path(sid: int, p: Path, meta: dict[str, Any]) -> dict[str, Any] | None:
        if not p.is_file() or OUT not in p.parents:
            return None
        canon = _out_rel(p)
        return {
            "id": sid,
            "name": str(meta.get("name") or "").strip(),
            "duration_sec": meta.get("duration_sec"),
            "audio_t0": meta.get("audio_t0"),
            "status": str(meta.get("status") or "").strip(),
            "relpath": canon,
            "href": href_fn(canon),
        }

    if manifest_p.is_file():
        try:
            raw = json.loads(manifest_p.read_text(encoding="utf-8"))
            for sh in raw.get("shots") or []:
                if not isinstance(sh, dict):
                    continue
                sid = int(sh.get("id") or 0)
                if sid < 1:
                    continue
                p = resolve_shot_video(run, sid) or piece_video_path(run, sid)
                mp4_rel = str(sh.get("mp4") or "").strip().replace("\\", "/")
                if (not p or not p.is_file()) and mp4_rel:
                    p = run / mp4_rel
                ent = _row_from_path(sid, p, sh)
                if ent:
                    rows.append(ent)
        except (OSError, json.JSONDecodeError, ValueError, TypeError):
            rows = []
    by_id = {int(r.get("id") or 0): r for r in rows if int(r.get("id") or 0) > 0}
    pieces = run / "deliver" / "shot_pieces"
    if pieces.is_dir():
        for d in sorted(pieces.glob("shot_*")):
            m = re.match(r"shot_(\d+)$", d.name)
            if not m:
                continue
            sid = int(m.group(1))
            if sid in by_id and str(by_id[sid].get("relpath") or "").strip():
                continue
            p = resolve_shot_video(run, sid)
            ent = _row_from_path(sid, p, {}) if p else None
            if ent:
                by_id[sid] = ent
    if not by_id and shots_dir.is_dir():
        for p in sorted(shots_dir.glob("shot_*.mp4")):
            m = re.match(r"shot_(\d+)\.mp4$", p.name, re.I)
            sid = int(m.group(1)) if m else 0
            ent = _row_from_path(sid, p, {})
            if ent:
                by_id[sid] = ent
    rows = list(by_id.values())
    rows.sort(key=lambda x: int(x.get("id") or 0))
    return rows


def _collect_audio_shots(
    run: Path, *, href_fn: Any
) -> list[dict[str, Any]]:
    """正路 deliver/shot_pieces/shot_NN/audio.mp3；相容舊 audio/storyboard_shots。"""
    from flash_shot_pieces import piece_audio_path, resolve_shot_audio  # noqa: WPS433

    shots_dir = run / "audio" / "storyboard_shots"
    manifest_p = shots_dir / "compose_audio_manifest.json"
    rows: list[dict[str, Any]] = []

    def _row_from_path(sid: int, p: Path, meta: dict[str, Any]) -> dict[str, Any] | None:
        if not p.is_file() or OUT not in p.parents:
            return None
        canon = _out_rel(p)
        span = meta.get("chunk_span")
        return {
            "id": sid,
            "name": str(meta.get("name") or "").strip(),
            "chunk_span": span,
            "status": str(meta.get("status") or "").strip(),
            "relpath": canon,
            "href": href_fn(canon),
        }

    if manifest_p.is_file():
        try:
            raw = json.loads(manifest_p.read_text(encoding="utf-8"))
            for sh in raw.get("shots") or []:
                if not isinstance(sh, dict):
                    continue
                sid = int(sh.get("id") or 0)
                if sid < 1:
                    continue
                p = resolve_shot_audio(run, sid) or piece_audio_path(run, sid)
                mp3_rel = str(sh.get("mp3") or "").strip().replace("\\", "/")
                if (not p or not p.is_file()) and mp3_rel:
                    p = run / mp3_rel
                ent = _row_from_path(sid, p, sh)
                if ent:
                    rows.append(ent)
        except (OSError, json.JSONDecodeError, ValueError, TypeError):
            rows = []
    if not rows:
        pieces = run / "deliver" / "shot_pieces"
        if pieces.is_dir():
            for d in sorted(pieces.glob("shot_*")):
                m = re.match(r"shot_(\d+)$", d.name)
                if not m:
                    continue
                sid = int(m.group(1))
                p = resolve_shot_audio(run, sid)
                ent = _row_from_path(sid, p, {}) if p else None
                if ent:
                    rows.append(ent)
    if not rows and shots_dir.is_dir():
        for p in sorted(shots_dir.glob("shot_*.mp3")):
            m = re.match(r"shot_(\d+)\.mp3$", p.name, re.I)
            sid = int(m.group(1)) if m else 0
            ent = _row_from_path(sid, p, {})
            if ent:
                rows.append(ent)
    by_id = {int(r.get("id") or 0): r for r in rows if int(r.get("id") or 0) > 0}
    meta_names = {}
    compose_p = run / "deliver" / "storyboard_compose.v1.json"
    if compose_p.is_file():
        try:
            raw = json.loads(compose_p.read_text(encoding="utf-8"))
            for sh in raw.get("shots") or []:
                if isinstance(sh, dict):
                    sid = int(sh.get("id") or 0)
                    if sid > 0:
                        meta_names[sid] = str(sh.get("name") or "").strip()
        except (OSError, json.JSONDecodeError, ValueError, TypeError):
            pass
    for sid in _compose_shot_ids(run):
        if sid in by_id:
            continue
        p = resolve_shot_audio(run, sid)
        if p is None:
            p = shots_dir / f"shot_{sid:02d}.mp3"
        if p.is_file() and OUT in p.parents:
            by_id[sid] = {
                "id": sid,
                "name": meta_names.get(sid, ""),
                "chunk_span": None,
                "status": "",
                "relpath": _out_rel(p),
                "href": href_fn(_out_rel(p)),
            }
        else:
            by_id[sid] = {
                "id": sid,
                "name": meta_names.get(sid, ""),
                "chunk_span": None,
                "status": "missing",
                "relpath": "",
                "href": "",
            }
    rows = list(by_id.values())
    rows.sort(key=lambda x: int(x.get("id") or 0))
    return rows


def _read_yt_studio_meta(
    run: Path, *, expected_title: str = ""
) -> tuple[str, str, bool]:
    """deliver/yt_title_desc.txt → Studio【標題】＋【說明】（⑥待發／⑦上載核對）。"""
    path = run / "deliver" / "yt_title_desc.txt"
    if not path.is_file():
        alt = run / "deliver" / "week_yt_title_desc.txt"
        path = alt if alt.is_file() else path
    if not path.is_file():
        return "", "", False
    raw = path.read_text(encoding="utf-8", errors="replace")
    lines = raw.splitlines()
    title, desc = "", ""
    for i, line in enumerate(lines):
        s = line.strip()
        if s == "【標題】" and i + 1 < len(lines):
            title = lines[i + 1].strip()
        if s == "【說明】":
            rest = "\n".join(lines[i + 1 :]).strip()
            parts = re.split(r"\n#", rest, maxsplit=1)
            desc = parts[0].strip()
    try:
        from flash_week_title_desc import studio_copy_ready  # noqa: WPS433

        ok = studio_copy_ready(raw, expected_title=expected_title)
    except Exception:
        ok = bool(desc or title)
    exp = (expected_title or "").strip()
    if exp and not ok:
        try:
            from title_layout import is_k00_default_studio_title  # noqa: WPS433

            if is_k00_default_studio_title(title):
                title = exp
        except Exception:
            if title.startswith("新集｜"):
                title = exp
    return title, desc, ok


def _find_tts_mp3(run: Path) -> Path | None:
    audio = run / "audio"
    if not audio.is_dir():
        return None
    p = audio / "ep_auto_1p2x.mp3"
    if p.is_file():
        return p
    for g in ("*1p2x.mp3", "*hormone*.mp3"):
        cands = sorted(audio.glob(g))
        if cands:
            return cands[0]
    cands = sorted(audio.glob("*.mp3"))
    if cands:
        return cands[0]
    return None


def _has_tts_mp3(run: Path) -> bool:
    return _find_tts_mp3(run) is not None


def _marker(run: Path, name: str) -> bool:
    return (run / name).is_file()


_PLACEHOLDER_PART_REL: dict[str, str] = {
    "topic": "topic/CURRENT.md",
    "narration": "audio/narration_v2_hormone.txt",
    "produce": "deliver/yt_upload.mp4",
    "publish": "deliver/yt_title_desc.txt",
    # 舊工序鍵（part_archive／占位判斷）
    "portrait": "assets/portrait.jpg",
    "record_audio": "audio/ep_auto_1p2x.mp3",
    "record_video": "deliver/yt_upload.mp4",
}


def _produce_part_exists(run: Path) -> bool:
    """③製片＝劇本／compose／畫面／分鏡口播／單鏡 mp4 任一正本在 run。"""
    checks = (
        "deliver/storyboard_memo_v14.md",
        "deliver/storyboard_compose.v1.json",
        "audio/storyboard_shots/shot_01.mp3",
        "deliver/storyboard_shots/shot_01.mp4",
        "audio/ep_auto_1p2x.mp3",
        "deliver/yt_upload.mp4",
    )
    for rel in checks:
        if _part_live(run, rel, min_bytes=80):
            return True
    return _portrait_out(run)
_SCAFFOLD_STEP_KEYS = frozenset(_PLACEHOLDER_PART_REL.keys())


def _run_has_scaffold(run: Path) -> bool:
    return (run / "PRODUCT_PARTS.json").is_file()


def _part_file_exists(run: Path, key: str) -> bool:
    rel = _PLACEHOLDER_PART_REL.get(key)
    return bool(rel and (run / rel).is_file())


def _placeholder_part_marked(run: Path, key: str) -> bool:
    rel = _PLACEHOLDER_PART_REL.get(key)
    if not rel:
        return False
    p = run / rel
    if not p.is_file():
        return False
    try:
        from flash_product_scaffold import is_placeholder_marked  # noqa: WPS433

        return is_placeholder_marked(p)
    except Exception:  # noqa: BLE001
        return False


def _part_live(run: Path, rel: str, *, min_bytes: int = 1) -> bool:
    """部件就緒＝檔在且達最小體積（非【過】閘；品質差仍可顯示）。"""
    p = run / rel
    if not p.is_file():
        return False
    if min_bytes and p.stat().st_size < min_bytes:
        return False
    return True


def _run_portrait_ready(run: Path) -> bool:
    """run 頭像＝有 jpg 且非 PLACEHOLDER sidecar。"""
    if _placeholder_part_marked(run, "portrait"):
        return False
    return _part_live(run, "assets/portrait.jpg", min_bytes=80)


def _storyboard_refs_ready(run: Path) -> bool:
    """本集分鏡疊圖資源（③畫面元素之一）。"""
    refs = run / "assets" / "storyboard_refs"
    if not refs.is_dir():
        return False
    for p in refs.iterdir():
        if not p.is_file() or p.name.startswith("."):
            continue
        if p.name == "INDEX.json":
            continue
        if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".svg", ".webp"}:
            return True
    return False


def _res_custom_pass(run: Path) -> bool:
    return _run_portrait_ready(run) or _storyboard_refs_ready(run)


def _audio_pass(run: Path) -> bool:
    mp3 = _find_tts_mp3(run)
    return bool(mp3 and mp3.stat().st_size >= 500)


def _video_pass(run: Path) -> bool:
    mp4 = _find_deliver_mp4(run)
    return bool(mp4 and mp4.stat().st_size >= 1024)


def _publish_pass_marker(run: Path) -> bool:
    return _video_pass(run)


def _topic_out(run: Path, ev: set[str], item: dict[str, Any]) -> bool:
    """①選題＝topic 正本或庫 lifecycle（無 K02）。"""
    if _part_live(run, "topic/CURRENT.md", min_bytes=20):
        return True
    lc = item.get("lifecycle") if isinstance(item.get("lifecycle"), dict) else {}
    pl = lc.get("topic_payload") if isinstance(lc.get("topic_payload"), dict) else {}
    if pl.get("k01_at") or pl.get("studio_title"):
        return True
    return run.is_dir()


def _narration_out(
    run: Path, item: dict[str, Any] | None = None, ev: set[str] | None = None
) -> bool:
    _ = item, ev
    if _part_live(run, "audio/narration_v2_hormone.txt", min_bytes=40):
        return True
    return _has_narration(run)


def _portrait_stage_pass(
    run: Path, item: dict[str, Any], ev: set[str]
) -> bool:
    _ = item, ev
    return _portrait_out(run)


def _portrait_out(run: Path) -> bool:
    """③畫面元素＝本集 portrait 或 assets/storyboard_refs 分鏡疊圖（屬本工作）。"""
    return _res_custom_pass(run)


def _stage_io(
    key: str,
    run: Path,
    item: dict[str, Any],
    ev: set[str],
    *,
    in_publish: bool = False,
    in_produce: bool = False,
) -> tuple[bool, bool, str, str]:
    """(前置已滿, 本工序成功, 前態 A, 後態 B)。"""
    yt = effective_youtube(item)
    vid = str(yt.get("video_id") or "").strip()
    a, b = STEP_AB.get(key, ("", ""))
    if key == "topic":
        if not run.is_dir():
            return True, False, a, b
        ok = _topic_out(run, ev, item)
        return True, ok, a, b
    if key == "narration":
        ok = _narration_out(run, item, ev)
        return True, ok, a, b
    if key == "produce":
        ok = _video_pass(run)
        return True, ok, a, b
    if key in ("portrait", "record_audio", "record_video"):
        ok = {
            "portrait": _portrait_stage_pass(run, item, ev),
            "record_audio": _audio_pass(run),
            "record_video": _video_pass(run),
        }[key]
        return True, ok, a, b
    if key == "publish":
        ok = bool(vid)
        return _video_pass(run), ok, a, b
    if key == "thumb":
        if not vid:
            return False, False, a, b
        ts = str(yt.get("thumb_status") or "")
        if ts in ("human_pass", "verified", "uploaded", "api_set"):
            return True, True, a, b
        return True, False, a, b
    if key == "ops":
        if not vid:
            return False, False, a, b
        return True, True, a, b
    return False, False, a, b


def _build_stage_cells(
    item: dict[str, Any],
    ev: set[str],
    run: Path,
    *,
    in_publish: bool = False,
    in_produce: bool = False,
    track: str = "wip",
) -> tuple[list[StepCell], str, int]:
    """格態：依 run 檔實情；各格可手改覆寫（覆寫自動 archive）。"""
    cells: list[StepCell] = []
    next_cmd = "—"
    ios: list[tuple[bool, bool, str, str]] = []
    for key, label, pick in STEPS:
        ios.append(
            _stage_io(
                key, run, item, ev, in_publish=in_publish, in_produce=in_produce
            )
        )

    if str(item.get("stage") or "") == "blocked":
        err = str(item.get("last_error") or "blocked")
        for i, (key, label, pick) in enumerate(STEPS):
            if i == 0:
                cells.append(StepCell(key, label, pick, "block", err))
            else:
                cells.append(StepCell(key, label, pick, "skip", ""))
        return cells, "解 blocked", -1

    ops_i = STEP_KEYS.index("ops")
    vid = str(effective_youtube(item).get("video_id") or "").strip()
    dead_v = bool(vid) and _is_dead(item)
    on_air = bool(vid) and not _is_dead(item)

    cur = -1
    if not dead_v and not on_air:
        for i, (key, _label, _pick) in enumerate(STEPS):
            if key in LIFECYCLE_CUR_SKIP:
                continue
            prereq, out, _a, _b = ios[i]
            if prereq and not out:
                cur = i
                break

    for i, (key, label, pick) in enumerate(STEPS):
        prereq, out, state_a, state_b = ios[i]
        if dead_v and key not in ("thumb",) and i < ops_i:
            if key == "ops":
                cells.append(StepCell(key, label, pick, "pass", "已結束"))
                continue
            cells.append(StepCell(key, label, pick, "pass", state_b))
            continue
        if on_air and key not in LIFECYCLE_CUR_SKIP and i < ops_i:
            cells.append(StepCell(key, label, pick, "pass", state_b))
            continue
        if key == "thumb":
            if not vid:
                cells.append(StepCell(key, label, pick, "skip", ""))
                continue
            if out:
                cells.append(StepCell(key, label, pick, "pass", state_b))
            else:
                cells.append(StepCell(key, label, pick, "skip", "待封面"))
            continue
        if key == "ops":
            if not vid:
                cells.append(StepCell(key, label, pick, "skip", ""))
                continue
            _ok, detail, st = _ops_state(item)
            ch_lbl = _ops_channel_short_label(item)
            if ch_lbl:
                detail = f"{detail}｜{ch_lbl}" if detail else ch_lbl
            cells.append(StepCell(key, label, pick, st, detail))
            continue
        if not prereq:
            cells.append(StepCell(key, label, pick, "skip", ""))
            continue
        if out:
            cells.append(StepCell(key, label, pick, "pass", state_b))
            continue
        if key == "produce" and _produce_part_exists(run):
            cells.append(StepCell(key, label, pick, "pass", "正本可改"))
            continue
        if key != "produce" and _part_file_exists(run, key):
            cells.append(StepCell(key, label, pick, "pass", "正本可改"))
            continue
        if i == cur:
            cells.append(StepCell(key, label, pick, "todo", state_a))
            next_cmd = _next_cmd_for(key, run, ev, state_a)
            continue
        cells.append(StepCell(key, label, pick, "skip", ""))

    if cur < 0 and on_air:
        cur = ops_i

    lit_i = -1
    return cells, next_cmd, lit_i


def _build_row(
    slug: str,
    item: dict[str, Any],
    ev: set[str],
    ev_notes: list[str],
    ev_hosts: list[str],
    *,
    in_produce: bool,
    in_publish: bool,
    track: str,
) -> dict[str, Any]:
    run = run_dir(slug)
    stage = str(item.get("stage") or "—")
    day, day_sort, day_group, day_full = _episode_stamp(slug, item)
    yt = effective_youtube(item)
    vid = str(yt.get("video_id") or "").strip()
    title, title_tip = _lifecycle_row_title(item, slug, vid=vid, run=run)
    topic_rank, topic_recommend = _topic_rank_meta(item)
    # ①–⑦ kit：全軌道＋各格皆可掛動作
    topic_kit = None
    narration_kit = None
    produce_kit = None
    if track in ACTION_KIT_TRACKS:
        topic_kit = _build_topic_kit(
            slug,
            item,
            topic_rank=topic_rank,
            topic_recommend=topic_recommend,
            run=run,
        )
        has_narr_file = _has_narration(run) or bool(
            str(item.get("narration_uri") or "").strip()
        )
        narration_kit = _build_narration_kit(
            slug, item, run, has_narration=has_narr_file or _has_narration(run)
        )
        produce_kit = _build_produce_kit(
            slug,
            item,
            run,
            has_tts=_has_tts_mp3(run),
            in_queue=in_produce if track == "wip" else False,
            in_publish=in_publish if track == "wip" else False,
        )
    cells, next_cmd, lit_i = _build_stage_cells(
        item,
        ev,
        run,
        in_publish=in_publish,
        in_produce=in_produce,
        track=track,
    )
    ops_channel_label = _ops_channel_short_label(item) if vid else ""
    slug_day = _slug_calendar_day(slug) or day_group
    lane, lane_tip, lane_sort = _manufacture_lane(item, ev, ev_notes)
    hb_disp, hb_tip, hb_sort = _host_bywhom_display(
        slug, item, lane, lane_tip, ev_hosts, ev_notes
    )
    return {
        "slug": slug,
        "slug_day": slug_day,
        "day": day,
        "day_sort": day_sort,
        "day_group": day_group,
        "day_full": day_full,
        "title": title,
        "title_tip": title_tip,
        "manufacture_lane": lane,
        "manufacture_tip": lane_tip,
        "manufacture_sort": lane_sort,
        "host_bywhom_label": hb_disp,
        "host_bywhom_tip": hb_tip,
        "host_bywhom_sort": hb_sort,
        "topic_rank": topic_rank,
        "topic_recommend": topic_recommend,
        "topic_kit": topic_kit,
        "narration_kit": narration_kit,
        "produce_kit": produce_kit,
        "ops_channel_label": ops_channel_label,
        "stage": stage,
        "lifecycle_badge": _lifecycle_badge(cells),
        "lit_step": lit_i,
        "produce_q": in_produce,
        "publish_q": in_publish,
        "track": track,
        "next_cmd": next_cmd,
        "steps": cells,
        "wip_locked_public": _wip_locked_public(item),
        "active_video_id": vid,
        "upload_history_entries": _upload_history_entries_from_goods(run),
    }


def _next_cmd_for(key: str, run: Path, ev: set[str], wait_txt: str) -> str:
    if key == "topic":
        return "—"
    if key == "narration":
        if not _narration_out(run):
            return "影片寫文稿"
        return "—"
    if key == "produce":
        if not _video_pass(run):
            return NEXT_CMD.get("produce", "影片製片")
        return "—"
    return NEXT_CMD.get(key, "—")


def _goods_run_on_disk(slug: str, item: dict[str, Any]) -> bool:
    """O25 列以 goods 樹為準：無 run 目錄＝不列（任何軌道；庫孤兒只計數）。"""
    return episode_run_dir(slug, item).is_dir()


def _sync_discard_from_goods_for_report(cat: dict[str, Any]) -> None:
    """列在製前：有 run 樹者一律單向 goods→DB 廢棄鏡像。"""
    items = cat.get("items") if isinstance(cat.get("items"), dict) else {}
    try:
        from flash_product_discard import sync_discard_from_goods  # noqa: WPS433
    except Exception:
        return
    for slug, it in items.items():
        if not isinstance(it, dict):
            continue
        run = episode_run_dir(slug, it)
        if run.is_dir():
            sync_discard_from_goods(slug, run)


def build_report() -> dict[str, Any]:
    cat = load_catalog()
    _sync_discard_from_goods_for_report(cat)
    cat = load_catalog()
    slugs, track_map = _candidate_slugs(cat)
    _prefetch_youtube_channel_authors(slugs)
    evmap, evnotes, evhosts = _load_event_tail(set(slugs))
    pq: set[str] = set()
    pub: set[str] = set()
    rows = []
    wip_n = 0
    catalog_orphan_n = 0
    for slug in slugs:
        tr = track_map.get(slug, "wip")
        item = get_item(slug) or {}
        # 硬｜goods 正本才列：近線／下架庫列無樹＝假貨，不進表（DB≠閘門／≠列表正本）
        if not _goods_run_on_disk(slug, item):
            catalog_orphan_n += 1
            continue
        if tr == "wip":
            wip_n += 1
        rows.append(
            _build_row(
                slug,
                item,
                evmap.get(slug, set()),
                evnotes.get(slug, []),
                evhosts.get(slug, []),
                in_produce=slug in pq,
                in_publish=slug in pub,
                track=tr,
            )
        )
    return {
        "schema": "worldlens.flash_lifecycle/v1",
        "updated_at": cat.get("updated_at"),
        "report_path": FLASH_LIFECYCLE_REL,
        "n": len(rows),
        "wip_n": wip_n,
        "catalog_orphan_n": catalog_orphan_n,
        "recent_n": sum(1 for r in rows if r.get("track") == "recent"),
        "offline_n": sum(1 for r in rows if r.get("track") == "offline"),
        "produce_queue_n": 0,
        "publish_queue_n": 0,
        "rows": rows,
    }


def _default_order(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    wip = [r for r in rows if r.get("track") == "wip"]
    rec = [r for r in rows if r.get("track") == "recent"]
    off = [r for r in rows if r.get("track") == "offline"]
    key = lambda r: (r.get("day_sort") or "", r.get("slug") or "")
    wip.sort(key=lambda r: (r.get("day_sort") or "", r.get("topic_rank") or 99))
    wip.sort(key=lambda r: r.get("day_sort") or "", reverse=True)
    rec.sort(key=key, reverse=True)
    off.sort(key=key, reverse=True)
    return wip + rec + off


PRODUCE_BTN_STEPS = frozenset({"produce", "publish"})


def _prod_grp(label: str) -> str:
    return (
        f'<span class="prod-grp" title="{html.escape(label, quote=True)}">'
        f"{html.escape(label)}</span>"
    )


def _mtime_short_from_canon(canon_rel: str) -> str:
    rel = str(canon_rel or "").strip().replace("\\", "/")
    if not rel:
        return ""
    p = OUT / rel
    if not p.is_file():
        return ""
    try:
        ts = datetime.fromtimestamp(p.stat().st_mtime, tz=_TPE or timezone.utc)
        return ts.strftime("%m-%d %H:%M")
    except OSError:
        return ""


def _size_kb_from_canon(canon_rel: str) -> int | None:
    rel = str(canon_rel or "").strip().replace("\\", "/")
    if not rel:
        return None
    p = OUT / rel
    if not p.is_file():
        return None
    try:
        return max(1, int(round(p.stat().st_size / 1024)))
    except OSError:
        return None


def _compose_shots_meta_map(run: Path) -> dict[int, dict[str, Any]]:
    meta: dict[int, dict[str, Any]] = {}
    compose_p = run / "deliver" / "storyboard_compose.v1.json"
    if compose_p.is_file():
        try:
            raw = json.loads(compose_p.read_text(encoding="utf-8"))
            for sh in raw.get("shots") or []:
                if not isinstance(sh, dict):
                    continue
                sid = int(sh.get("id") or 0)
                if sid < 1:
                    continue
                meta[sid] = {
                    "name": str(sh.get("name") or "").strip(),
                    "duration_sec": sh.get("duration_sec"),
                }
        except (OSError, json.JSONDecodeError, ValueError, TypeError):
            pass
    # 件包補缺號＋覆蓋鏡名（件包優先｜整檔落後時禁鎖死舊名）
    for sid in _piece_shot_ids(run):
        row = meta.setdefault(sid, {})
        piece_c = run / "deliver" / "shot_pieces" / f"shot_{sid:02d}" / "compose.json"
        title_p = run / "deliver" / "shot_pieces" / f"shot_{sid:02d}" / "title.txt"
        name = ""
        if piece_c.is_file():
            try:
                pc = json.loads(piece_c.read_text(encoding="utf-8"))
                for sh in pc.get("shots") or []:
                    if isinstance(sh, dict) and int(sh.get("id") or 0) == sid:
                        name = str(sh.get("name") or "").strip()
                        break
                if not name:
                    name = str(pc.get("name") or "").strip()
            except (OSError, json.JSONDecodeError, ValueError, TypeError):
                name = ""
        if not name and title_p.is_file():
            try:
                name = title_p.read_text(encoding="utf-8", errors="replace").strip().splitlines()[0]
            except OSError:
                name = ""
        if name:
            row["name"] = name
    manifest_p = run / "deliver" / "storyboard_shots" / "compose_shots_manifest.json"
    if manifest_p.is_file():
        try:
            raw = json.loads(manifest_p.read_text(encoding="utf-8"))
            for sh in raw.get("shots") or []:
                if not isinstance(sh, dict):
                    continue
                sid = int(sh.get("id") or 0)
                if sid < 1:
                    continue
                row = meta.setdefault(sid, {})
                if sh.get("name"):
                    row["name"] = str(sh.get("name") or "").strip()
                if sh.get("duration_sec") is not None:
                    row["duration_sec"] = sh.get("duration_sec")
                if sh.get("status"):
                    row["video_status"] = str(sh.get("status") or "").strip()
                if sh.get("audio_t0") is not None:
                    row["audio_t0"] = sh.get("audio_t0")
        except (OSError, json.JSONDecodeError, ValueError, TypeError):
            pass
    return meta


def _shot_narration_map(run: Path) -> dict[int, dict[str, Any]]:
    """各鏡旁白摘錄（UI）。正路＝deliver/shot_pieces/shot_NN/narration.txt；否則 memo chunk。"""
    from flash_shot_pieces import (  # noqa: WPS433
        piece_editor_rels,
        piece_memo_preview,
        piece_compose_preview,
        piece_narration_excerpt,
        piece_narration_path,
        piece_shot_pictures,
        piece_video_inputs,
        read_shot_yt_title_desc,
    )
    from make_yt_video import find_narration, parse_chunks  # noqa: WPS433
    from week_memo_video import shot_chunk_spans_from_memo  # noqa: WPS433

    slug = run.name
    # 列鏡禁鎖死整檔 compose｜件包優先
    shot_ids = _ui_shot_ids(run)
    if not shot_ids:
        return {}

    out: dict[int, dict[str, Any]] = {}
    for sid in shot_ids:
        if piece_narration_path(run, sid):
            rels = piece_editor_rels(slug, sid)
            yt = read_shot_yt_title_desc(run, sid)
            out[sid] = {
                "source": "shot_piece",
                "excerpt": piece_narration_excerpt(run, sid),
                "memo_preview": piece_memo_preview(run, sid),
                "compose_preview": piece_compose_preview(run, sid),
                "shot_pictures": piece_shot_pictures(run, sid, slug=slug),
                "video_inputs": piece_video_inputs(run, sid, slug=slug),
                "shot_yt_title": yt.get("title") or "",
                "shot_yt_desc": yt.get("desc") or "",
                "yt_title_rel": yt.get("title_rel")
                or rels.get("title")
                or "",
                "yt_desc_rel": yt.get("desc_rel") or rels.get("desc") or "",
                "yt_title_desc_rel": yt.get("title_rel")
                or rels.get("title")
                or rels.get("yt_title_desc")
                or "",
                "narration_piece_rel": rels["narration"],
                "memo_piece_rel": rels["memo"],
                "compose_piece_rel": rels["compose"],
                "res_piece_rel": rels["res"],
            }
    if len(out) == len(shot_ids):
        return out

    memo = run / "deliver" / "storyboard_memo_v14.md"
    narr = find_narration(run)
    if not narr or not memo.is_file():
        return out
    chunks = parse_chunks(narr)
    if not chunks:
        return out
    spans = shot_chunk_spans_from_memo(memo, chunks, len(shot_ids))
    if not spans or len(spans) != len(shot_ids):
        return out
    narr_rel = ""
    if OUT in narr.parents:
        narr_rel = _out_rel(narr)
    for i, span in enumerate(spans):
        sid = shot_ids[i]
        if sid in out:
            continue
        c0, c1 = span
        lines = [chunks[j][0] for j in range(c0, min(c1, len(chunks)))]
        text = "\n".join(lines).strip()
        excerpt = text if len(text) <= 320 else text[:317] + "…"
        out[sid] = {
            "source": "memo_chunk",
            "chunk_span": [c0, c1],
            "excerpt": excerpt,
            "narration_full_rel": narr_rel,
        }
    return out


def _pick_shot_frame(
    frames: list[dict[str, Any]], shot_id: int
) -> dict[str, Any] | None:
    """同鏡多檔時：shot_NN.png > .jpg > 其他 shot_NN_*。"""
    nn = f"{shot_id:02d}"
    exact: list[dict[str, Any]] = []
    alts: list[dict[str, Any]] = []
    for row in frames:
        if not isinstance(row, dict):
            continue
        name = str(row.get("name") or "")
        stem = Path(name).stem.lower()
        if stem == f"shot_{nn}":
            exact.append(row)
        elif stem.startswith(f"shot_{nn}_") or str(row.get("id") or "") == str(
            shot_id
        ):
            alts.append(row)
    pool = exact or alts
    if not pool:
        return None

    def _rank(r: dict[str, Any]) -> tuple[int, str]:
        name = str(r.get("name") or "").lower()
        if name.endswith(".png"):
            return (0, name)
        if name.endswith(".webp"):
            return (1, name)
        if name.endswith(".jpg") or name.endswith(".jpeg"):
            return (2, name)
        return (3, name)

    return sorted(pool, key=_rank)[0]


def _memo_plate_preview(slug: str, shot_id: int, *, limit: int = 2800) -> str:
    """尚無 layout 時：從本鏡 memo 抽標題／對應講稿摘要（禁顯示假 openart 空句）。"""
    nn = f"{shot_id:02d}"
    memo_p = (
        OUT / "goods" / "week" / slug / "deliver" / "shot_pieces" / f"shot_{nn}" / "memo.md"
    )
    if not memo_p.is_file():
        return ""
    text = memo_p.read_text(encoding="utf-8", errors="replace")
    title = ""
    m = re.search(r"^##\s*分鏡\s*\d+\s*｜\s*(.+?)(?:（|\(|$)", text, re.M)
    if m:
        title = m.group(1).strip()
    narr_lines: list[str] = []
    mode = False
    for line in text.splitlines():
        if re.match(r"^\s*-\s*\*\*對應講稿\*\*\s*：", line):
            mode = True
            tail = re.sub(r"^\s*-\s*\*\*對應講稿\*\*\s*：\s*", "", line).strip()
            if tail:
                narr_lines.append(tail)
            continue
        if mode:
            if re.match(r"^\s*-\s*\*\*", line) or line.startswith("##"):
                break
            s = line.strip()
            if s:
                narr_lines.append(s)
            elif narr_lines:
                break
    lines = [f"title: {title or f'分鏡 {shot_id}'}"]
    if narr_lines:
        lines.append("對應講稿：")
        for n in narr_lines[:6]:
            lines.append(f"  - {n}")
    lines.append("（尚無 plate_layout｜按 L38 製圖）")
    body = "\n".join(lines).strip()
    if limit > 0 and len(body) > limit:
        return body[: limit - 1] + "…"
    return body


def _plate_layout_preview(slug: str, shot_id: int, *, limit: int = 2800) -> str:
    """本鏡 plate_layout 摘要（優先）；無則 memo 摘要；最後才舊 openart.md。"""
    nn = f"{shot_id:02d}"
    layout_p = (
        OUT
        / "goods"
        / "week"
        / slug
        / "deliver"
        / "shot_pieces"
        / f"shot_{nn}"
        / "plate_layout.v1.json"
    )
    if layout_p.is_file() and layout_p.stat().st_size > 20:
        try:
            raw = json.loads(layout_p.read_text(encoding="utf-8", errors="replace"))
            if isinstance(raw, dict):
                lines = [f"title: {raw.get('title') or '—'}", "bullets:"]
                for b in (raw.get("bullets") or [])[:5]:
                    lines.append(f"  - {b}")
                chart = raw.get("chart") if isinstance(raw.get("chart"), dict) else {}
                lines.append(f"chart: {chart.get('kind') or '—'}")
                for it in (chart.get("items") or [])[:6]:
                    if isinstance(it, dict):
                        lines.append(
                            f"  · {it.get('label') or '—'} "
                            f"({it.get('value')}) {it.get('note') or ''}".rstrip()
                        )
                foot = str(raw.get("footer") or "").strip()
                if foot:
                    lines.append(f"footer: {foot}")
                text = "\n".join(lines).strip()
                if limit > 0 and len(text) > limit:
                    return text[: limit - 1] + "…"
                return text or "（layout 空）"
        except (OSError, json.JSONDecodeError, TypeError):
            pass
    memo_prev = _memo_plate_preview(slug, shot_id, limit=limit)
    if memo_prev:
        return memo_prev
    return _openart_batch_preview(slug, shot_id, limit=limit)


def _openart_batch_preview(slug: str, shot_id: int, *, limit: int = 2800) -> str:
    """相容舊 openart.md／batch 正文預覽。"""
    candidates = (
        f"goods/week/{slug}/deliver/shot_pieces/shot_{shot_id:02d}/openart.md",
        f"goods/week/{slug}/deliver/storyboard_openart_batches/batch_{shot_id:02d}.md",
    )
    p = next((OUT / r for r in candidates if (OUT / r).is_file()), None)
    if p is None:
        return ""
    body_lines: list[str] = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.strip().startswith("#"):
            continue
        s = line.strip()
        if s:
            body_lines.append(s)
    text = "\n".join(body_lines).strip()
    if limit > 0 and len(text) > limit:
        return text[: limit - 1] + "…"
    return text


def _plate_cli_for_shot(slug: str, shot_id: int) -> tuple[str, str, str]:
    """回傳 (vertex_cli, layout_rel, render_cli)。"""
    nn = f"{shot_id:02d}"
    layout_rel = (
        f"goods/week/{slug}/deliver/shot_pieces/shot_{nn}/plate_layout.v1.json"
    )
    return (
        cli_l38_plates(slug, shot=shot_id),
        layout_rel,
        cli_plate_render(slug, shot_id),
    )


def _enrich_flow_shots(run: Path, slug: str, kit: dict[str, Any]) -> list[dict[str, Any]]:
    from flash_shot_pieces import (  # noqa: WPS433
        piece_compose_preview,
        piece_dir,
        piece_plate_path,
        piece_shot_pictures,
        piece_video_inputs,
    )
    from week_compose_keywords_render import resolve_keywords_shot_mp4  # noqa: WPS433
    from week_gsearch_public_prompt import (  # noqa: WPS433
        build_google_search_ai_prompt,
        google_search_ai_prompt_basename,
        resolve_google_search_ai_prompt_file,
    )

    product_title = str(kit.get("title") or kit.get("studio_title") or "").strip()
    audio_by: dict[int, dict[str, Any]] = {}
    for sh in kit.get("audio_shots") or []:
        if isinstance(sh, dict):
            sid = int(sh.get("id") or 0)
            if sid > 0:
                audio_by[sid] = sh
    video_by: dict[int, dict[str, Any]] = {}
    for sh in kit.get("video_shots") or []:
        if isinstance(sh, dict):
            sid = int(sh.get("id") or 0)
            if sid > 0:
                video_by[sid] = sh
    compose_meta = _compose_shots_meta_map(run) if run.is_dir() else {}
    narr_map = _shot_narration_map(run) if run.is_dir() else {}
    goods_rel = str(kit.get("run_rel") or run_rel(slug)).strip()
    frame_rows = [
        x for x in (kit.get("storyboard_frames") or []) if isinstance(x, dict)
    ]
    rows: list[dict[str, Any]] = []
    for base in _kit_flow_shots(kit):
        sid = int(base.get("id") or 0)
        if sid < 1:
            continue
        a = audio_by.get(sid) or {}
        v = video_by.get(sid) or {}
        cm = compose_meta.get(sid) or {}
        audio_rel = str(a.get("relpath") or "").strip()
        video_rel = str(v.get("relpath") or "").strip()
        fr = _pick_shot_frame(frame_rows, sid) or {}
        frame_rel = str(fr.get("canon_rel") or "").strip()
        frame_href = str(fr.get("href") or "").strip()
        frame_name = str(fr.get("name") or "").strip()
        # 正路 plate＝shot_pieces；舊 storyboard_frames 僅相容
        plate_p = piece_plate_path(run, sid) if run.is_dir() else None
        if plate_p is not None and plate_p.is_file() and OUT in plate_p.parents:
            frame_rel = _out_rel(plate_p)
            frame_href = _canon_media_href(frame_rel)
            frame_name = plate_p.name
        elif frame_rel:
            if not (OUT / frame_rel).is_file():
                frame_rel = ""
                frame_href = ""
                frame_name = ""
            elif not frame_href:
                frame_href = _canon_media_href(frame_rel)
        has_frame = bool(frame_rel) and (OUT / frame_rel).is_file()
        dur = v.get("duration_sec")
        if dur is None:
            dur = cm.get("duration_sec")
        try:
            dur_f = float(dur) if dur is not None else None
        except (TypeError, ValueError):
            dur_f = None
        span = a.get("chunk_span")
        nm = narr_map.get(sid) or {}
        if not span and nm.get("chunk_span"):
            span = nm.get("chunk_span")
        nn = f"{sid:02d}"
        expect_plate = f"{goods_rel}/deliver/shot_pieces/shot_{nn}/plate.png"
        layout_ok = (
            (piece_dir(run, sid) / "plate_layout.v1.json").is_file()
            if run.is_dir()
            else False
        )
        kw_mp4 = resolve_keywords_shot_mp4(run, sid) if run.is_dir() else None
        has_kw_mp4 = bool(
            kw_mp4 and kw_mp4.is_file() and kw_mp4.stat().st_size > 500
        )
        kw_rel = _out_rel(kw_mp4) if has_kw_mp4 and kw_mp4 else ""
        rows.append(
            {
                **base,
                "name": str(base.get("name") or cm.get("name") or "").strip(),
                "narration_excerpt": str(nm.get("excerpt") or "").strip(),
                "memo_piece_preview": str(nm.get("memo_preview") or "").strip(),
                "compose_piece_preview": (
                    str(nm.get("compose_preview") or "").strip()
                    or (
                        piece_compose_preview(run, sid) if run.is_dir() else ""
                    )
                ),
                "video_inputs": (
                    nm.get("video_inputs")
                    if isinstance(nm.get("video_inputs"), dict)
                    else (
                        piece_video_inputs(run, sid, slug=slug)
                        if run.is_dir()
                        else {}
                    )
                ),
                "shot_pictures": (
                    nm.get("shot_pictures")
                    if isinstance(nm.get("shot_pictures"), list)
                    else (
                        piece_shot_pictures(run, sid, slug=slug)
                        if run.is_dir()
                        else []
                    )
                ),
                "shot_yt_title": str(nm.get("shot_yt_title") or "").strip(),
                "shot_yt_desc": str(nm.get("shot_yt_desc") or "").strip(),
                "yt_title_rel": str(nm.get("yt_title_rel") or "").strip(),
                "yt_desc_rel": str(nm.get("yt_desc_rel") or "").strip(),
                "yt_title_desc_rel": str(nm.get("yt_title_desc_rel") or "").strip(),
                "narration_source": str(nm.get("source") or "").strip(),
                "narration_piece_rel": str(nm.get("narration_piece_rel") or "").strip(),
                "memo_piece_rel": str(nm.get("memo_piece_rel") or "").strip(),
                "compose_piece_rel": str(nm.get("compose_piece_rel") or "").strip(),
                "res_piece_rel": str(nm.get("res_piece_rel") or "").strip(),
                "narration_hormone_rel": str(nm.get("narration_full_rel") or "").strip(),
                "narration_mp3_rel": f"{goods_rel}/deliver/shot_pieces/shot_{nn}/audio.mp3",
                "narration_mp4_rel": f"{goods_rel}/deliver/shot_pieces/shot_{nn}/movie.mp4",
                "audio_relpath": audio_rel
                or f"{goods_rel}/deliver/shot_pieces/shot_{nn}/audio.mp3",
                "video_relpath": video_rel
                or f"{goods_rel}/deliver/shot_pieces/shot_{nn}/movie.mp4",
                "frame_relpath": frame_rel if has_frame else expect_plate,
                "frame_href": frame_href if has_frame else "",
                "frame_name": frame_name,
                "has_frame": has_frame,
                "audio_mtime": _mtime_short_from_canon(audio_rel),
                "video_mtime": _mtime_short_from_canon(video_rel),
                "frame_mtime": _mtime_short_from_canon(frame_rel if has_frame else ""),
                "audio_kb": _size_kb_from_canon(audio_rel),
                "video_kb": _size_kb_from_canon(video_rel),
                "duration_sec": dur_f,
                "chunk_span": span,
                "video_status": str(
                    v.get("status") or cm.get("video_status") or ""
                ).strip(),
                "cli_audio": cli_week_shot_audio(slug, "--render-shot", str(sid)),
                "cli_video": cli_week_capcut(slug, "--render-shot", str(sid)),
                "cli_keywords": cli_week_keywords_render(slug, "--shot", str(sid)),
                "has_plate_layout": layout_ok,
                "has_keywords_mp4": has_kw_mp4,
                "keywords_video_relpath": kw_rel,
                **(
                    lambda pl: {
                        "cli_plates": pl[0],
                        "cli_plate_render": pl[2],
                        "plate_layout_rel": pl[1],
                        "plate_layout_preview": _plate_layout_preview(slug, sid),
                        # 舊鍵相容（前端／腳本若仍讀 openart）
                        "cli_openart": pl[0],
                        "openart_batch_rel": pl[1],
                        "openart_batch_preview": _plate_layout_preview(slug, sid),
                    }
                )(_plate_cli_for_shot(slug, sid)),
                **(
                    lambda g, disk: {
                        "google_search_ai_rel": (
                            str(disk.get("rel") or "").strip()
                            if disk.get("has_file")
                            else (
                                g.get("rel")
                                or (
                                    f"{goods_rel}/deliver/shot_pieces/shot_{nn}/"
                                    f"{google_search_ai_prompt_basename(sid)}"
                                )
                            )
                        ),
                        "google_search_ai_basename": (
                            str(disk.get("basename") or "").strip()
                            if disk.get("has_file")
                            else (
                                g.get("basename")
                                or google_search_ai_prompt_basename(sid)
                            )
                        ),
                        "has_google_search_ai_prompt": bool(disk.get("has_file")),
                        "google_search_ai_mtime": _mtime_short_from_canon(
                            str(disk.get("rel") or "")
                        )
                        if disk.get("has_file")
                        else "",
                        "cli_gsearch_public": (
                            f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_gsearch_public_prompt.py '
                            f'--run goods/week/{slug} --shot {sid} --write'
                        ),
                    }
                )(
                    (
                        build_google_search_ai_prompt(
                            run, sid, product_title=product_title
                        )
                        if run.is_dir()
                        else {}
                    ),
                    resolve_google_search_ai_prompt_file(run, sid)
                    if run.is_dir()
                    else {},
                ),
            }
        )
    return rows


def _kit_flow_shots(kit: dict[str, Any]) -> list[dict[str, Any]]:
    """件包／compose／已產 audio·video 聯集列鏡（禁被整檔 compose 卡死）。"""
    audio_by: dict[int, dict[str, Any]] = {}
    for sh in kit.get("audio_shots") or []:
        if not isinstance(sh, dict):
            continue
        sid = int(sh.get("id") or 0)
        if sid > 0:
            audio_by[sid] = sh
    video_by: dict[int, dict[str, Any]] = {}
    for sh in kit.get("video_shots") or []:
        if not isinstance(sh, dict):
            continue
        sid = int(sh.get("id") or 0)
        if sid > 0:
            video_by[sid] = sh

    def _ids_from(key: str) -> list[int]:
        out: list[int] = []
        for sid in kit.get(key) or []:
            try:
                n = int(sid)
            except (TypeError, ValueError):
                continue
            if n > 0:
                out.append(n)
        return out

    ids = sorted(
        set(_ids_from("ui_shot_ids"))
        | set(_ids_from("piece_shot_ids"))
        | set(_ids_from("compose_shot_ids"))
        | set(audio_by)
        | set(video_by)
    )
    rows: list[dict[str, Any]] = []
    for sid in ids:
        a = audio_by.get(sid) or {}
        v = video_by.get(sid) or {}
        name = str(a.get("name") or v.get("name") or "").strip()
        has_mp3 = bool(str(a.get("relpath") or "").strip())
        has_mp4 = bool(str(v.get("relpath") or "").strip())
        rows.append(
            {
                "id": sid,
                "name": name,
                "has_mp3": has_mp3,
                "has_mp4": has_mp4,
            }
        )
    return rows


def _shot_flow_stat_line(sh: dict[str, Any]) -> tuple[str, str]:
    bits: list[str] = []
    if sh.get("has_frame"):
        f = "🖼●"
        if sh.get("frame_mtime"):
            f += "@" + str(sh["frame_mtime"])
        bits.append(f)
    else:
        bits.append("🖼○")
    if sh.get("has_mp3"):
        a = "🎤●"
        if sh.get("audio_kb"):
            a += f"{int(sh['audio_kb'])}K"
        if sh.get("audio_mtime"):
            a += "@" + str(sh["audio_mtime"])
    else:
        a = "🎤○"
    bits.append(a)
    if sh.get("has_mp4"):
        v = "🎬●"
        dur = sh.get("duration_sec")
        if dur is not None:
            v += f"{float(dur):.0f}s"
        elif sh.get("video_kb"):
            v += f"{int(sh['video_kb'])}K"
        if sh.get("video_mtime"):
            v += "@" + str(sh["video_mtime"])
    else:
        v = "🎬○"
        dur = sh.get("duration_sec")
        if dur is not None:
            v += f"目標{float(dur):.0f}s"
    bits.append(v)
    st = str(sh.get("video_status") or "").strip()
    if st and st not in ("ok", "done"):
        bits.append(f"⚑{st}")
    span = sh.get("chunk_span")
    if isinstance(span, (list, tuple)) and len(span) == 2:
        bits.append(f"c{span[0]}–{span[1]}")
    line = " ".join(bits)
    tip = line + "｜@＝最後修改時間（確認重做有無寫入）"
    return line, tip


def _normalize_out_rel(rel: str) -> str:
    """絕對／symlink 實樹路徑 → OUT 相對（goods/week/…）。"""
    r = (rel or "").strip().replace("\\", "/")
    if not r:
        return ""
    if r.startswith("goods/") or r.startswith("ops/"):
        return r
    if r.startswith("/goods/") or r.startswith("/ops/"):
        return r.lstrip("/")
    marker = "/goods/week/"
    if marker in r:
        return "goods/week/" + r.split(marker, 1)[1]
    marker2 = "/week/"
    if marker2 in r and "/goods-week/" in r:
        return "goods/week/" + r.split(marker2, 1)[1]
    return r


def _prod_src_link(
    rel: str,
    label: str,
    *,
    title: str = "",
    browser: bool = True,
) -> str:
    """來源檔連結。browser=True→/goods/… 可開瀏覽；False→href=# 只開編輯（點名路徑）。"""
    r = _normalize_out_rel(rel)
    if not r:
        return (
            f'<span class="prod-shot-src-miss" title="尚無來源">'
            f"{html.escape(label)}</span>"
        )
    tip = title or f"開 {r}"
    show = (label or r).strip() or r
    href = "#"
    if browser and (r.startswith("goods/") or r.startswith("ops/")):
        href = f"/{r}"
    return (
        f'<a class="lc-io-link prod-shot-src-link" href="{html.escape(href, quote=True)}" '
        f'data-rel="{html.escape(r, quote=True)}" '
        f'title="{html.escape(tip, quote=True)}">{html.escape(show)}</a>'
    )


def _prod_shot_lane(src_label: str, src_html: str, btns: list[str]) -> str:
    """一列＝來源標＋來源鏈＋相關動作（口播貼旁白／製圖貼 openart…）。"""
    return (
        f'<div class="prod-shot-lane">'
        f'<span class="prod-shot-src-lab">{html.escape(src_label)}</span>'
        f'<span class="prod-shot-src">{src_html}</span>'
        f'<div class="prod-shot-btns">{"".join(btns)}</div>'
        f"</div>"
    )


def _canon_media_href(rel: str) -> str:
    r = (rel or "").strip().replace("\\", "/").lstrip("/")
    return f"/{r}" if r else ""


def _produce_shots_sync_banner(kit: dict[str, Any]) -> str:
    """compose≠件包時明示繞過｜禁靜默卡死。"""
    hint = str(kit.get("compose_piece_hint") or "").strip()
    mismatch = bool(kit.get("compose_piece_mismatch"))
    if not mismatch and not hint:
        return ""
    piece_n = len(kit.get("piece_shot_ids") or [])
    compose_n = len(kit.get("compose_shot_ids") or [])
    cli = str(kit.get("cli_shot_pieces_assemble") or "").strip()
    tip = hint or (
        f"⚠ 鏡表不同步：shot_pieces＝{piece_n}｜整檔 compose＝{compose_n}。"
        "UI 已按件包列鏡；非整檔鎖死。"
    )
    bits = [
        f'<div class="prod-shot-sync-warn" role="status" title="'
        + html.escape(tip, quote=True)
        + '">',
        f"<strong>{html.escape(tip)}</strong>",
        "<div class=\"prod-shot-sync-bypass\">繞過："
        "繼續用下方逐鏡操作（讀 shot_pieces）｜"
        "要整檔跟上＝跑 assemble（覆寫前 archive）</div>",
    ]
    if cli:
        bits.append(
            f'<div class="prod-shot-sync-cli"><code>{html.escape(cli)}</code></div>'
        )
        bits.append(
            _prod_tbtn(
                "shot-pieces-assemble",
                "t-cmd",
                "補整檔compose（assemble）",
                "件包→重組 storyboard_compose.v1.json｜提示繞過非整檔閘門",
            )
        )
    bits.append("</div>")
    return "".join(bits)


def _produce_shots_flow_html(kit: dict[str, Any], *, wip_locked: bool = False) -> str:
    """逐鏡卡片：旁白／圖／影音頁內直出（少彈層）。"""
    shots = kit.get("flow_shots") or _kit_flow_shots(kit)
    banner = _produce_shots_sync_banner(kit)
    if not shots:
        empty_tip = str(kit.get("compose_piece_hint") or "").strip() or (
            "尚無鏡表｜先有 deliver/shot_pieces/shot_NN/ 或 compose；"
            "禁因整檔缺鏡就拒列件包"
        )
        return (
            banner
            + f'<span class="prod-shot-empty" title="{html.escape(empty_tip, quote=True)}">'
            f"（{html.escape(empty_tip)}）</span>"
        )
    parts: list[str] = [banner]
    for sh in shots:
        sid = int(sh.get("id") or 0)
        if sid < 1:
            continue
        nn = f"{sid:02d}"
        name = str(sh.get("name") or "").strip()
        disp_name = name if len(name) <= 40 else name[:38] + "…"
        stat_line, stat_tip = _shot_flow_stat_line(sh)
        head = (
            f'<span class="prod-shot-num" title="鏡 {nn}">{nn}</span>'
            f'<span class="prod-shot-name" title="{html.escape(name or stat_tip, quote=True)}">'
            f"{html.escape(disp_name or '—')}</span>"
            f'<span class="prod-shot-st" title="{html.escape(stat_tip, quote=True)}">'
            f"{html.escape(stat_line)}</span>"
        )
        need_mp3_for_video = not bool(sh.get("has_mp3"))
        goods = str(kit.get("run_rel") or "").strip()
        narr_rel = str(sh.get("narration_piece_rel") or "").strip()
        oa_rel = str(sh.get("openart_batch_rel") or "").strip()
        if not narr_rel and goods:
            narr_rel = f"{goods}/deliver/shot_pieces/shot_{nn}/narration.txt"
        if not oa_rel and goods:
            oa_rel = f"{goods}/deliver/shot_pieces/shot_{nn}/openart.md"
        narr_txt = (
            str(sh.get("narration_excerpt") or "").strip()
            or str(sh.get("memo_piece_preview") or "").strip()
            or "（尚無旁白摘錄）"
        )
        oa_prev = str(sh.get("openart_batch_preview") or "").strip() or "（尚無 openart 句）"
        frame_href = str(sh.get("frame_href") or "").strip()
        if not frame_href:
            frame_href = _canon_media_href(str(sh.get("frame_relpath") or ""))
        audio_rel = str(sh.get("audio_relpath") or "").strip()
        video_rel = str(sh.get("video_relpath") or "").strip()
        audio_href = _canon_media_href(audio_rel) if sh.get("has_mp3") else ""
        kw_rel = str(sh.get("keywords_video_relpath") or "").strip()
        if not kw_rel and goods:
            kw_rel = f"{goods}/deliver/phase1_keywords_shots/keywords_shot_{nn}.mp4"
        if sh.get("has_keywords_mp4") and kw_rel and (OUT / kw_rel).is_file():
            video_href = _canon_media_href(kw_rel)
            video_rel = kw_rel
        else:
            video_href = _canon_media_href(video_rel) if sh.get("has_mp4") else ""
        title_bit = str(sh.get("shot_yt_title") or "").strip()
        desc_bit = str(sh.get("shot_yt_desc") or "").strip()
        title_rel = str(sh.get("yt_title_rel") or "").strip()
        desc_rel = str(sh.get("yt_desc_rel") or "").strip()
        if not title_rel and goods:
            title_rel = f"{goods}/deliver/shot_pieces/shot_{nn}/title.txt"
        if not desc_rel and goods:
            desc_rel = f"{goods}/deliver/shot_pieces/shot_{nn}/desc.txt"
        # 標題／說明分開（手傳 Studio｜路徑鏈開編輯｜說明全文｜禁複製鈕／禁瀏覽 txt）
        title_rel = _normalize_out_rel(title_rel)
        desc_rel = _normalize_out_rel(desc_rel)
        title_show = html.escape(title_bit) if title_bit else "（尚無）"
        desc_show = html.escape(desc_bit) if desc_bit else "（尚無）"
        title_path_link = _prod_src_link(
            title_rel,
            title_rel or "title.txt",
            title=f"鏡 {nn} 開編輯 title.txt",
            browser=False,
        )
        desc_path_link = _prod_src_link(
            desc_rel,
            desc_rel or "desc.txt",
            title=f"鏡 {nn} 開編輯 desc.txt",
            browser=False,
        )
        title_html = (
            f'<div class="prod-shot-yt">'
            f'<div class="prod-shot-yt-block" data-yt-field="title">'
            f'<div class="prod-shot-yt-h">標題 {title_path_link}</div>'
            f'<div class="prod-shot-yt-title">{title_show}</div></div>'
            f'<div class="prod-shot-yt-block" data-yt-field="desc">'
            f'<div class="prod-shot-yt-h">說明 {desc_path_link}</div>'
            f'<pre class="prod-shot-yt-desc">{desc_show}</pre></div></div>'
        )
        # 製圖欄＝本鏡全部圖片（plate＋RES｜非只 OpenArt）
        pics = sh.get("shot_pictures") if isinstance(sh.get("shot_pictures"), list) else []
        pic_cards: list[str] = []
        for pic in pics:
            if not isinstance(pic, dict):
                continue
            label = str(pic.get("label") or pic.get("rid") or "img").strip()
            rel = str(pic.get("rel") or "").strip()
            href = str(pic.get("href") or "").strip()
            if not href and rel and not rel.startswith("http"):
                href = _canon_media_href(rel)
            kind = str(pic.get("kind") or "").strip()
            ok = bool(pic.get("ok") and href)
            link_bit = (
                _prod_src_link(rel, label, title=f"鏡 {nn} {label}")
                if rel and not rel.startswith("http")
                else f'<span class="prod-shot-pic-lab">{html.escape(label)}</span>'
            )
            if ok:
                pic_cards.append(
                    f'<figure class="prod-shot-pic" data-kind="{html.escape(kind, quote=True)}">'
                    f'<a class="prod-shot-frame-link" href="{html.escape(href, quote=True)}" '
                    f'target="_blank" rel="noopener">'
                    f'<img class="prod-shot-frame" src="{html.escape(href, quote=True)}" '
                    f'alt="{html.escape(label)}" loading="lazy"/></a>'
                    f'<figcaption>{link_bit}'
                    f'<span class="prod-shot-pic-kind">{html.escape(kind)}</span>'
                    f"</figcaption></figure>"
                )
            else:
                pic_cards.append(
                    f'<figure class="prod-shot-pic prod-shot-pic-miss">'
                    f'<div class="prod-shot-frame-miss">尚無 {html.escape(label)}</div>'
                    f'<figcaption>{link_bit}</figcaption></figure>'
                )
        if not pic_cards and sh.get("has_frame") and frame_href:
            pic_cards.append(
                f'<figure class="prod-shot-pic">'
                f'<a class="prod-shot-frame-link" href="{html.escape(frame_href, quote=True)}" '
                f'target="_blank" rel="noopener">'
                f'<img class="prod-shot-frame" src="{html.escape(frame_href, quote=True)}" '
                f'alt="鏡 {nn} plate" loading="lazy"/></a>'
                f"<figcaption>plate</figcaption></figure>"
            )
        frame_html = (
            f'<div class="prod-shot-pics">{"".join(pic_cards)}</div>'
            if pic_cards
            else '<div class="prod-shot-frame-miss">尚無圖片資源</div>'
        )
        if audio_href:
            audio_html = (
                f'<audio class="prod-shot-audio" controls preload="none" '
                f'src="{html.escape(audio_href, quote=True)}"></audio>'
            )
        else:
            audio_html = '<div class="prod-shot-media-miss">尚無口播 mp3</div>'
        if video_href:
            video_html = (
                f'<video class="prod-shot-video" controls preload="metadata" '
                f'src="{html.escape(video_href, quote=True)}"></video>'
            )
        else:
            video_html = (
                '<div class="prod-shot-media-miss">尚無 keywords_shot／movie.mp4</div>'
            )
        narr_btns = "".join(
            [
                _prod_tbtn(
                    "audio-shot",
                    "t-audio",
                    "①口播｜M01",
                    f"鏡 {nn}｜代號 M01｜TTS→audio.mp3｜Plan B 可手丟 mp3",
                    disabled=wip_locked,
                    wip_lock=wip_locked,
                    shot_id=sid,
                ),
            ]
        )
        layout_rel = str(sh.get("plate_layout_rel") or oa_rel or "").strip()
        if not layout_rel and goods:
            layout_rel = f"{goods}/deliver/shot_pieces/shot_{nn}/plate_layout.v1.json"
        batch_name = Path(layout_rel).name if layout_rel else "plate_layout.v1.json"
        oa_prev = str(
            sh.get("plate_layout_preview")
            or sh.get("openart_batch_preview")
            or oa_prev
            or ""
        ).strip()
        if not oa_prev or oa_prev in (
            "（尚無 openart 句）",
            "（尚無）",
            "（尚無 plate_layout｜按 L38 製圖）",
        ):
            oa_prev = _memo_plate_preview(
                str(kit.get("slug") or ""), sid
            ) or "（視覺說明見 memo｜M11 用此｜L38 可跳）"
        oa_outcome = (
            '<p class="lc-exec-hint lc-openart-outcome">'
            "<strong>會發生：</strong>L38（stages.plates）本機 $0：memo→plate_layout→透明 PNG（Pillow）｜"
            "可選 Vertex／OpenArt＝"
            f"<code>deliver/shot_pieces/shot_{nn}/plate.png</code>"
            "（分派＝write_ai stages.plates｜覆寫前 archive）</p>"
        )
        art_btns = "".join(
            [
                _prod_tbtn(
                    "plates-shot",
                    "t-portrait lc-openart-run-btn",
                    "L38 製圖",
                    f"鏡 {nn}｜代號 L38｜Vertex／OpenArt→plate.png",
                    disabled=wip_locked,
                    wip_lock=wip_locked,
                    shot_id=sid,
                ),
                _prod_tbtn(
                    "gsearch-public-shot",
                    "t-view",
                    "②Google圖搜",
                    f"鏡 {nn}｜產出外 AI prompt→Google Search AI 模式（禁代開 Google）",
                    disabled=False,
                    shot_id=sid,
                ),
            ]
        )
        need_plate_for_video = not bool(sh.get("has_frame"))
        video_dis = wip_locked or need_mp3_for_video or need_plate_for_video
        video_tip = (
            f"鏡 {nn}｜先有 plate.png"
            if need_plate_for_video
            else (
                f"鏡 {nn}｜先有 audio.mp3"
                if need_mp3_for_video
                else f"鏡 {nn}｜plate＋口播→movie.mp4（CapCut 底軌）"
            )
        )
        kw_dis = wip_locked or need_mp3_for_video
        kw_tip = (
            f"鏡 {nn}｜先有 audio.mp3"
            if need_mp3_for_video
            else f"鏡 {nn}｜audio.mp3＋compose.json→keywords"
        )
        video_btns = _prod_tbtn(
            "video-shot",
            "t-cmd",
            "③錄像｜M10",
            f"{video_tip}｜代號 M10｜$0 ffmpeg",
            disabled=video_dis,
            wip_lock=wip_locked,
            shot_id=sid,
        )
        keywords_btns = _prod_tbtn(
            "keywords-shot",
            "t-cmd",
            "關鍵字｜M11",
            f"{kw_tip}｜代號 M11｜$0 ffmpeg",
            disabled=kw_dis,
            wip_lock=wip_locked,
            shot_id=sid,
        )
        movie_btns = video_btns + keywords_btns
        compose_rel = str(sh.get("compose_piece_rel") or "").strip()
        if not compose_rel and goods:
            compose_rel = f"{goods}/deliver/shot_pieces/shot_{nn}/compose.json"
        vin = sh.get("video_inputs") if isinstance(sh.get("video_inputs"), dict) else {}
        req = vin.get("required") if isinstance(vin.get("required"), dict) else {}
        # 錄像輸入＝路徑連結（開檔／Finder｜禁大段文字清單）
        vin_bits: list[str] = []
        for key, label in (
            ("compose.json", "compose.json"),
            ("plate", "plate.png"),
            ("audio.mp3", "audio.mp3"),
            ("narration.txt", "narration.txt"),
        ):
            row = req.get(key) if isinstance(req.get(key), dict) else {}
            rel = str(row.get("rel") or "").strip()
            if not rel and goods:
                if key == "plate":
                    rel = f"{goods}/deliver/shot_pieces/shot_{nn}/plate.png"
                else:
                    rel = f"{goods}/deliver/shot_pieces/shot_{nn}/{label}"
            miss = not bool(row.get("ok")) if row else True
            if miss:
                vin_bits.append(
                    f'<span class="prod-shot-src-miss" title="MISS">{html.escape(label)}</span>'
                )
            else:
                vin_bits.append(
                    _prod_src_link(rel, label, title=f"鏡 {nn} {label}")
                )
        for ov in vin.get("overlays") or []:
            if not isinstance(ov, dict):
                continue
            rid = str(ov.get("rid") or "").strip() or "RES"
            rel = str(ov.get("rel") or "").strip()
            if not rel:
                continue
            if ov.get("ok"):
                vin_bits.append(_prod_src_link(rel, rid, title=f"鏡 {nn} {rid}"))
            else:
                vin_bits.append(
                    f'<span class="prod-shot-src-miss" title="MISS {html.escape(rel)}">'
                    f"{html.escape(rid)}</span>"
                )
        vin_links = (
            '<div class="prod-shot-vin-links">'
            '<span class="prod-shot-vin-lab">錄像輸入</span> '
            + " · ".join(vin_bits)
            + "</div>"
            if vin_bits
            else ""
        )
        art_col = (
            f'<section class="prod-shot-col prod-shot-art">'
            f'<div class="prod-shot-col-h">製圖 '
            f"{_prod_src_link(layout_rel, batch_name, title=f'鏡 {nn} layout')}</div>"
            f'<div class="lc-openart-inline">'
            f"{oa_outcome}"
            f'<div class="lc-openart-split">'
            f'<pre class="lc-openart-prompt-preview prod-shot-oa">'
            f"{html.escape(oa_prev)}</pre>"
            f'<div class="lc-openart-actions">'
            f"<strong>⓪｜L38 製圖</strong>"
            f"{frame_html}"
            f'<div class="prod-shot-btns">{art_btns}</div>'
            f"</div></div></div></section>"
        )
        parts.append(
            f'<div class="prod-shot-row prod-shot-card" data-shot-id="{sid}">'
            f'<div class="prod-shot-head">{head}</div>'
            f"{title_html}"
            f'<div class="prod-shot-body">'
            f'<section class="prod-shot-col">'
            f'<div class="prod-shot-col-h">旁白 '
            f"{_prod_src_link(narr_rel, '檔', title=f'鏡 {nn} narration')}</div>"
            f'<pre class="prod-shot-narr">{html.escape(narr_txt)}</pre>'
            f"{audio_html}"
            f'<div class="prod-shot-btns">{narr_btns}</div></section>'
            f"{art_col}"
            f'<section class="prod-shot-col prod-shot-movie">'
            f'<div class="prod-shot-col-h">成片 '
            f"{_prod_src_link(compose_rel, 'compose.json', title=f'鏡 {nn} compose')}</div>"
            f"{vin_links}"
            f"{video_html}"
            f'<div class="prod-shot-btns">{movie_btns}</div></section>'
            f"</div></div>"
        )
    return "".join(parts)


def _prod_tbtn(
    act: str,
    cls: str,
    label: str,
    title: str,
    *,
    disabled: bool = False,
    wip_lock: bool = False,
    narr_act: str = "",
    shot_id: int | None = None,
) -> str:
    tip = title
    if disabled and wip_lock:
        tip = f"已 public 上片｜禁覆寫｜{title}"
    dis = " disabled" if disabled else ""
    aria = ' aria-disabled="true"' if disabled else ""
    shot_attr = f' data-shot-id="{int(shot_id)}"' if shot_id else ""
    data = (
        f'data-narr-act="{html.escape(narr_act, quote=True)}"'
        if narr_act
        else f'data-prod-act="{html.escape(act, quote=True)}"'
    )
    return (
        f'<button type="button" class="tbtn {cls}" {data}{shot_attr}{dis}{aria} '
        f'title="{html.escape(tip, quote=True)}">{html.escape(label)}</button>'
    )


def _produce_buttons_html(
    cell: StepCell,
    kit: dict[str, Any],
    *,
    compact: bool = False,
    wip_locked: bool = False,
) -> str:
    key = cell.key
    if compact:
        return ""
    if key == "produce":
        has_compose = bool(kit.get("has_storyboard_compose"))
        piece_ids = kit.get("piece_shot_ids") or []
        ui_ids = kit.get("ui_shot_ids") or kit.get("compose_shot_ids") or []
        flow_n = len(kit.get("flow_shots") or [])
        # 有件包／可列鏡 → 走逐鏡；禁因整檔 compose 缺／落後就掉進舊鏈卡死
        use_shot_lane = bool(
            has_compose or piece_ids or ui_ids or flow_n
        )
        bits: list[str] = [
            _prod_grp("⓪故事全景｜P04（Google）"),
            _prod_tbtn(
                "panorama-google-export",
                "t-manual-ai",
                "導出 Google 問法",
                "僅問法｜講稿另附 narration",
            ),
            _prod_tbtn(
                "panorama-google-upload",
                "t-cmd",
                "上傳結果圖",
                "→ deliver/outsource_media/（本輪一圖）",
            ),
            _prod_grp("①劇本・分鏡"),
            _prod_tbtn(
                "",
                "t-write",
                "P05 寫整檔分鏡",
                "P05｜Vertex／write_ai→整檔 memo＋compose（不拆鏡）",
                narr_act="memo_make",
            ),
            _prod_tbtn(
                "shot-pieces-export",
                "t-write",
                "L36 拆鏡",
                "L36｜flash_shot_pieces --export→shot_NN/memo＋compose",
                disabled=wip_locked,
                wip_lock=wip_locked,
            ),
            _prod_tbtn(
                "",
                "t-view",
                "開分鏡劇本",
                "編輯 storyboard_memo_v14.md",
                narr_act="memo_view",
            ),
            _prod_tbtn(
                "plates-all",
                "t-portrait",
                "L38 製全鏡插圖",
                "flash_plates_run｜stages.plates＝vertex／openart（先 P05／L36）",
                disabled=wip_locked,
                wip_lock=wip_locked,
            ),
            _prod_tbtn(
                "portrait-storyboard-frames",
                "t-view",
                "預覽 plates",
                "shot_pieces/shot_NN/plate.png 縮圖＋新分頁",
            ),
            _prod_tbtn(
                "manual_ai_p05",
                "t-manual-ai",
                "L35 外AI分鏡包",
                "L35｜匯出 P05_bundle.md 給 Gemini 等",
            ),
        ]
        if use_shot_lane:
            bits.extend(
                [
                    _prod_grp("②逐鏡｜旁白・口播・關鍵字"),
                    (
                        '<span class="prod-chain-hint" title="'
                        + html.escape(
                            kit.get("pipeline_chain_note") or "",
                            quote=True,
                        )
                        + '">進 workshop＝件齊｜①M01｜②M11 程式關鍵字｜CapCut 手剪｜M10 底軌選配</span>'
                    ),
                    _produce_shots_flow_html(kit, wip_locked=wip_locked),
                    _prod_grp("③正鏈｜全鏡批次"),
                    _prod_tbtn(
                        "audio-all",
                        "t-audio",
                        "①錄·全鏡口播",
                        "M01 --render-shots｜逐鏡 narration→audio.mp3",
                        disabled=wip_locked,
                        wip_lock=wip_locked,
                    ),
                    _prod_tbtn(
                        "keywords-all",
                        "t-cmd",
                        "②渲·全鏡關鍵字",
                        "M11 --all-shots｜每鏡 mp3＋compose.json",
                        disabled=wip_locked,
                        wip_lock=wip_locked,
                    ),
                    _prod_grp("④併軌・試聽"),
                    _prod_tbtn(
                        "audio-merge",
                        "t-cmd",
                        "併成口播軌",
                        "可選｜shot mp3→ep_auto｜試聽用｜YT 不靠此",
                        disabled=wip_locked,
                        wip_lock=wip_locked,
                    ),
                    _prod_tbtn(
                        "capcut-merge",
                        "t-cmd",
                        "併keywords_full_shots",
                        "deliver/phase1_keywords_shots/keywords_shot_* → keywords_full_shots.mp4（相容 output_phase1）",
                        disabled=wip_locked,
                        wip_lock=wip_locked,
                    ),
                    _prod_grp("選配｜CapCut／底軌／L38"),
                    _prod_tbtn(
                        "capcut-all",
                        "t-cmd",
                        "渲·全鏡底軌",
                        "M10 --render-shots｜plate＋口播→movie.mp4",
                        disabled=wip_locked,
                        wip_lock=wip_locked,
                    ),
                    _prod_tbtn(
                        "audio-listen",
                        "t-view",
                        "試聽",
                        "各鏡 shot mp3＋可選 ep_auto 整軌",
                    ),
                    _prod_tbtn(
                        "video-view",
                        "t-view",
                        "試看",
                        "M11 併片長片＋yt_upload＋各鏡 keywords_shot",
                    ),
                    _prod_tbtn(
                        "yt-desc",
                        "t-view",
                        "核對標題說明",
                        "編輯 deliver/yt_title_desc.txt",
                    ),
                ]
            )
        else:
            bits.extend(
                [
                    _prod_grp("②無分鏡舊鏈"),
                    _prod_tbtn(
                        "audio-make",
                        "t-audio",
                        "整集TTS口播",
                        "無 compose：run_episode --audio-only",
                        disabled=wip_locked,
                        wip_lock=wip_locked,
                    ),
                    _prod_tbtn(
                        "produce-chain",
                        "t-audio",
                        "整集一鍵出片",
                        "M00｜口播→影片一次（匯報｜無頭像鏈）",
                        disabled=wip_locked,
                        wip_lock=wip_locked,
                    ),
                    _prod_tbtn(
                        "audio-listen",
                        "t-view",
                        "試聽口播",
                        "ep_auto_1p2x.mp3",
                    ),
                    _prod_tbtn(
                        "video-view",
                        "t-view",
                        "試看影片",
                        "yt_upload.mp4",
                    ),
                    _prod_tbtn(
                        "yt-desc",
                        "t-view",
                        "核對標題說明",
                        "yt_title_desc.txt",
                    ),
                ]
            )
        return "".join(bits)
    if key == "publish":
        force_ok = bool(kit.get("force_reupload_allowed"))
        return "".join(
            [
                _prod_tbtn(
                    "mp4-view",
                    "t-view",
                    "試看要上傳的片",
                    "deliver/yt_upload.mp4",
                ),
                _prod_tbtn(
                    "yt-desc",
                    "t-view",
                    "改Studio文案",
                    "標題＋說明正本",
                ),
                _prod_tbtn(
                    "manual-publish",
                    "t-cmd",
                    "上傳YouTube",
                    "M02｜或交發佈 cron",
                    disabled=wip_locked,
                    wip_lock=wip_locked,
                ),
                _prod_tbtn(
                    "force-publish",
                    "t-cmd",
                    "重傳YT",
                    "M02 --force-reupload｜先按「刪片」或覆蓋舊收據",
                    disabled=not force_ok,
                ),
            ]
        )
    return ""


def _thumb_buttons_html() -> str:
    return "".join(
        [
            _prod_tbtn(
                "thumb-make",
                "t-portrait",
                "上傳YT封面",
                "M03｜Studio 縮圖 API",
            ),
            _prod_tbtn(
                "thumb-view",
                "t-view",
                "預覽封面圖",
                "deliver 正本／YouTube",
            ),
            _prod_tbtn(
                "thumb-batch",
                "t-cmd",
                "批量對齊封面",
                "M09｜多集標題封面",
            ),
        ]
    )


_MD_TABLE_SEP_RE = re.compile(r"^\s*\|(?:\s*:?-+:?\s*\|)+\s*$")


def _inline_md_light(s: str) -> str:
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    return s.replace("&lt;br&gt;", "<br>")


def _markdown_doc_html(text: str) -> str:
    """K01 選題表等：Markdown 表格→HTML（不顯示 |---| 原文）。"""
    lines = text.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if "|" in line and i + 1 < len(lines) and _MD_TABLE_SEP_RE.match(lines[i + 1]):
            headers = [c.strip() for c in line.strip().strip("|").split("|")]
            i += 2
            rows: list[list[str]] = []
            while i < len(lines):
                ln = lines[i]
                st = ln.strip()
                if not st or "|" not in st:
                    break
                if st.startswith("#"):
                    break
                if _MD_TABLE_SEP_RE.match(st):
                    i += 1
                    continue
                rows.append([c.strip() for c in st.strip("|").split("|")])
                i += 1
            out.append('<div class="lc-ws-table-wrap"><table class="lc-ws-k01-table">')
            if headers:
                out.append("<thead><tr>")
                for h in headers:
                    out.append(f"<th>{_inline_md_light(h)}</th>")
                out.append("</tr></thead>")
            out.append("<tbody>")
            for row in rows:
                if not row:
                    continue
                out.append("<tr>")
                for j, cell in enumerate(row):
                    cls = "lc-ws-k01-field" if j == 0 and len(row) >= 2 else ""
                    cattr = f' class="{cls}"' if cls else ""
                    out.append(f"<td{cattr}>{_inline_md_light(cell)}</td>")
                out.append("</tr>")
            out.append("</tbody></table></div>")
            continue
        st = line.strip()
        if st:
            if st.startswith("#"):
                out.append(
                    f'<p class="lc-ws-md-h">{_inline_md_light(st.lstrip("#").strip())}</p>'
                )
            elif st.startswith("- "):
                out.append(f'<p class="lc-ws-md-li">{_inline_md_light(st[2:].strip())}</p>')
            else:
                out.append(f'<p class="lc-ws-md-p">{_inline_md_light(st)}</p>')
        i += 1
    return "\n".join(out)


def _doc_body_html(text: str) -> str:
    if _MD_TABLE_SEP_RE.search(text) or "| 欄位 |" in text:
        inner = _markdown_doc_html(text)
        return f'<div class="lc-ws-doc-body lc-ws-doc-rich">{inner}</div>'
    return f'<pre class="lc-ws-doc-body">{html.escape(text)}</pre>'


def _topic_knife_html(knife: str) -> str:
    marker = "【選題正本 topic/CURRENT.md】\n"
    if marker not in knife:
        return f'<pre class="lc-ws-doc-body">{html.escape(knife)}</pre>'
    head, rest = knife.split(marker, 1)
    tail = ""
    cut = rest.find("\n\n【")
    if cut >= 0:
        current, tail = rest[:cut], rest[cut + 2 :]
    else:
        current = rest
    parts = [f'<pre class="lc-knife-head">{html.escape(head.strip())}</pre>']
    parts.append(_doc_body_html(current.strip()))
    if tail.strip():
        parts.append(f'<pre class="lc-knife-tail">{html.escape(tail.strip())}</pre>')
    return "\n".join(parts)


def _ws_doc_block(lab: str, path: str, body: str, *, empty: str) -> str:
    text = (body or "").strip() or empty
    path = (path or "").strip()
    path_html = ""
    if path:
        path_esc = html.escape(path, quote=True)
        path_html = (
            f'<a class="lc-ws-doc-path lc-io-link" href="#" data-rel="{path_esc}" '
            f'title="手改此檔（O25 編輯器）">{html.escape(path)}</a>'
        )
    body_html = _doc_body_html(text) if text and text != empty else (
        f'<pre class="lc-ws-doc-body">{html.escape(text)}</pre>'
    )
    return (
        f'<div class="lc-ws-meta-block">'
        f'<div class="lc-ws-doc-head"><span class="lab">{html.escape(lab)}</span>'
        f"{path_html}</div>"
        f"{body_html}</div>"
    )


def _workshop_head_title(kit: dict[str, Any]) -> str:
    """未上載：goods 大標優先；禁 week_yt 草稿「新集」蓋過 CURRENT。"""
    disp = str(kit.get("display_title") or kit.get("title") or "").strip()
    yt = str(kit.get("yt_studio_title") or "").strip()
    if disp:
        return disp
    if yt:
        try:
            from title_layout import is_k00_default_studio_title  # noqa: WPS433

            if not is_k00_default_studio_title(yt):
                return yt
        except Exception:
            if not yt.startswith("新集｜"):
                return yt
    return yt or "—"


def _workshop_chain_banner(kit: dict[str, Any]) -> str:
    """進 workshop＝件齊；明示只剩 M01／M11／併。"""
    n = len(kit.get("piece_shot_ids") or [])
    if n < 1:
        return (
            '<p class="prod-chain-hint prod-workshop-miss" role="status">'
            "件包未齊｜先 <strong>P05 分鏡</strong>＋<strong>L36 拆鏡</strong> 再進 workshop。</p>"
        )
    has_mp3 = bool(kit.get("has_tts"))
    step = "①M01 全鏡口播" if not has_mp3 else "M11 關鍵字 → 併軌"
    return (
        '<p class="prod-chain-hint prod-workshop-ready" role="status">'
        f"<strong>{n} 鏡件齊</strong>｜正鏈：<strong>P04 Google 全景圖</strong> → "
        "<strong>①M01</strong> → <strong>②M11</strong> → <strong>CapCut</strong>｜"
        f"下一步：<strong>{html.escape(step)}</strong>｜"
        "試聽＝下方播放器或【試聽】｜M10 底軌可跳</p>"
    )


def _workshop_ep_listen_html(kit: dict[str, Any]) -> str:
    """workshop 內嵌整軌試聽（ep_auto）；須 reports-http，禁 file:// fetch。"""
    slug = str(kit.get("slug") or "").strip()
    if not kit.get("has_tts"):
        return (
            '<div class="lc-ws-ep-listen lc-ws-ep-miss" data-ep-auto="0">'
            '<p class="lc-ws-ep-h"><span class="lab">整軌試聽</span>'
            '<span class="muted">（尚無 ep_auto｜④【併成口播軌】後此處可播）</span></p>'
            "</div>"
        )
    href = str(kit.get("tts_href") or "").strip()
    rel = str(kit.get("tts_relpath") or "").strip()
    if not rel and slug:
        rel = f"goods/week/{slug}/audio/ep_auto_1p2x.mp3"
    if not href and rel:
        p = rel.replace("\\", "/").lstrip("/")
        href = "/" + p if p.startswith(("goods/", "ops/assets/")) else f"../{p}"
    if not href:
        return ""
    return (
        '<div class="lc-ws-ep-listen" data-ep-auto="1">'
        '<p class="lc-ws-ep-h"><span class="lab">整軌試聽</span>'
        f'<code class="lc-ws-ep-path">{html.escape(rel)}</code></p>'
        f'<audio class="lc-ws-ep-audio prod-shot-audio" controls preload="metadata" '
        f'src="{html.escape(href, quote=True)}"></audio>'
        "</div>"
    )


def _pano_zoom_figure(
    href: str, rel: str, alt: str, img_class: str, *, tab_href: str = ""
) -> str:
    if not href:
        return ""
    h = html.escape(href, quote=True)
    tab = html.escape((tab_href or href), quote=True)
    return (
        '<div class="lc-pano-zoom-wrap">'
        '<p class="lc-pano-zoom-hint muted">點圖放大｜'
        f'<a href="{tab}" target="_blank" rel="noopener">新分頁原圖</a></p>'
        f'<a class="lc-pano-zoom-link" href="{h}" data-pano-zoom="1">'
        f'<img class="{html.escape(img_class)} lc-pano-zoom-img" src="{h}" '
        f'alt="{html.escape(alt)}" loading="lazy"/></a>'
        f'<button type="button" class="tbtn t-view lc-pano-fs-btn" data-pano-href="{h}">'
        "全螢幕</button></div>"
    )


def _workshop_panorama_html(kit: dict[str, Any]) -> str:
    """P04｜Google 問法／上傳｜outsource_media 檔案列表（禁單圖大預覽）。"""
    slug = html.escape(str(kit.get("slug") or "").strip())
    om_dir = str(kit.get("outsource_media_dir_rel") or "").strip()
    if not om_dir and slug:
        om_dir = f"goods/week/{slug}/deliver/outsource_media"
    files = kit.get("outsource_media_files") or []
    prompts = kit.get("outsource_media_prompt_files") or []
    cap_hint = "上軌透明PNG→疊底軌M11（透出動態字）｜deliver/outsource_media"
    parts = [
        f'<div class="lc-ws-panorama" data-panorama="1" data-slug="{slug}">',
        '<p class="lc-ws-ep-h"><span class="lab">P04 故事全景（Google）</span>',
        f'<span class="muted">｜{html.escape(cap_hint)}</span></p>',
        '<p class="lc-ws-pano-actions">'
        '<button type="button" class="tbtn t-manual-ai" data-prod-act="panorama-google-export">'
        "導出 Google 問法</button> "
        '<button type="button" class="tbtn t-cmd" data-prod-act="panorama-google-upload">'
        "上傳結果圖</button>"
        '<input type="file" class="lc-pano-google-file hidden" '
        'accept="image/jpeg,image/png,image/webp,.pdf,application/pdf" />'
        "</p>",
        '<p class="muted">workshop 不預覽單圖｜問法／圖檔名皆自訂 → 下方列表或 Finder 開檔</p>',
    ]
    if om_dir:
        parts.append(
            '<p class="lc-ws-ep-path">目錄：'
            f'<a class="lc-io-link" href="#" data-rel="{html.escape(om_dir)}">'
            f"{html.escape(om_dir)}</a></p>"
        )

    def _outsource_list(rows: list[Any], empty_note: str) -> None:
        if not rows:
            parts.append(f'<p class="muted">{html.escape(empty_note)}</p>')
            return
        parts.append('<ul class="lc-ws-outsource-media-list">')
        for row in rows:
            if not isinstance(row, dict):
                continue
            rel = str(row.get("rel") or "").strip()
            name = html.escape(str(row.get("name") or rel.split("/")[-1] or "檔"))
            if not rel:
                continue
            parts.append(
                '<li><a class="lc-io-link" href="#" data-rel="'
                + html.escape(rel)
                + '">'
                + name
                + "</a></li>"
            )
        parts.append("</ul>")

    parts.append('<p class="lab muted">問法（.txt／.md）</p>')
    _outsource_list(
        prompts,
        "（尚無問法檔｜導出或手放 deliver/outsource_media/）",
    )
    parts.append('<p class="lab muted">圖／PDF</p>')
    _outsource_list(
        files,
        "（尚無圖｜每輪一圖 → 手放 deliver/outsource_media/）",
    )
    parts.append("</div>")
    return "".join(parts)


def _produce_workshop_meta_html(kit: dict[str, Any]) -> str:
    slug = str(kit.get("slug") or "").strip()
    video_title = _workshop_head_title(kit)
    list_title = str(kit.get("display_title") or kit.get("title") or "").strip()
    topic = str(kit.get("topic_preview") or "").strip()
    topic_path = str(kit.get("topic_preview_path") or "").strip()
    narr = str(kit.get("narration_preview") or "").strip()
    narr_path = str(
        kit.get("narration_preview_path") or kit.get("narration_hormone_rel") or ""
    ).strip()
    slug_e = html.escape(slug)
    extra_title = ""
    if list_title and list_title != video_title:
        extra_title = (
            f'<p class="lc-ws-list-title" title="列表標題">'
            f'<span class="lab">列表</span>{html.escape(list_title)}</p>'
        )
    return (
        '<div class="lc-prod-workshop-meta">'
        f"{extra_title}"
        '<div class="lc-ws-meta-line lc-ws-slug-line">'
        '<span class="lab">slug</span>'
        f'<code class="lc-ws-slug">{slug_e}</code></div>'
        + _ws_doc_block("選題", topic_path, topic, empty="（尚無選題正本）")
        + _ws_doc_block("講稿", narr_path, narr, empty="（尚無講稿正本）")
        + str(kit.get("upload_history_workshop_html") or "")
        + "</div>"
    )


def _produce_workshop_inner_html(
    slug_attr: str,
    btns_html: str,
    step_key: str,
    *,
    kit: dict[str, Any],
    wip_locked: bool,
    remake_mode: bool = False,
) -> str:
    """製片 workshop 內層（獨立頁／fragment｜禁再嵌進 LIFECYCLE 表列）。"""
    wip_attr = ' data-wip-locked="1"' if wip_locked else ""
    remake_attr = ' data-remake-on="1"' if remake_mode else ""
    meta_html = _produce_workshop_meta_html(kit)
    video_title = _workshop_head_title(kit)
    return (
        f'<div class="lc-prod-workshop" data-workshop-slug="{slug_attr}">'
        f'<div class="lc-prod-workshop-head">'
        f'<div class="lc-prod-workshop-titles">'
        f'<strong class="lc-prod-workshop-title">製片workshop</strong>'
        f'<p class="lc-ws-video-title">{html.escape(video_title)}</p></div>'
        f'<a class="tbtn t-cmd t-prod-workshop-back" href="{html.escape(FLASH_LIFECYCLE.name, quote=True)}" '
        f'title="回 week Maker">← week Maker</a>'
        f"</div>"
        f"{meta_html}"
        f"{_workshop_chain_banner(kit)}"
        f"{_workshop_panorama_html(kit)}"
        f"{_workshop_ep_listen_html(kit)}"
        f'<div class="prod-ctl" data-slug="{slug_attr}" '
        f'data-step-key="{html.escape(step_key)}"{wip_attr}{remake_attr}>'
        f'<div class="prod-btns prod-stack prod-flow">{btns_html}</div>'
        f"</div></div>"
    )


def _row_tr(
    row: dict[str, Any],
    *,
    step_headers: int,
    workshops_out: dict[str, str] | None = None,
) -> str:
    ncol = 3 + len(row.get("steps") or STEPS)
    trk = row.get("track") or "wip"
    tr_cls = {
        "recent": "recent",
        "offline": "offline",
        "wip": "wip",
    }.get(trk, "wip")
    step_sort_attrs: list[str] = []
    for i, cell in enumerate(row["steps"]):
        sn = STEP_NO.get(cell.key, i + 1)
        rk = _STEP_SORT_RANK.get(cell.state, 9)
        step_sort_attrs.append(f'data-sort-step{sn}="{rk:02d}"')
    parts = [
        f'<tr class="lc-row {tr_cls}" data-track="{html.escape(str(row.get("track") or ""))}"'
        f' data-day="{html.escape(str(row.get("day") or ""))}"'
        f' data-day-group="{html.escape(str(row.get("day_group") or ""))}"'
        f' data-slug-day="{html.escape(str(row.get("slug_day") or ""))}"'
        f' data-sort-day="{html.escape(str(row.get("day_sort") or ""))}"'
        f' data-sort-title="{html.escape(str(row.get("title") or "").lower())}"'
        f' data-sort-slug="{html.escape(str(row.get("slug") or ""))}"'
        f' data-sort-lane="{html.escape(str(row.get("host_bywhom_sort") or row.get("manufacture_sort") or "50"))}"'
        f' {" ".join(step_sort_attrs)}>',
        f'<td class="day col-narrow" title="{html.escape(str(row.get("day_full") or row.get("day") or ""), quote=True)}">'
        f"{html.escape(str(row.get('day') or '—'))}</td>",
        f'<td class="title col-narrow" title="{html.escape(str(row.get("title_tip") or ""), quote=True)}">'
        f"{_title_cell_html(row)}</td>",
    ]
    slug_attr_early = html.escape(str(row.get("slug") or ""))
    produce_kit_row = row.get("produce_kit") or {}
    imp_ok = bool(produce_kit_row.get("import_allowed"))
    imp_block = str(produce_kit_row.get("import_block_reason") or "")
    imp_tip = (
        "外 AI（Gemini）產物匯入｜覆寫前自動 archive 舊版"
        if imp_ok
        else (imp_block or "不可匯入")
    )
    if produce_kit_row:
        dis = "" if imp_ok else " disabled"
        aria = "" if imp_ok else ' aria-disabled="true"'
        d_ok = bool(produce_kit_row.get("discard_allowed"))
        d_br = str(produce_kit_row.get("discard_block_reason") or "")
        d_dis = "" if d_ok else " disabled"
        d_aria = "" if d_ok else ' aria-disabled="true"'
        d_tip = (
            "廢棄正本＝_PRODUCT_DISCARDED.md｜單向 goods→DB（頂欄全庫同步）"
            if d_ok
            else d_br
        )
        wip_pub = bool(row.get("wip_locked_public"))
        remake_on = bool(produce_kit_row.get("remake_mode"))
        remake_on_tip = (
            "重製中｜可重跑逐鏡 mp3／mp4（deliver/remake.on）"
            if remake_on
            else (
                "public 上片後｜寫 deliver/remake.on 解鎖 M01／M11"
                if wip_pub
                else "未 public 上片｜工序本未鎖"
            )
        )
        remake_off_tip = (
            "鎖回｜寫 deliver/remake.off 禁覆寫 mp3／mp4"
            if remake_on
            else "尚非重製模式"
        )
        r_on_dis = "" if (wip_pub and not remake_on) else " disabled"
        r_on_aria = "" if (wip_pub and not remake_on) else ' aria-disabled="true"'
        r_off_dis = "" if remake_on else " disabled"
        r_off_aria = "" if remake_on else ' aria-disabled="true"'
        sr_ok = bool(produce_kit_row.get("studio_reupload_allowed"))
        sr_vid = str(produce_kit_row.get("studio_reupload_video_id") or "")
        sr_tip = (
            f"Studio 已刪片｜登記 deleted＋清庫 id｜參考 id={sr_vid}"
            if sr_ok
            else "無已知 video_id（或已廢）"
        )
        sr_dis = "" if sr_ok else " disabled"
        sr_aria = "" if sr_ok else ' aria-disabled="true"'
        parts.append(
            f'<td class="import-lane col-narrow" title="{html.escape(imp_tip, quote=True)}">'
            f'<div class="import-ctl" data-slug="{slug_attr_early}">'
            f'<button type="button" class="tbtn t-import" data-import-slug="{slug_attr_early}"'
            f'{dis}{aria} title="{html.escape(imp_tip, quote=True)}">匯入</button>'
            f'<button type="button" class="tbtn t-studio-del" data-studio-del-slug="{slug_attr_early}"'
            f' data-studio-vid="{html.escape(sr_vid, quote=True)}"'
            f' title="{html.escape(sr_tip, quote=True)}"{sr_dis}{sr_aria}>刪片</button>'
            f'<button type="button" class="tbtn t-remake" data-remake-slug="{slug_attr_early}"'
            f' data-remake-mode="on" title="{html.escape(remake_on_tip, quote=True)}"'
            f"{r_on_dis}{r_on_aria}>重製</button>"
            f'<button type="button" class="tbtn t-remake-lock" data-remake-slug="{slug_attr_early}"'
            f' data-remake-mode="off" title="{html.escape(remake_off_tip, quote=True)}"'
            f"{r_off_dis}{r_off_aria}>鎖</button>"
            f'<button type="button" class="tbtn t-discard" data-discard-slug="{slug_attr_early}"'
            f' title="{html.escape(d_tip, quote=True)}"{d_dis}{d_aria}>廢</button>'
            f"</div></td>"
        )
    else:
        parts.append('<td class="import-lane col-narrow">—</td>')
    lit_i = int(row.get("lit_step") if row.get("lit_step") is not None else 0)
    wip_locked_public = bool(row.get("wip_locked_public"))
    remake_mode = bool((row.get("produce_kit") or {}).get("remake_mode"))
    produce_wip_locked = wip_locked_public and not remake_mode
    wip_locked = wip_locked_public
    lock_tip = (
        "重製模式｜可覆寫 mp3／mp4"
        if (wip_locked_public and remake_mode)
        else "已 public 上片｜禁覆寫工序"
    )
    lock_dis = " disabled" if wip_locked else ""
    lock_aria = ' aria-disabled="true"' if wip_locked else ""
    # Py3.9：禁 f-string 運算式內反斜線；屬性字串先算好
    prod_wip_attr = ' data-wip-locked="1"' if produce_wip_locked else ""
    prod_remake_attr = ' data-remake-on="1"' if remake_mode else ""
    wip_attr = ' data-wip-locked="1"' if wip_locked else ""
    for i, cell in enumerate(row["steps"]):
        tip = html.escape(
            f"{cell.pick} {cell.label}｜{cell.detail or cell.state}",
            quote=True,
        )
        cls = cell.state
        if cell.key == "ops" and cls in ("live", "priv", "pass"):
            cls = f"ops {cls}"
        lit = ""
        step_n = STEP_NO.get(cell.key, i + 1)
        produce_kit = row.get("produce_kit") or {
            "slug": row.get("slug") or "",
            "title": row.get("title") or row.get("slug") or "",
        }
        has_topic_btns = cell.key == "topic"
        has_narr_btns = cell.key == "narration"
        has_prod_btns = cell.key in PRODUCE_BTN_STEPS
        has_thumb_btns = cell.key == "thumb"
        if has_topic_btns:
            extra = " topic-review"
        elif has_narr_btns:
            extra = " narr-review"
        elif has_prod_btns or has_thumb_btns:
            extra = " prod-review"
        else:
            extra = ""
        slug_attr = html.escape(str(row.get("slug") or ""))
        if has_topic_btns:
            dot = html.escape(_cell_display(cell, lit=bool(lit)))
            body = (
                f'<div class="topic-ctl" data-slug="{slug_attr}"'
                f'{wip_attr}>'
                f'<span class="topic-dot" title="{tip}">{dot}</span>'
                '<div class="topic-btns">'
                f'<button type="button" class="tbtn t-topic" data-topic-act="k01"{lock_dis}{lock_aria} '
                f'title="{html.escape(lock_tip if wip_locked else "K01 無頭選題；亦可手改 topic/CURRENT.md", quote=True)}">自動選題</button>'
                '<button type="button" class="tbtn t-manual-ai" data-topic-act="manual_ai" '
                'title="匯出選題輸入包→外 AI→寫回 topic">外AI選題包</button>'
                '<button type="button" class="tbtn t-knife" data-topic-act="knife" '
                'title="O25 編輯 topic/CURRENT.md（儲存前 archive）">改選題檔</button>'
                "</div></div>"
            )
        elif has_narr_btns:
            dot = html.escape(_cell_display(cell, lit=bool(lit)))
            body = (
                f'<div class="narr-ctl" data-slug="{slug_attr}"'
                f'{wip_attr}>'
                f'<span class="narr-dot" title="{tip}">{dot}</span>'
                '<div class="narr-btns">'
                f'<button type="button" class="tbtn t-write" data-narr-act="write"{lock_dis}{lock_aria} '
                f'title="{html.escape(lock_tip if wip_locked else "K03 寫入 narration 意群稿", quote=True)}">AI寫講稿</button>'
                '<button type="button" class="tbtn t-manual-ai" data-narr-act="manual_ai" '
                'title="匯出 K03 包→外 AI→寫回 narration">外AI講稿包</button>'
                '<button type="button" class="tbtn t-view" data-narr-act="view" '
                'title="預覽 narration_v2_hormone.txt">預覽講稿</button>'
                '<button type="button" class="tbtn t-knife" data-narr-act="edit" '
                'title="手改 narration_v2_hormone.txt">改講稿</button>'
                "</div></div>"
            )
        elif has_thumb_btns:
            dot = html.escape(_cell_display(cell, lit=bool(lit)))
            btns = _thumb_buttons_html()
            body = (
                f'<div class="prod-ctl" data-slug="{slug_attr}" '
                f'data-step-key="{html.escape(cell.key)}">'
                f'<span class="prod-dot" title="{tip}">{dot}</span>'
                f'<div class="prod-btns prod-stack">{btns}</div></div>'
            )
        elif has_prod_btns and cell.key == "produce":
            dot = html.escape(_cell_display(cell, lit=bool(lit)))
            btns = _produce_buttons_html(cell, produce_kit, wip_locked=produce_wip_locked)
            body = (
                f'<div class="prod-ctl prod-ctl-compact" data-slug="{slug_attr}"'
                f'{prod_wip_attr}{prod_remake_attr}>'
                f'<span class="prod-dot" title="{tip}">{dot}</span>'
                f'<button type="button" class="tbtn t-cmd t-prod-workshop-open" '
                f'data-prod-workshop-open data-workshop-slug="{slug_attr}" '
                f'title="開獨立頁 WORKSHOP.html｜slug">製片workshop</button>'
                f"</div>"
            )
            if workshops_out is not None and slug_attr:
                workshops_out[slug_attr] = _produce_workshop_inner_html(
                    slug_attr,
                    btns,
                    cell.key,
                    kit=produce_kit,
                    wip_locked=produce_wip_locked,
                    remake_mode=remake_mode,
                )
        elif has_prod_btns:
            dot = html.escape(_cell_display(cell, lit=bool(lit)))
            btns = _produce_buttons_html(cell, produce_kit, wip_locked=produce_wip_locked)
            body = (
                f'<div class="prod-ctl" data-slug="{slug_attr}" '
                f'data-step-key="{html.escape(cell.key)}"'
                f'{prod_wip_attr}{prod_remake_attr}>'
                f'<span class="prod-dot" title="{tip}">{dot}</span>'
                f'<div class="prod-btns prod-stack">{btns}</div></div>'
            )
        elif cell.key == "ops" and row.get("ops_channel_label"):
            ch = html.escape(str(row["ops_channel_label"]))
            body = f'<span class="ops-ch" title="{tip}">{ch}</span>'
        else:
            body = html.escape(_cell_display(cell, lit=bool(lit)))
        col_extra = ""
        if cell.key == "produce":
            col_extra = " produce-col"
        elif cell.key == "publish":
            col_extra = " publish-col"
        elif cell.key == "thumb":
            col_extra = " thumb-col"
        parts.append(
            f'<td class="lc-step {cls}{lit}{extra}{col_extra}" data-step="{step_n}" title="{tip}">'
            f"{body}</td>"
        )
    parts.append("</tr>")
    return "".join(parts)


def _title_cell_html(row: dict[str, Any]) -> str:
    slug = str(row.get("slug") or "").strip()
    parts: list[str] = []
    if slug:
        parts.append(
            '<div class="lc-product-id" title="產品ID（一生不變）">'
            f"{html.escape(slug)}</div>"
        )
    title_bits: list[str] = []
    if row.get("topic_recommend"):
        title_bits.append(
            '<span class="topic-rec" title="本輪選題建議 #1（K01）">★1</span>'
        )
    elif row.get("topic_rank"):
        rk = int(row["topic_rank"])
        title_bits.append(
            f'<span class="topic-rank" title="候選 #{rk}">#{rk}</span>'
        )
    title_bits.append(html.escape(str(row.get("title") or "—")))
    parts.append(f'<div class="lc-product-title">{" ".join(title_bits)}</div>')
    uh_html = _upload_history_row_summary_html(
        row.get("upload_history_entries") or [],
        active_video_id=str(row.get("active_video_id") or ""),
    )
    if uh_html:
        parts.append(uh_html)
    return "".join(parts)


def _cell_display(cell: StepCell, *, lit: bool = False) -> str:
    """表頭已有工序短名；格內＝●／·／○／✗；⑨營運已上載＝頻道 label（見 _row_tr ops-ch）。"""
    st = cell.state
    if cell.key == "ops":
        if st in ("live", "priv", "pass"):
            return "●"
        if st == "lock":
            return "·"
        if st == "skip":
            return "·"
    if st == "block":
        return "✗"
    if st == "lock":
        return "—"
    if st in ("skip",):
        return "·"
    if st == "pass":
        return "●"
    if st == "todo":
        return "●" if lit else "·"
    return "?"


_TOPIC_MODAL_HTML = """
<div id="lc-panel" class="lc-panel hidden" role="dialog" aria-labelledby="lc-panel-title">
  <div class="lc-panel-backdrop" id="lc-panel-backdrop"></div>
  <div class="lc-panel-card">
    <button type="button" class="lc-panel-x" id="lc-panel-x" title="關閉">×</button>
    <h2 id="lc-panel-title"></h2>
    <div id="lc-panel-body" class="lc-panel-body"></div>
    <div id="lc-panel-cmds" class="lc-panel-cmds"></div>
    <p class="lc-panel-hint" id="lc-panel-hint">路徑藍字＝編輯（有 o25-exec）或瀏覽器開檔；無 sidecar＝終端跑 CLI、碟上改檔｜
    <a href="#lc-app-guide">應用說明</a> · <a href="#lc-flash-cmds">工序口令</a> ·
    <a href="#lc-o25-sidecar">本機服務</a></p>
  </div>
</div>
<div id="lc-pano-lightbox" class="lc-pano-lightbox hidden" role="dialog" aria-label="全景放大">
  <button type="button" class="lc-pano-lightbox-close" id="lc-pano-lightbox-close" title="關閉">×</button>
  <img class="lc-pano-lightbox-img" id="lc-pano-lightbox-img" src="" alt=""/>
</div>
<div id="lc-confirm" class="lc-confirm hidden" role="alertdialog" aria-labelledby="lc-confirm-title">
  <div class="lc-panel-backdrop" id="lc-confirm-backdrop"></div>
  <div class="lc-confirm-card">
    <h3 id="lc-confirm-title">確認</h3>
    <div id="lc-confirm-body" class="lc-confirm-body"></div>
    <div class="lc-confirm-actions">
      <button type="button" class="lc-confirm-cancel" id="lc-confirm-cancel">取消</button>
      <button type="button" class="lc-confirm-ok" id="lc-confirm-ok">確定執行</button>
    </div>
    <p class="lc-confirm-busy hidden" id="lc-confirm-busy">執行中…</p>
  </div>
</div>
<div id="lc-prompt-editor" class="lc-prompt-editor hidden" role="dialog" aria-labelledby="lc-prompt-title">
  <div class="lc-panel-backdrop" id="lc-prompt-backdrop"></div>
  <div class="lc-prompt-card">
    <button type="button" class="lc-panel-x" id="lc-prompt-x" title="關閉">×</button>
    <h2 id="lc-prompt-title">工序 prompt</h2>
    <p class="lc-prompt-meta" id="lc-prompt-meta"></p>
    <label class="lc-prompt-label" for="lc-prompt-part-select">分檔</label>
    <select id="lc-prompt-part-select" class="lc-prompt-select"></select>
    <textarea id="lc-prompt-text" class="lc-prompt-text" rows="14" spellcheck="false"></textarea>
    <pre id="lc-prompt-preview" class="lc-prompt-preview hidden"></pre>
    <div class="lc-prompt-actions">
      <button type="button" class="lc-prompt-btn" id="lc-prompt-preview-btn">預覽 CLI 輸出</button>
      <button type="button" class="lc-prompt-btn lc-prompt-save" id="lc-prompt-save-btn">儲存（先備份）</button>
    </div>
    <p class="lc-panel-hint" id="lc-prompt-hint">需 o25-exec（MBP 9037｜DEPLOY 9237）｜儲存＝entity_backup week 門牌＋單檔快照</p>
  </div>
</div>
"""

_TOPIC_UI_JS = r"""
<script type="application/json" id="lc-topic-kits">__TOPIC_KITS__</script>
<script type="application/json" id="lc-narration-kits">__NARRATION_KITS__</script>
<script type="application/json" id="lc-produce-kits">__PRODUCE_KITS__</script>
<script type="application/json" id="lc-k01-prompt-txt">__K01_PROMPT_TXT_JSON__</script>
<script type="application/json" id="lc-o25-exec">__O25_EXEC_JSON__</script>
<script type="application/json" id="lc-write-ai">__WRITE_AI_JSON__</script>
<script>
(function(){
  let kits = {};
  let narrKits = {};
  let prodKits = {};
  let k01PromptTxt = '';
  let writeAiState = { provider: 'cursor_sdk', providers: [], stages: {} };
  try {
    const el = document.getElementById('lc-topic-kits');
    if (el && el.textContent) kits = JSON.parse(el.textContent);
  } catch (e) { kits = {}; }
  try {
    const wa = document.getElementById('lc-write-ai');
    if (wa && wa.textContent) writeAiState = JSON.parse(wa.textContent);
  } catch (e) {}
  try {
    const el2 = document.getElementById('lc-narration-kits');
    if (el2 && el2.textContent) narrKits = JSON.parse(el2.textContent);
  } catch (e) { narrKits = {}; }
  try {
    const el3 = document.getElementById('lc-produce-kits');
    if (el3 && el3.textContent) prodKits = JSON.parse(el3.textContent);
  } catch (e) { prodKits = {}; }
  const WIP_PROD_LOCK = new Set([
    'portrait-public', 'audio-make', 'audio-all', 'audio-pick', 'audio-merge',
    'audio-shot', 'openart-shot', 'plates-shot', 'plates-all',
    'produce-chain',
    'capcut-merge', 'capcut-all', 'keywords-all', 'keywords-shot', 'video-shot', 'manual-publish',
  ]);
  const REMAKE_UNLOCK_ACTS = new Set([
    'audio-shot', 'keywords-shot', 'video-shot',
    'audio-all', 'keywords-all', 'capcut-all',
    'capcut-merge', 'audio-merge',
  ]);
  function kitRemakeMode(slug, wrap) {
    const kit = slug && prodKits[slug];
    if (kit && kit.remake_mode) return true;
    if (wrap && wrap.getAttribute('data-remake-on') === '1') return true;
    return false;
  }
  function applyRemakeUnlock(slug) {
    if (!slug) return;
    if (prodKits[slug]) prodKits[slug].remake_mode = true;
    document.querySelectorAll('.prod-ctl[data-slug="' + slug + '"]').forEach(function (wrap) {
      wrap.removeAttribute('data-wip-locked');
      wrap.setAttribute('data-remake-on', '1');
    });
    document.querySelectorAll(
      '.prod-ctl[data-slug="' + slug + '"] button[data-prod-act]'
    ).forEach(function (btn) {
      const act = btn.getAttribute('data-prod-act') || '';
      if (!REMAKE_UNLOCK_ACTS.has(act)) return;
      btn.disabled = false;
      btn.removeAttribute('aria-disabled');
      const t = btn.getAttribute('title') || '';
      if (t.indexOf('已 public 上片｜禁覆寫') === 0) {
        btn.setAttribute('title', t.replace(/^已 public 上片｜禁覆寫｜?/, '重製模式｜'));
      }
    });
    updateRemakeImportButtons(slug, true);
  }
  function updateRemakeImportButtons(slug, remakeOn) {
    const kit = (slug && prodKits[slug]) || {};
    const wipPub = !!kit.wip_locked_public;
    document.querySelectorAll('.t-remake[data-remake-slug="' + slug + '"]').forEach(function (b) {
      const en = wipPub && !remakeOn;
      b.disabled = !en;
      if (en) b.removeAttribute('aria-disabled');
      else b.setAttribute('aria-disabled', 'true');
    });
    document.querySelectorAll('.t-remake-lock[data-remake-slug="' + slug + '"]').forEach(function (b) {
      b.disabled = !remakeOn;
      if (remakeOn) b.removeAttribute('aria-disabled');
      else b.setAttribute('aria-disabled', 'true');
    });
  }
  function applyRemakeLock(slug) {
    if (!slug) return;
    if (prodKits[slug]) prodKits[slug].remake_mode = false;
    const wipPub = !!(prodKits[slug] && prodKits[slug].wip_locked_public);
    document.querySelectorAll('.prod-ctl[data-slug="' + slug + '"]').forEach(function (wrap) {
      wrap.removeAttribute('data-remake-on');
      if (wipPub) wrap.setAttribute('data-wip-locked', '1');
      else wrap.removeAttribute('data-wip-locked');
    });
    document.querySelectorAll(
      '.prod-ctl[data-slug="' + slug + '"] button[data-prod-act]'
    ).forEach(function (btn) {
      const act = btn.getAttribute('data-prod-act') || '';
      if (!REMAKE_UNLOCK_ACTS.has(act) || !wipPub) return;
      btn.disabled = true;
      btn.setAttribute('aria-disabled', 'true');
      const t = btn.getAttribute('title') || '';
      if (t.indexOf('重製模式｜') === 0) {
        btn.setAttribute('title', t.replace(/^重製模式｜/, '已 public 上片｜禁覆寫｜'));
      } else if (t.indexOf('已 public 上片｜禁覆寫') !== 0) {
        btn.setAttribute('title', '已 public 上片｜禁覆寫｜' + t);
      }
    });
    updateRemakeImportButtons(slug, false);
  }
  function applyRemakeFromFlag(slug, remakeOn) {
    if (remakeOn) applyRemakeUnlock(slug);
    else applyRemakeLock(slug);
  }
  window.__lcApplyRemakeUnlock = applyRemakeUnlock;
  window.__lcApplyRemakeLock = applyRemakeLock;
  function isProdWipLocked(wrap, slug, act) {
    if (act === 'force-publish') return false;
    if (!wrap || wrap.getAttribute('data-wip-locked') !== '1') return false;
    if (!WIP_PROD_LOCK.has(act)) return false;
    if (REMAKE_UNLOCK_ACTS.has(act) && kitRemakeMode(slug, wrap)) return false;
    return true;
  }
  try {
    Object.keys(prodKits).forEach(function (s) {
      if (prodKits[s] && prodKits[s].remake_mode) applyRemakeUnlock(s);
    });
  } catch (e) {}
  function rowKit(slug) {
    const s = String(slug || '').trim();
    const p = (s && prodKits[s]) || {};
    const n = (s && narrKits[s]) || {};
    return Object.assign({ slug: s, title: s }, p, n);
  }
  function cleanDisplayTitle(t) {
    if (!t) return '';
    let s = String(t);
    const m = s.match(/`([^`]+)`/);
    if (m) s = m[1];
    s = s.replace(/\*+/g, '').trim();
    return s;
  }
  function kitDisplayTitle(kit, slug) {
    const k = kit || {};
    const tk = (slug && kits[slug]) || {};
    const nk = (slug && narrKits[slug]) || {};
    const raw =
      k.display_title || k.title || k.studio_title || k.yt_studio_title
      || tk.display_title || tk.title || tk.studio_title
      || nk.display_title || nk.title || '';
    const t = cleanDisplayTitle(raw);
    return (t && t !== slug) ? t : (slug || '');
  }
  function stepIoTitleTail(kit, slug) {
    const t = kitDisplayTitle(kit, slug);
    if (!t || t === slug) return '';
    return '【抬頭】' + t;
  }
  function produceIoTail(kit, slug) {
    const lines = [];
    const tl = stepIoTitleTail(kit, slug);
    if (tl) lines.push(tl);
    const nk = (slug && narrKits[slug]) || {};
    lines.push('【本集快檢｜跑前對照上方路徑】');
    if (nk.has_narration && nk.narration_path) {
      lines.push('· 講稿：' + nk.narration_path);
    } else {
      lines.push('· 講稿：無 narration_v2_hormone.txt');
    }
    lines.push(
      '· 頭像 run：' + (kit.has_run_portrait && kit.portrait_relpath
        ? kit.portrait_relpath
        : '未就緒（先 K05／看頭像）')
    );
    const lib = kit.library_slug || '（未掛）';
    lines.push(
      '· 肖像庫：' + lib + (kit.has_lib_portrait ? '（庫頭有 jpg）' : '（庫缺檔）')
    );
    lines.push(
      '· mp3：' + (kit.has_tts && kit.tts_relpath
        ? kit.tts_relpath + '（有檔；占位 0B 仍會重做）'
        : '無（本步會 TTS）')
    );
    lines.push(
      '· mp4：' + (kit.has_mp4 && kit.mp4_relpath ? kit.mp4_relpath : '無（本步合成）')
    );
    return lines.join('\n');
  }
  function loadK01PromptTxt() {
    if (k01PromptTxt) return k01PromptTxt;
    try {
      const el = document.getElementById('lc-k01-prompt-txt');
      const raw = (el && el.textContent) ? el.textContent.trim() : '';
      if (raw && raw.indexOf('__K01_PROMPT') < 0) {
        k01PromptTxt = JSON.parse(raw);
      }
    } catch (e) {}
  try {
      const snap = document.getElementById('lc-live-snapshot');
      if (!k01PromptTxt && snap && snap.textContent) {
        const s = JSON.parse(snap.textContent);
        if (s.k01_prompt_txt) k01PromptTxt = s.k01_prompt_txt;
      }
    } catch (e2) {}
    return k01PromptTxt || '';
  }
  const stepIoDefault = __STEP_IO_JSON__;
  function getStepIo() {
    try {
      const el = document.getElementById('lc-step-io');
      if (el && el.textContent) return JSON.parse(el.textContent);
    } catch (e) {}
    return stepIoDefault && typeof stepIoDefault === 'object' ? stepIoDefault : {};
  }
  const IO_PATH_RE = /(?:goods\/week\/[^\s（），,；、|<>《》]+|goods\/flash\/[^\s（），,；、|<>《》]+|ops\/template\/WEEK\/[^\s（），,；、|<>《》]+|ops\/template\/FLASH\/[^\s（），,；、|<>《》]+|ops\/system\/docs\/[^\s（），,；、|<>《》]+|ops\/assets\/portraits\/[^\s（），,；、|<>《》]+|runs\/HANDOFF\.md|docs\/[^\s（），,；、|<>《》]+\.md|\.cursor\/rules\/[^\s（），,；、|<>《》]+\.mdc)/gi;
  let panelWorkSlug = '';
  let ioEditBackup = null;
  let ioEditRel = '';
  function relOutHref(rel) {
    const p = String(rel || '').replace(/\\/g, '/').replace(/^\/+/, '');
    if (!p) return '#';
    if (/^https?:\/\//i.test(p)) return p;
    if (location.protocol === 'http:' || location.protocol === 'https:') return '/' + p;
    return '../../../../' + p;
  }
  function ioRelPath(raw) {
    let p = String(raw || '').trim().replace(/\\/g, '/');
    if (p.indexOf('file://') === 0) p = p.slice(7);
    // 絕對／symlink 實樹 → goods/week/… 或 ops/…
    let idx = p.indexOf('/goods/week/');
    if (idx >= 0) return p.slice(idx + 1);
    idx = p.indexOf('/goods-week/week/');
    if (idx >= 0) return 'goods/week/' + p.slice(idx + '/goods-week/week/'.length);
    idx = p.indexOf('/ops/');
    if (idx >= 0) return p.slice(idx + 1);
    while (p.charAt(0) === '/') p = p.slice(1);
    idx = p.indexOf('goods/week/');
    if (idx >= 0) return p.slice(idx);
    idx = p.indexOf('ops/');
    if (idx >= 0 && (idx === 0 || p.charAt(idx - 1) === '/')) return p.slice(idx);
    return p;
  }
  function parseIoItem(raw) {
    if (raw && typeof raw === 'object' && raw.path) {
      return { path: ioRelPath(raw.path), note: String(raw.note || '').trim() };
    }
    const s = String(raw || '');
    if (!s) return { path: '', note: '' };
    const sepFull = s.indexOf('｜');
    const sepHalf = s.indexOf(' | ');
    let sep = -1;
    let sepLen = 1;
    if (sepFull >= 0 && sepHalf >= 0) {
      sep = Math.min(sepFull, sepHalf);
      sepLen = sep === sepHalf ? 3 : 1;
    } else if (sepFull >= 0) {
      sep = sepFull;
    } else if (sepHalf >= 0) {
      sep = sepHalf;
      sepLen = 3;
    }
    if (sep >= 0) {
      const left = s.slice(0, sep).trim();
      const noteRight = s.slice(sep + sepLen).trim();
      const re = new RegExp(IO_PATH_RE.source, IO_PATH_RE.flags);
      const m = re.exec(left);
      if (m) {
        const prefix = left.slice(0, m.index).trim();
        const path = ioRelPath(m[0]);
        const note = [prefix, noteRight].filter(Boolean).join(' ');
        return { path, note };
      }
      return { path: ioRelPath(left), note: noteRight };
    }
  const re = new RegExp(IO_PATH_RE.source, IO_PATH_RE.flags);
    const m = re.exec(s);
    if (!m) return { path: '', note: s.trim() };
    const path = m[0];
    const before = s.slice(0, m.index).trim();
    const after = s.slice(m.index + path.length).trim();
    const note = [before, after].filter(Boolean).join(' ');
    return { path: ioRelPath(path), note };
  }
  function ioOpenRel(rel) {
    let p = ioRelPath(rel);
    if (!p) return p;
    if (p.endsWith('/')) p = p.replace(/\/+$/, '');
    if (!/\.\w[\w.]*$/.test(p) && p.startsWith('goods/week/')) {
      p = p + '/README.md';
    }
    return p;
  }
  function ioPathLinkable(rel) {
    const p = ioRelPath(rel);
    if (!p || p.indexOf('*') >= 0 || p.indexOf('<') >= 0) return false;
    if (p.endsWith('/')) return p.startsWith('goods/week/');
    const m = p.match(IO_PATH_RE);
    return !!(m && m[0] === p);
  }
  function linkifyIoLine(text) {
    const s = String(text || '');
    if (!s) return '';
    if (s.startsWith('——')) return esc(s);
    const { path, note } = parseIoItem(text);
    const noteHtml = note
      ? '<span class="lc-io-note">' + esc(note) + '</span>'
      : '';
    if (!path || !ioPathLinkable(path)) return esc(s);
    const openRel = ioOpenRel(path);
    const tip = note ? ('點開編輯｜' + note) : '點開編輯';
    return (
      '<a class="lc-io-link" href="#" data-rel="' + esc(openRel) + '" '
      + 'data-io-display="' + esc(path) + '" title="' + esc(tip) + '">'
      + esc(path) + '</a>' + noteHtml
    );
  }
  function linkifyIoText(text) {
    const s = String(text || '');
    if (!s) return '';
    return s.replace(IO_PATH_RE, (m) => {
      if (!ioPathLinkable(m)) return esc(m);
      return (
        '<a class="lc-io-link" href="#" data-rel="' + esc(m) + '" title="點開編輯">'
        + esc(m) + '</a>'
      );
    });
  }
  function formatStepIoHtml(key, slug, ctx) {
    const spec = getStepIo()[key];
    if (!spec || typeof spec !== 'object') return '';
    const lib = (ctx && ctx.library_slug) || '';
    const sub = (t) => String(t || '')
      .replace(/<slug>/g, slug || '<slug>')
      .replace(/<lib>/g, lib || '<lib>')
      .replace(/<channel>/g, 'dahang_kuaixun');
    const parts = [];
    function sec(title, items) {
      if (!items || !items.length) return;
      parts.push('<div class="lc-io-sec">' + esc(title) + '</div>');
      items.forEach((x) => {
        parts.push('<div class="lc-io-line">· ' + linkifyIoLine(sub(x)) + '</div>');
      });
    }
    const inputs = [].concat(spec.inputs || []);
    const prompts = spec.prompts_affecting || [];
    if (prompts.length) {
      if (inputs.length) {
        inputs.push('—— 規範／prompt 正本（改文即改產出）——');
      }
      prompts.forEach((x) => inputs.push(x));
    }
    sec('【輸入｜跑前須有】', inputs);
    sec('【輸出｜跑完應有】', spec.outputs);
    sec('【外部依賴｜工人／API】', spec.deps);
    if (spec.chat_compose) {
      parts.push('<div class="lc-io-sec">【Chat 與無頭差異】</div>');
      parts.push('<div class="lc-io-line">· ' + linkifyIoText(sub(spec.chat_compose)) + '</div>');
    }
    sec('【運行時另讀｜不併入 SDK 首則】', spec.runtime_reads);
    sec('【何時用】', spec.when);
    sec('【如何用｜CLI】', spec.how);
    sec('【用語｜別跟已廢鎖題搞混】', spec.glossary);
    if (spec.sdk_shell) {
      parts.push('<div class="lc-io-sec">【無頭 SDK 任務殼】</div>');
      parts.push('<div class="lc-io-line">· ' + linkifyIoText(sub(spec.sdk_shell)) + '</div>');
    }
    const cli = sub(spec.cli);
    if (cli) {
      const code = (typeof cliCmdName === 'function' ? cliCmdName(cli) : '')
        || (spec.cmd || '');
      parts.push('<div class="lc-io-sec">【CLI｜複製】'
        + (code ? ('｜代號 ' + esc(code)) : '') + '</div>');
      parts.push('<div class="lc-io-line lc-io-cli"><code>' + esc(cli) + '</code></div>');
    }
    const alt = sub(spec.alt).trim();
    if (alt) {
      parts.push('<div class="lc-io-sec">【或】</div>');
      parts.push('<div class="lc-io-line">· ' + linkifyIoText(alt) + '</div>');
    }
    return parts.join('');
  }
  function formatStepIo(key, slug) {
    return formatStepIoHtml(key, slug).replace(/<br\s*\/?>/gi, '\n').replace(/<[^>]+>/g, '');
  }
  function manualAiCli(slug, step) {
    return (
      'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_manual_ai_bundle.py '
      + '--slug ' + slug + ' --step ' + step + ' --write'
    );
  }
  function manualAiHowTo(slug, step) {
    const lines = [
      '【無 Cursor token】',
      '① 點【執行產生 bundle】→ 寫入 ' + manualAiBundleRel(slug, step),
      '② 點【在 Finder 顯示】→ 在 Google AI 網頁上傳該 .md',
      '③（可選）瀏覽器開檔預覽；勿依賴全選複製',
      '④ 寫回（可點藍鏈開編輯器）',
    ];
    if (step === 'K01') {
      lines.push('④ 寫回 goods/week/' + slug + '/topic/CURRENT.md');
      lines.push(
        '⑤（可選）python3 ops/template/WEEK/ai_stage_emit.py --stage topic --slug '
          + slug + ' --note manual_ai'
      );
    } else if (step === 'P05') {
      lines.push('④ 寫回 goods/week/' + slug + '/deliver/storyboard_memo_v14.md');
    } else if (step === 'K06') {
      lines.push('④ 依 bundle 產出再本機 K06 或手放 assets/portrait.jpg');
    } else if (step === 'FULL') {
      lines.push('① 先逐檔調整彈層藍鏈「bundle 來源」');
      lines.push('② 再點【生成 bundle】');
      lines.push('③ 上傳 bundle；產出寫回 goods/week/<slug>/…');
    } else {
      lines.push('④ 寫回 goods/week/' + slug + '/audio/narration_v2_hormone.txt');
      lines.push(
        '⑤（可選）python3 ops/template/WEEK/ai_stage_emit.py --stage narration --slug '
          + slug + ' --note manual_ai'
      );
    }
    return lines.join('\n');
  }
  function setPanelStepIo(keys, slug, tail, ctx) {
    panelWorkSlug = slug || '';
    ioEditBackup = null;
    ioEditRel = '';
    bodyEl.style.whiteSpace = 'normal';
    let ioCtx = ctx;
    if (!ioCtx && slug && prodKits[slug] && prodKits[slug].library_slug) {
      ioCtx = { library_slug: prodKits[slug].library_slug };
    }
    const arr = Array.isArray(keys) ? keys : [keys];
    let html = arr.map((k) => formatStepIoHtml(k, slug, ioCtx)).filter(Boolean).join('<br><br>');
    if (tail != null && tail !== '') {
      const t = Array.isArray(tail) ? tail.join('\n') : String(tail);
      html += '<p class="lc-io-extra">' + linkifyIoText(t).replace(/\n/g, '<br>') + '</p>';
    }
    bodyEl.innerHTML = html;
  }
  function setPanelPlainText(text) {
    /* 講稿／選題等純文：必 pre-wrap（setPanelStepIo 會改 normal，勿殘留） */
    ioEditBackup = null;
    ioEditRel = '';
    bodyEl.style.whiteSpace = 'pre-wrap';
    bodyEl.textContent = text == null ? '' : String(text);
  }
  function ioEditCancel() {
    if (ioEditBackup != null) {
      bodyEl.innerHTML = ioEditBackup;
      ioEditBackup = null;
      ioEditRel = '';
    }
  }
  async function openWorkfileEditor(rel) {
    ioEditRel = rel;
    const cfg = getO25Exec();
  let okO25 = false;
    try { okO25 = await pingO25Exec(); } catch (e) { okO25 = false; }
    if (!okO25) {
      window.open(relOutHref(rel), '_blank', 'noopener');
      return;
    }
    try {
      const r = await fetch(cfg.base + '/v1/workfile?rel=' + encodeURIComponent(rel));
      const data = await r.json();
      if (!data.ok) throw new Error(data.error || 'read_fail');
      if (ioEditBackup == null) ioEditBackup = bodyEl.innerHTML;
      titleEl.textContent = '編輯｜' + rel;
      bodyEl.innerHTML = '';
      const ta = document.createElement('textarea');
      ta.id = 'lc-io-editor';
      ta.className = 'lc-io-editor';
      ta.value = data.body || '';
      bodyEl.appendChild(ta);
      cmdsEl.classList.remove('hidden');
      cmdsEl.innerHTML = '';
      const save = document.createElement('button');
      save.type = 'button';
      save.className = 'lc-io-save';
      save.textContent = '儲存';
      save.addEventListener('click', () => saveWorkfileEditor(rel, ta.value));
      const cancel = document.createElement('button');
      cancel.type = 'button';
      cancel.className = 'lc-io-cancel';
      cancel.textContent = '取消';
      cancel.addEventListener('click', () => { ioEditCancel(); openPanel(); });
      cmdsEl.appendChild(save);
      cmdsEl.appendChild(cancel);
      openPanel();
    } catch (err) {
      window.open(relOutHref(rel), '_blank', 'noopener');
    }
  }
  async function saveWorkfileEditor(rel, body) {
    const cfg = getO25Exec();
    try {
      const r = await fetch(cfg.base + '/v1/workfile/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ confirm: true, rel, body }),
      });
      const data = await r.json();
      if (!data.ok) {
        const why = data.reason || data.error || 'save_fail';
        throw new Error(why);
      }
      ioEditCancel();
      if (typeof window.__lcApplyPostData === 'function') window.__lcApplyPostData(data);
    } catch (err) {
      alert('儲存失敗：' + err);
    }
  }
  const k01StartDefault = __K01_START_JSON__;
  const o25ExecDefault = __O25_EXEC_JSON__;
  function o25ExecBase(cfg) {
    const c = cfg && typeof cfg === 'object' ? cfg : {};
    const port = c.port || 8766;
    if (c.base) return String(c.base).replace(/\/$/, '');
    if (window.location.protocol === 'file:') {
      return 'http://127.0.0.1:' + port;
    }
    const host = window.location.hostname || '127.0.0.1';
    return window.location.protocol + '//' + host + ':' + port;
  }
  function getO25Exec() {
    let cfg = o25ExecDefault;
    try {
      const el = document.getElementById('lc-o25-exec');
      if (el && el.textContent) cfg = JSON.parse(el.textContent);
    } catch (e) {}
    if (!cfg || typeof cfg !== 'object') cfg = { port: 8766 };
    const port = cfg.port || 8766;
    return { base: o25ExecBase(cfg), port: port };
  }
  const OUT_FROM_LC = '../../../../';
  function outRelMediaHref(relpath) {
    if (!relpath) return '';
    const p = String(relpath).replace(/^\//, '');
    if (window.location.protocol === 'file:') {
      return OUT_FROM_LC + p;
    }
    if (p.startsWith('goods/') || p.startsWith('ops/assets/')) return '/' + p;
    return '../' + p;
  }
  function resolveMediaHref(kit, relKey, hrefKey) {
    const rel = (kit && kit[relKey]) || '';
    if (rel) return outRelMediaHref(rel);
    const h = kit && kit[hrefKey];
    if (!h) return '';
    if (window.location.protocol === 'file:' && h.charAt(0) === '/') {
      return outRelMediaHref(h.replace(/^\//, ''));
    }
    return h;
  }
  function getK01Start() {
    try {
      const k1 = document.getElementById('lc-k01-start');
      if (k1 && k1.textContent) return JSON.parse(k1.textContent);
    } catch (e) {}
    return k01StartDefault && typeof k01StartDefault === 'object'
      ? k01StartDefault
      : { chat: '影片選題' };
  }
  const openProductStartDefault = __OPEN_PRODUCT_START_JSON__;
  function getOpenProductStart() {
    try {
      const el = document.getElementById('lc-open-product-start');
      if (el && el.textContent) return JSON.parse(el.textContent);
    } catch (e) {}
    return openProductStartDefault && typeof openProductStartDefault === 'object'
      ? openProductStartDefault
      : { chat: '影片開產品' };
  }
  const panel = document.getElementById('lc-panel');
  const titleEl = document.getElementById('lc-panel-title');
  const bodyEl = document.getElementById('lc-panel-body');
  const cmdsEl = document.getElementById('lc-panel-cmds');
  if (!panel || !titleEl || !bodyEl) return;
  const confirmEl = document.getElementById('lc-confirm');
  const confirmTitle = document.getElementById('lc-confirm-title');
  const confirmBody = document.getElementById('lc-confirm-body');
  const confirmOk = document.getElementById('lc-confirm-ok');
  const confirmCancel = document.getElementById('lc-confirm-cancel');
  const confirmBusy = document.getElementById('lc-confirm-busy');
  let confirmOnOk = null;
  let o25ExecInFlight = false;
  function setExecButtonsDisabled(on) {
    document.querySelectorAll('button.lc-exec-btn').forEach((b) => {
      b.disabled = !!on;
    });
  }
  function truncLine(s, n) {
    const t = String(s || '').replace(/\s+/g, ' ').trim();
    if (t.length <= n) return t;
    return t.slice(0, Math.max(0, n - 1)) + '…';
  }
  function closeConfirm() {
    if (!confirmEl) return;
    confirmEl.classList.add('hidden');
    confirmOnOk = null;
    if (confirmBusy) confirmBusy.classList.add('hidden');
    if (confirmOk) {
      confirmOk.disabled = false;
      confirmOk.textContent = '確定執行';
    }
    if (confirmCancel) confirmCancel.disabled = false;
  }
  function openConfirm(opts) {
    if (!confirmEl || !confirmTitle || !confirmBody) return;
    confirmTitle.textContent = opts.title || '確認';
    confirmBody.textContent = (opts.lines || []).join('\n');
    confirmOnOk = opts.onOk || null;
    if (confirmOk) {
      confirmOk.textContent = opts.okLabel || '確定執行';
      confirmOk.disabled = !!o25ExecInFlight;
    }
    if (confirmCancel) confirmCancel.disabled = false;
    if (confirmBusy) confirmBusy.classList.add('hidden');
    confirmEl.classList.remove('hidden');
  }
  confirmCancel?.addEventListener('click', closeConfirm);
  document.getElementById('lc-confirm-backdrop')?.addEventListener('click', closeConfirm);
  confirmOk?.addEventListener('click', () => {
    if (!confirmOnOk || o25ExecInFlight) return;
    const fn = confirmOnOk;
    confirmOnOk = null;
    closeConfirm();
    if (typeof fn === 'function') fn();
  });
  async function fetchOutSourceStatus(slug) {
    const cfg = getO25Exec();
    try {
      const r = await fetch(cfg.base + '/v1/out_source?slug=' + encodeURIComponent(slug));
      return await r.json().catch(() => ({}));
    } catch (e) {
      return {};
    }
  }
  async function doExternalAiImportOutSource(slug, btn) {
    const cfg = getO25Exec();
    const ping = await pingO25Exec();
    if (!ping) {
      if (btn) btn.textContent = '須先開 o25-exec（頁底）';
      return;
    }
    if (btn) { btn.disabled = true; btn.textContent = '匯入中…'; }
    openExecLivePanel(null, slug, 'POST /v1/external_ai_import (out_source)', '…', {
      title: '外 AI 匯入｜' + slug,
      cancelable: false,
    });
    try {
      const r = await fetch(cfg.base + '/v1/external_ai_import', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slug,
          confirm: true,
          acknowledge_overwrite: true,
          source: 'out_source',
          note: 'O25 out_source 匯入',
        }),
      });
      const data = await r.json().catch(() => ({}));
      openO25ResponsePanel(
        '外 AI 匯入｜' + slug,
        'POST /v1/external_ai_import',
        Object.assign({ ok: r.ok && data.ok }, data),
      );
      if (data.ok) {
        if (btn) btn.textContent = '匯入完成';
        if (typeof window.__lcApplyPostData === 'function') window.__lcApplyPostData(data);
        return;
      }
      if (btn) { btn.disabled = false; btn.textContent = '匯入失敗｜再試'; }
    } catch (e) {
      if (btn) { btn.disabled = false; btn.textContent = '連線失敗'; }
      openO25ResponsePanel('外 AI 匯入｜' + slug, '', { ok: false, error: String(e) });
    }
  }
  async function doExternalAiImport(slug, fileList, btn) {
    const cfg = getO25Exec();
    const ping = await pingO25Exec();
    if (!ping) {
      if (btn) btn.textContent = '須先開 o25-exec（頁底）';
      return;
    }
    if (btn) { btn.disabled = true; btn.textContent = '匯入中…'; }
    openExecLivePanel(null, slug, 'POST /v1/external_ai_import (upload)', '…', {
      title: '外 AI 上傳匯入｜' + slug,
      cancelable: false,
    });
    const fd = new FormData();
    fd.append('slug', slug);
    fd.append('confirm', 'true');
    fd.append('acknowledge_overwrite', 'true');
    fd.append('note', 'O25 UI 外 AI 匯入');
    for (let i = 0; i < fileList.length; i++) {
      fd.append('files', fileList[i], fileList[i].name);
    }
    try {
      const r = await fetch(cfg.base + '/v1/external_ai_import', { method: 'POST', body: fd });
      const data = await r.json().catch(() => ({}));
      openO25ResponsePanel(
        '外 AI 上傳匯入｜' + slug,
        'POST /v1/external_ai_import',
        Object.assign({ ok: r.ok && data.ok }, data),
      );
      if (data.ok) {
        if (btn) btn.textContent = '匯入完成';
        if (typeof window.__lcApplyPostData === 'function') window.__lcApplyPostData(data);
        return;
      }
      if (btn) { btn.disabled = false; btn.textContent = '匯入失敗｜再試'; }
    } catch (e) {
      if (btn) { btn.disabled = false; btn.textContent = '連線失敗'; }
      openO25ResponsePanel('外 AI 上傳匯入｜' + slug, '', { ok: false, error: String(e) });
    }
  }
  function isWeekFullMdName(name) {
    return /^WEEK_FULL_.+\.md$/i.test(String(name || '').trim());
  }
  async function doWeekFullImport(slug, file, btn) {
    const cfg = getO25Exec();
    const ping = await pingO25Exec();
    if (!ping) {
      if (btn) btn.textContent = '須先開 o25-exec（頁底）';
      return;
    }
    if (!file || !isWeekFullMdName(file.name)) {
      openConfirm({
        title: '檔名不符',
        lines: ['須為外 AI 交件 WEEK_FULL_<產品ID>.md'],
        okLabel: '知道了',
        onOk: () => {},
      });
      return;
    }
    if (btn) { btn.disabled = true; btn.textContent = '導入中…'; }
    openExecLivePanel(null, slug, 'POST /v1/external_ai_import (WEEK_FULL)', '…', {
      title: 'WEEK_FULL 導入｜' + slug,
      cancelable: false,
    });
    const fd = new FormData();
    fd.append('slug', slug);
    fd.append('confirm', 'true');
    fd.append('acknowledge_overwrite', 'true');
    fd.append('note', 'O25 WEEK_FULL 導入');
    fd.append('files', file, file.name);
    try {
      const r = await fetch(cfg.base + '/v1/external_ai_import', { method: 'POST', body: fd });
      const data = await r.json().catch(() => ({}));
      openO25ResponsePanel(
        'WEEK_FULL 導入｜' + slug,
        'POST /v1/external_ai_import (week_full)',
        Object.assign({ ok: r.ok && data.ok }, data),
      );
      if (data.ok) {
        if (btn) btn.textContent = '導入完成｜可開製片 workshop';
        if (typeof window.__lcApplyPostData === 'function') window.__lcApplyPostData(data);
        return;
      }
      if (btn) { btn.disabled = false; btn.textContent = '導入失敗｜再試'; }
    } catch (e) {
      if (btn) { btn.disabled = false; btn.textContent = '連線失敗｜重啟 o25'; }
      const msg = String(e);
      const hint = msg.includes('Failed to fetch')
        ? '（常見：o25-exec 未跑／剛崩潰｜頁底 #lc-o25-sidecar 重啟後再試）'
        : '';
      openO25ResponsePanel('WEEK_FULL 導入｜' + slug, '', { ok: false, error: msg + hint });
    }
  }
  function confirmWeekFullImport(slug, file, btn) {
    if (!file) return;
    openConfirm({
      title: '導入 WEEK_FULL｜等同選題＋寫稿＋分鏡',
      lines: [
        '檔：' + file.name,
        '將自動：拆檔 → 寫入 goods（archive 舊版）→ assemble 分鏡 → sync 庫／lifecycle',
        '完成後可直接進製片 workshop（③）。',
        '產品ID：' + slug,
      ],
      okLabel: '執行導入',
      onOk: () => doWeekFullImport(slug, file, btn),
    });
  }
  async function doPanoramaGoogleUpload(slug, file, btn) {
    const cfg = getO25Exec();
    const ping = await pingO25Exec();
    if (!ping) {
      if (btn) btn.textContent = '須先開 o25-exec';
      return;
    }
    if (btn) { btn.disabled = true; btn.textContent = '上傳中…'; }
    openExecLivePanel(null, slug, 'POST /v1/panorama_google_upload', '…', {
      title: 'Google 全景圖｜' + slug,
      cancelable: false,
    });
    const fd = new FormData();
    fd.append('slug', slug);
    fd.append('confirm', 'true');
    fd.append('file', file, file.name);
    try {
      const r = await fetch(cfg.base + '/v1/panorama_google_upload', { method: 'POST', body: fd });
      const data = await r.json().catch(() => ({}));
      openO25ResponsePanel(
        'Google 全景圖｜' + slug,
        'POST /v1/panorama_google_upload',
        Object.assign({ ok: r.ok && data.ok }, data),
      );
      if (data.ok && typeof window.__lcApplyPostData === 'function') {
        window.__lcApplyPostData(data);
      }
      if (btn) {
        btn.disabled = false;
        btn.textContent = data.ok ? '上傳完成' : '上傳失敗';
      }
    } catch (e) {
      if (btn) { btn.disabled = false; btn.textContent = '連線失敗'; }
      openO25ResponsePanel('Google 全景圖｜' + slug, '', { ok: false, error: String(e) });
    }
  }
  async function openImportPanel(slug, kit) {
    const k = kit || prodKits[slug] || { slug: slug || '' };
    if (k.import_allowed === false) {
      openConfirm({
        title: '不可匯入',
        lines: [k.import_block_reason || '⑧營運已掛片｜禁覆寫部件'],
        okLabel: '知道了',
        onOk: () => {},
      });
      return;
    }
    const osRel = k.import_out_source_rel || ('goods/week/' + slug + '/out_source');
    titleEl.textContent = kitDisplayTitle(k, slug) + '｜外 AI 匯入';
    const st = await fetchOutSourceStatus(slug);
    const pending = (st && st.pending) || k.import_out_source_pending || [];
    const pendingHtml = pending.length
      ? ('<ul><li>' + pending.map((p) => esc(p.name) + '（' + p.bytes + ' B）').join('</li><li>') + '</li></ul>')
      : '<p>（尚無檔｜請把外 AI 產物放進 out_source）</p>';
    bodyEl.innerHTML = [
      '<p class="lc-import-warn">⚠ 匯入會覆寫本集 topic／audio／deliver 正本（非合併）。</p>',
      '<p class="lc-import-warn">⚠ 覆寫前會自動 archive 舊版；整集無法一鍵還原，僅能從 archive 取回。</p>',
      '<p class="lc-import-warn">⚠ ⑧營運已上載（有 video_id）的集不開放匯入。</p>',
      '<p class="lc-import-list"><b>路徑 A｜WEEK_FULL（外 AI 全流程交件）</b>：選合併後總包（檔名須 '
      + '<code>WEEK_FULL_</code> 開頭、<code>.md</code> 結尾；可含 '
      + '<code>——</code> 與中文短標，例：<code>WEEK_FULL_' + esc(slug)
      + '——具光謨｜…｜國際視野匯報.md</code>）。Gemini 四段貼上合併後再選檔導入。</p>',
      '<p class="lc-import-list"><b>路徑 B｜分檔</b>：放 <code>' + esc(osRel) + '/</code> '
      + '或下方舊版多檔上傳｜P05＝shot_pieces 件包或 A2 整檔</p>',
      '<p class="lc-import-list"><b>② out_source 現有檔</b>' + pendingHtml + '</p>',
      '<p>產品ID：<code>' + esc(slug) + '</code></p>',
    ].join('');
    cmdsEl.innerHTML = '';
    cmdsEl.classList.remove('hidden');
    const wfInp = document.createElement('input');
    wfInp.type = 'file';
    wfInp.accept = '.md';
    wfInp.style.display = 'none';
    const wfBtn = document.createElement('button');
    wfBtn.type = 'button';
    wfBtn.className = 'lc-exec-btn';
    wfBtn.textContent = '選 WEEK_FULL 總包並導入…';
    wfBtn.addEventListener('click', () => wfInp.click());
    wfInp.addEventListener('change', () => {
      const f = wfInp.files && wfInp.files[0];
      wfInp.value = '';
      if (!f) return;
      if (!isWeekFullMdName(f.name)) {
        openConfirm({
          title: '檔名不符',
          lines: [
            '須為 WEEK_FULL_….md（外 AI 格式 A 總包）',
            '你選的是：' + f.name,
          ],
          okLabel: '知道了',
          onOk: () => {},
        });
        return;
      }
      confirmWeekFullImport(slug, f, wfBtn);
    });
    cmdsEl.appendChild(wfBtn);
    cmdsEl.appendChild(wfInp);
    const revealBtn = document.createElement('button');
    revealBtn.type = 'button';
    revealBtn.className = 'lc-copy-btn';
    revealBtn.textContent = '在 Finder 打開 out_source';
    revealBtn.addEventListener('click', () => revealWorkfile(osRel, revealBtn));
    const osBtn = document.createElement('button');
    osBtn.type = 'button';
    osBtn.className = 'lc-exec-btn';
    osBtn.textContent = pending.length ? '从 out_source 匯入…' : '从 out_source 匯入（尚無檔）';
    osBtn.disabled = !pending.length;
    osBtn.addEventListener('click', () => {
      const names = pending.map((p) => p.name);
      openConfirm({
        title: '第一次確認｜覆寫',
        lines: [
          '來源：' + osRel + '/',
          '將匯入：' + names.join('、'),
          '正本覆寫前會 archive 舊版。',
        ],
        okLabel: '繼續',
        onOk: () => {
          openConfirm({
            title: '最終確認',
            lines: [
              '最後提醒：來源檔會進 out_source/archive/；等候根目錄會清空。',
              '產品ID：' + slug,
            ],
            okLabel: '我了解，執行匯入',
            onOk: () => doExternalAiImportOutSource(slug, osBtn),
          });
        },
      });
    });
    const inp = document.createElement('input');
    inp.type = 'file';
    inp.multiple = true;
    inp.accept = '.md,.txt';
    const runBtn = document.createElement('button');
    runBtn.type = 'button';
    runBtn.className = 'lc-copy-btn';
    runBtn.textContent = '進階：分檔上傳匯入…';
    runBtn.addEventListener('click', () => {
      const files = inp.files;
      if (!files || !files.length) {
        openConfirm({
          title: '未選檔',
          lines: ['請選取 .md／.txt，或改放進 out_source 再按上方匯入'],
          okLabel: '知道了',
          onOk: () => {},
        });
        return;
      }
      const names = [];
      for (let i = 0; i < files.length; i++) names.push(files[i].name);
      openConfirm({
        title: '第一次確認｜覆寫',
        lines: [
          '將覆寫部件：' + names.join('、'),
          '既有正本會先 archive。',
        ],
        okLabel: '繼續',
        onOk: () => {
          openConfirm({
            title: '最終確認',
            lines: ['產品ID：' + slug, '上傳匯入不經 out_source 長期保存。'],
            okLabel: '我了解，執行匯入',
            onOk: () => doExternalAiImport(slug, files, runBtn),
          });
        },
      });
    });
    cmdsEl.appendChild(revealBtn);
    cmdsEl.appendChild(osBtn);
    cmdsEl.appendChild(inp);
    cmdsEl.appendChild(runBtn);
    const cliImp = k.cli_external_ai_import || (
      'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_external_ai_import.py '
      + '--slug ' + slug + ' --dir goods/week/' + slug + '/out_source --confirm-overwrite'
    );
    cmdsEl.appendChild(mkCopy('CLI｜① 匯入（終端｜單工 goods）', cliImp));
    const cliExp = k.cli_shot_pieces_export || (
      'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_shot_pieces.py '
      + '--slug ' + slug + ' --export'
    );
    cmdsEl.appendChild(mkCopy('CLI｜② A2 拆鏡 export', cliExp));
    const cliAsm = k.cli_shot_pieces_assemble || (
      'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_shot_pieces.py '
      + '--slug ' + slug + ' --assemble'
    );
    cmdsEl.appendChild(mkCopy('CLI｜② 件包組整檔 assemble', cliAsm));
    if (k.cli_week_full_unpack) {
      cmdsEl.appendChild(mkCopy('CLI｜WEEK_FULL 拆檔＋匯入', k.cli_week_full_unpack));
    }
    const cliSync =
      k.cli_sync_discard_from_goods
      || ('OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_product_discard.py '
        + '--slug ' + slug + ' --sync-from-goods');
    cmdsEl.appendChild(mkCopy('CLI｜goods→DB 廢棄鏡像（手改 _PRODUCT_DISCARDED.md）', cliSync));
    if (k.cli_product_discard) {
      cmdsEl.appendChild(mkCopy('CLI｜終端廢棄（寫標記＋同步）', k.cli_product_discard));
    }
    openPanel();
  }
  function closePanel(force) {
    /* 執行中禁點外面／× 關掉（job 仍在跑，只是看不到 log） */
    if (!force && o25ExecInFlight) {
      try {
        const pre = document.getElementById('lc-exec-live');
        if (pre) {
          pre.textContent = (pre.textContent || '')
            + '\n[面板仍開著｜執行未完，點外面不會關；要停請按「中斷執行」]\n';
          scrollExecPanelToLogEnd(pre);
        }
      } catch (_e) {}
      return;
    }
    panel.classList.add('hidden');
  }
  function openPanel() { panel.classList.remove('hidden'); }
  function softReloadPage(_delayMs) {
    /* no-op｜禁 timer／延遲拉 JSON（重灌 tbody 會打斷播放器） */
  }
  window.__lcSoftReload = softReloadPage;
  function scrollExecPanelToLogEnd(logEl) {
    const pre = logEl || document.getElementById('lc-exec-live');
    function doScroll() {
      if (pre) {
        pre.scrollTop = pre.scrollHeight;
        try {
          pre.scrollIntoView({ block: 'end', behavior: 'auto' });
        } catch (_e) { /* older WebKit */ }
      }
      const card = panel && panel.querySelector('.lc-panel-card');
      if (card) {
        card.scrollTop = card.scrollHeight;
      }
    }
    doScroll();
    if (typeof requestAnimationFrame === 'function') {
      requestAnimationFrame(function () {
        requestAnimationFrame(doScroll);
      });
    } else {
      setTimeout(doScroll, 0);
    }
  }
  function esc(s) { return (s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;'); }
  function copyText(t) {
    if (!t) return;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(t).catch(() => {});
    }
  }
  function copyTextAsync(t) {
    if (!t) return Promise.resolve(false);
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(t).then(() => true).catch(() => false);
    }
    return Promise.resolve(false);
  }
  async function fetchWorkfileBody(rel) {
    const cfg = getO25Exec();
    const r = await fetch(cfg.base + '/v1/workfile?rel=' + encodeURIComponent(rel));
    const data = await r.json().catch(() => ({}));
    if (!data.ok || data.body == null) return '';
    return String(data.body);
  }
  function manualAiBundleRel(slug, step) {
    const st = step || 'K01';
    if (st === 'FULL' && (!slug || slug === '_open_product_' || String(slug).indexOf('_') === 0)) {
      return 'ops/template/WEEK/export/WEEK_FULL_bundle.md';
    }
    return 'ops/template/WEEK/export/manual_ai/' + slug + '/' + st + '_bundle.md';
  }
  async function workfileOk(rel) {
    if (!rel) return false;
    const cfg = getO25Exec();
    try {
      const r = await fetch(cfg.base + '/v1/workfile?rel=' + encodeURIComponent(rel));
      const data = await r.json().catch(() => ({}));
      return !!data.ok;
    } catch (e) {
      return false;
    }
  }
  function gsearchPublicRelCandidates(slug, shotId) {
    const nn = String(shotId).padStart(2, '0');
    const base = 'goods/week/' + slug + '/deliver/shot_pieces/shot_' + nn + '/';
    const fs = flowShot(prodKits[slug] || {}, shotId) || {};
    const kitRel = String(fs.google_search_ai_rel || '').trim();
    const out = [
      base + 'google_search_ai_prompt_shot_' + nn + '.md',
      base + 'google_search_ai_prompt.md',
    ];
    if (kitRel && out.indexOf(kitRel) < 0) out.push(kitRel);
    return out;
  }
  async function resolveGsearchPublicRel(slug, shotId) {
    const cands = gsearchPublicRelCandidates(slug, shotId);
    for (let i = 0; i < cands.length; i++) {
      if (await workfileOk(cands[i])) return cands[i];
    }
    return cands[0];
  }
  function patchGsearchFlowShot(slug, shotId, rel) {
    const sid = Number(shotId) || 0;
    if (!slug || sid < 1 || !rel) return;
    const kit = prodKits[slug];
    if (!kit || !Array.isArray(kit.flow_shots)) return;
    const fs = kit.flow_shots.find((s) => Number(s.id) === sid);
    if (!fs) return;
    fs.google_search_ai_rel = rel;
    fs.google_search_ai_basename = rel.split('/').pop() || fs.google_search_ai_basename;
    fs.has_google_search_ai_prompt = true;
  }
  function gsearchRelFromJobLog(text) {
    const m = String(text || '').match(
      /goods\/week\/[^\s]+\/google_search_ai_prompt(?:_shot_\d+)?\.md/
    );
    return m ? m[0].trim() : '';
  }
  async function revealWorkfile(rel, btn) {
    const cfg = getO25Exec();
    try {
      const okO25 = await pingO25Exec();
      if (!okO25) {
        if (btn) btn.textContent = '須先開 o25-exec';
        return false;
      }
      const r = await fetch(cfg.base + '/v1/reveal', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ rel, confirm: true }),
      });
      const data = await r.json().catch(() => ({}));
      if (btn) {
        if (data.ok) btn.textContent = '已在 Finder 標出';
        else if (data.error === 'not_found' || r.status === 404) {
          btn.textContent = 'o25 版本舊→頁底本機服務';
        } else if (data.error === 'missing') {
          btn.textContent = '檔案尚無（先執行產生）';
        } else {
          btn.textContent = 'Finder 失敗｜' + (data.error || r.status);
        }
      }
      return !!data.ok;
    } catch (e) {
      if (btn) btn.textContent = '失敗（開 o25-exec）';
      return false;
    }
  }
  function gsearchPublicRel(slug, shotId) {
    const nn = String(shotId).padStart(2, '0');
    const fs = flowShot(prodKits[slug] || {}, shotId) || {};
    const rel = String(fs.google_search_ai_rel || '').trim();
    if (rel) return rel;
    const base = String(fs.google_search_ai_basename || '').trim();
    if (base) {
      return 'goods/week/' + slug + '/deliver/shot_pieces/shot_' + nn + '/' + base;
    }
    return (
      'goods/week/' + slug + '/deliver/shot_pieces/shot_' + nn
      + '/google_search_ai_prompt_shot_' + nn + '.md'
    );
  }
  function gsearchAiHowTo(slug, shotId) {
    const rel = gsearchPublicRel(slug, shotId);
    return [
      '【②Google圖搜＝只產外 AI prompt｜禁代開 Google】',
      '① 本機寫入 ' + rel,
      '② Google Search → AI 模式 → 上傳該 .md',
      '③ 取得 RES｜說明 表 → 人對「建議 Look Up」句右鍵 Look Up／Search Google',
      '④ 下載 → CapCut；入產線 res.md → K05',
    ].join('\n');
  }
  function cliGsearchPublic(slug, shotId, kit) {
    const fs = (kit && Array.isArray(kit.flow_shots))
      ? kit.flow_shots.find((s) => Number(s.id) === Number(shotId))
      : null;
    const cli = fs && String(fs.cli_gsearch_public || '').trim();
    if (cli) return cli;
    return (
      'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_gsearch_public_prompt.py '
      + '--run goods/week/' + slug + ' --shot ' + shotId + ' --write'
    );
  }
  async function appendGsearchPublicLocate(slug, shotId, relHint) {
    const rel = (relHint && String(relHint).trim())
      || (await resolveGsearchPublicRel(slug, shotId));
    patchGsearchFlowShot(slug, shotId, rel);
    const block = document.createElement('div');
    block.className = 'lc-manual-ai-locate';
    const p = document.createElement('p');
    p.className = 'lc-io-extra';
    const a = document.createElement('a');
    a.href = relOutHref(rel);
    a.target = '_blank';
    a.rel = 'noopener';
    a.textContent = rel;
    p.appendChild(document.createTextNode('外 AI prompt：'));
    p.appendChild(a);
    const hint = document.createElement('p');
    hint.className = 'lc-io-extra';
    hint.textContent =
      '→ 上傳至 Google Search AI 模式；勿在此頁自動開 Google。之後人手 Look Up。';
    const row = document.createElement('div');
    row.className = 'lc-copy-row';
    const bf = document.createElement('button');
    bf.type = 'button';
    bf.className = 'lc-copy-btn';
    bf.textContent = '在 Finder 顯示';
    bf.addEventListener('click', async () => {
      const r2 = await resolveGsearchPublicRel(slug, shotId);
      patchGsearchFlowShot(slug, shotId, r2);
      revealWorkfile(r2, bf);
    });
    const bv = document.createElement('button');
    bv.type = 'button';
    bv.className = 'lc-copy-btn';
    bv.textContent = '瀏覽器開檔預覽';
    bv.addEventListener('click', async () => {
      const r2 = await resolveGsearchPublicRel(slug, shotId);
      window.open(relOutHref(r2), '_blank', 'noopener');
    });
    row.appendChild(bf);
    row.appendChild(bv);
    block.appendChild(p);
    block.appendChild(hint);
    block.appendChild(row);
    bodyEl.appendChild(block);
    revealWorkfile(rel, bf);
  }
  function mkGsearchLocateRow(slug, shotId) {
    const nn = String(shotId).padStart(2, '0');
    const fs = flowShot(prodKits[slug] || {}, shotId) || {};
    const row = document.createElement('div');
    row.className = 'lc-copy-row';
    const lab = document.createElement('strong');
    lab.textContent = String(fs.google_search_ai_basename || '').trim()
      || ('google_search_ai_prompt_shot_' + nn + '.md');
    const bf = document.createElement('button');
    bf.type = 'button';
    bf.className = 'lc-copy-btn';
    bf.textContent = '在 Finder 顯示';
    bf.addEventListener('click', async () => {
      const rel = await resolveGsearchPublicRel(slug, shotId);
      patchGsearchFlowShot(slug, shotId, rel);
      lab.textContent = rel.split('/').pop() || lab.textContent;
      revealWorkfile(rel, bf);
    });
    const bv = document.createElement('button');
    bv.type = 'button';
    bv.className = 'lc-copy-btn';
    bv.textContent = '瀏覽器開檔';
    bv.addEventListener('click', async () => {
      const rel = await resolveGsearchPublicRel(slug, shotId);
      window.open(relOutHref(rel), '_blank', 'noopener');
    });
    row.appendChild(lab);
    row.appendChild(bf);
    row.appendChild(bv);
    return row;
  }
  function appendManualAiBundleLocate(slug, step) {
    const rel = manualAiBundleRel(slug, step || 'K01');
    const block = document.createElement('div');
    block.className = 'lc-manual-ai-locate';
    const p = document.createElement('p');
    p.className = 'lc-io-extra';
    const a = document.createElement('a');
    a.href = relOutHref(rel);
    a.target = '_blank';
    a.rel = 'noopener';
    a.textContent = rel;
    p.appendChild(document.createTextNode('bundle：'));
    p.appendChild(a);
    const hint = document.createElement('p');
    hint.className = 'lc-io-extra';
    hint.textContent = '→ Google AI：用「上傳／加入檔案」選此 .md（從 Finder）。';
    const row = document.createElement('div');
    row.className = 'lc-copy-row';
    const bf = document.createElement('button');
    bf.type = 'button';
    bf.className = 'lc-copy-btn';
    bf.textContent = '在 Finder 顯示';
    bf.addEventListener('click', () => revealWorkfile(rel, bf));
    const bv = document.createElement('button');
    bv.type = 'button';
    bv.className = 'lc-copy-btn';
    bv.textContent = '瀏覽器開檔預覽';
    bv.addEventListener('click', () => window.open(relOutHref(rel), '_blank', 'noopener'));
    row.appendChild(bf);
    row.appendChild(bv);
    block.appendChild(p);
    block.appendChild(hint);
    block.appendChild(row);
    bodyEl.appendChild(block);
  }
  function cliCmdName(cli) {
    /* 代號＝英數口令碼（K01／M10／L38…｜非中文口令、非工人腳本） */
    const s = String(cli || '');
    if (/flash_plates_run|flash_local_plates|flash_vertex_plates|flash_storyboard_openart/.test(s)) return 'L38';
    if (/week_plate_layout/.test(s)) return 'L38';
    if (/week_compose_keywords_render/.test(s)) return 'M11';
    if (/week_capcut_worker/.test(s) && /--render-shot-keywords|--render-shots-keywords/.test(s)) {
      return 'M11';
    }
    if (/week_capcut_worker/.test(s)) return 'M10';
    if (/week_shot_audio_worker/.test(s)) return 'M01';
    if (/flash_write_ai_run/.test(s)) {
      if (/--stage\s+topic\b/.test(s)) return 'K01';
      if (/--stage\s+narration\b/.test(s)) return 'K03';
      if (/--stage\s+storyboard\b/.test(s)) return 'P05';
    }
    if (/flash_vertex_topic|flash_auto_topic/.test(s)) return 'K01';
    if (/flash_vertex_narration|flash_auto_narration/.test(s)) return 'K03';
    if (/flash_vertex_storyboard|flash_auto_storyboard/.test(s)) return 'P05';
    if (/flash_shot_pieces/.test(s) && /--export\b/.test(s)) return 'L36';
    if (/flash_shot_pieces/.test(s) && /--assemble\b/.test(s)) return 'L37';
    if (/flash_manual_ai_bundle/.test(s)) {
      /* L35＝外AI包；禁標成 P05（P05＝本機寫整檔） */
      if (/--step\s+P05\b/.test(s)) return 'L35';
      if (/--step\s+K03\b/.test(s)) return 'K03';
      if (/--step\s+K01\b/.test(s)) return 'K01';
      if (/--step\s+K06\b/.test(s)) return 'K06';
      if (/--step\s+FULL\b/.test(s)) return 'K00';
      return 'L35';
    }
    if (/flash_prepare_public|resources_sync_goods/.test(s)) return 'K05';
    if (/flash_prepare_custom|portrait_intake/.test(s)) return 'K06';
    if (/flash_open_product/.test(s)) return 'K00';
    if (/flash_youtube_upload/.test(s) || /--upload-only\b/.test(s)) return 'M02';
    if (/--thumb-only\b/.test(s)) return 'M03';
    if (/run_episode\.sh/.test(s) && /--audio-only\b/.test(s)) return 'M01';
    if (/run_episode\.sh/.test(s) && /--video-only\b/.test(s)) return 'M10';
    if (/run_episode\.sh/.test(s)) return 'M00';
    if (/flash_g01_goods_text/.test(s)) return 'G01';
    if (/flash_g02_workspace/.test(s)) return 'G02';
    return '';
  }

  function labelWithCliCode(label, cli) {
    const code = cliCmdName(cli);
    let lab = String(label || '');
    if (!code || lab.indexOf(code) >= 0) return lab;
    if (lab.startsWith('CLI｜')) return 'CLI｜' + code + '｜' + lab.slice(4);
    if (lab.startsWith('方式 B｜CLI｜')) {
      return '方式 B｜CLI｜' + code + '｜' + lab.slice('方式 B｜CLI｜'.length);
    }
    if (lab.startsWith('方式 A｜') || lab.startsWith('方式 C｜') || lab.startsWith('本機')) {
      return lab + '｜' + code;
    }
    return lab + '｜' + code;
  }
  function mkCopy(label, text) {
    const row = document.createElement('div');
    row.className = 'lc-copy-row';
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'lc-copy-btn';
    b.textContent = '複製';
    b.addEventListener('click', () => copyText(text));
    const pre = document.createElement('code');
    pre.textContent = text;
    const lab = document.createElement('strong');
    lab.textContent = labelWithCliCode(label, text);
    const cmd = cliCmdName(text);
    if (cmd) lab.title = '代號＝' + cmd;
    row.appendChild(lab);
    row.appendChild(pre);
    row.appendChild(b);
    return row;
  }
  async function pingO25Exec() {
    const cfg = getO25Exec();
    const r = await fetch(cfg.base + '/v1/health', { method: 'GET' });
    return r.ok;
  }
  async function execO25Cli(cli, slug) {
    const cfg = getO25Exec();
    const r = await fetch(cfg.base + '/v1/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ slug, confirm: true, cli }),
    });
    const data = await r.json().catch(() => ({}));
    return { httpOk: r.ok, data };
  }
  function showSidecarMissing() {
    const base = getO25Exec().base;
    titleEl.textContent = '本機執行｜未連線';
    bodyEl.textContent =
      '無法連線 o25-exec（' + base + '）。\n' +
      '重啟步驟：捲到頁底「本機服務重啟（MBP 9038／9037）」錨點 #lc-o25-sidecar。\n' +
      '快速：python3 ops/system/o25_local_exec.py --stop\n' +
      '      python3 ops/system/o25_local_exec.py\n' +
      '（區網：加 --lan）';
    cmdsEl.classList.add('hidden');
    openPanel();
  }
  window.__lcPatchShot = function(slug, shotId, kind, extra) {
    const k = String(kind || '');
    if (k === 'gsearch') {
      const rel = extra && extra.rel ? String(extra.rel).trim() : '';
      if (rel) {
        patchGsearchFlowShot(slug, shotId, rel);
      } else {
        resolveGsearchPublicRel(slug, shotId).then((r) => patchGsearchFlowShot(slug, shotId, r));
      }
      return;
    }
    if (k === 'video_all' || k === 'audio_all' || k === 'plate_all' || k === 'keywords_all') {
      const baseKind = k === 'keywords_all' ? 'keywords' : k.replace(/_all$/, '');
      patchWorkshopAllShotPieces(slug, baseKind);
      return;
    }
    patchWorkshopShotPiece(slug, shotId, kind);
  };
  function patchWorkshopAllShotPieces(slug, kind) {
    const kit = prodKits[slug];
    const shots = (kit && Array.isArray(kit.flow_shots)) ? kit.flow_shots : [];
    if (shots.length) {
      shots.forEach(fs => {
        const sid = Number(fs && fs.id) || 0;
        if (sid > 0) patchWorkshopShotPiece(slug, sid, kind);
      });
      return;
    }
    // 無 flow_shots：掃頁上卡片
    const roots = [];
    const mount = document.getElementById('lc-workshop-page-mount');
    if (mount) roots.push(mount);
    document.querySelectorAll('tr.lc-prod-workshop-row[data-workshop-slug="' + slug + '"]').forEach(r => roots.push(r));
    const seen = new Set();
    roots.forEach(root => {
      root.querySelectorAll('.prod-shot-card[data-shot-id]').forEach(card => {
        const sid = Number(card.getAttribute('data-shot-id') || '0') || 0;
        if (sid > 0 && !seen.has(sid)) {
          seen.add(sid);
          patchWorkshopShotPiece(slug, sid, kind);
        }
      });
    });
  }
  function patchWorkshopShotPiece(slug, shotId, kind) {
    const sid = Number(shotId) || 0;
    if (!slug || sid < 1) return;
    const nn = String(sid).padStart(2, '0');
    const rel = kind === 'keywords'
      ? ('goods/week/' + slug + '/deliver/phase1_keywords_shots/keywords_shot_' + nn + '.mp4')
      : (function () {
        const base = 'goods/week/' + slug + '/deliver/shot_pieces/shot_' + nn + '/';
        const file = kind === 'video' ? 'movie.mp4'
          : (kind === 'audio' ? 'audio.mp3' : 'plate.png');
        return base + file;
      }());
    const href = '/' + rel;
    const kit = prodKits[slug];
    if (kit && Array.isArray(kit.flow_shots)) {
      const fs = kit.flow_shots.find(s => Number(s.id) === sid);
      if (fs) {
        if (kind === 'video') { fs.has_mp4 = true; fs.video_relpath = rel; }
        if (kind === 'keywords') {
          fs.has_keywords_mp4 = true;
          fs.keywords_video_relpath = rel;
        }
        if (kind === 'audio') { fs.has_mp3 = true; fs.audio_relpath = rel; }
        if (kind === 'plate') {
          fs.has_frame = true; fs.frame_relpath = rel; fs.frame_href = href;
        }
      }
    }
    const roots = [];
    const mount = document.getElementById('lc-workshop-page-mount');
    if (mount) roots.push(mount);
    document.querySelectorAll('tr.lc-prod-workshop-row[data-workshop-slug="' + slug + '"]').forEach(r => roots.push(r));
    roots.forEach(root => {
      const card = root.querySelector('.prod-shot-card[data-shot-id="' + sid + '"]');
      if (!card) return;
      if (kind === 'video' || kind === 'keywords') {
        const cols = card.querySelectorAll('.prod-shot-col');
        const vcol = cols.length ? cols[cols.length - 1] : null;
        if (!vcol) return;
        let vid = vcol.querySelector('video.prod-shot-video');
        const miss = vcol.querySelector('.prod-shot-media-miss');
        if (!vid) {
          if (miss) miss.remove();
          vid = document.createElement('video');
          vid.className = 'prod-shot-video';
          vid.controls = true;
          vid.preload = 'metadata';
          const btns = vcol.querySelector('.prod-shot-btns');
          if (btns) vcol.insertBefore(vid, btns);
          else vcol.appendChild(vid);
        }
        vid.src = href + '?_=' + Date.now();
      } else if (kind === 'audio') {
        const col = card.querySelector('.prod-shot-col');
        if (!col) return;
        let au = col.querySelector('audio.prod-shot-audio');
        const miss = col.querySelector('.prod-shot-media-miss');
        if (!au) {
          if (miss) miss.remove();
          au = document.createElement('audio');
          au.className = 'prod-shot-audio';
          au.controls = true;
          au.preload = 'none';
          const btns = col.querySelector('.prod-shot-btns');
          if (btns) col.insertBefore(au, btns);
          else col.appendChild(au);
        }
        au.src = href + '?_=' + Date.now();
      } else if (kind === 'plate') {
        const art = card.querySelector('.lc-openart-actions') || card.querySelector('.prod-shot-art');
        if (!art) return;
        let img = art.querySelector('img.prod-shot-frame');
        const miss = art.querySelector('.prod-shot-frame-miss');
        if (!img) {
          if (miss) miss.remove();
          const a = document.createElement('a');
          a.className = 'prod-shot-frame-link';
          a.href = href;
          a.target = '_blank';
          a.rel = 'noopener';
          img = document.createElement('img');
          img.className = 'prod-shot-frame';
          img.alt = '鏡 ' + nn + ' plate';
          img.loading = 'lazy';
          a.appendChild(img);
          const btns = art.querySelector('.prod-shot-btns');
          if (btns) art.insertBefore(a, btns);
          else art.appendChild(a);
        }
        img.src = href + '?_=' + Date.now();
        const link = img.closest('a.prod-shot-frame-link');
        if (link) link.href = href;
      }
    });
  }
  function presentExecResult(kit, slug, data) {
    const t = (kit && kitDisplayTitle(kit, slug)) || (slug === '_k01_' ? 'K01' : slug) || '';
    titleEl.textContent = t + (data.ok ? '｜完成' : '｜失敗');
    let tail = '\n\n已用執行回應更新 UI（POST snapshot／ui_patch｜不 timer 拉 JSON）。';
  const outText = (data.log || data.stdout || '').trim();
    const logText = data.ok
      ? (outText || 'OK') + tail
      : (outText || data.error || 'FAIL') +
        '\nexit=' + String(data.exit_code != null ? data.exit_code : '?');
    const livePre = document.getElementById('lc-exec-live');
    if (livePre) {
      livePre.textContent = logText;
      const cancelBtn = document.getElementById('lc-job-cancel-btn');
      if (cancelBtn) cancelBtn.disabled = true;
      cmdsEl.classList.add('hidden');
      scrollExecPanelToLogEnd(livePre);
      openPanel();
      if (data.ok) {
        if (typeof window.__lcApplyPostData === 'function') {
          window.__lcApplyPostData(data);
        } else if (data.cli && slug) {
          const mShot = data.cli.match(/--render-shot\s+(\d+)/);
          const shotN = mShot ? parseInt(mShot[1], 10) : 0;
          if (data.cli.indexOf('week_capcut_worker') >= 0 && data.cli.indexOf('--render-shots') >= 0 && shotN < 1) {
            patchWorkshopAllShotPieces(slug, 'video');
          } else if (data.cli.indexOf('week_shot_audio_worker') >= 0 && data.cli.indexOf('--render-shots') >= 0 && shotN < 1) {
            patchWorkshopAllShotPieces(slug, 'audio');
          } else if (shotN > 0 && data.cli.indexOf('week_capcut_worker') >= 0) {
            patchWorkshopShotPiece(slug, shotN, 'video');
          } else if (shotN > 0 && data.cli.indexOf('week_shot_audio_worker') >= 0) {
            patchWorkshopShotPiece(slug, shotN, 'audio');
          } else if (
            (data.cli.indexOf('flash_plates_run') >= 0 || data.cli.indexOf('flash_vertex_plates') >= 0)
            && data.cli.indexOf('--shot') < 0
          ) {
            patchWorkshopAllShotPieces(slug, 'plate');
          } else if (
            data.cli.indexOf('flash_plates_run') >= 0 && data.cli.indexOf('--shot') >= 0
          ) {
            const mShot = data.cli.match(/--shot(?:\s+|=)(\d+)/);
            const sn = mShot ? parseInt(mShot[1], 10) : shotN;
            if (sn > 0) patchWorkshopShotPiece(slug, sn, 'plate');
          } else if (data.cli.indexOf('flash_storyboard_openart') >= 0) {
            const mDoc = data.cli.match(/shot_pieces\/shot_(\d+)\//)
              || data.cli.match(/batch_(\d+)\.md/);
            const sn = mDoc ? parseInt(mDoc[1], 10) : shotN;
            if (sn > 0) patchWorkshopShotPiece(slug, sn, 'plate');
          }
        }
        if (data.cli && data.cli.indexOf('week_capcut_worker') >= 0) {
          const mShot2 = data.cli.match(/--render-shot\s+(\d+)/);
          const shotN2 = mShot2 ? parseInt(mShot2[1], 10) : 0;
          if (shotN2 > 0) {
            tail += '\n成片已寫 shot_pieces/shot_' + String(shotN2).padStart(2, '0') + '/movie.mp4';
            livePre.textContent = (outText || 'OK') + tail;
          } else if (data.cli.indexOf('--render-shots') >= 0) {
            tail += '\n全鏡 movie.mp4 已寫入 shot_pieces/shot_NN/（頁面應已就地更新播放器）';
            livePre.textContent = (outText || 'OK') + tail;
          }
        }
      }
      if (data.ok && data.cli && data.cli.indexOf('flash_manual_ai_bundle') >= 0 && slug) {
        const sm = data.cli.match(/--step\s+(K01|K03|P05|K06|FULL)/);
        const st = sm ? sm[1] : 'K01';
        appendManualAiBundleLocate(slug, st);
      }
      if (data.ok && data.cli && data.cli.indexOf('week_gsearch_public_prompt') >= 0 && slug) {
        const mG = data.cli.match(/--shot\s+(\d+)/);
        const snG = mG ? parseInt(mG[1], 10) : 0;
        if (snG > 0) {
          const relG = gsearchRelFromJobLog(outText) || '';
          if (relG) patchGsearchFlowShot(slug, snG, relG);
          appendGsearchPublicLocate(slug, snG, relG || '');
        }
      }
      if (data.ok && data.cli && data.cli.indexOf('--audio-only') >= 0 && slug && kit) {
        const tt = defaultTtsForSlug(slug);
        kit.tts_relpath = tt.relpath;
        kit.tts_href = tt.href;
        kit.has_tts = true;
      }
      if (data.ok && data.cli && data.cli.indexOf('--video-only') >= 0 && slug && kit) {
        const m = defaultMp4ForSlug(slug);
        kit.mp4_relpath = m.relpath;
        kit.mp4_href = m.href;
        kit.has_mp4 = true;
        kit.video_view_href = m.href;
        kit.can_view_video = true;
      }
      if (
        data.ok && data.cli && slug && kit
        && data.cli.indexOf('week_shot_audio_worker') >= 0
        && data.cli.indexOf('--merge-shots') >= 0
      ) {
        const t = defaultTtsForSlug(slug);
        kit.tts_relpath = t.relpath;
        kit.tts_href = t.href;
        kit.has_tts = true;
        patchWorkshopEpAutoListen(slug);
        tail += '\n整軌試聽 OK｜workshop 頂部播放器已更新（不必等重刷）。';
        if (livePre) livePre.textContent = (outText || 'OK') + tail;
      }
      return;
    }
    if (data.cli) {
      bodyEl.innerHTML = '';
      const cliEl = document.createElement('code');
      cliEl.className = 'lc-exec-cli';
      cliEl.textContent = '命令：\n' + data.cli;
      const logEl = document.createElement('pre');
      logEl.className = 'lc-exec-live';
      if (data.ok && data.cli && data.cli.indexOf('--audio-only') >= 0 && slug && kit) {
        const t = defaultTtsForSlug(slug);
        kit.tts_relpath = t.relpath;
        kit.tts_href = t.href;
        kit.has_tts = true;
        tail += '\n口播 OK｜可直接點「試聽口播」（不必等重刷）。';
      }
      if (data.ok && data.cli && data.cli.indexOf('--video-only') >= 0 && slug && kit) {
        const m = defaultMp4ForSlug(slug);
        kit.mp4_relpath = m.relpath;
        kit.mp4_href = m.href;
        kit.has_mp4 = true;
        kit.video_view_href = m.href;
        kit.can_view_video = true;
        tail += '\n動畫 OK｜可直接點「看片」（不必等重刷）。';
      }
      if (data.ok && data.cli && data.cli.indexOf('--merge-keywords-shots') >= 0 && slug && kit) {
        const kf = 'goods/week/' + slug + '/deliver/phase1_keywords_shots/keywords_full_shots.mp4';
        kit.keywords_full_relpath = kf;
        kit.keywords_full_href = outRelMediaHref(kf);
        kit.has_keywords_full = true;
        kit.can_view_video = true;
        tail += '\n併片 OK｜「試看」→ M11 併片長片（不必等重刷）。';
      }
      if (
        data.ok && data.cli && slug && kit
        && data.cli.indexOf('week_shot_audio_worker') >= 0
        && data.cli.indexOf('--merge-shots') >= 0
      ) {
        const t = defaultTtsForSlug(slug);
        kit.tts_relpath = t.relpath;
        kit.tts_href = t.href;
        kit.has_tts = true;
        patchWorkshopEpAutoListen(slug);
        tail += '\n整軌試聽 OK｜workshop 頂部播放器已更新（不必等重刷）。';
      }
      if (data.ok && data.cli && data.cli.indexOf('run_episode.sh') >= 0 && slug && kit
          && data.cli.indexOf('--audio-only') < 0 && data.cli.indexOf('--video-only') < 0
          && data.cli.indexOf('--upload-only') < 0 && data.cli.indexOf('--upload') < 0) {
        const t = defaultTtsForSlug(slug);
        kit.tts_relpath = t.relpath;
        kit.tts_href = t.href;
        kit.has_tts = true;
        const m = defaultMp4ForSlug(slug);
        kit.mp4_relpath = m.relpath;
        kit.mp4_href = m.href;
        kit.has_mp4 = true;
        kit.video_view_href = m.href;
        kit.can_view_video = true;
        tail += '\nM00 OK｜可試聽口播／試看影片（不必等重刷）。';
      }
      logEl.textContent = logText;
      bodyEl.appendChild(cliEl);
      bodyEl.appendChild(logEl);
      scrollExecPanelToLogEnd(logEl);
    } else {
      bodyEl.textContent = logText;
    }
    cmdsEl.classList.add('hidden');
    openPanel();
    scrollExecPanelToLogEnd(document.getElementById('lc-exec-live'));
    if (data.ok && data.cli && data.cli.indexOf('flash_manual_ai_bundle') >= 0 && slug) {
      const sm = data.cli.match(/--step\s+(K01|K03|P05|K06|FULL)/);
      const st = sm ? sm[1] : 'K01';
      appendManualAiBundleLocate(slug, st);
    }
    if (data.ok && data.cli && data.cli.indexOf('week_gsearch_public_prompt') >= 0 && slug) {
      const mG = data.cli.match(/--shot\s+(\d+)/);
      const snG = mG ? parseInt(mG[1], 10) : 0;
      if (snG > 0) {
        const relG = gsearchRelFromJobLog(outText) || '';
        if (relG) patchGsearchFlowShot(slug, snG, relG);
        appendGsearchPublicLocate(slug, snG, relG || '');
      }
    }
  }
  function mkManualAiLocateRow(slug, step) {
    const rel = manualAiBundleRel(slug, step);
    const row = document.createElement('div');
    row.className = 'lc-copy-row';
    const lab = document.createElement('strong');
    lab.textContent = 'bundle 路徑';
    const pre = document.createElement('code');
    pre.textContent = rel;
    const bf = document.createElement('button');
    bf.type = 'button';
    bf.className = 'lc-copy-btn';
    bf.textContent = '在 Finder 顯示';
    bf.addEventListener('click', () => revealWorkfile(rel, bf));
    const bv = document.createElement('button');
    bv.type = 'button';
    bv.className = 'lc-copy-btn';
    bv.textContent = '瀏覽器開檔';
    bv.addEventListener('click', () => window.open(relOutHref(rel), '_blank', 'noopener'));
    row.appendChild(lab);
    row.appendChild(pre);
    row.appendChild(bf);
    row.appendChild(bv);
    return row;
  }
  function openExecLivePanel(kit, slug, cli, jobId, opts) {
    const o = opts || {};
    const t = o.title
      || (kit && kitDisplayTitle(kit, slug))
      || (slug === '_sync_yt_' ? '同步 YT長片紀錄→goods/week' : '')
      || (slug === '_k01_' ? 'K01' : slug)
      || '執行';
    titleEl.textContent = t + '｜執行中';
    bodyEl.innerHTML = '';
    const cliEl = document.createElement('code');
    cliEl.className = 'lc-exec-cli';
    cliEl.textContent = '命令：\n' + (cli || '（啟動中）');
    const hint = document.createElement('p');
    hint.className = 'lc-exec-hint';
    if (slug === '_sync_yt_' || (cli && cli.indexOf('flash_yt_records_to_goods') >= 0)) {
      hint.textContent =
        '下方即時輸出（約 1.2 秒更新）｜只處理選定同步日｜可隨時「中斷」';
    } else if (cli && cli.indexOf('flash_storyboard_openart') >= 0) {
      hint.textContent =
        '下方即時輸出（約 1.2 秒更新）｜製圖等 OpenArt API 時會心跳；log＝本彈層／runs/o25_exec_jobs/';
    } else {
      let logName = '';
      if (cli && cli.indexOf('narration') >= 0) logName = 'worldlens_auto_narration.log';
      else if (cli && cli.indexOf('run_episode.sh') >= 0) logName = 'worldlens_run_episode.log';
      else if (cli && (cli.indexOf('mbp_auto_topic') >= 0 || cli.indexOf('flash_auto_topic') >= 0)) {
        logName = 'worldlens_auto_topic.log';
      }
      hint.textContent = logName
        ? ('下方即時輸出（約 1.2 秒更新）｜另開終端：tail -f cronlogs/' + logName)
        : '下方即時輸出（約 1.2 秒更新）｜log＝本彈層（runs/o25_exec_jobs/）';
    }
    const pre = document.createElement('pre');
    pre.className = 'lc-exec-live';
    pre.id = 'lc-exec-live';
    pre.textContent = 'job ' + (jobId || '') + ' 啟動中…\n';
    bodyEl.appendChild(cliEl);
    bodyEl.appendChild(hint);
  if (o.cancelable && jobId) {
      const row = document.createElement('div');
      row.className = 'lc-job-cancel-row';
      const cancelBtn = document.createElement('button');
      cancelBtn.type = 'button';
      cancelBtn.className = 'lc-job-cancel-btn';
      cancelBtn.id = 'lc-job-cancel-btn';
      cancelBtn.textContent = '中斷執行';
      cancelBtn.addEventListener('click', () => cancelO25Job(jobId, cancelBtn));
      row.appendChild(cancelBtn);
      bodyEl.appendChild(row);
    }
    bodyEl.appendChild(pre);
    cmdsEl.classList.add('hidden');
    openPanel();
    return pre;
  }
  function wireJobCancel(jobId) {
    const jid = String(jobId || '').trim();
    if (!jid || jid === '啟動…') return;
    let row = document.querySelector('.lc-job-cancel-row');
    if (!row) {
      const hint = bodyEl.querySelector('.lc-exec-hint');
      row = document.createElement('div');
      row.className = 'lc-job-cancel-row';
      if (hint && hint.nextSibling) bodyEl.insertBefore(row, hint.nextSibling);
      else bodyEl.appendChild(row);
    }
    row.innerHTML = '';
    const cancelBtn = document.createElement('button');
    cancelBtn.type = 'button';
    cancelBtn.className = 'lc-job-cancel-btn';
    cancelBtn.id = 'lc-job-cancel-btn';
    cancelBtn.textContent = '中斷執行';
    cancelBtn.addEventListener('click', () => cancelO25Job(jid, cancelBtn));
    row.appendChild(cancelBtn);
  }
  async function cancelO25Job(jobId, btn) {
    const jid = String(jobId || '').trim();
    if (!jid || jid === '啟動…') {
      if (btn) btn.textContent = '尚無 job｜等啟動…';
      return;
    }
    const cfg = getO25Exec();
    if (btn) { btn.disabled = true; btn.textContent = '送信中斷…'; }
    try {
      const r = await fetch(
        cfg.base + '/v1/job/' + encodeURIComponent(jid) + '/cancel',
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ confirm: true }),
        },
      );
      const data = await r.json().catch(() => ({}));
      if (btn) {
        btn.textContent = data.ok ? '已送中斷' : '中斷失敗';
      }
      if (!data.ok && (data.error === 'not_found' || data.error === 'job_not_found')) {
        if (btn) {
          btn.textContent = 'job 已結束或 sidecar 已重啟';
          btn.title = '關閉本彈層即可；長任務請終端 tail runs/o25_exec_jobs/*.log';
        }
      }
    } catch (e) {
      if (btn) { btn.disabled = false; btn.textContent = '中斷（重試）'; }
    }
  }
  function isO25LongCli(cli) {
    return !!(cli && (
      cli.indexOf('mbp_auto_topic.sh') >= 0 ||
      cli.indexOf('mbp_auto_narration_once.sh') >= 0 ||
      cli.indexOf('flash_auto_narration_once.sh') >= 0 ||
      cli.indexOf('flash_auto_full_once.sh') >= 0 ||
      cli.indexOf('run_episode.sh') >= 0
    ));
  }
  async function pollO25Job(jobId, cli, slug, kit, opts) {
    const cfg = getO25Exec();
    const o = opts || {};
    if (o.skipOpen) {
      const pre = document.getElementById('lc-exec-live');
      if (pre) pre.textContent = 'job ' + jobId + ' 啟動中…\n';
      if (o.cancelable) wireJobCancel(jobId);
    } else {
      openExecLivePanel(kit, slug, cli, jobId, {
        cancelable: !!o.cancelable,
        title: o.title,
      });
    }
    let status = 'running';
    while (status === 'running') {
      await new Promise((r) => setTimeout(r, 1200));
      try {
        const r = await fetch(cfg.base + '/v1/job/' + encodeURIComponent(jobId));
        const data = await r.json().catch(() => ({}));
        if (!r.ok) {
          const pre = document.getElementById('lc-exec-live');
          if (pre) {
            if (r.status === 404 && data.error === 'job_not_found') {
              pre.textContent += (
                '\n[job 不在 sidecar 記憶體｜可能已跑完或重啟過 o25-exec]\n'
                + '→ runs/o25_exec_jobs/' + jobId + '.log\n'
                + '→ 或終端手跑同一條 CLI\n'
              );
            } else {
              pre.textContent += '\n[poll 失敗 HTTP ' + r.status + '｜請重啟 o25_local_exec.py]\n';
            }
          }
          const stopBtn = document.getElementById('lc-job-cancel-btn');
          if (stopBtn) stopBtn.disabled = true;
          return data;
        }
        status = data.status || 'running';
        const pre = document.getElementById('lc-exec-live');
        if (pre) {
          const txt = data.log != null ? data.log : '';
          pre.textContent = txt || ('job ' + jobId + ' 執行中…\n');
          scrollExecPanelToLogEnd(pre);
        }
        const stopBtn = document.getElementById('lc-job-cancel-btn');
        if (stopBtn && status !== 'running') stopBtn.disabled = true;
        if (status === 'done' || status === 'cancelled') {
          data.cli = cli;
          if (typeof o.onFinish === 'function') {
            o.onFinish(data);
          }
          if (slug === '_sync_yt_') {
            presentSyncYtJobResult(data);
          } else {
            presentExecResult(kit, slug, data);
          }
          return data;
        }
      } catch (e) {
        const pre = document.getElementById('lc-exec-live');
        if (pre) pre.textContent += '\n[poll 中斷：' + String(e) + ']\n';
        return null;
      }
    }
    return null;
  }
  function formatO25ResponseLog(data) {
    if (!data) return '（無回應）';
    if (data.log) return String(data.log);
    const lines = [];
    if (data.stdout) lines.push(String(data.stdout));
    if (data.error) lines.push('error: ' + data.error);
    if (data.reason) lines.push('reason: ' + data.reason);
    if (data.imported && data.imported.length) {
      lines.push('imported: ' + data.imported.join('、'));
    }
    if (data.n != null) lines.push('n=' + data.n);
    if (lines.length) return lines.join('\n');
    try {
      return JSON.stringify(data, null, 2);
    } catch (_e) {
      return String(data);
    }
  }
  function openO25ResponsePanel(title, cliHint, data) {
    const ok = !!(data && data.ok);
    titleEl.textContent = title + (ok ? '｜完成' : '｜失敗');
    bodyEl.innerHTML = '';
    if (cliHint) {
      const cliEl = document.createElement('code');
      cliEl.className = 'lc-exec-cli';
      cliEl.textContent = cliHint;
      bodyEl.appendChild(cliEl);
    }
    const pre = document.createElement('pre');
    pre.className = 'lc-exec-live';
    pre.id = 'lc-exec-live';
    pre.textContent = formatO25ResponseLog(data);
    bodyEl.appendChild(pre);
    cmdsEl.classList.add('hidden');
    openPanel();
    scrollExecPanelToLogEnd(pre);
  }
  async function runO25JobFromPost(opts) {
    const cfg = getO25Exec();
    const title = opts.title || '執行';
    const cliHint = opts.cliHint || opts.url || '';
    const slug = opts.slug || '_admin_';
    const prevText = opts.btn ? opts.btn.textContent : '';
    if (!(await pingO25Exec())) {
      if (opts.btn) opts.btn.textContent = '須 o25';
      return null;
    }
    if (opts.btn) { opts.btn.disabled = true; opts.btn.textContent = '啟動…'; }
    openExecLivePanel(null, slug, cliHint, '…', { title, cancelable: false });
    try {
      const r = await fetch(cfg.base + opts.url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(opts.body || { confirm: true }),
      });
      const data = await r.json().catch(() => ({}));
      if (data.async && data.job_id) {
        openExecLivePanel(null, data.slug || slug, data.cli || cliHint, data.job_id, {
          title,
          cancelable: true,
        });
        await pollO25Job(
          data.job_id,
          data.cli || cliHint,
          data.slug || slug,
          opts.kit || null,
          {
            skipOpen: true,
            cancelable: true,
            title,
            onFinish: (j) => {
              if (opts.btn) {
                opts.btn.disabled = false;
                if (typeof opts.onBtnText === 'function') {
                  opts.onBtnText(j, opts.btn, prevText);
                } else if (j && j.ok) {
                  opts.btn.textContent = opts.doneLabel || '完成';
                } else {
                  opts.btn.textContent = prevText;
                }
              }
            },
          },
        );
        return data;
      }
      openO25ResponsePanel(title, cliHint, Object.assign({ ok: r.ok && data.ok !== false }, data));
      if (opts.btn) {
        opts.btn.disabled = false;
        opts.btn.textContent = prevText;
      }
      if (!data.async && data.ok && typeof window.__lcApplyPostData === 'function') {
        window.__lcApplyPostData(data);
      }
      return data;
    } catch (_e) {
      if (opts.btn) {
        opts.btn.disabled = false;
        opts.btn.textContent = prevText;
      }
      openO25ResponsePanel(title, cliHint, { ok: false, error: String(_e) });
      return null;
    }
  }
  function presentSyncYtJobResult(data) {
    const cancelled = data && data.status === 'cancelled';
    titleEl.textContent = '同步 YT→goods｜' + (cancelled ? '已中斷' : (data.ok ? '完成' : '失敗'));
    const log = (data && (data.log || data.stdout)) || '';
    const tail = cancelled
      ? '\n\n已送中斷；已寫入的收據／樹保留。'
      : (data && data.ok
        ? '\n\n已用執行回應更新 UI（POST snapshot｜不 timer 拉 JSON）。'
        : '\n\n請看 log；必要時重啟 o25 並確認 sidecar ≥0.12。');
    const pre = document.getElementById('lc-exec-live');
    if (pre && log) pre.textContent = log + tail;
    else if (pre) pre.textContent = (log || '（無輸出）') + tail;
    scrollExecPanelToLogEnd(pre);
    cmdsEl.classList.add('hidden');
    if (!cancelled && data && data.ok && typeof window.__lcApplyPostData === 'function') {
      window.__lcApplyPostData(data);
    }
  }
  async function runO25CliConfirmed(cli, slug, kit) {
    if (!cli) return;
    if (o25ExecInFlight) return;
    o25ExecInFlight = true;
    setExecButtonsDisabled(true);
    let healthy = false;
    try {
      healthy = await pingO25Exec();
    } catch (e) {}
    if (!healthy) {
      o25ExecInFlight = false;
      setExecButtonsDisabled(false);
      showSidecarMissing();
      return;
    }
    openExecLivePanel(kit, slug, cli, '啟動…', { cancelable: false });
    let data;
    try {
      const res = await execO25Cli(cli, slug);
      data = res.data;
    } catch (e) {
      o25ExecInFlight = false;
      setExecButtonsDisabled(false);
      titleEl.textContent = '本機執行｜失敗';
      bodyEl.textContent = '無法啟動 job：' + String(e) + '\n請確認 o25_local_exec.py 已啟動。';
      cmdsEl.classList.add('hidden');
      openPanel();
      return;
    }
    if (!data || data.error) {
      titleEl.textContent = '本機執行｜拒絕';
      let errBody = (data && (data.error || data.log)) || 'sidecar 拒絕執行';
      if (data && data.error === 'cli_not_allowed') {
        const denied = (data.cli || cli || '').trim();
        errBody = 'cli_not_allowed（sidecar 白名單未含此命令）';
        if (denied) {
          errBody += '\n\n命令：\n' + denied;
        }
        errBody += (
          '\n\n① OUT 根重啟：\n'
          + 'python3 ops/system/o25_local_exec.py --stop\n'
          + 'python3 ops/system/o25_local_exec.py\n'
          + '② 瀏覽器強刷 O25（Cmd+Shift+R）\n'
          + '③ 仍拒絕＝終端貼上「命令」手跑，或把整段貼 chat。'
        );
        try {
          const hv = await fetch(getO25Exec().base + '/v1/health').then((r) => r.json());
          if (hv && hv.version) {
            errBody += '\n\nsidecar version：' + hv.version;
          }
        } catch (_e) { /* ignore */ }
      }
      bodyEl.textContent = errBody;
      cmdsEl.classList.add('hidden');
      openPanel();
      o25ExecInFlight = false;
      setExecButtonsDisabled(false);
      return;
    }
    if (data.async && data.job_id) {
      try {
        await pollO25Job(data.job_id, cli, slug, kit, {
          skipOpen: true,
          cancelable: true,
        });
      } finally {
        o25ExecInFlight = false;
        setExecButtonsDisabled(false);
      }
      return;
    }
    if (cli) data.cli = cli;
    presentExecResult(kit, slug, data);
    o25ExecInFlight = false;
    setExecButtonsDisabled(false);
  }
  function confirmShotNFromCli(cli) {
    const m = String(cli || '').match(/--render-shot(?:\s+|=)(\d+)/);
    return m ? parseInt(m[1], 10) : 0;
  }
  function confirmIoLines(code, slug, cli, kit) {
    /* 確認窗必列完整輸入／輸出｜方便 Plan B 手備（M01／M10＝$0）
       併片／併音＝只列真正吃的檔（禁套用渲一鏡的 compose／plate／narr） */
    const out = [];
    const sCli = String(cli || '');
    const shotN = confirmShotNFromCli(cli);
    const nn = shotN > 0 ? String(shotN).padStart(2, '0') : '';
    const piece = 'goods/week/' + slug + '/deliver/shot_pieces/shot_' + nn;
    const fs = (shotN > 0 && kit) ? (flowShot(kit, shotN) || {}) : {};
    const freeHint = (code === 'M01' || code === 'M10' || code === 'M11')
      ? '｜$0｜可手備輸入後再跑／或手丟輸出檔跳過'
      : '';

    /* M11 併關鍵字成片＝concat keywords_shot → keywords_full_shots.mp4 */
    if (/week_compose_keywords_render|week_capcut_worker/.test(sCli)
      && /--merge-keywords-shots\b/.test(sCli)) {
      out.push('【輸入｜只吃各鏡 keywords_shot mp4｜$0 concat】');
      const shots = shotListForKit(kit, 'video') || [];
      let nOk = 0;
      if (!shots.length) {
        out.push('· goods/week/' + slug + '/deliver/phase1_keywords_shots/keywords_shot_NN.mp4');
      } else {
        shots.forEach(function (sh) {
          const sid = Number(sh.id) || 0;
          if (sid < 1) return;
          const sn = String(sid).padStart(2, '0');
          const rel = sh.keywords_video_relpath
            || ('goods/week/' + slug + '/deliver/phase1_keywords_shots/keywords_shot_' + sn + '.mp4');
          const has = !!(sh.has_keywords_mp4);
          if (has) nOk += 1;
          out.push('· [' + (has ? '有' : '缺') + '] ' + rel);
        });
      }
      out.push('【輸出｜跑完應有】');
      out.push(
        '· goods/week/' + slug + '/deliver/phase1_keywords_shots/keywords_full_shots.mp4'
        + '（相容 deliver/output_phase1/）'
      );
      if (shots.length) {
        out.push('現況：有片 ' + nOk + '/' + shots.length
          + (nOk < shots.length ? '｜缺鏡先 M11 渲 keywords_shot' : '｜可併'));
      }
      return out;
    }
    /* 舊併片：movie.mp4 → yt_upload（手動 CLI；workshop 主鈕＝keywords_full_shots） */
    if (/week_capcut_worker/.test(sCli) && /--merge-shots\b/.test(sCli)) {
      out.push('【輸入｜只吃各鏡 movie.mp4｜$0 concat】');
      const shots = shotListForKit(kit, 'video') || [];
      let nOk = 0;
      if (!shots.length) {
        out.push('· goods/week/' + slug + '/deliver/shot_pieces/shot_NN/movie.mp4');
      } else {
        shots.forEach(function (sh) {
          const sid = Number(sh.id) || 0;
          if (sid < 1) return;
          const sn = String(sid).padStart(2, '0');
          const rel = sh.video_relpath
            || ('goods/week/' + slug + '/deliver/shot_pieces/shot_' + sn + '/movie.mp4');
          const st = sh.has_mp4 ? '有' : '缺';
          if (sh.has_mp4) nOk += 1;
          out.push('· [' + st + '] ' + rel);
        });
      }
      out.push('【輸出｜跑完應有】');
      out.push('· goods/week/' + slug + '/deliver/yt_upload.mp4');
      out.push('作法：ffmpeg concat copy｜不重掛 ep_auto｜不重燒 ASS｜覆寫前 archive');
      if (shots.length) {
        out.push('現況：有片 ' + nOk + '/' + shots.length
          + (nOk < shots.length ? '｜缺鏡先③錄像或手丟 movie.mp4' : '｜可併'));
      }
      return out;
    }
    /* 合併分鏡口播＝各鏡 audio.mp3 → ep_auto（試聽；YT 不靠此） */
    if (/week_shot_audio_worker/.test(sCli) && /--merge-shots\b/.test(sCli)) {
      out.push('【輸入｜只吃各鏡 audio.mp3｜$0 concat】');
      const shots = shotListForKit(kit, 'audio') || [];
      let nOk = 0;
      if (!shots.length) {
        out.push('· goods/week/' + slug + '/deliver/shot_pieces/shot_NN/audio.mp3');
      } else {
        shots.forEach(function (sh) {
          const sid = Number(sh.id) || 0;
          if (sid < 1) return;
          const sn = String(sid).padStart(2, '0');
          const rel = sh.audio_relpath
            || ('goods/week/' + slug + '/deliver/shot_pieces/shot_' + sn + '/audio.mp3');
          if (sh.has_mp3) nOk += 1;
          out.push('· [' + (sh.has_mp3 ? '有' : '缺') + '] ' + rel);
        });
      }
      out.push('【輸出｜跑完應有】');
      out.push('· goods/week/' + slug + '/audio/ep_auto_1p2x.mp3（試聽整軌｜YT 不吃）');
      out.push('作法：串接各鏡 mp3｜不重跑 TTS｜不讀講稿／memo');
      if (shots.length) {
        out.push('現況：有音 ' + nOk + '/' + shots.length
          + (nOk < shots.length ? '｜缺鏡先①口播或手丟 audio.mp3' : '｜可併'));
      }
      return out;
    }
    /* 渲染全部鏡＝每鏡 plate＋mp3→movie；列各鏡現況｜禁套併片／舊整集 M10 */
    if (/week_capcut_worker/.test(sCli) && /--render-shots\b/.test(sCli) && shotN < 1) {
      out.push('【輸入｜每鏡須有｜$0 ffmpeg×N】');
      const shots = shotListForKit(kit, 'video') || [];
      let nReady = 0;
      if (!shots.length) {
        out.push('· shot_NN/audio.mp3＋plate.png＋compose／memo');
      } else {
        shots.forEach(function (sh) {
          const sid = Number(sh.id) || 0;
          if (sid < 1) return;
          const sn = String(sid).padStart(2, '0');
          const base = 'goods/week/' + slug + '/deliver/shot_pieces/shot_' + sn;
          const hasA = !!sh.has_mp3;
          const hasP = !!sh.has_frame;
          const hasOut = !!sh.has_mp4;
          if (hasA && hasP) nReady += 1;
          out.push(
            '· 鏡' + sn
            + '｜mp3=' + (hasA ? '有' : '缺')
            + '｜plate=' + (hasP ? '有' : '缺')
            + '｜movie=' + (hasOut ? '有(將覆寫)' : '無')
            + '｜' + base + '/'
          );
        });
      }
      out.push('【輸出｜跑完應有】');
      out.push('· deliver/shot_pieces/shot_NN/movie.mp4（各鏡｜含音＋字）');
      out.push('不做：不併 keywords_full_shots（下一步【併keywords_full_shots】）');
      if (shots.length) {
        out.push('現況：可渲(mp3+plate) ' + nReady + '/' + shots.length);
      }
      return out;
    }
    /* 錄製全部分鏡口播＝每鏡 TTS→audio.mp3｜禁套合併／舊整集 M01 */
    if (/week_shot_audio_worker/.test(sCli) && /--render-shots\b/.test(sCli) && shotN < 1) {
      out.push('【輸入｜每鏡須有｜$0 TTS×N】');
      const shots = shotListForKit(kit, 'audio') || [];
      let nHas = 0;
      if (!shots.length) {
        out.push('· shot_NN/narration.txt 或 memo／hormone 切段');
      } else {
        shots.forEach(function (sh) {
          const sid = Number(sh.id) || 0;
          if (sid < 1) return;
          const sn = String(sid).padStart(2, '0');
          const narr = sh.narration_piece_rel
            || ('goods/week/' + slug + '/deliver/shot_pieces/shot_' + sn + '/narration.txt');
          const outMp3 = sh.audio_relpath
            || ('goods/week/' + slug + '/deliver/shot_pieces/shot_' + sn + '/audio.mp3');
          if (sh.has_mp3) nHas += 1;
          out.push(
            '· 鏡' + sn
            + '｜in ' + narr
            + '｜out ' + outMp3
            + '｜現=' + (sh.has_mp3 ? '有mp3(將覆寫)' : '無mp3')
          );
        });
      }
      out.push('【輸出｜跑完應有】');
      out.push('· deliver/shot_pieces/shot_NN/audio.mp3（各鏡）');
      out.push('不做：不併 ep_auto（那是【合併分鏡口播】）');
      if (shots.length) {
        out.push('現況：已有 mp3 ' + nHas + '/' + shots.length);
      }
      return out;
    }

    /* L35 外AI包＝只產 bundle｜≠ P05 本機寫整檔 */
    if (code === 'L35' || (/flash_manual_ai_bundle/.test(sCli) && /--step\s+P05\b/.test(sCli))) {
      out.push('【輸入｜打包進 bundle｜$0】');
      out.push('· goods/week/' + slug + '/topic/CURRENT.md（現況）');
      out.push('· goods/week/' + slug + '/audio/narration_*.txt（現況）');
      out.push('· ops/template/WEEK/prompts／P05 相關分檔');
      out.push('【輸出｜跑完應有】');
      out.push('· ops/template/WEEK/export/manual_ai/' + slug + '/P05_bundle.md');
      out.push('不做：不寫 deliver/memo／compose（那是 P05 本機寫整檔）');
      return out;
    }
    /* L36 拆鏡＝整檔→shot_pieces｜$0｜禁套 P05 寫作 AI */
    if (code === 'L36' || (/flash_shot_pieces/.test(sCli) && /--export\b/.test(sCli))) {
      const base = 'goods/week/' + slug + '/deliver/';
      out.push('【輸入｜整檔｜$0 只拆檔】');
      out.push('· ' + base + 'storyboard_memo_v14.md');
      out.push('· ' + base + 'storyboard_compose.v1.json');
      out.push('【輸出｜跑完應有】');
      out.push('· ' + base + 'shot_pieces/shot_NN/{memo.md,compose.json,narration.txt,…}');
      out.push('不做：不製 plate、不跑 TTS／ffmpeg、不代 split openart');
      return out;
    }
    /* P05 本機寫整檔＝topic＋講稿→memo＋compose｜不拆鏡 */
    if (code === 'P05' && /flash_write_ai_run|flash_vertex_storyboard|flash_auto_storyboard/.test(sCli)) {
      out.push('【輸入｜跑前須有｜寫作 AI】');
      out.push('· goods/week/' + slug + '/topic/CURRENT.md');
      out.push('· goods/week/' + slug + '/audio/narration_v2_hormone.txt');
      out.push('分派＝' + ((typeof writeAiProviderLabel === 'function')
        ? writeAiProviderLabel() : 'write_ai.config') + '／stages.storyboard');
      out.push('【輸出｜跑完應有】');
      out.push('· goods/week/' + slug + '/deliver/storyboard_memo_v14.md');
      out.push('· goods/week/' + slug + '/deliver/storyboard_compose.v1.json');
      out.push('不做：不拆 shot_pieces（下一步 L36）｜不產 plate（L38）');
      return out;
    }
    /* L38 全鏡／單鏡製圖 */
    if (code === 'L38' || /flash_plates_run|flash_vertex_plates|flash_storyboard_openart/.test(sCli)) {
      const mShot = sCli.match(/--shot(?:\s+|=)(\d+)/);
      const one = mShot ? parseInt(mShot[1], 10) : 0;
      out.push('【輸入｜製 plate｜stages.plates】');
      if (one > 0) {
        const sn = String(one).padStart(2, '0');
        const b = 'goods/week/' + slug + '/deliver/shot_pieces/shot_' + sn;
        out.push('· ' + b + '/memo.md（或 compose）｜vertex');
        out.push('· ' + b + '/openart.md（僅 openart 路｜缺＝MISS）');
        out.push('【輸出】');
        out.push('· ' + b + '/plate_layout.v1.json（vertex）＋ plate.png');
      } else {
        out.push('· 先有 L36 shot_pieces（vertex：memo／compose；openart：另須 openart.md）');
        const shots = shotListForKit(kit, 'video') || [];
        let nPlate = 0;
        shots.forEach(function (sh) {
          const sid = Number(sh.id) || 0;
          if (sid < 1) return;
          const sn = String(sid).padStart(2, '0');
          if (sh.has_frame) nPlate += 1;
          out.push(
            '· 鏡' + sn + '｜plate=' + (sh.has_frame ? '有(將覆寫)' : '無')
            + '｜goods/week/' + slug + '/deliver/shot_pieces/shot_' + sn + '/plate.png'
          );
        });
        if (shots.length) out.push('現況：有 plate ' + nPlate + '/' + shots.length);
        out.push('【輸出】各鏡 plate.png（＋vertex 另寫 plate_layout.v1.json）');
      }
      out.push('不做：不寫 memo／不拆鏡／不 TTS');
      return out;
    }

    if (code === 'M01' && shotN > 0) {
      out.push('【輸入｜跑前須有' + freeHint + '】');
      out.push('· ' + (fs.narration_piece_rel || (piece + '/narration.txt'))
        + '（正路｜無則 memo 切段／hormone）');
      if (fs.memo_piece_rel) out.push('· ' + fs.memo_piece_rel);
      const horm = fs.narration_hormone_rel
        || ('goods/week/' + slug + '/audio/narration_v2_hormone.txt');
      out.push('· ' + horm + '（整集講稿｜切段來源）');
      out.push('【輸出｜跑完應有】');
      out.push('· ' + (fs.audio_relpath || (piece + '/audio.mp3')));
      out.push('【現況】' + (fs.has_mp3 ? '已有 audio.mp3（再跑＝覆寫前 archive）' : '尚無 mp3｜手丟或跑 TTS'));
      out.push('下一步：聽完 → ③關鍵字｜M11（同鏡）');
      return out;
    }
    if (code === 'M10' && shotN > 0) {
      out.push('【輸入｜跑前須有' + freeHint + '】');
      const vin = (fs.video_inputs && fs.video_inputs.required) || {};
      const reqPaths = [];
      Object.keys(vin).forEach(function (k) {
        const v = vin[k];
        if (typeof v === 'string' && v) reqPaths.push(v);
        else if (v && v.path) reqPaths.push(v.path);
      });
      if (reqPaths.length) {
        reqPaths.forEach(function (p) { out.push('· ' + p); });
      } else {
        out.push('· ' + (fs.compose_piece_rel || (piece + '/compose.json')));
        out.push('· ' + (fs.frame_relpath || (piece + '/plate.png')));
        out.push('· ' + (fs.audio_relpath || (piece + '/audio.mp3')));
        if (fs.narration_piece_rel) out.push('· ' + fs.narration_piece_rel);
      }
      out.push('【輸出｜跑完應有】');
      out.push('· ' + (fs.video_relpath || (piece + '/movie.mp4')));
      out.push('【現況】' + (fs.has_mp4 ? '已有 movie.mp4（再跑＝覆寫前 archive）'
        : ((fs.has_mp3 ? '有 mp3｜可渲' : '缺 mp3｜先①口播或手丟'))));
      out.push('全鏡審過 →【併keywords_full_shots】（M11）｜或手蓋 keywords_full_shots.mp4');
      return out;
    }
    if (code === 'M11' && shotN > 0) {
      const kwOut = fs.keywords_video_relpath
        || ('goods/week/' + slug + '/deliver/phase1_keywords_shots/keywords_shot_' + nn + '.mp4');
      out.push('【輸入｜跑前須有' + freeHint + '】');
      out.push('· ' + (piece + '/audio.mp3'));
      out.push('· ' + (piece + '/compose.json（鏡名→keywords；可手補 keywords[]）'));
      out.push('【輸出｜跑完應有】');
      out.push('· ' + kwOut);
      out.push('【現況】' + (fs.has_keywords_mp4
        ? '已有 keywords_shot（再跑＝覆寫前 archive）'
        : (fs.has_mp3 ? '可渲（compose 鏡名）' : '缺 mp3｜先①口播')));
      out.push('全鏡審過 →【併keywords_full_shots】');
      return out;
    }

    const ioAll = getStepIo();
    const spec = (code && ioAll[code]) || null;
    if (!spec) return out;
    out.push('【輸入｜跑前須有' + freeHint + '】');
    const inputs = spec.inputs || [];
    if (!inputs.length) out.push('· （見工人／CLI）');
    inputs.forEach(function (x) {
      out.push('· ' + String(x).replace(/<slug>/g, slug));
    });
    out.push('【輸出｜跑完應有】');
    const outputs = spec.outputs || [];
    if (!outputs.length) out.push('· （見工人／CLI）');
    outputs.forEach(function (x) {
      out.push('· ' + String(x).replace(/<slug>/g, slug));
    });
    if (code === 'M01' || code === 'M10' || code === 'M11') {
      out.push('Plan B：可手替／手丟上列路徑後再按確定｜或跳過本 CLI 直接備好輸出檔');
    }
    return out;
  }
  function briefConfirmLines(opts) {
    const slug = opts.slug;
    const kit = opts.kit || {};
    const cli = String(opts.cli || '').trim();
    const code = cliCmdName(cli);
    const out = [
      '產品ID：' + slug,
      '標題：' + (kitDisplayTitle(kit, slug) || '（無）'),
    ];
    if (code) {
      out.push(
        '代號：' + code
        + ((code === 'M01' || code === 'M10') ? '｜$0（TTS／ffmpeg）' : '')
      );
    }
    (opts.lines || []).forEach((line) => {
      if (!line) return;
      if (line.startsWith('命令：')) return;
      if (line.startsWith('產品ID：') || line.startsWith('標題：')) return;
      if (line.startsWith('代號：')) return;
      if (
        line.startsWith('Studio handle') ||
        line.startsWith('YouTube UC：') ||
        line.startsWith('OAuth 必登') ||
        line.startsWith('金鑰目錄') ||
        line.startsWith('執行後 log')
      ) {
        return;
      }
      if (line.startsWith('參數 ')) {
        out.push('頻道 ' + line.replace(/^參數\s+/, ''));
        return;
      }
      /* I/O／路徑禁截斷｜手備輸入要看全路徑 */
      out.push(String(line));
    });
    const ioLines = confirmIoLines(code, slug, cli, kit);
    if (ioLines.length) {
      out.push('');
      ioLines.forEach(function (ln) { out.push(ln); });
    }
    if (cli) {
      out.push('');
      out.push('命令：');
      out.push(cli);
    } else {
      out.push('（無 CLI｜執行後見 log）');
    }
    return out;
  }
  function offerO25ExecConfirm(opts) {
    const slug = opts.slug;
    const kit = opts.kit || { title: opts.title || slug };
    const cli = opts.cli;
    const code = cliCmdName(cli);
    let title = opts.title || '確認本機執行';
    if (code && String(title).indexOf(code) < 0) title = title + '｜' + code;
    openConfirm({
      title: title,
      okLabel: opts.okLabel || '確定執行',
      lines: briefConfirmLines(opts),
      onOk: () => runO25CliConfirmed(cli, slug, kit),
    });
  }
  function appendOpenArtInlineBlock(cmdsEl, slug, kit, fs, nn) {
    const cliOa = String(fs.cli_openart || '').trim();
    if (!cliOa) return;
    const oaDoc = String(fs.openart_batch_rel || '').trim();
    const preview = String(fs.openart_batch_preview || '').trim();
    const block = document.createElement('div');
    block.className = 'lc-openart-inline';
    const outcome = document.createElement('p');
    outcome.className = 'lc-exec-hint lc-openart-outcome';
    const batchName = oaDoc ? oaDoc.split('/').pop() : ('batch_' + nn + '.md');
    outcome.innerHTML =
      '<strong>會發生：</strong>o25-exec 跑 OpenArt，讀 <code>' + esc(batchName)
      + '</code> 內下方 prompt → 寫入 <code>deliver/shot_pieces/shot_'
      + esc(nn) + '/plate.png</code>（一鏡一夾｜覆寫前 archive｜燒 credits）';
    block.appendChild(outcome);
    const split = document.createElement('div');
    split.className = 'lc-openart-split';
    if (preview) {
      const pre = document.createElement('pre');
      pre.className = 'lc-openart-prompt-preview';
      pre.textContent = preview;
      split.appendChild(pre);
    } else {
      const miss = document.createElement('p');
      miss.className = 'lc-exec-hint';
      miss.textContent = '（無 prompt 預覽｜確認 batch 檔存在）';
      split.appendChild(miss);
    }
    const actCol = document.createElement('div');
    actCol.className = 'lc-openart-actions';
    const lab = document.createElement('strong');
    lab.textContent = '⓪｜製圖';
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'lc-exec-btn lc-openart-run-btn';
    b.textContent = 'OpenArt';
    b.title = cliOa;
    b.addEventListener('click', function () {
      if (o25ExecInFlight) return;
      offerO25ExecConfirm(o25ExecOpts(slug, kit, cliOa, '確認 鏡 ' + nn + ' OpenArt 製圖', [
        'prompt 已列在左側；確定後經 o25-exec 本機執行。',
        '產出 deliver/shot_pieces/shot_' + nn + '/plate.png（一鏡一夾｜覆寫前 archive｜燒 credits）。',
      ]));
    });
    actCol.appendChild(lab);
    actCol.appendChild(b);
    if (oaDoc) {
      const ed = document.createElement('a');
      ed.className = 'lc-io-link';
      ed.href = '#';
      ed.dataset.rel = oaDoc;
      ed.textContent = batchName;
      actCol.appendChild(ed);
    }
    split.appendChild(actCol);
    block.appendChild(split);
    cmdsEl.appendChild(block);
  }
  function mkO25ExecRow(label, btnLabel, opts) {
    const row = document.createElement('div');
    row.className = 'lc-exec-row';
    const lab = document.createElement('strong');
    const code = cliCmdName(opts && opts.cli);
    let labText = label || '方式 C｜本機執行';
    if (code && labText.indexOf(code) < 0) labText = labText + '｜' + code;
    lab.textContent = labText;
    if (code) lab.title = '代號＝' + code;
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'lc-exec-btn';
    b.textContent = btnLabel || '執行（須確認）';
    if (code) b.title = code;
    b.addEventListener('click', () => {
      if (o25ExecInFlight) return;
      offerO25ExecConfirm(opts);
    });
    row.appendChild(lab);
    row.appendChild(b);
    return row;
  }
  function channelVerifyLines(ch) {
    if (!ch) return [];
    if (ch.error) return ['【頻道對帳】解析失敗：' + ch.error];
    const lines = [
      '【頻道對帳｜CHANNEL_CATALOG】',
      '參數 ' + (ch.ref || '?') + ' → 鍵 ' + ch.channel_key
        + '｜槽 ' + (ch.slot || '—') + '｜' + (ch.label || ''),
    ];
    if (ch.handle) lines.push('Studio handle：' + ch.handle);
    if (ch.youtube_channel_id) lines.push('YouTube UC：' + ch.youtube_channel_id);
    if (ch.gmail) lines.push('OAuth 必登：' + ch.gmail + '（否則可能誤上別頻道）');
    if (ch.secrets_uri) lines.push('金鑰目錄：' + ch.secrets_uri);
  if (ch.banner) lines.push(ch.banner);
    lines.push('執行後 log 須見「上載歸屬 UC=」＝上列 YouTube UC');
    return lines;
  }
  function channelVerifyBrief(ch) {
    if (!ch) return [];
    if (ch.error) return ['頻道：解析失敗'];
    const bit =
      (ch.ref || '?') + '→' + (ch.label || ch.channel_key || '?')
      + (ch.handle ? ' ' + ch.handle : '');
    const uc = ch.youtube_channel_id
      ? '｜' + String(ch.youtube_channel_id).slice(0, 14) + '…'
      : '';
    return ['【頻道】' + bit + uc];
  }
  function o25ExecOpts(slug, kit, cli, title, extraLines) {
    return {
      slug,
      kit,
      cli,
      title,
      lines: (extraLines || []).concat([
        '產品ID：' + slug,
        '標題：' + (kitDisplayTitle(kit, slug) || '（無）'),
        '命令：' + cli,
      ]),
    };
  }
  function defaultTtsForSlug(slug) {
    if (!slug) return { relpath: '', href: '' };
    const rel = 'goods/week/' + slug + '/audio/ep_auto_1p2x.mp3';
    return { relpath: rel, href: outRelMediaHref(rel) };
  }
  function resolveTtsMedia(kit, slug) {
    const def = slug ? defaultTtsForSlug(slug) : { relpath: '', href: '' };
    const rel = (kit && kit.tts_relpath) || def.relpath;
    const has = !!(kit && kit.has_tts);
    let href = '';
    if (has) {
      href = resolveMediaHref(kit, 'tts_relpath', 'tts_href') || outRelMediaHref(rel);
    }
    return { relpath: rel, href: href, has: has };
  }
  function patchWorkshopEpAutoListen(slug) {
    if (!slug) return;
    const rel = 'goods/week/' + slug + '/audio/ep_auto_1p2x.mp3';
    const href = outRelMediaHref(rel);
    const roots = [];
    const mount = document.getElementById('lc-workshop-page-mount');
    if (mount) roots.push(mount);
    document.querySelectorAll('.lc-prod-workshop[data-workshop-slug="' + slug + '"]').forEach(function (ws) {
      roots.push(ws);
    });
    roots.forEach(function (root) {
      const ws = root.classList && root.classList.contains('lc-prod-workshop')
        ? root
        : root.querySelector('.lc-prod-workshop');
      if (!ws) return;
      let box = ws.querySelector('.lc-ws-ep-listen');
      if (!box) {
        const chain = ws.querySelector('.prod-chain-hint');
        box = document.createElement('div');
        box.className = 'lc-ws-ep-listen';
        box.setAttribute('data-ep-auto', '1');
        if (chain && chain.parentNode) {
          chain.parentNode.insertBefore(box, chain.nextSibling);
        } else {
          ws.appendChild(box);
        }
      }
      box.classList.remove('lc-ws-ep-miss');
      box.setAttribute('data-ep-auto', '1');
      box.innerHTML =
        '<p class="lc-ws-ep-h"><span class="lab">整軌試聽</span>'
        + '<code class="lc-ws-ep-path">' + esc(rel) + '</code></p>'
        + '<audio class="lc-ws-ep-audio prod-shot-audio" controls preload="metadata" src="'
        + esc(href) + '"></audio>';
    });
  }
  function defaultMp4ForSlug(slug) {
    if (!slug) return { relpath: '', href: '' };
    const rel = 'goods/week/' + slug + '/deliver/yt_upload.mp4';
    return { relpath: rel, href: outRelMediaHref(rel) };
  }
  function resolveMp4Media(kit, slug) {
    const rel =
      (kit && kit.mp4_relpath) || (slug ? defaultMp4ForSlug(slug).relpath : '');
    const href = resolveMediaHref(kit, 'mp4_relpath', 'mp4_href') || outRelMediaHref(rel);
    return {
      relpath: rel,
      href: href,
      label: (kit && (kit.video_view_label || kit.mp4_relpath)) || rel,
      online: !!(kit && kit.video_view_online),
      watch: (kit && kit.video_view_href) || '',
    };
  }
  function renderWatchPanel(kit, slug) {
    const m = resolveMp4Media(kit, slug);
    const shots = (kit && kit.video_shots) || [];
    const kfRel = (kit && kit.keywords_full_relpath) || (
      slug ? ('goods/week/' + slug + '/deliver/phase1_keywords_shots/keywords_full_shots.mp4') : ''
    );
    const kfHref = (kit && kit.keywords_full_href) || (kfRel ? outRelMediaHref(kfRel) : '');
    let html = '<div class="lc-watch-wrap">';
    html += '<section class="lc-watch-sec"><h3 class="lc-watch-h">M11 併片長片</h3>';
    if (kfHref && (kit && kit.has_keywords_full)) {
      if (kfRel) html += '<p class="lc-watch-path">' + esc(kfRel) + '</p>';
      html += mediaBlock('video', kfHref, kfRel);
    } else {
      html += '<p class="lc-exec-hint">（尚無 keywords_full_shots｜逐鏡 M11 後點【併keywords_full_shots】）</p>';
    }
    html += '</section>';
    html += '<section class="lc-watch-sec"><h3 class="lc-watch-h">YT 上片檔（yt_upload）</h3>';
    if (m.online && m.watch && !m.href) {
      html +=
        '<a class="lc-media lc-ext lc-watch-yt" href="' + esc(m.watch) + '" target="_blank" rel="noopener">YouTube 開新分頁</a>';
    } else if (m.href) {
      if (m.relpath) html += '<p class="lc-watch-path">' + esc(m.relpath) + '</p>';
      html += mediaBlock('video', m.href, m.relpath);
    } else {
      html += '<p class="lc-exec-hint">（尚無 yt_upload.mp4｜審完併片可 cp keywords_full_shots → 此檔再上片）</p>';
    }
    html += '</section>';
    if (shots.length) {
      html += '<section class="lc-watch-sec lc-watch-shots"><h3 class="lc-watch-h">分鏡單鏡</h3>';
      html += '<p class="lc-exec-hint">shot_NN.mp4＝鏡內已含口播＋字幕（審這裡；通過再併成 yt_upload）</p>';
      shots.forEach(function (sh) {
        const sid = String(sh.id || '').padStart(2, '0');
        const title = '鏡 ' + sid + (sh.name ? '｜' + sh.name : '');
        const dur =
          sh.duration_sec != null && Number.isFinite(Number(sh.duration_sec))
            ? ' · ' + Number(sh.duration_sec).toFixed(1) + 's'
            : '';
        const st = sh.status ? ' · ' + sh.status : '';
        html += '<div class="lc-shot-watch" data-shot-id="' + esc(String(sh.id || '')) + '">';
        html += '<p class="lc-shot-watch-title">' + esc(title + dur + st) + '</p>';
        if (sh.href) {
          if (sh.relpath) html += '<p class="lc-watch-path">' + esc(sh.relpath) + '</p>';
          html += mediaBlock('video', sh.href, sh.relpath);
        } else {
          html += '<p class="lc-exec-hint">（尚無檔）</p>';
        }
        html += '</div>';
      });
      html += '</section>';
    }
    html += '</div>';
    return html;
  }
  function renderAudioListenPanel(kit, slug) {
    const t = resolveTtsMedia(kit, slug);
    const shots = (kit && kit.audio_shots) || [];
    const note = !t.href && t.relpath
      ? '<p class="lc-exec-hint">尚無 ep_auto；可逐鏡聽 shot mp3，或審過後【併成口播軌】（可選，錄像／YT 不靠此）。</p>'
      : '';
    let html = '<div class="lc-watch-wrap">';
    html += '<section class="lc-watch-sec"><h3 class="lc-watch-h">整軌試聽（ep_auto｜可選）</h3>';
    if (t.href) {
      if (t.relpath) html += '<p class="lc-watch-path">' + esc(t.relpath) + '</p>';
      html += mediaBlock('audio', t.href, t.relpath);
    } else {
      html += '<p class="lc-exec-hint">（尚無 ep_auto_1p2x.mp3）</p>';
    }
    html += note + '</section>';
    if (shots.length) {
      html += '<section class="lc-watch-sec lc-watch-shots"><h3 class="lc-watch-h">分鏡口播（與錄像鏡號對齊）</h3>';
      html += '<p class="lc-exec-hint">deliver/shot_pieces/shot_NN/audio.mp3</p>';
      shots.forEach(function (sh) {
        const sid = String(sh.id || '').padStart(2, '0');
        const title = '鏡 ' + sid + (sh.name ? '｜' + sh.name : '');
        const span =
          sh.chunk_span && sh.chunk_span.length === 2
            ? ' · chunk ' + sh.chunk_span[0] + '–' + sh.chunk_span[1]
            : '';
        const st = sh.status ? ' · ' + sh.status : '';
        html += '<div class="lc-shot-watch" data-shot-id="' + esc(String(sh.id || '')) + '">';
        html += '<p class="lc-shot-watch-title">' + esc(title + span + st) + '</p>';
        if (sh.href) {
          if (sh.relpath) html += '<p class="lc-watch-path">' + esc(sh.relpath) + '</p>';
          html += mediaBlock('audio', sh.href, sh.relpath);
        } else {
          html += '<p class="lc-exec-hint">（尚無檔｜點【口播-單鏡】）</p>';
        }
        html += '</div>';
      });
      html += '</section>';
    }
    html += '</div>';
    return html;
  }
  function shotById(list, shotId) {
    return (list || []).find(function (s) {
      return Number(s.id) === Number(shotId);
    }) || null;
  }
  function shotPlayMedia(kit, shotId, kind) {
    const flow = flowShot(kit, shotId) || {};
    const nn = String(shotId).padStart(2, '0');
    const list = kind === 'video' ? (kit && kit.video_shots) : (kit && kit.audio_shots);
    const sh = shotById(list, shotId) || {};
    let relpath = sh.relpath || '';
    let href = sh.href || '';
    if (!href) {
      relpath = kind === 'video'
        ? (flow.video_relpath || flow.narration_mp4_rel || '')
        : (flow.audio_relpath || flow.narration_mp3_rel || '');
      href = relpath ? outRelMediaHref(relpath) : '';
    }
    const name = flow.name || sh.name || '';
    return { href: href, relpath: relpath, name: name, nn: nn };
  }
  function renderShotPlayContext(kit, shotId) {
    const sh = flowShot(kit, shotId) || {};
    const narr = String(sh.narration_excerpt || '').trim();
    const memoPrev = String(sh.memo_piece_preview || '').trim();
    const ytTitle = String(sh.shot_yt_title || '').trim();
    const ytDesc = String(sh.shot_yt_desc || '').trim();
    let html = '';
    if (ytTitle || ytDesc) {
      html += '<section class="lc-shot-play-yt">';
      if (ytTitle) html += '<p class="lc-shot-yt-title">' + esc(ytTitle) + '</p>';
      if (ytDesc) html += '<pre class="lc-shot-yt-desc">' + esc(ytDesc) + '</pre>';
      html += '</section>';
    }
    if (narr) {
      html += '<section class="lc-shot-play-script">';
      html += '<h4 class="lc-watch-h">本鏡旁白（播放時對稿）</h4>';
      html += '<pre class="lc-shot-narr-body">' + esc(narr) + '</pre>';
      html += '</section>';
    }
    if (memoPrev) {
      html += '<section class="lc-shot-play-memo">';
      html += '<h4 class="lc-watch-h">本鏡分鏡 memo</h4>';
      html += '<pre class="lc-shot-memo-body">' + esc(memoPrev) + '</pre>';
      html += '</section>';
    }
    if (sh.narration_piece_rel || sh.memo_piece_rel) {
      html += '<p class="lc-exec-hint lc-shot-piece-links">件包：';
      if (sh.narration_piece_rel) {
        html += '<a class="lc-io-link" href="#" data-rel="' + esc(sh.narration_piece_rel) + '">旁白</a> ';
      }
      if (sh.memo_piece_rel) {
        html += '<a class="lc-io-link" href="#" data-rel="' + esc(sh.memo_piece_rel) + '">memo</a> ';
      }
      if (sh.compose_piece_rel) {
        html += '<a class="lc-io-link" href="#" data-rel="' + esc(sh.compose_piece_rel) + '">compose</a> ';
      }
      if (sh.res_piece_rel) {
        html += '<a class="lc-io-link" href="#" data-rel="' + esc(sh.res_piece_rel) + '">res</a>';
      }
      html += '</p>';
    }
    return html;
  }
  function renderSingleShotAudioPanel(kit, shotId) {
    const media = shotPlayMedia(kit, shotId, 'audio');
    const title = '鏡 ' + media.nn + (media.name ? '｜' + media.name : '');
    let html = '<div class="lc-watch-wrap"><div class="lc-shot-watch">';
    html += '<p class="lc-shot-watch-title">' + esc(title) + '</p>';
    html += renderShotPlayContext(kit, shotId);
    if (media.href) {
      if (media.relpath) html += '<p class="lc-watch-path">' + esc(media.relpath) + '</p>';
      html += mediaBlock('audio', media.href, media.relpath);
    } else {
      html += '<p class="lc-exec-hint">（尚無 shot_' + esc(media.nn)
        + '.mp3｜①口播｜M01）</p>';
    }
    html += '</div></div>';
    return html;
  }
  function renderSingleShotVideoPanel(kit, shotId) {
    const media = shotPlayMedia(kit, shotId, 'video');
    const flow = flowShot(kit, shotId) || {};
    const title = '鏡 ' + media.nn + (media.name ? '｜' + media.name : '');
    let html = '<div class="lc-watch-wrap"><div class="lc-shot-watch">';
    html += '<p class="lc-shot-watch-title">' + esc(title) + '</p>';
    html += renderShotPlayContext(kit, shotId);
    if (media.href) {
      if (media.relpath) html += '<p class="lc-watch-path">' + esc(media.relpath) + '</p>';
      html += mediaBlock('video', media.href, media.relpath);
      const dur = flow.duration_sec;
      if (dur != null && !isNaN(Number(dur))) {
        html += '<p class="lc-exec-hint">片長 ' + Number(dur).toFixed(1) + 's（含本鏡口播＋字幕）</p>';
      }
    } else {
      html += '<p class="lc-exec-hint">（尚無 keywords_shot_' + esc(media.nn)
        + '.mp4｜③關鍵字｜M11）</p>';
    }
    html += '</div></div>';
    return html;
  }
  function renderSingleShotFramePanel(kit, shotId) {
    const sh = flowShot(kit, shotId) || {};
    const nn = String(shotId).padStart(2, '0');
    const title = '鏡 ' + nn + (sh.name ? '｜' + sh.name : '') + '｜OpenArt';
    const rel = sh.frame_relpath || '';
    const href = sh.frame_href || (rel ? outRelMediaHref(rel) : '');
    let html = '<div class="lc-watch-wrap"><div class="lc-shot-watch">';
    html += '<p class="lc-shot-watch-title">' + esc(title) + '</p>';
    if (href) {
      if (rel) html += '<p class="lc-watch-path">' + esc(rel) + '</p>';
      html += mediaBlock('img', href, rel);
      html += '<div class="lc-ref-actions" style="margin-top:8px">';
      html += '<a class="tbtn t-view" href="' + esc(href) + '" target="_blank" rel="noopener">新分頁預覽</a>';
      if (rel) {
        html += ' <a class="lc-io-link" href="#" data-rel="' + esc(rel) + '">Finder 標出</a>';
      }
      html += '</div>';
    } else {
      html += '<p class="lc-exec-hint">（尚無 shot_' + esc(nn)
        + ' OpenArt 圖｜點【製分鏡插圖】跑對應 batch --doc）</p>';
    }
    html += '</div></div>';
    return html;
  }
  function cliForShotAudio(kit, shotId) {
    const sh = shotById(kit && kit.audio_shots, shotId);
    let cli = (sh && sh.cli_render) || '';
    if (!cli && kit && kit.cli_shot_audio_render_shots) {
      cli = kit.cli_shot_audio_render_shots.replace('--render-shots', '--render-shot ' + shotId);
    }
    return cli || '';
  }
  function cliForShotVideo(kit, shotId) {
    const sh = shotById(kit && kit.video_shots, shotId);
    let cli = (sh && sh.cli_render) || '';
    if (!cli && kit && kit.cli_capcut_render_shots) {
      cli = kit.cli_capcut_render_shots.replace('--render-shots', '--render-shot ' + shotId);
    }
    return cli || '';
  }
  function cliForShotKeywords(kit, shotId) {
    const fs = flowShot(kit, shotId);
    let cli = (fs && fs.cli_keywords) || '';
    if (!cli && kit && kit.cli_keywords_render_shots) {
      cli = kit.cli_keywords_render_shots.replace('--all-shots', '--shot ' + shotId);
    }
    return cli || '';
  }
  function flowShot(kit, shotId) {
    const rows = (kit && kit.flow_shots) || [];
    return rows.find(function (s) { return Number(s.id) === Number(shotId); }) || null;
  }
  function shotListForKit(kit, kind) {
    // 列鏡禁鎖死 compose｜優先 flow／件包／ui，再 media，最後 compose
    const flow = (kit && kit.flow_shots) || [];
    if (flow.length) return flow;
    const media = kind === 'audio'
      ? ((kit && kit.audio_shots) || [])
      : ((kit && kit.video_shots) || []);
    if (media.length) return media;
    const ids = (kit && (kit.ui_shot_ids || kit.piece_shot_ids || kit.compose_shot_ids)) || [];
    return ids.map(function (id) { return { id: id, name: '', cli_render: '' }; });
  }
  function renderShotDeskPanel(kit, slug, shotId) {
    const sh = flowShot(kit, shotId) || { id: shotId };
    const nn = String(shotId).padStart(2, '0');
    const name = sh.name ? ('｜' + sh.name) : '';
    const pieceNarr = (sh && sh.narration_piece_rel) || '';
    const horm =
      (sh && sh.narration_hormone_rel) || (kit && kit.narration_hormone_rel) || 'narration_v2_hormone.txt';
    const chainHead = pieceNarr
      ? ('【鏈】' + pieceNarr + '（本鏡旁白件｜禁開整本 memo）')
      : ('【鏈】' + horm
        + ' → memo chunk'
        + (sh.chunk_span && sh.chunk_span.length === 2
          ? ' ' + sh.chunk_span[0] + '–' + sh.chunk_span[1]
          : '')
        + ' → shot_' + nn + ' 旁白');
    const lines = [
      chainHead,
      ' → ' + (sh.narration_mp3_rel || ('shot_' + nn + '.mp3')),
      ' → ' + (sh.narration_mp4_rel || ('shot_' + nn + '.mp4')),
      '（匯報＝多鏡；快訊＝單鏡同鏈）',
      '（mp4 已含本鏡口播＋字幕；併 YT＝只串接各鏡 mp4）',
      '',
      '【鏡旁白】',
      (sh.narration_excerpt || (pieceNarr
        ? '（尚無旁白摘錄｜檢查 shot_pieces/shot_' + nn + '/narration.txt）'
        : '（無法對齊 chunk｜檢查 memo「對應講稿」或先 --export shot_pieces）')),
      '',
      '【電影門牌】標題／說明分開（title.txt｜desc.txt｜手傳 Studio）',
      (sh.shot_yt_title
        ? ('標題：' + sh.shot_yt_title)
        : '標題：（尚無 title.txt｜先 --export）'),
    ];
    if (sh.shot_yt_desc) {
      const d = String(sh.shot_yt_desc).replace(/\s+/g, ' ').trim();
      lines.push('說明：' + (d.length > 320 ? d.slice(0, 317) + '…' : d));
    } else {
      lines.push('說明：（尚無 desc.txt）');
    }
    lines.push(
      '',
      '【操作】⓪ OpenArt 製圖 → ①mp3 → ②聽 → ③mp4 → ④看',
      '',
      'OpenArt：' + (sh.frame_relpath || '（尚無｜製分鏡插圖）')
        + (sh.frame_mtime ? '｜改於 ' + sh.frame_mtime : ''),
      '口播：' + (sh.audio_relpath || '（尚無）')
        + (sh.audio_mtime ? '｜改於 ' + sh.audio_mtime : ''),
      '錄像：' + (sh.video_relpath || '（尚無）')
        + (sh.video_mtime ? '｜改於 ' + sh.video_mtime : '')
        + (sh.duration_sec != null ? '｜' + Number(sh.duration_sec).toFixed(1) + 's' : '')
    );
    if (sh.video_status) lines.push('manifest：' + sh.video_status);
    if (pieceNarr) {
      lines.push('本鏡夾：narration｜memo｜compose｜res｜title_desc｜openart／plate／audio／movie');
    } else if (sh.chunk_span && sh.chunk_span.length === 2) {
      lines.push('講稿 chunk：' + sh.chunk_span[0] + '–' + sh.chunk_span[1]);
    }
    return { title: '鏡 ' + nn + name, lines: lines, sh: sh };
  }
  function renderStoryboardRefsPanel(kit, slug) {
    const rows = (kit && kit.storyboard_refs) || [];
    if (!rows.length) {
      return (
        '<p class="lc-exec-hint">尚無 RES 檔；compose 填 lib_id 後點「庫資源入本集」，'
        + '或手動放入 assets/storyboard_refs/。</p>'
      );
    }
    let html = '<div class="lc-ref-grid">';
    rows.forEach(function (row) {
      const ref = String(row.local_ref || '').trim();
      const runRel = String((kit && kit.run_rel) || '').trim() || ('goods/week/' + slug);
      const canon = String(row.canon_rel || '').trim()
        || (ref ? runRel + '/' + (ref.startsWith('/') ? ref.slice(1) : ref) : '');
      const href = row.href || outRelMediaHref(canon);
      const lib = row.lib_id ? ('資源庫 ' + row.lib_id) : '僅本集';
      const isVisual = /\.(jpg|jpeg|png|webp|svg)$/i.test(canon);
      html += '<article class="lc-ref-card">';
      html += '<p class="lc-ref-title"><strong>' + esc(row.rid || '?') + '</strong> · ' + esc(lib) + '</p>';
      if (href && isVisual) {
        html += mediaBlock('img', href, canon);
      } else if (!isVisual) {
        html += '<p class="lc-exec-hint">（非圖檔｜請用編輯開啟）</p>';
      } else {
        html += '<p class="lc-exec-hint">（尚無預覽 URL｜同步後重載頁）</p>';
      }
      html += '<p class="lc-watch-path">' + esc(canon || ref) + '</p>';
      html += '<div class="lc-ref-actions">';
      if (href && isVisual) {
        html += '<a class="tbtn t-view" href="' + esc(href) + '" target="_blank" rel="noopener">新分頁預覽</a>';
      }
      if (canon) {
        html += '<a class="lc-io-link" href="#" data-rel="' + esc(canon) + '">編輯檔案</a>';
      }
      html += '</div></article>';
    });
    html += '</div>';
    return html;
  }
  function renderStoryboardFramesPanel(kit, slug) {
    const rows = (kit && kit.storyboard_frames) || [];
    const dirRel = 'goods/week/' + slug + '/deliver/shot_pieces';
    if (!rows.length) {
      return (
        '<p class="lc-exec-hint">尚無 plate.png；先【L38 製全鏡插圖】'
        + '（正路 ' + esc(dirRel) + '/shot_NN/plate.png）</p>'
      );
    }
    let html = '<div class="lc-ref-grid">';
    rows.forEach(function (row) {
      const canon = String(row.canon_rel || '').trim();
      const href = row.href || outRelMediaHref(canon);
      const label = row.label || row.name || row.id || '?';
      const isPiece = /shot_pieces/.test(canon);
      html += '<article class="lc-ref-card">';
      html += '<p class="lc-ref-title"><strong>' + esc(label) + '</strong> · '
        + (isPiece ? 'plate.png' : '舊 frames') + '</p>';
      if (href) {
        html += mediaBlock('img', href, canon);
      } else {
        html += '<p class="lc-exec-hint">（尚無預覽 URL｜重載頁）</p>';
      }
      html += '<p class="lc-watch-path">' + esc(canon || row.name || '') + '</p>';
      html += '<div class="lc-ref-actions">';
      if (href) {
        html += '<a class="tbtn t-view" href="' + esc(href) + '" target="_blank" rel="noopener">新分頁預覽</a>';
      }
      if (canon) {
        html += '<a class="lc-io-link" href="#" data-rel="' + esc(canon) + '">Finder／開檔</a>';
      }
      html += '</div></article>';
    });
    html += '</div>';
    return html;
  }
  function openPanoLightbox(href) {
    if (!href) return;
    const lb = document.getElementById('lc-pano-lightbox');
    const img = document.getElementById('lc-pano-lightbox-img');
    if (!lb || !img) {
      window.open(href, '_blank', 'noopener');
      return;
    }
    img.src = href;
    lb.classList.remove('hidden');
  }
  function panoZoomHtml(href, alt, extraClass) {
    if (!href) return '';
    return '<div class="lc-pano-zoom-wrap"><p class="lc-pano-zoom-hint muted">點圖放大｜'
      + '<a href="' + esc(href) + '" target="_blank" rel="noopener">新分頁原圖</a></p>'
      + '<a class="lc-pano-zoom-link" href="' + esc(href) + '" data-pano-zoom="1">'
      + '<img class="lc-pano-zoom-img ' + esc(extraClass || '') + '" src="' + esc(href) + '" alt="'
      + esc(alt || '') + '"/></a>'
      + '<button type="button" class="tbtn t-view lc-pano-fs-btn" data-pano-href="'
      + esc(href) + '">全螢幕</button></div>';
  }
  document.addEventListener('click', function (panoEv) {
    const fs = panoEv.target.closest('.lc-pano-fs-btn');
    if (fs) {
      panoEv.preventDefault();
      openPanoLightbox(fs.getAttribute('data-pano-href') || '');
      return;
    }
    const zimg = panoEv.target.closest('img.lc-pano-zoom-img');
    if (zimg) {
      panoEv.preventDefault();
      openPanoLightbox(zimg.getAttribute('src') || '');
    }
  });
  document.addEventListener('change', function (panoUpEv) {
    const inp = panoUpEv.target.closest('.lc-pano-google-file');
    if (!inp || !inp.files || !inp.files[0]) return;
    const pano = inp.closest('.lc-ws-panorama');
    const slug = pano && pano.dataset.slug;
    const file = inp.files[0];
    inp.value = '';
    if (!slug) return;
    const btn = pano.querySelector('[data-prod-act="panorama-google-upload"]');
    doPanoramaGoogleUpload(slug, file, btn);
  });
  (function () {
    const lb = document.getElementById('lc-pano-lightbox');
    const x = document.getElementById('lc-pano-lightbox-close');
    if (lb) {
      lb.addEventListener('click', function (e) {
        if (e.target === lb || e.target === x) lb.classList.add('hidden');
      });
    }
    if (x) x.addEventListener('click', function () {
      const el = document.getElementById('lc-pano-lightbox');
      if (el) el.classList.add('hidden');
    });
  })();
  function mediaBlock(kind, href, relpath) {
    if (!href) return relpath ? ('路徑：' + relpath) : '（尚無檔）';
    if (kind === 'img') return '<img class="lc-media" src="' + esc(href) + '" alt="">';
    if (kind === 'audio') return '<audio class="lc-media" controls src="' + esc(href) + '"></audio>';
    if (kind === 'video') return '<video class="lc-media" controls src="' + esc(href) + '"></video>';
    return relpath || '';
  }
  function isIoDirRel(rel) {
    const p = ioRelPath(rel);
    if (!p) return false;
    if (p.endsWith('/')) return true;
    return !/\.\w[\w.]*$/.test(p);
  }
  function handleIoLinkClick(a, ev) {
    ev.preventDefault();
    ev.stopPropagation();
    const rel = ioRelPath(a.getAttribute('data-rel') || a.getAttribute('data-io-display') || '');
    if (!rel) return;
    if (isIoDirRel(rel) || /\.(png|jpe?g|webp|gif|svg|mp4|mp3|wav|mov)$/i.test(rel)) {
      revealWorkfile(rel, null).then(function (ok) {
        if (!ok) window.open(relOutHref(rel.replace(/\/+$/, '')), '_blank', 'noopener');
      });
      return;
    }
    const openRel = ioOpenRel(rel);
    if (openRel) openWorkfileEditor(openRel);
  }
  /* 編輯連結：panel 內＋鏡列來源鏈（prod-shot-src-link） */
  panel.addEventListener('click', (ev) => {
    const a = ev.target.closest('a.lc-io-link');
    if (!a || !panel.contains(a)) return;
    handleIoLinkClick(a, ev);
  });
  document.body.addEventListener('click', (ev) => {
    const a = ev.target.closest('a.lc-io-link');
    if (!a || panel.contains(a)) return;
    handleIoLinkClick(a, ev);
  });
  document.getElementById('lc-panel-x')?.addEventListener('click', () => closePanel(false));
  document.getElementById('lc-panel-backdrop')?.addEventListener('click', () => closePanel(false));
  function syncYtSyncDate() {
    // 空＝全部已知紀錄（預設）；有值才日過濾
    const el = document.getElementById('lc-sync-yt-day');
    let d = el && el.value ? String(el.value).trim() : '';
    if (d && !/^\d{4}-\d{2}-\d{2}$/.test(d)) d = '';
    try { localStorage.setItem('lc_sync_yt_day', d); } catch (_e) {}
    return d;
  }
  (function initSyncYtDay() {
    const el = document.getElementById('lc-sync-yt-day');
    if (!el) return;
    try {
      const saved = localStorage.getItem('lc_sync_yt_day');
      if (saved === '') el.value = '';
      else if (saved && /^\d{4}-\d{2}-\d{2}$/.test(saved)) el.value = saved;
      else el.value = '';
    } catch (_e) {
      el.value = '';
    }
  })();
  function syncYtMaxVideos() {
    const el = document.getElementById('lc-sync-yt-max-videos');
    let n = parseInt(el && el.value ? String(el.value).trim() : '0', 10);
    if (!Number.isFinite(n) || n < 0) n = 0;
    if (n > 500) n = 500;
    if (el) el.value = String(n);
    try { localStorage.setItem('lc_sync_yt_max_videos', String(n)); } catch (_e) {}
    return n;
  }
  (function initSyncYtLimit() {
    const el = document.getElementById('lc-sync-yt-max-videos');
    if (!el) return;
    try {
      const saved = localStorage.getItem('lc_sync_yt_max_videos');
      if (saved != null && saved !== '') el.value = saved;
    } catch (_e) {}
    el.addEventListener('change', syncYtMaxVideos);
  })();
  async function doSyncYtToGoods(btn) {
    const cfg = getO25Exec();
    const ping = await pingO25Exec();
    if (!ping) {
      if (btn) btn.textContent = '須 o25';
      return;
    }
    const syncDate = syncYtSyncDate();
    const scopeLabel = syncDate || 'ALL';
    const maxVideos = syncYtMaxVideos();
    const prev = btn ? btn.textContent : '';
    if (btn) { btn.disabled = true; btn.textContent = '啟動…'; }
    const cliHint =
      'python3 ops/template/WEEK/flash_yt_records_to_goods.py '
      + (syncDate ? ('--sync-date ' + syncDate + ' ') : '')
      + '--max-videos ' + String(maxVideos)
      + ' --human';
    openExecLivePanel(null, '_sync_yt_', cliHint, '…', {
      cancelable: false,
      title: '同步 YT長片紀錄→goods/week｜' + scopeLabel,
    });
    try {
      const r = await fetch(cfg.base + '/v1/sync_yt_to_goods', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          confirm: true,
          sync_date: syncDate || 'all',
          max_videos: maxVideos,
        }),
      });
      const data = await r.json().catch(() => ({}));
      if (data.async && data.job_id) {
        openExecLivePanel(null, '_sync_yt_', data.cli || cliHint, data.job_id, {
          cancelable: true,
          title: '同步 YT長片紀錄→goods/week｜' + scopeLabel,
        });
        await pollO25Job(data.job_id, data.cli || cliHint, '_sync_yt_', null, {
          skipOpen: true,
          cancelable: true,
          title: '同步 YT長片紀錄→goods/week｜' + scopeLabel,
          onFinish: (j) => {
            if (btn) {
              btn.disabled = false;
              const day = String(data.sync_date || scopeLabel || 'ALL');
              if (j && j.status === 'cancelled') {
                btn.textContent = day + '｜已中斷';
              } else if (j && j.ok) {
                btn.textContent = day + '｜完成';
              } else {
                btn.textContent = prev || '同步YT長片紀錄>goods/week';
              }
            }
          },
        });
        return;
      }
      const msg = data.error || (data.ok ? '' : String(r.status));
      if (data.ok && !data.async) {
        if (btn) btn.textContent = syncDate.slice(5) + '｜完成';
        if (typeof window.__lcApplyPostData === 'function') window.__lcApplyPostData(data);
        return;
      }
      if (btn) { btn.disabled = false; btn.textContent = prev || '同步YT長片紀錄>goods/week'; }
      if (msg === 'not_found' || r.status === 404) {
        openConfirm({
          title: '同步失敗',
          lines: [
            'o25 路由不存在（多為舊版 sidecar）。',
            '請重啟：python3 ops/system/o25_local_exec.py --stop && python3 ops/system/o25_local_exec.py',
            'health 須 version≥0.12、sync_yt_to_goods_async。',
          ],
          okLabel: '知道了',
          onOk: () => {},
        });
        return;
      }
      openConfirm({
        title: '同步失敗',
        lines: [msg || '未知錯誤'],
        okLabel: '知道了',
        onOk: () => {},
      });
    } catch (_e) {
      if (btn) { btn.disabled = false; btn.textContent = prev || '同步YT長片紀錄>goods/week'; }
    }
  }
  async function doSyncAllGoodsToDb(btn) {
    await runO25JobFromPost({
      url: '/v1/sync_goods_to_db',
      body: { confirm: true },
      title: '同步 goods→DB',
      cliHint: 'python3 ops/template/WEEK/flash_goods_to_catalog_sync.py',
      slug: '_sync_goods_db_',
      btn,
      onBtnText: (j, b, prev) => {
        if (j && j.status === 'cancelled') b.textContent = '已中斷';
        else if (j && j.ok) b.textContent = '已同步';
        else b.textContent = prev || '同步 goods→DB';
      },
    });
  }
  const CLI_G01_PUSH = __CLI_G01_PUSH_JSON__;
  const CLI_G01_PULL = __CLI_G01_PULL_JSON__;
  const CLI_G02_PUSH = __CLI_G02_PUSH_JSON__;
  const CLI_G02_STATUS = __CLI_G02_STATUS_JSON__;
  function offerG01PushDocs() {
    if (o25ExecInFlight || !CLI_G01_PUSH) return;
    openConfirm({
      title: '確認 G01 推文稿→GitHub',
      lines: [
        '推 goods/week 文字到 itracehk/worldlens_flash_goods_text（與快訊共用）',
        'OUT/goods＝symlink｜禁媒體／secrets',
        '失敗只 [G01] skip｜不擋上載／同步。',
        'GitHub 可手改；改完用「G01 拉文稿」。',
        '命令：' + CLI_G01_PUSH,
      ],
      okLabel: '執行 G01a',
      onOk: () => runO25CliConfirmed(
        CLI_G01_PUSH,
        '_g01_push_docs_',
        { title: 'G01推文稿', display_title: 'G01a｜文稿→GitHub' }
      ),
    });
  }
  function offerG01PullDocs() {
    if (o25ExecInFlight || !CLI_G01_PULL) return;
    openConfirm({
      title: '確認 G01 拉文稿←GitHub',
      lines: [
        '從 worldlens_flash_goods_text pull 到本機 goods/week',
        '失敗只 [G01] skip｜不擋其他工序。',
        '命令：' + CLI_G01_PULL,
      ],
      okLabel: '執行 G01b',
      onOk: () => runO25CliConfirmed(
        CLI_G01_PULL,
        '_g01_pull_docs_',
        { title: 'G01拉文稿', display_title: 'G01b｜GitHub→文稿' }
      ),
    });
  }
  function offerG02PushWorkspace() {
    if (o25ExecInFlight || !CLI_G02_PUSH) return;
    openConfirm({
      title: '確認 G02 推工作區→GitHub',
      lines: [
        '推程式／規則到 itracehk/worldlens_week（≠ G01 文稿庫）。',
        'Mini：git -C ~/worldlens_week pull（廢 DEPLOY）',
        '硬忽略 secrets／docs／notes／chatlogs／成片／archive。',
        'SSH：github.worldlens-week。失敗只 [G02] skip。',
        '命令：' + CLI_G02_PUSH,
      ],
      okLabel: '執行 G02a',
      onOk: () => runO25CliConfirmed(
        CLI_G02_PUSH,
        '_g02_push_workspace_',
        { title: 'G02推工作區', display_title: 'G02a｜工作區→GitHub' }
      ),
    });
  }
  function offerG02Status() {
    if (o25ExecInFlight || !CLI_G02_STATUS) return;
    openConfirm({
      title: '確認 G02 查版控狀態',
      lines: [
        '印遠端／symlink／git status｜檢查禁區是否被追蹤。',
        '命令：' + CLI_G02_STATUS,
      ],
      okLabel: '執行 G02b',
      onOk: () => runO25CliConfirmed(
        CLI_G02_STATUS,
        '_g02_status_',
        { title: 'G02查版控', display_title: 'G02b｜版控狀態' }
      ),
    });
  }
  async function waitO25JobDone(jobId) {
    const cfg = getO25Exec();
    let status = 'running';
    for (let n = 0; n < 90 && status === 'running'; n++) {
      await new Promise(function (r) { setTimeout(r, 700); });
      const r = await fetch(cfg.base + '/v1/job/' + encodeURIComponent(jobId));
      const data = await r.json().catch(function () { return {}; });
      status = data.status || (r.ok ? 'running' : 'done');
      if (status === 'done' || status === 'cancelled') return data;
    }
    return null;
  }
  async function runVideoRemakeCli(cli, slug) {
    const res = await execO25Cli(cli, slug);
    if (!res.httpOk || !res.data) return null;
    if (res.data.job_id) return waitO25JobDone(res.data.job_id);
    return res.data;
  }
  async function doVideoRemake(slug, mode, btn) {
    const prev = btn ? btn.textContent : '';
    const kit = (slug && prodKits[slug]) || {};
    const isOff = mode === 'off';
    const fallbackCli = isOff
      ? (kit.cli_video_remake_off || '')
      : (kit.cli_video_remake_on || '');
    const fallbackCliBuilt = fallbackCli || (
      'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_video_remake.py '
      + '--run goods/week/' + slug + (isOff ? ' --off' : ' --on')
    );
    function finishRemakeBtn(ok, remakeOn) {
      const on = !!remakeOn;
      if (!btn) {
        if (ok && typeof window.__lcPullSnapshot === 'function') {
          window.__lcPullSnapshot(true);
        } else if (ok) window.location.reload();
        return;
      }
      if (ok) {
        applyRemakeFromFlag(slug, on);
        btn.textContent = isOff ? '已鎖' : '已重製';
        if (typeof window.__lcPullSnapshot === 'function') {
          window.__lcPullSnapshot(true);
          setTimeout(function () {
            btn.textContent = isOff ? '鎖' : '重製';
            updateRemakeImportButtons(slug, on);
          }, 600);
        } else {
          setTimeout(function () { window.location.reload(); }, 400);
        }
      } else {
        btn.disabled = false;
        btn.textContent = prev;
      }
    }
    if (btn) {
      btn.disabled = true;
      btn.textContent = '…';
    }
    try {
      const cfg = getO25Exec();
      const r = await fetch(cfg.base + '/v1/video_remake', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slug,
          mode: isOff ? 'off' : 'on',
          confirm: true,
        }),
      });
      const j = await r.json().catch(function () { return {}; });
      if (r.status === 404 || j.error === 'not_found') {
        const job = await runVideoRemakeCli(fallbackCliBuilt, slug);
        if (job && job.ok !== false && !job.error) {
          const on = isOff ? false : true;
          if (prodKits[slug]) prodKits[slug].remake_mode = on;
          finishRemakeBtn(true, on);
          return;
        }
        openO25ResponsePanel(
          (isOff ? '鎖' : '重製') + '｜' + slug,
          (job && (job.log || job.error)) || 'sidecar 無 /v1/video_remake｜CLI 未完成',
          { ok: false, error: (job && job.error) || 'remake_fallback_failed' },
        );
        finishRemakeBtn(false);
        return;
      }
      if (!r.ok || !j.ok) {
        openO25ResponsePanel(
          (isOff ? '鎖' : '重製') + '｜' + slug,
          JSON.stringify(j, null, 2),
          { ok: false, error: (j && j.error) || ('HTTP ' + r.status) },
        );
        finishRemakeBtn(false);
        return;
      }
      const on = !!j.remake_mode;
      if (prodKits[slug]) prodKits[slug].remake_mode = on;
      finishRemakeBtn(true, on);
    } catch (e) {
      try {
        const job = await runVideoRemakeCli(fallbackCliBuilt, slug);
        if (job && job.ok !== false && !job.error) {
          const on = !isOff;
          if (prodKits[slug]) prodKits[slug].remake_mode = on;
          finishRemakeBtn(true, on);
          return;
        }
      } catch (e2) { /* fall through */ }
      openO25ResponsePanel('重製旗標｜' + slug, '', { ok: false, error: String(e) });
      finishRemakeBtn(false);
    }
  }
  async function doStudioReuploadPrepare(slug, videoId, btn) {
    const kit = (slug && prodKits[slug]) || {};
    const cliHint = kit.cli_studio_reupload_prepare || (
      'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/studio_reupload_prepare.py '
      + '--slug ' + slug
      + (videoId ? (' --video-id ' + videoId) : '')
      + ' --reason O25\\ Studio刪片登記'
    );
    await runO25JobFromPost({
      url: '/v1/studio_reupload_prepare',
      body: {
        slug,
        confirm: true,
        video_id: videoId || '',
        reason: 'O25 Studio刪片登記',
      },
      title: 'Studio刪片登記｜' + slug,
      cliHint: cliHint,
      slug: slug,
      btn: btn,
      doneLabel: '已登記',
      onBtnText: (j, b, prev) => {
        if (j && j.status === 'cancelled') b.textContent = '已中斷';
        else if (j && j.ok) b.textContent = '已登記';
        else b.textContent = prev || '刪片';
      },
    });
  }
  async function doProductDiscard(slug, btn) {
    await runO25JobFromPost({
      url: '/v1/product_discard',
      body: { slug, confirm: true, note: 'O25【廢】' },
      title: '廢棄｜' + slug,
      cliHint: 'python3 ops/template/WEEK/flash_product_discard.py --slug ' + slug,
      slug,
      btn,
      doneLabel: '已廢',
      onBtnText: (j, b, prev) => {
        if (j && j.status === 'cancelled') b.textContent = '已中斷';
        else if (j && j.ok) b.textContent = '已廢';
        else b.textContent = prev || '廢';
      },
    });
  }
  document.body.addEventListener('click', (ev) => {
    const copyYt = ev.target.closest('[data-copy-yt-field]');
    if (copyYt) {
      ev.preventDefault();
      ev.stopPropagation();
      const block = copyYt.closest('.prod-shot-yt-block');
      if (!block) return;
      const field = (block.dataset.ytField || '').trim();
      let text = (block.getAttribute('data-copy-text') || '').trim();
      if (!text) {
        if (field === 'title') {
          const el = block.querySelector('.prod-shot-yt-title');
          text = (el && el.textContent || '').trim();
        } else {
          const el = block.querySelector('.prod-shot-yt-desc');
          text = (el && el.textContent || '').trim();
        }
      }
      if (!text || text === '（尚無）') return;
      copyText(text);
      const prev = copyYt.textContent;
      copyYt.textContent = '已複製';
      setTimeout(() => { copyYt.textContent = prev; }, 1200);
      return;
    }
    const wOpen = ev.target.closest('[data-prod-workshop-open]');
    if (wOpen) {
      ev.preventDefault();
      ev.stopPropagation();
      const slug = (wOpen.dataset.workshopSlug || '').trim();
      if (slug && typeof window.__lcOpenWorkshopPage === 'function') {
        window.__lcOpenWorkshopPage(slug);
      }
      return;
    }
    const wBack = ev.target.closest('[data-prod-workshop-back]');
    if (wBack) {
      ev.preventDefault();
      ev.stopPropagation();
      if (typeof window.__lcCloseWorkshopPage === 'function') {
        window.__lcCloseWorkshopPage();
      }
      return;
    }
    const studioDelBtn = ev.target.closest('.t-studio-del');
    if (studioDelBtn && !studioDelBtn.disabled) {
      ev.preventDefault();
      ev.stopPropagation();
      const slug = studioDelBtn.dataset.studioDelSlug || '';
      const videoId = (studioDelBtn.dataset.studioVid || '').trim();
      const kit = (slug && prodKits[slug]) || {};
      const title = kitDisplayTitle(kit, slug) || slug;
      openConfirm({
        title: 'Studio 已刪片？',
        lines: [
          '登記 deleted＋清活躍 video_id（upload_history 保留）。',
          '本機 upload 收據將在重傳時 archive。',
          videoId ? ('參考 video_id：' + videoId) : '（自動讀收據／庫）',
          '登記後請用④「重傳YT」（--force-reupload）。',
          '產品：' + title,
        ],
        okLabel: '刪片登記',
        onOk: () => doStudioReuploadPrepare(slug, videoId, studioDelBtn),
      });
      return;
    }
    const remakeBtn = ev.target.closest('.t-remake,.t-remake-lock');
    if (remakeBtn && !remakeBtn.disabled) {
      ev.preventDefault();
      ev.stopPropagation();
      const slug = remakeBtn.dataset.remakeSlug || '';
      const mode = (remakeBtn.dataset.remakeMode || 'on').trim();
      const kit = (slug && prodKits[slug]) || {};
      const title = kitDisplayTitle(kit, slug) || slug;
      const lines = mode === 'off'
        ? [
          '寫 deliver/remake.off｜刪 remake.on',
          '製片 workshop 恢復 public 鎖（禁覆寫 mp3／mp4）。',
          '產品：' + title,
        ]
        : [
          '寫 deliver/remake.on｜刪 remake.off',
          '解鎖逐鏡 ①口播／③錄像／③關鍵字（僅 mp3／mp4 鏈）。',
          '產品：' + title,
        ];
      openConfirm({
        title: mode === 'off' ? '確認鎖回' : '確認重製模式',
        lines: lines,
        okLabel: mode === 'off' ? '鎖' : '重製',
        onOk: () => doVideoRemake(slug, mode, remakeBtn),
      });
      return;
    }
    const discardBtn = ev.target.closest('.t-discard');
    if (discardBtn && !discardBtn.disabled) {
      ev.preventDefault();
      ev.stopPropagation();
      const slug = discardBtn.dataset.discardSlug || '';
      const kit = (slug && prodKits[slug]) || {};
      const title = kitDisplayTitle(kit, slug) || slug;
      const cliSync = kit.cli_sync_discard_from_goods || '';
      openConfirm({
        title: '第一次確認｜廢棄',
        lines: [
          '正本：goods/week/' + slug + '/_PRODUCT_DISCARDED.md',
          '單向 goods→DB 鏡像（stage=deleted）。',
          '手改標記（含刪檔）｜刷新本頁＝自動同步；終端見彈層【CLI｜goods→DB 廢棄鏡像】',
          cliSync ? ('CLI：' + cliSync) : '',
          '⑧已上載集禁廢棄（有 video_id）。',
          '產品：' + title,
        ].filter(Boolean),
        okLabel: '繼續',
        onOk: () => {
          openConfirm({
            title: '最終確認',
            lines: [
              '此列將自「在製」列表消失；樹上部件不刪，僅標記。',
              '產品ID：' + slug,
            ],
            okLabel: '確定廢棄',
            onOk: () => doProductDiscard(slug, discardBtn),
          });
        },
      });
      return;
    }
    const impBtn = ev.target.closest('.t-import');
    if (impBtn && !impBtn.disabled) {
      ev.preventDefault();
      ev.stopPropagation();
      const slug = impBtn.dataset.importSlug || '';
      const kit = (slug && prodKits[slug]) || { slug: slug };
      openImportPanel(slug, kit);
      return;
    }
    const pbtn = ev.target.closest('[data-prod-act]');
    if (pbtn) {
      const wrap = pbtn.closest('.prod-ctl');
      const panoWrap = pbtn.closest('.lc-ws-panorama');
      const act = pbtn.dataset.prodAct;
      const shotId = parseInt(pbtn.dataset.shotId || '0', 10);
      const viewOnlyShot = act === 'listen-shot' || act === 'watch-shot'
        || act === 'shot-desk' || act === 'view-shot-narr' || act === 'view-shot-frame'
        || act === 'gsearch-public-shot';
      const panoGoogle = act === 'panorama-google-export' || act === 'panorama-google-upload';
      const slugEarly = (wrap && wrap.dataset.slug) || (panoWrap && panoWrap.dataset.slug);
      const forcePub = act === 'force-publish';
      if (
        pbtn.disabled
        || (!viewOnlyShot && !panoGoogle && !forcePub && isProdWipLocked(wrap, slugEarly, act))
      ) {
        return;
      }
      if (forcePub) {
        const fk = (slugEarly && prodKits[slugEarly]) || {};
        if (!fk.force_reupload_allowed) return;
      }
      ev.preventDefault();
      ev.stopPropagation();
      const slug = slugEarly;
      const kit = (slug && prodKits[slug]) || { slug: slug || '', title: slug || '' };
      if (act === 'openart-shot' || act === 'plates-shot') {
        if (!shotId) return;
        const nn = String(shotId).padStart(2, '0');
        const fs = flowShot(kit, shotId) || {};
        const cliOa = String(fs.cli_plates || fs.cli_openart || '').trim();
        if (!cliOa) return;
        offerO25ExecConfirm(o25ExecOpts(
          slug,
          kit,
          cliOa,
          '確認 鏡 ' + nn + '｜L38 製圖',
          [
            '分派＝write_ai.config stages.plates（vertex｜openart）。',
            '產出 deliver/shot_pieces/shot_' + nn + '/（覆寫前 archive）。',
          ]
        ));
        return;
      }
      if (act === 'plates-all') {
        const cliAll = String(kit.cli_plates || '').trim()
          || ('OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_plates_run.py --slug ' + slug);
        if (!cliAll) return;
        offerO25ExecConfirm(o25ExecOpts(
          slug,
          kit,
          cliAll,
          '確認 L38 製全鏡插圖｜plates×N',
          [
            '分派＝write_ai stages.plates（vertex｜openart）｜見下方各鏡 plate 現況',
            '先決：P05＋L36；openart 另須 openart.md｜不做拆鏡／TTS',
          ]
        ));
        return;
      }
      if (act === 'audio-shot' || act === 'keywords-shot' || act === 'video-shot') {
        if (!shotId) return;
        const nn = String(shotId).padStart(2, '0');
        const cli = act === 'keywords-shot'
          ? cliForShotKeywords(kit, shotId)
          : (act === 'video-shot'
            ? (flowShot(kit, shotId) && flowShot(kit, shotId).cli_video)
              || (kit.cli_capcut_render_shots
                ? kit.cli_capcut_render_shots.replace('--render-shots', '--render-shot ' + shotId)
                : '')
            : cliForShotAudio(kit, shotId));
        if (!cli) return;
        const fs = flowShot(kit, shotId);
        const extra = act === 'keywords-shot'
          ? [
            '輸入：audio.mp3＋compose.json（keywords[] 可手補）｜$0',
            (fs && fs.has_mp3) ? '' : '尚無 mp3｜先①口播或手丟 audio.mp3',
          ].filter(Boolean)
          : (act === 'video-shot'
            ? [
              '輸入：plate.png＋compose＋audio.mp3｜不燒字幕（CapCut／YT 另掛）',
              (fs && fs.has_mp3) ? '' : '尚無 mp3',
              (fs && fs.has_frame) ? '' : '尚無 plate.png',
            ].filter(Boolean)
            : [
              '提示：下方【輸入／輸出】列全路徑｜可手備 narration／memo 後再 TTS｜$0',
            ]);
        const actLab = act === 'keywords-shot' ? '關鍵字｜M11'
          : (act === 'video-shot' ? '錄像｜M10' : '口播｜M01');
        offerO25ExecConfirm(o25ExecOpts(
          slug,
          kit,
          cli,
          '確認 鏡 ' + nn + '｜' + actLab,
          extra.concat([
            act === 'keywords-shot'
              ? '輸出 deliver/phase1_keywords_shots/keywords_shot_NN.mp4｜覆寫前 archive。'
              : (act === 'video-shot'
                ? '輸出 shot_pieces/shot_NN/movie.mp4｜CapCut 底軌｜覆寫前 archive。'
                : '覆寫前 archive｜全鏡審過再【併keywords_full_shots】。'),
          ])
        ));
        return;
      }
      if (act === 'gsearch-public-shot') {
        if (!shotId) return;
        const nn = String(shotId).padStart(2, '0');
        const cliG = cliGsearchPublic(slug, shotId, kit);
        const relG = gsearchPublicRel(slug, shotId);
        offerO25ExecConfirm(o25ExecOpts(
          slug,
          kit,
          cliG,
          '確認產出 鏡 ' + nn + '｜外 AI prompt',
          [
            '寫入 ' + relG + '（覆寫前 archive）',
            '人上傳 Google Search AI 模式備資源；禁代開 Google',
            '再對說明欄關鍵句人手 Look Up',
          ]
        ));
        return;
      }
      if (act === 'view-shot-narr') {
        if (!shotId) return;
        const sh = flowShot(kit, shotId) || {};
        const nn = String(shotId).padStart(2, '0');
        const desk = renderShotDeskPanel(kit, slug, shotId);
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜鏡 ' + nn + ' 旁白';
        bodyEl.style.whiteSpace = 'pre-wrap';
        bodyEl.textContent = desk.lines.join('\n');
        cmdsEl.classList.add('hidden');
        openPanel();
        return;
      }
      if (act === 'shot-desk') {
        if (!shotId) return;
        const desk = renderShotDeskPanel(kit, slug, shotId);
        const nn = String(shotId).padStart(2, '0');
        const openartFocus = false;
        const fs = flowShot(kit, shotId) || {};
        const wipLock = wrap && wrap.dataset.wipLocked === '1' && !kitRemakeMode(slug, wrap);
        const cliA = (desk.sh && desk.sh.cli_audio) || cliForShotAudio(kit, shotId);
        const cliV = (desk.sh && desk.sh.cli_video) || cliForShotVideo(kit, shotId);
        const cliOa = (fs.cli_openart || '').trim();
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜本鏡工序｜' + desk.title;
        bodyEl.style.whiteSpace = 'normal';
        bodyEl.innerHTML = '';
        cmdsEl.classList.remove('hidden');
        cmdsEl.innerHTML = '';

        function mkSrcSec(title, bodyHtml) {
          const sec = document.createElement('section');
          sec.className = 'lc-shot-src-sec';
          const h = document.createElement('h4');
          h.textContent = title;
          sec.appendChild(h);
          if (typeof bodyHtml === 'string') {
            const wrapDiv = document.createElement('div');
            wrapDiv.innerHTML = bodyHtml;
            while (wrapDiv.firstChild) sec.appendChild(wrapDiv.firstChild);
          } else if (bodyHtml) {
            sec.appendChild(bodyHtml);
          }
          return sec;
        }
        function mkSrcActions() {
          const row = document.createElement('div');
          row.className = 'lc-shot-src-actions';
          return row;
        }
        function mkIo(rel, label) {
          if (!rel) return document.createTextNode('');
          const norm = ioRelPath(rel);
          const a = document.createElement('a');
          a.className = 'lc-io-link';
          a.href = norm ? relOutHref(norm) : '#';
          a.dataset.rel = norm || rel;
          a.textContent = label;
          a.target = '_blank';
          a.rel = 'noopener';
          return a;
        }
        function mkPreviewBtn(label, onClick) {
          const b = document.createElement('button');
          b.type = 'button';
          b.className = 'lc-exec-btn';
          b.textContent = label;
          b.addEventListener('click', onClick);
          return b;
        }

        /* —— 旁白｜口播貼旁白 —— */
        const narrBody = document.createElement('div');
        const narrPre = document.createElement('pre');
        narrPre.className = 'lc-shot-narr-body';
        narrPre.textContent = fs.narration_excerpt
          || '（尚無旁白摘錄｜檢查 narration.txt 或先 --export）';
        narrBody.appendChild(narrPre);
        if (fs.narration_piece_rel || fs.memo_piece_rel) {
          const nLinks = document.createElement('p');
          nLinks.className = 'lc-exec-hint';
          if (fs.narration_piece_rel) nLinks.appendChild(mkIo(fs.narration_piece_rel, 'narration.txt'));
          if (fs.memo_piece_rel) {
            if (fs.narration_piece_rel) nLinks.appendChild(document.createTextNode('｜'));
            nLinks.appendChild(mkIo(fs.memo_piece_rel, 'memo.md'));
          }
          narrBody.appendChild(nLinks);
        }
        const narrActs = mkSrcActions();
        if (!wipLock && cliA) {
          narrActs.appendChild(mkO25ExecRow(
            '①｜M01',
            '①口播',
            o25ExecOpts(
              slug, kit, cliA, '確認 鏡 ' + nn + '｜口播', [
                '代號：M01',
                '本鏡 narration.txt → audio.mp3｜執行後看列上 🎤@時間。',
              ]
            )
          ));
        }
        narrActs.appendChild(mkPreviewBtn('②聽', function () {
          bodyEl.style.whiteSpace = 'normal';
          bodyEl.innerHTML = renderSingleShotAudioPanel(kit, shotId);
        }));
        if (cliA) narrActs.appendChild(mkCopy('CLI｜口播', cliA));
        narrBody.appendChild(narrActs);
        bodyEl.appendChild(mkSrcSec('旁白 → 口播', narrBody));

        /* —— 製圖｜OpenArt 貼 openart.md —— */
        const oaBody = document.createElement('div');
        if (fs.openart_batch_rel) {
          const oaPath = document.createElement('p');
          oaPath.className = 'lc-exec-hint';
          oaPath.appendChild(mkIo(fs.openart_batch_rel, 'openart.md'));
          oaBody.appendChild(oaPath);
        }
        if (!wipLock && cliOa) {
          appendOpenArtInlineBlock(oaBody, slug, kit, fs, nn);
        } else if (!cliOa) {
          const missOa = document.createElement('p');
          missOa.className = 'lc-import-warn';
          missOa.textContent = '尚無 openart.md｜先 split 或手放 shot_pieces/shot_' + nn + '/';
          oaBody.appendChild(missOa);
        }
        const oaActs = mkSrcActions();
        oaActs.appendChild(mkPreviewBtn('看圖', function () {
          bodyEl.style.whiteSpace = 'normal';
          bodyEl.innerHTML = renderSingleShotFramePanel(kit, shotId);
        }));
        oaBody.appendChild(oaActs);
        const oaSec = mkSrcSec('製圖 → plate', oaBody);
        if (openartFocus) oaSec.style.borderColor = '#93c5fd';
        bodyEl.appendChild(oaSec);

        /* —— 成片｜錄像貼 compose —— */
        const vidBody = document.createElement('div');
        const vLinks = document.createElement('p');
        vLinks.className = 'lc-exec-hint';
        if (fs.compose_piece_rel) vLinks.appendChild(mkIo(fs.compose_piece_rel, 'compose.json'));
        if (fs.res_piece_rel) {
          if (fs.compose_piece_rel) vLinks.appendChild(document.createTextNode('｜'));
          vLinks.appendChild(mkIo(fs.res_piece_rel, 'res.md'));
        }
        if (!fs.compose_piece_rel && kit.storyboard_compose_rel) {
          vLinks.appendChild(mkIo(kit.storyboard_compose_rel, 'compose（整檔）'));
        }
        if (vLinks.childNodes.length) vidBody.appendChild(vLinks);
        const vidActs = mkSrcActions();
        const cliKw = (desk.sh && desk.sh.cli_keywords) || cliForShotKeywords(kit, shotId);
        const cliVid = (fs && fs.cli_video) || (
          kit.cli_capcut_render_shots
            ? kit.cli_capcut_render_shots.replace('--render-shots', '--render-shot ' + shotId)
            : ''
        );
        if (!wipLock && cliVid && fs.has_mp3 && fs.has_frame) {
          vidActs.appendChild(mkO25ExecRow(
            '③｜M10',
            '③錄像',
            o25ExecOpts(
              slug, kit, cliVid, '確認 鏡 ' + nn + '｜底軌', [
                '代號：M10',
                '輸出 shot_pieces/shot_NN/movie.mp4（plate＋口播｜不燒字幕）。',
              ]
            )
          ));
        }
        if (!wipLock && cliKw && fs.has_mp3) {
          vidActs.appendChild(mkO25ExecRow(
            '｜M11',
            '關鍵字',
            o25ExecOpts(
              slug, kit, cliKw, '確認 鏡 ' + nn + '｜關鍵字', [
                '代號：M11（可選）',
                'compose.json→keywords｜輸出 keywords_shot_NN.mp4。',
              ]
            )
          ));
        } else if (!wipLock && cliKw && !fs.has_mp3) {
          const missKw = document.createElement('p');
          missKw.className = 'lc-exec-hint';
          missKw.textContent = 'M11 要先有 audio.mp3（①口播）。';
          vidBody.appendChild(missKw);
        }
        vidActs.appendChild(mkPreviewBtn('④看', function () {
          bodyEl.style.whiteSpace = 'normal';
          bodyEl.innerHTML = renderSingleShotVideoPanel(kit, shotId);
        }));
        if (cliKw) vidActs.appendChild(mkCopy('CLI｜M11 關鍵字', cliKw));
        vidBody.appendChild(vidActs);
        bodyEl.appendChild(mkSrcSec('成片 → keywords_shot', vidBody));

        if (wipLock) {
          const warn = document.createElement('p');
          warn.className = 'lc-import-warn';
          warn.textContent = '已 public 上片｜重做口播／錄像已鎖；仍可聽／看與開啟正本連結。';
          cmdsEl.appendChild(warn);
        }
        const refs = document.createElement('p');
        refs.className = 'lc-exec-hint';
        refs.appendChild(mkIo(
          'goods/week/' + slug + '/assets/storyboard_refs',
          'storyboard_refs'
        ));
        cmdsEl.appendChild(refs);
        if (kit.cli_shot_audio_plan) {
          cmdsEl.appendChild(mkCopy('診斷｜口播 plan', kit.cli_shot_audio_plan));
        }
        if (kit.cli_capcut_plan) {
          cmdsEl.appendChild(mkCopy('診斷｜錄像 plan', kit.cli_capcut_plan));
        }
        if (shotId === 1 && kit.cli_capcut_preview_3s) {
          cmdsEl.appendChild(mkCopy('試剪｜compose 3s（鏡1）', kit.cli_capcut_preview_3s));
        }
        openPanel();
        return;
      }
      if (act === 'listen-shot' || act === 'watch-shot' || act === 'view-shot-frame') {
        if (!shotId) return;
        const nn = String(shotId).padStart(2, '0');
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜'
          + (act === 'listen-shot' ? '聽' : act === 'watch-shot' ? '看' : 'OpenArt')
          + ' 鏡 ' + nn;
        bodyEl.style.whiteSpace = 'normal';
        bodyEl.innerHTML = act === 'listen-shot'
          ? renderSingleShotAudioPanel(kit, shotId)
          : act === 'watch-shot'
            ? renderSingleShotVideoPanel(kit, shotId)
            : renderSingleShotFramePanel(kit, shotId);
        cmdsEl.classList.add('hidden');
        openPanel();
        return;
      }
      titleEl.textContent = kitDisplayTitle(kit, slug);
      cmdsEl.innerHTML = '';
      cmdsEl.classList.add('hidden');
      bodyEl.textContent = '';
      bodyEl.style.whiteSpace = '';
      if (act === 'portrait-public') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜K05｜分鏡疊圖入本集';
        setPanelStepIo('K05', slug, [
          '匯報｜只抄分鏡 RES→assets/storyboard_refs（compose local_ref）',
          '禁快訊頭像鏈：portrait.jpg／肖像庫掛點＝flash only',
          '分鏡資源數：' + (kit.storyboard_refs_count || 0),
        ].join('\n'));
        cmdsEl.classList.remove('hidden');
        if (kit.cli_resources_sync) {
          cmdsEl.appendChild(mkCopy('CLI｜K05 分鏡 RES→本集', kit.cli_resources_sync));
          cmdsEl.appendChild(mkCopy('CLI｜重抄（庫已手改）', kit.cli_resources_sync_refresh));
          if (kit.cli_resources_sync) {
            cmdsEl.appendChild(mkO25ExecRow('本機', 'K05 疊圖入本集', o25ExecOpts(
              slug, kit, kit.cli_resources_sync, '確認抄分鏡 RES 入本集', [
                '寫 assets/storyboard_refs/（非整頭像鏈）。',
              ]
            )));
          }
        }
      } else if (act === 'portrait-storyboard-refs') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜分鏡疊圖預覽';
        const lines = [
          '根目錄：goods/week/' + slug + '/assets/storyboard_refs/',
          kit.storyboard_compose_rel ? ('compose：' + kit.storyboard_compose_rel) : '（無 storyboard_compose.v1.json）',
          'compose 只讀本集 local_ref；下方案卡可預覽／編輯各 RES。',
        ];
        setPanelStepIo('P05', slug, lines.join('\n'));
        bodyEl.style.whiteSpace = 'normal';
        bodyEl.innerHTML = renderStoryboardRefsPanel(kit, slug);
        cmdsEl.classList.remove('hidden');
        if (kit.cli_resources_sync) {
          cmdsEl.appendChild(mkCopy('CLI｜同步到本集', kit.cli_resources_sync));
        }
        if (kit.storyboard_compose_rel) {
          const a = document.createElement('p');
          a.className = 'lc-exec-hint';
          a.innerHTML = '<a class="lc-io-link" href="#" data-rel="' + kit.storyboard_compose_rel + '">compose｜storyboard_compose.v1.json</a>';
          cmdsEl.appendChild(a);
        }
        openPanel();
        return;
      } else if (act === 'portrait-storyboard-frames') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜預覽 plates';
        const piecesDir = 'goods/week/' + slug + '/deliver/shot_pieces';
        const n = kit.storyboard_frames_count || ((kit.storyboard_frames || []).length) || 0;
        /* 只預覽｜禁套 P05 寫作 I/O｜正路＝shot_NN/plate.png */
        setPanelPlainText([
          '【預覽 plates｜只看圖｜$0】',
          '正路：' + piecesDir + '/shot_NN/plate.png',
          '相容舊：deliver/storyboard_frames/',
          '數量：' + n,
          '不做：不製圖（製圖＝L38）；不寫 memo（那是 P05／開分鏡劇本）',
          '新分頁＝開圖｜Finder＝標出檔案',
        ].join('\n'));
        bodyEl.style.whiteSpace = 'normal';
        const grid = document.createElement('div');
        grid.innerHTML = renderStoryboardFramesPanel(kit, slug);
        bodyEl.appendChild(grid);
        cmdsEl.classList.remove('hidden');
        const dirLink = document.createElement('p');
        dirLink.className = 'lc-exec-hint';
        dirLink.innerHTML = '<a class="lc-io-link" href="#" data-rel="'
          + esc(piecesDir)
          + '">開 shot_pieces（Finder）</a>';
        cmdsEl.appendChild(dirLink);
        openPanel();
        return;
      } else if (act === 'manual_ai_k06') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜外AI｜K06 頭像';
        setPanelStepIo('K06', slug, manualAiHowTo(slug, 'K06'));
        cmdsEl.classList.remove('hidden');
        const cliK06 = kit.cli_manual_ai_k06 || manualAiCli(slug, 'K06');
        cmdsEl.appendChild(mkCopy('複製 CLI（產生 bundle.md）', cliK06));
        cmdsEl.appendChild(mkO25ExecRow('本機', '執行產生 bundle', o25ExecOpts(
          slug, kit, cliK06, '確認產生 K06 輸入包', [
            '寫入 ops/template/WEEK/export/manual_ai/…/K06_bundle.md（template 中間產物）。',
          ]
        )));
        cmdsEl.appendChild(mkManualAiLocateRow(slug, 'K06'));
        const k06Link = document.createElement('p');
        k06Link.className = 'lc-exec-hint';
        k06Link.innerHTML =
          '手貼：<a class="lc-io-link" href="#" data-rel="'
          + 'ops/template/WEEK/prompts/AI頭像製作prompt.md">AI頭像製作prompt.md</a>';
        cmdsEl.appendChild(k06Link);
        openPanel();
        return;
      } else if (act === 'panorama-google-export') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜導出 Google 問法';
        bodyEl.style.whiteSpace = 'pre-wrap';
        const cliPg = String(kit.cli_panorama_google_export || '').trim();
        const promptRows = kit.outsource_media_prompt_files || [];
        const expRel = String(
          kit.outsource_media_primary_prompt_rel
          || (promptRows[0] && promptRows[0].rel)
          || ('goods/week/' + slug + '/deliver/outsource_media/')
        ).trim();
        const expHint = expRel.endsWith('/')
          ? '問法＝deliver/outsource_media/ 內 .txt／.md（檔名自訂）'
          : ('問法檔（現況）：' + expRel.split('/').pop());
        setPanelPlainText([
          '【P04｜Google 全景問法｜$0】',
          expHint,
          '講稿＝單獨上傳 Gemini（禁與問法併貼、禁寫入同檔）',
          '禁關係表｜暗色調錢權色',
          'Gemini：一輪一圖｜序號 1～4（頭＋單條）｜4＝人錢法理。',
          '導出＝整份選單 txt；實戰可只複製單序號；集內檔可手改。',
          'CapCut：透明PNG 上軌疊 M11 底軌（才看得見底下動態字）｜頂部掏空160px｜例 家族-精簡-透明.png',
        ].join('\n'));
        cmdsEl.innerHTML = '';
        cmdsEl.classList.remove('hidden');
        const narrRel = String(kit.narration_hormone_rel || '').trim();
        if (narrRel) {
          const narrRow = document.createElement('p');
          narrRow.className = 'lc-exec-hint';
          narrRow.innerHTML = '講稿（另附）：<a class="lc-io-link" href="#" data-rel="'
            + esc(narrRel) + '">' + esc(narrRel.split('/').pop() || 'narration') + '</a>';
          cmdsEl.appendChild(narrRow);
        }
        if (cliPg) {
          cmdsEl.appendChild(mkO25ExecRow('本機', '導出 Google 問法', o25ExecOpts(
            slug, kit, cliPg, '確認導出 Google 問法', [
              '只寫問法 → ' + expRel,
              '講稿不併入｜stdout 僅問法',
            ]
          )));
          cmdsEl.appendChild(mkCopy('CLI', cliPg));
        }
        if (promptRows.length) {
          const pl = document.createElement('ul');
          pl.className = 'lc-exec-hint';
          promptRows.forEach(function (row) {
            if (!row || !row.rel) return;
            const li = document.createElement('li');
            li.innerHTML = '問法：<a class="lc-io-link" href="#" data-rel="'
              + esc(row.rel) + '">' + esc(row.name || row.rel.split('/').pop()) + '</a>';
            pl.appendChild(li);
          });
          cmdsEl.appendChild(pl);
        } else if (!expRel.endsWith('/')) {
          const openExp = document.createElement('p');
          openExp.className = 'lc-exec-hint';
          openExp.innerHTML = '問法檔：<a class="lc-io-link" href="#" data-rel="'
            + esc(expRel) + '">' + esc(expRel.split('/').pop()) + '</a>';
          cmdsEl.appendChild(openExp);
        }
        (async function () {
          const cfg = getO25Exec();
          if (!(await pingO25Exec())) return;
          try {
            const r = await fetch(
              cfg.base + '/v1/panorama_google_prompt?slug=' + encodeURIComponent(slug)
            );
            if (r.status === 404) return;
            const data = await r.json().catch(() => ({}));
            if (r.ok && data.ok && data.text) {
              bodyEl.textContent = data.text;
              await copyTextAsync(data.text);
              const note = document.createElement('p');
              note.className = 'lc-exec-hint';
              note.textContent = '（已複製：僅問法｜講稿請用上連結另附）';
              cmdsEl.insertBefore(note, cmdsEl.firstChild);
            }
          } catch (e) { /* API 選配 */ }
        })();
        openPanel();
        return;
      } else if (act === 'panorama-google-upload') {
        const pano = pbtn.closest('.lc-ws-panorama');
        const inp = pano && pano.querySelector('.lc-pano-google-file');
        if (inp) inp.click();
        return;
      } else if (act === 'manual_ai_p05') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜L35 外AI分鏡包';
        /* L35≠P05：只產 bundle，不寫整檔 memo／compose */
        setPanelPlainText([
          '【L35 外AI分鏡包｜$0】',
          '只做一件事：打包 prompts＋本集現況 → P05_bundle.md 給外 AI',
          '輸入：topic／講稿現況＋prompts（P05 告示／再製／memo 規範…）',
          '輸出：ops/template/WEEK/export/manual_ai/' + slug + '/P05_bundle.md',
          '不做：不寫 deliver/storyboard_memo／compose（本機寫整檔＝上面【P05】）',
          '工人：flash_manual_ai_bundle --step P05 --write',
        ].join('\n'));
        cmdsEl.classList.remove('hidden');
        const cliP05 = kit.cli_manual_ai_p05 || manualAiCli(slug, 'P05');
        cmdsEl.appendChild(mkCopy('複製 CLI（產生 bundle.md）', cliP05));
        cmdsEl.appendChild(mkO25ExecRow('本機', 'L35 產生 bundle', o25ExecOpts(
          slug, kit, cliP05, '確認 L35 外AI分鏡包', [
            '只寫 export/manual_ai/…/P05_bundle.md｜非 goods 部件｜$0',
          ]
        )));
        cmdsEl.appendChild(mkManualAiLocateRow(slug, 'P05'));
        const p05Link = document.createElement('p');
        p05Link.className = 'lc-exec-hint';
        p05Link.innerHTML =
          '手貼（無 bundle）：<a class="lc-io-link" href="#" data-rel="'
          + 'ops/template/WEEK/prompts/分鏡prompt.md">分鏡prompt.md</a> → '
          + '<a class="lc-io-link" href="#" data-rel="ops/template/WEEK/prompts/short畫面佈局prompt.md">'
          + 'short畫面佈局prompt.md</a>';
        cmdsEl.appendChild(p05Link);
        openPanel();
        return;
      } else if (act === 'portrait-storyboard' || act === 'plates-all-panel') {
        const sbRel = kit.storyboard_rel || kit.storyboard_template_rel || '';
        const sbName = kit.storyboard_display_name || 'storyboard_memo_v14.md';
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜L38 製圖（write_ai plates）';
        const tailSb = [
          '正路：write_ai.config stages.plates＝vertex｜openart',
          '① P05 整檔 memo＋compose → ② L36 拆鏡 → ③ L38 flash_plates_run',
          'vertex＝layout→Pillow；openart＝openart.md --doc',
          'WORKER_JOBS：ops/template/WEEK/WORKER_JOBS.md',
        ].join('\n');
        setPanelStepIo('L38', slug, tailSb);
        bodyEl.style.whiteSpace = 'pre-wrap';
        cmdsEl.classList.remove('hidden');
        if (sbRel) {
          const pMemo = document.createElement('p');
          pMemo.className = 'lc-exec-hint';
          const aMemo = document.createElement('a');
          aMemo.className = 'lc-io-link';
          aMemo.href = '#';
          aMemo.dataset.rel = sbRel;
          aMemo.textContent = '總分鏡｜' + (sbRel.split('/').pop() || sbName);
          aMemo.addEventListener('click', (e) => {
            e.preventDefault();
            openWorkfileEditor(sbRel);
          });
          pMemo.appendChild(aMemo);
          cmdsEl.appendChild(pMemo);
        }
        if (kit.cli_shot_pieces_export) {
          cmdsEl.appendChild(mkCopy('CLI｜L36 拆鏡', kit.cli_shot_pieces_export));
        }
        const cliPlates = kit.cli_plates || (
          'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_plates_run.py --slug ' + slug
        );
        cmdsEl.appendChild(mkCopy('CLI｜L38 全鏡製圖', cliPlates));
        cmdsEl.appendChild(mkO25ExecRow('本機', 'L38 製全鏡插圖', o25ExecOpts(
          slug, kit, cliPlates, '確認 L38 製全鏡', [
            '分派＝write_ai stages.plates（vertex｜openart）。',
            '建議先 P05＋L36；openart 須已有 openart.md。',
          ]
        )));
        openPanel();
        return;
      } else if (act === 'portrait-make') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜本機製AI頭像';
        setPanelStepIo('K06', slug, [
          '（未掛肖像庫先點【公開】K05）',
          '庫：' + (kit.library_slug || '（未掛）'),
          'portrait.jpg：' + (kit.has_portrait ? '有' : '無'),
          '肖像庫已寫入本集：' + (kit.has_public ? '是' : '否'),
        ].join('\n'));
        cmdsEl.classList.remove('hidden');
        cmdsEl.appendChild(mkCopy('本 chat｜備自製', kit.chat_custom));
        cmdsEl.appendChild(mkCopy('CLI｜K06', kit.cli_custom));
        cmdsEl.appendChild(mkCopy('OpenArt｜intake', kit.cli_intake));
      } else if (act === 'shot-pieces-export') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜L36 拆鏡';
        /* 禁套 P05 寫作 AI I/O｜只拆檔 $0 */
        setPanelPlainText([
          '【L36 拆鏡｜$0】',
          '只做一件事：整檔 memo＋compose → deliver/shot_pieces/shot_NN/',
          '輸入：deliver/storyboard_memo_v14.md＋storyboard_compose.v1.json（先 P05）',
          '輸出：shot_NN/{memo.md,compose.json,narration.txt,…}',
          '不做：不製 plate（L38）、不 TTS、不代跑 OpenArt split',
          '工人：flash_shot_pieces.py --export',
        ].join('\n'));
        cmdsEl.classList.remove('hidden');
        const cliExp = kit.cli_shot_pieces_export || (
          'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_shot_pieces.py '
          + '--slug ' + slug + ' --export'
        );
        cmdsEl.appendChild(mkCopy('CLI｜L36 拆鏡', cliExp));
        cmdsEl.appendChild(mkO25ExecRow('本機', 'L36 拆鏡執行', o25ExecOpts(
          slug, kit, cliExp, '確認 L36 拆鏡｜只拆檔', [
            '整檔→shot_pieces｜$0｜覆寫前 archive｜不燒寫作 AI',
          ]
        )));
        openPanel();
        return;
      } else if (act === 'shot-pieces-assemble') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜L37 組整檔';
        const pieceN = (kit.piece_shot_ids || []).length;
        const composeN = (kit.compose_shot_ids || []).length;
        const hint = kit.compose_piece_hint
          || ('shot_pieces＝' + pieceN + '｜整檔 compose＝' + composeN);
        setPanelStepIo('P05', slug, [
          '代號：L37',
          '【為何】整檔 storyboard_compose.v1.json 與 shot_pieces 不同步',
          hint,
          '【繞過｜不停工】逐鏡 UI 已按 shot_pieces 列鏡；可直接口播／製圖／錄像',
          '【對齊整檔】flash_shot_pieces --assemble → 重組 compose＋memo（覆寫前 archive）',
          '禁：因整檔缺鏡就拒做／卡死閘門',
        ].join('\n'));
        cmdsEl.classList.remove('hidden');
        const cliAsm = kit.cli_shot_pieces_assemble || (
          'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_shot_pieces.py '
          + '--slug ' + slug + ' --assemble'
        );
        cmdsEl.appendChild(mkCopy('CLI｜L37 組整檔', cliAsm));
        cmdsEl.appendChild(mkO25ExecRow('本機', 'L37 組整檔執行', o25ExecOpts(
          slug, kit, cliAsm, '確認 L37 用 shot_pieces 重組整檔 compose', [
            '寫 deliver/storyboard_compose.v1.json＋memo（覆寫前 archive）。',
            '完成後刷新 Week Maker；逐鏡仍以件包為準。',
          ]
        )));
        openPanel();
        return;
      } else if (act === 'audio-all' || act === 'audio-merge' || act === 'audio-pick') {
        const compose = !!kit.has_storyboard_compose;
        const shotList = shotListForKit(kit, 'audio');
        if (act === 'audio-all') {
          titleEl.textContent = kitDisplayTitle(kit, slug) + '｜錄製全部分鏡口播（TTS×N）';
          /* 全鏡錄≠單步 M01 舊鏈：禁套 portrait／ep_auto 整集敘述 */
          setPanelPlainText([
            '【錄製全部分鏡口播｜$0 TTS｜一次出齊】',
            '等同逐鏡按①口播｜M01；本鈕＝--render-shots 跑完全部鏡',
            '每鏡輸入：shot_NN/narration.txt（或 memo 切段／hormone）',
            '每鏡輸出：deliver/shot_pieces/shot_NN/audio.mp3',
            '不做：不併 ep_auto（那是【合併分鏡口播】）；不渲 movie.mp4',
            '工人：week_shot_audio_worker --render-shots',
          ].join('\n'));
          cmdsEl.classList.remove('hidden');
          cmdsEl.appendChild(mkCopy('CLI｜--render-shots', kit.cli_shot_audio_render_shots));
          cmdsEl.appendChild(mkO25ExecRow('本機', '錄製全部分鏡口播', o25ExecOpts(
            slug, kit, kit.cli_shot_audio_render_shots, '確認錄製全部分鏡口播｜TTS×N', [
              '每鏡 narration／memo → audio.mp3｜$0｜覆寫前 archive',
            ]
          )));
        } else if (act === 'audio-merge') {
          titleEl.textContent = kitDisplayTitle(kit, slug) + '｜合併分鏡口播（concat｜可選）';
          /* 併音≠錄一鏡：禁套 M01 全套 I/O；只認各鏡 audio.mp3 */
          setPanelPlainText([
            '【合併分鏡口播｜$0｜可選試聽】',
            '只做一件事：把各鏡 audio.mp3 串成 audio/ep_auto_1p2x.mp3',
            '輸入：deliver/shot_pieces/shot_NN/audio.mp3（已審聽）',
            '輸出：audio/ep_auto_1p2x.mp3（整軌試聽）',
            '併片正路【併keywords_full_shots】＝各鏡 keywords_shot mp4（M11）',
            '禁：不重跑 TTS、不讀 narration／memo（那些是①口播）',
            '工人：week_shot_audio_worker --merge-shots',
          ].join('\n'));
          cmdsEl.classList.remove('hidden');
          cmdsEl.appendChild(mkCopy('CLI｜--merge-shots', kit.cli_shot_audio_merge_shots));
          cmdsEl.appendChild(mkO25ExecRow('本機', '合併分鏡口播', o25ExecOpts(
            slug, kit, kit.cli_shot_audio_merge_shots, '確認合併分鏡口播｜只 concat mp3', [
              '只串接各鏡 audio.mp3 → ep_auto_1p2x.mp3｜$0｜試聽用',
              '覆寫前自動 archive 舊 ep_auto_1p2x.mp3。',
            ]
          )));
        } else {
          titleEl.textContent = kitDisplayTitle(kit, slug) + '｜錄一鏡口播（M01）';
          setPanelStepIo('M01', slug, [
            '每鏡獨立 CLI：--render-shot N',
            '輸出：deliver/shot_pieces/shot_NN/audio.mp3',
            compose ? '鏡號＝錄像 shot_NN.mp4 同一 N' : '（本集無 compose 正本）',
          ].filter(Boolean).join('\n'));
          cmdsEl.classList.remove('hidden');
          if (!shotList.length) {
            bodyEl.textContent = kit.compose_piece_hint
              || '（尚無鏡表｜先有 shot_pieces/shot_NN/ 或 compose；禁整檔鎖死）';
            if (kit.cli_shot_pieces_assemble) {
              cmdsEl.appendChild(mkCopy('CLI｜繞過｜assemble 補整檔', kit.cli_shot_pieces_assemble));
            }
          }
          shotList.forEach(function (sh) {
            const sid = sh.id;
            const cli = sh.cli_render || (
              kit.cli_shot_audio_render_shots
                ? kit.cli_shot_audio_render_shots.replace('--render-shots', '--render-shot ' + sid)
                : ''
            );
            const label = '鏡 ' + String(sid).padStart(2, '0') + (sh.name ? '｜' + sh.name : '');
            if (cli) {
              cmdsEl.appendChild(mkO25ExecRow(
                '鏡' + sid + '｜M01',
                '①口播',
                o25ExecOpts(
                  slug, kit, cli, '確認錄製 ' + label + '｜口播', [
                    '代號：M01',
                    '本鏡 narration.txt → audio.mp3｜可多次覆蓋。',
                  ]
                )
              ));
              cmdsEl.appendChild(mkCopy('CLI｜口播｜' + label, cli));
            }
          });
        }
        openPanel();
        return;
      } else if (act === 'capcut-all') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜渲全鏡底軌（M10）';
        setPanelPlainText([
          '【渲·全鏡底軌｜M10｜CapCut 主軌｜$0 ffmpeg】',
          '等同逐鏡按③錄像｜M10；本鈕＝week_capcut_worker --render-shots',
          '每鏡輸入：plate.png＋compose.json＋audio.mp3',
          '每鏡輸出：shot_pieces/shot_NN/movie.mp4（不燒字幕）',
          '不要：plate_layout（L38 可跳）｜M11 關鍵字另選',
          '工人：week_capcut_worker.py --render-shots',
        ].join('\n'));
        cmdsEl.classList.remove('hidden');
        cmdsEl.appendChild(mkCopy('CLI｜--render-shots', kit.cli_capcut_render_shots));
        cmdsEl.appendChild(mkO25ExecRow('本機', '渲全鏡底軌 M10', o25ExecOpts(
          slug, kit, kit.cli_capcut_render_shots, '確認 M10 全鏡底軌', [
            '7× movie.mp4｜CapCut 依序拖主軌｜覆寫前 archive',
          ]
        )));
        openPanel();
        return;
      } else if (act === 'keywords-all') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜渲全鏡關鍵字（M11）';
        setPanelPlainText([
          '【渲·全鏡關鍵字｜M11｜可選上軌｜$0 ffmpeg】',
          '等同逐鏡按關鍵字｜M11；本鈕＝--all-shots',
          '每鏡輸入：audio.mp3＋compose.json',
          '每鏡輸出：deliver/phase1_keywords_shots/keywords_shot_NN.mp4',
          '併片：【併keywords_full_shots】（可選）',
          '工人：week_compose_keywords_render.py --all-shots',
        ].join('\n'));
        cmdsEl.classList.remove('hidden');
        cmdsEl.appendChild(mkCopy('CLI｜--all-shots', kit.cli_keywords_render_shots));
        cmdsEl.appendChild(mkO25ExecRow('本機', '渲全鏡關鍵字', o25ExecOpts(
          slug, kit, kit.cli_keywords_render_shots, '確認 M11 全鏡關鍵字', [
            '版面正本：plate_layout.config.json',
            '覆寫前 archive',
          ]
        )));
        openPanel();
        return;
      } else if (act === 'capcut-merge') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜併keywords_full_shots（concat）';
        const cliKwMerge = kit.cli_keywords_full_shots
          || kit.cli_keywords_merge_shots
          || '';
        setPanelPlainText([
          '【併keywords_full_shots｜M11｜$0】',
          'concat 各鏡 keywords_shot_NN.mp4 → deliver/phase1_keywords_shots/keywords_full_shots.mp4',
          '輸入：deliver/phase1_keywords_shots/keywords_shot_NN.mp4（相容 deliver/output_phase1/）',
          '禁：不重掛 ep_auto、不重讀 compose／plate',
          '工人：week_compose_keywords_render.py --merge-keywords-shots',
        ].join('\n'));
        cmdsEl.classList.remove('hidden');
        if (cliKwMerge) {
          cmdsEl.appendChild(mkCopy('CLI｜--merge-keywords-shots', cliKwMerge));
          cmdsEl.appendChild(mkO25ExecRow('本機', '併keywords_full_shots', o25ExecOpts(
            slug, kit, cliKwMerge, '確認併 keywords_full_shots｜只 concat', [
              '串接各鏡 keywords_shot → keywords_full_shots.mp4｜$0',
              '覆寫前自動 archive 舊 keywords_full_shots.mp4。',
            ]
          )));
        }
        openPanel();
        return;
      } else if (act === 'produce-chain') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜M00 整片（舊鏈）';
        setPanelStepIo('M00', slug, [
          produceIoTail(kit, slug),
          '',
          '無 storyboard_compose 時用；有 compose 請改【全鏡／單鏡／合併】。',
        ].join('\n'), {
          library_slug: kit.library_slug || '',
        });
        cmdsEl.classList.remove('hidden');
        cmdsEl.appendChild(mkCopy('本 chat｜影片製片', kit.chat_produce));
        cmdsEl.appendChild(mkCopy(
          'CLI｜M00（portrait_gate→口播→全片合成；預設不上載）',
          kit.cli_produce
        ));
        cmdsEl.appendChild(mkO25ExecRow('本機', '【M00】執行', o25ExecOpts(
          slug, kit, kit.cli_produce, '確認 M00 整片製片', [
            'run_episode.sh 全步；非逐鏡審片路線。',
          ]
        )));
      } else if (act === 'portrait-view') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜看頭像';
        const img = resolveMediaHref(kit, 'portrait_relpath', 'portrait_href');
        const src = kit.portrait_source === 'library' ? '肖像庫' : (kit.portrait_source === 'run' ? '本集 run' : '無');
        const hint = !img
          ? '匯報不要求肖像（長片＞180s｜主角不限 top10）；無頭可繼續分鏡／成片。'
          : (src === '肖像庫' ? '（選配預覽＝肖像庫；非必 K06）\n\n' : '');
        bodyEl.innerHTML = hint + (kit.portrait_relpath ? kit.portrait_relpath + '\n' : '') +
          (img ? mediaBlock('img', img, kit.portrait_relpath) : '');
      } else if (act === 'audio-make') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜整段口播（M01）';
        setPanelStepIo('M01', slug, stepIoTitleTail(kit, slug));
        cmdsEl.classList.remove('hidden');
        cmdsEl.appendChild(mkCopy('本 chat｜影片錄音', kit.chat_record));
        cmdsEl.appendChild(mkCopy('CLI｜--audio-only', kit.cli_record));
        cmdsEl.appendChild(mkO25ExecRow('本機', '執行整段口播', o25ExecOpts(
          slug, kit, kit.cli_record, '確認口播（M01）', [
            'run_episode.sh --audio-only（TTS）。',
            '執行中彈層顯示命令＋worldlens_run_episode.log 即時 tail。',
          ]
        )));
      } else if (act === 'audio-listen') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜聽口播';
        bodyEl.innerHTML = renderAudioListenPanel(kit, slug);
      } else if (act === 'video-view' || act === 'mp4-view') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜看片';
        bodyEl.style.whiteSpace = 'normal';
        bodyEl.innerHTML = renderWatchPanel(kit, slug);
      } else if (act === 'yt-desc') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜Studio 說明';
        const lines = [];
        const stTitle = cleanDisplayTitle(kit.yt_studio_title) || kitDisplayTitle(kit, slug);
        if (!kit.has_yt_desc) {
          lines.push(
            '⚠ 說明為草稿或未對題｜禁直接貼 Studio',
            '→ 依 prompts/發佈prompt.md 補滿後，刪 deliver/title_desc_STALE.txt 與稿末 title_desc_status=draft',
            ''
          );
        }
        if (stTitle && stTitle !== slug) {
          lines.push('【標題】', stTitle, '');
        }
        lines.push('【說明】', kit.yt_desc || '（尚無）');
        bodyEl.style.whiteSpace = 'pre-wrap';
        bodyEl.textContent = lines.join('\n');
        cmdsEl.classList.remove('hidden');
        if (kit.yt_desc && kit.has_yt_desc) {
          cmdsEl.appendChild(mkCopy('複製說明', kit.yt_desc));
        }
        if (stTitle && stTitle !== slug && kit.has_yt_desc) {
          cmdsEl.appendChild(mkCopy('複製標題', stTitle));
        }
      } else if (act === 'manual-publish' || act === 'force-publish') {
        const pk = kit.publish_channel_key || '';
        const isForce = act === 'force-publish';
        const hint = (isForce
          ? '⑥ M02 重傳：須 --force-reupload｜Studio 刪片後先按導入欄「刪片」登記。'
          : '⑥ M02：沒有值得看的就別發｜日 0～2 支｜部件非空才跑 CLI。')
          + ' YouTube Studio 手動上載＝人眼自判，不經此檢查。'
          + ' 預設 dahang_kuaixun；多頻道＝--channel 或 upload_config。'
          + (pk ? ('｜upload_config 首目標：' + pk) : '');
        setPanelStepIo('M02', slug, hint);
        cmdsEl.classList.remove('hidden');
        if (!isForce) {
          cmdsEl.appendChild(mkCopy('本 chat｜影片發佈', kit.chat_publish));
        }
        const cliPub = isForce ? kit.cli_publish_force : kit.cli_publish;
        const pubLab = isForce ? '⑥ 重傳（force）' : '⑥ 發佈上載';
        if (cliPub) {
          cmdsEl.appendChild(mkCopy('CLI｜' + (isForce ? '重傳' : '預設'), cliPub));
          cmdsEl.appendChild(mkO25ExecRow('本機', pubLab, o25ExecOpts(
            slug, kit, cliPub,
            isForce ? '確認⑥重傳（--force-reupload）' : '確認⑥影片發佈',
            [
              isForce
                ? '覆蓋本機收據／上載索引；須有成片 deliver。'
                : '單集 YouTube 上載；須有成片 deliver。',
            ].concat(channelVerifyBrief(kit.publish_ch || {}))
          )));
        }
        if (kit.cli_publish_config) {
          cmdsEl.appendChild(mkCopy('CLI｜upload_config 全目標', kit.cli_publish_config));
        }
      } else if (act === 'thumb-view') {
        const blocks = [];
        if (kit.thumb_status) {
          blocks.push('庫 thumb_status：' + kit.thumb_status);
        }
        if (kit.cover_preview_relpath) {
          const hPrev = resolveMediaHref(
            kit, 'cover_preview_relpath', 'cover_preview_href');
          blocks.push(
            '<div class="lc-thumb-cap">【構圖預覽】</div>');
          if (kit.cover_preview_relpath) {
            blocks.push('<code>' + esc(kit.cover_preview_relpath) + '</code>');
          }
          if (hPrev) {
            blocks.push(mediaBlock('img', hPrev, kit.cover_preview_relpath));
          }
        }
        if (kit.thumb_relpath) {
          const hThumb = resolveMediaHref(kit, 'thumb_relpath', 'thumb_href');
          blocks.push('<div class="lc-thumb-cap">【上載正本 thumb.jpg】</div>');
          blocks.push('<code>' + esc(kit.thumb_relpath) + '</code>');
          if (hThumb) {
            blocks.push(mediaBlock('img', hThumb, kit.thumb_relpath));
          }
        } else if (!kit.cover_preview_relpath) {
          blocks.push('尚無 deliver/thumb.jpg；可先放入或【製封面】M03。');
        }
        if (kit.yt_thumb_href && kit.video_id) {
          blocks.push('<div class="lc-thumb-cap">【YouTube CDN】</div>');
          blocks.push('<code>' + esc(kit.yt_thumb_href) + '</code>');
          blocks.push(mediaBlock('img', kit.yt_thumb_href, ''));
        }
        bodyEl.innerHTML = blocks.length ? blocks.join('') : '（尚無封面預覽）';
      } else if (act === 'thumb-make') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜M03 上封面';
        setPanelStepIo('M03', slug, [
          kit.video_id
            ? ('video_id：' + kit.video_id)
            : '（尚無 video_id＝須先發佈再上封面）',
        ].join('\n'));
        cmdsEl.classList.remove('hidden');
        cmdsEl.appendChild(mkCopy('本 chat｜影片上封面', kit.chat_cover));
        if (kit.cli_cover) {
          cmdsEl.appendChild(mkCopy('CLI｜M03 --thumb-only', kit.cli_cover));
        }
      } else if (act === 'thumb-batch') {
        titleEl.textContent = 'M09 標題封面批量對齊';
        setPanelStepIo('M09', slug);
        cmdsEl.classList.remove('hidden');
        if (kit.cli_m09) {
          cmdsEl.appendChild(mkCopy('CLI｜M09 日期區間', kit.cli_m09));
        }
      }
      openPanel();
      return;
    }
    const nbtn = ev.target.closest('[data-narr-act]');
    if (nbtn) {
      const wrap = nbtn.closest('.narr-ctl') || nbtn.closest('.prod-ctl');
      const act = nbtn.dataset.narrAct;
      if (nbtn.disabled && act !== 'edit' && act !== 'view') return;
      if (wrap && wrap.dataset.wipLocked === '1' && act === 'write') return;
      ev.preventDefault();
      ev.stopPropagation();
      const slug = wrap && wrap.dataset.slug;
      const kit = rowKit(slug);
      titleEl.textContent = kitDisplayTitle(kit, slug);
      cmdsEl.innerHTML = '';
      if (act === 'manual_ai') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜手工 AI｜K03 輸入包';
        setPanelStepIo('K03', slug, manualAiHowTo(slug, 'K03'));
        cmdsEl.classList.remove('hidden');
        const cliK03Bundle = kit.cli_manual_ai_k03 || manualAiCli(slug, 'K03');
        cmdsEl.appendChild(mkCopy('複製 CLI（產生 bundle.md）', cliK03Bundle));
      cmdsEl.appendChild(mkO25ExecRow('本機', '執行產生 bundle', o25ExecOpts(
        slug, kit, cliK03Bundle, '確認產生 K03 輸入包', [
          '寫入 export/manual_ai/…/K03_bundle.md；完成後 Finder 顯示 bundle。',
        ]
      )));
      cmdsEl.appendChild(mkManualAiLocateRow(slug, 'K03'));
        openPanel();
        return;
      } else if (act === 'write') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜K03／W01 寫稿';
        const tail = [kit.cli_write_note || '', '表頭📝 narration＝寫文稿分檔；禁詞＝banned'].filter(Boolean).join('\n');
        setPanelStepIo(['K03', 'W01'], slug, tail);
        cmdsEl.classList.remove('hidden');
        cmdsEl.appendChild(mkCopy('方式 A｜本 chat', kit.chat_write));
        if (kit.cli_write) cmdsEl.appendChild(mkCopy('方式 B｜K03 CLI（寫稿＋文稿寫完）', kit.cli_write));
        if (kit.cli_write) {
          cmdsEl.appendChild(mkO25ExecRow('本機', '②【寫】K03 執行', o25ExecOpts(
            slug, kit, kit.cli_write, '確認影片寫文稿（K03）', [
              '分派＝' + writeAiProviderLabel() + '（write_ai.config）。',
              writeAiMeterLine(),
              '執行中彈層顯示命令＋即時輸出（同 K01）。',
            ]
          )));
        }
        if (kit.cli_write_w01) cmdsEl.appendChild(mkCopy('方式 C｜W01＋產品ID（寫稿＋資源）', kit.cli_write_w01));
        if (kit.cli_write_w01_queue) {
          cmdsEl.appendChild(mkCopy('W01 入隊', kit.cli_write_w01_queue));
        }
        if (kit.cli_manual_ai_k03) {
          cmdsEl.appendChild(mkCopy('方式 D｜匯出手工AI包（K03）', kit.cli_manual_ai_k03));
        }
      } else if (act === 'view') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜預覽講稿';
        const head = kit.narration_path ? kit.narration_path + '\n\n' : '';
        setPanelPlainText(head + (kit.narration_body || '（尚無講稿）'));
        cmdsEl.classList.add('hidden');
      } else if (act === 'edit') {
        const narrRel = (kit && kit.narration_path)
          || ('goods/week/' + slug + '/audio/narration_v2_hormone.txt');
        openWorkfileEditor(narrRel);
        return;
      } else if (act === 'memo_make') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜P05 寫整檔分鏡';
        setPanelPlainText([
          '【P05 寫整檔分鏡｜寫作 AI】',
          '只寫一整份 memo＋一整份 compose（不拆鏡）',
          '輸入：topic/CURRENT.md＋'
            + (kit.narration_path || 'audio/narration_v2_hormone.txt'),
          '輸出：deliver/storyboard_memo_v14.md＋storyboard_compose.v1.json',
          '分派＝' + writeAiProviderLabel() + '｜' + writeAiMeterLine(),
          '講稿：' + (kit.has_narration ? '已有' : '尚無（先寫稿／外AI K03）'),
          '下一步：L36 拆鏡 → L38 製圖',
          '外AI 打包請另按【L35 外AI分鏡包】（只產 bundle）',
        ].join('\n'));
        cmdsEl.classList.remove('hidden');
        cmdsEl.appendChild(mkCopy('本 chat｜造劇本', kit.chat_memo_script || ('影片造劇本｜產品ID ' + slug)));
        const cliSb = kit.cli_storyboard_write || '';
        if (cliSb) {
          cmdsEl.appendChild(mkCopy('方式 B｜CLI｜P05（write_ai｜--no-export）', cliSb));
          cmdsEl.appendChild(mkO25ExecRow('本機', 'P05 寫整檔', o25ExecOpts(
            slug, kit, cliSb, '確認 P05 寫整檔 memo＋compose', [
              '分派＝' + writeAiProviderLabel() + '（write_ai.config）。',
              writeAiMeterLine(),
              '只寫整檔｜不拆鏡（L36 另按）',
            ]
          )));
        }
        const p05Link = document.createElement('p');
        p05Link.className = 'lc-exec-hint';
        p05Link.innerHTML =
          '門牌：<a class="lc-io-link" href="#" data-rel="ops/template/WEEK/prompts/分鏡prompt.md">分鏡prompt.md</a>｜'
          + '<a class="lc-io-link" href="#" data-rel="ops/template/WEEK/prompts/分鏡memo寫作規範.md">分鏡memo寫作規範.md</a>';
        cmdsEl.appendChild(p05Link);
        openPanel();
        return;
      } else if (act === 'memo_view') {
        titleEl.textContent = kitDisplayTitle(kit, slug) + '｜開分鏡劇本';
        const memoRel = kit.memo_script_path
          || ('goods/week/' + slug + '/deliver/storyboard_memo_v14.md');
        setPanelPlainText([
          '【開分鏡劇本｜只讀／手改｜$0】',
          '路徑：' + memoRel,
          '不做：不跑寫作 AI、不拆鏡、不製圖',
          '',
          kit.memo_script_body || '（尚無 storyboard_memo_v14.md｜先 P05 或手貼）',
        ].join('\n'));
        cmdsEl.classList.remove('hidden');
        if (memoRel) {
          const p = document.createElement('p');
          p.className = 'lc-exec-hint';
          const a = document.createElement('a');
          a.className = 'lc-io-link';
          a.href = '#';
          a.dataset.rel = memoRel;
          a.textContent = '開啟編輯｜' + memoRel.split('/').pop();
          a.addEventListener('click', (e) => {
            e.preventDefault();
            openWorkfileEditor(memoRel);
          });
          p.appendChild(a);
          cmdsEl.appendChild(p);
        }
        openPanel();
        return;
      }
      openPanel();
      return;
    }
    const btn = ev.target.closest('[data-topic-act]');
    if (!btn) return;
    const wrap = btn.closest('.topic-ctl');
    const act = btn.dataset.topicAct;
    if (btn.disabled || (wrap && wrap.dataset.wipLocked === '1' && act === 'k01')) {
      return;
    }
    ev.preventDefault();
    ev.stopPropagation();
    const slug = wrap && wrap.dataset.slug;
    const kit = (slug && kits[slug]) || { slug: slug || '', title: slug || '' };
    titleEl.textContent = kitDisplayTitle(kit, slug);
    cmdsEl.innerHTML = '';
    if (act === 'prompt') {
      const prom = loadK01PromptTxt();
      const shell = kit.k01_shell || '（缺 k01_shell）';
      titleEl.textContent = kitDisplayTitle(kit, slug) + '｜K01 prompt';
      setPanelPlainText(
        '【SDK 首則｜mbp_auto_topic_agent 實送】\n' + shell +
        '\n\n【必讀正本｜ops/template/WEEK/PROMPT.md（分檔 prompts/）】\n' + prom +
        '\n\n【運行時另讀（未併入 SDK 首則）】\n' +
        '- runs/HANDOFF.md\n' +
        '- ops/template/WEEK/WEEK_CATALOG.json（比刀）\n' +
        '- ops/system/docs/GROWTH_STRATEGY.md（PROMPT 指向時）'
      );
      cmdsEl.classList.add('hidden');
    } else if (act === 'manual_ai') {
      titleEl.textContent = kitDisplayTitle(kit, slug) + '｜手工 AI｜K01 輸入包';
      setPanelStepIo('K01', slug, manualAiHowTo(slug, 'K01'));
      cmdsEl.classList.remove('hidden');
      const cliK01Bundle = kit.cli_manual_ai_k01 || manualAiCli(slug, 'K01');
      cmdsEl.appendChild(mkCopy('複製 CLI（產生 bundle.md）', cliK01Bundle));
      cmdsEl.appendChild(mkO25ExecRow('本機', '執行產生 bundle', o25ExecOpts(
        slug, kit, cliK01Bundle, '確認產生 K01 輸入包', [
          '寫入 export/manual_ai/…/K01_bundle.md；完成後 Finder 顯示 bundle。',
        ]
      )));
      cmdsEl.appendChild(mkManualAiLocateRow(slug, 'K01'));
      openPanel();
      return;
    } else if (act === 'k01') {
      titleEl.textContent = kitDisplayTitle(kit, slug) + '｜影片選題 K01';
      const tail = [kit.rank_label || '', '表頭📝＝編輯 prompts/ 分分檔（儲存前備份）'].filter(Boolean).join('\n');
      setPanelStepIo('K01', slug, tail);
      cmdsEl.classList.remove('hidden');
      cmdsEl.appendChild(mkCopy('方式 A｜本 chat', kit.chat_k01 || ('影片選題｜產品ID ' + slug)));
      cmdsEl.appendChild(mkCopy('方式 B｜CLI', kit.cli_k01 || ''));
      if (kit.cli_k01) {
        cmdsEl.appendChild(mkO25ExecRow('本機', 'K01 選題', o25ExecOpts(
          slug, kit, kit.cli_k01, '確認影片選題（K01）', [
            '分派＝' + writeAiProviderLabel() + '（write_ai.config）。',
            writeAiMeterLine(),
            '跑完請重載頁。',
          ]
        )));
      }
      if (kit.cli_manual_ai_k01) {
        cmdsEl.appendChild(mkCopy('方式 D｜匯出手工AI包（K01）', kit.cli_manual_ai_k01));
      }
    } else if (act === 'knife') {
      const topicRel = (kit && kit.topic_current_rel)
        || ('goods/week/' + slug + '/topic/CURRENT.md');
      openWorkfileEditor(topicRel);
      return;
    }
    openPanel();
  });
  const stepPromptIdx = (function loadStepPrompts() {
    try {
      const el = document.getElementById('lc-step-prompts');
      if (el && el.textContent) return JSON.parse(el.textContent);
    } catch (e) {}
    return [];
  })();
  const promptEditor = document.getElementById('lc-prompt-editor');
  const promptTitle = document.getElementById('lc-prompt-title');
  const promptMeta = document.getElementById('lc-prompt-meta');
  const promptSelect = document.getElementById('lc-prompt-part-select');
  const promptText = document.getElementById('lc-prompt-text');
  const promptPreview = document.getElementById('lc-prompt-preview');
  const promptPreviewBtn = document.getElementById('lc-prompt-preview-btn');
  const promptSaveBtn = document.getElementById('lc-prompt-save-btn');
  let promptCurrentStep = '';
  let promptLoading = false;
  function closePromptEditor() {
    promptEditor?.classList.add('hidden');
    promptLoading = false;
    if (promptPreview) promptPreview.classList.add('hidden');
  }
  function partsForStep(stepKey) {
    const row = stepPromptIdx.find((r) => r && r.step === stepKey);
    if (!row) return [];
    const list = [{ id: row.part_id, label: row.label || row.part_id }];
    (row.extras || []).forEach((x) => {
      if (x && x.id) list.push({ id: x.id, label: x.label || x.id });
    });
    return list;
  }
  async function fetchPromptPart(partId) {
    const base = getO25Exec().base;
    const res = await fetch(
      base + '/v1/prompt?product=week&part_id=' + encodeURIComponent(partId)
    );
    if (!res.ok) throw new Error('read ' + res.status);
    return res.json();
  }
  async function loadPromptPart(partId) {
    if (!promptText || promptLoading) return;
    promptLoading = true;
    if (promptPreview) promptPreview.classList.add('hidden');
    promptText.value = '讀取中…';
    try {
      const data = await fetchPromptPart(partId);
      if (!data.ok) throw new Error(data.error || 'read_fail');
      promptTitle.textContent = (data.label || partId) + '｜工序 prompt';
      promptMeta.textContent = data.file_rel + '｜sha ' + (data.sha256 || '').slice(0, 10);
      promptText.value = data.body || '';
    } catch (err) {
      promptText.value = '（讀取失敗：' + err + '）';
    }
    promptLoading = false;
  }
  function openPromptEditor(stepKey, partId) {
    if (!promptEditor || !promptSelect) return;
    promptCurrentStep = stepKey || '';
    const opts = partsForStep(stepKey);
    promptSelect.innerHTML = '';
    opts.forEach((o) => {
      const opt = document.createElement('option');
      opt.value = o.id;
      opt.textContent = o.label + ' (' + o.id + ')';
      promptSelect.appendChild(opt);
    });
    const pick = partId || (opts[0] && opts[0].id) || '';
    if (pick) promptSelect.value = pick;
    promptEditor.classList.remove('hidden');
    loadPromptPart(promptSelect.value);
  }
  promptSelect?.addEventListener('change', () => loadPromptPart(promptSelect.value));
  document.getElementById('lc-prompt-x')?.addEventListener('click', closePromptEditor);
  document.getElementById('lc-prompt-backdrop')?.addEventListener('click', closePromptEditor);
  document.getElementById('lc-table')?.addEventListener('click', (ev) => {
    const btn = ev.target.closest('.lc-prompt-head');
    if (!btn) return;
    ev.preventDefault();
    ev.stopPropagation();
    openPromptEditor(btn.dataset.promptStep, btn.dataset.promptPart);
  });
  promptPreviewBtn?.addEventListener('click', async () => {
    if (!promptSelect || promptLoading) return;
    const partId = promptSelect.value;
    const base = getO25Exec().base;
    promptPreviewBtn.disabled = true;
    if (promptPreview) {
      promptPreview.classList.remove('hidden');
      promptPreview.textContent = '預覽中…';
    }
    try {
      const res = await fetch(base + '/v1/prompt/preview', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ product: 'week', part_id: partId }),
      });
      const data = await res.json();
      if (!data.ok) throw new Error(data.error || 'preview_fail');
      const chunks = (data.blocks || []).map((b) =>
        '── ' + (b.label || '') + ' ──\nCLI: ' + (b.cli || '') +
        '\nexit=' + (b.exit_code != null ? b.exit_code : '?') + '\n\n' + (b.text || '')
      );
      if (promptPreview) promptPreview.textContent = chunks.join('\n\n') || '（空）';
    } catch (err) {
      if (promptPreview) promptPreview.textContent = '預覽失敗：' + err;
    }
    promptPreviewBtn.disabled = false;
  });
  promptSaveBtn?.addEventListener('click', () => {
    if (!promptSelect || !promptText || promptLoading) return;
    const partId = promptSelect.value;
    const body = promptText.value;
    openConfirm({
      title: '儲存 prompt（先備份）',
      lines: [
        '分檔：' + partId,
        '會跑 entity_backup week 門牌＋單檔 .bak',
        '儲存後重刷產品列表',
      ],
      okLabel: '儲存',
      onOk: async () => {
        promptSaveBtn.disabled = true;
        try {
          const res = await fetch(getO25Exec().base + '/v1/prompt/save', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              confirm: true,
              product: 'week',
              part_id: partId,
              body: body,
              note: 'O25工序prompt編輯｜' + partId,
            }),
          });
          const data = await res.json();
          if (!data.ok) throw new Error(data.error || 'save_fail');
          if (partId === 'topic') k01PromptTxt = '';
          let msg = '已儲存｜備份 ' + (data.entity_backup_id || '—');
          if (data.file_snapshot_rel) msg += '\n快照 ' + data.file_snapshot_rel;
          if (confirmBody) confirmBody.textContent = msg;
          if (typeof window.__lcApplyPostData === 'function') window.__lcApplyPostData(data);
        } catch (err) {
          if (confirmBody) confirmBody.textContent = '儲存失敗：' + err;
          throw err;
        } finally {
          promptSaveBtn.disabled = false;
        }
      },
    });
  });
  function openK00FullAiPanel() {
    const op = getOpenProductStart();
    const sources = Array.isArray(op.full_ai_sources) ? op.full_ai_sources : [];
    titleEl.textContent = '開產品｜外AI｜來源檔＋生成 bundle';
    bodyEl.style.whiteSpace = 'normal';
    const parts = [
      '<p class="lc-io-extra"><b>順序：</b>先改下方各原始檔 → 再點【生成 bundle】→ 上傳最新 md。</p>',
      '<p class="lc-io-sec">【bundle 會打包的正本｜點藍鏈逐檔調整】</p>',
    ];
    if (sources.length) {
      sources.forEach((rel) => {
        parts.push('<div class="lc-io-line">· ' + linkifyIoLine(rel) + '</div>');
      });
    } else {
      parts.push('<div class="lc-io-line">· （缺 full_ai_sources｜重刷 LIFECYCLE）</div>');
    }
    parts.push('<p class="lc-io-sec">【不進 bundle｜K00 本機開產物目錄】</p>');
    parts.push(
      '<div class="lc-io-line">· '
      + linkifyIoLine('ops/template/WEEK/product_template/')
      + '<span class="lc-io-note">初值樣板</span></div>'
    );
    parts.push('<p class="lc-io-sec">【產出｜生成 bundle】</p>');
    parts.push(
      '<div class="lc-io-line">· <code>'
      + esc('ops/template/WEEK/export/WEEK_FULL_bundle.md')
      + '</code></div>'
    );
  const runbook = op.full_ai_runbook || 'ops/template/WEEK/prompts/GoogleAI模擬產線prompt.md';
    parts.push('<p class="lc-io-sec">【交件格式 A／B｜已併入 FULL bundle】</p>');
    parts.push(
      '<div class="lc-io-line">· ' + linkifyIoLine(runbook)
      + '<span class="lc-io-note">外 AI 交件＝僅單檔 WEEK_FULL_….md（內 ## FILE:）</span></div>'
    );
    bodyEl.innerHTML = parts.join('');
    cmdsEl.classList.remove('hidden');
    cmdsEl.innerHTML = '';
    const cliFull = op.cli_full_ai || manualAiCli('_open_product_', 'FULL');
    cmdsEl.appendChild(mkCopy('複製 CLI（生成 bundle）', cliFull));
    cmdsEl.appendChild(mkO25ExecRow('本機', '生成 bundle', {
      slug: '_open_product_',
      kit: { title: '開產品｜外AI FULL' },
      cli: cliFull,
      title: '確認生成 FULL bundle',
      lines: [
        '依「上方現況」各原始檔重新組裝。',
        '寫入 ops/template/WEEK/export/WEEK_FULL_bundle.md（WEEK template 產物）',
        '未點生成＝bundle 仍是舊版。',
      ],
    }));
    cmdsEl.appendChild(mkManualAiLocateRow('_open_product_', 'FULL'));
    openPanel();
  }
  document.getElementById('lc-open-product-ai-btn')?.addEventListener('click', openK00FullAiPanel);
  document.getElementById('lc-sync-yt-goods-btn')?.addEventListener('click', (ev) => {
    const btn = ev.currentTarget;
    openConfirm({
      title: '確認｜同步 YT 長片紀錄 → goods/week',
      lines: (function () {
        const day = syncYtSyncDate();
        const n = syncYtMaxVideos();
        return [
          '範圍（硬）：YT 長片（>180s）紀錄 → goods/week｜預設＝**全部**已知 id',
          '優先級：YT status ＞ goods 收據 ＞ DB（覆寫 privacy／title）',
          '絕對不是：掃頻道／下載全部 YT Shorts／下片檔',
          '人手 only：禁 cron／emit／Agent 自跑；本鈕＝確認人手',
          day
            ? ('可選日過濾：' + day + '｜僅產品 ID 前綴 ' + day + '_*')
            : '同步範圍：ALL｜goods 樹全部已知 video_id',
          'duration≤180s 略過｜批次 ' + n + '（0＝全部）',
          'goods/week 無樹→K00 clone；只寫 URI／upload 收據（不下 mp4）',
        ];
      })(),
      okLabel: '人手執行長片同步',
      onOk: () => doSyncYtToGoods(btn),
    });
  });
  document.getElementById('lc-sync-goods-db-btn')?.addEventListener('click', (ev) => {
    const btn = ev.currentTarget;
    openConfirm({
      title: '確認｜同步 goods→DB',
      lines: [
        '掃描 goods/week/* 全部產品目錄',
        '庫已有同 ID：先 db_mirror/archive/ 留底再寫入',
        '單向鏡像：廢棄標記、部件 URI、upload/ 收據',
        '完成後重刷 week Maker 表',
      ],
      okLabel: '執行',
      onOk: () => doSyncAllGoodsToDb(btn),
    });
  });
  document.getElementById('lc-g01-push-btn')?.addEventListener('click', () => {
    offerG01PushDocs();
  });
  document.getElementById('lc-g01-pull-btn')?.addEventListener('click', () => {
    offerG01PullDocs();
  });
  document.getElementById('lc-g02-push-btn')?.addEventListener('click', () => {
    offerG02PushWorkspace();
  });
  document.getElementById('lc-g02-status-btn')?.addEventListener('click', () => {
    offerG02Status();
  });
  async function doO25HttpShutdown() {
    const { base } = getO25Exec();
    const postStop = (url) => fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ confirm: true }),
    });
    async function tryStop(url) {
      try {
        const r = await postStop(url);
        const data = await r.json().catch(() => ({}));
        if (r.ok) return { ok: true, data };
        return { ok: false, status: r.status, data };
      } catch (e) {
        return { ok: false, status: 0, err: e };
      }
    }
    const execRes = await tryStop(base + '/v1/o25_http/stop');
    if (execRes.ok) return execRes.data;
    let repRes = null;
    if (window.location.protocol !== 'file:') {
      repRes = await tryStop('/_worldlens/o25_http_stop');
      if (repRes.ok) return repRes.data;
    }
    if (execRes.status === 404 && repRes && repRes.status === 404) {
      throw new Error(
        '兩個服務都還是舊行程（無關閉 API）。請先終端：python3 ops/system/o25_local_exec.py --stop-all'
      );
    }
    if (execRes.status === 404 && !repRes) {
      throw new Error(
        'o25-exec 無關閉路由；請用 HTTP 開本頁，或終端 --stop-all'
      );
    }
    const errMsg = (execRes.data && execRes.data.error)
      || (repRes && repRes.data && repRes.data.error)
      || ('HTTP ' + (execRes.status || repRes.status));
    throw new Error(errMsg);
  }
  document.getElementById('lc-o25-shutdown-btn')?.addEventListener('click', () => {
    openConfirm({
      title: '關閉 O25 本機 HTTP',
      lines: [
        '將停止本機 reports-http 與 o25-exec（MBP＝9038／9037｜DEPLOY＝9238／9237）。',
        '關閉後【執行】、路徑編輯不可用。',
        '要再用：weekMaker 或 python3 ops/system/o25_local_exec.py 再啟',
      ],
      okLabel: '關閉系統',
      onOk: async () => {
        try {
          await doO25HttpShutdown();
          alert('已關閉 O25 HTTP；可關本頁。');
        } catch (err) {
          alert(
            '關閉失敗：' + err
            + '\n\n終端備援：python3 ops/system/o25_local_exec.py --stop-all'
          );
        }
      },
    });
  });
  document.getElementById('lc-open-product-btn')?.addEventListener('click', () => {
    const op = getOpenProductStart();
    titleEl.textContent = '影片開產品｜K00';
    setPanelStepIo('K00', '（新產品ID）',
      '【硬】產品一出生＝完整體；K01/K03/K05…＝選配提品質，非必須。');
    cmdsEl.classList.remove('hidden');
    cmdsEl.innerHTML = '';
    cmdsEl.appendChild(mkCopy('方式 A｜本 chat', op.chat || '影片開產品'));
    cmdsEl.appendChild(mkCopy('方式 B｜CLI', op.cli || ''));
    const fb = document.createElement('button');
    fb.type = 'button';
    fb.className = 'lc-exec-btn';
    fb.textContent = '方式 C｜外AI 全流程 bundle';
    fb.addEventListener('click', openK00FullAiPanel);
    cmdsEl.appendChild(fb);
    if (op.cli) {
      cmdsEl.appendChild(mkO25ExecRow('本機', 'K00 開產品', {
        slug: '_open_product_',
        kit: { title: '影片開產品｜K00' },
        cli: op.cli,
        title: '確認開產品（K00）',
        lines: ['配號＋目錄＋全套部件', '不燒 token', '跑完請重載頁'],
      }));
    }
    openPanel();
  });

  function writeAiProviderLabel() {
    const id = (writeAiState && writeAiState.provider) || 'cursor_sdk';
    const list = (writeAiState && writeAiState.providers) || [];
    const hit = list.find((p) => p && p.id === id);
    return (hit && hit.label) || id;
  }
  function writeAiMeterLine() {
    const id = (writeAiState && writeAiState.provider) || 'cursor_sdk';
    const list = (writeAiState && writeAiState.providers) || [];
    const hit = list.find((p) => p && p.id === id);
    return (hit && hit.meter) || '';
  }
  function writeAiStageId(stage) {
    const st = (writeAiState && writeAiState.stages) || {};
    if (stage === 'plates') return st.plates || 'vertex';
    return st[stage] || (writeAiState && writeAiState.provider) || 'cursor_sdk';
  }
  function writeAiPlatesLabel() {
    return writeAiStageId('plates');
  }
  function writeAiStagesSummary() {
    return '選題=' + writeAiStageId('topic')
      + '｜寫稿=' + writeAiStageId('narration')
      + '｜分鏡=' + writeAiStageId('storyboard')
      + '｜製圖=' + writeAiStageId('plates');
  }
  function renderWriteAiSwitch() {
    const host = document.getElementById('lc-write-ai-btns');
    if (!host) return;
    const list = (writeAiState && writeAiState.providers) || [];
    const cur = (writeAiState && writeAiState.provider) || 'cursor_sdk';
    host.innerHTML = '';
    list.forEach((p) => {
      if (!p || !p.id) return;
      if (p.id === 'openart') return; /* 製圖段另鈕 */
      const b = document.createElement('button');
      b.type = 'button';
      b.dataset.writeAi = p.id;
      b.textContent = p.label || p.id;
      b.title = (p.meter || p.id)
        + '｜一次改選題＋寫稿＋分鏡'
        + (p.id === 'vertex' ? '＋製圖→vertex' : '')
        + '｜' + writeAiStagesSummary();
      if (p.enabled === false) {
        b.disabled = true;
        b.title = (p.label || p.id) + '｜未接／停用';
      }
      if (p.id === cur) b.classList.add('on');
      b.addEventListener('click', () => setWriteAiProvider(p.id));
      host.appendChild(b);
    });
    const platesHost = document.getElementById('lc-write-ai-plates-btns');
    if (platesHost) {
      platesHost.innerHTML = '';
      ['vertex', 'openart'].forEach((pid) => {
        const meta = list.find((p) => p && p.id === pid) || { id: pid, label: pid };
        const b = document.createElement('button');
        b.type = 'button';
        b.dataset.writeAiPlates = pid;
        b.textContent = meta.label || pid;
        b.title = (meta.meter || pid) + '｜只改 stages.plates（L38）';
        if (meta.enabled === false) {
          b.disabled = true;
        }
        if (pid === writeAiPlatesLabel()) b.classList.add('on');
        b.addEventListener('click', () => setWriteAiProvider(pid, 'plates'));
        platesHost.appendChild(b);
      });
    }
    const hint = document.getElementById('lc-write-ai-plates-hint');
    if (hint) {
      hint.textContent = writeAiStagesSummary();
      hint.title = '點＝開 write_ai.config.json｜總開關改寫作三段；製圖鈕改 plates';
      hint.style.cursor = 'pointer';
      hint.onclick = function () { openWriteAiConfigFile(); };
    }
  }
  const WRITE_AI_CONFIG_REL = 'ops/template/WEEK/write_ai.config.json';
  function openWriteAiConfigFile() {
    openWorkfileEditor(WRITE_AI_CONFIG_REL);
  }
  function openWriteAiCliHelp() {
    const cfgRel = WRITE_AI_CONFIG_REL;
    titleEl.textContent = '寫作／製圖 AI｜CLI 何時用';
    ioEditBackup = null;
    ioEditRel = '';
    bodyEl.style.whiteSpace = 'normal';
    let snap = '';
    try {
      snap = JSON.stringify(writeAiState || {}, null, 2);
    } catch (_e) {
      snap = String(writeAiState || '');
    }
    const helpLines = [
      '現況｜寫作總開關＝' + writeAiProviderLabel() + '｜' + writeAiStagesSummary(),
      '總開關（Cursor／Vertex）＝一次改 topic＋narration＋storyboard；Vertex 並把 plates→vertex',
      '製圖鈕＝stages.plates（預設 local $0｜可改 openart｜vertex）',
      '',
      '【Plan B｜H00 純手工｜必留】K00 開產品後可手替全部 topic／講稿／memo／compose／plate／mp3／mp4',
      '①口播｜M01＝TTS；③關鍵字｜M11＝ffmpeg｜皆不依賴寫作 AI',
      '亦可 CapCut 手剪 deliver/yt_upload.mp4 蓋回後再發佈（上次用法）',
      '詳＝prompts/00_手動工序索引.md｜O25 彈層 H00',
      '',
      '【何時｜K01 選題】已有產品目錄要自動選題',
      '【如何】flash_write_ai_run --stage topic --slug <ID> --emit',
      '',
      '【何時｜K03 寫稿】題已定要寫講稿',
      '【如何】flash_write_ai_run --stage narration --slug <ID> --emit',
      '',
      '【何時｜P05 分鏡】講稿齊→整檔 memo＋compose（不拆鏡）',
      '【如何】flash_write_ai_run --stage storyboard --slug <ID> --no-export',
      '',
      '【何時｜L36 拆鏡】P05 後、製圖前（$0）',
      '【如何】flash_shot_pieces --slug <ID> --export',
      '',
      '【何時｜L38 製圖】要 plate.png｜分派＝stages.plates',
      '【如何】flash_plates_run --slug <ID> [--shot N]',
      '',
      '【何時｜只重渲】已有 plate_layout（$0）',
      '【如何】week_plate_layout --slug <ID> --render-shots',
      '',
      '各格彈層＝flash_step_io【何時用】【如何用｜CLI】｜頁底應用說明同表',
    ].join('\n');
    bodyEl.innerHTML =
      '<p class="lc-exec-hint">正本＝'
      + '<a class="lc-io-link" href="#" data-rel="' + esc(cfgRel) + '" title="點開編輯／檢視">'
      + esc(cfgRel) + '</a>'
      + '（手改即可；不必跑 py）｜'
      + '<button type="button" class="tbtn t-cmd" id="lc-write-ai-open-cfg-panel">開設定檔</button>'
      + '</p>'
      + '<pre class="lc-write-ai-snap" style="max-height:14rem;overflow:auto;font-size:12px;'
      + 'background:#f8fafc;border:1px solid #e2e8f0;padding:8px;border-radius:6px">'
      + esc(snap) + '</pre>'
      + '<pre style="white-space:pre-wrap;margin:0">' + esc(helpLines) + '</pre>';
    const openBtn = document.getElementById('lc-write-ai-open-cfg-panel');
    if (openBtn) openBtn.addEventListener('click', openWriteAiConfigFile);
    cmdsEl.classList.remove('hidden');
    cmdsEl.innerHTML = '';
    const openRow = document.createElement('div');
    openRow.className = 'lc-exec-row';
    const openLab = document.createElement('strong');
    openLab.textContent = 'CONFIG｜檢視／手改';
    const openB = document.createElement('button');
    openB.type = 'button';
    openB.className = 'tbtn t-cmd';
    openB.textContent = '開 write_ai.config.json';
    openB.title = cfgRel;
    openB.addEventListener('click', openWriteAiConfigFile);
    openRow.appendChild(openLab);
    openRow.appendChild(openB);
    cmdsEl.appendChild(openRow);
    const slugHint = '<產品ID>';
    cmdsEl.appendChild(mkCopy(
      'CLI｜K01 選題',
      'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_write_ai_run.py --stage topic --slug ' + slugHint + ' --emit'
    ));
    cmdsEl.appendChild(mkCopy(
      'CLI｜K03 寫稿',
      'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_write_ai_run.py --stage narration --slug ' + slugHint + ' --emit'
    ));
    cmdsEl.appendChild(mkCopy(
      'CLI｜P05 分鏡',
      'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_write_ai_run.py --stage storyboard --slug ' + slugHint + ' --no-export'
    ));
    cmdsEl.appendChild(mkCopy(
      'CLI｜L36 拆鏡',
      'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_shot_pieces.py --slug ' + slugHint + ' --export'
    ));
    cmdsEl.appendChild(mkCopy(
      'CLI｜L38 製圖',
      'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_plates_run.py --slug ' + slugHint
    ));
    cmdsEl.appendChild(mkCopy('CONFIG｜正本路徑', cfgRel));
    openPanel();
  }
  async function setWriteAiProvider(providerId, stage) {
    const stg = (stage || '').trim();
    if (!providerId) return;
    if (!stg && writeAiState && writeAiState.provider === providerId) return;
    if (stg === 'plates' && writeAiPlatesLabel() === providerId) return;
    let base;
    try { base = getO25Exec().base; } catch (e) {
      alert('需 o25-exec 才能切換寫作／製圖 AI');
      return;
    }
    try {
      const body = {
        confirm: true,
        provider: providerId,
        note: stg ? ('maker_switch_' + stg) : 'maker_switch_all',
      };
      if (stg) body.stage = stg;
      const res = await fetch(base + '/v1/write_ai_config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        alert('切換失敗：' + (data.error || res.status));
        return;
      }
      writeAiState = data;
      try {
        const el = document.getElementById('lc-write-ai');
        if (el) el.textContent = JSON.stringify(data);
      } catch (e2) {}
      renderWriteAiSwitch();
    } catch (err) {
      alert('切換失敗：' + String(err));
    }
  }
  renderWriteAiSwitch();
  document.querySelectorAll(
    'a.wl-peer-corner[href*="OPS"], .wl-reports-nav a[href*="OPS_CONSOLE"], #lc-flash-cmds a[href*="OPS_CONSOLE"]'
  ).forEach(function(a) {
    var raw = a.getAttribute('href') || '';
    var hash = raw.indexOf('#');
    var frag = hash >= 0 ? raw.slice(hash) : '';
    if (location.protocol === 'http:' || location.protocol === 'https:') {
      a.setAttribute('href', '/OPS_CONSOLE.html' + frag);
    } else {
      a.setAttribute('href', relOutHref('OPS_CONSOLE.html') + frag);
    }
  });
  document.getElementById('lc-write-ai-open-cfg-btn')?.addEventListener('click', openWriteAiConfigFile);
  document.getElementById('lc-write-ai-help-btn')?.addEventListener('click', openWriteAiCliHelp);

  window.__lcSetKits = function(t, n, p) {
    kits = t && typeof t === 'object' ? t : {};
    narrKits = n && typeof n === 'object' ? n : {};
    prodKits = p && typeof p === 'object' ? p : {};
    try {
      const el = document.getElementById('lc-topic-kits');
      if (el) el.textContent = JSON.stringify(kits);
      const el2 = document.getElementById('lc-narration-kits');
      if (el2) el2.textContent = JSON.stringify(narrKits);
      const el3 = document.getElementById('lc-produce-kits');
      if (el3) el3.textContent = JSON.stringify(prodKits);
    } catch (e) {}
    try {
      Object.keys(prodKits).forEach(function (s) {
        if (prodKits[s] && prodKits[s].remake_mode) applyRemakeUnlock(s);
        else applyRemakeFromFlag(s, false);
      });
    } catch (e2) {}
  };
})();
</script>
"""

_LIFECYCLE_LIVE_JS = r"""
<script>
(function(){
  let dataUrl = null;
  try {
    dataUrl = new URL('__LC_DATA_JSON__', location.href).href;
  } catch (e) { dataUrl = null; }
  if (location.protocol === 'file:') {
    dataUrl = null;
  }
  function mediaBusy() {
    try {
      return Array.prototype.some.call(
        document.querySelectorAll('audio,video'),
        (m) => m && !m.paused && !m.ended
      );
    } catch (_e) { return false; }
  }
  function applySnapshot(snap) {
    if (!snap || typeof snap !== 'object') return;
    /* 播放中禁重灌 tbody（會拆掉 audio/video 節點） */
    if (snap.tbody_html && typeof window.__lcReloadBody === 'function' && !mediaBusy()) {
      window.__lcReloadBody(snap.tbody_html);
    }
    if (snap.meta_html) {
      const meta = document.querySelector('.meta');
      if (meta) meta.innerHTML = snap.meta_html;
    }
    if (typeof window.__lcSetKits === 'function') {
      window.__lcSetKits(
        snap.topic_kits,
        snap.narration_kits,
        snap.produce_kits
      );
    }
    const el = document.getElementById('lc-live-snapshot');
    if (el) {
      try { el.textContent = JSON.stringify(snap); } catch (e2) {}
    }
    if (snap.generated_at) {
      document.documentElement.setAttribute('data-lc-generated', snap.generated_at);
    }
  }
  let lastStamp = '';
  try {
    const snapEl = document.getElementById('lc-live-snapshot');
    if (snapEl && snapEl.textContent) {
      const s0 = JSON.parse(snapEl.textContent);
      lastStamp = s0.generated_at || s0.catalog_updated_at || '';
    }
  } catch (e) {}
  let pullBusy = false;
  async function pullData(opts) {
    if (!dataUrl || pullBusy || document.hidden) return;
    if (mediaBusy()) return;
    const force = !!(opts && opts.force);
    pullBusy = true;
    try {
      const r = await fetch(dataUrl + '?_=' + Date.now(), { cache: 'no-store' });
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const snap = await r.json();
      const stamp = snap.generated_at || snap.catalog_updated_at || '';
      if (force || (stamp && stamp !== lastStamp)) {
        if (stamp) lastStamp = stamp;
        applySnapshot(snap);
      }
    } catch (err) {
      /* ignore */
    } finally {
      pullBusy = false;
    }
  }
  /* 執行完成：用 POST／job 回應套用｜禁 timer 拉 JSON */
  window.__lcApplyPostData = function (data) {
    if (!data || typeof data !== 'object') return;
    if (data.snapshot) {
      applySnapshot(data.snapshot);
      const stamp = data.snapshot.generated_at || data.snapshot.catalog_updated_at || '';
      if (stamp) lastStamp = stamp;
    }
    const p = data.ui_patch;
    if (p && p.slug && p.kind && typeof window.__lcPatchShot === 'function') {
      // shot_id=0＝全鏡 video_all／audio_all／plate_all
      window.__lcPatchShot(p.slug, p.shot_id || 0, p.kind, p);
    }
  };
  window.__lcPullSnapshot = function (force) {
    /* 保留手動；預設勿用｜執行後請走 __lcApplyPostData */
    pullData({ force: !!force });
  };
  window.__lcSchedulePullAfterExec = function () { /* no-op｜改 POST snapshot */ };
  window.__lcSoftReload = function () { /* no-op｜改 POST snapshot */ };
})();
</script>
"""

_LIFECYCLE_JS = """
<script>
(function(){
  const body = document.getElementById('lc-body');
  if (!body) return;
  const COLS = __COLS__;
  let sortKey = 'day';
  let sortDir = -1;
  let groupMode = 'none';
  const PAGE_SIZE = __PAGE_SIZE__;
  let pageIndex = 0;
  const thead = document.querySelector('#lc-table thead');
  let allRows = [...body.querySelectorAll('tr.lc-row')];
  let workshopBySlug = new Map();
  const MAKER_PLACE = 'lc_maker_place_v1';
  const wsPage = document.getElementById('lc-workshop-page');
  const wsMount = document.getElementById('lc-workshop-page-mount');
  const wsSlugEl = document.getElementById('lc-workshop-page-slug');
  function indexWorkshopRows() {
    workshopBySlug = new Map();
    body.querySelectorAll('tr.lc-prod-workshop-row').forEach(wr => {
      const s = (wr.dataset.workshopSlug || '').trim();
      if (s) workshopBySlug.set(s, wr);
      wr.classList.add('hidden');
    });
  }
  window.__lcWorkshopRow = function(slug) {
    const s = (slug || '').trim();
    return s ? workshopBySlug.get(s) || null : null;
  };
  function workshopSlugFromUrl() {
    try {
      return (new URLSearchParams(location.search).get('workshop') || '').trim();
    } catch (_e) {
      return '';
    }
  }
  function saveMakerPlace() {
    const sc = document.getElementById('lc-table-scroll');
    try {
      sessionStorage.setItem(MAKER_PLACE, JSON.stringify({
        pageIndex: pageIndex || 0,
        groupMode: groupMode || 'none',
        sortKey: sortKey || 'day',
        sortDir: sortDir,
        scrollY: window.scrollY || 0,
        tableScroll: sc ? sc.scrollTop : 0,
        tableScrollLeft: sc ? sc.scrollLeft : 0,
      }));
    } catch (_e) {}
  }
  function applyMakerPlace(st) {
    if (!st) return;
    if (st.groupMode === 'track' || st.groupMode === 'none' || st.groupMode === 'day') {
      groupMode = st.groupMode;
    }
    if (typeof st.pageIndex === 'number' && st.pageIndex >= 0) pageIndex = st.pageIndex;
    if (st.sortKey) sortKey = st.sortKey;
    if (typeof st.sortDir === 'number') sortDir = st.sortDir;
    document.querySelectorAll('[data-group]').forEach(b => {
      b.classList.toggle('on', b.dataset.group === groupMode);
    });
  }
  function restoreMakerScroll(st) {
    if (!st) return;
    const sc = document.getElementById('lc-table-scroll');
    requestAnimationFrame(() => {
      if (sc) {
        sc.scrollTop = Number(st.tableScroll) || 0;
        sc.scrollLeft = Number(st.tableScrollLeft) || 0;
      }
      window.scrollTo(0, Number(st.scrollY) || 0);
    });
  }
  function showWorkshopPage(slug) {
    if (!wsPage || !wsMount) return false;
    if (wsSlugEl) wsSlugEl.textContent = slug;
    wsPage.hidden = false;
    wsPage.classList.remove('hidden');
    document.body.classList.add('lc-workshop-page-mode');
    document.title = '製片workshop｜' + slug;
    window.scrollTo(0, 0);
    function wsUnlockRemakeIfNeeded(s) {
      try {
        const el3 = document.getElementById('lc-produce-kits');
        const pk = el3 && el3.textContent ? JSON.parse(el3.textContent) : {};
        const onFrag = wsMount.querySelector('.prod-ctl[data-remake-on="1"]');
        if (
          (pk[s] && pk[s].remake_mode) || onFrag
        ) {
          if (typeof window.__lcApplyRemakeUnlock === 'function') {
            window.__lcApplyRemakeUnlock(s);
          }
        }
      } catch (_e) {}
    }
    const fill = (html) => {
      wsMount.innerHTML = html || '<p class="hint">（無 workshop fragment）</p>';
      wsUnlockRemakeIfNeeded(slug);
    };
    // 優先：獨立 fragment（reports/workshop/<slug>.html｜動態 fetch）
    if (location.protocol !== 'file:') {
      const fragUrl = new URL(
        'workshop/' + encodeURIComponent(slug) + '.html',
        location.href
      ).href;
      wsMount.innerHTML = '<p class="hint">載入製片workshop…</p>';
      fetch(fragUrl + '?_=' + Date.now(), { cache: 'no-store' })
        .then((r) => {
          if (!r.ok) throw new Error('HTTP ' + r.status);
          return r.text();
        })
        .then((html) => fill(html))
        .catch((err) => {
          const wr = workshopBySlug.get(slug);
          const inner = wr && wr.querySelector('.lc-prod-workshop');
          if (inner) fill(inner.outerHTML);
          else {
            fill(
              '<p class="hint">載入失敗：' + String(err)
              + '｜請重刷 LIFECYCLE（寫出 workshop fragment）</p>'
            );
          }
        });
      return true;
    }
    const wr = workshopBySlug.get(slug);
    const inner = wr && wr.querySelector('.lc-prod-workshop');
    if (!inner) {
      fill('<p class="hint">file:// 無法 fetch｜請用 reports-http 開 week/LIFECYCLE.html</p>');
      return true;
    }
    fill(inner.outerHTML);
    return true;
  }
  function hideWorkshopPage() {
    if (wsPage) {
      wsPage.hidden = true;
      wsPage.classList.add('hidden');
    }
    if (wsMount) wsMount.innerHTML = '';
    if (wsSlugEl) wsSlugEl.textContent = '';
    document.body.classList.remove('lc-workshop-page-mode');
    document.title = document.querySelector('h1')
      ? document.querySelector('h1').textContent
      : 'week Maker';
  }
  window.__lcOpenWorkshopPage = function(slug) {
    const s = (slug || '').trim();
    if (!s) return;
    saveMakerPlace();
    // 獨立頁 WORKSHOP.html（再落地 LIFECYCLE?workshop= 以共用執行 JS）
    try {
      const u = new URL('WORKSHOP.html', location.href);
      u.searchParams.set('slug', s);
      location.assign(u.href);
    } catch (_e) {
      const u2 = new URL(location.href);
      u2.searchParams.set('workshop', s);
      location.assign(u2.href);
    }
  };
  window.__lcCloseWorkshopPage = function() {
    try {
      location.assign(new URL('LIFECYCLE.html', location.href).href);
    } catch (_e) {
      const u = new URL(location.href);
      u.searchParams.delete('workshop');
      location.assign(u.href);
    }
  };
  function syncWorkshopFromUrl() {
    const slug = workshopSlugFromUrl();
    if (slug) {
      if (!showWorkshopPage(slug)) hideWorkshopPage();
    } else {
      hideWorkshopPage();
    }
  }
  window.addEventListener('popstate', () => {
    const slug = workshopSlugFromUrl();
    if (slug) {
      showWorkshopPage(slug);
    } else {
      let st = null;
      try {
        st = JSON.parse(sessionStorage.getItem(MAKER_PLACE) || 'null');
      } catch (_e) { st = null; }
      hideWorkshopPage();
      applyMakerPlace(st);
      applyView();
      restoreMakerScroll(st);
    }
  });
  function detachTableRows() {
    allRows.forEach(r => { if (r.parentNode === body) r.remove(); });
    workshopBySlug.forEach(wr => { if (wr.parentNode === body) wr.remove(); });
  }
  function workshopRowFor(mainRow) {
    const slug = (mainRow.dataset.sortSlug || '').trim();
    return slug ? workshopBySlug.get(slug) || null : null;
  }
  function appendMainRow(r) {
    body.appendChild(r);
    const wr = workshopRowFor(r);
    if (wr) {
      wr.classList.add('hidden');
      body.appendChild(wr);
    }
  }
  indexWorkshopRows();
  try {
    const st0 = JSON.parse(sessionStorage.getItem(MAKER_PLACE) || 'null');
    if (st0 && !workshopSlugFromUrl()) applyMakerPlace(st0);
  } catch (_e) {}
  window.__lcReloadBody = function(html) {
    const keepSlug = workshopSlugFromUrl();
    body.innerHTML = html || '';
    allRows = [...body.querySelectorAll('tr.lc-row')];
    indexWorkshopRows();
    applyView();
    if (keepSlug) showWorkshopPage(keepSlug);
  };
  function rowVisible(r) {
    if (groupMode === 'track') {
      const t = r.dataset.track || '';
      return t === 'wip' || t === 'recent';
    }
    return true;
  }
  function paintPager(total, page, pages) {
    const meta = document.getElementById('lc-pager-meta');
    const prev = document.getElementById('lc-pager-prev');
    const next = document.getElementById('lc-pager-next');
    if (meta) {
      const from = total ? (page * PAGE_SIZE + 1) : 0;
      const to = Math.min(total, (page + 1) * PAGE_SIZE);
      meta.textContent = total
        ? ('第 ' + (page + 1) + '/' + pages + ' 頁｜' + from + '–' + to + '／共 ' + total + ' 筆（每頁 ' + PAGE_SIZE + '）')
        : '共 0 筆';
    }
    if (prev) prev.disabled = page <= 0;
    if (next) next.disabled = page >= pages - 1 || total === 0;
  }
  function sortField(k) {
    if (/^step\\d+$/.test(k)) return 'sortStep' + k.slice(4);
    return 'sort' + k.charAt(0).toUpperCase() + k.slice(1);
  }
  function paintSortHead() {
    if (!thead) return;
    thead.querySelectorAll('th.sortable').forEach(th => {
      th.classList.remove('sort-asc', 'sort-desc');
      const k = th.dataset.sort;
      if (k !== sortKey) return;
      th.classList.add(sortDir < 0 ? 'sort-desc' : 'sort-asc');
    });
  }
  function cmp(a, b) {
    const ka = sortField(sortKey);
    const va = (a.dataset[ka] || '').toLowerCase();
    const vb = (b.dataset[ka] || '').toLowerCase();
    if (va < vb) return -sortDir;
    if (va > vb) return sortDir;
    return (a.dataset.sortSlug || '').localeCompare(b.dataset.sortSlug || '') * sortDir;
  }
  function clearGroups() {
    body.querySelectorAll('tr.lc-group').forEach(n => n.remove());
  }
  function insertGroup(label) {
    const tr = document.createElement('tr');
    tr.className = 'lc-group';
    const td = document.createElement('td');
    td.colSpan = COLS;
    td.textContent = label;
    tr.appendChild(td);
    body.appendChild(tr);
  }
  function applyView() {
    clearGroups();
    const filtered = allRows.filter(rowVisible).sort(cmp);
    const total = filtered.length;
    const pages = Math.max(1, Math.ceil(total / PAGE_SIZE) || 1);
    if (pageIndex >= pages) pageIndex = pages - 1;
    if (pageIndex < 0) pageIndex = 0;
    const start = pageIndex * PAGE_SIZE;
    const list = filtered.slice(start, start + PAGE_SIZE);
    detachTableRows();
    if (groupMode === 'none') {
      list.forEach(r => appendMainRow(r));
    } else {
      let prevDay = '';
      let prevTrack = '';
      list.forEach(r => {
        if (groupMode === 'track') {
          const t = {
            wip:'在製',recent:'近線',offline:'下架'
          }[r.dataset.track] || r.dataset.track;
          if (t !== prevTrack) {
            insertGroup('── ' + t + ' ──');
            prevTrack = t;
            prevDay = '';
          }
        }
        if (groupMode === 'day') {
          const d = r.dataset.dayGroup || r.dataset.day || '—';
          if (d !== prevDay) {
            let tag = '';
            if (r.dataset.track === 'wip') tag = '在製｜';
            insertGroup('📅 ' + tag + d);
            prevDay = d;
          }
        }
        appendMainRow(r);
      });
    }
    paintSortHead();
    paintPager(total, pageIndex, pages);
  }
  const pagerPrev = document.getElementById('lc-pager-prev');
  const pagerNext = document.getElementById('lc-pager-next');
  if (pagerPrev) {
    pagerPrev.addEventListener('click', () => {
      if (pageIndex > 0) { pageIndex -= 1; applyView(); }
    });
  }
  if (pagerNext) {
    pagerNext.addEventListener('click', () => {
      pageIndex += 1;
      applyView();
    });
  }
  document.querySelectorAll('th.sortable').forEach(th => {
    th.addEventListener('click', () => {
      const k = th.dataset.sort;
      if (!k) return;
      if (sortKey === k) sortDir *= -1;
      else {
        sortKey = k;
        sortDir = (k === 'day') ? -1 : 1;
      }
      pageIndex = 0;
      applyView();
    });
  });
  document.querySelectorAll('[data-group]').forEach(btn => {
    btn.addEventListener('click', () => {
      groupMode = btn.dataset.group || 'none';
      pageIndex = 0;
      document.querySelectorAll('[data-group]').forEach(b => {
        b.classList.toggle('on', b.dataset.group === groupMode);
      });
      applyView();
    });
  });
  document.querySelectorAll('[data-group]').forEach(b => {
    if (b.dataset.group === groupMode) b.classList.add('on');
  });
  applyView();
  syncWorkshopFromUrl();
  if (!workshopSlugFromUrl()) {
    try {
      const stBack = JSON.parse(sessionStorage.getItem(MAKER_PLACE) || 'null');
      if (stBack) restoreMakerScroll(stBack);
    } catch (_e) {}
  }
})();
</script>
"""


PAGE_SIZE = 10


def _lifecycle_pager_html() -> str:
    """產品列表分頁列（每頁 PAGE_SIZE｜禁日曆篩）。"""
    return (
        '<div class="toolbar toolbar-pager" role="navigation" aria-label="產品列表分頁">'
        '<button type="button" id="lc-pager-prev" class="lc-pager-btn" title="上一頁">上一頁</button>'
        '<span id="lc-pager-meta" class="lc-pager-meta">分頁</span>'
        '<button type="button" id="lc-pager-next" class="lc-pager-btn" title="下一頁">下一頁</button>'
        f'<span class="hint">每頁 {PAGE_SIZE} 筆｜點表頭排序</span>'
        "</div>"
    )


def _lifecycle_meta_inner(data: dict[str, Any], rec_hint: str) -> str:
    return (
        f"檔={html.escape(FLASH_LIFECYCLE_REL)}｜"
        f"庫戳={html.escape(str(data.get('updated_at') or '—'))}｜"
        f"列={data.get('n', 0)}（在製={data.get('wip_n', 0)}｜"
        f"近線={data.get('recent_n', 0)}｜下架={data.get('offline_n', 0)}｜"
        f"庫孤兒={data.get('catalog_orphan_n', 0)}）｜"
        f"近線窗={RECENT_SLUG_WINDOW_DAYS}日｜"
        f"{rec_hint}｜"
        "K00＝完整產品可發佈｜覆寫自動 archive｜禁重做按鈕｜部件格①–⑥｜"
        "③製片＝逐鏡 mp3→含音 mp4｜YT＝串接 shot mp4｜ep_auto可選試聽｜快訊＝單鏡｜"
        "靜默上載＝內容非空｜Studio＝人眼｜各格顯 run 實檔"
    )


def render_html(data: dict[str, Any]) -> tuple[str, dict[str, Any], dict[str, str]]:
    rows = _default_order(data.get("rows") or [])
    pager_html = _lifecycle_pager_html()
    rec = next((r for r in rows if r.get("topic_recommend")), None)
    rec_hint = ""
    if rec:
        rec_hint = (
            f"｜<strong>本輪建議題</strong>＝{html.escape(str(rec.get('title') or ''), quote=False)}"
            f"（slug <code>{html.escape(str(rec.get('slug') or ''))}</code>）"
        )
    meta_inner = _lifecycle_meta_inner(data, rec_hint)
    peer_corner_css_s = ""
    peer_corner_html = ""
    try:
        from reports_http_nav import (  # noqa: WPS433
            nav_bar,
            nav_bar_css,
            ops_console_href,
            peer_corner_css,
            peer_corner_link,
        )

        reports_nav_css = nav_bar_css() + peer_corner_css()
        reports_nav_html = nav_bar(anchor="lifecycle", o25=True)
        peer_corner_html = peer_corner_link(anchor="lifecycle")
        href_ops_cmds = ops_console_href(anchor="lifecycle", fragment="ops-commands")
    except Exception:  # noqa: BLE001
        reports_nav_css = ""
        reports_nav_html = ""
        peer_corner_html = ""
        href_ops_cmds = "../../../../reports/OPS_CONSOLE.html#ops-commands"
    try:
        from command_menu_print import flash_commands_section_css  # noqa: WPS433

        flash_cmd_css = flash_commands_section_css()
    except Exception:  # noqa: BLE001
        flash_cmd_css = ""
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    step_headers = [(s[1], s[2]) for s in STEPS]
    ncol = 3 + len(STEPS)  # 日期、產品ID｜標題、導入 + 工序格
    workshops_out: dict[str, str] = {}
    tbody_html = "".join(
        _row_tr(
            row,
            step_headers=len(step_headers),
            workshops_out=workshops_out,
        )
        for row in rows
    )
    kits = {str(r["slug"]): r["topic_kit"] for r in rows if r.get("topic_kit")}
    narr_kits = {
        str(r["slug"]): r["narration_kit"] for r in rows if r.get("narration_kit")
    }
    prod_kits = {
        str(r["slug"]): r["produce_kit"] for r in rows if r.get("produce_kit")
    }
    k01_prompt_txt = k01_prompt_promt_body()
    k01_start = {
        "chat": "影片選題",
        "cli": local_cli_topic(),
        "cli_multi": local_cli_topic_multi(),
    }
    try:
        from flash_manual_ai_bundle import (  # noqa: WPS433
            FULL_RUNBOOK_REL,
            manifest_prompt_paths,
        )

        _full_ai_sources = manifest_prompt_paths()
    except Exception:  # noqa: BLE001
        _full_ai_sources = []
        FULL_RUNBOOK_REL = "ops/template/WEEK/prompts/GoogleAI模擬產線prompt.md"
    open_product_start = {
        "chat": chat_open_product(),
        "cli": cli_open_product(),
        "cli_full_ai": cli_manual_ai_bundle("_open_product_", step="FULL"),
        "chat_full_ai": "開產品｜外AI全流程",
        "full_ai_sources": _full_ai_sources,
        "full_ai_runbook": FULL_RUNBOOK_REL,
    }
    snapshot: dict[str, Any] = {
        "schema": "worldlens.flash_lifecycle.snapshot/v1",
        "generated_at": generated_at,
        "catalog_updated_at": data.get("updated_at"),
        "meta_html": meta_inner,
        "tbody_html": tbody_html,
        "topic_kits": kits,
        "narration_kits": narr_kits,
        "produce_kits": prod_kits,
        "k01_prompt_txt": k01_prompt_txt,
        "k01_start": k01_start,
        "open_product_start": open_product_start,
        "workshop_dir": WORKSHOP_DIR_SIBLING,
        "workshop_page": WORKSHOP_HTML_SIBLING,
        "workshop_slugs": sorted(workshops_out.keys()),
    }
    parts = [
        "<!DOCTYPE html>",
        f'<html lang="zh-Hant" data-lc-generated="{html.escape(generated_at, quote=True)}"><head><meta charset="utf-8"/>',
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"/>',
        f"<title>{html.escape(O25_PAGE_TITLE)}</title>",
        "<style>",
        reports_nav_css,
        flash_cmd_css,
        "body{font:var(--lc-fs-page)/1.5 -apple-system,BlinkMacSystemFont,\"Segoe UI\",sans-serif;"
        "margin:12px 16px 24px;background:#f6f4f0;color:#111;max-width:100%}",
        ":root{"
        "--lc-fs-page:15px;--lc-fs-meta:13px;--lc-fs-th:12px;--lc-fs-cell:13px;"
        "--lc-fs-title:12px;--lc-fs-id:11px;--lc-fs-compact:11px;--lc-fs-hint:12px;"
        "--lc-btn-fs:12px;--lc-btn-lh:1.3;--lc-btn-py:5px;--lc-btn-px:5px;"
        "--lc-btn-fw:600;--lc-btn-grp-fs:11px;--lc-btn-grp-lh:1.3}",
        "#lc-table .tbtn{font-size:var(--lc-btn-fs)!important;line-height:var(--lc-btn-lh)!important;"
        "padding:var(--lc-btn-py) var(--lc-btn-px)!important;font-weight:var(--lc-btn-fw);"
        "white-space:normal;text-align:center}",
        "td.import-lane .tbtn{font-size:var(--lc-fs-compact)!important;"
        "line-height:1.25!important;padding:4px 3px!important}",
        "h1{font-size:1.3rem;font-weight:700;margin:0 0 8px;letter-spacing:.01em}",
        ".meta{color:#555;margin:0 0 12px;font-size:var(--lc-fs-meta);line-height:1.55}",
        "table{border-collapse:collapse;width:100%;background:#fff;border:1px solid #ddd;table-layout:fixed}",
        "th,td{border:1px solid #e8e8e8;padding:6px 7px;vertical-align:middle;font-size:var(--lc-fs-cell)}",
        "th{background:#eef5f1;font-size:var(--lc-fs-th);font-weight:600}",
        "th.col-day,td.day{width:4.2em;max-width:4.6em;font-size:var(--lc-fs-compact);padding:3px 3px;line-height:1.2;"
        "overflow:hidden;text-overflow:ellipsis;white-space:nowrap}",
        "th.title-head,td.title.col-narrow{width:6.4em;max-width:7.2em;min-width:5.8em;"
        "font-size:var(--lc-fs-title);line-height:1.3;overflow:hidden;white-space:normal}",
        ".lc-product-id{font-size:var(--lc-fs-id);margin:0 0 2px}",
        ".lc-product-title{font-size:var(--lc-fs-title);-webkit-line-clamp:2}",
        "th.import-head,td.import-lane{width:2.6em;max-width:2.9em;text-align:center;"
        "font-size:var(--lc-fs-compact);font-weight:600;padding:2px 2px;white-space:normal;line-height:1.2}",
        "td.import-lane .import-ctl{width:100%}",
        ".import-ctl{display:flex;flex-direction:column;align-items:center;gap:2px}",
        "td.import-lane .t-import{font-weight:700;background:#fef3c7;border-color:#d97706}",
        "td.import-lane .t-import:disabled{opacity:.45;background:#f3f4f6}",
        "td.import-lane .t-discard{font-weight:700;color:#b91c1c;border-color:#dc2626;background:#fef2f2}",
        "td.import-lane .t-discard:disabled{opacity:.45;color:#888}",
        "td.import-lane .t-studio-del{font-weight:700;color:#9a3412;border-color:#ea580c;background:#fff7ed}",
        "td.import-lane .t-studio-del:disabled{opacity:.45;color:#888;background:#f3f4f6}",
        ".lc-import-warn{color:#b91c1c;font-weight:700;line-height:1.45;margin:8px 0}",
        ".lc-import-list{font-size:var(--lc-fs-hint);line-height:1.45;margin:6px 0 10px}",
        ".topic-rec{display:inline-block;margin-right:4px;padding:0 5px;border-radius:4px;"
        "font-size:var(--lc-fs-compact);font-weight:700;background:#fff4cc;color:#b45309;border:1px solid #d9a006}",
        ".topic-rank{display:inline-block;margin-right:4px;font-size:var(--lc-fs-compact);font-weight:600;color:#888}",
        ".lc-product-id{font-family:ui-monospace,Menlo,Consolas,monospace;"
        "line-height:1.3;color:#555;word-break:break-all}",
        ".lc-product-title{line-height:1.35;color:#111;display:-webkit-box;"
        "-webkit-box-orient:vertical;overflow:hidden}",
        ".lc-upload-hist{margin-top:4px;display:flex;flex-wrap:wrap;align-items:center;gap:3px 4px;"
        "line-height:1.25;max-width:100%}",
        ".lc-uh-lab{font-size:10px;font-weight:700;color:#64748b;flex:0 0 auto}",
        ".lc-uh-chip{font-size:10px;font-family:ui-monospace,Menlo,Consolas,monospace;"
        "padding:1px 4px;border-radius:4px;border:1px solid #cbd5e1;text-decoration:none;"
        "color:#334155;word-break:break-all}",
        ".lc-uh-chip.lc-uh-active{border-color:#047857;box-shadow:0 0 0 1px #a7f3d0}",
        ".lc-uh-chip.lc-uh-deleted{background:#fef2f2;border-color:#fecaca;color:#991b1b}",
        ".lc-uh-chip.lc-uh-public{background:#ecfdf5;border-color:#a7f3d0;color:#065f46}",
        ".lc-uh-st{font-weight:700;margin-left:2px}",
        ".lc-ws-upload-hist{margin:10px 0 6px;padding:8px 10px;background:#f8fafc;"
        "border:1px solid #e2e8f0;border-radius:6px}",
        ".lc-ws-upload-hist .lab{font-weight:700;font-size:12px;margin:0 0 6px}",
        ".lc-uh-table{width:100%;border-collapse:collapse;font-size:11px}",
        ".lc-uh-table th,.lc-uh-table td{border:1px solid #e2e8f0;padding:3px 5px;text-align:left;"
        "vertical-align:top}",
        ".lc-uh-table th{background:#eef2f7;font-weight:700}",
        ".lc-uh-table .lc-uh-deleted{color:#b91c1c;font-weight:700}",
        ".lc-uh-table .lc-uh-public{color:#047857;font-weight:700}",
        "th.lc-grid{width:3.2em;max-width:3.5em;font-size:var(--lc-fs-th);line-height:1.2;text-align:center;padding:3px 2px}",
        "th.lc-grid .n{font-size:13px;font-weight:700}",
        "th.lc-grid .h{font-size:var(--lc-fs-compact);line-height:1.2}",
        "th.lc-grid .lc-prompt-head{font-size:var(--lc-fs-compact);padding:0 1px;margin:0 0 2px}",
        "th.lc-grid[data-sort=\"step1\"],td.lc-step.topic-wip,"
        "td.lc-step.topic-review{width:3.6em;max-width:3.9em;padding:2px 2px}",
        "td.lc-step.topic-review .topic-btns,td.lc-step.narr-review .narr-btns{"
        "flex-direction:column;align-items:stretch;width:100%}",
        "td.lc-step.topic-review .tbtn,td.lc-step.narr-review .tbtn{"
        "font-size:var(--lc-btn-fs)!important;padding:4px 3px!important}",
        "td.lc-step .topic-ctl,td.lc-step .narr-ctl,td.lc-step .prod-ctl,td.lc-step .death-ctl"
        "{display:flex;flex-direction:column;align-items:center;gap:3px}",
        ".death-btns{display:flex;flex-wrap:wrap;justify-content:center;gap:3px}",
        ".topic-dot,.narr-dot,.prod-dot{font-size:14px;line-height:1}",
        ".topic-btns,.narr-btns{display:flex;flex-wrap:wrap;justify-content:center;gap:3px}",
        ".prod-btns{display:flex;flex-wrap:wrap;justify-content:center;gap:3px}",
        ".prod-btns.prod-stack{flex-direction:column;flex-wrap:nowrap;align-items:stretch;"
        "width:100%;max-width:none;gap:4px}",
        ".prod-btns.prod-flow{display:grid;grid-template-columns:1fr 1fr;gap:4px 5px;"
        "align-items:stretch;width:100%}",
        ".prod-btns.prod-flow .prod-grp{grid-column:1/-1}",
        ".prod-btns.prod-flow .prod-shot-row,.prod-btns.prod-flow .prod-shot-empty{"
        "grid-column:1/-1}",
        ".prod-shot-row{margin:3px 0 5px;padding:4px 0 5px;border-bottom:1px solid #e8eef4}",
        ".prod-shot-row:last-of-type{border-bottom:0}",
        ".prod-shot-head{display:flex;align-items:center;gap:5px;margin-bottom:4px;"
        "font-size:var(--lc-fs-compact);line-height:1.3;color:#334155}",
        ".prod-shot-num{font-family:ui-monospace,Menlo,monospace;font-weight:700;"
        "color:#0f766e;flex:0 0 auto}",
        ".prod-shot-name{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;"
        "white-space:nowrap}",
        ".prod-shot-st{flex:0 0 auto;font-family:ui-monospace,Menlo,monospace;"
        "font-size:var(--lc-fs-id);line-height:1.3;white-space:normal;max-width:10em;"
        "color:#64748b;letter-spacing:.02em}",
        ".prod-shot-lanes{display:flex;flex-direction:column;gap:3px;width:100%}",
        ".prod-shot-lane{display:grid;grid-template-columns:2.4em minmax(4.5em,auto) 1fr;"
        "gap:3px 5px;align-items:center;width:100%}",
        ".prod-shot-src-lab{font-size:var(--lc-fs-id);font-weight:700;color:#64748b;"
        "letter-spacing:.02em;flex:0 0 auto}",
        ".prod-shot-src{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;"
        "font-size:var(--lc-fs-id);line-height:1.25}",
        ".prod-shot-src-link{font-size:var(--lc-fs-id)!important;word-break:normal}",
        ".prod-shot-src-miss{color:#94a3b8;font-size:var(--lc-fs-id)}",
        ".prod-shot-btns{display:flex;flex-wrap:wrap;gap:3px;width:100%;justify-content:flex-end}",
        ".prod-shot-btns .tbtn{flex:0 1 auto;width:auto;min-width:2em;"
        "font-size:var(--lc-btn-fs)!important;padding:4px 3px!important}",
        ".prod-shot-btns .tbtn.t-shot-desk{flex:1 1 auto;font-weight:700;"
        "background:#eff6ff;border-color:#93c5fd}",
        ".prod-shot-empty{display:block;width:100%;font-size:var(--lc-fs-hint);color:#94a3b8;"
        "padding:3px 0}",
        ".prod-shot-sync-warn{grid-column:1/-1;margin:4px 0 8px;padding:8px 10px;"
        "border:1px solid #f59e0b;border-radius:8px;background:#fffbeb;color:#92400e;"
        "font-size:var(--lc-fs-hint);line-height:1.45}",
        ".prod-shot-sync-warn .prod-shot-sync-bypass{margin-top:4px;opacity:.95}",
        ".prod-shot-sync-warn .prod-shot-sync-cli{margin-top:6px}",
        ".prod-shot-sync-warn .prod-shot-sync-cli code{display:block;white-space:pre-wrap;"
        "word-break:break-all;font-size:11px;background:#fff;border:1px solid #fde68a;"
        "border-radius:6px;padding:6px 8px}",
        ".prod-shot-sync-warn .tbtn{margin-top:6px}",
        ".lc-shot-src-sec{margin:10px 0 12px;padding:8px 10px;border:1px solid #e2e8f0;"
        "border-radius:8px;background:#f8fafc}",
        ".lc-shot-src-sec h4{margin:0 0 6px;font-size:var(--lc-fs-hint);color:#334155}",
        ".lc-shot-src-actions{display:flex;flex-wrap:wrap;gap:6px;align-items:center;"
        "margin-top:8px}",
        ".lc-shot-src-actions .lc-exec-row{margin:0}",
        ".prod-chain-hint{display:block;grid-column:1/-1;width:100%;font-size:var(--lc-fs-compact);"
        "line-height:1.35;color:#64748b;margin:0 0 5px}",
        ".prod-chain-sub{font-size:var(--lc-fs-id);color:#94a3b8;margin:-2px 0 5px}",
        ".prod-btns.prod-stack .tbtn,.prod-btns.prod-flow .tbtn{width:100%;min-width:0;"
        "box-sizing:border-box}",
        ".prod-btns.prod-flow .prod-shot-btns .tbtn{width:auto}",
        ".prod-grp{display:block;width:100%;margin:5px 0 2px;padding:2px 0 0;"
        "font-size:var(--lc-btn-grp-fs);line-height:var(--lc-btn-grp-lh);font-weight:700;"
        "color:#475569;letter-spacing:.02em;"
        "border-top:1px solid #e2e8f0;text-align:left}",
        ".prod-btns.prod-stack .prod-grp:first-child{margin-top:0;border-top:0;padding-top:0}",
        ".lc-media{max-width:100%;margin-top:8px}",
        ".lc-thumb-cap{margin:12px 0 4px;font-weight:600;font-size:var(--lc-fs-hint);color:#3a5548}",
        ".lc-panel-body code{font-size:var(--lc-fs-compact);word-break:break-all}",
        ".lc-io-link{color:#1d4ed8;text-decoration:underline;cursor:pointer;"
        "word-break:break-all;font-size:inherit}",
        ".lc-io-note{color:#555;font-size:var(--lc-fs-hint);margin-left:8px;font-weight:400;"
        "text-decoration:none;display:inline}",
        ".lc-io-sec{margin-top:10px;font-weight:700;font-size:var(--lc-fs-th);color:#1e3a5f}",
        ".lc-io-sec:first-child{margin-top:0}",
        ".lc-io-line{font-size:var(--lc-fs-cell);line-height:1.5;margin:3px 0 3px 6px;color:#222}",
        ".lc-io-cli code{font-size:var(--lc-fs-compact);word-break:break-all}",
        ".lc-io-extra{margin-top:10px;color:#444;font-size:var(--lc-fs-hint)}",
        ".lc-io-editor{width:100%;min-height:min(50vh,420px);font-family:ui-monospace,Menlo,monospace;"
        "font-size:13px;line-height:1.5;box-sizing:border-box;padding:10px}",
        ".lc-io-save,.lc-io-cancel{margin-right:8px;padding:6px 12px;border-radius:6px;cursor:pointer}",
        ".lc-io-save{background:#1d4ed8;color:#fff;border:none}",
        ".lc-io-cancel{background:#fff;border:1px solid #bbb}",
        "img.lc-media{max-width:min(200px,72vw);max-height:200px;width:auto;height:auto;"
        "object-fit:contain;display:block;margin:8px auto 0;border-radius:8px;"
        "border:1px solid #e0e0e0}",
        "audio.lc-media{max-width:100%;margin-top:8px}",
        "video.lc-media{width:100%;height:auto;object-fit:contain;display:block;"
        "margin:8px auto 0;background:#111;border-radius:6px;aspect-ratio:16/9;"
        "max-height:min(78vh,calc(88vh - 7rem));"
        "max-width:min(96vw,1120px,calc(min(78vh,calc(88vh - 7rem)) * 16 / 9))}",
        ".lc-panel-card:has(video.lc-media){max-width:min(1120px,96vw)}",
        ".lc-panel-body:has(video.lc-media){white-space:normal}",
        ".lc-watch-wrap{width:100%;max-width:min(1120px,96vw);margin:0 auto}",
        ".lc-watch-label{margin:0 0 8px;font-size:13px;color:#444;white-space:pre-wrap;line-height:1.4}",
        ".lc-watch-sec{margin:14px 0 0}",
        ".lc-watch-sec:first-child{margin-top:0}",
        ".lc-watch-h{margin:0 0 8px;font-size:14px;font-weight:700;color:#143}",
        ".lc-watch-path{margin:0 0 6px;font-size:11px;color:#666;word-break:break-all;font-family:ui-monospace,Menlo,monospace}",
        ".lc-shot-watch{margin:14px 0 0;padding-top:14px;border-top:1px solid #e2e8f0}",
        ".lc-shot-watch-title{margin:0 0 6px;font-size:13px;font-weight:600;color:#222;line-height:1.35}",
        ".lc-shot-play-script,.lc-shot-play-memo{margin:10px 0 12px}",
        ".lc-shot-narr-body,.lc-shot-memo-body{margin:0;padding:12px 14px;font-size:14px;line-height:1.55;"
        "white-space:pre-wrap;word-break:break-word;background:#f6f3ec;border:1px solid #e8e2d6;"
        "border-radius:8px;color:#1a1a1a;max-height:min(42vh,360px);overflow:auto}",
        ".lc-shot-yt-desc{margin:0;padding:12px 14px;font-size:14px;line-height:1.55;"
        "white-space:pre-wrap;word-break:break-word;background:#f6f3ec;border:1px solid #e8e2d6;"
        "border-radius:8px;color:#1a1a1a;max-height:none;overflow:visible}",
        ".lc-shot-memo-body{font-size:12px;line-height:1.45;color:#333}",
        ".lc-shot-yt-title{margin:0 0 8px;font-size:16px;font-weight:700;line-height:1.35;color:#111}",
        ".lc-shot-yt-desc{font-size:13px;max-height:min(28vh,220px)}",
        ".lc-shot-piece-links{margin-top:6px}",
        ".lc-openart-inline{margin:12px 0 14px;padding:12px 14px;background:#faf8f4;"
        "border:1px solid #e5dfd3;border-radius:10px}",
        ".lc-openart-outcome{margin:0 0 10px;line-height:1.45}",
        ".lc-openart-split{display:flex;flex-wrap:wrap;gap:12px 16px;align-items:flex-start}",
        ".lc-openart-prompt-preview{flex:1 1 280px;margin:0;padding:10px 12px;font-size:12px;"
        "line-height:1.45;white-space:pre-wrap;word-break:break-word;background:#fff;"
        "border:1px solid #e2e8f0;border-radius:8px;max-height:min(38vh,320px);overflow:auto}",
        ".lc-openart-actions{flex:0 0 auto;display:flex;flex-direction:column;align-items:stretch;"
        "gap:8px;min-width:120px}",
        ".lc-openart-actions strong{font-size:13px}",
        ".lc-openart-run-btn{width:100%}",
        ".lc-ref-grid{display:flex;flex-direction:column;gap:12px;margin-top:8px}",
        ".lc-ref-card{border:1px solid #e2e8f0;border-radius:8px;padding:10px 12px;background:#fafbfc}",
        ".lc-ref-title{margin:0 0 8px;font-size:13px;font-weight:600;line-height:1.35}",
        ".lc-ref-card img.lc-media{max-width:min(320px,100%);max-height:180px;margin-top:4px}",
        ".lc-ref-actions{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:8px}",
        ".lc-ref-actions .tbtn{font-size:var(--lc-btn-fs,11px)!important;padding:4px 8px!important}",
        ".lc-copy-row strong{display:block;margin-bottom:4px;font-size:var(--lc-fs-th);line-height:1.35}",
        ".lc-copy-row code{display:block;margin-top:2px}",
        ".lc-shot-watch video.lc-media{max-height:min(52vh,480px);"
        "max-width:min(96vw,900px,calc(min(52vh,480px) * 16 / 9))}",
        ".tbtn{border:1px solid #bbb;border-radius:5px;min-width:1.4em;background:#fff;"
        "cursor:pointer}",
        ".tbtn.t-topic{color:#1d4ed8;border-color:#93b4f7}",
        ".tbtn.t-manual-ai{color:#9a3412;border-color:#fdba74;font-weight:700}",
        ".tbtn.t-knife{color:#1f4b3a}",
        "#lc-table .tbtn.t-prompt{font-size:calc(var(--lc-btn-fs) - 1px)!important;padding:2px 3px!important}",
        ".tbtn.t-prompt{color:#5b21b6;border-color:#c4b5fd}",
        ".tbtn.t-cmd{color:#1d4ed8}",
        ".tbtn.t-write{color:#6d28d9;border-color:#c4b5fd}",
        ".tbtn.t-redo{color:#7c3aed}",
        ".tbtn.t-view{color:#1f4b3a}",
        ".tbtn.t-scrap{color:#b91c1c;border-color:#e8a8a8}",
        ".tbtn.t-revive{color:#15803d;border-color:#86efac}",
        ".tbtn.t-portrait{color:#92400e;border-color:#e8c9a0}",
        ".tbtn.t-audio{color:#0e7490;border-color:#99d6e8}",
        "th.lc-grid[data-sort=\"step2\"],td.lc-step.narr-wip,"
        "td.lc-step.narr-review{width:3.8em;max-width:4.1em;padding:2px 2px}",
        "th.lc-grid[data-sort=\"step3\"]{width:5.2em;min-width:4.8em;max-width:5.8em}",
        "th.lc-grid[data-sort=\"step4\"],th.lc-grid[data-sort=\"step5\"],"
        "th.lc-grid[data-sort=\"step6\"]{width:3em;min-width:3em;max-width:3.4em}",
        "td.lc-step.produce-col{"
        "width:5.2em!important;min-width:4.8em!important;max-width:5.8em!important;"
        "vertical-align:top;padding:4px 2px;line-height:1.25;text-align:center}",
        "td.lc-step.produce-col .prod-ctl-compact{display:flex;flex-direction:column;"
        "align-items:center;gap:4px;width:100%}",
        "td.lc-step.produce-col .t-prod-workshop-open{font-weight:700;line-height:1.2;"
        "word-break:break-all;white-space:normal}",
        "tr.lc-prod-workshop-row.hidden{display:none}",
        "tr.lc-prod-workshop-row td{background:#eef2f7;border-top:1px solid #cbd5e1;"
        "padding:14px 16px 18px;vertical-align:top}",
        ".lc-prod-workshop{max-width:100%;margin:0;width:100%;box-sizing:border-box}",
        ".lc-prod-workshop-head{display:flex;align-items:center;justify-content:space-between;"
        "gap:12px;margin-bottom:12px;padding-bottom:10px;border-bottom:1px solid #cbd5e1}",
        ".lc-prod-workshop-title{font-size:12px;font-weight:700;letter-spacing:.06em;"
        "color:#64748b;display:block;line-height:1.2;text-transform:uppercase;margin:0 0 4px}",
        ".lc-prod-workshop-titles{flex:1 1 auto;min-width:0}",
        ".lc-prod-workshop-head .t-prod-workshop-close{font-size:13px!important;"
        "font-weight:700;padding:6px 14px!important;min-height:2.1rem;border-color:#94a3b8;"
        "background:#fff;flex:0 0 auto}",
        ".lc-prod-workshop-meta{margin:0 0 16px;padding:14px 16px;background:#fff;"
        "border:1px solid #d8dee8;border-radius:10px;box-shadow:0 1px 2px rgba(15,23,42,.04)}",
        ".lc-ws-video-title{margin:0;font-size:1.15rem;font-weight:700;line-height:1.4;"
        "color:#0f172a;letter-spacing:.01em}",
        ".lc-prod-workshop-head .lc-ws-video-title{margin:0}",
        ".lc-ws-list-title{margin:0 0 8px;font-size:13px;line-height:1.4;color:#64748b}",
        ".lc-ws-list-title .lab{display:inline-block;margin-right:6px;font-size:11px;"
        "font-weight:700;color:#94a3b8;text-transform:none}",
        ".lc-ws-meta-line{display:flex;gap:8px;align-items:baseline;margin:0 0 10px;line-height:1.4}",
        ".lc-ws-slug-line{margin-bottom:12px;padding-bottom:10px;border-bottom:1px dashed #e2e8f0}",
        ".lc-ws-meta-line .lab,.lc-ws-doc-head .lab{flex:0 0 auto;font-size:11px;font-weight:700;"
        "letter-spacing:.04em;color:#64748b;text-transform:uppercase}",
        ".lc-ws-slug{font-family:ui-monospace,Menlo,monospace;font-size:12px;color:#475569;"
        "word-break:break-all;background:#f1f5f9;padding:2px 6px;border-radius:4px}",
        ".lc-ws-meta-block{margin:0 0 14px}",
        ".lc-ws-meta-block:last-child{margin-bottom:0}",
        ".lc-ws-doc-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 10px;"
        "margin:0 0 8px}",
        ".lc-ws-doc-path{font-family:ui-monospace,Menlo,monospace;font-size:11px;"
        "color:#94a3b8;word-break:break-all}",
        ".lc-ws-doc-body{margin:0;max-height:min(200px,28vh);overflow:auto;white-space:pre-wrap;"
        "word-break:break-word;font-size:14px;line-height:1.65;color:#1e293b;"
        "background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:12px 14px}",
        ".lc-ws-doc-rich{white-space:normal}",
        ".lc-ws-table-wrap{overflow-x:auto;margin:4px 0 0}",
        ".lc-ws-k01-table{width:100%;border-collapse:collapse;font-size:13px;line-height:1.5;"
        "table-layout:fixed}",
        ".lc-ws-k01-table th,.lc-ws-k01-table td{border:1px solid #e2e8f0;padding:6px 10px;"
        "vertical-align:top;text-align:left}",
        ".lc-ws-k01-table thead th{background:#eef2f7;font-weight:700;font-size:12px}",
        ".lc-ws-k01-table .lc-ws-k01-field{font-weight:600;width:26%;white-space:nowrap;"
        "background:#f8fafc}",
        ".lc-ws-md-h{font-weight:700;margin:0 0 6px;font-size:14px}",
        ".lc-ws-md-li{margin:0 0 4px;padding-left:4px}",
        ".lc-knife-head,.lc-knife-tail{margin:0 0 10px;white-space:pre-wrap;font-size:13px;"
        "background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px 12px}",
        ".lc-prod-workshop .prod-ctl{align-items:stretch;width:100%}",
        ".lc-prod-workshop .prod-btns.prod-flow{max-width:100%;gap:6px 8px}",
        ".lc-prod-workshop .prod-grp{font-size:12px;font-weight:700;letter-spacing:.03em;"
        "color:#334155;margin-top:10px;padding-top:8px}",
        ".lc-prod-workshop .prod-chain-hint{font-size:12px;line-height:1.45;color:#64748b}",
        ".lc-ws-ep-listen{margin:0 0 12px;padding:10px 12px;background:#f8fafc;"
        "border:1px solid #e2e8f0;border-radius:8px}",
        ".lc-ws-ep-listen.lc-ws-ep-miss{background:#fff;border-style:dashed}",
        ".lc-ws-ep-h{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:baseline;"
        "margin:0 0 8px;font-size:12px;line-height:1.4}",
        ".lc-ws-ep-path{font-size:11px;color:#64748b;word-break:break-all}",
        ".lc-ws-ep-audio,.lc-workshop-page-mount .lc-ws-ep-audio{width:100%}",
        ".lc-ws-panorama{margin:0 0 12px;padding:10px 12px;background:#fff;"
        "border:1px solid #e2e8f0;border-radius:8px}",
        ".lc-ws-panorama-miss{border-style:dashed;background:#f8fafc}",
        ".lc-ws-pano-weight{font-size:11px;font-weight:700;color:#0f766e}",
        ".lc-ws-pano-svg{display:block;width:100%;max-height:min(70vh,640px);object-fit:contain;"
        "background:#f1f5f9;border-radius:6px;margin:6px 0}",
        ".lc-pano-zoom-wrap{margin:8px 0}",
        ".lc-pano-zoom-hint{font-size:12px;margin:0 0 6px}",
        ".lc-pano-zoom-img{cursor:zoom-in;display:block;width:100%;max-height:min(70vh,640px);"
        "object-fit:contain;background:#f1f5f9;border-radius:6px}",
        ".lc-pano-lightbox{position:fixed;inset:0;z-index:100050;display:flex;align-items:center;"
        "justify-content:center;padding:20px;background:rgba(15,23,42,.93)}",
        ".lc-pano-lightbox.hidden{display:none!important}",
        ".lc-pano-lightbox-img{max-width:96vw;max-height:92vh;object-fit:contain}",
        ".lc-pano-lightbox-close{position:absolute;top:12px;right:16px;font-size:28px;line-height:1;"
        "border:0;background:transparent;color:#fff;cursor:pointer}",
        ".lc-ws-pano-fancy{margin-top:10px;padding-top:8px;border-top:1px dashed #e2e8f0}",
        ".lc-ws-pano-fancy-img{display:block;width:100%;max-height:280px;object-fit:contain;"
        "background:#0f172a;border-radius:6px}",
        ".lc-prod-workshop .prod-shot-name{font-size:13px;font-weight:600}",
        ".lc-prod-workshop .prod-shot-st{font-size:11px}",
        ".lc-prod-workshop .tbtn{font-size:13px!important;padding:6px 8px!important;"
        "line-height:1.3!important}",
        ".lc-workshop-page.hidden,[hidden].lc-workshop-page{display:none!important}",
        "html:has(body.lc-workshop-page-mode),body.lc-workshop-page-mode{"
        "height:100%;overflow:hidden}",
        ".lc-workshop-page{display:none;width:100%;max-width:none;margin:0;padding:0;"
        "box-sizing:border-box;height:100vh;height:100dvh;"
        "flex-direction:column;min-height:0}",
        "body.lc-workshop-page-mode{margin:0!important;max-width:none!important;width:100%!important;"
        "padding:0!important;background:#e8edf2}",
        "body.lc-workshop-page-mode .lc-workshop-page{display:flex}",
        "body.lc-workshop-page-mode .toolbar,"
        "body.lc-workshop-page-mode #lc-flash-cmds,"
        "body.lc-workshop-page-mode #lc-app-guide,"
        "body.lc-workshop-page-mode .wl-reports-nav,"
        "body.lc-workshop-page-mode #lc-table-scroll,"
        "body.lc-workshop-page-mode .meta,"
        "body.lc-workshop-page-mode .wl-page-head{display:none!important}",
        ".lc-workshop-page-bar{display:flex;align-items:center;gap:10px;flex-wrap:wrap;"
        "flex:0 0 auto;z-index:6;background:#0f172a;color:#e2e8f0;padding:10px 14px;"
        "margin:0;border-bottom:1px solid #1e293b}",
        ".lc-workshop-page-bar .tbtn{background:#fff;border-color:#94a3b8}",
        ".lc-workshop-page-slug{font-family:ui-monospace,Menlo,monospace;font-size:12px;"
        "color:#cbd5e1;word-break:break-all;background:#1e293b;padding:4px 8px;border-radius:6px;"
        "border:1px solid #334155;flex:1 1 12rem;min-width:0}",
        ".lc-workshop-page-mount{flex:1 1 auto;min-height:0;overflow:auto;width:100%;"
        "padding:12px 14px 24px;box-sizing:border-box;-webkit-overflow-scrolling:touch}",
        ".lc-workshop-page-mount .lc-prod-workshop{width:100%;max-width:none;margin:0;min-width:0}",
        ".lc-workshop-page-mount .lc-prod-workshop-head{"
        "display:block;border:0;margin:0 0 10px;padding:0}",
        ".lc-workshop-page-mount .lc-prod-workshop-title,"
        ".lc-workshop-page-mount .lc-prod-workshop-head .t-prod-workshop-back{display:none}",
        ".lc-workshop-page-mount .lc-ws-video-title{font-size:1.2rem;margin:0;line-height:1.35;"
        "color:#0f172a}",
        ".lc-workshop-page-mount .lc-prod-workshop-meta{"
        "display:grid;grid-template-columns:1fr;gap:10px;width:100%;box-sizing:border-box;"
        "margin:0 0 14px;padding:12px;background:#fff;border:1px solid #d8dee8;border-radius:10px}",
        "@media (min-width:960px){"
        ".lc-workshop-page-mount .lc-prod-workshop-meta{grid-template-columns:1fr 1fr}"
        ".lc-workshop-page-mount .lc-ws-slug-line,"
        ".lc-workshop-page-mount .lc-ws-list-title{grid-column:1/-1}"
        "}",
        ".lc-workshop-page-mount .lc-ws-meta-block{margin:0}",
        ".lc-workshop-page-mount .lc-ws-doc-body{max-height:min(14rem,42vh)}",
        ".lc-workshop-page-mount .lc-ws-doc-rich .lc-ws-k01-table{font-size:12px}",
        ".lc-workshop-page-mount .prod-ctl{width:100%;min-width:0}",
        ".lc-workshop-page-mount .prod-btns.prod-flow{"
        "display:flex!important;flex-direction:row;flex-wrap:wrap;align-items:stretch;"
        "gap:10px;width:100%;max-width:none;grid-template-columns:unset!important}",
        ".lc-workshop-page-mount .prod-btns.prod-flow>.prod-grp,"
        ".lc-workshop-page-mount .prod-btns.prod-flow>.prod-chain-hint,"
        ".lc-workshop-page-mount .prod-btns.prod-flow>.prod-shot-empty{"
        "flex:0 0 100%;width:100%;box-sizing:border-box}",
        ".lc-workshop-page-mount .prod-btns.prod-flow>.tbtn{"
        "width:auto!important;flex:0 0 auto;padding:5px 10px!important;white-space:nowrap}",
        ".lc-workshop-page-mount .prod-shot-card{"
        "flex:0 0 100%;width:100%;box-sizing:border-box;background:#fff;"
        "border:1px solid #d8dee8;border-radius:10px;padding:10px 12px;margin:0}",
        ".lc-workshop-page-mount .prod-shot-yt{margin:0 0 10px;display:flex;"
        "flex-direction:column;gap:8px}",
        ".lc-workshop-page-mount .prod-shot-yt-block{padding:8px 10px;"
        "background:#f1f5f9;border:1px solid #e2e8f0;border-radius:8px}",
        ".lc-workshop-page-mount .prod-shot-yt-h{font-size:12px;font-weight:700;"
        "color:#475569;margin:0 0 6px;display:flex;align-items:center;gap:6px;"
        "flex-wrap:wrap}",
        ".lc-workshop-page-mount .prod-shot-yt-h .lc-io-link{font-weight:500;"
        "word-break:break-all}",
        ".lc-workshop-page-mount .prod-shot-yt-title{font-size:14px;font-weight:700;"
        "color:#0f172a;margin:0;line-height:1.4}",
        ".lc-workshop-page-mount .prod-shot-yt-desc{margin:0;max-height:none;overflow:visible;"
        "white-space:pre-wrap;word-break:break-word;font-size:12px;line-height:1.5;"
        "color:#334155;background:#fff;border:1px solid #e2e8f0;border-radius:6px;padding:8px}",
        ".lc-workshop-page-mount .prod-shot-body{display:grid;grid-template-columns:1fr;"
        "gap:10px}",
        "@media (min-width:900px){"
        ".lc-workshop-page-mount .prod-shot-body{grid-template-columns:1.2fr 1fr 1fr;gap:12px}"
        "}",
        ".lc-workshop-page-mount .prod-shot-col{min-width:0;display:flex;flex-direction:column;"
        "gap:6px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:8px}",
        ".lc-workshop-page-mount .prod-shot-col-h{font-size:12px;font-weight:700;color:#475569}",
        ".lc-workshop-page-mount .prod-shot-narr,.lc-workshop-page-mount .prod-shot-oa,"
        ".lc-workshop-page-mount .prod-shot-compose,"
        ".lc-workshop-page-mount .lc-openart-prompt-preview{"
        "margin:0;max-height:11rem;overflow:auto;white-space:pre-wrap;word-break:break-word;"
        "font-size:13px;line-height:1.55;background:#fff;border:1px solid #e2e8f0;"
        "border-radius:6px;padding:8px;flex:1 1 220px;min-width:0}",
        ".lc-workshop-page-mount .prod-shot-vin-links{font-size:12px;line-height:1.5;"
        "display:flex;flex-wrap:wrap;align-items:center;gap:4px 2px;margin:0 0 6px}",
        ".lc-workshop-page-mount .prod-shot-vin-lab{font-weight:700;color:#475569;margin-right:4px}",
        ".lc-workshop-page-mount .prod-shot-vin-links .prod-shot-src-miss{color:#94a3b8;"
        "text-decoration:line-through}",
        ".lc-workshop-page-mount .prod-shot-art .lc-openart-inline{"
        "margin:0;padding:0;background:transparent;border:0}",
        ".lc-workshop-page-mount .prod-shot-art .lc-openart-outcome{font-size:12px;margin:0 0 6px}",
        ".lc-workshop-page-mount .prod-shot-art .lc-openart-split{"
        "display:flex;flex-wrap:wrap;gap:8px;align-items:stretch}",
        ".lc-workshop-page-mount .prod-shot-art .lc-openart-actions{"
        "flex:0 1 200px;display:flex;flex-direction:column;gap:6px;min-width:140px}",
        ".lc-workshop-page-mount .prod-shot-pics{display:flex;flex-wrap:wrap;gap:8px}",
        ".lc-workshop-page-mount .prod-shot-pic{margin:0;flex:1 1 140px;min-width:120px;"
        "max-width:100%;background:#fff;border:1px solid #e2e8f0;border-radius:8px;"
        "padding:6px;box-sizing:border-box}",
        ".lc-workshop-page-mount .prod-shot-pic figcaption{display:flex;flex-wrap:wrap;"
        "align-items:center;gap:4px 8px;margin-top:4px;font-size:11px;color:#64748b}",
        ".lc-workshop-page-mount .prod-shot-pic-kind{opacity:.75}",
        ".lc-workshop-page-mount .prod-shot-frame{display:block;width:100%;max-height:160px;"
        "object-fit:contain;background:#0f172a;border-radius:6px}",
        ".lc-workshop-page-mount .prod-shot-frame-miss,.lc-workshop-page-mount .prod-shot-media-miss{"
        "font-size:12px;color:#94a3b8;padding:18px 8px;text-align:center;"
        "background:#fff;border:1px dashed #cbd5e1;border-radius:6px}",
        ".lc-workshop-page-mount .prod-shot-audio{width:100%}",
        ".lc-workshop-page-mount .prod-shot-video{width:100%;max-height:240px;background:#0f172a;"
        "border-radius:6px}",
        ".lc-workshop-page-mount .prod-shot-btns{display:flex;flex-wrap:wrap;gap:4px}",
        ".lc-workshop-page-mount .prod-shot-btns .tbtn{width:auto!important}",
        "tr.lc-prod-workshop-row{display:none!important}",
        "td.lc-step.publish-col,td.lc-step.thumb-col{"
        "width:3.8em!important;min-width:3.8em!important;max-width:4.2em!important;"
        "vertical-align:top;padding:3px 2px}",
        "td.lc-step.publish-col .prod-btns,td.lc-step.thumb-col .prod-btns{"
        "flex-direction:column;align-items:stretch;width:100%}",
        "td.lc-step.publish-col .tbtn,td.lc-step.thumb-col .tbtn{"
        "font-size:var(--lc-btn-fs)!important;padding:4px 2px!important}",
        "td.lc-step.prod-wip,td.lc-step.prod-review:not(.produce-col){"
        "vertical-align:top;padding:5px 3px;line-height:1.3}",
        "td.lc-step.topic-review,td.lc-step.narr-review,td.lc-step.prod-review{opacity:1}",
        "td.lc-step.death.off .death-from{display:block;font-size:var(--lc-fs-compact);line-height:1.25;"
        "color:#9a3412;font-weight:600;margin-top:2px;white-space:normal}",
        "th.lc-grid[data-sort=\"step10\"],td.lc-step.death.off{min-width:5.5em;max-width:7em}",
        ".tbtn:hover:not(:disabled){filter:brightness(0.95)}",
        ".tbtn:disabled,.tbtn[disabled]{opacity:.42;cursor:not-allowed;filter:none}",
        ".lc-panel{position:fixed;inset:0;z-index:999;display:flex;align-items:center;justify-content:center}",
        ".lc-panel.hidden{display:none}",
        ".lc-panel-backdrop{position:absolute;inset:0;background:rgba(0,0,0,.35)}",
        ".lc-panel-card{position:relative;max-width:min(720px,94vw);max-height:88vh;overflow:auto;"
        "background:#fff;border-radius:12px;padding:16px 20px;box-shadow:0 8px 32px rgba(0,0,0,.2)}",
        ".lc-panel-x{position:absolute;top:6px;right:10px;border:0;background:transparent;font-size:22px;cursor:pointer}",
        ".lc-panel-body{white-space:pre-wrap;font-size:var(--lc-fs-page);line-height:1.55;margin:10px 0}",
        ".lc-panel-cmds{display:flex;flex-direction:column;gap:10px}",
        ".lc-panel-cmds.hidden{display:none}",
        ".lc-copy-row{display:grid;grid-template-columns:auto 1fr auto;gap:6px;align-items:start;font-size:var(--lc-fs-cell)}",
        ".lc-copy-row code{display:block;word-break:break-all;font-size:var(--lc-fs-compact);background:#f4f4f4;padding:6px 8px;border-radius:4px}",
        ".lc-panel-hint{color:#555;font-size:var(--lc-fs-hint);line-height:1.45;margin:8px 0 0}",
        ".lc-prompt-editor{position:fixed;inset:0;z-index:1002;display:flex;align-items:center;justify-content:center}",
        ".lc-prompt-editor.hidden{display:none}",
        ".lc-prompt-card{position:relative;max-width:min(840px,96vw);max-height:92vh;overflow:auto;"
        "background:#fff;border-radius:12px;padding:16px 18px;box-shadow:0 10px 40px rgba(0,0,0,.22)}",
        ".lc-prompt-meta{font-size:var(--lc-fs-hint);color:#444;margin:4px 0 10px;word-break:break-all}",
        ".lc-prompt-label{font-size:var(--lc-fs-hint);color:#555;display:block;margin:0 0 4px}",
        ".lc-prompt-select{width:100%;font-size:var(--lc-fs-cell);padding:7px 9px;margin-bottom:8px;border-radius:6px;border:1px solid #ccc}",
        ".lc-prompt-text{width:100%;box-sizing:border-box;font-family:ui-monospace,Menlo,monospace;font-size:13px;"
        "line-height:1.5;padding:10px;border:1px solid #ccc;border-radius:8px;resize:vertical;min-height:200px}",
        ".lc-prompt-preview{font-size:var(--lc-fs-compact);line-height:1.45;background:#111;color:#e8e8e8;padding:10px;"
        "border-radius:8px;max-height:min(40vh,320px);overflow:auto;white-space:pre-wrap;word-break:break-word}",
        ".lc-prompt-preview.hidden{display:none}",
        ".lc-prompt-actions{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 6px}",
        ".lc-prompt-btn{padding:8px 12px;border-radius:8px;border:1px solid #ccc;background:#f8f8f8;font-size:var(--lc-fs-cell);cursor:pointer}",
        ".lc-prompt-btn.lc-prompt-save{border-color:#1d4ed8;background:#eef4ff;color:#1e40af;font-weight:700}",
        ".lc-prompt-btn:disabled{opacity:.45;cursor:not-allowed}",
        "th.lc-grid .lc-prompt-head{display:block;margin:2px auto 3px;padding:3px 6px;font-size:var(--lc-fs-compact);line-height:1.15;"
        "border:1px solid #a7c4b8;border-radius:5px;background:#fff;cursor:pointer}",
        "th.lc-grid .lc-prompt-head:hover{background:#eef5f1}",
        ".lc-confirm{position:fixed;inset:0;z-index:1001;display:flex;align-items:center;justify-content:center}",
        ".lc-confirm.hidden{display:none}",
        ".lc-confirm-card{position:relative;max-width:min(860px,96vw);max-height:min(92vh,960px);"
        "overflow:auto;background:#fff;"
        "border-radius:12px;padding:18px 20px;box-shadow:0 10px 40px rgba(0,0,0,.25)}",
        ".lc-confirm-body{white-space:pre-wrap;word-break:break-word;overflow-wrap:anywhere;"
        "font-size:var(--lc-fs-page);line-height:1.45;margin:12px 0;max-height:min(70vh,720px);"
        "overflow:auto;"
        "font-family:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace}",
        ".lc-confirm-actions{display:flex;gap:10px;justify-content:flex-end;margin-top:8px}",
        ".lc-confirm-cancel,.lc-confirm-ok{padding:8px 14px;border-radius:8px;font-size:var(--lc-fs-page);cursor:pointer}",
        ".lc-confirm-cancel{border:1px solid #ccc;background:#f8f8f8}",
        ".lc-confirm-ok{border:1px solid #b91c1c;background:#fef2f2;color:#b91c1c;font-weight:700}",
        ".lc-confirm-ok:disabled,.lc-confirm-cancel:disabled{opacity:.42;cursor:not-allowed;pointer-events:none}",
        ".lc-exec-btn:disabled{opacity:.42;cursor:not-allowed;pointer-events:none}",
        ".lc-confirm-busy{font-size:var(--lc-fs-hint);color:#666;margin:6px 0 0}",
        ".lc-confirm-busy.hidden{display:none}",
        ".lc-exec-row{display:flex;flex-wrap:wrap;align-items:center;gap:8px;font-size:var(--lc-fs-cell)}",
        ".lc-exec-btn{padding:8px 12px;border-radius:8px;border:1px solid #c4b5fd;"
        "background:#faf5ff;color:#6d28d9;font-weight:600;cursor:pointer;font-size:var(--lc-fs-cell)}",
        ".lc-exec-btn:hover{filter:brightness(0.97)}",
        ".lc-exec-cli{display:block;font-size:var(--lc-fs-compact);background:#f4f4f4;padding:8px;border-radius:6px;"
        "white-space:pre-wrap;word-break:break-all;margin-bottom:8px}",
        ".lc-exec-hint{font-size:var(--lc-fs-hint);color:#555;line-height:1.45;margin:0 0 8px}",
        ".lc-job-cancel-row{margin:0 0 8px}",
        ".lc-job-cancel-btn{padding:.35rem .85rem;border-radius:8px;border:1px solid #f59e0b;"
        "background:#fff7ed;color:#9a3412;font-weight:600;cursor:pointer;font-size:var(--lc-fs-cell)}",
        ".lc-job-cancel-btn:disabled{opacity:.55;cursor:not-allowed}",
        ".lc-exec-live{max-height:min(52vh,420px);overflow:auto;background:#111;color:#e8e8e8;"
        "font-size:var(--lc-fs-compact);line-height:1.45;padding:10px;border-radius:8px;white-space:pre-wrap;"
        "font-family:ui-monospace,Menlo,monospace;margin:0}",
        "th.lc-grid .n{display:block;font-weight:700;font-size:13px}",
        "th.lc-grid .h{display:block;font-weight:500;font-size:var(--lc-fs-compact);color:#555}",
        "td.lc-step{opacity:.45;font-size:var(--lc-fs-th);text-align:center;width:3em;max-width:3.4em;padding:3px 2px;"
        "line-height:1.25}",
        "td.lc-step.pass{opacity:.92}",
        "td.lc-step.lc-lit{opacity:1;font-size:var(--lc-fs-page);font-weight:700;background:#fff8e6;"
        "box-shadow:inset 0 0 0 1px #d9a006;border-color:#d9a006!important;z-index:1;position:relative}",
        ".pass{color:#0a7a3e;font-weight:700}",
        ".todo{color:#6b5a45;font-weight:600}",
        ".lock{color:#999}",
        ".block{color:#c00;font-weight:700}",
        ".skip{color:#888}",
        "tr.recent td{background:#fafcf9}",
        "tr.wip td{background:#fff9f0}",
        "tr.offline td{background:#fff5f5}",
        "tr.discarded td{background:#fff0f0}",
        ".ops.live{color:#0a7a3e;font-weight:700}",
        ".ops.priv{color:#b45309;font-weight:600}",
        ".death.off{color:#b91c1c;font-weight:700}",
        "td.lc-step.lc-lit.todo{color:#b45309}",
        "td.lc-step.lc-lit.death.off{color:#b91c1c}",
        "td.lc-step.lc-lit.ops.live{color:#0a7a3e}",
        "td.lc-step .ops-ch{display:block;font-size:var(--lc-fs-id);line-height:1.25;font-weight:700;"
        "word-break:keep-all;overflow:hidden;text-overflow:ellipsis;max-width:3.4em;margin:0 auto}",
        "th.lc-grid[data-sort=\"step6\"],td.lc-step.ops.live,td.lc-step.ops.priv,td.lc-step.ops.pass,"
        "td.lc-step.ops{min-width:3em!important;max-width:3.4em!important;width:3.2em!important}",
        "tr.lc-group td{background:#dde8e2;font-weight:600;font-size:var(--lc-fs-th);padding:6px 10px}",
        "tr:hover td{background:#fafafa}",
        ".toolbar{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:0 0 10px;font-size:var(--lc-fs-meta)}",
        ".toolbar>span{color:#555}",
        ".toolbar button{font:inherit;font-size:var(--lc-fs-meta);padding:5px 11px;border:1px solid #ccc;border-radius:6px;background:#fff;cursor:pointer}",
        ".toolbar button.on{border-color:#1f4b3a;background:#eef5f1;font-weight:600}",
        ".toolbar button.lc-open-product{border-color:#0e7490;background:#ecfeff;font-weight:700;color:#0c4a6e}",
        ".toolbar button.lc-open-product-ai{border-color:#b45309;background:#fff7ed;font-weight:700;color:#9a3412}",
        ".toolbar .lc-write-ai-wrap{display:inline-flex;flex-wrap:wrap;align-items:center;gap:4px;"
        "margin:0 2px;padding:2px 4px;border:1px dashed #c4b5fd;border-radius:8px;background:#faf5ff}",
        ".toolbar .lc-write-ai-wrap>span{font-size:12px;color:#475569;font-weight:700}",
        ".toolbar .lc-write-ai-wrap button{font-size:12px;padding:3px 8px}",
        ".toolbar .lc-write-ai-wrap button.on{border-color:#7c3aed;background:#f3e8ff;color:#5b21b6}",
        ".toolbar .lc-write-ai-wrap button:disabled{opacity:.45;cursor:not-allowed}",
        ".toolbar .lc-sync-pair{display:inline-flex;flex-wrap:nowrap;align-items:center;gap:8px;"
        "white-space:nowrap;flex:0 0 auto}",
        ".toolbar button.lc-sync-yt-goods{border-color:#047857;background:#ecfdf5;font-weight:700;color:#065f46}",
        ".toolbar label.lc-sync-yt-limit{font-size:.82rem;margin:0 .35rem 0 .15rem;color:#374151}",
        ".toolbar input.lc-sync-yt-max{width:3.5rem;padding:.22rem .35rem;border:1px solid #a7f3d0;border-radius:6px}",
        ".toolbar input.lc-sync-yt-day{padding:.22rem .35rem;border:1px solid #a7f3d0;border-radius:6px}",
        ".toolbar button.lc-sync-goods-db{border-color:#1d4ed8;background:#eff6ff;font-weight:700;color:#1e3a8a}",
        ".toolbar.lc-toolbar-bottom{margin:18px 0 8px;padding-top:10px;"
        "border-top:1px solid #e5e7eb}",
        ".toolbar button.lc-g01-push-top,.toolbar button.lc-g01-pull-top"
        "{border-color:#1d4ed8;background:#eff6ff;font-weight:700;color:#1e3a8a}",
        ".toolbar button.lc-g02-push-top,.toolbar button.lc-g02-status-top"
        "{border-color:#6d28d9;background:#f5f3ff;font-weight:700;color:#4c1d95}",
        ".toolbar a.lc-menu-link{font:inherit;font-size:13px;padding:4px 10px;border:1px solid #1f4b3a;"
        "border-radius:6px;background:#eef5f1;color:#1f4b3a;font-weight:600;text-decoration:none}",
        ".toolbar a.lc-menu-link:hover{background:#dfece6}",
        ".toolbar-pager{margin-bottom:4px;align-items:center;gap:8px}"
        ".lc-pager-btn{font:inherit;font-size:13px;padding:5px 12px;border:1px solid #ccc;"
        "border-radius:6px;background:#fff;cursor:pointer}"
        ".lc-pager-btn:disabled{opacity:0.45;cursor:not-allowed}"
        ".lc-pager-meta{font-size:13px;color:#444;min-width:12rem}",
        "th.sortable{cursor:pointer;text-decoration:underline dotted;user-select:none}",
        "th.sortable.sort-asc::after{content:' ↑';font-size:11px;color:#1f4b3a}",
        "th.sortable.sort-desc::after{content:' ↓';font-size:11px;color:#1f4b3a}",
        ".toolbar .hint{font-size:12px;color:#888;margin-left:4px}",
        "td.day{white-space:nowrap;font-variant-numeric:tabular-nums}",
        ".lc-table-scroll{overflow-x:auto;-webkit-overflow-scrolling:touch;width:100%;"
        "margin:0 0 10px;border:1px solid #ddd;border-radius:8px;background:#fff}",
        ".lc-table-scroll table{border:0}",
        "@media (min-width:721px){"
        "html{font-size:16px}"
        ":root{--lc-fs-page:15px;--lc-fs-meta:13px;--lc-fs-th:13px;--lc-fs-cell:14px;"
        "--lc-fs-title:12px;--lc-fs-id:11px;--lc-fs-compact:12px;--lc-fs-hint:13px;"
        "--lc-btn-fs:12px;--lc-btn-py:5px;--lc-btn-px:6px;--lc-btn-grp-fs:12px}"
        "body{margin:18px 28px 40px;font-size:var(--lc-fs-page);line-height:1.58;max-width:none}"
        "h1{font-size:1.4rem;margin:0 0 12px;letter-spacing:.02em}"
        ".meta{font-size:var(--lc-fs-meta);margin-bottom:14px}"
        ".toolbar{gap:10px;margin-bottom:12px;font-size:var(--lc-fs-meta)}"
        ".toolbar button,.toolbar a.lc-menu-link{padding:6px 12px;font-size:var(--lc-fs-meta);border-radius:7px}"
        ".toolbar-pager{margin-bottom:8px}"
        ".lc-pager-btn{font-size:var(--lc-fs-meta);padding:6px 12px}"
        ".lc-pager-meta{font-size:var(--lc-fs-meta)}"
        ".lc-table-scroll{margin-bottom:16px;border-radius:10px;"
        "box-shadow:0 1px 4px rgba(0,0,0,.07);max-height:calc(100vh - 10.5rem);overflow:auto}"
        "#lc-table thead th{position:sticky;top:0;z-index:5;background:#eef5f1;"
        "box-shadow:0 1px 0 #d8ddd8}"
        "th,td{padding:7px 8px;font-size:var(--lc-fs-cell);line-height:1.42}"
        "th{font-size:var(--lc-fs-th);padding:8px 8px}"
        "th.col-day,td.day{font-size:var(--lc-fs-compact);padding:4px 4px;width:4.4em;max-width:4.8em}"
        "th.title-head,td.title.col-narrow{font-size:var(--lc-fs-title);line-height:1.35;"
        "white-space:normal;width:7rem;min-width:6.2rem;max-width:8rem}"
        ".lc-product-id{font-size:var(--lc-fs-id)}"
        ".lc-product-title{font-size:var(--lc-fs-title)}"
        "th.import-head,td.import-lane{width:2.8em;max-width:3.1em;font-size:var(--lc-fs-compact)}"
        "th.lc-grid[data-sort=\"step1\"],td.lc-step.topic-wip,td.lc-step.topic-review,"
        "th.lc-grid[data-sort=\"step2\"],td.lc-step.narr-wip,td.lc-step.narr-review{"
        "width:4em;max-width:4.3em}"
        "th.lc-grid[data-sort=\"step3\"],td.lc-step.produce-col{"
        "width:5.5em!important;min-width:5em!important;max-width:6em!important}"
        "th.lc-grid{padding:6px 4px;font-size:var(--lc-fs-th)}"
        "th.lc-grid .n{font-size:14px}"
        "th.lc-grid .h{font-size:var(--lc-fs-compact);line-height:1.25}"
        "#lc-table .tbtn{border-radius:6px}"
        "td.lc-step{font-size:var(--lc-fs-page);padding:5px 4px}"
        "td.lc-step.lc-lit{font-size:var(--lc-fs-page)}"
        "td.lc-step .ops-ch{font-size:var(--lc-fs-id);max-width:6em}"
        "tr.lc-group td{font-size:var(--lc-fs-th);padding:8px 12px}"
        ".topic-rank,.topic-rec{font-size:var(--lc-fs-compact)}"
        ".lc-panel-body{font-size:var(--lc-fs-page);line-height:1.55}",
        ".lc-panel-card{max-width:min(760px,92vw);padding:18px 22px}",
        "}",
        "@media (max-width:720px){"
        ":root{--lc-fs-page:15px;--lc-fs-meta:14px;--lc-fs-th:13px;--lc-fs-cell:14px;"
        "--lc-fs-title:12px;--lc-fs-id:11px;--lc-fs-compact:12px;--lc-fs-hint:13px;"
        "--lc-btn-fs:12px;--lc-btn-lh:1.3;--lc-btn-py:5px;--lc-btn-px:5px;"
        "--lc-btn-grp-fs:11px}"
        "html{font-size:16px;-webkit-text-size-adjust:100%;text-size-adjust:100%}"
        "body{margin:8px 8px calc(16px + env(safe-area-inset-bottom,0px));"
        "font-size:var(--lc-fs-page);line-height:1.45;"
        "padding-left:max(8px,env(safe-area-inset-left));"
        "padding-right:max(8px,env(safe-area-inset-right))}"
        "h1{font-size:1.2rem;margin-bottom:8px}"
        ".toolbar{gap:8px;margin-bottom:10px;font-size:var(--lc-fs-meta)}"
        ".toolbar button,#lc-open-product-btn{min-height:2.4rem;padding:0.45rem 0.7rem;"
        "font-size:var(--lc-fs-meta);-webkit-tap-highlight-color:transparent}"
        ".toolbar-pager{margin-bottom:8px;flex-wrap:wrap}"
        ".lc-pager-btn{min-height:2.4rem;padding:0.4rem 0.7rem}"
        ".toolbar .hint{display:none}"
        ".lc-table-scroll{border-radius:6px}"
        "#lc-table{width:max-content;min-width:100%;max-width:none;table-layout:auto}"
        "#lc-table thead,#lc-table tbody{display:block}"
        "#lc-table thead tr,#lc-table tbody tr.lc-row{display:flex;flex-wrap:nowrap;"
        "align-items:stretch;width:max-content;min-width:100%}"
        "tr.lc-group{display:flex;width:100%}"
        "tr.lc-group td{flex:1 1 100%;width:100%;display:block}"
        "th,td{padding:0.35rem 0.28rem;font-size:var(--lc-fs-cell);line-height:1.3;vertical-align:middle;"
        "box-sizing:border-box}"
        "th.title-head,td.title.col-narrow{order:1;flex:0 0 13vw;width:13vw;"
        "min-width:13vw;max-width:13vw;font-size:var(--lc-fs-title);line-height:1.3;"
        "white-space:normal;overflow:hidden;display:-webkit-box;-webkit-line-clamp:5;"
        "-webkit-box-orient:vertical;position:sticky;left:0;z-index:3;"
        "box-shadow:2px 0 5px rgba(0,0,0,.08)}"
        "th.col-day,td.day{order:2;flex:0 0 10vw;width:10vw;min-width:10vw;"
        "max-width:10vw;font-size:var(--lc-fs-compact);padding:0.28rem 0.16rem;"
        "white-space:normal;line-height:1.2;word-break:break-all;position:relative;"
        "left:auto;z-index:1;box-shadow:none}"
        "th.import-head,td.import-lane{order:3;flex:0 0 7.5vw;width:7.5vw;min-width:7.5vw;max-width:7.5vw;"
        "font-size:var(--lc-fs-compact);padding:0.24rem 0.12rem;white-space:normal;line-height:1.2;word-break:break-all}"
        "th.lc-grid,td.lc-step{order:10;width:3.7rem!important;min-width:3.7rem!important;"
        "max-width:3.9rem!important;padding:0.28rem 0.18rem!important;font-size:var(--lc-fs-page);"
        "flex:0 0 auto}"
        "th.lc-grid[data-sort=\"step1\"],td.lc-step.topic-wip,td.lc-step.topic-review{"
        "width:4.1rem!important;min-width:4.1rem!important;max-width:4.3rem!important}"
        "th.lc-grid[data-sort=\"step2\"],td.lc-step.narr-wip,td.lc-step.narr-review{"
        "width:4.1rem!important;min-width:4.1rem!important;max-width:4.3rem!important}"
        "th.lc-grid[data-sort=\"step3\"],td.lc-step.produce-col{"
        "vertical-align:top;width:4.6rem!important;min-width:4.6rem!important;"
        "max-width:5rem!important;flex:0 0 4.6rem!important}"
        "td.lc-step.produce-col .t-prod-workshop-open{font-size:var(--lc-fs-compact)!important;"
        "padding:4px 2px!important}"
        "tr.lc-prod-workshop-row{display:flex;width:100%;flex-wrap:wrap;order:99}",
        "tr.lc-prod-workshop-row td{flex:1 1 100%;width:100%!important;max-width:100%!important;"
        "min-width:100%!important;order:99;padding:10px 8px 12px}",
        ".lc-prod-workshop{max-width:100%}",
        ".lc-prod-workshop-title{font-size:1.1rem}",
        ".lc-ws-video-title{font-size:1.05rem}",
        ".lc-ws-doc-body{font-size:15px;line-height:1.7;max-height:min(220px,30vh);"
        "padding:12px}",
        "body.lc-workshop-page-mode{margin:0!important;padding:0!important}",
        ".lc-workshop-page-mount{padding:10px}",
        ".lc-workshop-page-mount .prod-shot-body{grid-template-columns:1fr}",
        ".lc-workshop-page-mount .prod-btns.prod-flow>.tbtn{min-height:2.1rem;font-size:13px!important}"
        "td.lc-step.publish-col,td.lc-step.thumb-col{"
        "vertical-align:middle;width:4.9rem!important;min-width:4.9rem!important;"
        "max-width:5.1rem!important}"
        "th.lc-grid[data-sort=\"step6\"],td.lc-step.ops.live,td.lc-step.ops.priv,td.lc-step.ops.pass"
        "{width:3.4rem!important;min-width:3.4rem!important;max-width:3.6rem!important}"
        "td.lc-step .ops-ch{font-size:var(--lc-fs-id);line-height:1.25;max-width:4.6rem}"
        "th.lc-grid .n{font-size:0.95rem;font-weight:800}"
        "th.lc-grid .h{font-size:0.75rem;line-height:1.2}"
        "thead th{position:sticky;top:0;z-index:4;background:#eef5f1}"
        "thead th.title-head{z-index:9;left:0}"
        "thead th.col-day{z-index:5;left:auto}"
        "td.title.col-narrow,th.title-head{background:#fff}"
        "td.day,th.col-day{background:#fff}"
        "tr.recent td.title.col-narrow{background:#fafcf9}"
        "tr.wip td.title.col-narrow{background:#fff9f0}"
        "tr.offline td.title.col-narrow{background:#fff5f5}"
        "tr.discarded td.title.col-narrow{background:#fff0f0}"
        "tr.lc-group td{background:#dde8e2}"
        "tr:hover td.title.col-narrow{background:#fafafa}"
        ".topic-dot,.narr-dot,.prod-dot{font-size:1rem}"
        ".topic-btns,.narr-btns,.prod-btns,.death-btns{gap:0.25rem;max-width:100%}"
        ".prod-btns.prod-stack{flex-direction:row;flex-wrap:wrap;align-items:center;"
        "justify-content:center;width:auto;gap:0.25rem}"
        ".prod-btns.prod-stack .tbtn{width:auto;min-width:2.2em;flex:0 1 auto}"
        "#lc-table .tbtn{min-height:2rem;min-width:2.1em;touch-action:manipulation;font-weight:700}"
        "#lc-table .tbtn.t-prompt{font-weight:600}"
        "td.lc-step.lc-lit{font-size:1.05rem}"
        ".lc-panel{align-items:flex-end;padding-bottom:env(safe-area-inset-bottom,0)}"
        ".lc-panel-card{width:100%;max-width:100%;max-height:min(92vh,720px);"
        "border-radius:14px 14px 0 0;padding:14px 16px calc(14px + env(safe-area-inset-bottom,0))}"
        ".lc-panel-body{font-size:var(--lc-fs-page)}"
        ".lc-panel-x{top:8px;right:12px;padding:8px;min-width:44px;min-height:44px;font-size:26px}"
        ".lc-confirm-card{max-width:min(94vw,720px);padding:16px}"
        ".lc-confirm-body{font-size:var(--lc-fs-page)}"
        ".lc-confirm-actions{flex-direction:column-reverse;align-items:stretch}"
        ".lc-confirm-cancel,.lc-confirm-ok{min-height:2.4rem;width:100%;font-size:var(--lc-fs-page)}"
        ".lc-exec-btn{min-height:2.4rem;padding:0.55rem 0.75rem;font-size:var(--lc-fs-meta)}"
        ".lc-copy-row{grid-template-columns:1fr;gap:0.4rem;font-size:var(--lc-fs-cell)}"
        ".lc-copy-row code{font-size:var(--lc-fs-compact)}"
        ".lc-copy-row .lc-copy-btn{align-self:flex-start;min-height:40px;padding:6px 14px}"
        "video.lc-media{max-width:100%;max-height:min(72vh,calc(92vh - 5rem));aspect-ratio:16/9}"
        "img.lc-media{max-width:100%}"
        ".lc-panel-card:has(video.lc-media){max-width:100%;max-height:min(94vh,900px)}"
        "}",
        "@media (max-width:720px) and (orientation:landscape){"
        ".lc-panel-card{max-height:96vh;border-radius:10px}"
        ".lc-panel-card:has(video.lc-media){max-height:98vh}"
        "video.lc-media{max-height:min(80vh,calc(96vh - 4rem))}"
        "}",
        "</style></head><body>",
        peer_corner_html,
        f'<header class="wl-page-head" aria-label="{html.escape(O25_PAGE_TITLE)}">',
        f"<h1>{html.escape(O25_PAGE_TITLE)}</h1>",
        reports_nav_html,
        "</header>",
        '<div id="lc-workshop-page" class="lc-workshop-page hidden" hidden '
        'aria-label="製片workshop">'
        '<div class="lc-workshop-page-bar">'
        '<button type="button" class="tbtn t-cmd t-prod-workshop-back" '
        'data-prod-workshop-back title="回 week Maker 原位置">← week Maker</button>'
        '<code id="lc-workshop-page-slug" class="lc-workshop-page-slug"></code>'
        "</div>"
        '<div id="lc-workshop-page-mount" class="lc-workshop-page-mount"></div>'
        "</div>",
    ]
    parts.extend(
        [
        '<div class="toolbar">'
        '<label class="lc-sync-yt-limit" title="可選｜填日才過濾；空＝全部已知 video_id">可選日'
        '<input type="date" id="lc-sync-yt-day" class="lc-sync-yt-day" '
        'value="" aria-label="YT 同步可選日（空＝全部）"></label>'
        '<label class="lc-sync-yt-limit" title="每輪最多處理幾筆 goods 已知 video_id（0＝全）">批次'
        '<input type="number" id="lc-sync-yt-max-videos" class="lc-sync-yt-max" '
        f'min="0" max="500" value="0" aria-label="同步批次上限"></label>'
        '<span class="lc-sync-pair" title="YT→goods｜goods→DB 同列">'
        '<button type="button" id="lc-sync-yt-goods-btn" class="lc-sync-yt-goods" '
        'title="人手 only｜候選 id＝goods/week/upload（禁用庫列舉）｜YT 回傳→寫收據｜禁掃 Shorts｜不下片檔">'
        '同步YT長片紀錄&gt;goods/week</button>'
        '<button type="button" id="lc-sync-goods-db-btn" class="lc-sync-goods-db" '
        'title="單向 goods/week/* → 庫｜廢棄標記＋部件＋upload/ 營運收據">同步 goods→DB</button>'
        '</span>'
        '<button type="button" id="lc-open-product-btn" class="lc-open-product" '
        'title="K00｜完整產品樹（可發佈；覆寫自動備份）">開產品</button>'
        '<button type="button" id="lc-open-product-ai-btn" class="lc-open-product-ai" '
        'title="K00｜外AI：打包 WEEK 全規範→Google AI 全流程">開產品·外AI</button>'
        '<span class="lc-write-ai-wrap" id="lc-write-ai-wrap" '
        'title="寫作＋製圖 AI｜正本 write_ai.config.json｜總開關＝選題＋寫稿＋分鏡">'
        '<span>寫作AI</span>'
        '<span id="lc-write-ai-btns"></span>'
        '<span>製圖</span>'
        '<span id="lc-write-ai-plates-btns"></span>'
        '<span class="hint" id="lc-write-ai-plates-hint" title="stages 現況"></span>'
        '<button type="button" id="lc-write-ai-open-cfg-btn" class="tbtn t-cmd" '
        'title="開 write_ai.config.json｜檢視／手改現況">開config</button>'
        '<button type="button" id="lc-write-ai-help-btn" class="tbtn t-cmd" '
        'title="寫作／製圖 CLI｜何時用／如何用">AI·CLI說明</button>'
        '</span>'
        '<button type="button" id="lc-g01-push-btn" class="lc-g01-push-top" '
        'title="G01a｜goods_text 推 goods/week（旁路｜非閘門）">'
        "G01 推文稿</button>"
        '<button type="button" id="lc-g01-pull-btn" class="lc-g01-pull-top" '
        'title="G01b｜goods_text pull→本機 goods/week（旁路｜非閘門）">'
        "G01 拉文稿</button>"
        '<span class="hint">'
        "點格＝工序 I/O｜營運收據＝goods/…/upload/｜G01＝文稿｜"
        '<a href="#lc-toolbar-bottom">G02→頁底</a>｜'
        '<a href="#lc-app-guide">應用說明</a>｜發佈＝部件非空</span></div>',
        pager_html,
        '<div class="toolbar">',
        '<span>分組：</span>',
        '<button type="button" data-group="track" title="只列在製＋近線（仍分頁）">在製／近線</button>',
        '<button type="button" data-group="none" class="on">不分組</button>',
        '<span class="hint">在製／近線＝wip+recent｜點表頭排序｜每頁 10 筆</span>',
        "</div>",
        '<div class="lc-table-scroll" id="lc-table-scroll" aria-label="產品列表表格（可左右滑）">',
        '<table id="lc-table"><thead><tr>',
        '<th class="sortable col-day sort-desc" data-sort="day" title="台北｜點擊排序｜完整時間 hover 格">時間</th>',
        '<th class="sortable title-head" data-sort="title" '
        'title="上行＝產品ID（不變）｜下行＝標題（可變；未上載隨選題／手改）">'
        '產品ID｜標題</th>',
        '<th class="sortable import-head" data-sort="lane" '
        'title="外AI成品匯入｜標記廢棄">匯入</th>',
        ]
    )
    try:
        from flash_prompt_o25 import STEP_PROMPT_PRIMARY  # noqa: WPS433
    except Exception:  # noqa: BLE001
        STEP_PROMPT_PRIMARY = {}
    for (key, label, pick) in STEPS:
        n = STEP_NO.get(key, 0)
        hint = STEP_HINT.get(key, "")
        part_id = STEP_PROMPT_PRIMARY.get(key, "")
        head_btn = ""
        if part_id:
            head_btn = (
                f'<button type="button" class="lc-prompt-head" '
                f'data-prompt-step="{html.escape(key)}" data-prompt-part="{html.escape(part_id)}" '
                f'title="編輯工序 prompt｜儲存前自動備份">📝</button>'
            )
        step_tip = (
            f"{pick} {label}｜開獨立頁【製片workshop】"
            if key == "produce"
            else f"{pick} {label}"
        )
        parts.append(
            f'<th class="lc-grid" title="{html.escape(step_tip)}">'
            f'{head_btn}<span class="n">{n}</span><span class="h">{html.escape(hint)}</span></th>'
        )
    parts.append("</tr></thead><tbody id=\"lc-body\">")
    # 表體改動態 fetch LIFECYCLE.data.json（禁再靜態嵌 3MB workshop）
    parts.append(
        '<tr class="lc-row"><td colspan="'
        + str(ncol)
        + '" class="hint">載入產品表…（fetch LIFECYCLE.data.json）</td></tr>'
    )
    parts.append('</tbody></table></div>')
    try:
        from command_menu_print import (  # noqa: WPS433
            load_commands,
            render_flash_menu_embed,
            render_o25_app_guide_html,
        )

        parts.append(
            render_flash_menu_embed(load_commands(), ops_commands_href=href_ops_cmds)
        )
        parts.append(render_o25_app_guide_html())
    except Exception:  # noqa: BLE001
        pass
    # 版控＝頁底（G02 only；O26 已退休）
    parts.append(
        '<div class="toolbar lc-toolbar-bottom" id="lc-toolbar-bottom" '
        'role="navigation" aria-label="版控">'
        '<span class="hint">版控（GitHub G02）</span>'
        '<button type="button" id="lc-g02-push-btn" class="lc-g02-push-top" '
        'title="G02a｜工作區程式／規則→GitHub worldlens_week（≠文稿）">'
        "G02 推工作區</button>"
        '<button type="button" id="lc-g02-status-btn" class="lc-g02-status-top" '
        'title="G02b｜工作區版控狀態／禁區檢查">'
        "G02 查版控</button>"
        "</div>"
    )
    parts.append(_TOPIC_MODAL_HTML)
    try:
        from flash_prompt_o25 import prompt_index_json  # noqa: WPS433

        step_prompt_json = prompt_index_json()
    except Exception:  # noqa: BLE001
        step_prompt_json = "[]"
    parts.append(
        '<script type="application/json" id="lc-step-prompts">'
        + step_prompt_json
        + "</script>"
    )
    try:
        from flash_step_io import step_io_json  # noqa: WPS433

        _step_io_raw = json.dumps(step_io_json(), ensure_ascii=False, separators=(",", ":"))
    except Exception:  # noqa: BLE001
        _step_io_raw = "{}"
    parts.append(
        '<script type="application/json" id="lc-step-io">' + _step_io_raw + "</script>"
    )
    parts.append(
        _LIFECYCLE_JS.replace("__COLS__", str(ncol)).replace(
            "__PAGE_SIZE__", str(PAGE_SIZE)
        )
    )
    k01_json = json.dumps(k01_start, ensure_ascii=False, separators=(",", ":"))
    open_product_json = json.dumps(
        open_product_start, ensure_ascii=False, separators=(",", ":")
    )
    parts.append(
        '<script type="application/json" id="lc-k01-start">' + k01_json + "</script>"
    )
    parts.append(
        '<script type="application/json" id="lc-open-product-start">'
        + open_product_json
        + "</script>"
    )
    # kits／表體改由 data.json 動態灌入（HTML 只留空殼）
    _empty_kits = "{}"
    ui_js = _TOPIC_UI_JS.replace("__TOPIC_KITS__", _empty_kits)
    ui_js = ui_js.replace("__NARRATION_KITS__", _empty_kits)
    ui_js = ui_js.replace("__PRODUCE_KITS__", _empty_kits)
    k01_prom_json = json.dumps(k01_prompt_txt, ensure_ascii=False)
    ui_js = ui_js.replace("__K01_PROMPT_TXT_JSON__", k01_prom_json)
    ui_js = ui_js.replace("__K01_START_JSON__", k01_json)
    ui_js = ui_js.replace("__OPEN_PRODUCT_START_JSON__", open_product_json)
    try:
        from o25_local_exec import default_o25_port  # noqa: WPS433

        _o25_port = int(default_o25_port())
    except Exception:  # noqa: BLE001
        raw = (os.environ.get("WORLDLENS_O25_EXEC_PORT") or "").strip()
        _o25_port = int(raw) if raw.isdigit() else 9037
    o25_json = json.dumps(
        {"port": _o25_port},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    ui_js = ui_js.replace("__O25_EXEC_JSON__", o25_json)
    try:
        from write_ai_config import public_write_ai_state  # noqa: WPS433

        _write_ai_json = json.dumps(
            public_write_ai_state(), ensure_ascii=False, separators=(",", ":")
        )
    except Exception:  # noqa: BLE001
        _write_ai_json = json.dumps(
            {"provider": "cursor_sdk", "providers": [], "stages": {}},
            ensure_ascii=False,
            separators=(",", ":"),
        )
    ui_js = ui_js.replace("__WRITE_AI_JSON__", _write_ai_json)
    ui_js = ui_js.replace("__STEP_IO_JSON__", _step_io_raw)
    ui_js = ui_js.replace(
        "__CLI_G01_PUSH_JSON__",
        json.dumps(cli_g01_push_all(), ensure_ascii=False),
    )
    ui_js = ui_js.replace(
        "__CLI_G01_PULL_JSON__",
        json.dumps(cli_g01_pull_all(), ensure_ascii=False),
    )
    ui_js = ui_js.replace(
        "__CLI_G02_PUSH_JSON__",
        json.dumps(cli_g02_push(), ensure_ascii=False),
    )
    ui_js = ui_js.replace(
        "__CLI_G02_STATUS_JSON__",
        json.dumps(cli_g02_status(), ensure_ascii=False),
    )
    parts.append(ui_js)
    parts.append('<script type="application/json" id="lc-live-snapshot">{}</script>')
    parts.append(
        _LIFECYCLE_LIVE_JS.replace(
            "__LC_DATA_JSON__", html.escape(LIFECYCLE_DATA_SIBLING, quote=True)
        )
    )
    # 首屏：動態拉 data.json（禁靜態嵌 kits／tbody／snapshot）
    parts.append(
        """
<script>
(function(){
  if (location.protocol === 'file:') {
    var b = document.getElementById('lc-body');
    if (b) b.innerHTML = '<tr class="lc-row"><td colspan="12" class="hint">'
      + 'file:// 無法 fetch｜請用 reports-http：python3 ops/system/reports_local_http.py'
      + ' → week/LIFECYCLE.html</td></tr>';
    return;
  }
  if (typeof window.__lcPullSnapshot === 'function') {
    window.__lcPullSnapshot(true);
  }
})();
</script>
"""
    )
    parts.append("</body></html>")
    return "\n".join(parts), snapshot, workshops_out


def _write_workshop_frags(workshops: dict[str, str]) -> None:
    """每集獨立 fragment｜WORKSHOP.html fetch；禁嵌 LIFECYCLE 表。"""
    WORKSHOP_DIR.mkdir(parents=True, exist_ok=True)
    keep = set(workshops.keys())
    for slug, frag in workshops.items():
        safe = slug.replace("/", "_").replace("..", "_")
        path = WORKSHOP_DIR / f"{safe}.html"
        path.write_text(frag, encoding="utf-8")
    # 清幽靈（本輪未產出）
    for old in WORKSHOP_DIR.glob("*.html"):
        if old.stem not in keep:
            try:
                old.unlink()
            except OSError:
                pass


def _write_workshop_page_shell() -> None:
    """獨立入口 WORKSHOP.html?slug= → 轉 LIFECYCLE.html?workshop=（共用執行 JS｜fragment 動態 fetch）。"""
    html = """<!DOCTYPE html>
<html lang="zh-Hant"><head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>製片workshop</title>
</head><body>
<p>轉往製片workshop…</p>
<script>
(function () {
  var qs = new URLSearchParams(location.search);
  var slug = (qs.get('slug') || '').trim();
  var dest = new URL('LIFECYCLE.html', location.href);
  if (slug) dest.searchParams.set('workshop', slug);
  location.replace(dest.href);
})();
</script>
</body></html>
"""
    WORKSHOP_HTML.write_text(html, encoding="utf-8")


def _write_legacy_lifecycle_redirect() -> None:
    """舊 bookmarks／信鏈過渡 → week/LIFECYCLE.html（reports-http）。"""
    LEGACY_LIFECYCLE.parent.mkdir(parents=True, exist_ok=True)
    dest = "../ops/template/WEEK/reports/LIFECYCLE.html"
    dest_e = html.escape(dest, quote=True)
    LEGACY_LIFECYCLE.write_text(
        "<!DOCTYPE html>\n"
        '<html lang="zh-Hant"><head>\n'
        '<meta charset="utf-8"/>\n'
        f'<meta http-equiv="refresh" content="0;url={dest_e}"/>\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1"/>\n'
        f"<title>{html.escape(O25_PAGE_TITLE)}（已遷入產品包）</title>\n"
        "</head><body>\n"
        f'<p>正本已遷至 <a href="{dest_e}">快訊包 LIFECYCLE.html</a>（碟上 file）。</p>\n'
        "</body></html>\n",
        encoding="utf-8",
    )


def write_lifecycle_artifacts(data: dict[str, Any], *, quiet: bool = False) -> None:
    text, snapshot, workshops = render_html(data)
    FLASH_LIFECYCLE.parent.mkdir(parents=True, exist_ok=True)
    FLASH_LIFECYCLE.write_text(text, encoding="utf-8")
    FLASH_LIFECYCLE_DATA.write_text(
        json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    _write_workshop_frags(workshops)
    _write_workshop_page_shell()
    _write_legacy_lifecycle_redirect()
    if quiet:
        print(
            f"[o25] refreshed {snapshot.get('generated_at', '')} "
            f"→ {FLASH_LIFECYCLE_REL} + {FLASH_LIFECYCLE_DATA_REL} "
            f"+ workshop×{len(workshops)} + {WORKSHOP_REL}",
            flush=True,
        )
    else:
        print(
            f"wrote {FLASH_LIFECYCLE_REL} + {FLASH_LIFECYCLE_DATA_REL} "
            f"+ workshop×{len(workshops)} + {WORKSHOP_REL}"
        )


def main() -> int:
    ap = argparse.ArgumentParser(description=f"{O25_PAGE_TITLE}（O25）")
    ap.add_argument("--json", action="store_true")
    ap.add_argument(
        "--open",
        action="store_true",
        help="Opera 開碟上 LIFECYCLE.html（file；預設不起 sidecar）",
    )
    ap.add_argument(
        "--with-sidecar",
        action="store_true",
        help="搭配 --open：另起 o25-exec（8766）；頁内执行 K01 等才需要",
    )
    ap.add_argument(
        "--http",
        action="store_true",
        help="搭配 --open：另起 reports-http（8765）並用 http 外開",
    )
    ap.add_argument(
        "--lan",
        action="store_true",
        help="o25-exec／reports-http 監聽 0.0.0.0（搭配 --http 區網讀報表）",
    )
    ap.add_argument(
        "--open-file",
        action="store_true",
        help="同 --open（相容舊旗標）",
    )
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()
    data = build_report()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    if not args.no_write:
        write_lifecycle_artifacts(data, quiet=False)
    if args.open or args.open_file:
        open_any = args.open or args.open_file
        url = ""
        if open_any and args.with_sidecar:
            try:
                sys.path.insert(0, str(OPS / "system"))
                from o25_local_exec import spawn_if_needed  # noqa: WPS433

                bind = "0.0.0.0" if args.lan else "127.0.0.1"
                spawn_if_needed(bind_host=bind)
                print("o25-exec 已就緒（本機執行過／廢／K01／寫稿等）", flush=True)
            except Exception as exc:
                print(f"[o25] exec 未起: {exc}", file=sys.stderr)
        if open_any and args.http:
            try:
                sys.path.insert(0, str(OPS / "system"))
                from reports_local_http import (  # noqa: WPS433
                    DEFAULT_PORT,
                    _emit_urls,
                    spawn_if_needed as spawn_reports_http,
                )

                bind = "0.0.0.0" if args.lan else "127.0.0.1"
                base = spawn_reports_http(bind_host=bind)
                url = f"{base}/{LIFECYCLE_HTTP}"
                print(f"O25 http: {url}", flush=True)
                if args.lan:
                    _emit_urls(bind_host=bind, port=DEFAULT_PORT)
            except Exception as exc:
                print(f"[o25] reports-http 未起: {exc}", file=sys.stderr)
        open_target = url or str(FLASH_LIFECYCLE.resolve())
        if not url:
            print(f"O25 file: {FLASH_LIFECYCLE_REL}", flush=True)
        subprocess.run(["open", "-a", "Opera", open_target], check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())