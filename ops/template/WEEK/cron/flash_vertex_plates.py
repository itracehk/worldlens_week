#!/usr/bin/env python3
"""匯報｜Vertex 產 plate_layout → Pillow 渲 plate.png（禁 Cursor SDK｜禁 OpenArt）。

硬：
  - AI 只產結構化 JSON（標題／①②③／圖表項）
  - 像素＝本機 `week_plate_layout.py`（繁中可讀、$0 重渲）
  - 寫入 `deliver/shot_pieces/shot_NN/plate_layout.v1.json` ＋ `plate.png`

用法：
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_vertex_plates.py --slug <產品ID>
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_vertex_plates.py --demo
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_vertex_plates.py --sample
      # 燒 1 次 Vertex 產示範 layout 並渲到 runs/vertex_plates/
"""
from __future__ import annotations

import argparse
import json
import os
import re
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
from week_plate_layout import (  # noqa: E402
    SCHEMA,
    demo_layout,
    normalize_layout,
    save_plate,
)

_SHOT_HEAD = re.compile(r"^##\s*分鏡\s*(\d+)\s*[｜|]", re.M)


def _strip_fence(text: str) -> str:
    t = (text or "").strip()
    if t.startswith("```"):
        lines = t.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        t = "\n".join(lines).strip()
    return t


def _parse_json(raw: str) -> dict[str, Any]:
    t = _strip_fence(raw)
    try:
        data = json.loads(t)
    except json.JSONDecodeError:
        m = re.search(r"\{[\s\S]*\}", t)
        if not m:
            raise
        data = json.loads(m.group(0))
    if not isinstance(data, dict):
        raise ValueError("root must be object")
    return data


def _shot_ids_from_memo(memo: str) -> list[int]:
    ids = [int(m.group(1)) for m in _SHOT_HEAD.finditer(memo or "")]
    return sorted(set(ids)) or list(range(1, 7))


def _memo_chunk(memo: str, shot_id: int) -> str:
    pat = re.compile(
        rf"(^##\s*分鏡\s*{shot_id}\s*[｜|][\s\S]*?)(?=^##\s*分鏡\s*\d+\s*[｜|]|\Z)",
        re.M,
    )
    m = pat.search(memo or "")
    return (m.group(1).strip() if m else "")[:4000]


def build_prompt(*, slug: str, title: str, memo: str, shot_ids: list[int]) -> str:
    chunks = []
    for sid in shot_ids:
        body = _memo_chunk(memo, sid) or f"（分鏡 {sid}｜依講稿階段自擬標題與三要點）"
        chunks.append(f"### 分鏡 {sid}\n{body}")
    shots_block = "\n\n".join(chunks)
    return f"""你是「國際視野匯報」plate 佈局工人。任務＝為每鏡產出 **可程式繪字** 的 layout JSON（**不要**畫圖、不要 markdown）。

【產品】slug=`{slug}`｜大標={title}
【規格】橫板 1920×1080｜口播長片＞180s｜plate-only｜**禁** OpenArt／RES
【輸出硬】只輸出一個 JSON 物件，禁圍欄外解說。

形狀：
{{
  "schema": "worldlens.plate_layout_bundle/v1",
  "slug": "{slug}",
  "shots": [
    {{
      "id": 1,
      "name": "段名",
      "title": "超短大標（≤18字）",
      "bullets": ["①…", "②…", "③…"],
      "chart": {{
        "kind": "bars",
        "items": [
          {{"label": "節點短名", "value": 0.0到1.0, "note": "可選短註"}}
        ]
      }},
      "footer": "階段進度 …"
    }}
  ]
}}

硬規則：
- shots[] 必須含 id＝{shot_ids}（每個一筆，不少不多）。
- title／bullets 必繁中、可掃讀；bullets 恰 3 條，以 ①②③ 開頭。
- chart.kind ∈ bars｜steps｜two_col｜none；bars／steps 建議 3～5 items。
- value 僅 0～1（相對強度／進度），禁臆造精確股價除非 memo 有寫。
- 禁肖像庫、禁 URI、禁「請生圖」描述。

## 各鏡 memo 摘錄
{shots_block}
"""


def validate_bundle(data: dict[str, Any], *, slug: str, shot_ids: list[int]) -> list[dict[str, Any]]:
    shots_in = data.get("shots")
    if not isinstance(shots_in, list) or not shots_in:
        raise ValueError("shots empty")
    by_id: dict[int, dict[str, Any]] = {}
    for sh in shots_in:
        if not isinstance(sh, dict):
            continue
        sid = int(sh.get("id") or 0)
        if sid <= 0:
            continue
        lay = normalize_layout(sh)
        lay["id"] = sid
        by_id[sid] = lay
    out: list[dict[str, Any]] = []
    for sid in shot_ids:
        if sid not in by_id:
            raise ValueError(f"missing shot id={sid}")
        out.append(by_id[sid])
    return out


def write_shot_outputs(slug: str, layouts: list[dict[str, Any]]) -> list[str]:
    from goods_write_archive import write_text  # noqa: WPS433
    from flash_shot_pieces import piece_dir  # noqa: WPS433

    run = _OUT / "goods" / "week" / slug
    lines: list[str] = []
    for lay in layouts:
        sid = int(lay.get("id") or 0)
        d = piece_dir(run, sid)
        d.mkdir(parents=True, exist_ok=True)
        layout_p = d / "plate_layout.v1.json"
        plate_p = d / "plate.png"
        write_text(
            layout_p,
            json.dumps(lay, ensure_ascii=False, indent=2) + "\n",
            note=f"vertex_plate layout {sid:02d}",
        )
        save_plate(lay, plate_p)
        lines.append(f"OK shot_{sid:02d} layout+plate → {d.relative_to(_OUT)}")
    return lines


def run_demo() -> int:
    dest = _OUT / "runs" / "vertex_plates" / "demo"
    dest.mkdir(parents=True, exist_ok=True)
    lay = demo_layout()
    layout_p = dest / "plate_layout.v1.json"
    plate_p = dest / "plate.png"
    layout_p.write_text(json.dumps(lay, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    save_plate(lay, plate_p)
    print(f"OK demo layout → {layout_p}", flush=True)
    print(f"OK demo plate → {plate_p}", flush=True)
    return 0


def run_sample() -> int:
    """燒 1 次 Vertex，驗證 layout JSON → plate（不寫 goods）。"""
    cfg = load_vertex_config()
    prompt = build_prompt(
        slug="sample-plate",
        title="示範｜長片資訊圖",
        memo=(
            "## 分鏡 1｜開場｜雙軌定案（00:00 – 00:34）\n"
            "- **對應講稿**：董事會裁示落地，繼承協議落槌。\n"
            "- **AI 視覺生成 Prompt**：雙軌定案總覽資訊圖\n"
        ),
        shot_ids=[1],
    )
    print(
        f"START flash_vertex_plates --sample model={cfg['model']} project={cfg['project']}",
        flush=True,
    )
    raw = generate_with_search(prompt, model=cfg["model"], temperature=0.2)
    answer = raw.get("answer") or ""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = _OUT / "runs" / "vertex_plates" / ts
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "prompt_sent.txt").write_text(prompt, encoding="utf-8")
    (dest / "raw_answer.txt").write_text(answer, encoding="utf-8")
    try:
        data = _parse_json(answer)
        layouts = validate_bundle(data, slug="sample-plate", shot_ids=[1])
    except (ValueError, json.JSONDecodeError) as err:
        print(f"PARSE_FAIL: {err}", file=sys.stderr)
        print(f"Wrote raw → {dest}", file=sys.stderr)
        return 1
    lay = layouts[0]
    layout_p = dest / "plate_layout.v1.json"
    plate_p = dest / "plate.png"
    layout_p.write_text(json.dumps(lay, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    save_plate(lay, plate_p)
    print(f"OK sample layout → {layout_p}", flush=True)
    print(f"OK sample plate → {plate_p}", flush=True)
    return 0


def run_slug(slug: str, *, shot: int | None = None) -> int:
    from flash_manifest import get_item  # noqa: WPS433

    slug = (slug or "").strip()
    goods = _OUT / "goods" / "week" / slug
    memo_p = goods / "deliver" / "storyboard_memo_v14.md"
    if not goods.is_dir():
        print(f"MISS_GOODS: {goods}", file=sys.stderr)
        return 2
    if not memo_p.is_file() or memo_p.stat().st_size < 80:
        print(f"MISS_MEMO: {memo_p}（先 P05 memo）", file=sys.stderr)
        return 2
    memo = memo_p.read_text(encoding="utf-8", errors="replace")
    shot_ids = _shot_ids_from_memo(memo)
    compose_p = goods / "deliver" / "storyboard_compose.v1.json"
    if compose_p.is_file():
        try:
            doc = json.loads(compose_p.read_text(encoding="utf-8"))
            ids = [
                int(s.get("id") or 0)
                for s in (doc.get("shots") or [])
                if isinstance(s, dict) and int(s.get("id") or 0) > 0
            ]
            if ids:
                shot_ids = sorted(set(ids))
        except (json.JSONDecodeError, OSError, TypeError, ValueError):
            pass
    if shot is not None and int(shot) > 0:
        sid = int(shot)
        if sid not in shot_ids:
            shot_ids = [sid]
        else:
            shot_ids = [sid]

    it = get_item(slug) or {}
    pl = ((it.get("lifecycle") or {}).get("topic_payload") or {})
    title = str((pl.get("studio_title") if isinstance(pl, dict) else "") or slug)

    cfg = load_vertex_config()
    prompt = build_prompt(slug=slug, title=title, memo=memo, shot_ids=shot_ids)
    print(
        f"START flash_vertex_plates slug={slug} shots={shot_ids} "
        f"model={cfg['model']} project={cfg['project']}",
        flush=True,
    )
    raw = generate_with_search(prompt, model=cfg["model"], temperature=0.25)
    answer = raw.get("answer") or ""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = _OUT / "runs" / "vertex_plates" / ts
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "prompt_sent.txt").write_text(prompt, encoding="utf-8")
    (dest / "raw_answer.txt").write_text(answer, encoding="utf-8")
    try:
        data = _parse_json(answer)
        layouts = validate_bundle(data, slug=slug, shot_ids=shot_ids)
    except (ValueError, json.JSONDecodeError) as err:
        print(f"PARSE_FAIL: {err}", file=sys.stderr)
        print(f"Wrote raw → {dest}", file=sys.stderr)
        return 1

    (dest / "layouts.json").write_text(
        json.dumps({"schema": "worldlens.plate_layout_bundle/v1", "slug": slug, "shots": layouts},
                   ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )
    for line in write_shot_outputs(slug, layouts):
        print(line, flush=True)
    print(f"OK vertex_plates → {dest}", flush=True)
    print(f"schema={SCHEMA} engine=pillow＋vertex_text（no cursor-sdk｜no openart）", flush=True)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Vertex layout JSON → Pillow plate.png（禁 Cursor SDK／OpenArt）"
    )
    ap.add_argument("--slug", default="")
    ap.add_argument("--shot", type=int, default=0, help="只做一鏡（Maker 逐鏡）")
    ap.add_argument("--demo", action="store_true", help="本機示範 layout＋plate（不燒 Vertex）")
    ap.add_argument("--sample", action="store_true", help="燒 1 次 Vertex 驗證（寫 runs/）")
    args = ap.parse_args()
    if args.demo:
        return run_demo()
    if args.sample:
        return run_sample()
    if not (args.slug or "").strip():
        print("MISS｜--slug 或 --demo／--sample", file=sys.stderr)
        return 2
    shot = int(args.shot) if args.shot and int(args.shot) > 0 else None
    return run_slug(args.slug.strip(), shot=shot)


if __name__ == "__main__":
    raise SystemExit(main())
