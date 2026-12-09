#!/usr/bin/env python3
"""匯報 P05 分鏡｜Vertex Gemini（A2 整檔 only｜不經 Cursor SDK）。

硬流程：
  1) 本工人＝只寫 **一份** memo ＋ **一份** compose（全集各鏡都在這兩檔）
  2) 拆鏡＝另工 `flash_shot_pieces.py --export` → deliver/shot_pieces/shot_NN/{memo,compose,…}
     （由 flash_write_ai_run --stage storyboard 連做；本腳本不代跑）

用法：
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_vertex_storyboard.py \\
    --slug <產品ID>

前置：goods/week/<slug>/ 已有 topic＋講稿。
寫入：deliver/storyboard_memo_v14.md ＋ storyboard_compose.v1.json（覆寫前 archive）
副本：runs/vertex_storyboard/<ts>/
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

PROMPT_MAX = 12000
NARR_MAX = 24000
TOPIC_MAX = 8000
_FILE_HEAD = re.compile(r"^##\s+FILE:\s+`([^`]+)`\s*$", re.M)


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


def load_episode(slug: str) -> dict[str, Any]:
    from flash_manifest import get_item  # noqa: WPS433

    slug = (slug or "").strip()
    if not slug:
        sys.exit("MISS_SLUG")
    goods = _OUT / "goods" / "week" / slug
    if not goods.is_dir():
        sys.exit(f"MISS_GOODS: {goods}")

    narr = goods / "audio" / "narration_v2_hormone.txt"
    if not narr.is_file() or narr.stat().st_size < 40:
        sys.exit(f"MISS_NARRATION: {narr}（先完成寫稿）")
    topic_p = goods / "topic" / "CURRENT.md"
    if not topic_p.is_file() or topic_p.stat().st_size < 20:
        sys.exit(f"MISS_TOPIC: {topic_p}（先完成選題）")

    it = get_item(slug) or {}
    pl = ((it.get("lifecycle") or {}).get("topic_payload") or {})
    if not isinstance(pl, dict):
        pl = {}
    port = it.get("portrait") if isinstance(it.get("portrait"), dict) else {}
    lib = ""
    lib_txt = goods / "assets" / "portrait_library_slug.txt"
    if lib_txt.is_file():
        try:
            lib = lib_txt.read_text(encoding="utf-8").strip().splitlines()[0].strip()
        except (OSError, IndexError):
            lib = ""
    if not lib:
        lib = str(pl.get("library_slug") or port.get("library_slug") or "").strip()

    return {
        "slug": slug,
        "goods": goods,
        "studio_title": str(pl.get("studio_title") or it.get("title") or "").strip(),
        "library_slug": lib,
        "knife_summary": str(pl.get("knife_summary") or "").strip(),
        "topic_brief": str(pl.get("topic_brief") or "").strip(),
        "topic_current": _read_bounded(topic_p, TOPIC_MAX),
        "narration": _read_bounded(narr, NARR_MAX),
    }


def build_prompt(bundle: dict[str, Any]) -> str:
    prompts = _PKG / "prompts"
    notice = _read_bounded(prompts / "P05_分鏡外AI告示.md", 6000)
    redo = _read_bounded(prompts / "分鏡外AI再製prompt.md", PROMPT_MAX)
    memo_rules = _read_bounded(prompts / "分鏡memo寫作規範.md", 6000)
    sb = _read_bounded(prompts / "分鏡prompt.md", PROMPT_MAX)
    layout = _read_bounded(prompts / "short畫面佈局prompt.md", 4000)
    axis = _read_bounded(prompts / "分鏡合成機械軸.md", 6000)
    slug = bundle["slug"]
    title = bundle["studio_title"] or slug
    lib = bundle["library_slug"] or "（未掛）"

    return f"""你是「國際視野匯報」P05 分鏡工人。任務＝**A2 整檔**：所有鏡寫進 **一個 memo** ＋ **一個 compose**（成對）。

【產品ID】`{slug}`
【大標】{title}
【規格】橫板 16:9 匯報**長片**（口播＞180s｜非 Shorts）；**不要求**肖像庫／`library_slug`（現值＝`{lib}`｜可空）

【輸出硬｜只准兩段 FILE｜禁每鏡件包】
- **准**：整檔 `storyboard_memo_v14.md`（內含多個 `## 分鏡 N`）＋整檔 `storyboard_compose.v1.json`（`shots[]` 含全部鏡）
- **禁**：`shot_NN/memo.md`、`shot_NN/compose.json`、逐鏡四件、目錄樹交件
- 本機工人之後會用 `flash_shot_pieces --export` 拆成每鏡 memo／compose；你**不要**自己拆。

用下列標記；每段後面接一個 markdown／json 圍欄。禁前言、禁解說、禁只交半套。

## FILE: `goods/week/{slug}/deliver/storyboard_memo_v14.md`
```markdown
（完整 storyboard_memo_v14｜各 ## 分鏡 N｜OpenArt Prompt 含要畫的肖像／圖表／數字｜禁 RES 疊層軸）
```

## FILE: `goods/week/{slug}/deliver/storyboard_compose.v1.json`
```json
（完整 storyboard_compose/v1｜canvas 1920×1080 bg #F6F3EC｜resources／layers **只准 SHOT-*-PLATE**）
```

【結構硬】
- 依講稿切 **6～8 鏡**（階段章；禁按日七鏡週記）；全部寫進上述兩檔。
- **一鏡＝自洽小電影**：圖層 2 每鏡從 `00:00` 起；JSON 各 shot 的 `layers[].in.at` 同本鏡零點。
- memo 與 compose **鏡數／鏡名／rid／xywh 對齊**。
- **compose 禁 RES／URI 疊圖（硬）：** OpenArt 無法把外部 URI 合進生圖；`resources`／`layers[].rid` **只准** `SHOT-NN-PLATE`（`kind=openart_plate`）。肖像／logo／圖表／數字 → **寫進 OpenArt Prompt 畫進 plate**。
- 新稿 PLATE：`x=0 y=0 w=1920 h=1080`；每鏡 layers **恰一筆** plate。
- 禁 JSON：`RES-*`、`commons` URI、`duration_sec`、`global_in`、`global_out`、全片秒當 `in.at`。
- 禁 Shorts 短稿思維；橫板 16:9 匯報長片。
- slug 字串必須＝`{slug}`（一字不差）。

【本集選題】
- knife: {bundle["knife_summary"]}
- brief: {bundle["topic_brief"]}

## topic/CURRENT.md
{bundle["topic_current"]}

## narration_v2_hormone.txt
{bundle["narration"]}

## P05 告示（摘錄）
{notice}

## 分鏡外AI再製（摘錄）
{redo}

## memo 寫作規範（摘錄）
{memo_rules}

## 分鏡prompt（摘錄）
{sb}

## 畫面佈局（摘錄）
{layout}

## 合成機械軸（摘錄）
{axis}

任務：只輸出上述 **兩個** FILE 段（一整份 memo＋一整份 compose）；勿逐鏡拆檔、勿生圖、勿 ffmpeg、勿 OpenArt CLI。
"""


def parse_file_sections(text: str) -> dict[str, str]:
    """解析 ## FILE: `…` + fenced body。"""
    raw = text or ""
    lines = raw.splitlines()
    out: dict[str, str] = {}
    i = 0
    while i < len(lines):
        m = re.match(r"^##\s+FILE:\s+`([^`]+)`\s*$", lines[i])
        if not m:
            i += 1
            continue
        path = m.group(1).strip()
        i += 1
        while i < len(lines) and not lines[i].strip():
            i += 1
        if i >= len(lines) or not lines[i].startswith("```"):
            continue
        i += 1
        body: list[str] = []
        while i < len(lines) and not lines[i].startswith("```"):
            body.append(lines[i])
            i += 1
        if i < len(lines):
            i += 1
        out[path] = "\n".join(body).strip() + "\n"
    return out


def _pick_memo_compose(
    sections: dict[str, str], *, slug: str
) -> tuple[str, str]:
    memo = ""
    compose = ""
    want_memo = f"goods/week/{slug}/deliver/storyboard_memo_v14.md"
    want_compose = f"goods/week/{slug}/deliver/storyboard_compose.v1.json"
    for path, body in sections.items():
        p = path.replace("\\", "/")
        if p.endswith("storyboard_memo_v14.md") or p == want_memo:
            memo = body
        elif p.endswith("storyboard_compose.v1.json") or p == want_compose:
            compose = body
        elif p.endswith(".md") and "memo" in p.lower() and not memo:
            memo = body
        elif p.endswith(".json") and "compose" in p.lower() and not compose:
            compose = body
    if not memo or not compose:
        raise ValueError("missing memo and/or compose FILE sections")
    return memo, compose


def _fallback_two_fences(answer: str) -> tuple[str, str]:
    fences = re.findall(r"```(?:markdown|md|json)?\s*\n([\s\S]*?)```", answer or "")
    if len(fences) < 2:
        raise ValueError(f"need ≥2 fenced blocks, got {len(fences)}")
    a, b = fences[0].strip() + "\n", fences[1].strip() + "\n"
    if a.lstrip().startswith("{") and not b.lstrip().startswith("{"):
        return b, a
    if b.lstrip().startswith("{") and not a.lstrip().startswith("{"):
        return a, b
    if a.lstrip().startswith("{"):
        return b, a
    raise ValueError("cannot tell memo vs compose from fences")


def _is_plate_rid(rid: str) -> bool:
    r = (rid or "").strip().upper()
    return bool(re.match(r"^SHOT-\d+-PLATE$", r))


def validate_compose(raw: str, *, slug: str) -> dict[str, Any]:
    """Plate-only：廢 RES／URI 疊層（OpenArt 無法合外部 resource）。"""
    data = json.loads(_strip_fence(raw))
    if not isinstance(data, dict):
        raise ValueError("compose root must be object")
    data["slug"] = slug
    data.setdefault("schema", "worldlens.storyboard_compose/v1")
    shots = data.get("shots")
    if not isinstance(shots, list) or len(shots) < 2:
        raise ValueError("compose.shots need ≥2 shots")

    resources_in = data.get("resources")
    if not isinstance(resources_in, dict):
        resources_in = {}
    resources: dict[str, Any] = {}
    for rid, meta in resources_in.items():
        if not _is_plate_rid(str(rid)):
            continue
        if isinstance(meta, dict):
            meta = dict(meta)
            meta["kind"] = "openart_plate"
        resources[str(rid).strip()] = meta
    if not resources:
        raise ValueError("compose.resources need ≥1 SHOT-*-PLATE (RES banned)")

    for shot in shots:
        if not isinstance(shot, dict):
            continue
        layers = shot.get("layers")
        if not isinstance(layers, list):
            raise ValueError(f"shot {shot.get('id')} layers missing")
        kept = [L for L in layers if isinstance(L, dict) and _is_plate_rid(str(L.get("rid") or ""))]
        if not kept:
            raise ValueError(
                f"shot {shot.get('id')} needs SHOT-*-PLATE layer (RES overlays banned)"
            )
        shot["layers"] = kept
        for L in kept:
            rid = str(L.get("rid") or "").strip()
            if rid not in resources:
                resources[rid] = {
                    "kind": "openart_plate",
                    "title": rid,
                    "uri": "",
                }
    data["resources"] = resources
    return data


def validate_memo(text: str) -> str:
    body = (text or "").strip() + "\n"
    if len(body) < 200:
        raise ValueError("memo too short")
    if "## 分鏡" not in body and "## 分镜" not in body:
        raise ValueError("memo missing ## 分鏡 sections")
    return body


def main() -> int:
    ap = argparse.ArgumentParser(
        description="匯報 P05｜Vertex A2 整檔 memo＋compose（拆鏡另工 flash_shot_pieces --export）"
    )
    ap.add_argument("--slug", required=True)
    ap.add_argument("--print", dest="do_print", action="store_true")
    args = ap.parse_args()

    cfg = load_vertex_config()
    bundle = load_episode(args.slug)
    prompt = build_prompt(bundle)

    print(
        f"START flash_vertex_storyboard slug={bundle['slug']} "
        f"model={cfg['model']} project={cfg['project']}",
        flush=True,
    )
    raw = generate_with_search(prompt, model=cfg["model"], temperature=0.35)
    answer = raw.get("answer") or ""

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = _OUT / "runs" / "vertex_storyboard" / ts
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "prompt_sent.txt").write_text(prompt, encoding="utf-8")
    (dest / "raw_answer.txt").write_text(answer, encoding="utf-8")
    (dest / "citations.json").write_text(
        json.dumps(raw.get("citations") or [], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    try:
        sections = parse_file_sections(answer)
        try:
            memo_txt, compose_txt = _pick_memo_compose(sections, slug=bundle["slug"])
        except ValueError:
            memo_txt, compose_txt = _fallback_two_fences(answer)
        memo_txt = validate_memo(memo_txt)
        compose_obj = validate_compose(compose_txt, slug=bundle["slug"])
        compose_txt = json.dumps(compose_obj, ensure_ascii=False, indent=2) + "\n"
    except (ValueError, json.JSONDecodeError) as err:
        print(f"PARSE_FAIL: {err}", file=sys.stderr)
        print(f"Wrote raw → {dest}", file=sys.stderr)
        return 1

    deliver = bundle["goods"] / "deliver"
    deliver.mkdir(parents=True, exist_ok=True)
    memo_path = deliver / "storyboard_memo_v14.md"
    compose_path = deliver / "storyboard_compose.v1.json"

    from goods_write_archive import write_text as goods_write_text  # noqa: WPS433

    goods_write_text(memo_path, memo_txt, note="vertex_storyboard")
    goods_write_text(compose_path, compose_txt, note="vertex_storyboard")
    (dest / "storyboard_memo_v14.md").write_text(memo_txt, encoding="utf-8")
    (dest / "storyboard_compose.v1.json").write_text(compose_txt, encoding="utf-8")
    (dest / "meta.json").write_text(
        json.dumps(
            {
                "slug": bundle["slug"],
                "model": raw.get("model"),
                "project": raw.get("project"),
                "memo_chars": len(memo_txt),
                "shots": len(compose_obj.get("shots") or []),
                "memo_rel": str(memo_path.relative_to(_OUT)),
                "compose_rel": str(compose_path.relative_to(_OUT)),
                "next": "flash_shot_pieces.py --export",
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
        "memo": str(memo_path.relative_to(_OUT)),
        "compose": str(compose_path.relative_to(_OUT)),
        "shots": len(compose_obj.get("shots") or []),
        "next": (
            f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_shot_pieces.py '
            f"--slug {bundle['slug']} --export"
        ),
    }
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    if args.do_print:
        print(memo_txt[:500])
    print(
        "NOTE: A2 整檔已寫｜拆每鏡 memo/compose＝flash_shot_pieces --export",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
