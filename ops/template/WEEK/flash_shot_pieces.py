#!/usr/bin/env python3
"""分鏡獨立件｜**一鏡一夾自洽電影**（硬｜2026-12-04）

正本目錄（本鏡工序只開此夾｜一鏡＝一支自洽電影，片長不限）：
  goods/week/<slug>/deliver/shot_pieces/shot_NN/
    narration.txt      本鏡旁白（自 hormone／講稿切出）
    memo.md            本鏡 memo 章
    compose.json       本鏡 compose（含本鏡 resources）
    res.md             本鏡 RES 表
    title.txt          本鏡電影標題（手傳 Studio 標題欄｜與說明分開）
    desc.txt           本鏡電影說明（手傳 Studio 說明欄｜與標題分開）
    openart.md         本鏡 OpenArt 生圖句（split 寫）
    plate.png|.jpg     本鏡 OpenArt 成品
    （M11｜phase1_keywords_shots/）keywords_shot_NN.mp4（CapCut 正路；廢預設產 keywords_overlay webm）
    audio.mp3          本鏡口播
    movie.mp4          本鏡成片＝可單獨審的完整電影
    review.ass         本鏡歌詞（選）

相容舊名：title_desc.txt／yt_title_desc.txt（合併門牌｜讀時 fallback）；video.mp4 → movie.mp4。

**單工（硬）：** `--export` 只整檔→每鏡件；`--assemble` 只每鏡件→整檔；`--check` 只驗。禁匯入、禁 split、禁 openart。
**脫庫（硬）：** 只讀寫 `goods/week/<slug>/`；不依 `WEEK_CATALOG`。
外 AI 件包：先 `flash_external_ai_import`，再本腳本 `--assemble`。

用法：
  python3 ops/template/WEEK/flash_shot_pieces.py --slug <id> --export
  python3 ops/template/WEEK/flash_shot_pieces.py --slug <id> --assemble
  python3 ops/template/WEEK/flash_shot_pieces.py --slug <id> --check
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
sys.path.insert(0, str(PKG))

from goods_write_archive import write_text  # noqa: E402

SHOT_HEAD_RE = re.compile(r"^##\s*分鏡\s*(\d+)\s*｜", re.M)
RES_LINE_RE = re.compile(
    r"^\s*[-*]\s*\*?\*?`?(RES-\d{2}|SHOT-\d{2}-PLATE)`?\*?\*?",
    re.M | re.I,
)
PIECE_NAMES = ("narration.txt", "memo.md", "compose.json", "res.md")
# 本鏡媒體／製圖／電影門牌（自洽夾內；覆寫前 archive）
SHOT_TITLE = "title.txt"  # Studio 標題｜與說明分開（手傳）
SHOT_DESC = "desc.txt"  # Studio 說明｜與標題分開（手傳）
SHOT_TITLE_DESC = "title_desc.txt"  # 舊合併門牌（只讀相容）
SHOT_TITLE_DESC_LEGACY = "yt_title_desc.txt"
SHOT_YT_TITLE = SHOT_TITLE  # 別名｜寫入正名 title.txt
SHOT_OPENART = "openart.md"
SHOT_PLATE_PNG = "plate.png"
SHOT_PLATE_JPG = "plate.jpg"
SHOT_AUDIO = "audio.mp3"
SHOT_MOVIE = "movie.mp4"
SHOT_VIDEO_LEGACY = "video.mp4"  # 相容舊成片檔名
SHOT_VIDEO = SHOT_MOVIE  # 別名｜寫入正名 movie.mp4
SHOT_REVIEW_ASS = "review.ass"
# 媒體／製圖下游（memo／split 時 archive）；門牌 title_desc 屬文字件，隨 --export 寫，不在此列
DOWNSTREAM_NAMES = (
    SHOT_OPENART,
    SHOT_PLATE_PNG,
    SHOT_PLATE_JPG,
    SHOT_AUDIO,
    SHOT_MOVIE,
    SHOT_VIDEO_LEGACY,
    SHOT_REVIEW_ASS,
    "openart_manifest.json",
)
# archive_memo_downstream 保留：四件＋電影門牌
KEEP_ON_DOWNSTREAM_ARCHIVE = PIECE_NAMES + (
    SHOT_TITLE,
    SHOT_DESC,
    SHOT_TITLE_DESC,
    SHOT_TITLE_DESC_LEGACY,
)


def run_dir(slug: str) -> Path:
    return OUT / "goods" / "week" / slug


def pieces_root(run: Path) -> Path:
    return run / "deliver" / "shot_pieces"


def piece_dir(run: Path, shot_id: int) -> Path:
    return pieces_root(run) / f"shot_{shot_id:02d}"


def piece_rels(slug: str, shot_id: int) -> dict[str, str]:
    base = f"goods/week/{slug}/deliver/shot_pieces/shot_{shot_id:02d}"
    out = {n: f"{base}/{n}" for n in PIECE_NAMES}
    out[SHOT_TITLE] = f"{base}/{SHOT_TITLE}"
    out[SHOT_DESC] = f"{base}/{SHOT_DESC}"
    out[SHOT_TITLE_DESC] = f"{base}/{SHOT_TITLE_DESC}"  # 舊合併｜相容
    return out


def piece_title_path(run: Path, shot_id: int) -> Path:
    return piece_dir(run, shot_id) / SHOT_TITLE


def piece_desc_path(run: Path, shot_id: int) -> Path:
    return piece_dir(run, shot_id) / SHOT_DESC


def piece_yt_path(run: Path, shot_id: int) -> Path:
    """相容舊呼叫｜正路改寫 title.txt。"""
    return piece_title_path(run, shot_id)


def resolve_shot_title_desc_path(run: Path, shot_id: int) -> Path | None:
    """舊合併門牌（只讀相容）。"""
    d = piece_dir(run, shot_id)
    for name in (SHOT_TITLE_DESC, SHOT_TITLE_DESC_LEGACY):
        p = d / name
        if p.is_file() and p.stat().st_size > 20:
            return p
    return None


def _slug_publish_date_zh(slug: str) -> str:
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})_", slug.strip())
    if not m:
        return ""
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    return f"{y}年{mo}月{d}日"


def _episode_title_bits(run: Path) -> tuple[str, str]:
    """回傳 (主角短名, 全集雙拍)。讀 week_yt／yt_title 首行。"""
    for name in ("week_yt_title_desc.txt", "yt_title_desc.txt"):
        p = run / "deliver" / name
        if not p.is_file():
            continue
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        for i, ln in enumerate(lines):
            if ln.strip() == "【標題】" and i + 1 < len(lines):
                title = lines[i + 1].strip()
                parts = [x.strip() for x in title.split("｜") if x.strip()]
                person = parts[0] if parts else ""
                beat = parts[1] if len(parts) > 1 else ""
                return person, beat
    return "", ""


def build_shot_title_and_desc(
    *,
    slug: str,
    shot_id: int,
    shot_name: str,
    narration: str,
    run: Path | None = None,
) -> tuple[str, str]:
    """回傳 (title.txt 正文, desc.txt 正文)｜分開寫，方便手傳 Studio。"""
    person, ep_beat = ("", "")
    if run is not None:
        person, ep_beat = _episode_title_bits(run)
    date_zh = _slug_publish_date_zh(slug)
    short = (shot_name or f"分鏡{shot_id}").strip()
    short = re.sub(r"^分鏡\s*\d+\s*｜\s*", "", short)
    if "｜" in short:
        short = short.split("｜")[-1].strip() or short
    title_parts = [p for p in (person or "匯報", short, date_zh) if p]
    title = "｜".join(title_parts)
    body = re.sub(r"[〔〕]", "", (narration or "").strip())
    body = re.sub(r"\|\d+\s*$", "", body, flags=re.M)
    if _is_placeholder_narration(body):
        body = ""
    tags = ["#國際視野", "#匯報"]
    if person:
        tags.insert(0, f"#{person}")
    if ep_beat:
        tags.append("#" + re.sub(r"\s+", "", ep_beat)[:24])
    tag_line = " ".join(tags)
    desc = f"{body}\n\n{tag_line}\n" if body else f"{tag_line}\n"
    return title + "\n", desc


def build_shot_yt_title_desc(
    *,
    slug: str,
    shot_id: int,
    shot_name: str,
    narration: str,
    run: Path | None = None,
) -> str:
    """相容舊合併字串｜新產線請用 build_shot_title_and_desc。"""
    title, desc = build_shot_title_and_desc(
        slug=slug,
        shot_id=shot_id,
        shot_name=shot_name,
        narration=narration,
        run=run,
    )
    return (
        "【標題】\n"
        f"{title.rstrip()}\n"
        "\n"
        "【說明】\n"
        f"{desc.rstrip()}\n"
    )


def out_rel(path: Path) -> str:
    """OUT 相對路徑（硬｜禁 resolve：goods symlink 會跳出 OUT → 壞連結）。"""
    try:
        return str(path.relative_to(OUT)).replace("\\", "/")
    except ValueError:
        pass
    s = str(path).replace("\\", "/")
    out_s = str(OUT).replace("\\", "/")
    if s.startswith(out_s.rstrip("/") + "/"):
        return s[len(out_s.rstrip("/")) + 1 :]
    try:
        rs = str(path.resolve()).replace("\\", "/")
    except OSError:
        rs = s
    # 實樹 …/week/<slug>/… → 邏輯 goods/week/<slug>/…
    marker = "/week/"
    if marker in rs:
        return "goods/week/" + rs.split(marker, 1)[1]
    return s


def read_shot_yt_title_desc(run: Path, shot_id: int) -> dict[str, str]:
    """讀本鏡標題／說明｜優先 title.txt＋desc.txt（分開）；舊合併門牌 fallback。"""
    d = piece_dir(run, shot_id)
    tp = d / SHOT_TITLE
    dp = d / SHOT_DESC
    if tp.is_file() and tp.stat().st_size > 2:
        title = tp.read_text(encoding="utf-8", errors="replace").strip()
        # 多行時只取首行當 Studio 標題
        if "\n" in title:
            title = title.splitlines()[0].strip()
        desc = ""
        if dp.is_file() and dp.stat().st_size > 2:
            desc = dp.read_text(encoding="utf-8", errors="replace").strip()
        return {
            "title": title,
            "desc": desc,
            "raw": f"{title}\n\n{desc}".strip(),
            "title_rel": out_rel(tp),
            "desc_rel": out_rel(dp) if dp.is_file() else "",
        }
    p = resolve_shot_title_desc_path(run, shot_id)
    if not p:
        return {"title": "", "desc": "", "raw": "", "title_rel": "", "desc_rel": ""}
    raw = p.read_text(encoding="utf-8", errors="replace")
    title = ""
    desc_lines: list[str] = []
    mode = ""
    for ln in raw.splitlines():
        s = ln.strip()
        if s == "【標題】":
            mode = "title"
            continue
        if s == "【說明】":
            mode = "desc"
            continue
        if s == "【標籤】":
            break
        if mode == "title" and s and not title:
            title = s
        elif mode == "desc":
            desc_lines.append(ln)
    desc = "\n".join(desc_lines).strip()
    rel = out_rel(p)
    return {
        "title": title,
        "desc": desc,
        "raw": raw,
        "title_rel": rel,
        "desc_rel": rel,
    }


def piece_openart_path(run: Path, shot_id: int) -> Path:
    return piece_dir(run, shot_id) / SHOT_OPENART


def piece_audio_path(run: Path, shot_id: int) -> Path:
    return piece_dir(run, shot_id) / SHOT_AUDIO


def piece_video_path(run: Path, shot_id: int) -> Path:
    """寫入正路＝movie.mp4。"""
    return piece_dir(run, shot_id) / SHOT_MOVIE


def piece_review_ass_path(run: Path, shot_id: int) -> Path:
    return piece_dir(run, shot_id) / SHOT_REVIEW_ASS


def piece_plate_path(run: Path, shot_id: int) -> Path | None:
    """本鏡 plate；png 優先。相容同夾 shot_NN.png／舊 storyboard_frames。"""
    d = piece_dir(run, shot_id)
    nn = f"{shot_id:02d}"
    for name in (SHOT_PLATE_PNG, SHOT_PLATE_JPG, f"shot_{nn}.png", f"shot_{nn}.jpg"):
        p = d / name
        if p.is_file() and p.stat().st_size > 200:
            return p
    legacy = run / "deliver" / "storyboard_frames"
    for name in (f"shot_{nn}.png", f"shot_{nn}.jpg"):
        p = legacy / name
        if p.is_file() and p.stat().st_size > 200:
            return p
    return None


def piece_plate_write_path(run: Path, shot_id: int, *, ext: str = "png") -> Path:
    d = piece_dir(run, shot_id)
    d.mkdir(parents=True, exist_ok=True)
    e = (ext or "png").lstrip(".").lower()
    if e not in ("png", "jpg", "jpeg", "webp"):
        e = "png"
    if e == "jpeg":
        e = "jpg"
    return d / (SHOT_PLATE_PNG if e == "png" else SHOT_PLATE_JPG)


def resolve_shot_audio(run: Path, shot_id: int) -> Path | None:
    p = piece_audio_path(run, shot_id)
    if p.is_file() and p.stat().st_size > 200:
        return p
    legacy = run / "audio" / "storyboard_shots" / f"shot_{shot_id:02d}.mp3"
    if legacy.is_file() and legacy.stat().st_size > 200:
        return legacy
    return None


def resolve_shot_video(run: Path, shot_id: int) -> Path | None:
    """讀成片：movie.mp4 優先，相容 video.mp4／舊 storyboard_shots。"""
    d = piece_dir(run, shot_id)
    for name in (SHOT_MOVIE, SHOT_VIDEO_LEGACY):
        p = d / name
        if p.is_file() and p.stat().st_size > 200:
            return p
    legacy = run / "deliver" / "storyboard_shots" / f"shot_{shot_id:02d}.mp4"
    if legacy.is_file() and legacy.stat().st_size > 200:
        return legacy
    return None


def plate_local_ref(slug: str, shot_id: int, *, ext: str = "png") -> str:
    e = "png" if (ext or "png").lower().startswith("png") else "jpg"
    name = SHOT_PLATE_PNG if e == "png" else SHOT_PLATE_JPG
    return f"deliver/shot_pieces/shot_{shot_id:02d}/{name}"


def piece_narration_path(run: Path, shot_id: int) -> Path | None:
    """本鏡旁白件（P05 正路）；有料才回 path。"""
    p = piece_dir(run, shot_id) / "narration.txt"
    if p.is_file() and p.stat().st_size > 20:
        return p
    return None


def piece_narration_excerpt(run: Path, shot_id: int, *, limit: int = 12000) -> str:
    """本鏡旁白全文（O25 聽／看片時顯示）；超長才截斷。"""
    p = piece_narration_path(run, shot_id)
    if not p:
        return ""
    text = p.read_text(encoding="utf-8", errors="replace").strip()
    if limit <= 0 or len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def piece_memo_preview(run: Path, shot_id: int, *, limit: int = 1200) -> str:
    """本鏡 memo.md 摘要（聽／看時對照版面；不含機械軸）。"""
    p = piece_dir(run, shot_id) / "memo.md"
    if not p.is_file():
        return ""
    text = p.read_text(encoding="utf-8", errors="replace").strip()
    if "```" in text:
        text = text.split("```", 1)[0].strip()
    if limit <= 0 or len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def piece_shot_pictures(run: Path, shot_id: int, *, slug: str = "") -> list[dict[str, Any]]:
    """本鏡製圖欄｜全部圖片資源（plate＋compose RES｜非只 OpenArt）。"""
    slug = slug or run.name
    nn = f"{shot_id:02d}"
    base = f"goods/week/{slug}/deliver/shot_pieces/shot_{nn}"
    rows: list[dict[str, Any]] = []

    plate = piece_plate_path(run, shot_id)
    if plate is not None and plate.is_file():
        try:
            rel = str(plate.resolve().relative_to(OUT.resolve())).replace("\\", "/")
        except ValueError:
            rel = f"{base}/{plate.name}"
        rows.append(
            {
                "rid": f"SHOT-{nn}-PLATE",
                "label": "plate",
                "kind": "openart_plate",
                "rel": rel,
                "href": "/" + rel.lstrip("/"),
                "ok": True,
            }
        )
    else:
        rows.append(
            {
                "rid": f"SHOT-{nn}-PLATE",
                "label": "plate",
                "kind": "openart_plate",
                "rel": f"{base}/plate.png",
                "href": "",
                "ok": False,
            }
        )

    compose_p = piece_dir(run, shot_id) / "compose.json"
    if not compose_p.is_file():
        return rows
    try:
        raw = json.loads(compose_p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return rows
    if not isinstance(raw, dict):
        return rows
    resources = raw.get("resources") if isinstance(raw.get("resources"), dict) else {}
    shots = [s for s in (raw.get("shots") or []) if isinstance(s, dict)]
    shot = next((s for s in shots if int(s.get("id") or 0) == shot_id), None)
    if shot is None and len(shots) == 1:
        shot = shots[0]
    if not isinstance(shot, dict):
        return rows

    seen: set[str] = {str(r.get("rid") or "") for r in rows}
    for lay in shot.get("layers") or []:
        if not isinstance(lay, dict):
            continue
        rid = str(lay.get("rid") or "").strip()
        if not rid or rid in seen or rid.startswith("SHOT-"):
            continue
        seen.add(rid)
        meta = resources.get(rid) if isinstance(resources.get(rid), dict) else {}
        ref = str(meta.get("local_ref") or "").strip()
        kind = str(meta.get("kind") or "res").strip() or "res"
        rel = ""
        href = ""
        ok = False
        if ref and not ref.startswith("http"):
            p = run / ref
            if p.is_file():
                try:
                    rel = str(p.resolve().relative_to(OUT.resolve())).replace("\\", "/")
                except ValueError:
                    rel = f"goods/week/{slug}/{ref}" if not ref.startswith("goods/") else ref
                href = "/" + rel.lstrip("/")
                ok = True
            else:
                rel = (
                    f"goods/week/{slug}/{ref}"
                    if not ref.startswith("goods/")
                    else ref
                )
        elif ref.startswith("http"):
            rel = ref
            href = ref
            ok = True
        rows.append(
            {
                "rid": rid,
                "label": rid,
                "kind": kind,
                "rel": rel,
                "href": href,
                "ok": ok,
                "x": lay.get("x"),
                "y": lay.get("y"),
                "w": lay.get("w"),
                "h": lay.get("h"),
                "crop": lay.get("crop") or "",
            }
        )
    return rows


def piece_compose_preview(run: Path, shot_id: int, *, limit: int = 12000) -> str:
    """本鏡 compose.json 原文（成片欄直出｜pretty JSON）。"""
    p = piece_dir(run, shot_id) / "compose.json"
    if not p.is_file() or p.stat().st_size < 20:
        return ""
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        text = json.dumps(raw, ensure_ascii=False, indent=2)
    except (OSError, json.JSONDecodeError):
        text = p.read_text(encoding="utf-8", errors="replace")
    text = text.strip()
    if limit > 0 and len(text) > limit:
        return text[: limit - 1] + "…"
    return text


def piece_video_inputs(run: Path, shot_id: int, *, slug: str = "") -> dict[str, Any]:
    """③錄像本鏡輸入清單（只認 shot_pieces｜禁全集）。"""
    from make_yt_video import media_duration  # noqa: WPS433

    d = piece_dir(run, shot_id)
    nn = f"{shot_id:02d}"
    slug = slug or run.name
    base = f"goods/week/{slug}/deliver/shot_pieces/shot_{nn}"

    def _stat(name: str) -> dict[str, Any]:
        p = d / name
        ok = p.is_file() and p.stat().st_size > 20
        return {
            "name": name,
            "rel": f"{base}/{name}",
            "ok": ok,
            "bytes": p.stat().st_size if ok else 0,
        }

    narr = _stat("narration.txt")
    audio = _stat(SHOT_AUDIO)
    plate = None
    for pname in (SHOT_PLATE_PNG, SHOT_PLATE_JPG, f"shot_{nn}.png", f"shot_{nn}.jpg"):
        cand = _stat(pname)
        if cand["ok"]:
            plate = cand
            break
    if plate is None:
        plate = _stat(SHOT_PLATE_PNG)
    compose_f = _stat("compose.json")
    title_f = _stat(SHOT_TITLE)
    desc_f = _stat(SHOT_DESC)

    canvas: dict[str, Any] = {}
    overlays: list[dict[str, Any]] = []
    shot_meta: dict[str, Any] = {}
    if compose_f["ok"]:
        try:
            raw = json.loads((d / "compose.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raw = {}
        if isinstance(raw, dict):
            canvas = raw.get("canvas") if isinstance(raw.get("canvas"), dict) else {}
            resources = (
                raw.get("resources") if isinstance(raw.get("resources"), dict) else {}
            )
            shots = [s for s in (raw.get("shots") or []) if isinstance(s, dict)]
            shot_meta = next(
                (s for s in shots if int(s.get("id") or 0) == shot_id),
                shots[0] if len(shots) == 1 else {},
            )
            for lay in shot_meta.get("layers") or []:
                if not isinstance(lay, dict):
                    continue
                rid = str(lay.get("rid") or "")
                if rid.startswith("SHOT-"):
                    continue
                meta = resources.get(rid) if isinstance(resources.get(rid), dict) else {}
                ref = str(meta.get("local_ref") or "").strip()
                ref_p = (run / ref) if ref and not ref.startswith("http") else None
                overlays.append(
                    {
                        "rid": rid,
                        "local_ref": ref,
                        "ok": bool(ref_p and ref_p.is_file()),
                        "rel": (
                            f"goods/week/{slug}/{ref}"
                            if ref and not ref.startswith(("http", "goods/"))
                            else ref
                        ),
                        "x": lay.get("x"),
                        "y": lay.get("y"),
                        "w": lay.get("w"),
                        "h": lay.get("h"),
                        "crop": lay.get("crop") or "",
                    }
                )

    dur = None
    if audio["ok"]:
        try:
            dur = float(media_duration(d / SHOT_AUDIO) or 0) or None
        except Exception:  # noqa: BLE001
            dur = None

    return {
        "shot_id": shot_id,
        "dir_rel": base,
        "required": {
            "compose.json": compose_f,
            "plate": plate,
            "audio.mp3": audio,
            "narration.txt": narr,
        },
        "optional": {
            "title.txt": title_f,
            "desc.txt": desc_f,
        },
        "overlays": overlays,
        "params": {
            "duration_sec": round(dur, 3) if dur else None,
            "duration_source": "audio.mp3" if dur else "compose t0–t1",
            "width": canvas.get("w") or 1920,
            "height": canvas.get("h") or 1080,
            "fps": canvas.get("fps") or 25,
            "bg": canvas.get("bg") or "#F6F3EC",
            "mp3_start": 0.0,
            "with_review_audio": True,
            "ass": "review.ass（由 narration.txt 對齊 audio.mp3 現算）",
            "out": f"{base}/{SHOT_MOVIE}",
            "cli": (
                f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py '
                f"--run goods/week/{slug} --render-shot {shot_id}"
            ),
        },
        "compose_json": piece_compose_preview(run, shot_id),
    }


def piece_video_inputs_text(run: Path, shot_id: int, *, slug: str = "") -> str:
    """成片欄｜錄像輸入參數全文（檔＋參數＋compose.json）。"""
    info = piece_video_inputs(run, shot_id, slug=slug)
    lines: list[str] = ["【③錄像｜本鏡輸入】", f"dir: {info['dir_rel']}", ""]
    lines.append("— 必備檔 —")
    for key, row in (info.get("required") or {}).items():
        mark = "OK" if row.get("ok") else "MISS"
        lines.append(f"[{mark}] {row.get('rel')}")
    lines.append("")
    lines.append("— 疊圖 RES（compose.layers｜非 SHOT-plate）—")
    ovs = info.get("overlays") or []
    if not ovs:
        lines.append("（無）")
    for ov in ovs:
        mark = "OK" if ov.get("ok") else "MISS"
        lines.append(
            f"[{mark}] {ov.get('rid')} → {ov.get('local_ref') or '—'}"
            f" @({ov.get('x')},{ov.get('y')}) {ov.get('w')}×{ov.get('h')}"
            f"{('｜' + ov['crop']) if ov.get('crop') else ''}"
        )
    lines.append("")
    lines.append("— 參數 —")
    params = info.get("params") or {}
    for k in (
        "duration_sec",
        "duration_source",
        "width",
        "height",
        "fps",
        "bg",
        "mp3_start",
        "with_review_audio",
        "ass",
        "out",
        "cli",
    ):
        if k in params:
            lines.append(f"{k}: {params[k]}")
    lines.append("")
    lines.append("— compose.json —")
    body = str(info.get("compose_json") or "").strip()
    lines.append(body if body else "（尚無 compose.json）")
    return "\n".join(lines)


def piece_editor_rels(slug: str, shot_id: int) -> dict[str, str]:
    """O25 本鏡工序｜只開本鏡夾（四件＋標題／說明分開）。"""
    raw = piece_rels(slug, shot_id)
    title_rel = raw.get(SHOT_TITLE) or ""
    desc_rel = raw.get(SHOT_DESC) or ""
    return {
        "narration": raw["narration.txt"],
        "memo": raw["memo.md"],
        "compose": raw["compose.json"],
        "res": raw["res.md"],
        "title": title_rel,
        "desc": desc_rel,
        "title_desc": title_rel,  # 相容舊 UI｜指 title.txt
        "yt_title_desc": title_rel,
    }


def _split_memo_sections(text: str) -> tuple[str, list[tuple[int, str]]]:
    """回傳 (檔首, [(鏡號, 該章全文含 ## 標題)])。"""
    matches = list(SHOT_HEAD_RE.finditer(text))
    if not matches:
        return text.strip() + ("\n" if text.strip() else ""), []
    header = text[: matches[0].start()].rstrip() + "\n"
    sections: list[tuple[int, str]] = []
    for i, m in enumerate(matches):
        sid = int(m.group(1))
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[m.start() : end].strip() + "\n"
        sections.append((sid, body))
    return header, sections


def _load_compose(run: Path) -> dict[str, Any] | None:
    p = run / "deliver" / "storyboard_compose.v1.json"
    if not p.is_file():
        return None
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return raw if isinstance(raw, dict) else None


def _shot_resource_ids(shot: dict[str, Any]) -> list[str]:
    ids: list[str] = []
    seen: set[str] = set()
    for layer in shot.get("layers") or []:
        if not isinstance(layer, dict):
            continue
        rid = str(layer.get("rid") or "").strip()
        if rid and rid not in seen:
            seen.add(rid)
            ids.append(rid)
    return ids


def _filter_resources(
    resources: dict[str, Any], rids: list[str]
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for rid in rids:
        if rid in resources and isinstance(resources[rid], dict):
            out[rid] = resources[rid]
    return out


def _res_md_for_shot(
    *,
    shot_id: int,
    rids: list[str],
    resources: dict[str, Any],
    memo_section: str,
) -> str:
    lines = [
        f"# 鏡 {shot_id:02d}｜本鏡 RES／盤",
        "",
        "## 引用 rid（compose layers）",
    ]
    if not rids:
        lines.append("- （無）")
    for rid in rids:
        meta = resources.get(rid) if isinstance(resources, dict) else None
        if isinstance(meta, dict):
            uri = str(meta.get("uri") or meta.get("local_ref") or "").strip()
            title = str(meta.get("title") or "").strip()
            lines.append(f"- `{rid}`｜{title or '—'}｜{uri or '—'}")
        else:
            lines.append(f"- `{rid}`")
    lines.append("")
    lines.append("## memo 內出現的 RES／SHOT（輔助）")
    found = sorted(
        {m.group(1).upper() for m in RES_LINE_RE.finditer(memo_section)}
    )
    if not found:
        # 鬆：全文掃 RES-xx / SHOT-xx-PLATE
        loose = sorted(
            set(
                re.findall(
                    r"\b(RES-\d{2}|SHOT-\d{2}-PLATE)\b",
                    memo_section,
                    flags=re.I,
                )
            )
        )
        found = [x.upper() for x in loose]
    if not found:
        lines.append("- （無額外）")
    else:
        for rid in found:
            lines.append(f"- `{rid}`")
    lines.append("")
    return "\n".join(lines)


_PLACEHOLDER_NARR = "尚無對齊旁白"


def _is_placeholder_narration(text: str) -> bool:
    t = (text or "").strip()
    return (not t) or (_PLACEHOLDER_NARR in t)


def _enrich_memo_narr_with_pauses(
    memo_body: str, chunks: list[tuple[str, int, list[str]]]
) -> str:
    """memo 對應講稿行 → 盡量接上 hormone 的 `|毫秒`（對不上就原句）。"""
    from week_memo_video import _norm_chunk_match  # noqa: WPS433

    lines_out: list[str] = []
    used: set[int] = set()
    for raw in (memo_body or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        # 已有 pause 標記則保留
        if re.search(r"\|\d+\s*$", line):
            lines_out.append(line)
            continue
        nb = _norm_chunk_match(line)
        hit = ""
        for ci, (body, pause, _tags) in enumerate(chunks):
            if ci in used:
                continue
            cb = _norm_chunk_match(body)
            if not cb or not nb:
                continue
            if cb in nb or nb in cb or nb[:16] in cb or cb[:16] in nb:
                hit = body if re.search(r"\|\d+\s*$", body) else f"{body.rstrip()} |{int(pause)}"
                used.add(ci)
                break
        lines_out.append(hit or line)
    text = "\n".join(lines_out).strip()
    return text + "\n" if text else ""


def _narration_by_shot(run: Path, shot_ids: list[int]) -> dict[int, str]:
    """優先 hormone↔memo 切段；失敗則直接用 memo「對應講稿」（多行）填 narration.txt。"""
    from make_yt_video import find_narration, parse_chunks  # noqa: WPS433
    from week_memo_video import (  # noqa: WPS433
        parse_memo_narration_blocks,
        shot_chunk_spans_from_memo,
    )

    memo = run / "deliver" / "storyboard_memo_v14.md"
    out: dict[int, str] = {}
    if not memo.is_file() or not shot_ids:
        return out
    blocks = {sid: body for sid, body in parse_memo_narration_blocks(memo)}
    narr = find_narration(run)
    chunks = parse_chunks(narr) if narr else []
    spans = None
    if chunks:
        spans = shot_chunk_spans_from_memo(memo, chunks, len(shot_ids))
    if spans and len(spans) == len(shot_ids):
        for i, sid in enumerate(shot_ids):
            c0, c1 = spans[i]
            lines = [
                f"{chunks[j][0].rstrip()} |{int(chunks[j][1])}"
                for j in range(c0, min(c1, len(chunks)))
            ]
            text = "\n".join(lines).strip()
            if text:
                out[sid] = text + "\n"
    # 補洞／全失敗：memo 對應講稿（可帶 pause）
    for sid in shot_ids:
        if sid in out and not _is_placeholder_narration(out[sid]):
            continue
        body = blocks.get(sid) or ""
        if not body.strip():
            continue
        out[sid] = (
            _enrich_memo_narr_with_pauses(body, chunks)
            if chunks
            else (body.strip() + "\n")
        )
    return out


def export_pieces(slug: str) -> dict[str, Any]:
    """整檔 → 每鏡四件。缺 compose／memo＝MISS。"""
    run = run_dir(slug)
    memo_p = run / "deliver" / "storyboard_memo_v14.md"
    compose = _load_compose(run)
    if not memo_p.is_file() or memo_p.stat().st_size <= 0:
        raise SystemExit("MISS｜尚無 deliver/storyboard_memo_v14.md")
    if not compose:
        raise SystemExit("MISS｜尚無 deliver/storyboard_compose.v1.json")
    shots_raw = [s for s in (compose.get("shots") or []) if isinstance(s, dict)]
    if not shots_raw:
        raise SystemExit("MISS｜compose.shots 空")
    memo_text = memo_p.read_text(encoding="utf-8", errors="replace")
    header, sections = _split_memo_sections(memo_text)
    sec_by = {sid: body for sid, body in sections}
    resources = compose.get("resources") if isinstance(compose.get("resources"), dict) else {}
    shot_ids = sorted(int(s.get("id") or 0) for s in shots_raw if int(s.get("id") or 0) > 0)
    narr_by = _narration_by_shot(run, shot_ids)
    wrote: list[str] = []
    # 檔首另存（assemble 用）
    hdr_p = pieces_root(run) / "_memo_header.md"
    write_text(hdr_p, header if header.strip() else "# P05 分鏡備忘卡\n", note="shot_pieces header")
    wrote.append(out_rel(hdr_p))
    canvas = compose.get("canvas") or {
        "w": 1920,
        "h": 1080,
        "bg": "#F6F3EC",
        "fps": 25,
    }
    for sh in shots_raw:
        sid = int(sh.get("id") or 0)
        if sid < 1:
            continue
        d = piece_dir(run, sid)
        d.mkdir(parents=True, exist_ok=True)
        memo_sec = sec_by.get(sid) or f"## 分鏡 {sid}｜（缺 memo 章）\n"
        rids = _shot_resource_ids(sh)
        res_map = _filter_resources(resources, rids)
        plate_rid = f"SHOT-{sid:02d}-PLATE"
        if plate_rid in res_map and isinstance(res_map[plate_rid], dict):
            pref = plate_local_ref(slug, sid)
            res_map[plate_rid] = {
                **res_map[plate_rid],
                "uri": pref,
                "local_ref": pref,
            }
        elif plate_rid not in res_map:
            pref = plate_local_ref(slug, sid)
            res_map[plate_rid] = {
                "reuse_key": f"openart-{slug}-shot-{sid:02d}",
                "kind": "openart_plate",
                "uri": pref,
                "title": f"鏡{sid} OpenArt 透明主視覺",
                "local_ref": pref,
            }
        piece_compose = {
            "schema": str(compose.get("schema") or "worldlens.storyboard_compose/v1"),
            "slug": slug,
            "canvas": canvas,
            "resources": res_map,
            "shots": [sh],
            "piece": {"shot_id": sid, "kind": "shot_piece"},
        }
        narr = narr_by.get(sid) or (
            f"（尚無對齊旁白｜請依 memo「對應講稿」手貼本鏡口播）\n"
        )
        shot_name = str(sh.get("name") or sh.get("title") or "").strip()
        title_body, desc_body = build_shot_title_and_desc(
            slug=slug,
            shot_id=sid,
            shot_name=shot_name,
            narration=narr,
            run=run,
        )
        for name, body in (
            ("narration.txt", narr),
            ("memo.md", memo_sec),
            (
                "compose.json",
                json.dumps(piece_compose, ensure_ascii=False, indent=2) + "\n",
            ),
            (
                "res.md",
                _res_md_for_shot(
                    shot_id=sid,
                    rids=rids,
                    resources=resources,
                    memo_section=memo_sec,
                ),
            ),
            (SHOT_TITLE, title_body),
            (SHOT_DESC, desc_body),
        ):
            p = d / name
            write_text(p, body, note=f"shot_piece {sid:02d} {name}")
            wrote.append(out_rel(p))
    return {
        "ok": True,
        "slug": slug,
        "shots": len(shot_ids),
        "wrote": wrote,
        "pieces_rel": f"goods/week/{slug}/deliver/shot_pieces",
    }


def _read_piece_compose(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return raw if isinstance(raw, dict) else None


def list_piece_shot_ids(run: Path) -> list[int]:
    root = pieces_root(run)
    if not root.is_dir():
        return []
    ids: list[int] = []
    for p in sorted(root.glob("shot_*")):
        if not p.is_dir():
            continue
        m = re.match(r"shot_(\d+)$", p.name)
        if not m:
            continue
        ids.append(int(m.group(1)))
    return sorted(ids)


def assemble_pieces(slug: str) -> dict[str, Any]:
    """每鏡四件 → 整檔 memo＋compose。有料才做。"""
    run = run_dir(slug)
    ids = list_piece_shot_ids(run)
    if not ids:
        raise SystemExit("MISS｜尚無 deliver/shot_pieces/shot_NN/")
    header_p = pieces_root(run) / "_memo_header.md"
    header = (
        header_p.read_text(encoding="utf-8", errors="replace")
        if header_p.is_file()
        else ""
    )
    if not header.strip():
        header = (
            f"# P05 分鏡備忘卡（v14）｜產品ID：`{slug}`\n"
            f"- **產品ID**：`{slug}`\n\n"
        )
    memo_parts = [header.rstrip() + "\n"]
    all_resources: dict[str, Any] = {}
    shots: list[dict[str, Any]] = []
    canvas: dict[str, Any] | None = None
    schema = "worldlens.storyboard_compose/v1"
    missing: list[str] = []
    for sid in ids:
        d = piece_dir(run, sid)
        memo_p = d / "memo.md"
        comp_p = d / "compose.json"
        if not memo_p.is_file() or memo_p.stat().st_size <= 0:
            missing.append(f"shot_{sid:02d}/memo.md")
            continue
        memo_parts.append(memo_p.read_text(encoding="utf-8", errors="replace").rstrip() + "\n")
        memo_parts.append("\n---\n\n")
        pc = _read_piece_compose(comp_p)
        if not pc:
            missing.append(f"shot_{sid:02d}/compose.json")
            continue
        schema = str(pc.get("schema") or schema)
        if canvas is None and isinstance(pc.get("canvas"), dict):
            canvas = pc["canvas"]
        res = pc.get("resources") if isinstance(pc.get("resources"), dict) else {}
        for k, v in res.items():
            if isinstance(v, dict):
                all_resources[k] = v
        for sh in pc.get("shots") or []:
            if isinstance(sh, dict) and int(sh.get("id") or 0) == sid:
                shots.append(sh)
                break
        else:
            # 容錯：無 shots[] 但有本鏡欄
            if int(pc.get("id") or 0) == sid:
                shots.append(pc)
    if missing:
        raise SystemExit("MISS｜缺件：" + "、".join(missing))
    if not shots:
        raise SystemExit("MISS｜無可用 compose 鏡")
    shots.sort(key=lambda s: int(s.get("id") or 0))
    memo_body = "".join(memo_parts).rstrip() + "\n"
    # 檔尾機械軸（可選｜工人認獨立 compose 檔）
    compose_doc = {
        "schema": schema,
        "slug": slug,
        "canvas": canvas
        or {"w": 1920, "h": 1080, "bg": "#F6F3EC", "fps": 25},
        "resources": all_resources,
        "shots": shots,
    }
    memo_out = run / "deliver" / "storyboard_memo_v14.md"
    compose_out = run / "deliver" / "storyboard_compose.v1.json"
    write_text(memo_out, memo_body, note="assemble memo from shot_pieces")
    write_text(
        compose_out,
        json.dumps(compose_doc, ensure_ascii=False, indent=2) + "\n",
        note="assemble compose from shot_pieces",
    )
    return {
        "ok": True,
        "slug": slug,
        "shots": len(shots),
        "memo": out_rel(memo_out),
        "compose": out_rel(compose_out),
    }


def check_pieces(slug: str) -> dict[str, Any]:
    run = run_dir(slug)
    ids = list_piece_shot_ids(run)
    rows: list[dict[str, Any]] = []
    for sid in ids:
        d = piece_dir(run, sid)
        row: dict[str, Any] = {"id": sid, "dir": out_rel(d)}
        for n in PIECE_NAMES:
            p = d / n
            row[n] = bool(p.is_file() and p.stat().st_size > 0)
        rows.append(row)
    ok = bool(ids) and all(all(r[n] for n in PIECE_NAMES) for r in rows)
    return {"ok": ok, "slug": slug, "shots": len(ids), "rows": rows}


def copy_out_source_pieces_into_deliver(slug: str, staging: Path) -> dict[str, Any]:
    """把 out_source/shot_pieces/shot_NN/* 抄入 deliver（覆寫前 archive）。"""
    src_root = staging / "shot_pieces"
    if not src_root.is_dir():
        return {"ok": False, "copied": 0, "reason": "no_shot_pieces"}
    run = run_dir(slug)
    copied = 0
    for d in sorted(src_root.glob("shot_*")):
        if not d.is_dir():
            continue
        m = re.match(r"shot_(\d+)$", d.name)
        if not m:
            continue
        sid = int(m.group(1))
        dest_d = piece_dir(run, sid)
        dest_d.mkdir(parents=True, exist_ok=True)
        for n in PIECE_NAMES:
            sp = d / n
            if not sp.is_file() or sp.stat().st_size <= 0:
                continue
            body = sp.read_text(encoding="utf-8", errors="replace")
            write_text(dest_d / n, body, note=f"import piece {sid:02d} {n}")
            copied += 1
        # 可選 header
    hdr = src_root / "_memo_header.md"
    if hdr.is_file() and hdr.stat().st_size > 0:
        write_text(
            pieces_root(run) / "_memo_header.md",
            hdr.read_text(encoding="utf-8", errors="replace"),
            note="import piece header",
        )
        copied += 1
    return {"ok": copied > 0, "copied": copied}


def main() -> int:
    ap = argparse.ArgumentParser(description="分鏡獨立件 拆／組／查")
    ap.add_argument("--slug", required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--export", action="store_true", help="整檔→每鏡四件")
    g.add_argument("--assemble", action="store_true", help="每鏡四件→整檔")
    g.add_argument("--check", action="store_true", help="查件齊否")
    args = ap.parse_args()
    slug = str(args.slug).strip()
    if not slug:
        print("MISS｜--slug 空", flush=True)
        return 2
    if args.export:
        print(json.dumps(export_pieces(slug), ensure_ascii=False, indent=2))
        return 0
    if args.assemble:
        print(json.dumps(assemble_pieces(slug), ensure_ascii=False, indent=2))
        return 0
    print(json.dumps(check_pieces(slug), ensure_ascii=False, indent=2))
    return 0 if check_pieces(slug).get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
