#!/usr/bin/env python3
"""flash public｜按人總 views 排名（刪片參考）。

讀 steward 後的 `WEEK_CATALOG.json`（只計 youtube.privacy=public）。
寫 `runs/PUBLIC_VIEWS_BY_PERSON.md`（不呼叫 YouTube API）。

  python3 ops/system/public_views_by_person_print.py
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

from _paths import OUT  # noqa: E402

FLASH_DB = OUT / "ops" / "template" / "FLASH" / "WEEK_CATALOG.json"
OUT_MD = OUT / "runs" / "PUBLIC_VIEWS_BY_PERSON.md"
_ZH = re.compile(r"^([\u4e00-\u9fff·・]+)")


def _person_label(title: str) -> str:
    head = (title or "").split("｜")[0].strip()
    if not head:
        return "—"
    m = _ZH.match(head)
    if m:
        return m.group(1).strip()
    parts = head.split(None, 1)
    return parts[0] if parts else head


def _views(item: dict) -> int:
    yt = item.get("youtube") if isinstance(item.get("youtube"), dict) else {}
    st = yt.get("stats") if isinstance(yt.get("stats"), dict) else {}
    v = st.get("view_count")
    if v is None:
        v = yt.get("view_count")
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def main() -> int:
    data = json.loads(FLASH_DB.read_text(encoding="utf-8"))
    items = data.get("items") or {}
    synced = (
        ((data.get("channel") or {}).get("youtube_live") or {}).get("synced_at")
        or data.get("updated_at")
        or "—"
    )
    ch = ((data.get("channel") or {}).get("youtube_live") or {}).get("channel") or {}

    rows: list[dict] = []
    for slug, item in items.items():
        if not isinstance(item, dict):
            continue
        yt = item.get("youtube") if isinstance(item.get("youtube"), dict) else {}
        if (yt.get("privacy") or "").strip().lower() != "public":
            continue
        title = str(yt.get("title") or "")
        vid = str(yt.get("video_id") or "").strip()
        if not vid:
            continue
        views = _views(item)
        label = _person_label(title)
        rows.append(
            {
                "person": label,
                "views": views,
                "video_id": vid,
                "title": title,
                "slug": slug,
            }
        )

    by_person: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_person[r["person"]].append(r)

    total_views = sum(r["views"] for r in rows)
    n_public = len(rows)
    n_people = len(by_person)

    ranked: list[tuple[str, int, int, float]] = []
    for person, eps in by_person.items():
        tv = sum(e["views"] for e in eps)
        n = len(eps)
        avg = round(tv / n, 1) if n else 0.0
        ranked.append((person, tv, n, avg))
    ranked.sort(key=lambda x: x[1], reverse=True)

    lines: list[str] = [
        "# flash public｜按人總 views（手動刪片）",
        "",
        f"> 同步 `{synced}`｜頻道 Studio public **{ch.get('video_count', '—')}**｜"
        f"庫內 public **{n_public}** 支｜**{n_people}** 人｜views **{total_views}**",
        "> Studio：`https://studio.youtube.com/video/<video_id>/edit`",
        "",
        "## 全員排名（按總 views 高→低｜刪片看表尾）",
        "",
        "| # | 人名 | 總 views | 佔比 | n | 均播 |",
        "|---:|:---|---:|---:|---:|---:|",
    ]
    for i, (person, tv, n, avg) in enumerate(ranked, start=1):
        pct = f"{100.0 * tv / total_views:.1f}%" if total_views else "0%"
        lines.append(f"| {i} | {person} | {tv} | {pct} | {n} | {avg} |")

    lines.extend(["", "## 逐片（按人名字母序｜片內 views 低→高）", ""])
    for person in sorted(by_person.keys()):
        eps = sorted(by_person[person], key=lambda e: (e["views"], e["video_id"]))
        tv = sum(e["views"] for e in eps)
        rank = next((i for i, (p, *_) in enumerate(ranked, 1) if p == person), 0)
        lines.append(f"### {person}（views 排名 #{rank}）總{tv} n={len(eps)}")
        lines.append("")
        for e in eps:
            studio = f"https://studio.youtube.com/video/{e['video_id']}/edit"
            lines.append(
                f"- **{e['views']}** | `{e['video_id']}` | "
                f"[{e['title']}]({studio})"
            )
        lines.append("")

    OUT_MD.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(f"OK {OUT_MD.relative_to(OUT)}｜public={n_public} people={n_people} views={total_views}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())