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
    "write_ai.config.json｜寫作 provider＝cursor_sdk｜vertex；製圖 stages.plates＝openart｜vertex｜null→vertex",
    "正本＝改 JSON；Maker 頂欄寫作AI／API＝同檔；不必跑 py 才切",
    "cursor_sdk：cursor-sdk + ops/secrets/.../cursor_api_key 或 CURSOR_API_KEY",
    "vertex：ops/secrets/vertex/.env＋sa.json（google-genai）",
    "openart（僅 plates）：OpenArt credits＋shot_NN/openart.md（先 split）",
    "WORLDLENS_FACTORY_MODEL_ID｜WORLDLENS_FACTORY_API_KEY（見 factory_ai_model.py）",
    "product_prompt_gate（缺 PROMPT 軟下線）",
    "python3 ops/template/WEEK/flash_topic_register.py",
    "python3 ops/template/WEEK/ai_stage_emit.py --stage topic|narration",
]

_DEPS_M01 = [
    "Edge TTS（run_episode / tts_chunks.py）",
    "ops/template/WEEK/prompts/讀音分割prompt.md｜切段／停頓",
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
    block("【何時用】", spec.get("when") or [])
    block("【如何用｜CLI】", spec.get("how") or [])
    block("【用語｜別跟已廢鎖題搞混】", spec.get("glossary") or [])
    sdk = (spec.get("sdk_shell") or "").strip()
    if sdk:
        lines.extend(["【無頭 SDK 任務殼】", "· " + _sub_slug(sdk, slug), ""])
    cli = _sub_slug(str(spec.get("cli") or ""), slug)
    if cli:
        code = str(spec.get("cmd") or "").strip() or _cli_cmd_name(cli)
        head = "【CLI｜複製】" + (f"｜代號 {code}" if code else "")
        lines.extend([head, cli, ""])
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
        "cmd": "K01",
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
        "when": [
            "已有產品目錄（K00／slot）要自動選 1 題時",
            "Maker ①格【選題】／靜默 cron｜依 write_ai.config provider／stages.topic",
        ],
        "how": [
            "入口＝flash_write_ai_run --stage topic（分派 Cursor SDK 或 Vertex）",
            "切供應商＝改 ops/template/WEEK/write_ai.config.json（provider 或 stages.topic）",
            "cursor_sdk→flash_auto_topic；vertex→flash_vertex_topic",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_write_ai_run.py '
            "--stage topic --slug <slug> --emit"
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
        "cmd": "K03",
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
        "when": [
            "題已定、要寫／重寫講稿時（＞180s 匯報長片）",
            "Maker ②格【寫稿】／靜默 cron｜依 write_ai.config provider／stages.narration",
        ],
        "how": [
            "入口＝flash_write_ai_run --stage narration",
            "切供應商＝改 write_ai.config.json（provider 或 stages.narration）",
            "cursor_sdk→flash_auto_narration_once；vertex→flash_vertex_narration",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_write_ai_run.py '
            "--stage narration --slug <slug> --emit"
        ),
        "alt": (
            "無 token：flash_manual_ai_bundle.py --slug <slug> --step K03 --write"
        ),
        "manual_ai_bundle": (
            "python3 ops/template/WEEK/flash_manual_ai_bundle.py "
            "--slug <slug> --step K03 --write"
        ),
    },
    "P04": {
        "cmd": "P04",
        "title": "故事全景腦圖（P04｜本機必備）",
        "inputs": [
            "goods/week/<slug>/topic/CURRENT.md",
            "goods/week/<slug>/audio/narration_v2_hormone.txt（硬｜講稿定稿後）",
        ],
        "outputs": [
            "goods/week/<slug>/deliver/story_panorama.v1.json（必）",
            "goods/week/<slug>/deliver/story_panorama_preview.svg",
            "goods/week/<slug>/deliver/story_panorama_fancy_prompt.md（外 AI 選配）",
            "（選配）goods/week/<slug>/deliver/story_panorama_fancy.png",
        ],
        "deps": _DEPS_WRITE_AI
        + [
            "正路：flash_write_ai_run.py --stage panorama（cursor_sdk｜vertex）",
            "選配：flash_story_panorama.py --bootstrap（$0 規則草稿）",
        ],
        "prompts_affecting": [
            "ops/template/WEEK/prompts/故事全景腦圖prompt.md",
            "ops/template/WEEK/prompts/故事全景華麗版外AIprompt.md",
        ],
        "when": [
            "講稿已有、寫 P05 分鏡之前（新集：先全景後分鏡）",
            "Maker workshop【P04 生本機腦圖】",
        ],
        "how": [
            "bootstrap＝json＋svg＋fancy prompt 一次",
            "改關係：手改 json 後 --render-svg",
            "華麗圖：外 AI 依 prompt → 匯入 fancy.png（可無）",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_write_ai_run.py '
            "--stage panorama --slug <slug>"
        ),
        "alt": (
            "無 token：flash_story_panorama.py --run goods/week/<slug> --bootstrap"
        ),
    },
    "P05": {
        "cmd": "P05",
        "title": "匯報分鏡正文（P05｜整檔 memo＋compose）",
        "inputs": [
            "goods/week/<slug>/topic/CURRENT.md",
            "goods/week/<slug>/audio/narration_v2_hormone.txt（硬｜缺講稿停）",
        ],
        "outputs": [
            "goods/week/<slug>/deliver/storyboard_memo_v14.md（整檔｜含多 ## 分鏡 N）",
            "goods/week/<slug>/deliver/storyboard_compose.v1.json（整檔 shots[]）",
            "（本步不拆鏡｜拆鏡＝L36）",
        ],
        "deps": _DEPS_WRITE_AI
        + [
            "vertex→flash_vertex_storyboard｜cursor_sdk→flash_auto_storyboard_once（FLASH_STAGE=storyboard）",
            "（選配）week_storyboard_cmd --bundle｜flash_manual_ai_bundle --step P05",
        ],
        "prompts_affecting": [
            "ops/template/WEEK/prompts/P05_分鏡外AI告示.md",
            "ops/template/WEEK/prompts/分鏡外AI再製prompt.md",
            "ops/template/WEEK/prompts/分鏡memo寫作規範.md",
            "ops/template/WEEK/prompts/分鏡prompt.md",
            "ops/template/WEEK/prompts/分鏡合成機械軸.md",
            "ops/template/WEEK/prompts/short畫面佈局prompt.md",
        ],
        "when": [
            "講稿已有、要寫整檔分鏡 memo＋compose 時（製 plate 之前）",
            "Maker ③格【分鏡】／P05｜依 write_ai.config provider／stages.storyboard",
        ],
        "how": [
            "入口＝flash_write_ai_run --stage storyboard --no-export（預設不拆鏡）",
            "切供應商＝改 write_ai.config.json；要連做拆鏡才加 --export（另工 L36）",
            "vertex→flash_vertex_storyboard；cursor_sdk→flash_auto_storyboard_once",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_write_ai_run.py '
            "--stage storyboard --slug <slug> --no-export"
        ),
        "alt": (
            "L36 拆鏡：python3 ops/template/WEEK/flash_shot_pieces.py --slug <slug> --export｜"
            "L37 組整檔：--assemble｜外 AI：manual_ai P05 bundle"
        ),
        "manual_ai_bundle": (
            "python3 ops/template/WEEK/flash_manual_ai_bundle.py "
            "--slug <slug> --step P05 --write"
        ),
    },
    "L35": {
        "cmd": "L35",
        "title": "外AI分鏡包（只產 bundle｜不寫 goods）",
        "inputs": [
            "本集 topic／講稿（bundle 內嵌現況）",
            "ops/template/WEEK/prompts／P05 相關分檔",
        ],
        "outputs": [
            "ops/template/WEEK/export/manual_ai/<slug>/P05_bundle.md（給 Gemini 等｜非部件）",
        ],
        "deps": ["flash_manual_ai_bundle.py --step P05 --write（$0）"],
        "when": ["要用外 AI 寫分鏡、先打包 prompt＋現況時"],
        "how": [
            "只產 bundle；外 AI 寫回後再匯入／手貼",
            "≠ P05 本機寫整檔（那是 flash_write_ai_run --stage storyboard）",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_manual_ai_bundle.py '
            "--slug <slug> --step P05 --write"
        ),
        "alt": "手貼：P05_分鏡外AI告示＋分鏡外AI再製prompt＋講稿",
    },
    "L36": {
        "cmd": "L36",
        "title": "拆鏡（整檔→shot_pieces）",
        "inputs": [
            "deliver/storyboard_memo_v14.md",
            "deliver/storyboard_compose.v1.json",
        ],
        "outputs": [
            "deliver/shot_pieces/shot_NN/{memo,compose,…}",
        ],
        "deps": ["flash_shot_pieces.py --export（$0｜不燒寫作 AI）"],
        "when": [
            "P05 整檔已寫好、要進逐鏡製圖／口播／錄像前",
        ],
        "how": [
            "只拆檔；禁代跑 L38／OpenArt／split openart 句",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_shot_pieces.py '
            "--slug <slug> --export"
        ),
        "alt": "組回整檔＝同工人 --assemble（L37）",
    },
    "L37": {
        "cmd": "L37",
        "title": "組整檔（shot_pieces→memo＋compose）",
        "inputs": ["deliver/shot_pieces/shot_NN/…"],
        "outputs": [
            "deliver/storyboard_memo_v14.md",
            "deliver/storyboard_compose.v1.json",
        ],
        "deps": ["flash_shot_pieces.py --assemble"],
        "when": ["手改過每鏡件包、要組回整檔給預覽／閘門時"],
        "how": ["只組檔；$0"],
        "cli": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_shot_pieces.py '
            "--slug <slug> --assemble"
        ),
        "alt": "",
    },
    "L38": {
        "cmd": "L38",
        "title": "製圖 plate（分派 OpenArt／Vertex）",
        "inputs": [
            "（vertex）P05 整檔＋L36 拆鏡後之 shot_pieces／memo",
            "（openart）各鏡 deliver/shot_pieces/shot_NN/openart.md（先 flash_storyboard_split）",
        ],
        "outputs": [
            "（vertex）shot_NN/plate_layout.v1.json ＋ plate.png",
            "（openart）shot_NN/plate.png（OpenArt 生圖）",
        ],
        "deps": [
            "write_ai.config.json｜stages.plates＝openart｜vertex｜null→vertex（不繼承 cursor_sdk）",
            "入口＝flash_plates_run.py（禁直當唯一正本；可 --provider 覆寫單次）",
            "vertex→flash_vertex_plates；openart→flash_storyboard_openart --doc（禁代 split）",
            "只重渲＝week_plate_layout.py（須已有 layout｜$0）",
        ],
        "when": [
            "分鏡文字齊、要產每鏡 plate.png 時（口播／錄像之前）",
            "Maker workshop【L38 製圖】／全鏡鈕",
        ],
        "how": [
            "改 stages.plates 於 write_ai.config.json（正本；不是必須跑 py）",
            "全鏡：flash_plates_run --slug <slug>",
            "單鏡：同 CLI 加 --shot N",
            "openart 缺 openart.md＝MISS（先 split；本工人不代跑）",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_plates_run.py '
            "--slug <slug>"
        ),
        "alt": (
            "單鏡加 --shot N｜只重渲："
            "python3 ops/template/WEEK/week_plate_layout.py --slug <slug> --render-shots｜"
            "直呼舊路（不經 config）：flash_vertex_plates／flash_storyboard_openart --doc"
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
            "ops/template/WEEK/prompts/GoogleSearch公開資源鏡prompt.md",
            "ops/assets/portraits/<lib>/INDEX.md｜授權／來源",
            ".cursor/rules/shorts-cover.mdc｜圓框 icon 取材",
        ],
        "how": [
            "Maker workshop【②Google圖搜】→ google_search_ai_prompt_shot_NN.md → Google Search AI 模式",
            "week_gsearch_public_prompt.py --run … --shot N [--write]",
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
            "goods/week/<slug>/audio/narration_v2_hormone.txt｜講稿正本（純意群行；禁激素／|ms；禁 .PLACEHOLDER）",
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
        "cmd": "M01",
        "title": "影片錄音（TTS｜Plan B 可手丟 mp3）",
        "inputs": [
            "匯報正路：deliver/shot_pieces/shot_NN/memo.md（或 hormone 切段）",
            "或整集：audio/narration_v2_hormone.txt",
            "Plan B：可直接手丟 shot_NN/audio.mp3｜跳過 TTS",
        ],
        "outputs": [
            "deliver/shot_pieces/shot_NN/audio.mp3（逐鏡①）",
            "（可選）audio/ep_auto_1p2x.mp3＝併軌試聽｜YT 不靠此",
        ],
        "deps": [
            "Edge TTS（run_episode / tts_chunks.py）",
            "ops/template/WEEK/prompts/讀音分割prompt.md｜切段／停頓",
            "ops/template/WEEK/tts_chunks.py",
            ".cursor/rules/shorts-cover.mdc｜歌詞字級／禁拆拉丁（製片規範）",
            "week_shot_audio_worker.py（分鏡口播）",
        ],
        "prompts_affecting": [
            "ops/template/WEEK/prompts/錄音prompt.md",
            "ops/template/WEEK/prompts/讀音分割prompt.md",
            "goods/week/<slug>/audio/narration_*.txt｜念法正本",
        ],
        "when": [
            "手改／手丟講稿或 memo 後要 TTS",
            "Plan B：已有手錄／外製 mp3→直接覆蓋 shot_NN/audio.mp3 即可（可不再按①）",
        ],
        "how": [
            "Maker 逐鏡①口播｜M01，或 --render-shots 全鏡",
            "手丟 mp3＝覆寫前自行 archive／備份",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_shot_audio_worker.py '
            "--run goods/week/<slug> --render-shots"
        ),
        "alt": (
            'OUT_ROOT="$(pwd -L)" /bin/bash ops/template/WEEK/run_episode.sh '
            "goods/week/<slug> --audio-only｜舊整集鏈"
        ),
    },
    "M10": {
        "cmd": "M10",
        "title": "影片錄像（ffmpeg｜Plan B 可手丟／CapCut）",
        "inputs": [
            "逐鏡：shot_NN/audio.mp3＋plate.png＋compose／memo",
            "Plan B：可手丟 plate.png／shot.mp4；或 CapCut 手剪後覆蓋 yt_upload.mp4",
        ],
        "outputs": [
            "deliver/shot_pieces/shot_NN/shot.mp4（③錄像）",
            "deliver/yt_upload.mp4（併片或手剪正本）",
        ],
        "deps": ["week_capcut_worker.py", "ffmpeg"],
        "prompts_affecting": [
            "ops/template/WEEK/prompts/short畫面佈局prompt.md",
            "ops/template/WEEK/prompts/歌詞prompt.md",
            "ops/template/WEEK/prompts/分鏡合成機械軸.md",
            ".cursor/rules/shorts-cover.mdc",
            ".cursor/rules/no-yizhou-brand.mdc｜標題禁「一週」",
        ],
        "when": [
            "各鏡已有口播 mp3＋畫面要出 shot mp4",
            "Plan B：CapCut／他軟手剪成片→覆蓋 deliver/yt_upload.mp4 後再 M02（上次用法）",
        ],
        "how": [
            "CapCut 底軌：③錄像｜M10 --render-shots → 各鏡 movie.mp4（plate＋口播；預設不燒字）",
            "M11＝動態關鍵字上軌（選配）｜--merge-shots 僅要一鍵粗成片時才用",
            "手剪：CapCut 匯出覆蓋 yt_upload.mp4；禁被自動鏈無故覆寫（先 archive）",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py '
            "--run goods/week/<slug> --render-shots"
        ),
        "alt": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py '
            "--run goods/week/<slug> --merge-shots｜或手覆蓋 yt_upload.mp4"
        ),
    },
    "M11": {
        "cmd": "M11",
        "title": "程式關鍵字動畫（暗底霧金｜CapCut 底軌）",
        "inputs": [
            "逐鏡：shot_pieces/shot_NN/audio.mp3＋compose.json（L36）",
            "關鍵字：memo.md 視覺①②③（優先）／keywords[]／plate_layout",
            "色版：plate_layout.config.json（底 #141820｜禁奶油 #F6F3EC）",
        ],
        "outputs": [
            "deliver/phase1_keywords_shots/keywords_shot_NN.mp4（預設含音＋動態字）",
            "deliver/phase1_keywords_shots/keywords_full_shots.mp4（--merge-keywords-shots）",
        ],
        "deps": ["week_compose_keywords_render.py", "ffmpeg"],
        "prompts_affecting": [
            "ops/template/WEEK/prompts/M11程式關鍵字prompt.md",
            "ops/template/WEEK/prompts/分鏡合成機械軸.md",
            "ops/template/WEEK/plate_layout.config.json",
        ],
        "when": [
            "workshop 正鏈底軌｜全景滿幅另疊 Google 圖",
        ],
        "how": [
            "暗底霧金字｜字級偏小留全景｜鏡長內攤開 fade",
            "CapCut：底軌＝M11 有聲 mp4｜滿幅＝story_panorama_google.jpg",
            "併片＝--merge-keywords-shots",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_compose_keywords_render.py '
            "--run goods/week/<slug> --all-shots"
        ),
        "alt": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_compose_keywords_render.py '
            "--run goods/week/<slug> --merge-keywords-shots｜"
            'week_capcut_worker --merge-keywords-shots'
        ),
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
        "cmd": "H00",
        "title": "Plan B｜純手工（K00 後手替檔＋TTS／ffmpeg｜可跳過寫作AI）",
        "inputs": [
            "K00 開產品 → goods/week/<slug>/ 骨架（product_template clone）",
            "手替任一：topic/CURRENT.md｜audio/narration_v2_hormone.txt",
            "手替分鏡：deliver/storyboard_memo_v14.md｜storyboard_compose.v1.json",
            "或逐鏡：deliver/shot_pieces/shot_NN/{memo.md,compose.json,plate.png,audio.mp3,shot.mp4}",
            "可手丟整段：deliver/yt_upload.mp4（CapCut／他軟剪完蓋回）",
        ],
        "outputs": [
            "部件齊即可 M01→M10→M02｜不強制 K01/K03/P05/L38",
            "①口播｜M01＝TTS（week_shot_audio）｜可跳過若已手丟 mp3",
            "③錄像｜M10＝ffmpeg／week_capcut｜可跳過若已手丟 shot.mp4／yt_upload.mp4",
        ],
        "when": [
            "寫作AI／Vertex 貴或不穩→改手貼／外AI／CapCut",
            "只要成片能上：骨架＋手檔＋（選）TTS／ffmpeg 即可",
        ],
        "how": [
            "1) K00 開產品",
            "2) Finder／編輯器覆寫上列路徑（覆寫前自行留副本）",
            "3) 要 TTS：workshop ①口播｜M01；要出片：③錄像｜M10→併成YT",
            "4) 要手剪：CapCut 開 yt_upload.mp4→另存蓋回 deliver/yt_upload.mp4→M02 發佈",
            "5) 禁：未 public 鎖門擋手替；已 public 才禁覆寫工序",
        ],
        "prompts_affecting": [
            "ops/template/WEEK/prompts/00_手動工序索引.md｜Plan B",
            "各步見 K00／M01／M10／M02",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_open_product.py '
            "--slug <slug>"
        ),
        "alt": (
            "手複製 product_template/ → goods/week/<slug>/；"
            "再 M01／M10 或直接蓋 yt_upload.mp4 後 M02"
        ),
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
        "alt": "Maker 頁底 #lc-toolbar-bottom｜G02 推／查｜≠ G01 文稿庫",
    },
    "G01": {
        "title": "文稿倉（goods_text｜與快訊共用｜不擋工序）",
        "inputs": [
            "OUT/goods → symlink worldlens_flash_goods_text/goods",
            "goods/week/<slug> 文字（topic／narration／yt_title_desc 等）",
            "遠端：G01_REMOTE.txt（git@github.worldlens_flash_goods_text:…）",
        ],
        "outputs": [
            "itracehk/worldlens_flash_goods_text 倉 goods/week／goods/flash",
            "禁媒體／secrets（見該倉 .gitignore）",
        ],
        "cli": (
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_g01_goods_text.py --status\n'
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_g01_goods_text.py --push\n'
            'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_g01_goods_text.py --pull'
        ),
        "alt": (
            "Maker 頂欄＝G01 推／拉；頁底口令 G01a／G01b／G01c。"
            "GitHub 可手改文稿後用 --pull 拉回。"
            "失敗／沒遠端＝skip。"
        ),
    },
}


def _cli_cmd_name(cli: str) -> str:
    """代號＝英數口令碼（K01／M10／L38…）。"""
    s = cli or ""
    if any(x in s for x in ("flash_plates_run", "flash_vertex_plates", "flash_storyboard_openart")):
        return "L38"
    if "week_plate_layout" in s:
        return "L38"
    if "week_compose_keywords_render" in s:
        return "M11"
    if "week_capcut_worker" in s and "render-shot-keywords" in s:
        return "M11"
    if "week_capcut_worker" in s:
        return "M10"
    if "week_shot_audio_worker" in s:
        return "M01"
    if "flash_write_ai_run" in s:
        if "--stage topic" in s:
            return "K01"
        if "--stage narration" in s:
            return "K03"
        if "--stage storyboard" in s:
            return "P05"
    if "flash_manual_ai_bundle" in s:
        if "--step P05" in s or "--step=P05" in s:
            return "L35"
        if "--step K03" in s:
            return "K03"
        if "--step K01" in s:
            return "K01"
        if "--step K06" in s:
            return "K06"
        if "--step FULL" in s:
            return "K00"
        return "L35"
    if "flash_shot_pieces" in s and "--export" in s:
        return "L36"
    if "flash_shot_pieces" in s and "--assemble" in s:
        return "L37"
    if "flash_prepare_public" in s or "resources_sync_goods" in s:
        return "K05"
    if "flash_prepare_custom" in s or "portrait_intake" in s:
        return "K06"
    if "flash_open_product" in s:
        return "K00"
    if "--thumb-only" in s:
        return "M03"
    if "flash_youtube_upload" in s or "--upload-only" in s:
        return "M02"
    if "run_episode.sh" in s and "--audio-only" in s:
        return "M01"
    if "run_episode.sh" in s and "--video-only" in s:
        return "M10"
    if "run_episode.sh" in s:
        return "M00"
    if "flash_g01_goods_text" in s:
        return "G01"
    if "flash_g02_workspace" in s:
        return "G02"
    return ""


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