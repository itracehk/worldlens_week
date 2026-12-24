#!/usr/bin/env python3
"""匯報寫稿 K03｜Vertex Gemini（本庫直連｜不經 Cursor SDK）。

用法：
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_vertex_narration.py \\
    --slug 2026-12-02_celeb-slot-host
  OUT_ROOT="$(pwd -L)" …/flash_vertex_narration.py --slug … --emit

憑證＝ops/secrets/vertex（同 vertex_client）。
講稿寫入 goods/week/<slug>/audio/narration_v2_hormone.txt（覆寫前 archive）；
副本 runs/vertex_narration/<ts>/；--emit 才 ai_stage_emit narration。
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

_PKG = Path(__file__).resolve().parents[1]
_OUT = (
    Path(os.environ["OUT_ROOT"]).resolve()
    if (os.environ.get("OUT_ROOT") or "").strip()
    else _PKG.parents[2]
)
sys.path.insert(0, str(_PKG))
sys.path.insert(0, str(_OUT / "ops" / "system"))

from vertex_client import generate_with_search, load_vertex_config  # noqa: E402

PROMPT_MAX = 28000
BANNED_MAX = 12000


def _read_bounded(path: Path, limit: int) -> str:
    if not path.is_file():
        return ""
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n\n…(truncated {len(text) - limit} chars)"


def _strip_fence(text: str) -> str:
    t = (text or "").strip()
    if not t.startswith("```"):
        return t
    lines = t.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def load_topic_bundle(slug: str) -> dict[str, Any]:
    from flash_manifest import get_item  # noqa: WPS433

    slug = (slug or "").strip()
    if not slug:
        sys.exit("MISS_SLUG")
    goods = _OUT / "goods" / "week" / slug
    if not goods.is_dir():
        sys.exit(f"MISS_GOODS: {goods}")

    it = get_item(slug) or {}
    pl = ((it.get("lifecycle") or {}).get("topic_payload") or {})
    if not isinstance(pl, dict):
        pl = {}
    port = it.get("portrait") if isinstance(it.get("portrait"), dict) else {}
    current = _read_bounded(goods / "topic" / "CURRENT.md", 8000)

    return {
        "slug": slug,
        "goods": goods,
        "studio_title": str(pl.get("studio_title") or it.get("title") or "").strip(),
        "library_slug": str(
            pl.get("library_slug") or port.get("library_slug") or ""
        ).strip(),
        "gate_check": str(pl.get("gate_check") or "").strip(),
        "vs_public": str(pl.get("vs_public") or "").strip(),
        "knife_summary": str(pl.get("knife_summary") or "").strip(),
        "topic_brief": str(pl.get("topic_brief") or "").strip(),
        "hooks": pl.get("hooks") or [],
        "risks": str(pl.get("risks") or "").strip(),
        "topic_current": current,
    }


def build_prompt(bundle: dict[str, Any]) -> str:
    prompts = _PKG / "prompts"
    write_prompt = _read_bounded(prompts / "寫文稿prompt.md", PROMPT_MAX)
    banned_prompt = _read_bounded(prompts / "禁詞prompt.md", 4000)
    banned_words = _read_bounded(
        _OUT / "ops" / "system" / "docs" / "BANNED_WORDS.md", BANNED_MAX
    )
    hooks = bundle.get("hooks") or []
    if isinstance(hooks, list):
        hooks_txt = "\n".join(f"- {h}" for h in hooks if str(h).strip())
    else:
        hooks_txt = str(hooks)

    return f"""你是「國際視野匯報」華語橫板長片講稿工人。任務＝**只寫口播意群稿**（可直接 TTS）。

【產品ID】`{bundle["slug"]}`
【輸出硬】只輸出可直接 TTS 的口播行。禁 markdown 圍欄、禁前言、禁「結構／解說」、禁分鏡、禁品牌報幕。
**禁** `#` 註解行；**禁** `聽眾＝`／`目標時長`／`橫板長片`／`匯報｜` 等產線詞入檔。
每行一段意群（純口播）；**禁**行首 [DA][CO][AD][TR][DE][$$]；**禁**行末 |毫秒；段間停頓由 TTS 設定。
口播 **＞180 秒**（匯報長片｜非 Shorts）；**不要求**肖像／top10。結構＝階段章（前情→結果與依據→意義／跟家庭關→可選卡一下）＋收束「記住這兩件」。
**禁**按日週記、**禁**`# 結構：基本公式`、**禁**快訊 Shorts 短稿骨架。
**絕對禁新聞腔（硬）：** 禁市場關注／據了解／引發熱議／將持續關注／官方表示／本台腔；像熟人念備忘，不播新聞甫条（`BANNED_WORDS.md` §J）。
專名華語一枚＋〔〕：例〔阿爾諾〕〔LVMH〕；禁「貝佐斯 Bezos」中英疊。

【事實硬｜禁造假】只許用下方選題已鎖定事實（刀／brief／hooks）。
可用 Google Search **核對**已列數字／日期；**禁**新增未在選題包內的調查／醜聞／對話／假現場。
數字打架 → 採主流報導並在稿內只用一組口徑。

【本集選題包】
- studio_title: {bundle["studio_title"]}
- library_slug: {bundle["library_slug"]}
- knife_summary: {bundle["knife_summary"]}
- topic_brief: {bundle["topic_brief"]}
- vs_public: {bundle["vs_public"]}
- risks: {bundle["risks"]}
- hooks:
{hooks_txt or "- （無）"}

## topic/CURRENT.md
{bundle["topic_current"] or "（薄／無｜以選題包為準）"}

## 寫文稿門牌（正本摘錄）
{write_prompt}

## 禁詞掛點
{banned_prompt}

## BANNED_WORDS（摘錄）
{banned_words}

任務：依匯報階段章寫本集 `narration_v2_hormone` 正文；只輸出講稿行。
"""


def postprocess_narration(text: str) -> str:
    from narration_format import normalize_narration_text  # noqa: WPS433

    body = _strip_fence(text or "")
    lines: list[str] = []
    for ln in body.splitlines():
        s = ln.strip()
        if not s:
            continue
        if s.startswith("結構：") or s.startswith("【結構"):
            continue
        if s.startswith("# 結構：基本公式"):
            continue
        lines.append(ln.rstrip())
    out = normalize_narration_text("\n".join(lines))
    if len(out) < 80:
        raise ValueError(f"narration too short: {out[:80]!r}")
    return out


def emit_narration(slug: str) -> None:
    env = os.environ.copy()
    env["OUT_ROOT"] = str(_OUT)
    cmd = [
        sys.executable,
        str(_PKG / "ai_stage_emit.py"),
        "--stage",
        "narration",
        "--slug",
        slug,
        "--note",
        "vertex_narration｜文稿寫完",
    ]
    r = subprocess.run(cmd, cwd=str(_OUT), env=env, capture_output=True, text=True)
    sys.stdout.write(r.stdout or "")
    sys.stderr.write(r.stderr or "")
    if r.returncode != 0:
        raise RuntimeError(f"ai_stage_emit exit {r.returncode}")


def main() -> int:
    ap = argparse.ArgumentParser(description="匯報寫稿｜Vertex 直連")
    ap.add_argument("--slug", required=True, help="產品ID＝goods/week/<slug>")
    ap.add_argument(
        "--emit",
        action="store_true",
        help="寫入講稿後 ai_stage_emit --stage narration",
    )
    ap.add_argument(
        "--no-search",
        action="store_true",
        help="（預留）仍走 grounding 客戶端；提示已禁造假",
    )
    ap.add_argument("--print", dest="do_print", action="store_true")
    args = ap.parse_args()
    _ = args.no_search

    cfg = load_vertex_config()
    bundle = load_topic_bundle(args.slug)
    prompt = build_prompt(bundle)

    print(
        f"START flash_vertex_narration slug={bundle['slug']} "
        f"model={cfg['model']} project={cfg['project']}",
        flush=True,
    )
    raw = generate_with_search(prompt, model=cfg["model"], temperature=0.35)
    answer = raw.get("answer") or ""

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = _OUT / "runs" / "vertex_narration" / ts
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "prompt_sent.txt").write_text(prompt, encoding="utf-8")
    (dest / "raw_answer.txt").write_text(answer, encoding="utf-8")
    (dest / "citations.json").write_text(
        json.dumps(raw.get("citations") or [], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    try:
        narration = postprocess_narration(answer)
    except ValueError as err:
        print(f"PARSE_FAIL: {err}", file=sys.stderr)
        print(f"Wrote raw → {dest}", file=sys.stderr)
        return 1

    audio = bundle["goods"] / "audio"
    audio.mkdir(parents=True, exist_ok=True)
    target = audio / "narration_v2_hormone.txt"
    from goods_write_archive import write_text as goods_write_text  # noqa: WPS433

    goods_write_text(target, narration)
    try:
        from flash_week_title_desc import refresh_title_desc_draft  # noqa: WPS433

        refresh_title_desc_draft(bundle["slug"], reason="vertex_narration")
    except Exception as exc:  # noqa: BLE001
        print(f"WARN title_desc_draft vertex_narration: {exc}", flush=True)
    (dest / "narration_v2_hormone.txt").write_text(narration, encoding="utf-8")
    (dest / "meta.json").write_text(
        json.dumps(
            {
                "slug": bundle["slug"],
                "studio_title": bundle["studio_title"],
                "model": raw.get("model"),
                "project": raw.get("project"),
                "chars": len(narration),
                "lines": len(narration.splitlines()),
                "target": str(target.relative_to(_OUT)),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    summary = {
        "slug": bundle["slug"],
        "out": str(dest),
        "target": str(target.relative_to(_OUT)),
        "chars": len(narration),
        "lines": len(narration.splitlines()),
    }
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    if args.do_print:
        print(narration)

    if args.emit:
        try:
            emit_narration(bundle["slug"])
            print(
                json.dumps({"emitted": True, "slug": bundle["slug"]}, ensure_ascii=False),
                flush=True,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"EMIT_FAIL: {exc}", file=sys.stderr)
            return 4
    else:
        print("NOTE: 已寫講稿｜加 --emit 才 ai_stage_emit", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
