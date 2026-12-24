#!/usr/bin/env python3
"""匯報 Studio 說明｜草稿刷新／stale 標記（K01／K03 後自動刷）。"""
from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]

DRAFT_MARKER = "title_desc_status=draft"
STALE_SIDECAR = "title_desc_STALE.txt"
WEEK_NAMES = ("week_yt_title_desc.txt",)
YT_NAME = "yt_title_desc.txt"

# K00 模板殘留（曾誤用整集馬斯克正文當模板）
_LEGACY_TEMPLATE_POISON = (
    "軌道算力網獲監管放行",
    "星智（Starmind）",
    "兒童投資帳戶（Trump Accounts）",
)


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _run_dir(slug: str) -> Path:
    return OUT / "goods" / "week" / slug.strip()


def _subject_from_title(studio_title: str) -> str:
    t = (studio_title or "").strip()
    if not t:
        return ""
    return t.split("｜", 1)[0].strip()


def _normalize_title_line(line: str) -> str:
    return re.sub(r"\s+", "", (line or "").strip())


def studio_copy_ready(text: str, *, expected_title: str = "") -> bool:
    """True＝可複製貼 Studio（非 K00 草稿／未對題）。"""
    raw = (text or "").strip()
    if not raw:
        return False
    if DRAFT_MARKER in raw:
        return False
    if "（待填" in raw[:1200]:
        return False
    exp = (expected_title or "").strip()
    if exp:
        lines = raw.splitlines()
        file_title = ""
        for i, line in enumerate(lines):
            if line.strip() == "【標題】" and i + 1 < len(lines):
                file_title = lines[i + 1].strip()
                break
        if file_title and _normalize_title_line(file_title) != _normalize_title_line(exp):
            return False
        subj = _subject_from_title(exp)
        if subj and subj not in raw[:2500]:
            poison_hit = any(p in raw for p in _LEGACY_TEMPLATE_POISON)
            if poison_hit and subj not in ("馬斯克", "Elon"):
                return False
    return True


def _title_line_is_placeholder(title_line: str) -> bool:
    t = (title_line or "").strip()
    if not t or "{{STUDIO_TITLE}}" in t:
        return True
    if "（待填" in t:
        return True
    if t.startswith("新集｜國際視野匯報"):
        return True
    from title_layout import is_internal_placeholder_title  # noqa: WPS433

    return is_internal_placeholder_title(t)


def _extract_bullets_after_marker(text: str, marker: str) -> list[str]:
    """`CURRENT.md` 條列段：`- **階段要點清單:**` 下一行起 `- …`。"""
    lines = text.splitlines()
    collecting = False
    out: list[str] = []
    for line in lines:
        s = line.strip()
        if marker in s and ("：" in s or ":" in s):
            collecting = True
            continue
        if not collecting:
            continue
        if re.match(r"^-\s*\*\*[^*]+\*\*", s) and marker not in s:
            break
        if s.startswith("##"):
            break
        m = re.match(r"^[-•*]\s*(.+)", s)
        if m:
            out.append(m.group(1).strip())
    return out


def _strip_takeaway_prefix(s: str) -> str:
    t = (s or "").strip()
    t = re.sub(r"^[一二三四五六七八九十]+[、．.]\s*", "", t)
    t = re.sub(r"^\d+[｜|]\s*", "", t)
    return t.strip()


def build_ready_text_from_topic_fields(
    *,
    studio_title: str,
    knife_summary: str,
    stage_bullets: list[str],
    takeaways: list[str],
    industry_tags: str = "",
) -> str | None:
    st = (studio_title or "").strip()
    if not st or _title_line_is_placeholder(st):
        return None
    hook = (knife_summary or "").strip()
    if not hook or "（待填" in hook:
        return None

    bullets: list[str] = []
    for raw in stage_bullets:
        s = re.sub(r"^[-•*]\s*", "", (raw or "").strip())
        if len(s) < 8 or "（待填" in s:
            continue
        bullets.append(f"• {s}")
        if len(bullets) >= 5:
            break
    if len(bullets) < 3:
        return None

    tw: list[str] = []
    for raw in takeaways[:2]:
        s = _strip_takeaway_prefix(raw)
        if len(s) < 12 or "（待填" in s:
            continue
        tw.append(s)
    if len(tw) < 2:
        return None

    name = _subject_from_title(st)
    tag_bits = [name] if name else []
    if industry_tags:
        tag_bits.extend(
            [x.strip() for x in re.split(r"[｜|]", industry_tags) if x.strip()]
        )
    tag_bits.extend(["匯報", "國際視野"])
    hash_line = " ".join(
        "#" + re.sub(r"\s+", "", t) for t in tag_bits[:8] if t
    )
    tag_csv = ", ".join(dict.fromkeys(tag_bits + ["國際視野匯報"]))

    return "\n".join(
        [
            "【標題】",
            st,
            "",
            "【說明】",
            hook,
            "",
            "近期公開關鍵進展整理：",
            *bullets,
            "",
            "本集帶走兩件重點：",
            f"01｜{tw[0][:200]}",
            f"02｜{tw[1][:200]}",
            "",
            "系列：國際視野｜匯報長片",
            "想追同線大亨公開日程 → 訂閱頻道",
            "",
            "本集整理公開報導中的說法，非指控、非判決、非投資或法律建議。",
            "",
            hash_line,
            "",
            "【標籤】",
            tag_csv,
            "",
        ]
    )


def ensure_title_desc_from_topic(slug: str, *, reason: str = "import") -> Path | None:
    """導入／K01 後：依 topic/CURRENT.md 寫正式 deliver 標題說明；清 stale。"""
    slug = (slug or "").strip()
    if not slug:
        return None
    run = _run_dir(slug)
    topic_p = run / "topic" / "CURRENT.md"
    if not topic_p.is_file():
        return None
    try:
        text = topic_p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    from flash_manifest import (  # noqa: WPS433
        topic_fields_from_current_text,
        studio_title_from_run,
        _studio_title_from_topic_text,
    )

    studio_title = _studio_title_from_topic_text(text) or studio_title_from_run(run)
    fields = topic_fields_from_current_text(text)
    knife = str(fields.get("knife_summary") or "").strip()
    stage = _extract_bullets_after_marker(text, "階段要點清單")
    if not stage:
        stage = _extract_bullets_after_marker(text, "階段要點")
    if not stage and fields.get("topic_brief"):
        stage = [
            re.sub(r"^[-•*]\s*", "", ln.strip())
            for ln in fields["topic_brief"].splitlines()
            if ln.strip()
        ]
    takeaways = _extract_bullets_after_marker(text, "帶走候選")
    industry = ""
    for line in text.splitlines():
        if "行業標籤" in line and ("：" in line or ":" in line):
            industry = line.split("：" if "：" in line else ":", 1)[-1].strip()
            industry = re.sub(r"^\*\*|\*\*$", "", industry)
            break

    body = build_ready_text_from_topic_fields(
        studio_title=studio_title,
        knife_summary=knife,
        stage_bullets=stage,
        takeaways=takeaways,
        industry_tags=industry,
    )
    if not body:
        return None
    note = f"title_desc_topic_ready:{reason}"
    _write_deliver_pair(run, body, note=note)
    clear_title_desc_stale(run)
    _patch_catalog_stale(slug, stale=False, reason=f"topic_ready_{reason}")
    print(
        f"OK title_desc_topic_ready slug={slug} reason={reason} "
        f"title={studio_title[:56]!r}",
        flush=True,
    )
    return run / "deliver" / YT_NAME


def _brief_bullets(topic_brief: str, *, max_items: int = 5) -> list[str]:
    out: list[str] = []
    for line in (topic_brief or "").splitlines():
        s = line.strip()
        if not s:
            continue
        low = s.lower()
        if low.startswith("gate：") or low.startswith("gate:"):
            continue
        if s.startswith("vs public") or s.startswith("vs_public"):
            continue
        s = re.sub(r"^[-•*]\s*", "", s)
        if len(s) < 8:
            continue
        out.append(f"• {s}")
        if len(out) >= max_items:
            break
    return out


def build_draft_text(
    *,
    studio_title: str,
    knife_summary: str = "",
    topic_brief: str = "",
    hooks: list[str] | None = None,
) -> str:
    st = (studio_title or "").strip() or "{{STUDIO_TITLE}}"
    name = _subject_from_title(st) or "{{SUBJECT}}"
    hook = (knife_summary or "").strip()
    if not hook and hooks:
        hook = str(hooks[0]).strip()
    if not hook:
        hook = "（待填｜鉤子：全名＋公司＋母題雙拍）"

    bullets = _brief_bullets(topic_brief)
    while len(bullets) < 3:
        bullets.append("• （待填｜公開日程條目｜對齊選題 brief）")

    hook_lines = [ln.strip() for ln in hooks or [] if str(ln).strip()][:2]
    takeaway = ""
    if hook_lines:
        takeaway = (
            "01｜"
            + hook_lines[0][:120]
            + ("\n02｜" + hook_lines[1][:120] if len(hook_lines) > 1 else "")
        )
    if not takeaway:
        takeaway = (
            "01｜（待填｜帶走一｜與片尾一致）\n"
            "02｜（待填｜帶走二｜與片尾一致）"
        )

    tag_name = re.sub(r"\s+", "", name) if name and name != "{{SUBJECT}}" else "待填"

    return "\n".join(
        [
            "【標題】",
            st,
            "",
            "【說明】",
            hook,
            "",
            "近期公開關鍵進展整理：（草稿｜請補 ≥5 條並核對日期）",
            *bullets,
            "",
            "本集帶走兩件重點：",
            takeaway,
            "",
            "系列：國際視野｜匯報長片",
            "想追同線大亨公開日程 → 訂閱頻道",
            "",
            "非投資建議｜非判決｜只整理公開報導與公開口徑",
            "",
            f"# #{tag_name} #匯報 #國際視野",
            "",
            "【標籤】",
            f"{name}, 國際視野匯報, 國際視野",
            "",
            DRAFT_MARKER,
            "",
        ]
    )


def _write_deliver_pair(run: Path, body: str, *, note: str) -> None:
    from goods_write_archive import write_text as goods_write_text  # noqa: WPS433

    deliver = run / "deliver"
    deliver.mkdir(parents=True, exist_ok=True)
    for name in (*WEEK_NAMES, YT_NAME):
        goods_write_text(deliver / name, body, note=note)


def _write_stale_sidecar(run: Path, *, reason: str, studio_title: str) -> None:
    p = run / "deliver" / STALE_SIDECAR
    text = "\n".join(
        [
            "title_desc_stale=1",
            f"at={_now()}",
            f"reason={reason}",
            f"studio_title={studio_title}",
            "hint=依 prompts/發佈prompt.md 補滿【說明】後刪除本檔與稿末 title_desc_status=draft",
            "",
        ]
    )
    p.write_text(text, encoding="utf-8")


def clear_title_desc_stale(run: Path) -> None:
    p = run / "deliver" / STALE_SIDECAR
    if p.is_file():
        p.unlink(missing_ok=True)


def _patch_catalog_stale(slug: str, *, stale: bool, reason: str) -> None:
    try:
        from flash_manifest import get_item, upsert_item  # noqa: WPS433

        item = get_item(slug) or {}
        lc = item.setdefault("lifecycle", {})
        if isinstance(lc, dict):
            pl = lc.setdefault("topic_payload", {})
            if isinstance(pl, dict):
                pl["title_desc_stale"] = bool(stale)
                pl["title_desc_refresh_reason"] = (reason or "")[:120] or None
                pl["title_desc_refreshed_at"] = _now() if stale else pl.get(
                    "title_desc_refreshed_at"
                )
        upsert_item(slug, item, enqueue=False)
    except Exception as exc:  # noqa: BLE001
        print(f"WARN title_desc catalog patch: {exc}", flush=True)


def _title_desc_looks_imported(text: str) -> bool:
    """外 AI／WEEK_FULL 已寫入完整標題說明 → 禁 K01/K03 草稿覆寫。"""
    raw = (text or "").strip()
    if not raw or DRAFT_MARKER in raw:
        return False
    if "（待填" in raw[:1600]:
        return False
    if "【標題】" not in raw or "【說明】" not in raw:
        return False
    lines = raw.splitlines()
    title_line = ""
    for i, line in enumerate(lines):
        if line.strip() == "【標題】" and i + 1 < len(lines):
            title_line = lines[i + 1].strip()
            break
    if not title_line:
        return False
    if _title_line_is_placeholder(title_line):
        return False
    return len(title_line) > 12


def refresh_title_desc_draft(slug: str, *, reason: str = "k01") -> Path | None:
    """K01／K03 後：依選題刷 deliver 說明草稿＋標 stale。"""
    slug = (slug or "").strip()
    if not slug:
        return None
    run = _run_dir(slug)
    if not run.is_dir():
        return None

    hydrated = ensure_title_desc_from_topic(slug, reason=reason)
    if hydrated:
        return hydrated

    for fname in (*WEEK_NAMES, YT_NAME):
        ex = run / "deliver" / fname
        if ex.is_file() and _title_desc_looks_imported(
            ex.read_text(encoding="utf-8", errors="replace")
        ):
            print(
                f"SKIP title_desc_draft slug={slug} reason={reason} "
                f"(keep imported deliver/{fname})",
                flush=True,
            )
            mark_title_desc_imported(slug, path=ex)
            return ex

    from flash_manifest import get_item  # noqa: WPS433

    item = get_item(slug) or {}
    lc = item.get("lifecycle") if isinstance(item.get("lifecycle"), dict) else {}
    pl = lc.get("topic_payload") if isinstance(lc.get("topic_payload"), dict) else {}
    studio_title = str(
        pl.get("studio_title") or item.get("title") or ""
    ).strip()
    if not studio_title:
        topic_p = run / "topic" / "CURRENT.md"
        if topic_p.is_file():
            m = re.search(r"大標[：:]\s*(.+)", topic_p.read_text(encoding="utf-8", errors="replace"))
            if m:
                studio_title = m.group(1).strip()

    body = build_draft_text(
        studio_title=studio_title,
        knife_summary=str(pl.get("knife_summary") or ""),
        topic_brief=str(pl.get("topic_brief") or ""),
        hooks=pl.get("hooks") if isinstance(pl.get("hooks"), list) else None,
    )
    note = f"title_desc_draft:{reason}"
    _write_deliver_pair(run, body, note=note)
    _write_stale_sidecar(run, reason=reason, studio_title=studio_title)
    _patch_catalog_stale(slug, stale=True, reason=reason)
    print(
        f"OK title_desc_draft slug={slug} reason={reason} "
        f"studio_title={studio_title[:48]!r}",
        flush=True,
    )
    return run / "deliver" / YT_NAME


def mark_title_desc_imported(slug: str, *, path: Path | None = None) -> None:
    """外 AI／手寫匯入 week_yt 後：若已非草稿則清 stale。"""
    slug = (slug or "").strip()
    run = _run_dir(slug)
    p = path or (run / "deliver" / YT_NAME)
    if not p.is_file():
        return
    text = p.read_text(encoding="utf-8", errors="replace")
    from flash_manifest import get_item  # noqa: WPS433

    item = get_item(slug) or {}
    pl = (item.get("lifecycle") or {}).get("topic_payload") or {}
    from flash_manifest import studio_title_from_run  # noqa: WPS433

    exp = str(
        pl.get("studio_title") or item.get("title") or studio_title_from_run(run) or ""
    )
    if studio_copy_ready(text, expected_title=exp):
        clear_title_desc_stale(run)
        _patch_catalog_stale(slug, stale=False, reason="import_ready")