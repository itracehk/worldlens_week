"""匯報講稿行格式｜正本＝純意群行；廢 [DA] 與 |毫秒（讀舊稿仍自動剝）。"""
from __future__ import annotations

import re
from pathlib import Path

from keep_markup import strip_keep_markup

TAG_RE = re.compile(r"^((?:\[[A-Z$]+\])+)")
TAG_TOKEN_RE = re.compile(r"\[([A-Z$]+)\]")
LINE_RE = re.compile(r"^(.*)\|(\d+)\s*$")
# 產線／門牌提示（不得進口播檔；含舊稿首 # 匯報｜…｜聽眾＝…）
_PRODUCTION_META_RE = re.compile(
    r"(?:^#\s*)?"
    r"(?:匯報[｜|]|結構：|【結構|PROMPT｜"
    r"聽眾＝|目標時長|橫板長片|基本公式|寫稿三閘)",
    re.IGNORECASE,
)


def is_production_meta_line(line: str) -> bool:
    """產線註解／規則提示行（非口播）。"""
    s = (line or "").strip()
    if not s:
        return False
    if s.startswith("#"):
        return True
    if _PRODUCTION_META_RE.search(s):
        return True
    return False


def strip_hormone_line(line: str) -> str:
    """單行：剝行首激素標與行末 |毫秒；`#` 註解行原樣。"""
    raw = line.rstrip("\n\r")
    s = raw.strip()
    if not s or s.startswith("#"):
        return raw
    body = s
    m = LINE_RE.match(s)
    if m:
        body = m.group(1).strip()
    body = TAG_RE.sub("", body).strip()
    return body


def normalize_narration_text(text: str) -> str:
    """寫入前正規化：去掉激素／|毫秒／產線註解（#、聽眾＝等）。"""
    out: list[str] = []
    for line in (text or "").splitlines():
        s = line.strip()
        if not s:
            continue
        if is_production_meta_line(s):
            continue
        cleaned = strip_hormone_line(line)
        if cleaned and not is_production_meta_line(cleaned):
            out.append(cleaned)
    if not out:
        return ""
    return "\n".join(out).strip() + "\n"


def parse_narration_lines(
    path: Path,
    *,
    default_pause_ms: int = 400,
    min_pause_ms: int = 200,
    max_pause_ms: int = 800,
    last_max_ms: int = 280,
) -> list[tuple[str, int, list[str]]]:
    """→ (口播文字, 停頓ms, 激素標籤列表｜新稿標籤恆空）。停頓只認 tts.config。"""
    chunks: list[tuple[str, int, list[str]]] = []
    pause = max(min_pause_ms, min(int(default_pause_ms), max_pause_ms))
    for line in path.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw or raw.startswith("#"):
            continue
        tags = TAG_TOKEN_RE.findall(raw)
        body = strip_hormone_line(raw)
        body, _ = strip_keep_markup(body)
        body = re.sub(r"\*+", "", body)
        if not body:
            continue
        chunks.append((body, pause, tags))
    if chunks:
        t, _p, tg = chunks[-1]
        chunks[-1] = (t, min(pause, last_max_ms), tg)
    return chunks


def main() -> int:
    import argparse
    import sys

    from goods_write_archive import write_text as goods_write_text  # noqa: WPS433

    ap = argparse.ArgumentParser(description="講稿格式｜剝廢激素標與 |毫秒")
    ap.add_argument("path", type=Path, help="narration_v2_hormone.txt")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    p = args.path.resolve()
    if not p.is_file():
        sys.stderr.write(f"MISS: {p}\n")
        return 1
    raw = p.read_text(encoding="utf-8")
    out = normalize_narration_text(raw)
    if out.rstrip() == raw.rstrip():
        print("OK｜無需變更")
        return 0
    if args.dry_run:
        sys.stdout.write(out)
        return 0
    goods_write_text(p, out, note="normalize_narration｜廢激素")
    print(f"OK｜normalized → {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())