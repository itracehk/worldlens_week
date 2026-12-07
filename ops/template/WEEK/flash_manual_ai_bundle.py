#!/usr/bin/env python3
"""手工／外部 AI 輸入包（無 Cursor token｜2026-11-30）。

整包＝`prompts/` 等 template 分檔＋本集現況＋任務殼→**中間產物**（非 goods 部件）；
與「分散上傳 prompts」等價，擇一餵 Google AI。成品仍寫回 goods/week/<slug>/…

  python3 ops/template/WEEK/flash_manual_ai_bundle.py --slug <產品ID> --step K01 --write
  # → ops/template/WEEK/export/manual_ai/<產品ID>/K01_bundle.md
  python3 ops/template/WEEK/flash_manual_ai_bundle.py --slug <產品ID> --step K03 --write
  python3 ops/template/WEEK/flash_manual_ai_bundle.py --slug <產品ID> --step P05 --write
  python3 ops/template/WEEK/flash_manual_ai_bundle.py --slug <產品ID> --step K06 --write
  python3 ops/template/WEEK/flash_manual_ai_bundle.py --slug _open_product_ --step FULL --write
  # → ops/template/WEEK/export/WEEK_FULL_bundle.md
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

_PKG = Path(__file__).resolve().parent
OUT = _PKG.parent.parent.parent
sys.path.insert(0, str(_PKG))
sys.path.insert(0, str(OUT / "ops" / "system"))
sys.path.insert(0, str(_PKG / "cron"))

from flash_step_io import STEP_IO  # noqa: E402

TZ = ZoneInfo("Asia/Taipei")
MAX_EMBED = 400_000
HANDOFF_LINES = 48
PITFALLS_LINES = 80
_K00_SLUGS = frozenset({"_open_product_", "_k00_", "_new_"})
_MANIFEST_PATH = OUT / "ops/template/WEEK/PROMPT_MANIFEST.json"
_FULL_SKIP_REL = frozenset(
    {
        "ops/template/WEEK/prompts/GoogleAI模擬產線prompt.md",
        "prompts/GoogleAI模擬產線prompt.md",
    }
)
FULL_RUNBOOK_REL = "ops/template/WEEK/prompts/GoogleAI模擬產線prompt.md"
FULL_BUNDLE_TEMPLATE_REL = "ops/template/WEEK/export/WEEK_FULL_bundle.md"
MANUAL_AI_EXPORT_DIR_REL = "ops/template/WEEK/export/manual_ai"
_FULL_RUNBOOK_REL = FULL_RUNBOOK_REL
_FULL_PRIOR = (
    "ops/template/WEEK/prompts/00_手動工序索引.md",
    "ops/template/WEEK/prompts/快訊產品通路prompt.md",
)


def _rel(p: Path) -> str:
    """邏輯 OUT 相對（goods symlink 實樹 → goods/week/…）。"""
    from flash_shot_pieces import out_rel  # noqa: WPS433

    return out_rel(p)


def _read(path: Path, *, max_bytes: int = MAX_EMBED) -> tuple[str, bool]:
    if not path.is_file():
        return f"（缺檔 {_rel(path)}）\n", False
    raw = path.read_bytes()
    if len(raw) > max_bytes:
        raw = raw[:max_bytes]
        truncated = True
    else:
        truncated = False
    text = raw.decode("utf-8", errors="replace")
    if truncated:
        text += "\n\n（…截斷；正本見路徑）\n"
    return text, True


def _read_lines(path: Path, n: int) -> str:
    if not path.is_file():
        return f"（缺檔 {_rel(path)}）\n"
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    body = "\n".join(lines[:n])
    if len(lines) > n:
        body += f"\n\n（僅前 {n} 行；共 {len(lines)} 行）\n"
    return body


def _parse_path_note(entry: str) -> tuple[str, str]:
    s = (entry or "").strip()
    for sep in ("｜", " | "):
        if sep in s:
            a, b = s.split(sep, 1)
            return a.strip(), b.strip()
    # 抽出第一段像路徑的字串
    for marker in ("（", " "):
        i = s.find(marker)
        if i > 0 and ("/" in s[:i]):
            return s[:i].strip(), s[i:].strip()
    return s, ""


def _collect_rule_paths(step: str) -> list[str]:
    spec = STEP_IO.get(step) or {}
    seen: set[str] = set()
    out: list[str] = []
    for key in ("prompts_affecting",):
        for item in spec.get(key) or []:
            p, _ = _parse_path_note(str(item))
            if p.startswith("（") or "<" in p:
                continue
            if not p or p in seen:
                continue
            seen.add(p)
            out.append(p)
    return out


def _k03_extra_paths() -> list[str]:
    return []


def _p05_extra_paths() -> list[str]:
    """P05 bundle 必嵌入（順序＝外 AI 先讀告示→任務書）。"""
    return [
        "ops/template/WEEK/prompts/P05_分鏡外AI告示.md",
        "ops/template/WEEK/prompts/分鏡外AI再製prompt.md",
        "ops/template/WEEK/prompts/分鏡memo寫作規範.md",
        "ops/template/WEEK/prompts/分鏡prompt.md",
        "ops/template/WEEK/prompts/short畫面佈局prompt.md",
        "ops/template/WEEK/prompts/分鏡合成機械軸.md",
    ]


def _p05_task_rules() -> str:
    """P05 硬規則（寫入 FULL／P05 任務殼）。"""
    return """
P05 分鏡（硬｜優先於你自創時間軸）：
6. **模型：** `yt_upload.mp4`＝各鏡小片串接；**一鏡＝一支自洽小電影**（旁白＋畫面＋RES 齊才能單獨審）。
7. **P05 二擇一：** **A2**＝整檔 memo+compose（本機：匯入→`flash_shot_pieces --export`→split）；**或**每鏡四件件包（匯入→`--assemble`）。主檔必分。**禁**半套。
8. **分鏡獨立製作→人眼審核→才合併全片**；你寫的是 N 個自洽單元，**不是**一次過連續全片／全片 master 動畫。
9. 產線＝每鏡 `shot_NN.mp4` 單獨出片審核 → 工人 `--merge-shots` 才寫 `yt_upload.mp4`。
10. **每一鏡時間零點都是 `00:00`**；圖層 2 與 JSON `in.at` 從該鏡 `00:00` 起；鏡標題 `（MM:SS–MM:SS）` 僅全片對講稿。
11. **禁** JSON：`duration_sec`、`global_in`／`global_out`、全片秒當 `in.at`；片長以口播 cue 為準。
12. slug 必與任務產品ID **一字不差**；件包放 `…/out_source/shot_pieces/`，匯入後工人 `--assemble` 組整檔。
"""


def _task_shell_k06(*, slug: str, run_rel: str) -> str:
    return f"""你是 Worldlens OUT「匯報」工人。任務＝**K06 頭像／畫面主角**（產品ID＝`{slug}`）。

必讀：AI頭像製作prompt.md（見本包下文）＋ OPENART_TOOLCHAIN 摘要。
輸入：topic/CURRENT.md、講稿（若有）、本集 library_slug。
輸出：**OpenArt 用文字**（prompt／negative／參數建議）或 `assets/portrait.jpg` 製作說明；
勿跑本機 CLI、勿扣 credits。
回覆先給「建議寫入路徑」＋可複製的 OpenArt 指令稿。
"""


def _task_shell_p05(*, slug: str, run_rel: str) -> str:
    return f"""你是 Worldlens OUT「匯報」工人。任務＝**P05 分鏡獨立件**（產品ID＝`{slug}`）。

【開場必遵】
- YouTube `yt_upload`＝**combine of shots**（工人串接）；你**不**寫一支長片。
- **One shot = one small self-contained movie.** 每鏡自洽：旁白＋memo＋compose＋RES；關掉他鏡仍能單獨渲 `shot_NN.mp4`。
- 交件＝每鏡四件；**禁**只交整本 narration／整本 memo／整本 compose。

必讀（本包下文順序）：P05_分鏡外AI告示 → 分鏡外AI再製prompt → 分鏡memo寫作規範 → 分鏡prompt → short畫面佈局 → 分鏡合成機械軸。
輸入：topic/CURRENT.md＋audio/narration_v2_hormone.txt（參考切段；**輸出拆成每鏡旁白件**）。
輸出根：`{run_rel}/out_source/shot_pieces/`
- `_memo_header.md`（一次）
- 每鏡 `shot_NN/narration.txt`＋`memo.md`＋`compose.json`＋`res.md`
（階段章｜禁按日七鏡）
{_p05_task_rules()}
勿生圖、勿 ffmpeg、勿 OpenArt CLI、勿「整片 235 秒連續合成」。
回覆先列目錄樹，再逐鏡四件全文。
"""


def _task_shell(step: str, slug: str, run_rel: str) -> str:
    import os

    if step == "P05":
        return _task_shell_p05(slug=slug, run_rel=run_rel)
    if step == "K06":
        return _task_shell_k06(slug=slug, run_rel=run_rel)

    os.environ["WEEK_RUN_SLUG"] = slug
    from flash_auto_topic_agent import (  # noqa: WPS433
        build_narration_prompt,
        k01_prompt_shell,
    )

    if step == "K03":
        return build_narration_prompt(run_slug=slug, run_rel=run_rel)
    return k01_prompt_shell(run_slug=slug, run_rel=run_rel)


def _catalog_item(slug: str) -> str:
    try:
        from flash_manifest import get_item  # noqa: WPS433

        item = get_item(slug) or {}
        return json.dumps(item, ensure_ascii=False, indent=2)
    except Exception as err:  # noqa: BLE001
        return f"（讀庫失敗 {type(err).__name__}: {err}）\n"


def _is_k00_slug(slug: str) -> bool:
    return slug.strip() in _K00_SLUGS


def manual_ai_bundle_rel(slug: str, step: str) -> str:
    step = step.upper()
    s = slug.strip()
    if step == "FULL" and _is_k00_slug(s):
        return FULL_BUNDLE_TEMPLATE_REL
    return f"{MANUAL_AI_EXPORT_DIR_REL}/{s}/{step}_bundle.md"


def bundle_out_path(slug: str, step: str) -> Path:
    p = OUT / manual_ai_bundle_rel(slug, step)
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def manifest_prompt_paths() -> list[str]:
    """FULL bundle 嵌入路徑＝`PROMPT_MANIFEST.parts` 聯集（每檔一次｜禁再疊 _p05_extra）。"""
    if not _MANIFEST_PATH.is_file():
        return [p for p in _FULL_PRIOR if p not in _FULL_SKIP_REL]
    data = json.loads(_MANIFEST_PATH.read_text(encoding="utf-8"))
    seen: set[str] = set()
    ordered: list[str] = []
    for rel in _FULL_PRIOR:
        if rel not in _FULL_SKIP_REL and rel not in seen:
            seen.add(rel)
            ordered.append(rel)
    for part in data.get("parts") or []:
        if str(part.get("id") or "") == "google_sim":
            continue
        f = str(part.get("file") or "").strip().replace("\\", "/")
        if not f.endswith(".md"):
            continue
        rel = f"ops/template/WEEK/{f}" if not f.startswith("ops/") else f
        if rel in _FULL_SKIP_REL or rel in seen:
            continue
        seen.add(rel)
        ordered.append(rel)
    extras = [
        "ops/template/WEEK/PROMPT.md",
        "ops/system/docs/BANNED_WORDS.md",
    ]
    for rel in extras:
        if rel not in seen:
            seen.add(rel)
            ordered.append(rel)
    return ordered


def _task_shell_full(slug: str) -> str:
    pid = slug if slug and not _is_k00_slug(slug) else "<產品ID（K00 配號後替換）>"
    return f"""你是 Worldlens OUT「匯報」產線代理（uid=week｜橫板＞180s｜豪門宮鬥軸｜聽眾＝八卦中產｜僅階段性結果才出片）。

本包＝WEEK 全規範正文（選題→寫稿→分鏡→標題說明）；模擬本機 K01→K03→P05 全流程文字產出。

【開場｜P05】YouTube＝combine of shots；**one shot = one self-contained small movie**；交每鏡四件，禁只交整本 memo／compose／narration。

硬規則：
1. 產品ID＝`{pid}`（固定；開產品後不可改）。
2. **交件＝單檔總包** `WEEK_FULL_<產品ID>——<studio短標>.md`；內用多段 **## FILE: `goods/week/<產品ID>/…`** ＋ fenced 正文（見 `GoogleAI模擬產線prompt.md`「產出格式」）。須含：
   - topic/CURRENT.md（**`# 選題｜` 條列**｜見 `選題prompt` 產出版型）｜audio/narration_v2_hormone.txt
   - out_source/shot_pieces/_memo_header.md
   - **A2 簡法：** storyboard_memo_v14.md + storyboard_compose.v1.json（整檔成對）→ 匯入 export 拆鏡
   - **或** out_source/shot_pieces/shot_NN/ 四件 → assemble
   - deliver/week_yt_title_desc.txt（建議）；標竿 f27b4d；openart＝split
3. 選題／文稿／分鏡＝**階段章**；禁止按日七鏡週記。
4. 無階段性結果 → 回 SKIP＋原因，勿硬寫稿。
5. 附件 prompt 正文優先於你自創規則。
{_p05_task_rules().strip()}

本輪工序＝**全流程文字**（K01+K03+P05；頭像／TTS 略過或只文字建議）。
P05 正路＝`out_source/shot_pieces/`（O25 匯入後 assemble）；整本 memo 僅相容。
"""


def build_full_bundle(slug: str) -> str:
    slug = slug.strip()
    display = slug if not _is_k00_slug(slug) else "K00（開產品前）"
    run_rel = f"goods/week/{slug}" if not _is_k00_slug(slug) else "goods/week/<產品ID>"
    parts: list[str] = []
    parts.append(f"# WEEK 全流程外 AI 包｜FULL｜{display}\n")
    parts.append(f"生成：{datetime.now(TZ).strftime('%Y-%m-%d %H:%M %Z')}\n")
    parts.append(
        "## 怎麼用\n\n"
        "1. 上傳本檔至 **Google AI**（或分段貼入）。\n"
        "2. 依【任務】一次跑選題→寫稿→分鏡（或分輪對話）。\n"
        "3. 產出 **WEEK_FULL_….md 單檔多段** → 放入 `goods/week/<產品ID>/out_source/` → "
        "`flash_week_full_unpack.py --import` 拆檔匯入。\n"
        "4. 尚未有產品ID：先本機 `flash_open_product.py` 再匯入（路徑 slug 可與總包內舊 id 不同，工人會改寫）。\n"
        f"執行 bundle 後見：`{_FULL_RUNBOOK_REL}`（非打包來源）。\n\n"
    )
    parts.append("## 全流程須寫入（匯入檢查）\n")
    for line in (
        f"{run_rel}/topic/CURRENT.md",
        f"{run_rel}/audio/narration_v2_hormone.txt",
        f"{run_rel}/out_source/shot_pieces/_memo_header.md（P05）",
        f"{run_rel}/out_source/shot_pieces/shot_NN/{{narration,memo,compose,res}}（P05 正路｜每鏡自洽小片）",
        f"{run_rel}/out_source/storyboard_memo_v14.md（相容｜非正路）",
        f"{run_rel}/deliver/week_yt_title_desc.txt（可選）",
    ):
        parts.append(f"- {line}\n")
    parts.append("\n")
    parts.append("## 任務（開場殼）\n\n```\n")
    parts.append(_task_shell_full(slug))
    parts.append("\n```\n\n")

    if not _is_k00_slug(slug):
        run = OUT / "goods" / "week" / slug
        parts.append("## 本集現況（若有則勿覆蓋未定稿）\n\n")
        for name, label in (
            ("topic/CURRENT.md", "選題"),
            ("audio/narration_v2_hormone.txt", "講稿"),
            ("deliver/storyboard_memo_v14.md", "分鏡"),
        ):
            p = run / name
            parts.append(f"### {run_rel}/{name}｜{label}\n\n```\n")
            parts.append(_read(p)[0])
            parts.append("\n```\n\n")

    parts.append("### runs/HANDOFF.md（節錄）\n\n```\n")
    parts.append(_read_lines(OUT / "runs" / "HANDOFF.md", HANDOFF_LINES))
    parts.append("\n```\n\n")

    parts.append("## WEEK 規範與 prompt 全文（PROMPT_MANIFEST 聯集｜每檔一次）\n\n")
    for rel in manifest_prompt_paths():
        path = OUT / rel
        parts.append(f"### {rel}\n\n```\n")
        if rel.endswith("BANNED_WORDS.md"):
            parts.append(_read_lines(path, 220))
        elif rel.endswith("PROMPT.md"):
            parts.append(_read_lines(path, 80))
        elif rel.endswith(".json"):
            parts.append(_read_lines(path, 400))
        else:
            parts.append(_read(path)[0])
        parts.append("\n```\n\n")

    parts.append("## 收尾（本機）\n\n")
    parts.append(
        "- K00：`python3 ops/template/WEEK/flash_open_product.py`（已有 slug 則略過）\n"
        "- 匯入後可選：`ai_stage_emit.py`、`flash_topic_register.py`\n"
        "- 本機製片仍走 O25 工序 CLI（TTS／OpenArt 等）。\n"
    )
    return "".join(parts)


def build_bundle(slug: str, step: str) -> str:
    step = step.upper()
    if step == "FULL":
        return build_full_bundle(slug)
    if step not in ("K01", "K03", "P05", "K06"):
        raise ValueError("step 須 K01｜K03｜P05｜K06｜FULL")
    spec = STEP_IO.get(step) or {}
    run_rel = f"goods/week/{slug}"
    run = OUT / run_rel
    parts: list[str] = []

    parts.append(f"# 手工 AI 輸入包｜{step}｜產品ID={slug}\n")
    parts.append(f"生成：{datetime.now(TZ).strftime('%Y-%m-%d %H:%M %Z')}\n")
    parts.append(
        "## 怎麼用（選配｜非唯一入口）\n\n"
        "**手動正本：** `ops/template/WEEK/prompts/00_手動工序索引.md` — 工人失敗也照表手貼分檔即可。\n\n"
        "1. 可整檔貼本 bundle 給外 AI；或改用手動索引只貼單檔 `選題prompt.md` 等。\n"
        "2. 依【任務】產出 → 寫入【須寫入】路徑。\n"
        "3. 可選：`ai_stage_emit.py --stage topic|narration --slug … --note manual_ai`。\n"
        "4. 分鏡：本包內 **P05_分鏡外AI告示** ＋ **分鏡外AI再製prompt**（無 K05 bundle）。\n\n"
        "**勿**把本包當口播。\n"
    )

    parts.append("## 須寫入（輸出｜跑完應有）\n")
    for line in spec.get("outputs") or []:
        parts.append(f"- {line.replace('<slug>', slug)}\n")
    parts.append("\n")

    parts.append("## 任務（SDK 同等殼）\n\n```\n")
    parts.append(_task_shell(step, slug, run_rel))
    parts.append("\n```\n\n")

    parts.append("## 本集現況（輸入｜已有檔）\n\n")
    inputs = [
        ("topic/CURRENT.md", "選題正本"),
        ("README.md", "集 README"),
        ("assets/portrait_library_slug.txt", "肖像庫 slug"),
    ]
    if step in ("P05", "K06"):
        inputs.append(("audio/narration_v2_hormone.txt", "講稿正本（K06 選配）"))
    if step == "K06":
        inputs.append(("assets/portrait.jpg", "本集頭像（可占位）"))
    for name, label in inputs:
        p = run / name
        parts.append(f"### {run_rel}/{name}｜{label}\n\n")
        parts.append("```\n")
        parts.append(_read(p)[0])
        parts.append("\n```\n\n")

    parts.append(f"### ops/template/WEEK/WEEK_CATALOG.json → items[\"{slug}\"]\n\n")
    parts.append("```json\n")
    parts.append(_catalog_item(slug))
    parts.append("\n```\n\n")

    parts.append("### runs/HANDOFF.md（節錄）\n\n```\n")
    parts.append(_read_lines(OUT / "runs" / "HANDOFF.md", HANDOFF_LINES))
    parts.append("\n```\n\n")

    rule_paths = _collect_rule_paths(step)
    for p in _k03_extra_paths():
        if step == "K03" and p not in rule_paths:
            rule_paths.append(p)
    for p in _p05_extra_paths():
        if step == "P05" and p not in rule_paths:
            rule_paths.append(p)

    parts.append("## 規範與 prompt 正文（本步必要｜已裁 PRODUCT_SHEET／整包門牌）\n\n")
    for rel in rule_paths:
        path = OUT / rel
        parts.append(f"### {rel}\n\n```\n")
        if rel.endswith("BANNED_WORDS.md"):
            parts.append(_read_lines(path, 180))
        elif rel == "ops/template/WEEK/PROMPT.md":
            parts.append(_read_lines(path, 45))
        elif rel == "ops/system/docs/GROWTH_STRATEGY.md":
            parts.append(_read_lines(path, 80))
        elif rel == "docs/PRODUCT_SHEET.md":
            parts.append(_read_lines(path, 55))
        elif rel == "docs/PITFALLS.md":
            parts.append(_read_lines(path, PITFALLS_LINES))
        else:
            parts.append(_read(path)[0])
        parts.append("\n```\n\n")

    parts.append("## 收尾（本機）\n\n")
    if step == "K01":
        parts.append(
            f"- 選題後寫入 `{run_rel}/topic/CURRENT.md` 並跑：\n"
            f"  `python3 ops/template/WEEK/flash_topic_register.py --slug {slug} ...`\n"
            f"- 或手改 topic 對齊版型後：`python3 ops/template/WEEK/ai_stage_emit.py "
            f"--stage topic --slug {slug} --note manual_ai`\n"
        )
    elif step == "P05":
        parts.append(
            f"- 分鏡件→ `{run_rel}/out_source/shot_pieces/shot_NN/` → O25 匯入（組整檔）\n"
            f"- 或本機：`python3 ops/template/WEEK/flash_shot_pieces.py --slug {slug} --assemble`\n"
            f"- 檢查：`python3 ops/template/WEEK/week_storyboard_cmd.py --slug {slug} --check`\n"
            f"- 合成：每鏡自洽小片 `--render-shot N` → 審 → `--merge-shots`＝YT\n"
            f"- 生圖：`flash_storyboard_openart.py --run {run_rel}`\n"
        )
    elif step == "K06":
        parts.append(
            f"- 頭像→ `{run_rel}/assets/portrait.jpg`（本機再跑 K06 CLI 或 OpenArt 匯入）\n"
            f"- 可選：`python3 ops/template/WEEK/portrait_intake.py` → "
            f"`flash_prepare_custom.py --run {run_rel}`\n"
        )
    else:
        parts.append(
            f"- 講稿→ `{run_rel}/audio/narration_v2_hormone.txt`\n"
            f"- 必：`python3 ops/template/WEEK/ai_stage_emit.py --stage narration "
            f"--slug {slug} --note manual_ai`\n"
        )
    parts.append(
        "- 規範更新請改 `ops/template/WEEK/prompts/` 分檔，勿只改本包。\n"
    )
    return "".join(parts)


def main() -> int:
    ap = argparse.ArgumentParser(description="組裝手工／外部 AI 輸入包")
    ap.add_argument("--slug", required=True, help="產品ID")
    ap.add_argument("--step", default="K01", help="K01｜K03｜P05｜K06｜FULL")
    ap.add_argument(
        "--write",
        action="store_true",
        help="寫入 template export bundle（K01+→export/manual_ai/<id>/；K00 FULL→export/WEEK_FULL_bundle.md）",
    )
    ap.add_argument("--stdout", action="store_true", help="只印 stdout（預設 --write 時仍印路徑）")
    args = ap.parse_args()
    slug = args.slug.strip()
    step = args.step.upper()
    body = build_bundle(slug, step)
    out_path = bundle_out_path(slug, step)
    if args.write:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(body, encoding="utf-8")
        print(f"wrote｜{_rel(out_path)}｜{len(body)} chars")
    if args.stdout or not args.write:
        print(body, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())