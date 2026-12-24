"""快訊標題／封面三行：名｜雙拍｜發布日（Studio 一行；封面第三行小字）。"""
from __future__ import annotations

import re

_DATE_TAIL = re.compile(r"^(\d{4})年(\d{1,2})月(\d{1,2})日\s*$")
_SLUG_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")


def date_label_from_slug(slug: str) -> str | None:
    m = _SLUG_DATE.match(slug.strip())
    if not m:
        return None
    y, mo, d = m.group(1), int(m.group(2)), int(m.group(3))
    return f"{y}年{mo}月{d}日"


def split_title_parts(raw: str) -> list[str]:
    t = (raw or "").strip()
    if not t:
        return []
    return [p.strip() for p in re.split(r"\s*[｜|]\s*", t) if p.strip()]


def parse_studio_title(raw: str) -> tuple[str, str, str | None]:
    """回傳 (名側, 雙拍, 日期或 None)。"""
    parts = split_title_parts(raw)
    if len(parts) >= 3 and _DATE_TAIL.match(parts[-1]):
        return parts[0], parts[1], parts[-1]
    if len(parts) >= 2:
        return parts[0], parts[1], None
    if len(parts) == 1:
        return parts[0], "", None
    return "", "", None


def format_studio_title(name: str, beat: str, date_label: str | None) -> str:
    name, beat = name.strip(), beat.strip()
    if not name:
        return beat or (date_label or "")
    if not beat:
        return f"{name}｜{date_label}" if date_label else name
    if date_label:
        return f"{name}｜{beat}｜{date_label}"
    return f"{name}｜{beat}"


_INTERNAL_TITLE_RE = re.compile(
    r"（基本公式）|\(基本公式\)|^單集[｜|]",
)


def is_internal_placeholder_title(title: str) -> bool:
    """產線 README／試播占位，不可當 Studio 正本標題上傳。"""
    return bool(_INTERNAL_TITLE_RE.search((title or "").strip()))


def default_flash_studio_title(slug: str) -> str:
    """K00 開產品預設 Studio 標題（與選題後同型｜匯報）。"""
    dl = date_label_from_slug(slug.strip())
    if dl:
        return format_studio_title("新集", "國際視野匯報", dl)
    return "新集｜國際視野匯報"


def ensure_studio_title_with_date(title: str, slug: str) -> str:
    """【標題】行：無日期則依 slug 補 `YYYY年M月D日`。"""
    name, beat, dt = parse_studio_title(title)
    if not name and not beat:
        return title.strip()
    if dt:
        return format_studio_title(name, beat, dt)
    auto = date_label_from_slug(slug)
    if auto:
        return format_studio_title(name, beat, auto)
    return format_studio_title(name, beat, None)