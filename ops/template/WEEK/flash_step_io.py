#!/usr/bin/env python3
"""影片工序 I/O 正本（每步：輸入｜輸出｜依賴｜影響產出的全部規範檔｜相對 OUT）。

供 O25 彈層、PRODUCT_SHEET；`<slug>`＝產品ID。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

_FLASH = Path(__file__).resolve().parent
_OUT = _FLASH.parent.parent.parent

# —— 影響產出｜規範檔（路徑｜一句用途）——

_DOCS_K01_WRITE = [
    "ops/template/WEEK/PROMPT.md｜門牌索引；chat 組裝入口",
    "ops/template/WEEK/PROMPT_MANIFEST.json｜分檔清單／lifecycle",
    "ops/template/WEEK/prompts/快訊產品通路prompt.md｜產品ID／工序共通",
    "ops/template/WEEK/prompts/AI模型特殊指令prompt.md｜Composer Standard／禁 Fast",
    "ops/template/WEEK/prompts/白名單prompt.md｜K01 主角門檻（廢 top10；library_slug）",
    "ops/template/WEEK/prompts/00_手動工序索引.md｜手動全流程（bundle 選配）",
    "ops/template/WEEK/prompts/選題寫稿外AI通路prompt.md｜bundle 選配說明",
    "ops/template/WEEK/prompts/選題prompt.md｜豪門宮鬥軸＋階段性結果閘（禁週記流水）",
    "ops/system/docs/GROWTH_STRATEGY.md｜Feed／訂閱策略（選題引用）",
    "ops/system/docs/BANNED_WORDS.md｜全站禁詞正本（標題圈等）",
    "docs/PITFALLS.md｜避坑紀錄（cron／路徑／閘門血淚）",
    "docs/PRODUCT_SHEET.md｜產品鐵律／部件正本 goods",
]

_DOCS_K03_EXTRA = [
    "ops/template/WEEK/prompts/寫文稿prompt.md｜階段章寫稿／匯報規格／＞180s",
    "ops/template/WEEK/prompts/禁詞prompt.md｜掛 BANNED_WORDS｜口播禁詞",
    "ops/template/WEEK/PROMPT.txt｜legacy 對照（非 chat 主入口）",
]

_CHAT_COMPOSE_NOTE = (
    "【Chat 口令寫作】≈ flash_prompt_io.compose_plain_for_agents()："
    "PROMPT_MANIFEST 分檔全文串接（含上列 prompts/；詳 PROMPT.md 表）"
)

_SDK_K01 = (
    "ops/template/WEEK/cron/flash_auto_topic_agent.py｜"
    "SDK 首則＝k01_prompt_shell；Agent 另 Read 上列檔（禁內嵌全文）"
)
_SDK_K03 = (
    "ops/template/WEEK/cron/flash_auto_topic_agent.py｜"
    "build_narration_prompt（K03 only）"
)

_RUNTIME_K01 = [
    "runs/HANDOFF.md｜近題／產線現況（禁整庫廣掃 goods）",
    "goods/week/<slug>/topic/CURRENT.md｜已定可覆寫",
    "goods/week/<slug>/README.md｜薄章",
    "ops/template/WEEK/WEEK_CATALOG.json｜items[<slug>] 比刀（禁整檔讀）",
    "goods/week/*/topic/CURRENT.md｜近線比刀（Agent bounded）",
    "ops/assets/portraits/INDEX.md｜肖像庫總表（各庫見子目錄）",
]

_RUNTIME_K03 = [
    "goods/week/<slug>/topic/CURRENT.md｜刀／大標（勿換題）",
    "goods/week/<slug>/README.md",
    "ops/template/WEEK/WEEK_CATALOG.json｜lifecycle.topic_payload",
    "goods/week/<slug>/audio/narration_v2_hormone.txt｜覆寫目標",
]

_DEPS_WRITE_AI = [
    "cursor-sdk + ops/secrets/.../cursor_api_key 或 CURSOR_API_KEY",
    "WORLDLENS_FACTORY_MODEL_ID｜WORLDLENS_FACTORY_API_KEY（見 factory_ai_model.py）",
    "product_prompt_gate（缺 PROMPT 軟下線）",
    "python3 ops/template/WEEK/flash_topic_register.py",
    "python3 ops/template/WEEK/ai_stage_emit.py --stage topic|narration",
]

_DEPS_M01 = [
    "Edge TTS（run_episode / tts_chunks.py）",
    "ops/template/WEEK/prompts/讀音分割prompt.md｜多音字替換規則",
    "ops/template/WEEK/tts_chunks.py",
    ".cursor/rules/shorts-cover.mdc｜歌詞字級／禁拆拉丁（製片規範）",
]


def _merged_inputs(spec: dict[str, Any]) -> list[str]:
    """跑前須有＝部件檔＋規範／prompt 正本（皆屬輸入）。"""
    items = [str(x) for x in (spec.get("inputs") or [])]
    prompts = [str(x) for x in (spec.get("prompts_affecting") or [])]
    if prompts:
        if items:
            items.append("—— 規範／prompt 正本（改文即改產出）——")
        items.extend(prompts)
    return items


def _io_sections(spec: dict[str, Any], slug: str) -> list[str]:
    """純文字段落（與 O25 JS 同序）。"""
    lines: list[str] = []
    title = spec.get("title") or ""
    if title:
        lines.append(f"【{title}｜產品ID={slug}】")
        lines.append("")

    def block(heading: str, items: list[Any]) -> None:
        if not items:
            return
        lines.append(heading)
        for x in items:
            lines.append("· " + _sub_slug(str(x), slug))
        lines.append("")

    block("【輸入｜跑前須有】", _merged_inputs(spec))
    block("【輸出｜跑完應有】", spec.get("outputs") or [])
    block("【外部依賴｜工人／API】", spec.get("deps") or [])
    note = (spec.get("chat_compose") or "").strip()
    if note:
        lines.append("【Chat 與無頭差異】")
        lines.append("· " + _sub_slug(note, slug))
        lines.append("")
    block("【運行時另讀｜不併入 SDK 首則】", spec.get("runtime_reads") or [])
    block("【用語｜別跟已廢鎖題搞混】", spec.get("glossary") or [])
    sdk = (spec.get("sdk_shell") or "").strip()
    if sdk:
        lines.extend(["【無頭 SDK 任務殼】", "· " + _sub_slug(sdk, slug), ""])
    cli = _sub_slug(str(spec.get("cli") or ""), slug)
    if cli:
        lines.extend(["【CLI】", cli, ""])
    alt = _sub_slug(str(spec.get("alt") or ""), slug).strip()
    if alt:
        lines.extend(["【或】", alt])
    while lines and lines[-1] == "":
        lines.pop()
    return lines


STEP_IO: dict[str, dict[str, Any]] = {
    "K00": {
        "title": "開產品（出生即完整體）",
        "inputs": [
            "模板正本：ops/template/WEEK/product_template/",
            "（可選）自訂產品ID、studio title、library slug",
        ],
        "outputs": [
            "goods/week/<slug>/ ①–⑧ 部件齊（topic／講稿／頭像／deliver 試片）",
            "硬：一出生即可 M01→M10→M02（品質＝後改；非缺件／非等隊）",
            "占位＝預填試片內容，不是「尚未生成」",
            "ops/template/WEEK/export/WEEK_FULL_bundle.md（外AI｜template 內生成 bundle）",
            "ops/template/WEEK/prompts/GoogleAI模擬產線prompt.md（執行 bundle 後｜Gemini 匯入用法）",
        ],
        "deps": ["python3 flash_open_product.py｜flash_product_scaffold.py"],
        "prompts_affecting": [
            "ops/template/WEEK/PROMPT_MANIFEST.json｜全部分檔清單",
            "ops/template/WEEK/product_template/｜初值文案（非 AI 門牌）",
        ],
        "cli": "python3 ops/template/WEEK/flash_open_product.py --slug <slug>",
        "alt": "手複製 product_template/ 到 goods/week/<slug>/ 並替換 {{PRODUCT_ID}}",
        "manual_ai_bundle": (
            "python3 ops/template/WEEK/flash_manual_ai_bundle.py "
            "--slug _open_product_ --step FULL --write"
        ),
    },
    "K01": {
        "title": "影片選題（K01）",
        "inputs": [
            "goods/week/<slug>/ 已存在（K00 或 slot）",
            "（可選手改）goods/week/<slug>/topic/CURRENT.md",
            "goods/week/<slug>/README.md",
        ],
        "outputs": [
            "goods/week/<slug>/topic/CURRENT.md（題目正本）",
            "goods/week/<slug>/assets/portrait_library_slug.txt（選定主角／肖像庫名時；非 K02）",
            "goods/week/<slug>/README.md（flash_run_readme / register 版型）",
            "ops/template/WEEK/WEEK_CATALOG.json（鏡像 items[<slug>].lifecycle.topic_payload）",
        ],
        "deps": _DEPS_WRITE_AI,
        "prompts_affecting": list(_DOCS_K01_WRITE),
        "chat_compose": _CHAT_COMPOSE_NOTE,
        "runtime_reads": list(_RUNTIME_K01),
        "sdk_shell": _SDK_K01,
        "cli": (
            'OUT_ROOT="$(pwd -L)" WEEK_RUN_SLUG=<slug> FORCE_AUTO_TOPIC=1 '
            "/bin/bash ops/template/WEEK/cron/flash_auto_topic.sh"
        ),
        "alt": (
            "無 token：python3 ops/template/WEEK/flash_manual_ai_bundle.py "
            "--slug <slug> --step K01 --write → 貼外部 AI → 寫回 topic/CURRENT.md"
        ),
        "manual_ai_bundle": (
            "python3 ops/template/WEEK/flash_manual_ai_bundle.py "
            "--slug <slug> --step K01 --write"
        ),
        "glossary": [
            "【鎖鎖臉】＝本集主角＝ops/assets/portraits/<library_slug>；寫 portrait_library_slug.txt",
            "【鎖題／K02】＝已廢 2026-11-30；無「選題過」閘｜題目正本＝topic/CURRENT.md 隨時可改",
            "列表「⑩鎖」＝尚未上載 Studio（未發佈）｜≠鎖題",
        ],
    },
    "K03": {
        "title": "影片寫文稿（K03）",
        "inputs": [
            "goods/week/<slug>/topic/CURRENT.md（硬｜勿換題）",
            "goods/week/<slug>/README.md",
            "WEEK_CATALOG lifecycle.topic_payload（刀／大標）",
        ],
        "outputs": [
            "goods/week/<slug>/audio/narration_v2_hormone.txt",
            "覆寫時自動 audio/archive/narration_*_REV_*.txt（無 K04 閘）",
            "ai_stage_emit --stage narration（文稿寫完登記）",
        ],
        "deps": _DEPS_WRITE_AI,
        "prompts_affecting": _DOCS_K01_WRITE[:6] + _DOCS_K03_EXTRA + _DOCS_K01_WRITE[6:],
        "chat_compose": _CHAT_COMPOSE_NOTE + "｜寫稿段以 寫文稿＋禁詞 為主",
        "runtime_reads": list(_RUNTIME_K03),
        "sdk_shell": _SDK_K03,
        "cli": (
            'OUT_ROOT="$(pwd -L)" WEEK_RUN_SLUG=<slug> '
            "/bin/bash ops/template/WEEK/cron/flash_auto_narration_once.sh"
        ),
        "alt": (
            "無 token：flash_manual_ai_bundle.py --slug <slug> --step K03 --write"
        ),
        "manual_ai_bundle": (
            "python3 ops/template/WEEK/flash_manual_ai_bundle.py "
            "--slug <slug> --step K03 --write"
        ),
    },
    "P05": {
        "title": "匯報分鏡正文（L35｜口令 匯報分鏡）",
        "inputs": [
            "goods/week/<slug>/topic/CURRENT.md",
            "goods/week/<slug>/audio/narration_v2_hormone.txt",
            "（正路）goods/week/<slug>/deliver/shot_pieces/shot_NN/{memo,compose,res,narration}.…",
            "（外 AI）goods/week/<slug>/out_source/shot_pieces/shot_NN/…",
        ],
        "outputs": [
            "（正路）goods/week/<slug>/deliver/shot_pieces/shot_NN/（一鏡一電影文字＋媒體）",
            "goods/week/<slug>/deliver/storyboard_memo_v14.md（flash_shot_pieces --assemble）",
            "goods/week/<slug>/deliver/storyboard_compose.v1.json（同上｜LIFECYCLE workshop ③ 閘）",
            "goods/week/<slug>/assets/storyboard_refs/（K05 本集資源副本）",
            "各鏡 deliver/shot_pieces/shot_NN/openart.md → plate（--doc 一鏡一檔）",
            "audio.mp3→movie.mp4；--merge-shots→yt_upload.mp4",
            "（旁路）storyboard_openart_batches/*.md→openart --doc",
            "（選配）ops/template/WEEK/export/manual_ai/<slug>/P05_bundle.md",
        ],
        "deps": [
            "① import：flash_external_ai_import.py --dir …/out_source --confirm-overwrite（單工｜只 goods；庫＝--sync-catalog）",
            "② A2 拆鏡：flash_shot_pieces.py --slug <slug> --export｜件包：--assemble",
            "③ openart 句：flash_storyboard_split.py --run goods/week/<slug>",
            "④ 製圖：flash_storyboard_openart.py --doc …/shot_NN/openart.md",
            "總包：flash_week_full_unpack.py --file WEEK_FULL_*.md --import",
            "或 import --week-full <總包.md>",
            "（選配）week_storyboard_cmd --bundle｜flash_manual_ai_bundle --step P05",
        ],
        "prompts_affecting": [
            "ops/template/WEEK/prompts/快訊產品通路prompt.md",
            "ops/template/WEEK/prompts/00_手動工序索引.md",
            "ops/template/WEEK/prompts/分鏡prompt.md",
            "ops/template/WEEK/prompts/分鏡合成機械軸.md",
            "ops/template/WEEK/prompts/short畫面佈局prompt.md",
            "ops/template/WEEK/prompts/選題寫稿外AI通路prompt.md",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_storyboard_cmd.py '
            "--slug <slug> --bundle --write"
        ),
        "alt": (
            "手動：貼分鏡prompt+short畫面佈局；勿 bundle 亦可"
        ),
        "manual_ai_bundle": (
            "python3 ops/template/WEEK/flash_manual_ai_bundle.py "
            "--slug <slug> --step P05 --write"
        ),
    },
    "K02": {
        "title": "（廢）選題過／鎖題",
        "inputs": ["—"],
        "outputs": ["—"],
        "cli": "",
        "alt": "2026-11-30 廢｜topic 正本＝goods/week/<slug>/topic/CURRENT.md",
    },
    "K04": {
        "title": "（廢｜O25 已下架）文稿過",
        "inputs": ["—"],
        "outputs": [
            "覆寫講稿／任何製片工人＝自動 audio/archive（禁閘門）",
        ],
        "prompts_affecting": [],
        "cli": "",
        "alt": "勿再點 K04；直接改 narration 或跑 K03／製片，舊版自動 archive",
    },
    "K05": {
        "title": "影片備公開資源",
        "inputs": [
            "goods/week/<slug>/audio/narration_*.txt（講稿已有）",
            "ops/assets/portraits/<lib>/portrait.jpg",
            "goods/week/<slug>/assets/portrait_library_slug.txt 或 --library-slug",
        ],
        "outputs": [
            "goods/week/<slug>/assets/portrait_library_slug.txt",
            "goods/week/<slug>/assets/portrait.jpg（從庫複製；$0）",
        ],
        "deps": ["python3 flash_prepare_public.py｜肖像庫 INDEX"],
        "prompts_affecting": [
            "ops/template/WEEK/prompts/備公開資源prompt.md",
            "ops/assets/portraits/<lib>/INDEX.md｜授權／來源",
            ".cursor/rules/shorts-cover.mdc｜圓框 icon 取材",
        ],
        "cli": (
            "python3 ops/template/WEEK/flash_prepare_public.py "
            "--run goods/week/<slug>"
        ),
        "alt": "手拷 portrait.jpg + portrait_library_slug.txt",
    },
    "W01": {
        "title": "影片寫作（選題＋寫稿｜W01）",
        "inputs": [
            "（新題）無 slug→殼自動配號",
            "（已定題）WEEK_RUN_SLUG=<slug>",
            "FULL_PIPELINE=1｜可 FLASH_WRITE_ONLY",
        ],
        "outputs": [
            "K01 輸出 ＋ K03 narration_v2_hormone.txt",
            "（可）assets/portrait／OpenArt intake",
            "runs/.auto_full_last_run.txt",
        ],
        "deps": _DEPS_WRITE_AI + [
            "OpenArt MCP（FULL 且缺頭時）",
            "ops/assets/portraits/OPENART_TOOLCHAIN.md",
        ],
        "prompts_affecting": list(
            dict.fromkeys(
                _DOCS_K01_WRITE
                + _DOCS_K03_EXTRA
                + [
                    "ops/template/WEEK/prompts/備公開資源prompt.md",
                    "ops/template/WEEK/prompts/AI頭像製作prompt.md",
                ]
            )
        ),
        "chat_compose": _CHAT_COMPOSE_NOTE,
        "runtime_reads": list(dict.fromkeys(_RUNTIME_K01 + _RUNTIME_K03)),
        "sdk_shell": _SDK_K01 + "｜FULL 模式附加 OpenArt MCP",
        "cli": (
            'OUT_ROOT="$(pwd -L)" WEEK_RUN_SLUG=<slug> FORCE_AUTO_TOPIC=1 '
            "FULL_PIPELINE=1 FLASH_WRITE_ONLY=1 "
            "/bin/bash ops/template/WEEK/cron/flash_auto_full_once.sh"
        ),
        "alt": "或分開 K01 CLI + K03 CLI",
    },
    "K06": {
        "title": "備自製頭像",
        "inputs": [
            "goods/week/<slug>/audio/narration_*.txt",
            "assets/portrait_library_slug.txt 或待製臉",
            "OpenArt historyId／resourceId",
        ],
        "outputs": [
            "goods/week/<slug>/assets/portrait.jpg",
            "ops/assets/portraits/<lib>/",
        ],
        "deps": ["OpenArt credits", "python3 portrait_intake.py", "flash_prepare_custom.py"],
        "prompts_affecting": [
            "ops/template/WEEK/prompts/AI頭像製作prompt.md",
            "ops/assets/portraits/OPENART_TOOLCHAIN.md",
            ".cursor/rules/shorts-cover.mdc｜肖像庫重用硬",
        ],
        "cli": (
            "python3 ops/template/WEEK/flash_prepare_custom.py "
            "--run goods/week/<slug>"
        ),
        "alt": "python3 ops/template/WEEK/portrait_intake.py --slug <lib> …",
        "manual_ai_bundle": (
            "python3 ops/template/WEEK/flash_manual_ai_bundle.py "
            "--slug <slug> --step K06 --write"
        ),
    },
    "M00": {
        "title": "影片製片（連做）",
        "inputs": [
            "goods/week/<slug>/audio/narration_v2_hormone.txt｜講稿正本（ hormone 段；禁 .PLACEHOLDER）",
            "goods/week/<slug>/assets/portrait.jpg｜≥500B；無 portrait.jpg.PLACEHOLDER",
            "goods/week/<slug>/assets/portrait_library_slug.txt｜肖像庫 slug（K05 掛庫）",
            "goods/week/<slug>/audio/ep_auto_1p2x.mp3｜（可缺）真 mp3≥500B 則跳過 TTS",
            "ops/assets/portraits/<lib>/portrait.jpg｜portrait_gate 庫頭",
            "ops/assets/portraits/<lib>/INDEX.md｜授權／來源表",
        ],
        "outputs": [
            "goods/week/<slug>/audio/ep_auto_1p2x.mp3",
            "goods/week/<slug>/deliver/yt_upload.mp4",
            "goods/week/<slug>/deliver/lyrics.ass",
            "goods/week/<slug>/deliver/yt_title_desc.txt（package 刷新）",
        ],
        "deps": [
            "run_episode.sh",
            "python3 portrait_gate.py",
            "python3 tts_chunks.py｜Edge TTS",
            "python3 package_episode.py",
            "python3 make_yt_video.py",
            "ffmpeg",
        ],
        "prompts_affecting": [
            "ops/template/WEEK/prompts/錄音prompt.md",
            "ops/template/WEEK/prompts/short畫面佈局prompt.md",
            "ops/template/WEEK/prompts/歌詞prompt.md",
            ".cursor/rules/shorts-cover.mdc",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" /bin/bash ops/template/WEEK/run_episode.sh '
            "goods/week/<slug>"
        ),
        "alt": "分格點 M01／M10",
    },
    "M01": {
        "title": "影片錄音",
        "inputs": [
            "goods/week/<slug>/audio/narration_v2_hormone.txt",
            "assets/portrait.jpg（portrait_gate）",
        ],
        "outputs": ["goods/week/<slug>/audio/ep_auto_1p2x.mp3"],
        "deps": _DEPS_M01,
        "prompts_affecting": [
            "ops/template/WEEK/prompts/錄音prompt.md",
            "ops/template/WEEK/prompts/讀音分割prompt.md",
            "goods/week/<slug>/audio/narration_*.txt｜念法正本",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" /bin/bash ops/template/WEEK/run_episode.sh '
            "goods/week/<slug> --audio-only"
        ),
        "alt": "",
    },
    "M10": {
        "title": "影片錄像",
        "inputs": [
            "goods/week/<slug>/audio/*1p2x*.mp3",
            "assets/portrait.jpg",
            "audio/narration_*.txt",
            "deliver/yt_title_desc.txt｜README 貼簽",
        ],
        "outputs": [
            "goods/week/<slug>/deliver/yt_upload.mp4",
            "deliver/lyrics_vertical.ass",
            "deliver/yt_title_desc.txt（package_episode 刷新）",
        ],
        "deps": ["make_yt_video.py", "ffmpeg"],
        "prompts_affecting": [
            "ops/template/WEEK/prompts/short畫面佈局prompt.md",
            "ops/template/WEEK/prompts/歌詞prompt.md",
            "ops/template/WEEK/title_layout.py｜封面三行規則",
            ".cursor/rules/shorts-cover.mdc",
            ".cursor/rules/no-yizhou-brand.mdc｜標題禁「一週」",
        ],
        "runtime_reads": ["goods/week/<slug>/README.md｜圓框貼簽"],
        "cli": (
            'OUT_ROOT="$(pwd -L)" /bin/bash ops/template/WEEK/run_episode.sh '
            "goods/week/<slug> --video-only"
        ),
        "alt": "",
    },
    "K07": {
        "title": "（廢）成片過",
        "inputs": ["—"],
        "outputs": ["—"],
        "cli": "",
        "alt": "2026-11-30 廢",
    },
    "M02": {
        "title": "影片發佈",
        "inputs": [
            "deliver/yt_upload.mp4",
            "deliver/yt_title_desc.txt（【標題】）",
            "ops/secrets/channels/<channel>/ OAuth",
            "WEEK_PUBLISH_SCHEDULE daily_cap=2",
        ],
        "outputs": [
            "upload/yt_upload_result.txt（正本｜相容 deliver/）",
            "（鏡像）WEEK_CATALOG Studio",
        ],
        "deps": ["preflight_upload.py", "flash_youtube_upload.py", "YouTube quota"],
        "prompts_affecting": [
            "ops/template/WEEK/prompts/發佈prompt.md",
            "ops/system/docs/AUTOMATION_PIPELINE.md｜上載前五項",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" /bin/bash ops/template/WEEK/run_episode.sh '
            "goods/week/<slug> --upload-only --channel <channel>"
        ),
        "alt": "沒值得看別發｜0～2 支／日",
    },
    "M03": {
        "title": "影片上封面",
        "inputs": [
            "YouTube video_id（須先 M02）",
            "deliver/thumb.jpg",
            "ops/secrets/channels/<channel>/ OAuth",
        ],
        "outputs": ["Studio thumbnails.set"],
        "prompts_affecting": [
            "ops/template/WEEK/prompts/short封面佈局prompt.md",
            ".cursor/rules/shorts-cover.mdc｜皇帝的新衣標題",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_youtube_upload.py '
            "--run goods/week/<slug> --thumb-only"
        ),
        "alt": "",
    },
    "M08": {
        "title": "（廢）封面庫登記",
        "inputs": ["—"],
        "outputs": ["—"],
        "cli": "",
        "alt": "2026-11-30 廢",
    },
    "M09": {
        "title": "標題封面批量對齊",
        "inputs": ["日期區間", "WEEK_CATALOG uploaded", "配額"],
        "outputs": ["Studio 標題＋說明＋縮圖"],
        "cli": (
            'OUT_ROOT="$(pwd -L)" /bin/bash ops/template/WEEK/studio_refresh_day.sh '
            "<YYYY-MM-DD>..<YYYY-MM-DD>"
        ),
        "alt": "--dry-run",
    },
    "H00": {
        "title": "影片純手工（無庫）",
        "inputs": ["product_template 或手複製樹"],
        "outputs": ["M01→M10→M02 部件齊"],
        "prompts_affecting": ["各步見 K01–M02 彈層 prompts_affecting"],
        "cli": (
            'OUT_ROOT="$(pwd -L)" /bin/bash ops/template/WEEK/run_episode.sh '
            "goods/week/<slug> --upload-only --channel <channel>"
        ),
        "alt": "工序細項見各格製作按鈕",
    },
    "G02": {
        "title": "工作區版控（GitHub｜≠文稿）",
        "inputs": [
            ".gitignore（secrets／成片／_PRIVATE-ARCHIVE-OUTSIDE）",
            "G02_REMOTE.txt → itracehk/worldlens_week",
            "SSH Host github.worldlens-week",
        ],
        "outputs": [
            "git push 程式／規則（失敗只 skip）",
            "禁 ops/secrets、archive、goods 媒體、G01 鏡像",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_g02_workspace.py --status\n'
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_g02_workspace.py --push'
        ),
        "alt": "Maker 頂欄 G02 推／查｜頁底 G02a／G02b｜≠ G01 文稿庫",
    },
    "G01": {
        "title": "文稿旁路（可公開｜不擋工序）",
        "inputs": [
            "已上載且 privacy=public 的 goods/week/<slug>",
            "audio/narration_*.txt",
            "deliver/yt_title_desc.txt",
            "遠端：G01_REMOTE.txt（git@github.worldlens-docs:…）",
        ],
        "outputs": [
            "遠端 week/<video_id>/ 只收 narration／script_clean／yt_title_desc／public.txt",
            "禁目錄、README、收據全文、studio 網址、secrets、mp3、mp4",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_g01_docs.py --push-all\n'
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_g01_docs.py '
            "--pull-all --force"
        ),
        "alt": (
            "Maker 頂欄＝G01 上載／下傳；頁底口令 G01a／G01b。"
            "GitHub 可手改文稿後用下傳 --force 拉回。"
            "失敗／沒遠端＝skip｜不上 preflight｜不同步成片。"
        ),
    },
}


def _sub_slug(text: str, slug: str) -> str:
    return (text or "").replace("<slug>", slug).replace("<channel>", "dahang_kuaixun")


def format_io_block(step_key: str, slug: str) -> str:
    """純文字 I/O 說明（O25 彈層 body）。"""
    spec = STEP_IO.get(step_key) or {}
    if not spec:
        return ""
    return "\n".join(_io_sections(spec, slug))


def step_io_json() -> dict[str, Any]:
    return dict(STEP_IO)


def step_prompt_bundle(step_key: str) -> list[str]:
    """僅影響產出檔列表（給工人／測試）。"""
    spec = STEP_IO.get(step_key) or {}
    return list(spec.get("prompts_affecting") or [])