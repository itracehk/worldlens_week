"""Studio 標題解析／封面分行（標題不綁發布日；日期段僅相容舊稿解析）。"""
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


def is_k00_default_studio_title(title: str) -> bool:
    """K00／模板占位標題，不可當 Studio 正本上傳。"""
    t = (title or "").strip()
    if not t or t == "新集（待填標題）":
        return True
    if t.startswith("新集｜國際視野匯報"):
        return True
    if t.startswith("新集｜") and "待填" in t:
        return True
    return False


def default_flash_studio_title(slug: str) -> str:
    """K00 開產品占位；鎖題後由選題 `studio_title` 覆寫。"""
    _ = slug
    return "新集（待填標題）"


def strip_trailing_date_segment(title: str) -> str:
    """末段若為 `YYYY年M月D日` 則剝除（標題不綁時間）。"""
    parts = split_title_parts(title)
    if len(parts) >= 2 and _DATE_TAIL.match(parts[-1]):
        return "｜".join(parts[:-1])
    return (title or "").strip()


def ensure_studio_title_with_date(title: str, slug: str) -> str:
    """【標題】行：不補 slug 發布日；剝除末段日期（相容舊稿）。"""
    _ = slug
    t = (title or "").strip()
    if not t:
        return t
    return strip_trailing_date_segment(t)


# Studio【標題】／【標籤】禁產品欄目自嗨（觀眾無知名度）
_VANITY_PRODUCT_IN_TITLE = re.compile(
    r"國際視野|大亨快訊|匯報長片|快訊短片|週報長片|"
    r"國際視野(?:快訊|匯報|週報)|"
    r"(?:^|[｜|])\s*匯報\s*(?:$|[｜|，。])|"
    r"(?:^|[｜|])\s*快訊\s*(?:$|[｜|，。])|"
    r"(?:^|[｜|])\s*週報\s*(?:$|[｜|，。])",
)
_CJK_THEN_LATIN_NAME = re.compile(
    r"[\u4e00-\u9fff]{1,8}\s+[A-Za-z][A-Za-z·\s]{1,24}",
)
_FLAT_CATEGORY_BEAT = re.compile(
    r"(地圖與廣告|廣告門|與廣告|布局|生態|戰略|賦能|賽道|版圖|協同|產業鏈|里程碑|市場關注)",
)
# 豪門長片標題：具體結果／數字／制度名即視為有信息
_INFO_SIGNAL = re.compile(
    r"[？?！!]|\d|％|%|拒|否決|當場|公開|董事|董事會|法庭|法院|億|萬|"
    r"復職|辭職|訴訟|收養|養子|信託|表決|讓位|繼承|勝訴|敗訴|延任|五子|"
    r"解除|協議|裁示|落槌|兩戰|連勝|翻臉|翻盤|賭|讓步|晾|否決|勝訴|敗訴",
)
# 太長仍像通稿摘要、無對立／賭注感
_FLAT_DIGEST_TITLE = re.compile(
    r"^(?:[^？?！!]{0,80})(布局|合作|戰略|生態|信心|持續投入|例行)(?:[^？?！!]{0,40})$",
)
_NEWS_WIRE_TITLE = re.compile(
    r"市場關注|投資人信心|備受矚目|引發熱議|引起廣泛|綜合報導|據了解|據報導|據悉|"
    r"消息指出|相關人士|官方表示|記者|了解到|值得關注|值得注意的是|"
    r"將持續關注|後續發展|敬請期待|尚待觀察|有待進一步|"
    r"最新消息|頭條新聞|即時新聞|本台|本欄|觀眾朋友|首先來看|一同關注|"
    r"新聞稿|通稿|聲明指出|持續致力|穩健成長|長期價值|"
    r"引起各界|各界關注|廣受關注",
)


def studio_title_weak_reason(title: str) -> str | None:
    """匯報 Studio【標題】過空／通稿化時返回原因；信息密長標題不擋。"""
    t = (title or "").strip()
    if not t or is_k00_default_studio_title(t) or is_internal_placeholder_title(t):
        return "占位或空"
    core = strip_trailing_date_segment(t)
    if _NEWS_WIRE_TITLE.search(core):
        return "新聞腔禁止（見 BANNED_WORDS §J）"
    if _VANITY_PRODUCT_IN_TITLE.search(core) or re.search(
        r"(匯報|快訊|週報)", core
    ):
        return "含產品欄目名（匯報／快訊／國際視野等）"
    if _CJK_THEN_LATIN_NAME.search(core):
        return "華語名後傻疊英文"
    if _FLAT_CATEGORY_BEAT.search(core) and not _INFO_SIGNAL.search(core):
        return "品類詞、無階段結果"
    parts = split_title_parts(core)
    # 只擋「短而空」的通稿雙拍，不擋長信息標
    if len(core) <= 40 and len(parts) <= 2 and not _INFO_SIGNAL.search(core):
        return "過短、無具體信息"
    if len(core) < 14 and not _INFO_SIGNAL.search(core):
        return "過短"
    if len(core) >= 20 and _FLAT_DIGEST_TITLE.search(core) and not re.search(
        r"拒|否決|訴訟|勝|敗|讓步|翻|賭|億|萬|\d", core
    ):
        return "通稿腔、缺對立賭注（標題要讓人興奮）"
    return None


def studio_title_ok(title: str) -> bool:
    return studio_title_weak_reason(title) is None