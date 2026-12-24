#!/usr/bin/env python3
"""P04 故事全景｜Vertex 寫入 story_panorama.v1.json（同鏈 K03／P05）。

  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_vertex_panorama.py \\
    --slug <產品ID>
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

_PKG = Path(__file__).resolve().parents[1]
_OUT = (
    Path(os.environ["OUT_ROOT"]).resolve()
    if (os.environ.get("OUT_ROOT") or "").strip()
    else _PKG.parents[2]
)
sys.path.insert(0, str(_PKG))

from vertex_client import generate_text, load_vertex_config  # noqa: E402


def _read_bounded(path: Path, limit: int) -> str:
    if not path.is_file():
        return ""
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n\n…(truncated {len(text) - limit} chars)"


def build_prompt(*, slug: str, topic_md: str, narration: str) -> str:
    gate = _read_bounded(_PKG / "prompts" / "故事全景腦圖prompt.md", 6000)
    ai = _read_bounded(_PKG / "prompts" / "故事全景AI寫入prompt.md", 8000)
    return f"""你是匯報長片 P04 工人。任務＝依選題與**全文講稿**產出「聽完整集後腦內總圖」邏輯腦圖 JSON。
產品ID＝`{slug}`

{ai}

## 門牌（摘錄）
{gate}

## topic/CURRENT.md
{topic_md or "（無）"}

## 講稿全文
{narration or "（無｜應先 K03）"}

【輸出硬】只輸出一個 JSON 物件（可用 ```json 圍欄）。禁解說文字。
"""


def main() -> int:
    ap = argparse.ArgumentParser(description="P04 全景腦圖｜Vertex")
    ap.add_argument("--slug", required=True)
    args = ap.parse_args()
    slug = args.slug.strip()
    goods = _OUT / "goods" / "week" / slug
    if not goods.is_dir():
        print(f"MISS_GOODS: {goods}", file=sys.stderr)
        return 2
    try:
        from make_yt_video import find_narration  # noqa: WPS433

        narr_p = find_narration(goods)
    except Exception:  # noqa: BLE001
        narr_p = goods / "audio" / "narration_v2_hormone.txt"
    if not narr_p or not narr_p.is_file() or narr_p.stat().st_size < 80:
        print(f"MISS_NARRATION: {goods}/audio/…", file=sys.stderr)
        return 3
    topic_md = _read_bounded(goods / "topic" / "CURRENT.md", 10000)
    narration = _read_bounded(narr_p, 22000)
    prompt = build_prompt(slug=slug, topic_md=topic_md, narration=narration)
    cfg = load_vertex_config()
    print(
        f"START flash_vertex_panorama slug={slug} model={cfg['model']}",
        flush=True,
    )
    raw = generate_text(prompt, temperature=0.2)
    answer = raw.get("answer") or ""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = _OUT / "runs" / "vertex_panorama" / ts
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "prompt_sent.txt").write_text(prompt, encoding="utf-8")
    (dest / "raw_answer.txt").write_text(answer, encoding="utf-8")
    try:
        from story_panorama import ingest_ai_json, parse_ai_json  # noqa: WPS433

        doc = parse_ai_json(answer)
        norm = ingest_ai_json(goods, doc)
    except Exception as err:  # noqa: BLE001
        print(f"PARSE_FAIL: {err}", file=sys.stderr)
        print(f"Wrote raw → {dest}", file=sys.stderr)
        return 1
    summary = {
        "slug": slug,
        "out": str(dest),
        "nodes": len(norm.get("nodes") or []),
        "logic_weight": norm.get("logic_weight"),
        "target": f"goods/week/{slug}/deliver/story_panorama.v1.json",
    }
    (dest / "meta.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())