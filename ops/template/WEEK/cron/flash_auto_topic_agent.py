#!/usr/bin/env python3
"""快訊｜無頭自動選題／全流程（flash_auto_* 共用核心｜機殼＝mbp_/mini_*_cron）。

機：MBP 測通後可於 Mini 跑（OUT_ROOT＝項目當前所在 link path／pwd -L）；禁 Mini 開 Cursor Desktop 做選題／寫稿。
讀金鑰：CURSOR_API_KEY 或 ops/secrets/{A|B}/cursor_api_key（ENV 選槽；chmod 600）。
FULL_PIPELINE=1 → 選題＋寫稿＋scaffold；殼腳本必跑 intake_enqueue 入庫／掛 queue（待 Mini 製片；不上載）。
FORCE_AUTO_TOPIC=1 → 忽略今日已鎖。
FORCE_PERSON=<中文名 英文｜或 slug> → 本槽鎖該人（須近≈72h 新刀；無刀則失敗停，禁換皮亂鎖別人）。
WEEK_RUN_SLUG=<產品ID> → 全程必帶（殼未設則 `flash_run_slug_allocate` 先配 slot）。
  slot→新題選題＋寫稿；已定題→只寫／全流程不重鎖題。多機＝先配號同名 export 接力。
FLASH_STAGE=storyboard → P05 只寫整檔 memo＋compose（靜默／cron｜write_ai cursor_sdk）。
選題硬規正本＝同包 `PROMPT.md`＋`prompts/` 分檔（成長窗／禁冷門跟它所掛；本檔＝工人殼，禁另寫選題規）。
prompt 瘦身（2026-11-22）：禁內嵌整份 PROMPT／工具鏈；改短任務＋必讀路徑（Agent 按需 Read）。
選模 env（2026-11-30）：`WORLDLENS_FACTORY_MODEL_ID`｜`WORLDLENS_FACTORY_FAST`｜`WORLDLENS_FACTORY_API_KEY` → `ops/system/factory_ai_model.py`。
勿把金鑰寫進聊天／commit。
"""
from __future__ import annotations

import os
import sys
from datetime import datetime
from pathlib import Path

_PKG = Path(__file__).resolve().parent
# cron 禁直接 exec Dropbox 腳本 → 可拷到 ~/bin；此時必須 OUT_ROOT
OUT = Path(os.environ["OUT_ROOT"]).resolve() if (os.environ.get("OUT_ROOT") or "").strip() else Path(__file__).resolve().parents[4]
sys.path.insert(0, str(_PKG))
sys.path.insert(0, str(OUT / "ops" / "system"))
from flash_agent_progress import (  # noqa: E402
    close_agent_with_usage,
    log,
    run_agent_with_progress,
)
from secrets_env import resolve_secret_file  # noqa: E402

SECRETS_KEY = resolve_secret_file("cursor_api_key", OUT / "ops")
# TOPIC_CANDIDATES.md 已廢（2026-11-28）；正本＝WEEK_CATALOG.lifecycle
PROMPT_FLASH = (Path(__file__).resolve().parents[1] / "PROMPT.md")  # 同包門牌（分檔 prompts/）
HANDOFF = OUT / "runs" / "HANDOFF.md"
from flash_paths import AUTO_LAST_RUN, auto_last_run_path  # noqa: E402

MARKER = AUTO_LAST_RUN
OPENART_MCP_URL = "https://mcp.openart.ai/mcp"
TOOLCHAIN = OUT / "ops" / "assets" / "portraits" / "OPENART_TOOLCHAIN.md"


def _report_agent_fail(detail: str) -> None:
    try:
        from catalog_report_emit import emit as report_emit  # noqa: WPS433
        from host_registry import host_identity  # noqa: WPS433

        ident = host_identity()
        h = str(ident.get("nickname") or ident.get("hostname") or "MBP")
        report_emit(
            host=h,
            action="agent_fail",
            note=detail[:480],
            refresh=False,
        )
    except Exception as e:  # noqa: BLE001
        log(f"WARN report_emit: {type(e).__name__}: {e}")


def load_api_key() -> str:
    from factory_ai_model import factory_api_key_from_env  # noqa: WPS433

    env = factory_api_key_from_env()
    if env:
        return env
    env = (os.environ.get("CURSOR_API_KEY") or "").strip()
    if env:
        return env
    if SECRETS_KEY.is_file():
        return SECRETS_KEY.read_text(encoding="utf-8").strip().splitlines()[0].strip()
    return ""


def already_locked_today() -> bool:
    today = datetime.now().strftime("%Y-%m-%d")
    try:
        from flash_manifest import load_catalog  # noqa: WPS433

        cat = load_catalog()
        items = cat.get("items") if isinstance(cat.get("items"), dict) else {}
        for slug, it in items.items():
            if not slug.startswith(today) or not isinstance(it, dict):
                continue
            pl = ((it.get("lifecycle") or {}).get("topic_payload") or {})
            if isinstance(pl, dict) and pl.get("k02_at"):
                return True
    except Exception:  # noqa: BLE001
        return False
    return False


def build_prompt(*, full: bool, force_person: str = "") -> str:
    """瘦身：選題／寫稿硬規＝只讀同包門牌分檔；本函式只下任務殼＋必讀路徑（禁另寫選題規）。"""
    person_block = ""
    if force_person:
        person_block = f"""
0. **指定人（硬｜FORCE_PERSON｜僅本槽工序）：** 必須鎖此人＝`{force_person}`（庫 slug＝英文小寫連字；缺頭→本輪 OpenArt）。
   - 比刀／階段閘仍只認 `主角門檻prompt（白名單分檔）`＋`選題prompt.md`；無合格階段 → 失敗停（勿換臉）。
"""
    # 必讀：產品正本一份；GROWTH／BANNED＝PROMPT 已掛附檔（跟讀即可，禁在本殼重抄條文）
    must_read = """必讀（用工具讀檔，禁猜｜選題硬規只認第一份）：
- `prompts/白名單prompt.md`＋`prompts/選題prompt.md`（K01）＋`prompts/快訊產品通路prompt.md`（共通）
- `ops/system/docs/GROWTH_STRATEGY.md`（僅當 PROMPT 指向時跟讀｜頭牌門檻摘要）
- `ops/system/docs/BANNED_WORDS.md`（僅寫稿時）
- `runs/HANDOFF.md`（只讀「產線現況／下一動」與近題；禁整庫廣掃）
- 比刀：**禁整檔讀** `WEEK_CATALOG.json`；近題＝`goods/week/*/topic/CURRENT.md` 或管家報表；庫僅鏡像
- **廢 top10 硬閘**；主角**不限**舊白名單；題材主軸＝帝王豪門宮鬥＋階段收束（`選題prompt.md`）；聽眾＝八卦中產（P00）；口播**＞180s**
- **審美疲勞**＝`TOPIC_PERSON_DEPRIORITIZE.json`（**黃仁勳**禁 auto；**AI算力非每日必跟**）；例外＝`FORCE_PERSON`／LOCK
- **禁教育改口味**：服務八卦中產偏好；禁冷門硬塞
- **廢必肖像**：`library_slug`／頭像庫＝選配；④＝公開事實可核（非必掛頭）
"""
    if not full:
        run_hint = ""
    rs = (os.environ.get("WEEK_RUN_SLUG") or "").strip()
    if rs:
        run_hint = f"\n0. **產品ID（硬）：** `WEEK_RUN_SLUG={rs}`；`flash_topic_register --slug {rs}`。"
    return f"""你是 Worldlens OUT 無頭 Agent。任務＝**自動選題**（剛好 1 題；禁寫講稿／產片／上載）。
{run_hint}

{must_read}
工序（硬規條文＝PROMPT，此處不重抄）：
{person_block}1. **同人當日≤2（硬｜正名「日 2 槽」）：** 鎖人前對 FLASH 今日同人 public／入隊數；已≥2 → **換人**或 SKIP（≠頻道一天只能 2 支）。
2. 依 PROMPT 鎖剛好 1 題；**禁**弱題③⑤（投機節拍／吸血鬼式純套利主鉤）；無合格可鎖臉 → SKIP／失敗停（回覆原因；禁硬鎖）。
3. `flash_topic_register --slug …`（寫 `goods/…/topic/CURRENT.md`；庫跟 goods）；門檻自檢 `gate_check`；更新 HANDOFF「下一動＝寫講稿」。
4. 做完即停；回覆≤5 行（大標＋刀一句＋vs public＋路徑）。
"""
    return f"""你是 Worldlens OUT 無頭 Agent。任務＝**全流程到可入隊**（選題→講稿→scaffold＋肖像齊；**不上載**；**不跑** `run_episode.sh`）。

{must_read}
缺頭另讀：`ops/assets/portraits/OPENART_TOOLCHAIN.md`（僅 PROMPT 准許之臉缺頭時）。

工序（硬規條文＝PROMPT，此處不重抄）：
{person_block}1. **同人當日≤2（硬｜正名「日 2 槽」）：** 鎖人前對 FLASH 今日同人 public／入隊數；已≥2 → **換人**或 SKIP（≠頻道一天只能 2 支）。
2. 依 PROMPT 鎖剛好 1 題；**禁**弱題③⑤；無合格 → 失敗停（勿換臉）。
3. **肖像：** 庫有→重用；缺頭→OpenArt 1 張後立刻 `python3 ops/portrait_intake.py --slug … --history-id … --resource-id … --credits …`。禁 `PORTRAIT_MISSING.txt` 當成功。
4. `flash_topic_register` + catalog `lifecycle`（**禁** TOPIC_CANDIDATES）。寫 `audio/narration_v2_hormone.txt`（依 `prompts/寫文稿prompt.md` 匯報週記；口播**＞180s**；禁快訊「基本公式」短稿）。
5. 建 **`goods/week/YYYY-MM-DD_celeb-<en-slug>/`**（禁 `runs/<slug>` 當產出）：**README 唯用工人** `flash_run_readme.py --slug <slug> --from-catalog --merge`（與 MBP Chat K01 同版型；含貼簽／刀／vs）＋講稿＋`assets/portrait_library_slug.txt`＋`portrait.*`。禁豎片／`.queue_done`／`.queue_skip`。
6. 寫 `runs/.auto_full_last_run.txt` 單行＝**`goods/week/<slug>`**（勿寫 runs/）。更新 HANDOFF：下一動＝Mini 產片（已入隊）。
7. **禁上載**。回覆≤8 行：大標／slug／刀／vs public／庫 slug／OpenArt historyId／marker。
"""


def _slug_kind(run_slug: str) -> str:
    """assigned＝slot 待選題；existing＝已定題／有 K01+。"""
    try:
        from flash_manifest import get_item  # noqa: WPS433

        item = get_item(run_slug)
    except Exception:  # noqa: BLE001
        return "existing"
    lc = item.get("lifecycle") if isinstance(item.get("lifecycle"), dict) else {}
    pl = lc.get("topic_payload") if isinstance(lc.get("topic_payload"), dict) else {}
    if pl.get("k02_at") or (pl.get("k01_at") and pl.get("studio_title")):
        return "existing"
    if pl.get("slot_reserved_at") or "-slot-" in run_slug:
        return "assigned"
    return "existing"


def build_topic_assigned_prompt(*, run_slug: str, run_rel: str) -> str:
    must_read = """必讀：
- `prompts/選題prompt.md`＋`prompts/白名單prompt.md`
- `runs/HANDOFF.md`（近題）
- **禁**自造 slug；**禁**寫講稿
"""
    return f"""你是 Worldlens OUT 無頭 Agent。任務＝**K01 選題**（產品ID已配＝`{run_slug}`）。

{must_read}
目錄（硬）＝`{run_rel}/`。
1. 依 PROMPT 選 1 題；`flash_topic_register` **必** `--slug {run_slug}`（勿新 slug）。
2. 寫 topic_payload／gate_check；更新 HANDOFF。
3. 回覆≤5 行：產品ID／大標／刀一句。
"""


def build_full_assigned_prompt(*, run_slug: str, run_rel: str) -> str:
    """新題 W01：產品ID 已配 slot，選題→寫稿→資源。"""
    must_read = """必讀：
- `prompts/選題prompt.md`
- `ops/system/docs/BANNED_WORDS.md`
- `ops/assets/portraits/OPENART_TOOLCHAIN.md`（缺頭時）
- **禁**另造產品ID、**禁**上載
"""
    return f"""你是 Worldlens OUT 無頭 Agent。任務＝**新題全流程**（產品ID固定＝`{run_slug}`）。

{must_read}
目錄（硬）＝`{run_rel}/`（殼已建 slot）。
1. 依 PROMPT 選 1 題；`flash_topic_register` **必** `--slug {run_slug}`。
2. 寫 `audio/narration_v2_hormone.txt`；肖像齊；`runs/.auto_full_last_run.txt`＝`{run_rel}`。
3. **禁**另造 slug。回覆≤8 行：產品ID／大標／庫 slug／OpenArt historyId。
"""


def build_full_existing_prompt(*, run_slug: str, run_rel: str) -> str:
    """W01 已定題：講稿＋scaffold＋肖像（禁新選題）。"""
    must_read = """必讀：
- `prompts/選題prompt.md`（選題已定｜只寫稿＋資源）
- `ops/system/docs/BANNED_WORDS.md`
- `ops/template/WEEK/WEEK_CATALOG.json` → items 本集 lifecycle
- 缺頭：`ops/assets/portraits/OPENART_TOOLCHAIN.md`
- **禁**另鎖新題、**禁**上載、**禁** `run_episode.sh`
"""
    return f"""你是 Worldlens OUT 無頭 Agent。任務＝**已定題全流程**（產品ID＝`{run_slug}`）。

{must_read}
目錄（硬）＝`{run_rel}/`。
1. 只服務此產品ID；讀庫 lifecycle.topic_payload（刀／大標）；**勿** `flash_topic_register` 新 slug。
2. 肖像：庫有→重用；缺頭→OpenArt 後 `portrait_intake`（詳 PROMPT）。
3. 寫 `audio/narration_v2_hormone.txt`（**＞180s**｜純意群行；禁 [DA]／禁 |毫秒；階段章＋「記住這兩件」；禁按日週記；禁 `# 結構：基本公式`／禁快訊短稿）；齊 `assets/portrait_library_slug.txt`／portrait；README 跑 `flash_run_readme.py --from-catalog --merge`（禁手寫第二種版型）。
4. 寫 `runs/.auto_full_last_run.txt` 單行＝`{run_rel}`。
5. **勿**手動入隊（殼腳本視 FLASH_WRITE_ONLY 收尾）。回覆≤8 行：產品ID／大標／庫 slug／OpenArt historyId。
"""


def k01_prompt_shell(*, run_slug: str, run_rel: str) -> str:
    """SDK 首則（無頭 K01 實送）；門牌全文另讀 O25「prompt」彈層。"""
    kind = _slug_kind(run_slug)
    if kind == "assigned":
        return build_topic_assigned_prompt(run_slug=run_slug, run_rel=run_rel)
    old = os.environ.get("WEEK_RUN_SLUG")
    try:
        if run_slug:
            os.environ["WEEK_RUN_SLUG"] = run_slug
        return build_prompt(full=False)
    finally:
        if old is None:
            os.environ.pop("WEEK_RUN_SLUG", None)
        else:
            os.environ["WEEK_RUN_SLUG"] = old


def k01_prompt_promt_body() -> str:
    try:
        from flash_prompt_io import compose_plain_for_agents  # noqa: WPS433

        return compose_plain_for_agents()
    except Exception as e:  # noqa: BLE001
        return f"（無法組裝門牌：{type(e).__name__}: {e}）"


def build_narration_prompt(*, run_slug: str, run_rel: str) -> str:
    """K03 單集寫稿（已鎖題）；環境 WEEK_RUN_SLUG＝產品ID。"""
    must_read = """必讀：
- `prompts/寫文稿prompt.md`＋`prompts/禁詞prompt.md`
- `ops/system/docs/BANNED_WORDS.md`
- `ops/template/WEEK/WEEK_CATALOG.json` → items 本集 lifecycle.topic_payload（刀／大標）
- **禁**新選題、**禁** `intake_enqueue`、**禁** `run_episode`、**禁**上載
"""
    return f"""你是 Worldlens OUT 無頭 Agent。任務＝**K03 寫稿 only**（產品ID＝`{run_slug}`）。

{must_read}
目錄（硬）＝`{run_rel}/`（講稿→`audio/narration_v2_hormone.txt`；**匯報 P02**｜口播**＞180s**｜階段章＋收束兩件；禁按日週記；稿首註解例：`# 匯報｜主角｜階段名｜…｜橫板長片`；**禁**快訊短稿／`# 結構：基本公式`）。
1. 讀庫與 run 內 README／lifecycle，勿換題。
2. 寫入或覆寫 `audio/narration_v2_hormone.txt`。
3. 收尾必跑（文稿寫完；≠文稿過）：
   `python3 ops/template/WEEK/ai_stage_emit.py --stage narration --slug {run_slug} --note "文稿寫完"`
4. **勿**寫 `runs/.auto_full_last_run.txt`、**勿**入製片隊。
5. 回覆≤6 行：產品ID／檔路徑／字數估。
"""


def build_storyboard_prompt(*, run_slug: str, run_rel: str) -> str:
    """P05 整檔分鏡（memo＋compose）；FLASH_STAGE=storyboard｜靜默 cron。"""
    must_read = """必讀（用工具讀檔，禁猜）：
- `ops/template/WEEK/prompts/P05_分鏡外AI告示.md`
- `ops/template/WEEK/prompts/分鏡外AI再製prompt.md`
- `ops/template/WEEK/prompts/分鏡memo寫作規範.md`
- `ops/template/WEEK/prompts/分鏡prompt.md`
- `ops/template/WEEK/prompts/分鏡合成機械軸.md`
- `ops/template/WEEK/prompts/short畫面佈局prompt.md`
- 本集：`topic/CURRENT.md`＋`audio/narration_v2_hormone.txt`（缺講稿＝停）
- **禁**新選題、**禁**寫講稿、**禁** `flash_shot_pieces --export`、**禁** OpenArt／plates／ffmpeg／上載
"""
    return f"""你是 Worldlens OUT 無頭 Agent。任務＝**P05 分鏡 A2 整檔 only**（產品ID＝`{run_slug}`）。

{must_read}
目錄（硬）＝`{run_rel}/`。
【輸出硬｜只准兩檔｜禁每鏡件包】
1. 寫／覆寫 `{run_rel}/deliver/storyboard_memo_v14.md`（內含多個 `## 分鏡 N`｜6～8 鏡｜橫板匯報長片）。
2. 寫／覆寫 `{run_rel}/deliver/storyboard_compose.v1.json`（`shots[]` 對齊 memo｜canvas 1920×1080｜resources／layers **只准 SHOT-*-PLATE**）。
3. **禁**寫 `shot_pieces/shot_NN/*`；拆鏡另工人。
4. compose **禁 RES／URI 疊圖**；肖像／圖表寫進 OpenArt Prompt 畫進 plate。
5. 新稿 PLATE：`x=0 y=0 w=1920 h=1080`；每鏡 layers 恰一筆 plate。
6. **勿** emit、**勿** marker、**勿**入隊。
7. 回覆≤6 行：產品ID／兩檔路徑／鏡數。
"""


def main() -> int:
    os.chdir(OUT)
    # 發現閘：缺 PROMPT_FLASH＝軟下線（cron 安靜停；禁空轉燒 token）
    sys.path.insert(0, str(OUT / "ops" / "system"))
    sys.path.insert(0, str(OUT / "ops" / "products" / "FLASH"))
    try:
        from product_prompt_gate import require_online  # noqa: WPS433

        if not require_online("匯報", soft=True, log=log):
            return 0
    except SystemExit:
        raise
    except Exception as err:  # noqa: BLE001
        log(f"WARN product_prompt_gate: {type(err).__name__}: {err}")
    run_slug = (os.environ.get("WEEK_RUN_SLUG") or "").strip()
    flash_stage = (os.environ.get("FLASH_STAGE") or "").strip().lower()
    storyboard_only = flash_stage in ("storyboard", "p05", "memo")
    force = (os.environ.get("FORCE_AUTO_TOPIC") or "").strip() in ("1", "true", "TRUE", "yes")
    full = (os.environ.get("FULL_PIPELINE") or "").strip() in ("1", "true", "TRUE", "yes")
    force_person = (os.environ.get("FORCE_PERSON") or "").strip()
    slug_kind = _slug_kind(run_slug) if run_slug else ""
    full_assigned = bool(run_slug) and full and slug_kind == "assigned" and not storyboard_only
    full_existing = bool(run_slug) and full and slug_kind == "existing" and not storyboard_only
    topic_assigned = (
        bool(run_slug) and not full and slug_kind == "assigned" and not storyboard_only
    )
    narration_only = (
        bool(run_slug) and not full and slug_kind == "existing" and not storyboard_only
    )
    if storyboard_only and not run_slug:
        log("FAIL: FLASH_STAGE=storyboard 需要 WEEK_RUN_SLUG")
        return 2
    if run_slug:
        force_person = ""
    if run_slug and not force:
        force = True  # 已定題槽；不擋「今日已鎖」
    if already_locked_today() and not force and not run_slug:
        log("SKIP: 今日已有自動鎖題")
        return 0
    if force and already_locked_today() and not storyboard_only:
        log("FORCE: 忽略今日已鎖，重跑" + ("全流程" if full else "選題"))
    if force_person:
        log(f"FORCE_PERSON: {force_person}")

    key = load_api_key()
    if not key:
        log("MISS_KEY: 缺 CURSOR_API_KEY（放 ops/secrets/cursor_api_key 或 export）")
        _report_agent_fail("MISS_KEY cursor_api_key")
        return 2

    try:
        from cursor_sdk import (
            Agent,
            AgentOptions,
            CursorAgentError,
            LocalAgentOptions,
            ModelParameterValue,
            ModelSelection,
        )
    except ImportError:
        log("MISS_SDK: 請 pip install --user cursor-sdk")
        _report_agent_fail("MISS_SDK cursor-sdk")
        return 2

    if run_slug:
        run_rel = f"goods/week/{run_slug}"
        run_path = OUT / run_rel
        if not run_path.is_dir():
            run_path.mkdir(parents=True, exist_ok=True)
        if storyboard_only:
            narr = run_path / "audio" / "narration_v2_hormone.txt"
            if not narr.is_file() or narr.stat().st_size < 40:
                log(f"MISS_NARRATION: {narr.relative_to(OUT)}（先寫稿）")
                return 3
            prompt = build_storyboard_prompt(run_slug=run_slug, run_rel=run_rel)
        elif full_assigned:
            prompt = build_full_assigned_prompt(run_slug=run_slug, run_rel=run_rel)
        elif full_existing:
            prompt = build_full_existing_prompt(run_slug=run_slug, run_rel=run_rel)
        elif topic_assigned:
            prompt = build_topic_assigned_prompt(run_slug=run_slug, run_rel=run_rel)
        else:
            prompt = build_narration_prompt(run_slug=run_slug, run_rel=run_rel)
    else:
        prompt = build_prompt(full=full, force_person=force_person)
    from factory_ai_model import (  # noqa: WPS433
        build_model_selection,
        effective_factory_model,
        model_log_line,
    )

    model_cfg = effective_factory_model(OUT)
    composer_model = build_model_selection(
        model_cfg, ModelSelection=ModelSelection, ModelParameterValue=ModelParameterValue
    )
    model_bit = model_log_line(model_cfg)
    log(
        f"START local agent cwd={OUT} full={full} kind={slug_kind or '-'} "
        f"full_assigned={full_assigned} full_existing={full_existing} "
        f"topic_assigned={topic_assigned} narration_only={narration_only} "
        f"storyboard_only={storyboard_only} "
        f"run_slug={run_slug or '-'} "
        f"person={force_person or '-'} openart_mcp={1 if full else 0} "
        f"{model_bit}"
    )
    mcp = None
    if full:
        # 缺頭免審自動生大頭：掛 OpenArt MCP（OAuth 跟 Cursor 本機登入）
        mcp = {
            "OpenArt": {
                "url": OPENART_MCP_URL,
                "type": "http",
            }
        }
    agent = None
    result = None
    try:
        opts_kw: dict = dict(
            api_key=key,
            model=composer_model,
            local=LocalAgentOptions(cwd=str(OUT)),
        )
        if mcp is not None:
            opts_kw["mcp_servers"] = mcp
        agent = Agent.create(AgentOptions(**opts_kw))
        result = run_agent_with_progress(agent, prompt)
    except CursorAgentError as err:
        log(f"STARTUP_FAIL: {err}")
        _report_agent_fail(f"STARTUP_FAIL: {err}")
        return 1
    except Exception as err:  # noqa: BLE001
        log(f"ERROR: {type(err).__name__}: {err}")
        _report_agent_fail(f"ERROR: {err}")
        return 1
    finally:
        close_agent_with_usage(agent)

    if result is None:
        return 1

    status = getattr(result, "status", "?")
    summary = (getattr(result, "result", None) or "")[:500]
    err_code = getattr(result, "error_code", None)
    err_msg = (getattr(result, "error_message", None) or getattr(result, "error", None) or "")
    if isinstance(err_msg, str):
        err_msg = err_msg.strip()
    else:
        err_msg = repr(err_msg)
    log(f"DONE status={status} summary={summary!r}")
    if err_code or err_msg:
        log(f"DONE_ERROR code={err_code!r} message={err_msg[:800]!r}")
        _report_agent_fail(f"DONE_ERROR code={err_code!r} {err_msg[:400]}")
    marker = auto_last_run_path()
    if full and not run_slug and not marker.is_file():
        log("WARN: FULL 模式但缺 AUTO_LAST_RUN marker")
        _report_agent_fail("FULL 缺 AUTO_LAST_RUN marker")
    if (full_assigned or full_existing) and run_slug and not marker.is_file():
        try:
            MARKER.write_text(f"goods/week/{run_slug}\n", encoding="utf-8")
            log(f"MARKER_FALLBACK: goods/week/{run_slug}")
        except OSError as err:
            log(f"WARN: full_existing 缺 marker 且 fallback 失敗: {err}")
    ok = status in ("finished", "completed", "success", None)
    if not ok:
        _report_agent_fail(f"status={status!r} summary={summary[:200]!r}")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
