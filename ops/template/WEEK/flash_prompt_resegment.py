#!/usr/bin/env python3
"""一次性／維護：舊 lifecycle 檔名 → 語意分檔（硬｜2026-11-29）。"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

FLASH = Path(__file__).resolve().parent
PROMPTS = FLASH / "prompts"
ARCH = PROMPTS / "_archive_lifecycle_2026-11-29"


def read(name: str) -> str:
    p = PROMPTS / name
    if not p.is_file():
        p = ARCH / name
    return p.read_text(encoding="utf-8") if p.is_file() else ""


def body_only(text: str) -> str:
    lines = text.splitlines()
    if lines and lines[0].strip().startswith("<!--"):
        lines = lines[1:]
    while lines and lines[0].startswith("#"):
        lines = lines[1:]
    return "\n".join(lines).strip()


def wrap(filename: str, title: str, body: str) -> str:
    return (
        f"<!-- 正本：ops/template/WEEK/prompts/{filename}｜{title}｜2026-11-29 -->\n"
        f"# {title}\n\n"
        f"{body.strip()}\n"
    )


def extract_between(text: str, start: str, end: str | None = None) -> str:
    i = text.find(start)
    if i < 0:
        return ""
    chunk = text[i:]
    if end:
        j = chunk.find(end)
        if j > 0:
            chunk = chunk[:j]
    return chunk.strip()


def main() -> None:
    PROMPTS.mkdir(exist_ok=True)

    common = body_only(read("00_產品共通.md"))
    k01 = body_only(read("K01_選題.md"))
    k02 = body_only(read("K02_選題過.md"))
    k03 = body_only(read("K03_寫文稿.md"))
    k04 = body_only(read("K04_文稿過.md"))
    k05 = body_only(read("K05_備公開資源.md"))
    k06 = body_only(read("K06_備自製資源.md"))
    m00 = body_only(read("M00_製片.md"))
    k07 = body_only(read("K07_成片過.md"))
    m02 = body_only(read("M02_發佈.md"))
    m03 = body_only(read("M03_封面與說明.md"))
    m04 = body_only(read("M04-07_清單營運.md"))

    ai_model = extract_between(
        common,
        "- **模型（硬｜與 SDK 一致）：**",
        "\n- **雙隊列",
    )
    ai_model = (
        "**Cursor／SDK 選模（硬）**\n\n"
        + ai_model
        + "\n\n"
        + "- **驗證：** `ops/cron/verify_composer_standard.sh`（log `START` 須含 `fast=off`）。\n"
        + "- **正本規則：** `.cursor/rules/no-ai-model-fast-default.mdc`。"
    )

    i0 = common.find("- **模型（硬｜與 SDK 一致）：**")
    i1 = common.find("- **雙隊列", i0 if i0 >= 0 else 0)
    pathway = (common[:i0] + common[i1:]).strip() if i0 >= 0 and i1 >= 0 else common

    wl_body = extract_between(k01, "**top10 白名單", "**當天 Google／熱搜突發")
    whitelist = (
        "**JSON 正本：** `ops/template/WEEK/TOP10_PERSON_ALLOW.json`\n\n"
        + wl_body
        + "\n\n- **工人校驗：** `topic_auto_gate.py`；選題見 `選題prompt.md`。"
    )

    topic = k01
    for cut in (
        whitelist.replace("**白名單（硬）**", "").strip()[:80],
        "**top10 白名單",
    ):
        pass
    topic = re.sub(
        r"\*\*top10 白名單.*?(?=\*\*當天 Google|\*\*一句選題|硬排除：)",
        "",
        k01,
        count=1,
        flags=re.DOTALL,
    ).strip()

    banned = """**唯一詞表正本（硬）：** `ops/system/docs/BANNED_WORDS.md`（寫稿／標題／說明／口播只認此檔；改詞先改詞表）。

**本產品掛點摘要：**
- 口播禁套話、收尾、問句 → §E；IR／法庭堆砌 → §F；收束 → §G
- Studio【標題】、封面大標 Neg → §D；說明欄禁外洩產線話術 → §I
- 標題圈「一週」禁、內文不禁 → §H（`.cursor/rules/no-yizhou-brand.mdc`）

**寫稿時：** 掃 §A–B 野味底牌（禁唸成品）；§E 開場／收尾；寫完對照 §F–G。

**分檔：** 講稿敘事講稿敘事＝`寫文稿prompt.md`；〔〕專名與字幕 → `歌詞prompt.md`；TTS 切段 → `讀音分割prompt.md`。
"""

    # 歌詞：M00 歌詞段 + K03 專名〔〕
    lyrics_m00 = extract_between(m00, "- **歌詞：**", "\n- **講稿用字")
    lyrics_k03 = extract_between(k03, "- **專名〔〕＝大眾叫法一枚", "自我检完")
    if not lyrics_k03:
        lyrics_k03 = extract_between(k03, "- **專名〔〕", "- 法庭／IR")
    lyrics = (
        lyrics_m00
        + "\n\n"
        + "**講稿→歌詞（硬）**\n"
        + lyrics_k03
        + "\n\n- **工人：** `keep_markup.py`｜`lyrics_keep_phrases.txt`｜`make_yt_video.py --vertical --lyrics`\n"
        + "- **規則補充：** `.cursor/rules/shorts-cover.mdc`（豎片四行歌詞）。"
    )

    pronunciation = extract_between(k03, "格式：每行一段意群", "【基本公式")
    pronunciation += "\n\n" + extract_between(
        m00, "- **講稿用字（硬｜歌詞＝原文）：**", "- **有 MP3"
    )
    pronunciation = (
        "**TTS 切段（硬）**\n\n"
        + pronunciation
        + "\n\n- **工人：** `tts_chunks.py`（意群、停頓＝`tts.config.json`；`#` 註解略過）\n"
        + "- **錄音口令：** 快訊錄音（M01）→ 見 `錄音prompt.md`"
    )

    record = extract_between(m00, "- **快訊錄音：**", "\n- **快訊錄像")
    record = (
        record
        + "\n\n- **殼：** `run_episode.sh --audio-only`\n"
        + "- **資源大臣｜免費：** Edge TTS／曉伊"
    )

    layout = extract_between(m00, "- **快訊錄像：**", "\n- **形態")
    layout += "\n\n" + extract_between(m00, "- **形態：**", "\n- **時長硬閘")
    layout += "\n\n" + extract_between(m00, "- **版式：**", "\n- **歌詞")
    layout = (
        "**豎片 Shorts 畫面（硬）**\n\n"
        + layout
        + "\n\n- **工人：** `package_episode` + `make_yt_video --vertical --lyrics`\n"
        + "- **歌詞排版** → 見 `歌詞prompt.md`（勿與本檔混改）。"
    )

    portrait = (
        extract_between(common, "- **頭像／media 庫", "\n- **預設 privacy")
        + "\n\n"
        + body_only(k06)
        + "\n\n- **OpenArt 鏈：** `ops/assets/portraits/OPENART_TOOLCHAIN.md`"
        + "\n- **庫外／熱搜擴庫流程** → 見 `選題prompt.md`（非白名單預設禁燒 OpenArt）。"
    )

    cover = extract_between(m03, "【封面｜口令「快訊上封面」】", "【通知（硬）】")
    cover += "\n\n- **規則補充：** `.cursor/rules/shorts-cover.mdc`｜`title_layout.py`"
    cover_studio = extract_between(k03, "【硬｜標題／大標】", "【硬｜口語通順")
    cover = cover_studio + "\n\n" + cover

    narr = re.sub(
        r"【硬｜禁詞本】.*?(?=格式：每行)",
        "【禁詞】見 `禁詞prompt.md`（詞表＝`BANNED_WORDS.md`）。\n\n",
        k03,
        count=1,
        flags=re.DOTALL,
    )
    narr = re.sub(
        r"- \*\*專名〔〕.*?(?=- 法庭／IR)",
        "（專名〔〕與字幕規則 → `歌詞prompt.md`｜TTS 格式 → `讀音分割prompt.md`）\n\n",
        narr,
        count=1,
        flags=re.DOTALL,
    )

    publish = m02 + "\n\n" + extract_between(m03, "【說明欄｜推廣", "【封面｜")

    files: list[tuple[str, str, str, str]] = [
        ("快訊產品通路prompt.md", "快訊產品通路", "common", pathway),
        ("AI模型特殊指令prompt.md", "AI 模型特殊指令", "ai", ai_model),
        ("白名單prompt.md", "白名單", "whitelist", whitelist),
        ("選題prompt.md", "選題", "topic", topic),
        ("選題過prompt.md", "選題過 K02", "topic_pass", k02),
        ("寫文稿prompt.md", "寫文稿 K03", "narration", narr),
        ("禁詞prompt.md", "禁詞", "banned", banned),
        ("文稿過prompt.md", "文稿過 K04", "narration_pass", k04),
        ("備公開資源prompt.md", "備公開資源 K05", "res_public", k05),
        ("AI頭像製作prompt.md", "AI 頭像製作", "portrait", portrait),
        ("讀音分割prompt.md", "讀音分割", "tts", pronunciation),
        ("錄音prompt.md", "錄音 M01", "audio", record),
        ("short畫面佈局prompt.md", "Short 畫面佈局", "layout", layout),
        ("歌詞prompt.md", "歌詞", "lyrics", lyrics),
        ("成片過prompt.md", "成片過 K07", "publish_pass", k07),
        ("short封面佈局prompt.md", "Short 封面佈局", "cover", cover),
        ("發佈prompt.md", "發佈 M02", "publish", publish),
        ("清單營運prompt.md", "清單營運 M04–M07", "ops", m03.split("【通知（硬）】")[-1].strip() + "\n\n" + m04),
    ]

    manifest_parts = []
    for fn, title, sid, body in files:
        (PROMPTS / fn).write_text(wrap(fn, title, body), encoding="utf-8")
        manifest_parts.append({"id": sid, "file": f"prompts/{fn}", "label": title})

    manifest = {
        "schema": "worldlens.flash_prompt_manifest/v2",
        "door": "ops/template/WEEK/PROMPT.md",
        "legacy_txt": "ops/template/WEEK/PROMPT.txt",
        "compose_intro": (
            json.loads((FLASH / "PROMPT_MANIFEST.json").read_text(encoding="utf-8")).get(
                "compose_intro"
            )
            or ""
        ),
        "parts": manifest_parts,
    }
    (FLASH / "PROMPT_MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    door_rows = "| 分檔 | 用途 | 口令／階 |\n|---|---|---|\n"
    hint = {
        "快訊產品通路prompt.md": "①–⑩ 共通｜產品ID／隊列",
        "AI模型特殊指令prompt.md": "Composer Standard",
        "白名單prompt.md": "K01 硬閘",
        "選題prompt.md": "快訊選題 K01",
        "選題過prompt.md": "快訊選題過 K02",
        "寫文稿prompt.md": "快訊寫文稿 K03",
        "禁詞prompt.md": "掛 `BANNED_WORDS.md`",
        "文稿過prompt.md": "快訊文稿過 K04",
        "備公開資源prompt.md": "快訊備公開資源 K05",
        "AI頭像製作prompt.md": "快訊備自製資源 K06",
        "讀音分割prompt.md": "M01 前｜`tts_chunks`",
        "錄音prompt.md": "快訊錄音 M01",
        "short畫面佈局prompt.md": "快訊錄像 M10",
        "歌詞prompt.md": "ASS／字幕",
        "成片過prompt.md": "快訊成片過 K07",
        "short封面佈局prompt.md": "快訊上封面 M03",
        "發佈prompt.md": "快訊發佈 M02",
        "清單營運prompt.md": "M04–M07／通知",
    }
    for fn, _, _, _ in files:
        door_rows += f"| `prompts/{fn}` | {hint.get(fn, '')} |\n"

    door = f"""<!-- 正本：ops/template/WEEK/PROMPT.md｜快訊門牌｜2026-11-29 -->
# 快訊產品門牌

{manifest["compose_intro"]}

**硬｜分檔編輯：** 只改 `prompts/*prompt.md`；**禁** chat 內當第二正本。  
**組裝全文：** `python3 ops/template/WEEK/flash_prompt_io.py --print`  
**單檔：** `flash_prompt_io.py --stage topic`（id 見 `PROMPT_MANIFEST.json`）

## 語意分檔

{door_rows}

詳 `docs/PRODUCT_SHEET.md`「快訊產品（O25）」。
"""
    (FLASH / "PROMPT.md").write_text(door, encoding="utf-8")

    for old in list(PROMPTS.glob("*.md")):
        if old.name.startswith(("00_", "K", "M")) or "M04-07" in old.name:
            ARCH.mkdir(exist_ok=True)
            shutil.move(str(old), str(ARCH / old.name))

    print("OK", len(files), "semantic files")


if __name__ == "__main__":
    main()