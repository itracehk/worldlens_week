#!/usr/bin/env python3
"""從 run 資料夾生成 YT 說明／TG 鉤子。"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))
from keep_markup import strip_keep_markup  # noqa: E402
from title_layout import (  # noqa: E402
    ensure_studio_title_with_date,
    is_internal_placeholder_title,
    parse_studio_title,
)

TAG_RE = re.compile(r"^(\[[A-Z$]+\])+")
LINE_RE = re.compile(r"^(.*)\|(\d+)\s*$")


def first_hook(run: Path) -> str:
    for name in ("narration_v2_hormone.txt", "narration_chunks.txt", "ep01_narration_v5_spicy.txt"):
        # search common names under audio/
        pass
    audio = run / "audio"
    preferred = [
        audio / "narration_v2_hormone.txt",
        audio / "narration_chunks.txt",
    ]
    candidates = [p for p in preferred if p.exists()]
    candidates += sorted(set(audio.glob("narration*.txt")) | set(audio.glob("*hormone*.txt")), reverse=True)
    seen: set[Path] = set()
    ordered: list[Path] = []
    for path in candidates:
        if path in seen or not path.exists():
            continue
        seen.add(path)
        ordered.append(path)
    for path in ordered:
        for line in path.read_text(encoding="utf-8").splitlines():
            raw = line.strip()
            if not raw or raw.startswith("#"):
                continue
            m = LINE_RE.match(raw)
            body = m.group(1).strip() if m else raw
            body = TAG_RE.sub("", body).strip()
            if body:
                plain, _ = strip_keep_markup(body)
                return plain.strip() or body
    readme = run / "README.md"
    if readme.exists():
        for line in readme.read_text(encoding="utf-8").splitlines():
            if line.startswith("#"):
                return line.lstrip("# ").strip()
    return "國際視野｜新集上線"


def slug_title(run: Path) -> str:
    name = run.name
    m = re.search(r"celeb-([a-z0-9-]+)", name)
    if m:
        return m.group(1).replace("-", " ").title()
    return name


def cover_title(run: Path) -> str:
    """封面兩行大標：優先 README 首行「名｜關鍵字」；禁止英文 slug／口播開場。"""
    readme = run / "README.md"
    if readme.exists():
        for line in readme.read_text(encoding="utf-8").splitlines():
            if line.startswith("#"):
                t = line.lstrip("# ").strip()
                if t and ("｜" in t or "|" in t):
                    return t[:100]
                if t:
                    return t[:100]
    return "國際視野｜新集"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True, help="goods/week/..._celeb-slug")
    args = ap.parse_args()
    run: Path = args.run
    if not run.is_dir():
        raise SystemExit(f"不是目錄: {run}")

    deliver = run / "deliver"
    deliver.mkdir(parents=True, exist_ok=True)
    hook = first_hook(run)
    short = hook if len(hook) < 80 else hook[:77] + "…"
    person = slug_title(run)
    title = cover_title(run)
    name_part, topic_part, _date_part = parse_studio_title(title)
    name_part = name_part.strip() or person
    topic_part = topic_part.strip()
    kw_line = f"關鍵詞：{name_part}" + (f"｜{topic_part}" if topic_part else "")
    tags = [f"#國際視野", f"#{name_part.replace(' ', '')}", "#Shorts"]
    if topic_part:
        tags.append("#" + re.sub(r"\s+", "", topic_part)[:24])

    yt = deliver / "yt_title_desc.txt"
    footer = [
        "",
        kw_line,
        "",
        "本集整理公開報導中的說法，非指控、非判決、非投資建議。",
        "系列：國際視野快訊",
        "",
        "歡迎訂閱。",
        "",
        " ".join(tags),
        "",
    ]
    def _catalog_studio_title() -> str | None:
        try:
            from flash_manifest import get_item  # noqa: WPS433

            item = get_item(run.name) or {}
            yt_rec = item.get("youtube") if isinstance(item.get("youtube"), dict) else {}
            t = str(yt_rec.get("title") or item.get("title") or "").strip()
            if t and not is_internal_placeholder_title(t):
                return t
        except Exception:
            pass
        return None

    # 已有【標題】只保留正本標題；占位（基本公式／單集｜）不保留
    kept_title = title
    if yt.exists():
        old = yt.read_text(encoding="utf-8")
        if "【標題】" in old:
            lines = old.splitlines()
            for i, line in enumerate(lines):
                if line.strip() == "【標題】" and i + 1 < len(lines):
                    t = lines[i + 1].strip()
                    if t and not is_internal_placeholder_title(t):
                        kept_title = t
                    break
    if is_internal_placeholder_title(kept_title):
        alt = _catalog_studio_title()
        if alt:
            kept_title = alt
        else:
            print(
                f"WARN {run.name}：標題仍為產線占位「{kept_title}」"
                f"｜請改 README 首行或 deliver/yt_title_desc【標題】再跑 Studio",
                flush=True,
            )
    kept_title = ensure_studio_title_with_date(kept_title, run.name)
    yt.write_text(
        "\n".join(
            [
                "【標題】",
                kept_title,
                "",
                "【說明】",
                hook,
                *footer,
            ]
        ),
        encoding="utf-8",
    )
    print(f"wrote {yt}")

    tg = deliver / "tg_hook.txt"
    tg.write_text(
        "\n".join(
            [
                f"🔥 {short}",
                f"語音／連結：（貼上）",
                f"你站甲還是乙？下集要哪個名人？回覆投票。",
                f"",
            ]
        ),
        encoding="utf-8",
    )

    print(f"wrote {tg}")


if __name__ == "__main__":
    main()
