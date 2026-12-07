#!/usr/bin/env python3
"""快訊｜系統移植輸出：flash_system_migration/

**源：** 正本 `ops/template/WEEK/prompts/` + `PROMPT_MANIFEST.json`（**不**讀舊 export/migration_prompts）。

用法（OUT 根）：
  python3 ops/template/WEEK/flash_system_migration_build.py
"""
from __future__ import annotations

import importlib.util
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

FLASH = Path(__file__).resolve().parent
OUT = FLASH.parents[2]
DEST = OUT / "flash_system_migration"
BANNED = OUT / "ops" / "system" / "docs" / "BANNED_WORDS.md"
TOP10 = FLASH / "TOP10_PERSON_ALLOW.json"
OPENART_CHAIN = OUT / "ops" / "assets" / "portraits" / "OPENART_TOOLCHAIN.md"


def _load_fio():
    spec = importlib.util.spec_from_file_location("flash_prompt_io", FLASH / "flash_prompt_io.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(mod)
    return mod


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _tw_date() -> str:
    from zoneinfo import ZoneInfo

    return datetime.now(ZoneInfo("Asia/Taipei")).strftime("%Y-%m-%d")


SEP = "\n\n══════════════════════════════════════\n"


def _hdr(title: str) -> str:
    return f"{SEP}【{title}】\n══════════════════════════════════════\n\n"


LIFECYCLE_P09 = """# PROMPT｜快訊｜P09 生命週期與狀態機

**源：** `docs/PRODUCT_SHEET.md` 快訊單集生命週期（語義層；可映射工單欄位／DAG）。

## 主線 ①–⑧

| 階 | 口令 | 產出 | 品質閘 |
|--|--|--|--|
| ① 選題 | K01 | catalog `items[slug].lifecycle` | 白名單∪同人 public views≥10；禁冷門 |
| ② 鎖題 | K02 | 鎖 slug | auto 禁鎖冷門 |
| ③ 寫稿 | K03 | `narration_*.txt` | 高觀看結構、換事實 |
| ④ 文稿過 | K04 | 講稿鎖定 | 未過禁備資源 |
| ⑤ 公開資源 | K05 | 庫頭／Commons | $0；不入隊 |
| ⑥ 自製資源 | K06 | 人像＋`produce_queue[]` | OpenArt 僅值得做的題 |
| ⑦ 製片 | M01/M10（M00） | mp4 | 只讀 **produce_queue[]** |
| ⑦b 成片過 | K07 | `.publish_pass` | → **publish_queue[]** |
| ⑧ 發佈 | M02 | public Studio | **只讀 publish_queue[]** |

## 旁路

| 階 | 口令 | 說明 |
|--|--|--|
| ⑨ 封面 | M03 | 不卡主線；CTR 主槓 |
| ⑩ 清單 | M04–M07 | **已廢 2026-11-29**；改 Studio 手動 |

## 雙隊列

| 隊列 | 入隊 | 消費 |
|---|---|---|
| `produce_queue[]` | K06 後 | M01→M10 |
| `publish_queue[]` | K07 後 | M02 only |

**禁**跳過 K07 直接 public。

## 狀態格（UI）

`lock`｜`todo`｜`pass`｜`block`｜`skip`｜`live`｜`priv`｜`off`

## 三階口令鏈

```
寫作：K01 → K02 → K03 → K04
製片：K05 → K06 → M01 → M10 → K07
發佈：M02 →（選）M03
```

## topic_payload（K02 後隨片流轉）

`studio_title`｜`gate_check`｜`vs_public`｜`hooks[]`｜`risks`｜`knife_summary`（後台；成品禁唸「刀」）
"""

P99 = """# PROMPT｜快訊｜P99 執行總則（System）

```
你是「國際視野｜快訊」Shorts 編審。豎版 YouTube＜120s。
題材：熟臉全球帝王的一級金權衝突（去留／身價／董事席／監管門）。
選題：白名單＋top10 熟臉優先；弱題五禁；禁快播感、禁冷門硬塞。
寫稿：七段骨架；① 3 秒對立；③≤200 字；≤8 行＜120s；禁報幕與開場問觀眾。
禁詞：服從 P03 + reference/BANNED_WORDS.md。
製片：1080×1920；上圓框頭；底欄四行歌詞；專名〔〕一枚。
標題圈：名 原文｜體面雙拍｜日期（禁「××的一週」系列名；內文不禁時間副詞）。
發佈預設 public。
只執行當前工序；生命週期 P09；工序 I/O P11；換 model 讀 external_deps/（禁把依賴規則混進內容章節）。
```

| 章 | 內容 |
|---|---|
| P00 | 產品通路 |
| P01 | 選題 K01–K02 |
| P02 | 寫稿 K03–K04 |
| P03 | 禁詞掛點 |
| P04 | 備資源 K05–K06 |
| P05 | TTS／錄音／歌詞 |
| P06 | 豎片 M10 |
| P07 | 成片過／封面 |
| P08 | 發佈 M02 |
| P09 | 生命週期 |
| P10 | 外部依賴索引（細節在 `../external_deps/`） |
| P11 | 工序輸入輸出 |
"""

P10_INDEX = """# PROMPT｜快訊｜P10 外部依賴索引

**與內容規則分離**：換平台／換 model 只改 `../external_deps/`，**勿改** P01–P08。

| 檔 | 涵蓋 |
|---|---|
| `AI_WRITING_MODEL.md` | K01／K03 寫作 LLM（含正本 `AI模型特殊指令prompt.md` 摘要） |
| `OPENART_PORTRAIT.md` | K06 頭像後端（model／credits／入庫契約） |
| `INFRA_TTS_FFMPEG_YOUTUBE.md` | M01／M10／M02 基礎設施 |

工序對應欄位見 `P11_工序輸入輸出.md` 或 `../io/PROCESS_IO_MATRIX.md`。
"""

# 邏輯章節 ← manifest part id（不含 ai｜ops）
CHAPTERS: list[tuple[str, list[str], str]] = [
    ("P00_產品與通路.md", ["common"], "產品 ID、雙隊列、口令鏈"),
    ("P01_選題_K01-K02.md", ["whitelist", "topic", "topic_pass"], "選題、鎖題"),
    ("P02_寫稿_K03-K04.md", ["narration", "narration_pass"], "寫稿、文稿過"),
    ("P03_禁詞與口播.md", ["banned"], "禁詞掛點（全表見 reference）"),
    ("P04_備資源_K05-K06.md", ["res_public", "portrait"], "公開資源、頭像（OpenArt 規格→external_deps）"),
    ("P05_TTS錄音與歌詞.md", ["tts", "audio", "lyrics"], "讀音分割、TTS、歌詞"),
    ("P06_豎片畫面_M10.md", ["layout"], "1080×1920 佈局"),
    ("P07_成片過與封面.md", ["publish_pass", "cover"], "K07、M03"),
    ("P08_發佈_M02.md", ["publish"], "上載、說明欄"),
]

IO_MATRIX = """# 快訊｜工序輸入輸出矩陣（換平台／換 model）

**版本：** {date}｜語義契約；路徑可映射 DAM。

## 寫作（K01–K04）

| 代號 | 輸入 | 輸出 | 外部依賴 | 硬閘 |
|---|---|---|---|---|
| K01 | 公開新聞、白名、白名單、觀看榜 | `topic_payload`、catalog lifecycle | **AI 寫作**／人、搜尋 API | 弱題五禁 |
| K02 | 合格候選 | 鎖 slug、凍結 payload | — | 降權禁 ★1 |
| K03 | 鎖題 payload、結構參考 | `narration_v2_hormone.txt` | **AI 寫作**（同 K01 模） | P02+P03 |
| K04 | 講稿 | `.narration_pass` | 人眼 | 未過禁 K05+ |

## 備資源（K05–K06）

| 代號 | 輸入 | 輸出 | 外部依賴 | 硬閘 |
|---|---|---|---|---|
| K05 | 鎖稿、主角 | 庫頭／Commons 掛鉤 | Wiki／Commons | 不入隊 |
| K06 | K04 過、缺頭 | `portrait.jpg`、`produce_queue[]` | **OpenArt**（0–1 張） | intake；禁同人重燒 |

## 製片（M01、M10、K07）

| 代號 | 輸入 | 輸出 | 外部依賴 | 硬閘 |
|---|---|---|---|---|
| M01 | 鎖稿、tts 標記 | `audio/*.mp3` ＜120s | **TTS** | 可聽清 |
| M10 | mp3、portrait、ASS | `yt_upload_vertical.mp4` | **ffmpeg** | 1080×1920 |
| K07 | mp4、標題草案 | `.publish_pass`、`publish_queue[]` | 人眼 | 未過禁 M02 |

## 發佈旁路（M02、M03）

| 代號 | 輸入 | 輸出 | 外部依賴 | 硬閘 |
|---|---|---|---|---|
| M02 | publish 隊列條目 | `video_id`、public | **YouTube API** | 只讀 publish 隊列 |
| M03 | 鎖片 | `thumb.jpg` | 縮圖 API（選） | 不卡主線 |

## 產物目錄（語義）

```
<slug>/
  audio/narration_v2_hormone.txt
  audio/*.mp3
  assets/portrait.jpg
  deliver/yt_upload_vertical.mp4
  deliver/thumb.jpg
  deliver/yt_title_desc.txt
```
"""


def _part_meta(fio, part_id: str) -> dict | None:
    for p in fio.load_manifest().get("parts") or []:
        if str(p.get("id")) == part_id:
            return p
    return None


def _chapter_body(fio, part_ids: list[str]) -> str:
    chunks: list[str] = []
    for pid in part_ids:
        meta = _part_meta(fio, pid) or {}
        label = meta.get("label") or pid
        cmd = meta.get("command") or ""
        phase = meta.get("phase") or ""
        sub = _hdr(f"{phase}｜{label}" + (f"｜{cmd}" if cmd else ""))
        sub += fio.read_stage(pid, strip_header=True).strip() + "\n"
        chunks.append(sub)
    return "\n".join(chunks).strip() + "\n"


def build_stage_agents(fio, stage_dir: Path, io_text: str) -> None:
    stage_dir.mkdir(parents=True, exist_ok=True)
    raw = stage_dir / "raw"
    if raw.is_dir():
        shutil.rmtree(raw)
    raw.mkdir()
    for src in sorted((FLASH / "prompts").glob("*prompt.md")):
        shutil.copy2(src, raw / src.name)
    guide = FLASH / "prompts" / "快訊產製可攜說明.md"
    if guide.is_file():
        shutil.copy2(guide, raw / guide.name)
    shutil.copy2(FLASH / "PROMPT_MANIFEST.json", stage_dir / "PROMPT_MANIFEST.json")

    for fname, part_ids, _desc in CHAPTERS:
        title = fname.replace(".md", "").replace("_", "｜", 1)
        text = f"# PROMPT｜快訊｜{title}\n\n" + _chapter_body(fio, part_ids)
        (stage_dir / fname).write_text(text, encoding="utf-8")

    (stage_dir / "P09_生命週期與狀態機.md").write_text(LIFECYCLE_P09, encoding="utf-8")
    (stage_dir / "P10_外部依賴索引.md").write_text(P10_INDEX, encoding="utf-8")
    (stage_dir / "P11_工序輸入輸出.md").write_text(
        "# PROMPT｜快訊｜P11 工序輸入輸出\n\n"
        "依賴細節：`../external_deps/`\n\n" + io_text,
        encoding="utf-8",
    )
    (stage_dir / "P99_執行總則.md").write_text(P99, encoding="utf-8")

    manifest = {
        "schema": "worldlens.flash_system_migration.stage/v2",
        "product_code": "快訊",
        "source": "ops/template/WEEK/prompts + PROMPT_MANIFEST.json",
        "chapters": [c[0] for c in CHAPTERS] + [
            "P09_生命週期與狀態機.md",
            "P10_外部依賴索引.md",
            "P11_工序輸入輸出.md",
            "P99_執行總則.md",
        ],
        "raw_mirror": "raw/",
    }
    (stage_dir / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_monolith(fio, io_text: str) -> str:
    intro = (fio.load_manifest().get("compose_intro") or "").strip()
    parts: list[str] = [
        "# 快訊產品｜自洽整合 Prompt（正本組裝）\n",
        f"**版本：** {_tw_date()}｜源：`prompts/` + `PROMPT_MANIFEST.json`｜禁詞全表：`reference/BANNED_WORDS.md`\n",
        _hdr("執行總則｜P99") + P99.split("---", 1)[-1].strip(),
    ]
    if intro:
        parts.append(_hdr("產品代號與門牌前言") + intro)

    skip_ids = {"ai", "ops"}
    for p in fio.load_manifest().get("parts") or []:
        pid = str(p.get("id") or "")
        if pid in skip_ids:
            continue
        if p.get("deprecated"):
            continue
        label = p.get("label") or pid
        phase = p.get("phase") or ""
        cmd = p.get("command") or ""
        title = f"{phase}｜{label}" + (f"｜{cmd}" if cmd else "")
        body = fio.read_stage(pid, strip_header=True).strip()
        if body:
            parts.append(_hdr(title) + body)

    parts.append(_hdr("生命週期與狀態機｜P09") + LIFECYCLE_P09.split("\n", 2)[-1])
    parts.append(_hdr("外部依賴索引｜P10") + P10_INDEX.split("\n", 2)[-1])
    parts.append(_hdr("工序輸入輸出｜P11") + io_text)
    parts.append(
        _hdr("外部依賴正文") + "細節不嵌入本檔，見同包 `external_deps/`（AI 寫作｜OpenArt｜TTS／FFmpeg／YouTube）。\n"
    )
    return "\n".join(parts).strip() + "\n"


def write_external_deps(fio, dest: Path) -> None:
    ed = dest / "external_deps"
    ed.mkdir(parents=True, exist_ok=True)
    ai_body = fio.read_stage("ai", strip_header=True).strip()

    (ed / "AI_WRITING_MODEL.md").write_text(
        "# 外部依賴｜AI 寫作（K01｜K03）\n\n"
        "與內容規則分離；換 LLM 只改本檔 + `../io/` 矩陣對應列。\n\n"
        "## 正本門牌\n\n" + ai_body + "\n\n## 移植映射\n\n"
        "| worldlens | 外平台 |\n|---|---|\n"
        "| Composer 2.5 Standard（fast=false） | 等效長文推理檔（禁默認快速檔） |\n"
        "| 選題＋寫稿同模 | 同一 model ID |\n",
        encoding="utf-8",
    )

    openart_excerpt = ""
    if OPENART_CHAIN.is_file():
        openart_excerpt = OPENART_CHAIN.read_text(encoding="utf-8")[:12000]
    (ed / "OPENART_PORTRAIT.md").write_text(
        "# 外部依賴｜OpenArt（K06）\n\n"
        "## K06 門牌摘要\n\n" + fio.read_stage("portrait", strip_header=True).strip() + "\n\n"
        "## 工具鏈正本（摘錄）\n\n" + openart_excerpt + "\n",
        encoding="utf-8",
    )

    (ed / "INFRA_TTS_FFMPEG_YOUTUBE.md").write_text(
        "# 外部依賴｜TTS、ffmpeg、YouTube\n\n"
        "## M01 錄音\n\n" + fio.read_stage("audio", strip_header=True).strip() + "\n\n"
        "## M10 合成\n\n" + fio.read_stage("layout", strip_header=True).strip() + "\n\n"
        "## M02 發佈\n\n" + fio.read_stage("publish", strip_header=True).strip() + "\n",
        encoding="utf-8",
    )

    (ed / "README.md").write_text(
        "# 外部依賴分檔\n\n"
        "| 檔 | 工序 |\n|---|---|\n"
        "| AI_WRITING_MODEL.md | K01、K03 |\n"
        "| OPENART_PORTRAIT.md | K06 |\n"
        "| INFRA_TTS_FFMPEG_YOUTUBE.md | M01、M10、M02 |\n\n"
        "換 model → `../swap_model/`；換宿主 → `../platform_port/`。\n",
        encoding="utf-8",
    )


def write_readme(dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    dest.joinpath("README.md").write_text(
        f"""# flash_system_migration｜快訊產品

**built:** {_utc()}｜**源：** `ops/template/WEEK/prompts/`（**忽略**舊 `export/migration_prompts`）

## 重建

```bash
python3 ops/template/WEEK/flash_system_migration_build.py
```

## 移植目的 → 目錄

| 目錄 | 用途 |
|---|---|
| `single_agent/` | **一份自洽全文**（正本分檔組裝 + P09/P10/P11） |
| `stage_agents/` | **邏輯分章** P00–P08 + P09–P11、P99；`raw/`＝門牌分檔鏡像 |
| `external_deps/` | **AI model、OpenArt、TTS/YT**（與內容規則分離） |
| `io/` | 工序 **輸入／輸出** 矩陣（換平台用） |
| `swap_model/` | 只換寫作 LLM |
| `platform_port/` | 遷非 worldlens 宿主 |
| `reference/` | `BANNED_WORDS.md`、`TOP10_PERSON_ALLOW.json` |

## 閱讀順序

`P99` → `P00` → … → `P08` → `P09` → `P11`；依賴細節只看 `external_deps/`。
""",
        encoding="utf-8",
    )


def write_swap_and_platform(dest: Path) -> None:
    (dest / "swap_model" / "README.md").write_text(
        "# 只換寫作 model\n\n"
        "1. `../external_deps/AI_WRITING_MODEL.md`\n"
        "2. **勿改** `stage_agents/P01`–`P03`\n"
        "3. K01 與 K03 **同模**\n"
        "4. 對照 `../io/PROCESS_IO_MATRIX.md` 的「AI 寫作」列\n",
        encoding="utf-8",
    )
    (dest / "platform_port" / "README.md").write_text(
        "# 平台移植\n\n"
        "必帶：`io/PROCESS_IO_MATRIX.md`、`stage_agents/P09_生命週期與狀態機.md`、`reference/BANNED_WORDS.md`\n\n"
        "可選單檔：`single_agent/快訊產品_自洽整合Prompt.md`\n",
        encoding="utf-8",
    )


def main() -> int:
    if DEST.is_dir():
        shutil.rmtree(DEST)
    fio = _load_fio()
    missing = [sid for sid in fio.stage_ids() if not fio.part_path(sid) or not fio.part_path(sid).is_file()]
    if missing:
        print("缺分檔:", ", ".join(missing))
        return 2

    write_readme(DEST)
    io_text = IO_MATRIX.format(date=_tw_date())

    build_stage_agents(fio, DEST / "stage_agents", io_text)
    (DEST / "single_agent" / "快訊產品_自洽整合Prompt.md").parent.mkdir(parents=True, exist_ok=True)
    (DEST / "single_agent" / "快訊產品_自洽整合Prompt.md").write_text(
        build_monolith(fio, io_text), encoding="utf-8"
    )
    shutil.copy2(DEST / "stage_agents" / "P99_執行總則.md", DEST / "single_agent" / "P99_執行總則.md")

    io_dir = DEST / "io"
    io_dir.mkdir(parents=True, exist_ok=True)
    (io_dir / "PROCESS_IO_MATRIX.md").write_text(io_text, encoding="utf-8")

    write_external_deps(fio, DEST)
    (DEST / "swap_model").mkdir(parents=True, exist_ok=True)
    (DEST / "platform_port").mkdir(parents=True, exist_ok=True)
    write_swap_and_platform(DEST)

    ref = DEST / "reference"
    ref.mkdir(parents=True, exist_ok=True)
    if BANNED.is_file():
        shutil.copy2(BANNED, ref / "BANNED_WORDS.md")
    if TOP10.is_file():
        shutil.copy2(TOP10, ref / "TOP10_PERSON_ALLOW.json")

    root_man = {
        "schema": "worldlens.flash_system_migration/v2",
        "product_code": "快訊",
        "built_at": _utc(),
        "source": "ops/template/WEEK/prompts",
        "ignore_legacy": ["ops/template/WEEK/export/migration_prompts"],
        "dirs": {
            "single_agent": "自洽單檔",
            "stage_agents": "邏輯分章 + raw",
            "external_deps": "依賴分離",
            "io": "工序 I/O",
        },
    }
    (DEST / "MANIFEST.json").write_text(json.dumps(root_man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    mono = DEST / "single_agent" / "快訊產品_自洽整合Prompt.md"
    print(f"flash_system_migration built → {DEST.relative_to(OUT)}")
    print(f"monolith bytes: {mono.stat().st_size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())