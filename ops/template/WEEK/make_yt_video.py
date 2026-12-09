#!/usr/bin/env python3
"""
黑底＋mp3 → YT mp4。
預設：當前語音文字＋底部小圖標（本機 PIL／ASS／ffmpeg，零費用、無 OpenArt）。
硬規則：字是給人讀的，不是裝飾——禁止上方大圖壓字；字幕正中、與語音對齊。
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
OPS = PKG.parents[1]
OUT = PKG.parents[2]
import sys
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OPS / "system"))
sys.path.insert(0, str(OPS))
_OPS_DIR = OPS
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OPS))
from keep_markup import strip_keep_markup  # noqa: E402
from title_layout import parse_studio_title  # noqa: E402
from portrait_gate import (  # noqa: E402
    resolve_library_portrait,
    resolve_portrait_label,
    resolve_portraits,
    require_portrait,
)

TAG_RE = re.compile(r"^((?:\[[A-Z$]+\])+)")
LINE_RE = re.compile(r"^(.*)\|(\d+)\s*$")
TAG_TOKEN_RE = re.compile(r"\[([A-Z$]+)\]")

# 無 segs 時的估時；偏短會讓字幕超前語音（+20% 語速仍建議 ≥0.15）
SEC_PER_CHAR = 0.16

ASSETS = OPS / "assets" / "icons"
_LYRICS_CONFIG = PKG / "lyrics.config.json"
# Shorts 客戶端常抓片頭／成片幀當封面 → 片頭標題卡須＝縮圖版式
TITLE_CARD_SEC = 1.6
from flash_video_spec import (  # noqa: E402
    SHORTS_MAX_SEC,
    WEEK_FRAME_H,
    WEEK_FRAME_W,
    WEEK_MIN_SEC,
)
# 講稿〔名詞〕＝去括／防黏字（keep_markup）；整詞不拆＝只認 lyrics.config.json → keep_phrases

# 激素標籤 → 字元備援（庫裡沒 PNG 時 PIL 畫）
TAG_ICON: dict[str, tuple[str, tuple[int, int, int]]] = {
    "DA": ("✦", (255, 214, 90)),
    "CO": ("!", (255, 120, 100)),
    "AD": ("⚡", (255, 160, 60)),
    "TR": ("⚔", (120, 180, 255)),
    "DE": ("♥", (255, 110, 160)),
    "$$": ("$", (90, 220, 140)),
}

# 關鍵詞 → (regex, keyword 檔名 stem, 字元備援, 色)
KEYWORD_ICONS: list[tuple[re.Pattern[str], str, str, tuple[int, int, int]]] = [
    (re.compile(r"火箭|發射|SpaceX|星鏈"), "rocket", "▲", (140, 200, 255)),
    (re.compile(r"聽證|國會|質詢|調查"), "congress", "☰", (200, 190, 255)),
    (re.compile(r"合約|國庫|億|金錢|預算"), "money", "$", (90, 220, 140)),
    (re.compile(r"馬斯克|首富"), "tycoon", "★", (255, 214, 90)),
]

# 關鍵詞／激素 → 大配圖 scene stem（ops/assets/icons/scene/）
SCENE_KEYWORDS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"火箭|發射|SpaceX|星鏈"), "rocket"),
    (re.compile(r"聽證|國會|質詢|調查|開庭"), "hearing"),
    (re.compile(r"合約|國庫|億|金錢|預算|訂單"), "money"),
    (re.compile(r"馬斯克|首富"), "tycoon"),
    (re.compile(r"甲觀點|乙觀點|站隊|選邊"), "tribe"),
    (re.compile(r"舞台|鎂光燈|示眾"), "stage"),
    (re.compile(r"情慾|枕邊|上癮"), "desire"),
    (re.compile(r"叫陣|復仇|衝突|削權"), "clash"),
    (re.compile(r"取消|文件|清單"), "contract"),
]
TAG_SCENE: dict[str, str] = {
    "DA": "hook",
    "CO": "clash",
    "AD": "clash",
    "TR": "tribe",
    "DE": "desire",
    "$$": "money",
}


def resolve_icon_png(kind: str, name: str) -> Path | None:
    """優先讀自備圖案庫 ops/assets/icons/{hormone|keyword}/name.png。"""
    p = ASSETS / kind / f"{name}.png"
    return p if p.is_file() else None


def find_mp3_optional(run: Path) -> Path | None:
    audio = run / "audio"
    preferred = (
        list(audio.glob("*hormone*.mp3"))
        + list(audio.glob("*1p2x.mp3"))
        + list(audio.glob("*.mp3"))
    )
    return preferred[0] if preferred else None


def find_mp3(run: Path) -> Path:
    mp3 = find_mp3_optional(run)
    if mp3 is None:
        raise SystemExit(f"找不到 mp3: {run / 'audio'}")
    return mp3


def find_narration(run: Path) -> Path | None:
    audio = run / "audio"
    for name in ("narration_v2_hormone.txt", "narration_chunks.txt"):
        p = audio / name
        if p.exists():
            return p
    cands = sorted(audio.glob("narration*.txt"), reverse=True)
    return cands[0] if cands else None


def find_segs_dir(run: Path) -> Path | None:
    audio = run / "audio"
    for name in ("segs_v2", "segs"):
        d = audio / name
        if d.is_dir() and list(d.glob("c_*.wav")):
            return d
    return None


def parse_chunks(path: Path) -> list[tuple[str, int, list[str]]]:
    """→ (純文字, 停頓ms, 標籤列表)。〔名詞〕括號會剝掉。"""
    chunks: list[tuple[str, int, list[str]]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw or raw.startswith("#"):
            continue
        m = LINE_RE.match(raw)
        body, pause = (m.group(1).strip(), int(m.group(2))) if m else (raw, 400)
        tags = TAG_TOKEN_RE.findall(body)
        body = TAG_RE.sub("", body).strip()
        body, _ = strip_keep_markup(body)
        body = re.sub(r"\*+", "", body)
        if not body:
            continue
        pause = max(200, min(pause, 800))
        chunks.append((body, pause, tags))
    if chunks:
        t, p, tags = chunks[-1]
        chunks[-1] = (t, min(p, 280), tags)
    return chunks


def ensure_scene_library() -> None:
    """scene/ 若空則生種子配圖。"""
    scene_dir = ASSETS / "scene"
    scene_dir.mkdir(parents=True, exist_ok=True)
    if list(scene_dir.glob("*.png")):
        return
    seed = Path(__file__).resolve().parent / "seed_scene_art.py"
    if seed.exists():
        subprocess.run([sys.executable, str(seed)], check=False)


def pick_scene_stem(tags: list[str], text: str) -> str:
    """依關鍵詞優先、激素次之，選大配圖。"""
    for pat, stem in SCENE_KEYWORDS:
        if pat.search(text):
            return stem
    for tag in tags:
        if tag in TAG_SCENE:
            return TAG_SCENE[tag]
    return "hook"


def resolve_scene_png(stem: str) -> Path | None:
    p = ASSETS / "scene" / f"{stem}.png"
    return p if p.is_file() else None


def scene_icons(
    tags: list[str], text: str
) -> list[tuple[str, tuple[int, int, int], Path | None]]:
    """應景小圖標（最多 3）：(字元, 色, 庫 PNG 或 None)。"""
    out: list[tuple[str, tuple[int, int, int], Path | None]] = []
    seen: set[str] = set()
    for tag in tags:
        if tag in TAG_ICON and tag not in seen:
            glyph, color = TAG_ICON[tag]
            out.append((glyph, color, resolve_icon_png("hormone", tag)))
            seen.add(tag)
    for pat, stem, glyph, color in KEYWORD_ICONS:
        if pat.search(text) and stem not in seen:
            out.append((glyph, color, resolve_icon_png("keyword", stem)))
            seen.add(stem)
        if len(out) >= 3:
            break
    if not out:
        out.append(("◆", (180, 186, 194), None))
    return out[:3]


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def media_duration(path: Path) -> float:
    """音訊／影片秒數；優先 ffprobe，否則解析 ffmpeg -i（本機常無 ffprobe）。"""
    try:
        r = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if r.returncode == 0 and (r.stdout or "").strip():
            return float(r.stdout.strip())
    except (ValueError, OSError):
        pass
    try:
        r = subprocess.run(
            ["ffmpeg", "-i", str(path)],
            capture_output=True,
            text=True,
            check=False,
        )
        m = re.search(
            r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)",
            r.stderr or "",
        )
        if m:
            h, mi, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
            return h * 3600 + mi * 60 + s
    except (ValueError, OSError):
        pass
    return 0.0


def find_title(run: Path) -> str:
    """封面／標題：優先【標題】兩行大標（名｜關鍵字）；勿吃【標題建議】長鉤或口播開場。"""
    yt = run / "deliver" / "yt_title_desc.txt"
    if yt.exists():
        lines = yt.read_text(encoding="utf-8").splitlines()
        # 硬優先：【標題】（勿吃「標題建議」長鉤／英文 slug）
        for i, line in enumerate(lines):
            s = line.strip()
            if s == "【標題】" or s in ("標題：", "標題:"):
                if i + 1 < len(lines):
                    t = lines[i + 1].strip()[:100]
                    if t:
                        return t
        # 次選：含「標題」但不含建議／說明，且下一行有｜
        for i, line in enumerate(lines):
            if "標題" in line and "建議" not in line and "說明" not in line and i + 1 < len(lines):
                t = lines[i + 1].strip()[:100]
                if "｜" in t or "|" in t:
                    return t
    # 禁止把口播「哈囉，國際視野…」當封面大標
    return "國際視野"


def detect_series(run: Path) -> str:
    """probe＝熱集；evergreen＝長尾／人物檔。"""
    name = run.name.lower()
    if "evergreen" in name or name.endswith("-frame") or "_frame" in name:
        return "evergreen"
    if "probe" in name:
        return "probe"
    readme = run / "README.md"
    if readme.exists():
        t = readme.read_text(encoding="utf-8")
        if "evergreen" in t.lower() or "長尾" in t or "人物檔" in t:
            return "evergreen"
    return "probe"


def paste_portrait_circle(
    base: "Image.Image",
    portrait: Path,
    cx: int,
    cy: int,
    diameter: int,
) -> None:
    """把 Commons 等公開頭像裁成圓形貼上（不擋正中歌詞區）。"""
    from PIL import Image, ImageDraw

    src = Image.open(portrait).convert("RGBA")
    side = min(src.width, src.height)
    left = (src.width - side) // 2
    top = (src.height - side) // 2
    crop = src.crop((left, top, left + side, top + side)).resize(
        (diameter, diameter), Image.Resampling.LANCZOS
    )
    mask = Image.new("L", (diameter, diameter), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, diameter - 1, diameter - 1), fill=255)
    ring = Image.new("RGBA", (diameter + 8, diameter + 8), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse(
        (0, 0, diameter + 7, diameter + 7), outline=(255, 255, 255, 210), width=4
    )
    base.paste(ring, (cx - diameter // 2 - 4, cy - diameter // 2 - 4), ring)
    base.paste(crop, (cx - diameter // 2, cy - diameter // 2), mask)


def portrait_centers(n: int, width: int, diameter: int, gap: int = 28) -> list[int]:
    """回傳各圓框中心 x；單人＝畫面中線，雙人並排。"""
    if n <= 1:
        return [width // 2]
    span = diameter * 2 + gap
    left_cx = width // 2 - span // 2 + diameter // 2
    right_cx = left_cx + diameter + gap
    return [left_cx, right_cx]


def paste_portraits_row(
    base: "Image.Image",
    portraits: list[Path],
    width: int,
    cy: int,
    diameter: int,
    gap: int = 28,
) -> list[int]:
    """單人置中；雙人並排。回傳各圓 cx（貼簽各自置中用）。"""
    imgs = [p for p in portraits if p and p.is_file()][:2]
    if not imgs:
        return []
    cxs = portrait_centers(len(imgs), width, diameter, gap=gap)
    for p, cx in zip(imgs, cxs):
        paste_portrait_circle(base, p, cx, cy, diameter)
    return cxs


def split_portrait_labels(raw: str | None, n: int) -> list[str]:
    """雙人貼簽：用 ×／｜ 切開，每人一條；× 只給大標用、不共用一行貼簽。"""
    if not raw or n <= 0:
        return []
    t = raw.strip()
    if n == 1:
        return [t]
    parts: list[str] = []
    for token in (" × ", "×", " ｘ ", "｜", "|", " / ", "/"):
        if token in t:
            parts = [p.strip() for p in t.split(token) if p.strip()]
            break
    if len(parts) >= n:
        return parts[:n]
    # 切不開就整串只給第一個，其餘空
    out = [t] + [""] * (n - 1)
    return out[:n]


def _text_width(draw, text: str, font) -> int:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0]


def wrap_portrait_label(
    raw: str,
    font,
    max_width: int,
    draw,
    max_lines: int = 2,
    *,
    ellipsis: bool = True,
) -> list[str]:
    """人名／品牌貼簽：超寬最多折兩行（優先在 ·／／空白切開）。
    ellipsis=False＝封面大標用：禁「Emma Walm…」截名（應靠留白／斷行裝下）。"""
    t = (raw or "").strip()
    if not t:
        return []
    if max_width <= 0 or _text_width(draw, t, font) <= max_width:
        return [t]

    def ok(s: str) -> bool:
        return bool(s) and _text_width(draw, s, font) <= max_width

    # 語意切：名 · 公司／品牌；封面常見「中文名 English」
    for sep in (" · ", "·", " ／ ", "／", " / ", "/", "｜", "|", " "):
        if sep not in t:
            continue
        left, right = t.split(sep, 1)
        left, right = left.strip(), right.strip()
        if not left or not right:
            continue
        # 右側仍超寬 → 再拆一次（例：沃爾瑪／沃爾頓家族）
        if not ok(right) and max_lines >= 2:
            for sep2 in ("／", "/", " · ", "·", " "):
                if sep2 in right:
                    a, b = [p.strip() for p in right.split(sep2, 1)]
                    # 兩行裝不下三截 → 併成兩行：名｜公司＋其餘
                    line1, line2 = left, f"{a}{sep2.strip() or '／'}{b}".strip()
                    if ok(line1) and ok(line2):
                        return [line1, line2]
                    break
        if ok(left) and ok(right):
            return [left, right]
        # 封面大標：僅「略」超寬才收（≤8%）；大溢位繼續找更好切點（禁誤切中間點·）
        if (
            not ellipsis
            and ok(left)
            and right
            and _text_width(draw, right, font) <= max_width * 1.08
        ):
            return [left, right]

    # 近中點硬切兩行（避把單字撕太碎：至少留 2 字）
    n = len(t)
    mid = max(2, min(n - 2, n // 2))
    best: list[str] | None = None
    best_score = 10**9
    for i in range(2, n - 1):
        a, b = t[:i].strip(), t[i:].strip()
        if not a or not b:
            continue
        if ok(a) and ok(b):
            score = abs(i - mid)
            if score < best_score:
                best_score = score
                best = [a, b]
    if best:
        return best

    # 仍超 → 第一行塞到 max_width，其餘第二行（可再截）
    acc = ""
    for ch in t:
        trial = acc + ch
        if ok(trial):
            acc = trial
        else:
            rest = t[len(acc) :].strip()
            if acc and rest:
                # 第二行仍超寬：貼簽可截尾…；封面大標禁截名
                if not ok(rest) and ellipsis:
                    cut = rest
                    while len(cut) > 1 and not ok(cut + "…"):
                        cut = cut[:-1]
                    rest = (cut + "…") if cut != rest else cut
                return [acc, rest]
            break
    return [t]


def make_cover_png(
    title: str,
    out: Path,
    width: int = 1280,
    height: int = 720,
    lyrics_mode: bool = False,
    series: str = "probe",
    hero_topic: bool = False,
    portrait: Path | None = None,
    portraits: list[Path] | None = None,
    portrait_label: str | None = None,
) -> None:
    from PIL import Image, ImageDraw, ImageFont

    port_list: list[Path] = []
    if portraits:
        port_list = [p for p in portraits if p and p.is_file()][:2]
    elif portrait and portrait.is_file():
        port_list = [portrait]
    dual = len(port_list) >= 2

    # 熱集偏暖黑；長尾偏冷藍黑 —— 一眼可分
    bg = (18, 12, 10) if series == "probe" else (10, 14, 22)
    accent = (232, 120, 64) if series == "probe" else (88, 160, 220)
    img = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(img)
    # 2026-11-15：封面禁上下黃／橘色條（Studio 縮圖乾淨黑底）
    font_paths = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
    ]
    font_path = next((p for p in font_paths if Path(p).exists()), None)

    def load(size: int):
        if font_path:
            try:
                return ImageFont.truetype(font_path, size, index=0)
            except OSError:
                return ImageFont.load_default()
        return ImageFont.load_default()

    series_label = "本集熱點 PROBE" if series == "probe" else "人物檔／長尾 EVERGREEN"

    def center_text(text: str, font, y: int, fill) -> int:
        """畫一行置中字，回傳下一行 y。"""
        bbox = draw.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        x = (width - tw) // 2
        draw.text((x, y), text, font=font, fill=fill)
        return y + th + 12

    def text_at_cx(text: str, font, cx: int, y: int, fill) -> int:
        """文字以 cx 水平置中（雙圓各自貼簽）。"""
        if not text:
            return 0
        bbox = draw.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text((cx - tw // 2, y), text, font=font, fill=fill)
        return th

    def topic_hook(raw: str) -> str:
        """縮圖只用冒號前主句；保留｜供兩行標題。"""
        t = (raw or "").strip()
        for sep in ("：", ":", "？", "?"):
            if sep in t:
                left = t.split(sep)[0].strip()
                if left:
                    t = left
                break
        return t or "國際視野"

    def wrap_topic(raw: str, max_chars: int) -> list[str]:
        """主題詞換行：｜優先切兩行（封面中下大字）；避免把詞從中間撕開。"""
        t = topic_hook(raw)
        soft_marks = set(" 　，、／/vsVS")
        # 先按｜／vs切開成人話兩段（對齊「上頭像、中下兩行大標」）
        for token in ("｜", "|", "／", " vs ", " VS ", " vs", "vs "):
            if token in t:
                parts = [p.strip() for p in t.split(token) if p.strip()]
                if 1 < len(parts) <= 3:
                    return parts[:3]
        lines: list[str] = []
        buf = ""
        i = 0
        while i < len(t):
            ch = t[i]
            buf += ch
            i += 1
            soft = ch in soft_marks
            if soft and len(buf.strip()) >= max(3, max_chars - 2):
                lines.append(buf.strip())
                buf = ""
                continue
            if len(buf) < max_chars:
                continue
            # 硬切：若下一字是中文名字常見續接且 buf 很短，多吞 1～2 字湊整
            while i < len(t) and len(buf) < max_chars + 2 and t[i] not in soft_marks:
                # 不把「遜」「椅」等單字甩去下一行若本行只差 1～2
                if len(t) - i <= 2:
                    buf += t[i]
                    i += 1
                else:
                    break
            lines.append(buf.strip())
            buf = ""
        if buf.strip():
            if lines and len(buf.strip()) <= 2:
                lines[-1] += buf.strip()
            else:
                lines.append(buf.strip())
        return [ln for ln in lines if ln][:3] or [t[:max_chars]]

    if lyrics_mode and not hero_topic:
        # 播放中底圖：上部圓框 icon＋貼簽；中下部留給歌詞（無大字關鍵字、無底部小圓標）
        brand = "國際視野"
        brand_font = load(28 if height > width else 34)
        center_text(brand, brand_font, 48 if height > width else 28, (140, 144, 150))
        if port_list:
            # 雙圓＝與單人同徑／同貼簽相對位置；每人名置中在各自圓下
            # 2026-11-20：豎片大頭 400、人名貼簽 72（原 360/36；人眼調）
            diam = 400 if height > width else 180
            if dual and height > width and diam * 2 + 28 > width - 40:
                diam = (width - 40 - 28) // 2
            label_font = load(72 if height > width else 28)
            label_gap = 18 if height > width else 12
            labels = split_portrait_labels(portrait_label, len(port_list))
            label_line_gap = 10 if height > width else 6
            # 單人≈全寬安全區；雙人≈各圓寬＋間隙
            label_max_w = (width - 120) if not dual else max(diam + 24, (width - 56) // 2)
            wrapped: list[list[str]] = [
                wrap_portrait_label(lb_txt, label_font, label_max_w, draw)
                for lb_txt in labels
            ]
            label_h = 0
            for lines in wrapped:
                if not lines:
                    continue
                h = 0
                for i, ln in enumerate(lines):
                    lb = draw.textbbox((0, 0), ln, font=label_font)
                    h += lb[3] - lb[1]
                    if i:
                        h += label_line_gap
                label_h = max(label_h, h)
            brand_floor = 48 + 40 if height > width else 28 + 36
            # 2026-11-16：播放中圓框下移 5%H（封面 hero 錨點不動）
            shift_down = int(height * 0.05) if height > width else 0
            upper_bot = int(height * 0.42) + shift_down
            block_h = diam + (label_gap + label_h if label_h else 0)
            top = brand_floor + 8 + shift_down
            if top + block_h > upper_bot:
                top = max(brand_floor + shift_down, upper_bot - block_h)
            cy = top + diam // 2
            cxs = paste_portraits_row(img, port_list, width, cy, diam)
            if wrapped and cxs:
                ly = top + diam + label_gap
                for cx, lines in zip(cxs, wrapped):
                    yy = ly
                    for ln in lines:
                        th = text_at_cx(ln, label_font, cx, yy, (200, 204, 210))
                        yy += th + label_line_gap
    elif lyrics_mode and hero_topic:
        # 封面硬版式：上部 2/5 放「圖＋貼簽」整塊置中；下部 3/5 放大標整塊置中
        # 2026-11-15：icon 下移 10%H、大標上移 10%H（縮上下空白、更貼中）
        brand = "國際視野"
        # 左右留白須裝下固定 120 字級拉丁名（Emma Walmsley≈915px｜禁再縮字）
        safe_l, safe_r = (72, 72) if height > width else (100, 120)
        usable_w = width - safe_l - safe_r
        brand_font = load(28 if height > width else 34)
        topic_fs = 120 if height > width else 64
        max_chars = 7 if height > width else 12
        # 錨點：icon 0.30H、大標 0.60H（相對舊 0.20／0.70 各移 10%H）
        upper_mid = int(height * 0.30)
        lower_mid = int(height * 0.60)
        upper_bot = int(height * 0.55)  # 放寬，避免置中後被夾回
        lower_top = int(height * 0.45)
        lower_bot = height

        # 品牌小字貼上區頂，不進上區塊置中計算
        center_text(brand, brand_font, 48 if height > width else 28, (140, 144, 150))

        # 雙圓與單人同徑／同貼簽間距；人名各自置中在圓下（× 只出現在大標）
        # 2026-11-20：封面大頭／人名與播放中同規 400／72（原 420／42 → 人名明顯偏小）
        diam = 400 if height > width else 200
        if dual and height > width and diam * 2 + 28 > width - 48:
            diam = (width - 48 - 28) // 2
        label_font = load(72 if height > width else 30)
        label_gap = 18 if height > width else 14
        labels = split_portrait_labels(portrait_label, len(port_list) if port_list else 0)
        label_line_gap = 10 if height > width else 6
        label_max_w = (width - 120) if not dual else max(diam + 24, (width - 56) // 2)
        wrapped: list[list[str]] = [
            wrap_portrait_label(lb_txt, label_font, label_max_w, draw) for lb_txt in labels
        ]
        label_h = 0
        for lines in wrapped:
            if not lines:
                continue
            h = 0
            for i, ln in enumerate(lines):
                lb = draw.textbbox((0, 0), ln, font=label_font)
                h += lb[3] - lb[1]
                if i:
                    h += label_line_gap
            label_h = max(label_h, h)
        # 上區塊＝圓＋間距＋貼簽，整組以 upper_mid 為心
        upper_block_h = diam + (label_gap + label_h if label_h else 0)
        upper_block_top = upper_mid - upper_block_h // 2
        # 不撞品牌字
        brand_floor = 48 + 40 if height > width else 28 + 36
        if upper_block_top < brand_floor:
            upper_block_top = brand_floor
        if upper_block_top + upper_block_h > upper_bot - 12:
            upper_block_top = max(brand_floor, upper_bot - 12 - upper_block_h)
        cy = upper_block_top + diam // 2
        cxs: list[int] = []
        if port_list:
            cxs = paste_portraits_row(img, port_list, width, cy, diam)
        if wrapped and cxs:
            label_y = upper_block_top + diam + label_gap
            for cx, lines in zip(cxs, wrapped):
                yy = label_y
                for ln in lines:
                    th = text_at_cx(ln, label_font, cx, yy, (200, 204, 210))
                    yy += th + label_line_gap

        # 硬｜2026-11-23：封面大標固定字級（禁縮字）；｜切段後超寬再折行
        # 例「艾瑪·沃姆斯利 Emma Walmsley｜排名與員工」→ 中文名／英文名／關鍵字（最多 3 行）
        import re as _re

        topic_font = load(topic_fs)

        def wrap_topic_segment(part: str) -> list[str]:
            s = (part or "").strip()
            if not s:
                return []
            if _text_width(draw, s, topic_font) <= usable_w:
                return [s]
            # 優先：中文名（可含·）＋空白＋Latin 全名（勿先切中間點·）
            m = _re.match(r"^([\u4e00-\u9fff·．.、]+)\s+([A-Za-z].*)$", s)
            if m:
                a, b = m.group(1).strip(), m.group(2).strip()
                if a and b:
                    return [a, b]
            return wrap_portrait_label(
                s,
                topic_font,
                usable_w,
                draw,
                max_lines=2,
                ellipsis=False,
            )

        name_h, beat_h, date_h = parse_studio_title(title)
        dated_cover = bool(date_h)
        topic_runs: list[tuple[str, bool]] = []
        if dated_cover or (name_h and beat_h):
            for ln in wrap_topic_segment(name_h):
                topic_runs.append((ln, False))
            for ln in wrap_topic_segment(beat_h):
                topic_runs.append((ln, False))
            if date_h:
                topic_runs.append((date_h, True))
        else:
            topic_lines: list[str] = []
            for part in wrap_topic(title, max_chars=max_chars):
                topic_lines.extend(wrap_topic_segment(part))
                if len(topic_lines) >= 3:
                    break
            topic_lines = [ln for ln in topic_lines if ln][:3] or [
                topic_hook(title)[: max_chars * 2]
            ]
            topic_runs = [(ln, False) for ln in topic_lines]

        gap = 22 if height > width else 12
        date_step = 24
        date_font = load(max(56, topic_fs - 2 * date_step))
        measured: list[tuple[str, int, int, object, tuple[int, int, int]]] = []
        for ln, is_date in topic_runs:
            if not ln:
                continue
            font = date_font if is_date else topic_font
            fill = (200, 204, 210) if is_date else (255, 255, 255)
            bbox = draw.textbbox((0, 0), ln, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            measured.append((ln, tw, th, font, fill))
        block_h = sum(m[2] for m in measured) + gap * max(0, len(measured) - 1)
        # 大標整塊以 lower_mid 為心
        y_topic = lower_mid - block_h // 2
        if y_topic < lower_top + 24:
            y_topic = lower_top + 24
        if y_topic + block_h > lower_bot - 80:
            y_topic = max(lower_top + 24, lower_bot - 80 - block_h)
        for ln, tw, th, font, fill in measured:
            x = (width - tw) // 2
            draw.text((x, y_topic), ln, font=font, fill=fill)
            y_topic += th + gap
    else:
        brand = "國際視野"
        line2 = title[:32]
        fb, f2 = load(72), load(36)
        for text, font, y, fill in (
            (series_label, load(36), height // 2 - 120, accent),
            (brand, fb, height // 2 - 60, (255, 255, 255)),
            (line2, f2, height // 2 + 30, (180, 186, 194)),
        ):
            bbox = draw.textbbox((0, 0), text, font=font)
            x = (width - (bbox[2] - bbox[0])) // 2
            draw.text((x, y), text, font=font, fill=fill)
        if port_list:
            paste_portraits_row(img, port_list, width, 120, 120 if dual else 140, gap=20)
    img.save(out)


def make_badge_png(glyph: str, color: tuple[int, int, int], out: Path, size: int = 112) -> None:
    """圓形小圖標 PNG（PIL，免費）。"""
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    pad = 4
    draw.ellipse((pad, pad, size - pad, size - pad), fill=(*color, 230))
    draw.ellipse((pad, pad, size - pad, size - pad), outline=(255, 255, 255, 200), width=3)
    font_paths = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Apple Symbols.ttf",
        "/System/Library/Fonts/Supplemental/Symbol.ttf",
    ]
    font = None
    for fp in font_paths:
        if Path(fp).exists():
            try:
                font = ImageFont.truetype(fp, 54, index=0)
                break
            except OSError:
                continue
    if font is None:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), glyph, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((size - tw) / 2 - bbox[0], (size - th) / 2 - bbox[1] - 2), glyph, font=font, fill=(15, 18, 22, 255))
    img.save(out)


_PUNCT_ONLY = set("。！？；、，：:…—－-」』）)】》〗〕〉》\"'· %")
# 行首禁則：成對尾標／句讀不可落行首（例：…繩」講 → 禁行首「」；可略超字寬｜與匯報同規）
_LEADING_PUNCT = set("。！？；、，：:…—－-」』）)】》〗〕〉》\"'·～~%、")
# 行末禁則：成對頭標不可落行末（例：卻把「｜你家… → 「推到下行首｜與匯報同規）
_TRAILING_OPEN = set("「『（(【〔〖《〈")
_SOFT_BREAK = set("，、：:）)』」")
_HARD_END = set("。！？；")
# 拉丁詞（含 AI、Meta、Facebook、WhatsApp；含全形 ＡＩ；含重音 Botín／José）整詞保留，禁止中間硬切
# 全形英數常見於口播稿，若當單字元切會變成「Ａ\NＩ」（Shorts 血淚）
# 重音字母（í／ñ／ü…）若不納入，會拆成 Botí\Nn（博廷片血淚｜2026-11-22）
_LATIN_WORD_RE = re.compile(
    r"(?:[A-Za-z0-9À-ÖØ-öø-ÿ]|[\uFF10-\uFF19\uFF21-\uFF3A\uFF41-\uFF5A])"
    r"(?:[A-Za-z0-9À-ÖØ-öø-ÿ'.+#_-]|[\uFF10-\uFF19\uFF21-\uFF3A\uFF41-\uFF5A])*"
)

_KEEP_PHRASES_CACHE: list[str] | None = None
_KEEP_PHRASES_PATH: Path | None = None
_LYRICS_CFG_CACHE: dict[str, Any] | None = None
_LYRICS_REQUIRED_KEYS = ("keep_phrases", "pad_line", "min_phrase_len", "ass_line_join")


def load_lyrics_config(path: Path | None = None) -> dict[str, Any]:
    """正本：ops/template/WEEK/lyrics.config.json（缺檔／缺鍵＝硬失敗；禁 py hardcode）。"""
    global _LYRICS_CFG_CACHE
    cfg_path = path or _LYRICS_CONFIG
    if _LYRICS_CFG_CACHE is not None and path is None:
        return _LYRICS_CFG_CACHE
    if not cfg_path.is_file():
        raise FileNotFoundError(
            f"缺歌詞設定檔：{cfg_path}（正本 ops/template/WEEK/lyrics.config.json）"
        )
    try:
        data = json.loads(cfg_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"歌詞設定檔無法讀取：{cfg_path}｜{exc}") from exc
    if not isinstance(data, dict):
        raise RuntimeError(f"歌詞設定檔格式錯誤（須 object）：{cfg_path}")
    for key in _LYRICS_REQUIRED_KEYS:
        if key not in data or data.get(key) is None:
            raise RuntimeError(f"歌詞設定缺鍵 {key!r}：{cfg_path}")
        val = data[key]
        # pad_line 可為全形空白（strip 會變空）；其餘字串禁空
        if isinstance(val, str) and key != "pad_line" and not val.strip():
            raise RuntimeError(f"歌詞設定鍵 {key!r} 空白：{cfg_path}")
    try:
        int(data["min_phrase_len"])
    except (TypeError, ValueError) as exc:
        raise RuntimeError(f"歌詞設定 min_phrase_len 須為整數：{cfg_path}") from exc
    if path is None:
        _LYRICS_CFG_CACHE = data
    return data


def _lyrics_pad_line(cfg: dict[str, Any] | None = None) -> str:
    return str((cfg or load_lyrics_config()).get("pad_line") or "")


def _lyrics_min_phrase_len(cfg: dict[str, Any] | None = None) -> int:
    return int((cfg or load_lyrics_config())["min_phrase_len"])


def _lyrics_ass_join(cfg: dict[str, Any] | None = None) -> str:
    return str((cfg or load_lyrics_config())["ass_line_join"])


def _keep_phrases_path(cfg: dict[str, Any] | None = None) -> Path:
    cfg = cfg or load_lyrics_config()
    rel = str(cfg.get("keep_phrases") or "").strip()
    p = Path(rel)
    if not p.is_absolute():
        p = OUT / p
    return p


def _load_keep_phrases() -> list[str]:
    """長詞優先；唯一權威＝lyrics.config.json → keep_phrases 檔。"""
    global _KEEP_PHRASES_CACHE, _KEEP_PHRASES_PATH
    path = _keep_phrases_path()
    if _KEEP_PHRASES_CACHE is not None and _KEEP_PHRASES_PATH == path:
        return _KEEP_PHRASES_CACHE
    if not path.is_file():
        raise FileNotFoundError(f"缺歌詞整詞表：{path}（見 lyrics.config.json keep_phrases）")
    phrases: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        phrases.append(s)
    # 去重、長詞優先（匹配時先咬長的）
    uniq = sorted(set(phrases), key=lambda p: (-len(p), p))
    _KEEP_PHRASES_CACHE = uniq
    _KEEP_PHRASES_PATH = path
    return uniq


def _halfwidth_latin(s: str) -> str:
    """全形英數 → 半形，方便整詞匹配與畫面顯示。"""
    out: list[str] = []
    for ch in s:
        o = ord(ch)
        if 0xFF10 <= o <= 0xFF19:
            out.append(chr(o - 0xFF10 + ord("0")))
        elif 0xFF21 <= o <= 0xFF3A:
            out.append(chr(o - 0xFF21 + ord("A")))
        elif 0xFF41 <= o <= 0xFF5A:
            out.append(chr(o - 0xFF41 + ord("a")))
        else:
            out.append(ch)
    return "".join(out)


def _keep_phrase_set() -> set[str]:
    return set(_load_keep_phrases())


def _is_atomic_token(tok: str) -> bool:
    """拉丁整詞或中文整詞（只認 lyrics.config keep_phrases）——換行不從中間切開。"""
    if not tok:
        return False
    if _LATIN_WORD_RE.fullmatch(tok):
        return True
    min_len = _lyrics_min_phrase_len()
    if len(tok) >= min_len and tok in _keep_phrase_set():
        return True
    return False


def _join_lyric_page(page: list[str]) -> str:
    """以 config ass_line_join 接行；keep 整詞跨行則併行（參數只認 lyrics.config.json）。"""
    cfg = load_lyrics_config()
    pad = _lyrics_pad_line(cfg)
    join_with = _lyrics_ass_join(cfg)
    min_len = _lyrics_min_phrase_len(cfg)
    lines = [str(ln) for ln in (page or [])]
    if len(lines) <= 1:
        return lines[0] if lines else ""
    phrases = [p for p in _load_keep_phrases() if len(p) >= min_len]
    changed = True
    while changed and len(lines) > 1:
        changed = False
        i = 0
        while i < len(lines) - 1:
            left, right = lines[i], lines[i + 1]
            # 佔位行不併
            if not left.replace(pad, "").strip() or not right.replace(pad, "").strip():
                i += 1
                continue
            joined = left + right
            boundary = len(left)
            hit = False
            for phrase in phrases:
                start = 0
                while True:
                    j = joined.find(phrase, start)
                    if j < 0:
                        break
                    if j < boundary < j + len(phrase):
                        lines[i] = joined
                        del lines[i + 1]
                        changed = True
                        hit = True
                        break
                    start = j + 1
                if hit:
                    break
            if hit:
                break
            i += 1
    return join_with.join(lines)


def _clause_tokens(clause: str) -> list[str]:
    """切成：中文整詞（只認 lyrics.config keep_phrases）｜拉丁整詞｜單字／標點。

    〔〕只去括／防黏字；不併入 keep（整詞權威唯 config 指向的表）。
    """
    clause, _marked = strip_keep_markup(clause)
    clause = _halfwidth_latin(clause)
    keep = _load_keep_phrases()
    tokens: list[str] = []
    i = 0
    n = len(clause)
    while i < n:
        hit = None
        for phrase in keep:
            if clause.startswith(phrase, i):
                hit = phrase
                break
        if hit:
            tokens.append(hit)
            i += len(hit)
            continue
        m = _LATIN_WORD_RE.match(clause, i)
        if m:
            tokens.append(m.group(0))
            i = m.end()
            continue
        tokens.append(clause[i])
        i += 1
    return tokens


def split_clauses(text: str) -> list[str]:
    """依句號／問嘆／分號／清單項切成完整子句（標點留在句尾）。"""
    t = text.strip()
    for mark in ("一：", "二：", "三：", "四：", "五："):
        t = t.replace(mark, f"\n{mark}")
    clauses: list[str] = []
    for block in t.split("\n"):
        block = block.strip()
        if not block:
            continue
        buf = ""
        for ch in block:
            buf += ch
            if ch in _HARD_END:
                piece = buf.strip()
                if piece:
                    clauses.append(piece)
                buf = ""
        if buf.strip():
            clauses.append(buf.strip())
    return clauses


def _is_punct_token(tok: str) -> bool:
    """整段都是禁行首標點（含 ——）。"""
    return bool(tok) and all(c in _LEADING_PUNCT for c in tok)


def _merge_orphan_punct(lines: list[str]) -> list[str]:
    """標點不孤行：行首禁則＋行末成對頭標禁則（可略超字寬｜與匯報 lyric_pages 同規）。"""
    out: list[str] = []
    for ln in lines:
        ln = ln.strip()
        if not ln:
            continue
        # 行首連續標點／成對尾標 → 黏上句（硬｜2026-11-16／22）
        while out and ln and ln[0] in _LEADING_PUNCT:
            out[-1] += ln[0]
            ln = ln[1:]
        if not ln:
            continue
        if out and all(c in _PUNCT_ONLY for c in ln):
            out[-1] += ln
        else:
            out.append(ln)
    # 行末成對頭標 → 推到下一行首
    i = 0
    while i < len(out) - 1:
        while out[i] and out[i][-1] in _TRAILING_OPEN:
            ch = out[i][-1]
            out[i] = out[i][:-1]
            out[i + 1] = ch + out[i + 1]
        if not out[i]:
            out.pop(i)
            continue
        i += 1
    # 頭標下推後再掃一次行首禁則
    fixed: list[str] = []
    for ln in out:
        while fixed and ln and ln[0] in _LEADING_PUNCT:
            fixed[-1] += ln[0]
            ln = ln[1:]
        if ln:
            fixed.append(ln)
    return fixed


def wrap_clause(clause: str, width: int) -> list[str]:
    """單句內換行：中文行硬上限 width；拉丁／中文整詞不拆（可略超 width 獨行）。
    標點跟上一字走，禁止出現在下一行開頭。"""
    clause = clause.strip()
    if not clause:
        return []
    tokens = _clause_tokens(clause)
    # ——／… 當原子，避免「—\N—」
    merged: list[str] = []
    i = 0
    while i < len(tokens):
        if (
            i + 1 < len(tokens)
            and tokens[i] in "—－"
            and tokens[i + 1] in "—－"
        ):
            merged.append(tokens[i] + tokens[i + 1])
            i += 2
            continue
        if i + 1 < len(tokens) and tokens[i] == "…" and tokens[i + 1] == "…":
            merged.append("……")
            i += 2
            continue
        merged.append(tokens[i])
        i += 1
    tokens = merged
    lines: list[str] = []
    buf_toks: list[str] = []

    def buf_len() -> int:
        return sum(len(t) for t in buf_toks)

    def flush_buf() -> None:
        """吐出 buf；整詞原子不切開；其餘可軟斷。"""
        nonlocal buf_toks
        if not buf_toks:
            return
        # 若整段剛好一個原子整詞 → 獨行（可略超 width）
        if len(buf_toks) == 1 and _is_atomic_token(buf_toks[0]):
            lines.append(buf_toks[0])
            buf_toks = []
            return
        # 依 token 再裝進 ≤width 的行；原子 token 不從中間切；標點不開新行
        row: list[str] = []
        row_n = 0
        for tok in buf_toks:
            tlen = len(tok)
            if not row:
                row = [tok]
                row_n = tlen
                # 單原子超寬：仍整詞獨行
                if _is_atomic_token(tok) and tlen > width:
                    lines.append(tok)
                    row, row_n = [], 0
                continue
            # 標點永遠黏本行（略超寬也接受）
            if _is_punct_token(tok):
                row.append(tok)
                row_n += tlen
                continue
            if row_n + tlen <= width:
                row.append(tok)
                row_n += tlen
                continue
            # 行滿：優先在軟斷點拆（只動非原子尾巴的字元列）
            piece = "".join(row)
            if len(piece) > width and not any(_is_atomic_token(t) for t in row):
                # 純字元串：沿用軟斷（切在標點後）
                i = 0
                while i < len(piece):
                    if i + width >= len(piece):
                        lines.append(piece[i:])
                        break
                    window = piece[i : i + width]
                    cut = width
                    for j in range(len(window) - 1, max(1, width // 3) - 1, -1):
                        if window[j] in _SOFT_BREAK or window[j] in "—－」』）)、，":
                            cut = j + 1
                            break
                    lines.append(piece[i : i + cut])
                    i += cut
            else:
                lines.append(piece)
            row = [tok]
            row_n = tlen
            if _is_atomic_token(tok) and tlen > width:
                lines.append(tok)
                row, row_n = [], 0
        if row:
            lines.append("".join(row))
        buf_toks = []

    for tok in tokens:
        if not buf_toks:
            buf_toks = [tok]
            continue
        # 標點跟當前行，不因超寬先 flush
        if _is_punct_token(tok):
            buf_toks.append(tok)
            continue
        if buf_len() + len(tok) <= width:
            buf_toks.append(tok)
            continue
        flush_buf()
        buf_toks = [tok]
    flush_buf()
    return _merge_orphan_punct(lines)


def layout_clause_pages(text: str, width: int = 11, max_per_page: int = 5) -> list[list[str]]:
    """
    斷句顯示：以完整子句為單位排版與分頁。
    - 盡量同句同頁；句太長則依 max_per_page 硬切多頁（禁整句堆成 10+ 行頂到頭像）
    - 不截斷、不加省略號；標點不孤行
    """
    if max_per_page < 1:
        max_per_page = 1
    clauses = split_clauses(text)
    wrapped = [wrap_clause(c, width) for c in clauses]
    wrapped = [w for w in wrapped if w]
    if not wrapped:
        return [[]]

    pages: list[list[str]] = []
    cur: list[str] = []
    cur_n = 0
    for clause_lines in wrapped:
        n = len(clause_lines)
        # 單句超過上限：切成多頁（硬上限；豎片大字會往上長，頂到圓框）
        if n > max_per_page:
            if cur:
                pages.append(cur)
                cur, cur_n = [], 0
            pages.extend(paginate_lines(clause_lines, max_per_page))
            continue
        if cur_n and cur_n + n > max_per_page:
            pages.append(cur)
            cur, cur_n = [], 0
        cur.extend(clause_lines)
        cur_n += n
    if cur:
        pages.append(cur)
    return pages


def layout_lyrics_lines(text: str, width: int = 11) -> list[str]:
    """扁平行列表（相容舊呼叫）；實際出片用 layout_clause_pages。"""
    pages = layout_clause_pages(text, width=width, max_per_page=999)
    return [ln for page in pages for ln in page]


def paginate_lines(lines: list[str], max_per_page: int) -> list[list[str]]:
    """後備：僅在已是斷好的行上打包；仍合併標點孤行。"""
    lines = _merge_orphan_punct(lines)
    if not lines:
        return [[]]
    if max_per_page < 1:
        max_per_page = 1
    return [lines[i : i + max_per_page] for i in range(0, len(lines), max_per_page)]


def _lyric_page_content_weight(page: list[str]) -> int:
    pad = _lyrics_pad_line()
    w = 0
    for ln in page:
        t = ln.replace(pad, "").strip()
        if t:
            w += max(1, len(t))
    return max(1, w)


def fix_lyrics_page_lines(lines: list[str], fixed: int) -> list[str]:
    """豎片固定 N 行／頁；不足 N 在上緣補佔位，最底行與滿頁對齊（Alignment=2）。"""
    if fixed < 1:
        return lines
    pad = _lyrics_pad_line()
    chunk = list(lines[:fixed])
    while len(chunk) < fixed:
        chunk.insert(0, pad)
    return chunk


def ass_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "(").replace("}", ")")


def ass_time(sec: float) -> str:
    if sec < 0:
        sec = 0
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        s += 1
        cs = 0
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def build_cues(
    chunks: list[tuple[str, int, list[str]]], segs: Path | None
) -> list[
    tuple[
        float,
        float,
        str,
        list[tuple[str, tuple[int, int, int], Path | None]],
        str,
    ]
]:
    """→ (start, end, text, icons, scene_stem)"""
    cues = []
    t = 0.0
    for i, (text, pause_ms, tags) in enumerate(chunks):
        if segs:
            wav = segs / f"c_{i:03d}.wav"
            if not wav.exists():
                wav = segs / f"c_{i:02d}.wav"
            dur = wav_duration(wav) if wav.exists() else max(1.2, len(text) * SEC_PER_CHAR)
        else:
            dur = max(1.2, len(text) * SEC_PER_CHAR)
        start, end = t, t + dur
        icons = scene_icons(tags, text)
        cues.append((start, end, text, icons, pick_scene_stem(tags, text)))
        t = end + pause_ms / 1000.0
    return cues


def write_ass(
    cues: list[
        tuple[
            float,
            float,
            str,
            list[tuple[str, tuple[int, int, int], Path | None]],
            str,
        ]
    ],
    path: Path,
    font: str,
    series: str = "probe",
    width: int = 1280,
    height: int = 720,
    vertical: bool = False,
    time_offset: float = 0.0,
) -> None:
    # 豎屏＝Shorts 安全區：頂瀏海／返回列、右讚分享欄、底標題訂閱列都會蓋畫面
    if vertical:
        # 上部圓框 icon；歌詞貼中下部（Alignment=2 底中）
        # 65+／手機：字級 120；每行約 8 字；每頁固定 4 行（長句硬切｜2026-11-26）
        fs, fs_series = 120, 40
        margin_l, margin_r = 48, 80  # 收側邊以塞下 8×120
        margin_v = 300  # 距底；給上方圓框＋貼簽留空
        wrap_w, max_lines = 8, 4
        lyrics_align = 2
        series_ml, series_mr, series_mv = 120, 150, 48
    else:
        fs, fs_series = 68, 42
        margin_l = margin_r = 64
        margin_v = 88
        wrap_w, max_lines = 14, 4
        lyrics_align = 5
        series_ml, series_mr, series_mv = 40, 40, 48
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Lyrics,{font},{fs},&H00FFFFFF,&H000000FF,&H00101010,&HEE000000,-1,0,0,0,100,100,1,0,3,0,0,{lyrics_align},{margin_l},{margin_r},{margin_v},1
Style: Series,{font},{fs_series},&H0000A0E8,&H000000FF,&H00101010,&H00000000,-1,0,0,0,100,100,0,0,1,2,0,8,{series_ml},{series_mr},{series_mv},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    off = max(0.0, time_offset)
    # 豎屏播放已有圓框＋品牌，不再疊「本集熱點」以免蓋住上圓
    if cues and not vertical:
        series_text = "本集熱點｜錢與權" if series == "probe" else "人物檔／長尾｜錢與權"
        color_tag = r"{\c&H4878E8&}" if series == "probe" else r"{\c&HDC9058&}"
        t0, t1 = cues[0][0] + off, cues[-1][1] + off
        lines.append(
            f"Dialogue: 1,{ass_time(t0)},{ass_time(t1)},Series,,0,0,0,,{color_tag}{ass_escape(series_text)}\n"
        )
    for start, end, text, _icons, _scene in cues:
        pages = layout_clause_pages(ass_escape(text), width=wrap_w, max_per_page=max_lines)
        dur = max(0.05, end - start)
        # 依字數比例分配畫面時間，避免均分導致字比語音快
        if vertical:
            pages = [fix_lyrics_page_lines(p, max_lines) for p in pages]
        weights = [_lyric_page_content_weight(page) for page in pages]
        total_w = sum(weights) or 1
        cursor = start + off
        end_o = end + off
        for i, page in enumerate(pages):
            if i == len(pages) - 1:
                pe = end_o
            else:
                pe = cursor + dur * (weights[i] / total_w)
                # 單頁至少 ~0.7s，避免閃太快
                pe = max(pe, cursor + 0.7)
                pe = min(pe, end_o - 0.05 * (len(pages) - i - 1))
            body = _join_lyric_page(page)
            lines.append(
                f"Dialogue: 0,{ass_time(cursor)},{ass_time(pe)},Lyrics,,0,0,0,,{body}\n"
            )
            cursor = pe
    path.write_text("".join(lines), encoding="utf-8")


def pick_ass_font() -> str:
    """ASS Fontname｜正本 lyrics.config.json → ass.font（禁 hardcode）。"""
    try:
        ass = load_lyrics_config().get("ass") or {}
        font = str(ass.get("font") or "").strip()
        if font:
            return font
    except Exception:  # noqa: BLE001
        pass
    return "PingFang TC"


def mux_with_art(
    image: Path,
    mp3: Path,
    out_mp4: Path,
    ass: Path,
    scenes: list[tuple[Path, float, float]],
    badges: list[tuple[Path, float, float]],
    vertical: bool = False,
    title_card: Path | None = None,
    title_sec: float = 0.0,
) -> None:
    """主圖＋ASS＋小圖標；可選片頭標題卡（頭像＋大標題，給 Shorts 封面幀）。"""
    use_scenes = False  # 硬關：不再疊 ops/assets/icons/scene
    # loop 靜圖在 filter_complex 下 -shortest 常失效 → 依語音硬切時長（不改音訊內容）
    audio_dur = media_duration(mp3)
    if audio_dur <= 0:
        audio_dur = 180.0
    out_dur = audio_dur + (title_sec if title_card is not None and title_sec > 0 else 0.0)
    if vertical and out_dur >= SHORTS_MAX_SEC:
        raise SystemExit(
            f"豎片遺留模式超長：{out_dur:.2f}s ≥ {SHORTS_MAX_SEC:.0f}s "
            f"(audio={audio_dur:.2f} title={title_sec})。"
            "預設應橫板匯報規格（禁 --vertical）。"
        )
    if not vertical and out_dur <= WEEK_MIN_SEC:
        raise SystemExit(
            f"橫板時長不足：{out_dur:.2f}s ≤ {WEEK_MIN_SEC:.0f}s "
            f"(audio={audio_dur:.2f} title={title_sec})。"
            "匯報規格須口播＞180s；請加厚講稿後重跑 TTS／編片。"
        )
    t_flag = f"{out_dur:.3f}"

    cmd: list[str] = [
        "ffmpeg", "-y",
        "-loop", "1", "-t", t_flag, "-i", str(image),
        "-i", str(mp3),
    ]
    title_inp: int | None = None
    next_inp = 2
    if title_card is not None and title_sec > 0:
        cmd += ["-loop", "1", "-t", t_flag, "-i", str(title_card)]
        title_inp = next_inp
        next_inp += 1
    if use_scenes:
        for spath, _, _ in scenes:
            cmd += ["-loop", "1", "-t", t_flag, "-i", str(spath)]
    for bpath, _, _ in badges:
        cmd += ["-loop", "1", "-t", t_flag, "-i", str(bpath)]

    ass_esc = str(ass).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    fc_parts = [f"[0:v]ass={ass_esc}[base]"]
    prev = "base"
    inp = next_inp
    # 片頭：標題卡蓋住歌詞底（客戶端抓前幾幀＝封面）；音訊前補靜音對齊
    if title_inp is not None:
        fc_parts.append(
            f"[{prev}][{title_inp}:v]overlay=x=0:y=0:enable='lt(t\\,{title_sec:.3f})'[tc]"
        )
        prev = "tc"
        delay_ms = int(round(title_sec * 1000))
        fc_parts.append(f"[1:a]adelay={delay_ms}|{delay_ms}[aout]")
        audio_map = "[aout]"
    else:
        audio_map = "1:a"
    if use_scenes:
        scene_y = 72
        scene_scale = 220
        for i, (_, start, end) in enumerate(scenes):
            out = f"s{i}"
            enable = f"between(t\\,{start:.3f}\\,{end:.3f})"
            fc_parts.append(
                f"[{inp}:v]scale={scene_scale}:{scene_scale}:force_original_aspect_ratio=decrease[sc{i}]"
            )
            fc_parts.append(
                f"[{prev}][sc{i}]overlay=x=(main_w-overlay_w)/2:y={scene_y}:enable='{enable}'[{out}]"
            )
            prev = out
            inp += 1
    for i, (_, start, end) in enumerate(badges):
        out = "vout" if i == len(badges) - 1 else f"b{i}"
        enable = f"between(t\\,{start:.3f}\\,{end:.3f})"
        badge_y = "main_h-overlay_h-48" if vertical else "main_h-overlay_h-36"
        fc_parts.append(
            f"[{prev}][{inp}:v]overlay=x=(main_w-overlay_w)/2:y={badge_y}:enable='{enable}'[{out}]"
        )
        prev = out
        inp += 1
    if prev == "base" and title_inp is None:
        prev = "base"

    filter_complex = ";".join(fc_parts)
    cmd += [
        "-filter_complex", filter_complex,
        "-map", f"[{prev}]",
        "-map", audio_map,
        "-c:v", "libx264", "-tune", "stillimage", "-preset", "ultrafast",
        "-c:a", "aac", "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        "-t", t_flag,
        "-shortest",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)


def mux(image: Path, mp3: Path, out_mp4: Path, ass: Path | None = None) -> None:
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", str(image),
        "-i", str(mp3),
        "-c:v", "libx264", "-tune", "stillimage", "-preset", "ultrafast",
        "-c:a", "aac", "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        "-shortest",
        "-movflags", "+faststart",
    ]
    if ass is not None:
        ass_esc = str(ass).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
        cmd += ["-vf", f"ass={ass_esc}"]
    cmd.append(str(out_mp4))
    subprocess.run(cmd, check=True)


def main() -> None:
    if not shutil.which("ffmpeg"):
        raise SystemExit("需要本機 ffmpeg")
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--image", type=Path, default=None)
    ap.add_argument("--mp3", type=Path, default=None)
    ap.add_argument("--title", type=str, default=None)
    ap.add_argument(
        "--lyrics",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="預設開：當前語音文字＋應景圖標（免費）",
    )
    ap.add_argument(
        "--icons",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="預設關：底部激素／關鍵詞小圓標多餘（2026-11-14）；要疊再 --icons",
    )
    ap.add_argument(
        "--vertical",
        action="store_true",
        help="遺留 9:16 豎屏（預設橫板 1920×1080 匯報；正常製片禁開）",
    )
    ap.add_argument(
        "--portrait",
        type=Path,
        default=None,
        help="Commons 等公開頭像；預設讀 run/assets/portrait*.jpg",
    )
    ap.add_argument(
        "--portrait-label",
        type=str,
        default=None,
        help="頭像下方姓名／頭銜（成片小字、縮圖可較大）",
    )
    args = ap.parse_args()
    run: Path = args.run
    series = detect_series(run)
    mp3 = args.mp3 or find_mp3(run)
    title = args.title or find_title(run)
    deliver = run / "deliver"
    deliver.mkdir(parents=True, exist_ok=True)
    vw, vh = (
        (1080, 1920) if args.vertical else (WEEK_FRAME_W, WEEK_FRAME_H)
    )
    out_mp4 = deliver / ("yt_upload_vertical.mp4" if args.vertical else "yt_upload.mp4")
    # 禁無頭（硬｜2026-11-19）：無圓框頭像不得出片；緊急才 ALLOW_NO_PORTRAIT=1
    portraits = require_portrait(run, explicit=args.portrait, context=str(run))
    portrait = portraits[0] if portraits else None
    portrait_label = (args.portrait_label or "").strip() or None
    if not portrait_label:
        portrait_label = resolve_portrait_label(run)

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        cover = args.image
        title_card_path: Path | None = None
        if cover is None:
            cover = td_path / "cover.png"
            # 播放中：上部圓框 icon＋貼簽；中下部歌詞（無封面大字）
            make_cover_png(
                title,
                cover,
                width=vw,
                height=vh,
                lyrics_mode=args.lyrics,
                series=series,
                hero_topic=False,
                portraits=portraits if (args.vertical and args.lyrics) else None,
                portrait_label=portrait_label if (args.vertical and args.lyrics) else None,
            )
            # 封面圖只產檔給 Studio 縮圖欄；禁止燒進片子／加時長（硬｜2026-11-14）
            if args.vertical and args.lyrics:
                thumb = deliver / "thumb.jpg"
                preview = deliver / "cover_preview_topic.png"
                make_cover_png(
                    title,
                    preview,
                    width=vw,
                    height=vh,
                    lyrics_mode=True,
                    series=series,
                    hero_topic=True,
                    portraits=portraits,
                    portrait_label=portrait_label,
                )
                from PIL import Image

                Image.open(preview).convert("RGB").save(
                    thumb, "JPEG", quality=92, optimize=True
                )
                # 不設 title_card_path：縮圖另上傳，不進成片
                title_card_path = None

        if not args.lyrics:
            mux(cover, mp3, out_mp4, None)
        else:
            narr = find_narration(run)
            if not narr:
                raise SystemExit("歌詞模式需要 audio/narration_*.txt")
            chunks = parse_chunks(narr)
            segs = find_segs_dir(run)
            cues = build_cues(chunks, segs)
            card_sec = 0.0  # 封面不加進片子
            ass_path = deliver / ("lyrics_vertical.ass" if args.vertical else "lyrics.ass")
            write_ass(
                cues, ass_path, pick_ass_font(), series=series,
                width=vw, height=vh, vertical=args.vertical,
                time_offset=card_sec,
            )
            ass_tmp = td_path / "lyrics.ass"
            ass_tmp.write_text(ass_path.read_text(encoding="utf-8"), encoding="utf-8")

            badges: list[tuple[Path, float, float]] = []
            lib_hits = 0
            if args.icons:
                for i, (start, end, _text, icons, _scene_stem) in enumerate(cues):
                    glyph, color, lib = icons[0]
                    if lib is not None:
                        bpath = lib
                        lib_hits += 1
                    else:
                        bpath = td_path / f"badge_{i:02d}.png"
                        make_badge_png(glyph, color, bpath, size=96 if args.vertical else 80)
                    badges.append((bpath, start + card_sec, end + card_sec))
            # 豎片：播放底圖＋歌詞；無片頭封面卡（時長＝語音）
            if args.vertical and args.lyrics:
                mux_with_art(
                    cover, mp3, out_mp4, ass_tmp, [], badges,
                    vertical=args.vertical,
                    title_card=None,
                    title_sec=0.0,
                )
                print(
                    f"icon library hits={lib_hits}/{len(badges)} "
                    f"(badges={'on' if args.icons else 'off'}) title_card=off"
                )
            elif args.icons:
                mux_with_art(
                    cover, mp3, out_mp4, ass_tmp, [], badges,
                    vertical=args.vertical,
                    title_card=None,
                    title_sec=0.0,
                )
            else:
                mux(cover, mp3, out_mp4, ass_tmp)
            print(
                f"lyrics cues={len(cues)} icons={args.icons} series={series} "
                f"vertical={args.vertical} segs={'yes' if segs else 'estimate'}"
            )

    print(f"wrote {out_mp4}")
    print(f"mp3={mp3.name} title={title} series={series} size={vw}x{vh}")


if __name__ == "__main__":
    main()
