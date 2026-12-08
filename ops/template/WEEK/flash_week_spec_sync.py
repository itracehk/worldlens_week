#!/usr/bin/env python3
"""將 atom WEEK 遷移規格寫入本 OUT 的 FLASH 分檔門牌（路徑仍 goods/week／WEEK_CATALOG）。

  ATOM_WEEK_ROOT=~/atom/WEEK OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_week_spec_sync.py --apply
"""
from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[1]
PROMPTS = PKG / "prompts"
MIG_OUT = PKG / "export" / "migration_prompts"

_REMAP = (
    ("WEEK_CATALOG", "WEEK_CATALOG"),
    ("goods/week/", "goods/week/"),
    ("ops/template/WEEK/", "ops/template/WEEK/"),
    ("week_youtube_upload", "flash_youtube_upload"),
    ("week_make_thumb.py", "week_make_thumb.py"),
    ("week_lyric_display", "week_lyric_display"),
    ("匯報錄像", "快訊錄像"),
    ("匯報錄音", "快訊錄音"),
    ("匯報選題", "快訊選題"),
    ("匯報寫文稿", "快訊寫文稿"),
    ("匯報發佈", "快訊發佈"),
    ("國際視野匯報", "國際視野匯報"),
)

_PARTS: list[tuple[str, str, str]] = [
    ("選題prompt.md", "P01_選題.md", "選題"),
    ("寫文稿prompt.md", "P02_寫稿.md", "寫文稿"),
    # 禁詞：保留 FLASH 門牌 → BANNED_WORDS.md（不覆寫 P03 全文）
    ("歌詞prompt.md", "P04_TTS與歌詞字幕.md", "歌詞"),
    ("錄音prompt.md", "P04_TTS與歌詞字幕.md", "錄音 M01"),
    ("short畫面佈局prompt.md", "P05_畫面備忘卡.md", "橫板備忘卡佈局 M10"),
    ("short封面佈局prompt.md", "P06_封面.md", "匯報封面 M03"),
    ("發佈prompt.md", "P07_上架說明與發佈.md", "發佈 M02"),
]


def _header(title: str, note: str) -> str:
    return (
        f"<!-- 正本：ops/template/WEEK/prompts/{note}｜匯報規格｜sync -->\n"
        f"# {title}\n\n"
    )


def _remap(text: str) -> str:
    for a, b in _REMAP:
        text = text.replace(a, b)
    return text


def _read(src: Path) -> str:
    return src.read_text(encoding="utf-8")


def _body_from_migration(raw: str) -> str:
    lines = raw.splitlines()
    if lines and lines[0].startswith("# PROMPT"):
        for i, ln in enumerate(lines):
            if ln.startswith("# ") and "PROMPT" not in ln:
                return "\n".join(lines[i:]).strip() + "\n"
    return raw.strip() + "\n"


def sync_prompts(atom_mig: Path, *, dry: bool) -> int:
    n = 0
    for dest_name, mig_name, title in _PARTS:
        src = atom_mig / mig_name
        if not src.is_file():
            raise SystemExit(f"缺 atom 檔：{src}")
        body = _remap(_body_from_migration(_read(src)))
        if dest_name == "錄音prompt.md":
            from tts_chunks import load_tts_config  # noqa: WPS433

            _tts = load_tts_config()
            _voice = str(_tts.get("voice") or "").strip()
            body = (
                f"- **快訊錄音（匯報規格）：** 文稿 → `tts_chunks.py` → **`{_voice}`**"
                f"（正本 `tts.config.json`）→ mp3；"
                "驗收 **＞180s**（否則回 P02 加厚）。\n\n"
                + body
            )
        if dest_name == "short畫面佈局prompt.md":
            body += (
                "\n- **工人（橫板）：** `package_episode` → `make_yt_video --lyrics`（**禁 `--vertical`**）"
                "或 run 內 `render_preview_memo.py`（備忘卡 v14；待每集腳本）。\n"
                "- **參考：** `preview_memo_v14_full.mp4`｜`week_lyric_display.py`｜`keep_markup.py`\n"
            )
        if dest_name == "short封面佈局prompt.md":
            body += (
                "\n- **工人：** `ops/template/WEEK/week_make_thumb.py` → `deliver/week_thumb.jpg`（1280×720）\n"
            )
        if dest_name == "歌詞prompt.md":
            body += (
                "\n- **匯報底欄（硬）：** 寬屏 **單行** 歌詞；字大留白；長句按寬度分頁；"
                "時軸＝TTS＋`|毫秒`。\n"
                "- **工人：** `week_lyric_display.py`｜`keep_markup.py`｜`make_yt_video --lyrics`（橫板）\n"
            )
        out = _header(title, dest_name) + body
        dest = PROMPTS / dest_name
        print(f"{'dry' if dry else 'write'} {dest.relative_to(OUT)}")
        if not dry:
            dest.write_text(out, encoding="utf-8")
        n += 1
    return n


def sync_product_door(atom_mig: Path, *, dry: bool) -> None:
    p00 = atom_mig / "P00_產品與聽眾.md"
    if not p00.is_file():
        raise SystemExit(f"缺 {p00}")
    p00b = _remap(_body_from_migration(_read(p00)))
    intro = _read(PKG / "prompts" / "快訊產品通路prompt.md").split("\n", 3)
    # 保留 FLASH 通路硬規則前 30 行風格：整段替換為 P00 + FLASH 落盤
    flash_ops = """- **代號（clone 宿主）：** 快訊｜**設計規格＝匯報長片**（橫板＞180s）
- **產品ID：** `WEEK_RUN_SLUG` → `goods/week/<id>`｜庫 `WEEK_CATALOG.json`
- **對外標題：** `〔名〕｜國際視野匯報`（**禁**標題圈「的一週」；口播可說這一週）
- **預設上架：** **private**（改 public 須明示）
- **交付物：** `narration_*.txt`｜`listen_*.mp3`｜橫板 mp4｜`week_thumb.jpg`｜`week_yt_title_desc.txt`

"""
    text = (
        _header("快訊產品通路", "快訊產品通路prompt.md")
        + flash_ops
        + p00b
        + "\n"
    )
    dest = PROMPTS / "快訊產品通路prompt.md"
    print(f"{'dry' if dry else 'write'} {dest.relative_to(OUT)}")
    if not dry:
        dest.write_text(text, encoding="utf-8")


def sync_migration_export(atom_mig: Path, *, dry: bool) -> None:
    print(f"{'dry' if dry else 'rsync'} migration_prompts → export/")
    if dry:
        return
    MIG_OUT.mkdir(parents=True, exist_ok=True)
    for p in atom_mig.iterdir():
        if p.is_file():
            shutil.copy2(p, MIG_OUT / p.name)
    readme = atom_mig.parent / "migration_prompts" / "README.md"
    if readme.is_file():
        txt = _remap(_read(readme)).replace("快訊", "FLASH宿主匯報規格")
        (MIG_OUT / "README.md").write_text(txt, encoding="utf-8")


def copy_week_workers(atom_week: Path, *, dry: bool) -> None:
    for name in ("week_lyric_display.py", "keep_markup.py", "week_make_thumb.py"):
        src = atom_week / name
        if not src.is_file():
            print(f"skip missing {name}")
            continue
        dest = PKG / name
        print(f"{'dry' if dry else 'copy'} {name}")
        if not dry:
            shutil.copy2(src, dest)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument(
        "--atom-week",
        default=os.path.expanduser(os.environ.get("ATOM_WEEK_ROOT", "~/atom/WEEK")),
        help="atom WEEK 根目錄",
    )
    args = ap.parse_args()
    dry = not args.apply
    atom = Path(args.atom_week).expanduser()
    mig = atom / "export" / "migration_prompts"
    if not mig.is_dir():
        raise SystemExit(f"找不到 {mig}")

    n = sync_prompts(mig, dry=dry)
    sync_product_door(mig, dry=dry)
    sync_migration_export(mig, dry=dry)
    copy_week_workers(atom, dry=dry)
    print(f"parts={n} dry={dry}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())