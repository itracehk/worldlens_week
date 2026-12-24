#!/usr/bin/env python3
"""故事全景腦圖（P04）｜本機邏輯圖必備｜華麗版外 AI 選配。

正本：deliver/story_panorama.v1.json
預覽：deliver/story_panorama_preview.svg
外 AI：deliver/story_panorama_fancy_prompt.md → 手交 deliver/story_panorama_fancy.png
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

SCHEMA = "worldlens.story_panorama/v1"
JSON_NAME = "story_panorama.v1.json"
SVG_NAME = "story_panorama_preview.svg"
SVG_HTML_NAME = "story_panorama_preview.html"
FANCY_PROMPT_NAME = "story_panorama_fancy_prompt.md"
DRAW_PROMPT_NAME = "story_panorama_draw_prompt.md"
FANCY_PNG_NAME = "story_panorama_fancy.png"
OUTSOURCE_MEDIA_DIR = "outsource_media"
GOOGLE_JPG_NAME = "story_panorama_google.jpg"
GOOGLE_PROMPT_EXPORT_NAME = "story_panorama_google_prompt.txt"
_MEDIA_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}
_PROMPT_EXTS = {".txt", ".md"}

_SKIP_WORDS = frozenset(
    {
        "這一",
        "第二",
        "如果",
        "今天",
        "本案",
        "香港",
        "美元",
        "億美元",
        "聽眾",
        "家庭",
        "主婦",
        "國際",
        "視野",
        "匯報",
        "橫板",
        "長片",
        "目標",
        "時長",
    }
)


def deliver_dir(run: Path) -> Path:
    return run / "deliver"


def outsource_media_dir(run: Path) -> Path:
    """CapCut 正本：deliver/outsource_media/（寫入預設）。"""
    return deliver_dir(run) / OUTSOURCE_MEDIA_DIR


def outsource_media_legacy_dir(run: Path) -> Path:
    """舊路徑 goods/week/<slug>/outsource_media/（僅相容讀取）。"""
    return run / OUTSOURCE_MEDIA_DIR


def outsource_media_roots(run: Path) -> list[Path]:
    """列檔順序：deliver 正本 → 根目錄舊址。"""
    roots: list[Path] = []
    primary = outsource_media_dir(run)
    legacy = outsource_media_legacy_dir(run)
    if primary.is_dir():
        roots.append(primary)
    if legacy.is_dir() and legacy.resolve() != primary.resolve():
        roots.append(legacy)
    if not roots:
        roots.append(primary)
    return roots


def _iter_outsource_files(run: Path) -> list[Path]:
    out: list[Path] = []
    for root in outsource_media_roots(run):
        if not root.is_dir():
            continue
        for p in sorted(root.iterdir()):
            if not p.is_file():
                continue
            if p.name.startswith("."):
                continue
            out.append(p)
    return out


def json_path(run: Path) -> Path:
    return deliver_dir(run) / JSON_NAME


def svg_path(run: Path) -> Path:
    return deliver_dir(run) / SVG_NAME


def svg_html_path(run: Path) -> Path:
    return deliver_dir(run) / SVG_HTML_NAME


def fancy_prompt_path(run: Path) -> Path:
    return deliver_dir(run) / FANCY_PROMPT_NAME


def draw_prompt_path(run: Path) -> Path:
    return deliver_dir(run) / DRAW_PROMPT_NAME


def fancy_png_path(run: Path) -> Path:
    return deliver_dir(run) / FANCY_PNG_NAME


def google_jpg_path(run: Path) -> Path:
    return outsource_media_dir(run) / GOOGLE_JPG_NAME


def google_prompt_export_path(run: Path, *, filename: str = "") -> Path:
    """預設檔名僅為匯出方便；讀現況請用 resolve_google_prompt_file。"""
    name = Path(str(filename or "").strip()).name or GOOGLE_PROMPT_EXPORT_NAME
    return outsource_media_dir(run) / name


def _is_outsource_prompt_file(p: Path) -> bool:
    if not p.is_file():
        return False
    if p.suffix.lower() not in _PROMPT_EXTS:
        return False
    return p.name.lower() != "readme.md"


def list_outsource_prompt_files(run: Path) -> list[Path]:
    """問法 .txt／.md（deliver／舊 outsource_media）。"""
    seen: set[str] = set()
    out: list[Path] = []
    for p in _iter_outsource_files(run):
        if not _is_outsource_prompt_file(p):
            continue
        if p.name in seen:
            continue
        seen.add(p.name)
        out.append(p)
    return sorted(out, key=lambda x: (x.parent.name, x.name))


def resolve_google_prompt_file(run: Path) -> Path | None:
    """讀／複製用：有預設名優先，否則目錄內最新問法檔。"""
    cands = list_outsource_prompt_files(run)
    if not cands:
        return None
    for p in cands:
        if p.name == GOOGLE_PROMPT_EXPORT_NAME:
            return p
    return max(cands, key=lambda x: x.stat().st_mtime)


def read_google_prompt_on_disk(run: Path) -> tuple[str, Path | None]:
    p = resolve_google_prompt_file(run)
    if not p:
        return "", None
    return p.read_text(encoding="utf-8", errors="replace").strip(), p


def _google_panorama_ask_from_doorplate(raw: str) -> str:
    """取「問法（定稿｜匯出）」整段（序號選單；實戰每輪單貼一條）。"""
    m = re.search(
        r"##\s*問法（定稿｜匯出）\s*\n+```\n(.*?)```",
        raw,
        re.DOTALL,
    )
    if m:
        return m.group(1).strip()
    m = re.search(
        r"##\s*問法（定稿[^\n]*\n+```\n(.*?)```",
        raw,
        re.DOTALL,
    )
    if m:
        return m.group(1).strip()
    m = re.search(r"```\n(.*?)```", raw, re.DOTALL)
    return m.group(1).strip() if m else ""


def build_google_panorama_export(run: Path) -> tuple[str, str]:
    """Gemini 複製段：僅問法（一輪一圖；講稿另附 narration 檔）。"""
    pkg = Path(__file__).resolve().parent
    md = pkg / "prompts" / "故事全景Google講稿問法.md"
    ask = ""
    if md.is_file():
        raw = md.read_text(encoding="utf-8", errors="replace")
        ask = _google_panorama_ask_from_doorplate(raw)
    run = run.resolve()
    narr_rel = ""
    try:
        from make_yt_video import find_narration  # noqa: WPS433

        narr_p = find_narration(run)
        if narr_p and narr_p.is_file():
            from flash_shot_pieces import out_rel  # noqa: WPS433

            narr_rel = out_rel(narr_p)
    except Exception:  # noqa: BLE001
        narr_p = run / "audio" / "narration_v2_hormone.txt"
        if narr_p.is_file():
            narr_rel = f"goods/week/{run.name}/audio/narration_v2_hormone.txt"
    if not ask:
        ask = (
            "（附件）narration_v2_hormone.txt\n"
            "根據講稿內容 畫圖\n"
            "視覺：暗色調（錢·權·色）｜深底 #141820、淺字、霧金點綴\n"
            "輸出格式 圖片 16:9\n"
            "精簡字數\n"
            "頂部不要標題，掏空160pixel 透明底\n\n"
            "1）只要畫出 人物 「家族關係」 圖，不需要其他內容，搜索線上數據，"
            "補充人物 「職位」 和 「年齡」\n\n"
            "2）只要畫出 「資產」 分佈 圖，不需要其他內容\n\n"
            "3）只要畫出 人物 之間 「離」「合」 的 力量聯繫 圖， 不需要其他內容\n\n"
            "4）畫出 「人」 「錢」 「法」「理」 聯繫 全景圖，"
            "「人」 「錢」 「法」「理」 分列"
        )
    return ask.strip(), narr_rel


def write_google_panorama_export(run: Path, *, filename: str = "") -> Path:
    from goods_write_archive import write_text  # noqa: WPS433

    text, _ = build_google_panorama_export(run)
    dest = google_prompt_export_path(run, filename=filename)
    return write_text(
        dest,
        text + "\n",
        note="story_panorama_google_prompt",
    ) or dest


def list_outsource_panorama_media(run: Path) -> list[Path]:
    """CapCut 圖／PDF（deliver/outsource_media；檔名不定）。"""
    out: list[Path] = []
    seen: set[str] = set()
    for p in _iter_outsource_files(run):
        if _is_outsource_prompt_file(p):
            continue
        if p.suffix.lower() not in _MEDIA_EXTS:
            continue
        if p.stat().st_size < 64:
            continue
        key = f"{p.parent.resolve()}::{p.name}"
        if key in seen:
            continue
        seen.add(key)
        out.append(p)
    return sorted(out, key=lambda x: (x.parent.as_posix(), x.name))


def resolve_google_panorama_image(run: Path) -> Path | None:
    """選配：最新一張 CapCut 圖（deliver/outsource_media）。"""
    cands = list_outsource_panorama_media(run)
    if not cands:
        return None
    names = (
        GOOGLE_JPG_NAME,
        "story_panorama_google.png",
        "story_panorama_google.webp",
        "story_panorama_google.pdf",
    )
    for n in names:
        for p in cands:
            if p.name == n:
                return p
    return max(cands, key=lambda x: x.stat().st_mtime)


def save_google_panorama_upload(run: Path, data: bytes, *, filename: str = "") -> Path:
    """外 AI 回圖 → outsource_media/（覆寫前 archive）。"""
    from goods_write_archive import prepare_replace  # noqa: WPS433

    if not data or len(data) < 64:
        raise ValueError("empty_upload")
    raw_name = Path(str(filename or "")).name
    ext = Path(raw_name).suffix.lower()
    if ext in (".jpeg",):
        ext = ".jpg"
    if ext not in _MEDIA_EXTS:
        ext = ".jpg"
    om = outsource_media_dir(run)
    om.mkdir(parents=True, exist_ok=True)
    if raw_name and raw_name not in ("upload", "blob", "file") and len(raw_name) > 2:
        dest = om / raw_name
        if dest.suffix.lower() not in _MEDIA_EXTS:
            dest = om / f"{dest.stem}{ext}"
    else:
        dest = om / f"story_panorama_google{ext}"
    prepare_replace(dest, note="story_panorama_google_upload")
    dest.write_bytes(data)
    return dest


def empty_doc(title: str = "") -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "title": title,
        "logic_weight": "simple",
        "summary": "聽完整集口播後腦內總圖（邏輯聯繫為主；非多格漫畫）",
        "nodes": [],
        "edges": [],
        "panoramas": [],
    }


def load_doc(run: Path) -> dict[str, Any] | None:
    p = json_path(run)
    if not p.is_file() or p.stat().st_size < 8:
        return None
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return raw if isinstance(raw, dict) else None


def has_local_panorama(run: Path) -> bool:
    doc = load_doc(run)
    if not doc:
        return False
    nodes = doc.get("nodes")
    return isinstance(nodes, list) and len(nodes) > 0


def fancy_verified_path(run: Path) -> Path:
    """華麗 png 須對過 13+ 邊後才允許 workshop 顯示。"""
    return deliver_dir(run) / "story_panorama_fancy.verified"


def has_fancy_png(run: Path) -> bool:
    p = fancy_png_path(run)
    return p.is_file() and p.stat().st_size > 500


def has_fancy_panorama(run: Path) -> bool:
    return has_fancy_png(run) and fancy_verified_path(run).is_file()


def _topic_title(run: Path) -> str:
    p = run / "topic" / "CURRENT.md"
    if not p.is_file():
        return ""
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line.startswith("#"):
            return re.sub(r"^#+\s*", "", line).strip()
    return ""


def _narration_text(run: Path) -> str:
    try:
        from make_yt_video import find_narration  # noqa: WPS433

        np = find_narration(run)
        if np and np.is_file():
            return np.read_text(encoding="utf-8", errors="replace")[:16000]
    except Exception:  # noqa: BLE001
        pass
    return ""


def _strip_md(s: str) -> str:
    s = re.sub(r"`[^`]*`", "", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"^#+\s*", "", s.strip())
    return re.sub(r"\s+", " ", s).strip()


def _is_good_label(s: str) -> bool:
    if not s or len(s) < 2:
        return False
    low = s.lower()
    junk = (
        "slug",
        "studio_",
        "library",
        "gate",
        "lock",
        "chat ",
        "prompt",
        "vs public",
        "可空",
    )
    if any(j in low for j in junk):
        return False
    if re.search(r"[_*`]|\*\*", s):
        return False
    if re.fullmatch(r"[\d\-.]+", s):
        return False
    if "CELEB" in s.upper() or re.search(r"20\d{2}-\d{2}-\d{2}_", s):
        return False
    cjk = len(re.findall(r"[\u4e00-\u9fff]", s))
    return cjk >= 2


def _short_label(s: str, n: int = 22) -> str:
    s = _strip_md(s)
    if len(s) <= n:
        return s
    return s[: n - 1] + "…"


def _split_topic_bits(s: str) -> list[str]:
    out: list[str] = []
    for part in re.split(r"[｜|、；;]", s):
        part = _strip_md(part)
        if not _is_good_label(part):
            continue
        if part in out:
            continue
        out.append(part[:48])
    return out


def _topic_field_lines(text: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        m = re.match(r"^-\s*\*\*([^*]+)\*\*[：:]\s*(.+)$", line)
        if m:
            fields[m.group(1).strip()] = m.group(2).strip()
            continue
        if line.startswith("- ") and "：" in line[2:8]:
            pass
    return fields


def _bullet_points(text: str, limit: int = 5) -> list[str]:
    out: list[str] = []
    in_list = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("- **階段要點"):
            in_list = True
            continue
        if in_list and s.startswith("- **") and "階段要點" not in s:
            in_list = False
        if not in_list:
            continue
        if not s.startswith("- "):
            continue
        body = _strip_md(s[2:])
        if not _is_good_label(body):
            continue
        short = _short_label(body, 28)
        if short not in out:
            out.append(short)
        if len(out) >= limit:
            break
    return out


def bootstrap(run: Path) -> dict[str, Any]:
    """$0 從選題結構欄位抽節點（禁掃講稿碎字｜人眼必改）。"""
    head_title = _topic_title(run) or run.name
    topic_text = ""
    tp = run / "topic" / "CURRENT.md"
    if tp.is_file():
        topic_text = tp.read_text(encoding="utf-8", errors="replace")[:12000]
    fields = _topic_field_lines(topic_text)
    studio = _strip_md(fields.get("studio_title", "") or fields.get("階段名稱", ""))
    core_label = _short_label(studio or fields.get("主線一句", "") or head_title, 36)
    doc = empty_doc(core_label)
    doc["title"] = core_label
    summary = _strip_md(fields.get("主線一句", ""))
    if summary:
        doc["summary"] = _short_label(summary, 120)

    nodes: list[dict[str, Any]] = [
        {"id": "core", "kind": "event", "label": core_label, "media_ref": ""},
    ]
    edges: list[dict[str, str]] = []
    seen: set[str] = {core_label}

    def _add(nid: str, kind: str, label: str) -> None:
        label = _short_label(label, 24)
        if not _is_good_label(label) or label in seen:
            return
        if len(nodes) >= 10:
            return
        seen.add(label)
        nodes.append({"id": nid, "kind": kind, "label": label, "media_ref": ""})

    hero = fields.get("主角", "")
    for i, bit in enumerate(_split_topic_bits(hero)[:3]):
        kind = "person" if i == 0 or "家族" not in bit else "org"
        _add(f"p{i+1}", kind, bit)

    tags = fields.get("行業標籤", "")
    for i, bit in enumerate(_split_topic_bits(tags)[:2]):
        _add(f"g{i+1}", "object", bit)

    # 固定戲眼（若選題有寫）
    stage = _strip_md(fields.get("階段名稱", ""))
    if _is_good_label(stage) and stage not in seen:
        _add("stage", "event", stage)

    for i, pt in enumerate(_bullet_points(topic_text, limit=4)):
        _add(f"b{i+1}", "event", pt)

    # 講稿不廣掃；只補選題未寫的對立軸（可選一句）
    if len(nodes) < 6:
        for key in ("主線一句",):
            line = _strip_md(fields.get(key, ""))
            if line and line not in seen and _is_good_label(line):
                _add("line", "event", line[:28])

    edges.extend(_wire_peer_edges(nodes))
    doc["nodes"] = nodes
    doc["edges"] = edges
    doc["logic_weight"] = "complex" if len(nodes) > 7 else "simple"
    return doc


def _peer_edge_count(edges: list[dict[str, str]], *, core_id: str = "core") -> int:
    n = 0
    for e in edges:
        f = str(e.get("from") or "")
        t = str(e.get("to") or "")
        if f and t and f != core_id and t != core_id:
            n += 1
    return n


def _core_out_count(edges: list[dict[str, str]], *, core_id: str = "core") -> int:
    return sum(1 for e in edges if str(e.get("from") or "") == core_id)


def assert_graph_not_star_only(doc: dict[str, Any]) -> None:
    """AI／人工 json 驗收：禁整圖只有 core 輻射。"""
    nodes = doc.get("nodes") or []
    edges = doc.get("edges") or []
    if len(nodes) < 4 or len(edges) < 3:
        return
    peer = _peer_edge_count(edges)
    if peer < 2:
        raise ValueError(
            "STAR_GRAPH: 節點之間缺少橫向 edges（禁全部只連 core）｜"
            f"peer_edges={peer} need≥2"
        )
    if _core_out_count(edges) > 2 and peer < 3:
        raise ValueError(
            "STAR_GRAPH: core 出邊過多且橫向關係不足｜"
            "core 至多 2 條出邊，其餘連在節點之間"
        )


def _wire_peer_edges(nodes: list[dict[str, Any]]) -> list[dict[str, str]]:
    """規則草稿用：盡量橫向串關係，少連 core。"""
    out: list[dict[str, str]] = []
    rest = [n for n in nodes if str(n.get("id")) != "core"]
    if not rest:
        return out
    persons = [n for n in rest if str(n.get("kind")) in ("person", "org")]
    others = [n for n in rest if n not in persons]
    order = persons + others
    if order:
        out.append({"from": "core", "to": str(order[0]["id"]), "label": ""})
    for i in range(len(order) - 1):
        a, b = str(order[i]["id"]), str(order[i + 1]["id"])
        lbl = "對立" if str(order[i].get("kind")) == "person" else "牽連"
        out.append({"from": a, "to": b, "label": lbl})
    if len(persons) >= 2 and others:
        out.append(
            {
                "from": str(persons[0]["id"]),
                "to": str(others[0]["id"]),
                "label": "爭奪",
            }
        )
    if len(others) >= 2:
        out.append(
            {
                "from": str(others[0]["id"]),
                "to": str(others[1]["id"]),
                "label": "制裁",
            }
        )
    return out


_KIND_STYLE: dict[str, tuple[str, str]] = {
    "person": ("#fffbeb", "#d97706"),
    "org": ("#fff7ed", "#ea580c"),
    "object": ("#eff6ff", "#2563eb"),
    "event": ("#ecfdf5", "#059669"),
    "topic": ("#f1f5f9", "#64748b"),
}

_WAHAHA_LAYER_IDS = [
    ["core"],
    ["zqh"],
    ["will_feb", "handnote"],
    ["zfl", "mar23", "sibs"],
    ["hsbc", "trust"],
    ["hkcourt", "hzcourt"],
]


def _layers_from_edges(
    nodes: list[dict[str, Any]], edges: list[dict[str, Any]]
) -> list[list[str]]:
    from collections import defaultdict, deque

    ids = [str(n.get("id") or "") for n in nodes if n.get("id")]
    idset = set(ids)
    adj: dict[str, list[str]] = defaultdict(list)
    indeg = {i: 0 for i in ids}
    for e in edges:
        f, t = str(e.get("from") or ""), str(e.get("to") or "")
        if f in idset and t in idset and f != t:
            adj[f].append(t)
            indeg[t] += 1
    start = [i for i in ids if indeg[i] == 0]
    if "core" in idset:
        start = ["core"] + [i for i in start if i != "core"]
    if not start:
        start = ids[:1]
    layer_idx: dict[str, int] = {}
    q: deque[tuple[str, int]] = deque((s, 0) for s in start)
    while q:
        n, d = q.popleft()
        layer_idx[n] = max(layer_idx.get(n, 0), d)
        for t in adj[n]:
            q.append((t, d + 1))
    max_l = max(layer_idx.values(), default=0)
    layers: list[list[str]] = [[] for _ in range(max_l + 1)]
    for i in ids:
        layers[layer_idx.get(i, 0)].append(i)
    return [row for row in layers if row]


def _layout_positions(
    nodes: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    width: int,
    height: int,
) -> dict[str, tuple[float, float]]:
    idset = {str(n.get("id") or "") for n in nodes}
    layers: list[list[str]] = []
    if all(all(nid in idset for nid in row) for row in _WAHAHA_LAYER_IDS):
        layers = [list(row) for row in _WAHAHA_LAYER_IDS]
    else:
        layers = _layers_from_edges(nodes, edges)
    placed = {nid for row in layers for nid in row}
    rest = [str(n.get("id")) for n in nodes if str(n.get("id")) not in placed]
    if rest:
        layers.append(rest)
    positions: dict[str, tuple[float, float]] = {}
    margin_x = width * 0.07
    top_y = 100.0
    bottom_pad = 70.0
    row_h = (height - top_y - bottom_pad) / max(len(layers), 1)
    for li, row in enumerate(layers):
        y = top_y + row_h * (li + 0.55)
        k = len(row)
        usable = width - 2 * margin_x
        for i, nid in enumerate(row):
            x = margin_x + usable * (i + 1) / (k + 1)
            positions[nid] = (x, y)
    return positions


def _node_box_lines(label: str, *, max_chars: int = 14) -> tuple[str, str]:
    raw = label.strip()
    if len(raw) <= max_chars:
        return raw, ""
    return raw[:max_chars], raw[max_chars : max_chars * 2]


def _arrow_polygon(x2: float, y2: float, dx: float, dy: float, color: str) -> str:
    """實心箭頭（`<img src=*.svg>` 不支援 marker-end 時仍可見）。"""
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length, dy / length
    s, w = 17.0, 9.0
    bx, by = x2 - ux * s, y2 - uy * s
    px, py = -uy, ux
    return (
        f'<polygon fill="{color}" points="'
        f"{x2:.1f},{y2:.1f} "
        f"{bx + px * w:.1f},{by + py * w:.1f} "
        f"{bx - px * w:.1f},{by - py * w:.1f}\"/>"
    )


def _append_edge_label(
    parts: list[str], x: float, y: float, lbl: str, *, edge_i: int
) -> None:
    t = lbl.strip()[:10]
    if not t:
        return
    esc = xml_escape(t)
    w = max(36.0, len(t) * 11 + 10)
    ox = 8.0 if edge_i % 2 == 0 else -8.0
    parts.append(
        f'<rect x="{x - w / 2 + ox:.1f}" y="{y - 10:.1f}" width="{w:.1f}" '
        f'height="18" rx="4" fill="#ffffff" fill-opacity="0.95" stroke="#cbd5e1"/>'
    )
    parts.append(
        f'<text x="{x + ox:.1f}" y="{y + 3:.1f}" text-anchor="middle" '
        f'font-family="sans-serif" font-size="11" font-weight="600" fill="#334155">{esc}</text>'
    )


def render_svg(doc: dict[str, Any], width: int = 2400, height: int = 1500) -> str:
    nodes = [n for n in (doc.get("nodes") or []) if isinstance(n, dict) and n.get("id")]
    edges = [e for e in (doc.get("edges") or []) if isinstance(e, dict)]
    title = xml_escape(str(doc.get("title") or "故事全景"))
    weight = str(doc.get("logic_weight") or "simple")
    positions = _layout_positions(nodes, edges, width, height)
    arrow_parts: list[str] = []
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}">',
        f'<rect width="100%" height="100%" fill="#f8fafc"/>',
        f'<text x="{width/2}" y="32" text-anchor="middle" font-family="sans-serif" '
        f'font-size="20" font-weight="700" fill="#0f172a">{title}</text>',
        f'<text x="{width/2}" y="58" text-anchor="middle" font-family="sans-serif" '
        f'font-size="13" fill="#64748b">P04 本機腦圖｜上→下讀因果｜'
        f'箭頭方向＝關係｜logic={xml_escape(weight)}</text>',
    ]
    box_w, box_h = 228.0, 68.0
    for i, e in enumerate(edges):
        fid, tid = str(e.get("from") or ""), str(e.get("to") or "")
        a = positions.get(fid)
        b = positions.get(tid)
        if not a or not b:
            continue
        dx, dy = b[0] - a[0], b[1] - a[1]
        dist = (dx * dx + dy * dy) ** 0.5 or 1.0
        shrink = min(55.0, dist * 0.12)
        x1 = a[0] + dx / dist * shrink
        y1 = a[1] + dy / dist * shrink
        x2 = b[0] - dx / dist * shrink
        y2 = b[1] - dy / dist * shrink
        stroke = "#0f766e" if fid == "core" else "#64748b"
        parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{stroke}" stroke-width="2.5"/>'
        )
        arrow_parts.append(_arrow_polygon(x2, y2, dx, dy, stroke))
        lbl = str(e.get("label") or "").strip()
        if lbl:
            frac = 0.38 if i % 2 == 0 else 0.62
            mx = a[0] + frac * (b[0] - a[0])
            my = a[1] + frac * (b[1] - a[1])
            _append_edge_label(parts, mx, my, lbl, edge_i=i)
    parts.extend(arrow_parts)
    for node in nodes:
        nid = str(node["id"])
        pos = positions.get(nid)
        if not pos:
            continue
        x, y = pos
        kind = str(node.get("kind") or "event").lower()
        fill, stroke = _KIND_STYLE.get(kind, ("#ffffff", "#64748b"))
        if nid == "core":
            fill, stroke = "#ccfbf1", "#0f766e"
        raw = str(node.get("label") or nid)
        line1, line2 = _node_box_lines(raw)
        parts.append(
            f'<rect x="{x - box_w/2:.1f}" y="{y - box_h/2:.1f}" width="{box_w}" '
            f'height="{box_h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
        )
        parts.append(
            f'<text x="{x:.1f}" y="{y - 6:.1f}" text-anchor="middle" '
            f'font-family="sans-serif" font-size="14" font-weight="600" '
            f'fill="#0f172a">{xml_escape(line1)}</text>'
        )
        if line2:
            parts.append(
                f'<text x="{x:.1f}" y="{y + 14:.1f}" text-anchor="middle" '
                f'font-family="sans-serif" font-size="13" fill="#334155">'
                f"{xml_escape(line2)}</text>"
            )
    parts.append(
        f'<text x="{width - 40}" y="{height - 28}" text-anchor="end" font-size="12" '
        f'fill="#64748b">圖例：人物/組織 金｜物 藍｜事 綠｜總題 青</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


def _prompt_template_path() -> Path:
    return Path(__file__).resolve().parent / "prompts" / "故事全景華麗版外AIprompt.md"


def _draw_anti_template_path() -> Path:
    return Path(__file__).resolve().parent / "prompts" / "故事全景畫圖錯例禁線.md"


def _node_labels(doc: dict[str, Any]) -> dict[str, str]:
    out: dict[str, str] = {}
    for n in doc.get("nodes") or []:
        if not isinstance(n, dict):
            continue
        nid = str(n.get("id") or "").strip()
        if nid:
            out[nid] = str(n.get("label") or nid)
    return out


def _draw_forbidden_lines(doc: dict[str, Any]) -> list[str]:
    """依本集節點 id 產生錯例禁線（生圖常見誤連）。"""
    ids = set(_node_labels(doc))
    lbl = _node_labels(doc)

    def L(nid: str) -> str:
        return lbl.get(nid, nid)

    lines: list[str] = [
        "除清單外不得新增任何有向箭頭。",
        "不得把單一節點（尤其信託／主標）畫成連向全部節點的星形 hub。",
    ]
    if {"handnote", "mar23", "sibs"} <= ids:
        lines.append(
            f"禁：{L('handnote')} → {L('mar23')}（「三信託」須 {L('handnote')} → {L('sibs')}）"
        )
    if {"handnote", "zfl", "will_feb"} <= ids:
        lines.append(
            f"禁：{L('handnote')} → {L('zfl')}｜受益（受益須 {L('will_feb')} → {L('zfl')}）"
        )
    if {"trust", "hkcourt", "hsbc"} <= ids:
        lines.append(
            f"禁：{L('trust')} → {L('hkcourt')}｜凍結（須 {L('hkcourt')} → {L('hsbc')}）"
        )
    if {"trust", "hzcourt"} <= ids:
        lines.append(
            f"禁：{L('trust')} → {L('hzcourt')}｜效力（須 {L('hzcourt')} → {L('trust')}）"
        )
    if {"zfl", "trust", "core"} <= ids:
        main = (
            f"{L('core')} → {L('zqh')}"
            if "zqh" in ids
            else f"{L('core')} 出邊（見清單）"
        )
        lines.append(f"禁：{L('zfl')} → {L('trust')} 標「主線」（主線僅 {main}）")
    return lines


def export_draw_prompt_markdown(doc: dict[str, Any], run: Path) -> str:
    nodes = doc.get("nodes") or []
    edges = doc.get("edges") or []
    lbl = _node_labels(doc)
    anti_tpl = ""
    ap = _draw_anti_template_path()
    if ap.is_file():
        anti_tpl = ap.read_text(encoding="utf-8", errors="replace").strip()
    forbidden = _draw_forbidden_lines(doc)
    body_lines = [
        "# 畫圖 prompt（複製「───開始複製───」段）",
        "",
        "**用法：** ① 上傳 `story_panorama_preview.svg` ② 貼下方複製段 ③ 驗收邊數",
        "",
        "───開始複製───",
        "",
        f"任務：依附件 SVG 拓撲，畫 21:9 繁中關係腦圖。**邏輯與 SVG 完全一致**；好看次要。",
        "單幅；禁 panel；禁增刪節點與箭頭；禁改箭頭方向。",
        "",
        f"## 節點（共 {len(nodes)}）",
    ]
    for i, n in enumerate(nodes, 1):
        if not isinstance(n, dict):
            continue
        body_lines.append(f"{i}. {n.get('label')}")
    body_lines.extend(["", f"## 有向關係（共 {len(edges)} 條｜僅准這些）"])
    for e in edges:
        if not isinstance(e, dict):
            continue
        f_id, t_id = str(e.get("from") or ""), str(e.get("to") or "")
        tag = str(e.get("label") or "").strip()
        body_lines.append(
            f"- {lbl.get(f_id, f_id)} → {lbl.get(t_id, t_id)}"
            + (f"｜{tag}" if tag else "")
        )
    body_lines.extend(["", "## 錯例禁線（畫到＝廢圖）"])
    body_lines.extend(f"- {x}" for x in forbidden)
    body_lines.extend(
        [
            "",
            f"交付 PNG → goods/week/{run.name}/deliver/{FANCY_PNG_NAME}",
            "",
            "───結束複製───",
            "",
            "---",
            "",
            anti_tpl,
        ]
    )
    return "\n".join(body_lines).strip() + "\n"


def export_fancy_prompt_markdown(doc: dict[str, Any], run: Path) -> str:
    tpl_p = _prompt_template_path()
    head = ""
    if tpl_p.is_file():
        head = tpl_p.read_text(encoding="utf-8", errors="replace").strip()
    nodes = doc.get("nodes") or []
    edges = doc.get("edges") or []
    lines = [
        head,
        "",
        "---",
        f"產品ID：{run.name}",
        f"標題：{doc.get('title') or ''}",
        f"logic_weight：{doc.get('logic_weight') or 'simple'}",
        "",
        "## 節點（與本機 JSON 一致｜禁改邏輯）",
    ]
    for n in nodes:
        if not isinstance(n, dict):
            continue
        lines.append(
            f"- `{n.get('id')}`｜{n.get('kind')}｜{n.get('label')}"
            + (f"｜media_ref={n.get('media_ref')}" if n.get("media_ref") else "")
        )
    lines.extend(["", "## 關係"])
    for e in edges:
        if not isinstance(e, dict):
            continue
        lines.append(
            f"- {e.get('from')} → {e.get('to')}"
            + (f"｜{e.get('label')}" if e.get("label") else "")
        )
    n_edge = len(edges)
    lines.extend(
        [
            "",
            f"## 拓撲（硬）｜共 {n_edge} 條有向邊｜禁增刪改",
            f"必附參考：`goods/week/{run.name}/deliver/{SVG_NAME}`（上傳後只換膚）",
            "",
            "## 交付",
            f"單張 PNG → `goods/week/{run.name}/deliver/{FANCY_PNG_NAME}`",
            "驗收：與參考 SVG 逐條對邊；不對＝廢圖。CapCut 邏輯仍以本機 SVG 為準。",
        ]
    )
    return "\n".join(lines).strip() + "\n"


def write_doc(run: Path, doc: dict[str, Any], *, note: str = "story_panorama") -> Path:
    from goods_write_archive import write_text  # noqa: WPS433

    deliver_dir(run).mkdir(parents=True, exist_ok=True)
    body = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    return write_text(json_path(run), body, note=note)


def render_svg_html_page(doc: dict[str, Any]) -> str:
    svg = render_svg(doc)
    return (
        "<!DOCTYPE html>\n<html lang=\"zh-Hant\"><head><meta charset=\"utf-8\"/>"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"/>"
        "<title>故事全景腦圖</title>"
        "<style>html,body{margin:0;background:#f8fafc}"
        "svg{max-width:100%;height:auto;display:block}</style></head><body>"
        f"{svg}</body></html>\n"
    )


def write_svg(run: Path, doc: dict[str, Any], *, note: str = "story_panorama_svg") -> Path:
    from goods_write_archive import write_text  # noqa: WPS433

    deliver_dir(run).mkdir(parents=True, exist_ok=True)
    write_text(svg_path(run), render_svg(doc), note=note)
    write_text(svg_html_path(run), render_svg_html_page(doc), note=note + "_html")
    return svg_path(run)


def write_fancy_prompt(run: Path, doc: dict[str, Any], *, note: str = "story_panorama_prompt") -> Path:
    from goods_write_archive import write_text  # noqa: WPS433

    deliver_dir(run).mkdir(parents=True, exist_ok=True)
    return write_text(
        fancy_prompt_path(run),
        export_fancy_prompt_markdown(doc, run),
        note=note,
    )


def write_draw_prompt(run: Path, doc: dict[str, Any], *, note: str = "story_panorama_draw_prompt") -> Path:
    from goods_write_archive import write_text  # noqa: WPS433

    deliver_dir(run).mkdir(parents=True, exist_ok=True)
    return write_text(
        draw_prompt_path(run),
        export_draw_prompt_markdown(doc, run),
        note=note,
    )


def bootstrap_and_render(run: Path) -> dict[str, Any]:
    doc = bootstrap(run)
    doc["source"] = "bootstrap"
    write_doc(run, doc, note="story_panorama_bootstrap")
    write_svg(run, doc)
    write_fancy_prompt(run, doc)
    write_draw_prompt(run, doc)
    return doc


def _strip_json_fence(text: str) -> str:
    t = (text or "").strip()
    if t.startswith("```"):
        lines = t.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        t = "\n".join(lines).strip()
    return t


def parse_ai_json(text: str) -> dict[str, Any]:
    raw = _strip_json_fence(text)
    start = raw.find("{")
    end = raw.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("AI 回覆無 JSON 物件")
    return json.loads(raw[start : end + 1])


def normalize_doc(doc: dict[str, Any], *, fallback_title: str = "") -> dict[str, Any]:
    if not isinstance(doc, dict):
        raise ValueError("doc 非 object")
    out = empty_doc(str(doc.get("title") or fallback_title or ""))
    title = _short_label(_strip_md(str(doc.get("title") or fallback_title or "故事全景")), 36)
    if title:
        out["title"] = title
    summ = _strip_md(str(doc.get("summary") or ""))
    if summ:
        out["summary"] = _short_label(summ, 120)
    lw = str(doc.get("logic_weight") or "").strip().lower()
    if lw in ("simple", "complex"):
        out["logic_weight"] = lw
    nodes_in = doc.get("nodes") if isinstance(doc.get("nodes"), list) else []
    edges_in = doc.get("edges") if isinstance(doc.get("edges"), list) else []
    nodes: list[dict[str, Any]] = []
    id_ok: set[str] = set()
    for i, n in enumerate(nodes_in):
        if not isinstance(n, dict):
            continue
        nid = str(n.get("id") or f"n{i}").strip() or f"n{i}"
        label = _short_label(str(n.get("label") or nid), 24)
        if not _is_good_label(label):
            continue
        kind = str(n.get("kind") or "event").strip().lower()
        if kind not in ("person", "org", "object", "event", "topic"):
            kind = "event"
        if nid in id_ok:
            nid = f"{nid}_{i}"
        id_ok.add(nid)
        nodes.append(
            {
                "id": nid,
                "kind": kind,
                "label": label,
                "media_ref": str(n.get("media_ref") or "").strip(),
            }
        )
        if len(nodes) >= 12:
            break
    if not any(n.get("id") == "core" for n in nodes) and nodes:
        nodes[0]["id"] = "core"
        id_ok.add("core")
    elif not nodes:
        nodes.append({"id": "core", "kind": "event", "label": title or "故事", "media_ref": ""})
        id_ok.add("core")
    edges: list[dict[str, str]] = []
    for e in edges_in:
        if not isinstance(e, dict):
            continue
        f = str(e.get("from") or "").strip()
        t = str(e.get("to") or "").strip()
        if f not in id_ok or t not in id_ok or f == t:
            continue
        lbl = _short_label(str(e.get("label") or ""), 8)
        edges.append({"from": f, "to": t, "label": lbl})
    out["nodes"] = nodes
    out["edges"] = edges
    if isinstance(doc.get("panoramas"), list):
        out["panoramas"] = doc.get("panoramas")
    if len(nodes) > 7 and out["logic_weight"] == "simple":
        out["logic_weight"] = "complex"
    return out


def ingest_ai_json(run: Path, doc: dict[str, Any]) -> dict[str, Any]:
    title = _topic_title(run) or run.name
    norm = normalize_doc(doc, fallback_title=title)
    assert_graph_not_star_only(norm)
    norm["source"] = "ai"
    write_doc(run, norm, note="story_panorama_ai")
    write_svg(run, norm)
    write_fancy_prompt(run, norm)
    write_draw_prompt(run, norm)
    return norm