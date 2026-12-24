#!/usr/bin/env python3
"""匯報選題｜Vertex Gemini + Google Search（本庫直連｜不經 Cursor SDK）。

用法：
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_vertex_topic.py
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_vertex_topic.py --register

憑證＝ops/secrets/vertex（同 vertex_client）。
草稿寫 `runs/vertex_topic/<ts>/`；`--register` 才入庫＋ai_stage_emit。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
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

PROMPT_MAX = 24000
NEAR_MAX = 120
TOPICS_CHAR_MAX = 48000

JSON_SCHEMA_HINT = """{
  "skip": false,
  "skip_reason": "",
  "studio_title": "信息密一行：誰+本階已落槌結果+可選數字/法院/表決（禁頻道名、禁日期、禁空雙拍）",
  "library_slug": "",
  "gate_check": "門檻自檢｜①過｜②過｜③過｜④過｜⑥過（階段收束一句）",
  "vs_public": "近窗比刀一句｜可過／換皮硬排除／擦邊",
  "knife_summary": "刀一句（階段結果＋來源日）",
  "topic_brief": "人物／階段／來源多行摘要",
  "hooks": ["可選雙拍鉤"],
  "risks": "可選風險一句",
  "sources": [{"title": "來源標題", "uri": "https://..."}]
}"""


def _read_bounded(path: Path, limit: int) -> str:
    if not path.is_file():
        return ""
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n\n…(truncated {len(text) - limit} chars)"


def _strip_markdown_fence(text: str) -> str:
    t = text.strip()
    if not t.startswith("```"):
        return t
    lines = t.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def parse_json_object(text: str) -> dict[str, Any]:
    raw = _strip_markdown_fence(text or "")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        m = re.search(r"\{[\s\S]*\}", raw)
        if not m:
            raise ValueError(f"invalid JSON: {raw[:400]!r}")
        data = json.loads(m.group(0))
    if not isinstance(data, dict):
        raise ValueError("JSON root must be object")
    return data


def _parse_ts(raw: Any) -> datetime | None:
    if not raw or not str(raw).strip():
        return None
    s = str(raw).strip().replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        return None


def build_near_topics_text(*, days: int = 21) -> str:
    """從 WEEK_CATALOG 鏡像組近題比刀清單（不掃 goods/）。"""
    from flash_manifest import effective_youtube, load_catalog  # noqa: WPS433
    from topic_vs_public import item_counts_as_public, item_library_slug  # noqa: WPS433

    cat = load_catalog()
    items = cat.get("items") if isinstance(cat.get("items"), dict) else {}
    cut = datetime.now(timezone.utc) - timedelta(days=max(1, days))
    rows: list[tuple[datetime, str]] = []
    for slug, it in items.items():
        if not isinstance(it, dict):
            continue
        lib = item_library_slug(it) or "—"
        title = ""
        kind = "wip"
        if item_counts_as_public(it):
            kind = "public"
            eff = effective_youtube(it)
            title = str(eff.get("title") or it.get("title") or slug).strip()
            ts = _parse_ts(eff.get("published_at")) or _parse_ts(it.get("updated_at"))
        else:
            pl = ((it.get("lifecycle") or {}).get("topic_payload") or {})
            if not isinstance(pl, dict):
                pl = {}
            title = str(pl.get("studio_title") or it.get("title") or slug).strip()
            ts = _parse_ts(it.get("updated_at")) or _parse_ts(pl.get("k01_at"))
            stage = str(it.get("stage") or "").lower()
            if stage in ("skipped", "failed", "blocked"):
                continue
        if not title:
            continue
        if ts and ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        if ts and ts < cut:
            continue
        stamp = (ts or datetime.min.replace(tzinfo=timezone.utc)).isoformat()
        rows.append(
            (
                ts or datetime.min.replace(tzinfo=timezone.utc),
                f"- [{kind}] {stamp[:10]} `{lib}` {title} (`{slug}`)",
            )
        )
    rows.sort(key=lambda x: x[0], reverse=True)
    lines = [r[1] for r in rows[:NEAR_MAX]]
    body = "\n".join(lines) if lines else "（近窗無列）"
    if len(body) > TOPICS_CHAR_MAX:
        body = body[:TOPICS_CHAR_MAX] + "\n…(truncated)"
    return body


def load_context() -> dict[str, Any]:
    week = _PKG
    prompts = week / "prompts"
    top10_path = week / "TOP10_PERSON_ALLOW.json"
    top10: dict[str, Any] = {}
    if top10_path.is_file():
        top10 = json.loads(top10_path.read_text(encoding="utf-8"))
    return {
        "topic_prompt": _read_bounded(prompts / "選題prompt.md", PROMPT_MAX),
        "whitelist_prompt": _read_bounded(prompts / "白名單prompt.md", 8000),
        "common_prompt": _read_bounded(prompts / "快訊產品通路prompt.md", 8000),
        "top10": top10,
        "near_topics": build_near_topics_text(),
        "paths": {
            "topic": str(prompts / "選題prompt.md"),
            "whitelist": str(prompts / "白名單prompt.md"),
            "top10": str(top10_path),
        },
    }


def build_prompt(ctx: dict[str, Any], *, force_person: str = "") -> str:
    now = datetime.now()
    today = now.strftime("%Y-%m-%d")
    slugs = ctx["top10"].get("library_slugs") or []
    display = ctx["top10"].get("display_zh") or []
    pool_lines = []
    for i, slug in enumerate(slugs):
        zh = display[i] if i < len(display) else ""
        pool_lines.append(f"- {zh} → `{slug}`" if zh else f"- `{slug}`")
    pool = "\n".join(pool_lines) or "（白名單參考表空｜可不綁 library_slug 硬閘）"

    person_block = ""
    if force_person:
        person_block = (
            f"\n【FORCE_PERSON】必須鎖此人＝`{force_person}`；"
            "無合格階段收束 → skip:true（禁換臉）。\n"
        )

    return f"""你是華語「國際視野匯報」（橫板長片｜口播**＞180s**｜聽眾＝八卦中產）的自動選題工人。
今天日期＝{today}（僅核對新聞時效；**禁**把日期寫進 `studio_title`）。請用 Google Search 核對最近公開新聞，選剛好 1 題（或 skip）。

【輸出硬】只輸出一個 JSON 物件。禁 markdown 圍欄、禁解說、禁前言。
JSON 形狀：
{JSON_SCHEMA_HINT}

【studio_title 硬】長片標題＝信息密＋興奮想點；禁欄目字、**絕對禁新聞腔**（市場關注/據了解/引發熱議/將持續關注等）。誰＋收束＋反差或賭局或問句或數字；可長句。禁日期、禁中英疊、禁空標。
【gate_check 硬】必須整行＝`門檻自檢｜①過｜②過｜③過｜④過｜⑥過（…）`（或某格「不過／降權」）；禁只寫「是」。任格不過 → skip:true。
④＝**公開事實可核**（**廢**必掛肖像）。

【題材硬｜匯報】主軸＝帝王／豪門家族宮鬥＋可命名的**階段性結果**（董事會裁示／繼承協議／辭職復職／處分和解等）。
無階段收束 → skip。禁按日流水帳、禁把「將聽證／調查中／據傳」當主刀。
AI 算力／晶片／股價節拍：**無**階段收束 → skip（最多當背景一句）。
【主角不限 top10｜廢必肖像】`library_slug` **可空字串**；**禁**因不在舊白名單／無肖像庫就 skip。成片長片＞180s，非 Shorts。

【歷史參考表（軟｜可忽略｜不限此表）】
{pool}

【比刀】對照下方近題清單（public＋在製）；同人同軸／換皮複讀 → skip。
vs_public 須點名對到的近作大標（或寫明近窗無同人同軸）＋判決＝可過／換皮硬排除／擦邊。
{person_block}
## 白名單門牌（摘錄｜軟參考）
{ctx["whitelist_prompt"]}

## 選題門牌（摘錄）
{ctx["topic_prompt"]}

## 通路共通（摘錄）
{ctx["common_prompt"]}

## 近題清單（WEEK_CATALOG 鏡像｜比刀）
{ctx["near_topics"]}

任務：自動選題剛好 1 題；禁寫講稿。僅輸出 JSON。
"""


def render_topic_md(data: dict[str, Any], *, run_id: str) -> str:
    if data.get("skip"):
        reason = str(data.get("skip_reason") or "skipped").strip()
        return f"# 選題｜{run_id}\n\n- **skip:** true\n- **skip_reason:** {reason}\n"

    hooks = data.get("hooks") or []
    if isinstance(hooks, str):
        hooks_lines = [f"- {hooks}"]
    else:
        hooks_lines = [f"- {h}" for h in hooks if str(h).strip()]

    sources = data.get("sources") or []
    source_lines = []
    if isinstance(sources, list):
        for s in sources:
            if isinstance(s, dict):
                title = s.get("title") or "untitled"
                uri = s.get("uri") or ""
                source_lines.append(f"- {title} — {uri}".rstrip(" —"))
            else:
                source_lines.append(f"- {s}")

    lines = [
        f"# 選題｜{run_id}",
        "",
        f"- **studio_title:** {data.get('studio_title') or ''}",
        f"- **library_slug:** {data.get('library_slug') or ''}",
        f"- **gate_check:** {data.get('gate_check') or ''}",
        f"- **vs_public:** {data.get('vs_public') or ''}",
        f"- **knife_summary:** {data.get('knife_summary') or ''}",
        f"- **topic_brief:** {data.get('topic_brief') or ''}",
        f"- **risks:** {data.get('risks') or ''}",
        "- **hooks:**",
    ]
    lines.extend(hooks_lines or ["- （無）"])
    if source_lines:
        lines.append("- **sources:**")
        lines.extend(source_lines)
    lines.append("")
    return "\n".join(lines)


def merge_sources(data: dict[str, Any], citations: list[dict]) -> dict[str, Any]:
    existing = data.get("sources")
    if isinstance(existing, list) and existing:
        return data
    if citations:
        data = dict(data)
        data["sources"] = [
            {"title": c.get("title"), "uri": c.get("uri")} for c in citations
        ]
    return data


def validate_topic(data: dict[str, Any]) -> str | None:
    """匯報：廢 top10 硬閘；只驗必填欄。"""
    if data.get("skip"):
        return None
    if not str(data.get("studio_title") or "").strip():
        return "missing studio_title"
    if not str(data.get("knife_summary") or "").strip() and not str(
        data.get("topic_brief") or ""
    ).strip():
        return "missing knife_summary/topic_brief"
    return None


def register_and_emit(data: dict[str, Any], *, slug: str = "") -> str:
    """K01 入庫＋ai_stage_emit topic。"""
    title = str(data.get("studio_title") or "").strip()
    lib = str(data.get("library_slug") or "").strip()
    cmd = [
        sys.executable,
        str(_PKG / "flash_topic_register.py"),
        "--studio-title",
        title,
        "--library-slug",
        lib,
        "--gate-check",
        str(data.get("gate_check") or ""),
        "--vs-public",
        str(data.get("vs_public") or ""),
        "--knife-summary",
        str(data.get("knife_summary") or ""),
        "--brief",
        str(data.get("topic_brief") or ""),
        "--risks",
        str(data.get("risks") or ""),
        "--note",
        "vertex_topic",
    ]
    if slug.strip():
        cmd.extend(["--slug", slug.strip()])
    hooks = data.get("hooks") or []
    if isinstance(hooks, str) and hooks.strip():
        cmd.extend(["--hook", hooks.strip()])
    elif isinstance(hooks, list):
        for h in hooks:
            if str(h).strip():
                cmd.extend(["--hook", str(h).strip()])

    env = os.environ.copy()
    env["OUT_ROOT"] = str(_OUT)
    print("RUN:", " ".join(cmd[:6]), "…", flush=True)
    r = subprocess.run(cmd, cwd=str(_OUT), env=env, capture_output=True, text=True)
    sys.stdout.write(r.stdout or "")
    sys.stderr.write(r.stderr or "")
    if r.returncode != 0:
        raise RuntimeError(f"flash_topic_register exit {r.returncode}")

    out_slug = ""
    for line in (r.stdout or "").splitlines():
        if "OK topic_register: slug=" in line:
            out_slug = line.split("slug=", 1)[-1].strip()
    if not out_slug:
        raise RuntimeError("register OK but slug parse failed")

    emit = [
        sys.executable,
        str(_PKG / "ai_stage_emit.py"),
        "--stage",
        "topic",
        "--slug",
        out_slug,
        "--note",
        "vertex_topic",
    ]
    e = subprocess.run(emit, cwd=str(_OUT), env=env, capture_output=True, text=True)
    sys.stdout.write(e.stdout or "")
    sys.stderr.write(e.stderr or "")
    if e.returncode != 0:
        raise RuntimeError(f"ai_stage_emit exit {e.returncode}")
    return out_slug


def main() -> int:
    ap = argparse.ArgumentParser(description="匯報選題｜Vertex 直連（本庫）")
    ap.add_argument("--print", dest="do_print", action="store_true")
    ap.add_argument("--register", action="store_true", help="通過閘門後入庫＋emit")
    ap.add_argument(
        "--slug",
        default=(os.environ.get("WEEK_RUN_SLUG") or "").strip(),
        help="可選｜入庫綁定既有產品ID",
    )
    ap.add_argument(
        "--force-person",
        default=(os.environ.get("FORCE_PERSON") or "").strip(),
    )
    args = ap.parse_args()

    cfg = load_vertex_config()
    ctx = load_context()
    prompt = build_prompt(ctx, force_person=args.force_person)

    print(
        f"START flash_vertex_topic project={cfg['project']} model={cfg['model']} "
        f"out={_OUT}",
        flush=True,
    )
    # ⚠ 燒腦：Vertex + Search
    raw = generate_with_search(prompt, model=cfg["model"], temperature=0.4)
    answer = raw.get("answer") or ""
    citations = raw.get("citations") or []

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = _OUT / "runs" / "vertex_topic" / ts
    dest.mkdir(parents=True, exist_ok=True)

    try:
        data = parse_json_object(answer)
    except (ValueError, json.JSONDecodeError) as err:
        (dest / "raw_answer.txt").write_text(answer, encoding="utf-8")
        (dest / "citations.json").write_text(
            json.dumps(citations, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (dest / "prompt_sent.txt").write_text(prompt, encoding="utf-8")
        print(f"PARSE_FAIL: {err}", file=sys.stderr)
        print(f"Wrote raw → {dest}", file=sys.stderr)
        return 1

    data = merge_sources(data, citations)
    gate_err = validate_topic(data)
    if gate_err:
        print(f"GATE_FAIL: {gate_err}", file=sys.stderr)
        data = {**data, "skip": True, "skip_reason": gate_err, "_gate_fail": gate_err}

    run_id = f"vertex-{ts}"
    result = {
        "run_id": run_id,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "model": raw.get("model"),
        "project": raw.get("project"),
        "out_root": str(_OUT),
        "context_paths": ctx["paths"],
        "topic": data,
        "citations": citations,
    }
    (dest / "result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (dest / "topic_CURRENT.md").write_text(
        render_topic_md(data, run_id=run_id), encoding="utf-8"
    )
    (dest / "prompt_sent.txt").write_text(prompt, encoding="utf-8")

    summary = {
        "out": str(dest),
        "skip": bool(data.get("skip")),
        "studio_title": data.get("studio_title"),
        "library_slug": data.get("library_slug"),
        "skip_reason": data.get("skip_reason"),
    }
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    if args.do_print:
        print(json.dumps(result, ensure_ascii=False, indent=2))

    if gate_err:
        return 3
    if data.get("skip"):
        return 0

    if args.register:
        try:
            slug = register_and_emit(data, slug=str(args.slug or ""))
            print(json.dumps({"registered": True, "slug": slug}, ensure_ascii=False), flush=True)
            (dest / "registered_slug.txt").write_text(slug + "\n", encoding="utf-8")
        except Exception as exc:  # noqa: BLE001
            print(f"REGISTER_FAIL: {exc}", file=sys.stderr)
            return 4
    else:
        print("NOTE: draft only｜加 --register 才入庫＋emit", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
