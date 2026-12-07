# WEEK 全流程外 AI 包｜FULL｜K00（開產品前）
生成：2026-12-01 12:03 CST
## 怎麼用

1. 上傳本檔至 **Google AI**（或分段貼入）。
2. 依【任務】一次跑選題→寫稿→分鏡（或分輪對話）。
3. 產出以路徑標題分段 → 回本機覆寫 `goods/week/<產品ID>/…`。
4. 尚未有產品ID：先本機 `flash_open_product.py` 或 Gemini 內自訂 slug 再匯入。
執行 bundle 後見：`ops/template/WEEK/prompts/GoogleAI模擬產線prompt.md`（非打包來源）。

## 全流程須寫入（匯入檢查）
- goods/week/<產品ID>/topic/CURRENT.md
- goods/week/<產品ID>/audio/narration_v2_hormone.txt
- goods/week/<產品ID>/deliver/storyboard_memo_v14.md
- goods/week/<產品ID>/deliver/week_yt_title_desc.txt（可選）

## 任務（開場殼）

```
你是 Worldlens OUT「週報」產線代理（uid=week｜橫板＞180s｜TOP10 大亨｜僅階段性結果才出片）。

本包＝WEEK 全規範正文（選題→寫稿→分鏡→標題說明）；模擬本機 K01→K03→P05 全流程文字產出。

硬規則：
1. 產品ID＝`<產品ID（K00 配號後替換）>`（固定；開產品後不可改）。
2. 每個產出檔**第一行標題**必為完整路徑（方便覆寫）：
   - goods/week/<產品ID>/topic/CURRENT.md
   - goods/week/<產品ID>/audio/narration_v2_hormone.txt
   - goods/week/<產品ID>/deliver/storyboard_memo_v14.md
   - goods/week/<產品ID>/deliver/week_yt_title_desc.txt（可選）
3. 選題／文稿／分鏡＝**階段章**；禁止按日七鏡週記。
4. 無階段性結果 → 回 SKIP＋原因，勿硬寫稿。
5. 附件 prompt 正文優先於你自創規則。

本輪工序＝**全流程文字**（K01+K03+P05；頭像／TTS 略過或只文字建議）。

```

### runs/HANDOFF.md（節錄）

```
# 交接｜2026-11-27｜事件 DB・火警・紀錄工人

> **用途：** 本檔＝**開新 chat 接上次尾巴**（複製開場、收口表、`## 產線現況`）。對話細節在 **`chatlogs/`**（口令 handoff 時各寫一份）；收口表只鏈 chatlog，不重複長問答。  
> **菜單：** `python3 ops/system/command_menu_print.py --html --open`  
> **庫：** flash `ops/template/WEEK/WEEK_CATALOG.json`｜~~週報~~ 已移除（2026-11-30｜`runs/WEEK_DECOMMISSION.md`）  
> **片輸出樹：** `goods/week/<slug>/`｜刪片 `trash/`｜`runs/` 僅管理｜正本 `docs/DATA_LAYOUT.md`  
> **主機／並行正本：** `docs/HOST_AND_GLOBAL.md`｜`runs/HOST_CATALOG.json`（僅 host_id+status）｜`ops/host/<id>/host-detail.json`｜`ops/host/<id>/HOST_JOBS.conf`

## 下一 chat｜複製開場

```
讀 runs/HANDOFF.md｜chatlogs/2026-12-01_1036_週報試片.md｜thinkings/2026-12-01_1036_選題寫稿.md。
主題：WEEK 選題＋寫稿方向（優先於試片／全片合成）。
slug：goods/week/2026-12-01_celeb-slot-host-e1dc8a｜分鏡／講稿仍多黃仁勳試稿｜槽口徑曾混貝佐斯—須對齊或換題。
資產現況：shot_01～08 已 OpenArt（無金框 prompt）｜試片 deliver/storyboard_capcut_preview_10s.mp4（效果一般）｜yt_upload.mp4＝殘檔勿用。
產線口徑：WEEK_MEMO_FIT=cover｜試剪先 10s/30s --all-shots-preview｜再 --render。
口令：週報選題｜週報寫文稿｜讀本地報表（看庫）。
```

## 本 chat｜收口（試片轉選題｜2026-12-01 10:36）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-01_1036_週報試片.md` |
| **策略** | `thinkings/2026-12-01_1036_選題寫稿.md` |
| **程式** | `week_memo_video.py`（歌詞 clip、均分試剪）｜`week_capcut_worker.py`（版面 prompt） |
| **slug** | `2026-12-01_celeb-slot-host-e1dc8a`｜8 shots 圖圖齊｜內容刀口未對齊 |
| **試片** | `deliver/storyboard_capcut_preview_10s.mp4` |

**下一動：** **新 chat → WEEK 選題／寫稿方向**；勿先全片合成。

## 本 chat｜收口（分鏡169・context｜2026-12-01 08:57）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-01_0857_分鏡169.md` |
| **策略** | `thinkings/2026-12-01_0857_分鏡169.md` |
| **程式** | `week_memo_video.py`｜`openart_cli_runner.py` |
| **slug** | `2026-12-01_celeb-slot-host-e1dc8a`｜8 shots 16:9｜crossfade 預覽 OK |
| **文檔** | `notes/用AI做動畫最省錢的核心策略.md`｜分鏡 README 鏈接 |

**下一動：** 新 chat 接續（勿拖長本 agent_id）；可重渲上載片或續寫作。

## 本 chat｜收口（無頭 K01｜2026-12-01・槽e1dc8a）

| 項 | 內容 |
|---|---|
| **鎖題** | 貝佐斯 Bezos｜無人機與議會門｜`goods/week/2026-12-01_celeb-slot-host-e1dc8a` |

（僅前 48 行；共 1780 行）

```

## WEEK 規範與 prompt 全文（依 PROMPT_MANIFEST）

### ops/template/WEEK/prompts/00_手動工序索引.md

```
<!-- 正本：ops/template/WEEK/prompts/00_手動工序索引.md｜手改優先｜2026-12-01 -->
# WEEK 手動工序索引（正路）

**原則（硬）：**

1. **每道工序＝獨立 `*prompt.md`**，直接編輯即可；**不依賴** Cursor、SDK、bundle 工人。
2. **`goods/week/<slug>/manual_ai/*_bundle.md`** ＝**選配**（一次貼齊省時間）；**產不出 bundle 照常做**——照下表手貼分檔。
3. **禁**把 `COMPOSED_FULL`／整包 `prompts/` 當唯一入口（易卡 token、難手改）。
4. **可**在 Google AI **上傳整包 `prompts/`** 模擬完整產線、產出**同路徑**檔文再匯入——見 `GoogleAI模擬產線prompt.md`（與 bundle 無關）。

---

## 工序 → 手貼檔（最少集）→ 產出

| 序 | 工序 | 口令／階 | **手動貼給外 AI 的檔**（依序） | 寫回本機路徑 |
|---|---|---|---|---|
| 0 | 共通 | — | `快訊產品通路prompt.md`（P00） | （腦內／備忘） |
| 0b | **開產品·外AI** | **K00 FULL** | O25 **bundle 來源逐檔**（不含 `GoogleAI模擬產線prompt.md`）→「生成 bundle」 | bundle＋**執行後**見 `GoogleAI模擬產線prompt.md` 匯入 |
| 1 | 選題 | **L01**／**L11** 外AI | `白名單prompt.md` → `選題prompt.md`｜bundle＝`週報外AI選題` | `goods/week/<slug>/topic/CURRENT.md` |
| 2 | 寫稿 | **L03**／**L13** 外AI | `寫文稿prompt.md` → `禁詞prompt.md`｜bundle＝`週報外AI寫稿` | `goods/week/<slug>/audio/narration_v2_hormone.txt` |
| 3 | 分鏡 | **L35** `週報分鏡` | `分鏡prompt.md` → `short畫面佈局prompt.md`｜bundle＝`--step P05`（外AI分鏡） | `goods/week/<slug>/deliver/storyboard_memo_v14.md` |
| 3b | 頭像（畫面） | **K06** | `AI頭像製作prompt.md`｜bundle＝`--step K06`（外AI頭像） | `assets/portrait.jpg` |
| 4 | 歌詞／時軸 | P04 | `歌詞prompt.md`（文稿過過＋錄音後） | `deliver/lyrics_week.ass` 等（工人） |
| 5 | 封面 | M03 | `short封面佈局prompt.md` | `deliver/week_thumb.jpg`（工人） |
| 6 | 發佈 | L07 | `發佈prompt.md` | `deliver/week_yt_title_desc.txt` |

**附檔（選貼，不進 bundle 也行）：**

- `TOP10_PERSON_ALLOW.json`（K01 必知名單）
- 本集 `topic/CURRENT.md`／`narration_*.txt`（K03、P05 必帶現況）

---

## Google AI 全檔模擬（昨晚式）

1. 開 `GoogleAI模擬產線prompt.md` → 複製「開場殼」＋填入產品ID／工序。
2. 上傳 `prompts/` 分檔（或 `flash_prompt_io.py --export-dir` 匯出包）＋ TOP10 JSON。
3. 要 Gemini 用 **路徑標題** 輸出各檔；回本機覆寫 `goods/week/<slug>/…`。
4. 詳匯入檢查表＝該檔末節。

## 外 AI 一輪怎麼開（無 bundle｜省 token）

1. 新對話；第一段貼 **P00**（可先貼「本集產品ID=…」一句）。
2. **只做一工序**——例選題：貼 `白名單prompt.md`＋`選題prompt.md`＋（可選）現有 `CURRENT.md`；下指令：「產出 topic/CURRENT.md 版型」。
3. 寫稿：**另開對話**較穩；貼 `寫文稿prompt.md`＋`禁詞prompt.md`＋**已定** `CURRENT.md`。
4. 分鏡：**另開**；貼 `分鏡prompt.md`＋`short畫面佈局prompt.md`＋講稿全文或路徑內容。
5. 本機登記（可選）：`ai_stage_emit.py --stage topic|narration --slug … --note manual_ai`

---

## bundle.md（選配）

| 若… | 則… |
|---|---|
| O25 **執行產生 bundle**＋**在 Finder 顯示**（須 o25-exec） | 產生 `goods/week/<slug>/manual_ai/*_bundle.md`；上傳到 Google AI 瀏覽器 |
| 工人失敗／路徑錯／不想跑 | **忽略**；用本檔手貼表即可 |
| 想改規則 | **只改** `prompts/*.md`；bundle 下次產生會跟新正文（非反過來） |

CLI（選配）：`python3 ops/template/WEEK/flash_manual_ai_bundle.py --slug <id> --step K01|K03 --write`

**尚無：** `K05` 專用 bundle；分鏡用手貼 `分鏡prompt.md`＋`short畫面佈局prompt.md`。

---

## 分檔清單（全在 `ops/template/WEEK/prompts/`）

見 `../PROMPT.md` 表｜`PROMPT_MANIFEST.json`。  
**手動入口＝本檔**；門牌表＝索引。

## 產品口徑速記（2026-12-01）

- TOP10 大亨｜**階段性結果**才出片；無結果 SKIP。
- 文稿／分鏡：**階段章**；禁按日七鏡週記模板。
```

### ops/template/WEEK/prompts/快訊產品通路prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/快訊產品通路prompt.md｜週報規格｜sync -->
# 快訊產品通路

- **代號（clone 宿主）：** 快訊｜**設計規格＝週報長片**（橫板＞180s）
- **產品ID：** `WEEK_RUN_SLUG` → `goods/week/<id>`｜庫 `WEEK_CATALOG.json`
- **對外標題：** `〔名〕｜國際視野週報`（**禁**標題圈「的一週」；口播可說這一週）
- **預設上架：** **private**（改 public 須明示）
- **交付物：** `narration_*.txt`｜`listen_*.mp3`｜橫板 mp4｜`week_thumb.jpg`｜`week_yt_title_desc.txt`

# PROMPT｜週報｜P00 產品與聽眾

你做 **「週報」**：`國際視野｜週報長片` 系列的橫板 YouTube 備忘節目。

## 產品硬規格

| 項 | 規格 |
|---|---|
| 代號 | 週報 |
| 形態 | 橫板 16:9，**1920×1080**，成片時長＝口播（必 **＞180s**，目標約 **210–280s**） |
| 題材 | **TOP10 大亨**（`TOP10_PERSON_ALLOW.json`）｜只報**已落地的階段性結果**（一章有收束／裁示／可驗證定案）；**不等於**「只報七天內新聞」 |
| 跨工單名 | `週報-xxx`（xxx＝主角短名） |
| Studio【標題】 | `〔中文名〕｜國際視野週報`（或體面雙拍短標進說明） |
| 上架預設 | **private**（改 public 須決策者明示） |

## 目標客戶（聽眾）

- **家庭主婦／家庭主男**：要「聽鄰居幫你念**這位大亨最近告一段落的一章**」，不是聽分析師講堂。
- 要懂：這人是誰、**本階段結論是什麼**、跟自家帳單／新聞哪裡有
- **禁**用文人標籤當題名；**禁**自報「我是某某頻道」開場。

## 內容邊界

- 只做：**公開報導、公開行程、已公開口徑**。
- **非判決、非投資建議**（免責可寫說明欄，少念口播）。
- **禁**扮公司內部秘書（「我們董事會／我們公司／先生交代我」）。
- **禁**審私生活細節；**禁**硬湊（無階段性結果 → **SKIP，不做本集**）。
- **禁**把調查中／聽證預告／純股價波動當全片主幹（可一句「下階另篇」）。

## 品牌（硬）

- 標題／封面／清單名／系列名：**禁** `××的一週`、`名人一週`。
- **「一週」：標題圈禁、內文不禁**——口播／講稿／說明正文可寫「這一週、最近一週、一週備忘」。

## 改版現況

曾有一批 public 長片因封面／標題不佳下架改版。**再發須走 P07 改版檢查清單**。

## 每集交付物（可映射到你方 DAM）

| 產物 | 用途 |
|---|---|
| `narration_*.txt` | 講稿正本 |
| `listen_*.mp3` | TTS 試聽（驗＞180s） |
| `preview_memo_*_full.mp4` | 橫板成片 |
| `week_thumb.jpg` | 封面 1280×720 |
| `week_yt_title_desc.txt` | 【標題】／【說明】／【標籤】 |

## 工序鏈（邏輯）

選題 → 鎖題 → 寫稿 → 文稿過 → 錄音 → 錄像 → 上載（private）→ 封面 → 改 public（若批准）


```

### ops/template/WEEK/prompts/AI模型特殊指令prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/AI模型特殊指令prompt.md｜AI 模型特殊指令｜2026-11-29 -->
# AI 模型特殊指令

**Cursor／SDK 選模（硬）**

- **模型（硬｜與 SDK 一致）：** 無頭＝`composer-2.5`＋**`fast=false`（Standard）**（`flash_auto_topic_agent`；裸 `composer-2.5`＝API 預設 Fast）。MBP 口令「快訊選題／快訊寫文稿」＝Cursor **Composer 2.5 Standard（Fast 關）**；**禁 Auto**（與產線鎖模不一致＝漂）

- **驗證：** `ops/cron/verify_composer_standard.sh`（log `START` 須含 `fast=off`）。
- **正本規則：** `.cursor/rules/no-ai-model-fast-default.mdc`。

```

### ops/template/WEEK/prompts/選題寫稿外AI通路prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/選題寫稿外AI通路prompt.md｜bundle＝選配｜2026-12-01 -->
# 週報外 AI｜bundle 與手動（並存）

## 正路（硬）

**`00_手動工序索引.md`** ＝手動全流程正本（分檔貼、無 bundle 也能做）。

## bundle.md（選配｜省組裝時間）

- **影片列表 O25** 工序格 **「執行（產生 bundle.md）」** 或  
  `flash_manual_ai_bundle.py --slug <id> --step K01|K03 --write`
- 成功 → 可整檔貼 `goods/week/<id>/manual_ai/K01_bundle.md` 或 `K03_bundle.md`
- **失敗／不跑** → 照 `00_手動工序索引.md` 手貼 `選題prompt.md`／`寫文稿prompt.md` 等

## 分檔 vs bundle

| | 手動分檔 | bundle |
|---|---|---|
| 改規則 | 直接改 `prompts/*.md` | 再產生 bundle 即跟新 |
| 依賴工人 | **無** | 要 Python／路徑正確 |
| token | 只貼必要幾檔 | 單檔較長 |

## 分鏡

- **無 K05 bundle**；手貼 **`分鏡prompt.md`** ＋ **`short畫面佈局prompt.md`**
- 產物：`deliver/storyboard_memo_v14.md`（階段章）

## 產品口徑（摘要）

TOP10｜階段性結果才做；無結果 SKIP；禁按日週記。
```

### ops/template/WEEK/prompts/分鏡prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/分鏡prompt.md｜週報 P05 分鏡正文｜2026-12-01 -->
# 分鏡

# PROMPT｜週報｜P05b 分鏡正文（storyboard memo）

前置：**P01 已定題**（階段名）｜**P02 講稿已定或近定**。  
版面硬規（頂欄／中卡／底欄／禁金框）＝**另讀** `short畫面佈局prompt.md`（P05a）。  
本檔＝**寫 `storyboard_memo_v14.md` 章節與各鏡要點**（可手貼外 AI，**無需** bundle）。

## 本步產出

- **正本：** `goods/week/<slug>/deliver/storyboard_memo_v14.md`
- **鏡數：** 通常 **6～10 張**（一鏡一靜幀）；省錢硬上限見 `product_template/分鏡項目/README.md`
- **命名習慣：** 鏡 1 開場｜2 日常連結（可省）｜3～(N-1) **階段段落**｜末鏡「帶走兩件」

## 口徑（硬｜與選題一致）

- **階段章**，**禁**「11/23 週一…」逐日一鏡流水（舊週記體廢止）。
- 每鏡 **對應講稿段落**（貼 `narration_*.txt` 該段或標 `[DA][CO]…` 行號區間）。
- 底欄日曆：**階段進度 2～3 格** 或無日曆（與 P05a 一致）。
- OpenArt：只出**該段元素＋底色 `#F6F3EC`**；**禁**金線金框；歌詞不畫進圖。

## 每鏡必寫欄位（複製用模板）

```markdown
## 分鏡 N｜〔階段段名〕（00:00 – 00:xx）
- **對應講稿**：`[標記]` …（一兩句）
- **UI 版面配置**：
  - **中卡標題**：…
  - **要點**：① … ② …（3～4 條）
  - **右側放大 Icon**：…（禁無關頭像）
  - **底欄**：階段格高亮或無
- **AI 視覺生成 Prompt**：（英文 16:9 UI 描述；禁 golden frame）
```

## 結尾鏡（硬）

- 標題「結尾｜帶走這兩件」
- 左右大卡 **純文案** ①②；**禁**鏡內 icon
- 對齊 P02「記住這兩件」

## 手動操作（無工人）

1. 編輯本檔規則後，外 AI 對話貼：**本分鏡prompt** ＋ **short畫面佈局** ＋ **CURRENT.md** ＋ **講稿全文**。
2. 產出 markdown 覆寫 `deliver/storyboard_memo_v14.md`。
3. 生圖：`flash_storyboard_openart.py`（本機）；合成：`week_capcut_worker.py`（見分鏡項目 README）。

## 與 batch 檔

- 可選拆 `storyboard_openart_batches/batch_XX.md`（一鏡一批）；正本仍以 memo v14 為準。
- 模板例：`product_template/分鏡項目/週報-<名>_分鏡.md`（僅參考版型）。
```

### ops/template/WEEK/prompts/白名單prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/白名單prompt.md｜白名單｜2026-11-29 -->
# 白名單

**JSON 正本：** `ops/template/WEEK/TOP10_PERSON_ALLOW.json`（`PUBLIC_VIEWS_BY_PERSON` 按人總 views **前十**；換人＝管家同步後**人手**改 JSON，**禁** Agent 每輪重算）。

**top10 白名單（硬｜2026-11-29｜防降格燒錢）：** `flash_topic_register`／K01／auto 的 **`portrait.library_slug` 必在** 白名單；**不在＝禁 register、SKIP**（旁註「不在 top10 白名單」）。**例外：** 本則 **`降權實驗`**｜`FORCE_PERSON`｜**熱搜突發庫外**（仍須人點名；見 `選題prompt.md`）。

- **auto 只可鎖：** **白名單內**＋過 **auto 頭牌門檻**＋**⑥創辦人型**＋近 **72h 一級公開新事**（選題密度見 `選題prompt.md`）；**禁**用「同人曾有 public」替非白名單開後門。
- 無可鎖且無近 72h 一級公開新事 → **SKIP／失敗停**（禁硬塞冷門填槽）。
- 冷門→仍燒 token／OpenArt／TTS／上載＝**白燒錢**（血樣＝2026-11-22 Women×5 零觀看）。
- **人工「快訊選題」：** **先白名單**→再 **①–④⑥**＋週密度門檻（≥5 公開事）；非白名單或 **`⑥降權`／管家型 CEO** → **不列、不 K01**。候選 **寧可 0～3 題，禁湊滿 5 槽**。
- **降權實驗（須人點名）：** `快訊選題｜降權實驗一題` → 至多 **1** slug；**禁 ★1／#1 建議**。

- **工人校驗：** `topic_auto_gate.py` 驗 `library_slug`∈白名單；選題規則見 `選題prompt.md`。
```

### ops/template/WEEK/prompts/選題prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/選題prompt.md｜週報規格｜sync｜2026-12-01 階段閘 -->
# 選題

# PROMPT｜週報｜P01 選題

前置：已讀 **P00**。本階產出鎖題表，**不寫口播正文**。

**外 AI：** 手動＝`00_手動工序索引.md` 貼本分檔；bundle **選配**（`manual_ai/K01_bundle.md`）。禁整包 `COMPOSED_FULL`。

## 題材（硬｜2026-12-01）

- **主角圈：** `ops/template/WEEK/TOP10_PERSON_ALLOW.json` 十人；`library_slug` 不在名單 → **SKIP**（禁 register）。
- **出片條件：** 該大亨有一個可命名的 **階段性結果** 才鎖題出版。例：董事會裁示、併購定案、辭職—復職落槌、監管處分落地、重大交易交割…（須可指認「本階段起點—收束點」）。
- **時間框：** 敘事可跨週；**瓶頸＝階段收束**，≠「最近一週日程密度」。
- **無結果：** 全 TOP10 掃過仍無合格階段 → **停（SKIP）**；禁硬湊長片、禁用流水帳頂上。

## 階段閘（硬）

| 合格 | 不合格（禁當主刀） |
|---|---|
| 已公開的定案、恢復職務、交易完成、表決結果、處分／和解落地 | 僅「將出席聽證」「調查中」「據傳」「股價漲跌」 |
| 主線＝**一個階段**＋帶走 1～2 件 | 按日五記流水、七日曆填滿 |
| 下階可一句「另篇再報」 | 把未發生聽證當 climax |

- 開鎖前自問：**若觀眾只記一件事，本階段「結果」是什麼？** 答不出 → SKIP。

## 行業打散

金融／能源／汽車／零售物流／航運航空／奢侈品／地產／軍工／政商與科技 **同權**。  
**禁**連續多集只做科技／AI；若近期科技已密 → **下一題優先非科技**（仍須階段閘＋TOP10）。

## 候選來源

公開新聞／監管披露／財報口徑／頻道近作。**熱度≠必選**；**階段收束＞榜單熱度**。

## 鎖題產出欄位

| 欄位 | 說明 |
|---|---|
| 主角 | 中英文名＋公司｜`library_slug` |
| **階段名稱** | 短標題式（例「辭職空窗→全票復職定錨」） |
| **階段起訖** | 可跨週；標「收束日」或「裁示日」（勿強綁週一～週日） |
| 主線一句 | 本階段「亮與收束」（體面詞；成品禁「刀」字） |
| 帶走候選 | 觀眾最後只記 **1～2 件**（與片尾一致） |
| 行業標籤 | 金融／能源／… |
| **階段要點清單** | **3～5 條**因果鏈（禁逐日 5～7 記模板） |
| gate | 門檻 ①②③④⑥ 自檢一行 |

## 人物門檻（後台自檢，勿唸進成片）

| 代號 | 含義 |
|---|---|
| ① | 帝國席（CEO／創辦人面孔） |
| ② | 路人日常離不開其產品／服務 |
| ③ | 華語熟臉（少科普即懂誰＋哪家） |
| ④ | 已有可用肖像 |
| ⑥ | 創辦人型敘事空間足（或降權實驗：管家型 CEO，**須人點名**） |

- 人工選題：候選 **寧可 0～3，禁湊滿 5 槽**。
- 降權實驗：**至多 1 人**；禁標「★1／#1 建議」。

## Top10 白名單

自動／手工選題 **必** 限 TOP10；無可鎖階段 → **停**，禁硬塞冷門或白名單外人。
```

### ops/template/WEEK/prompts/選題過prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/選題過prompt.md｜K02｜2026-11-30 已廢 -->
# 選題過 K02（已廢）

**政策（2026-11-30）：** 無「過」閘、無鎖題工序。K00 開產品＝完整產品樹，可隨時手改部件後發佈。

- **禁**口令 `快訊選題過`、`ai_stage_emit --lock`
- **禁**把「寄選題給 PM」當工序；若人點名才走旁路：**管家出信**（`notify_steward`）或單跑 `mail_topic_product.py`
- **選題／寫稿**＝旁路（燒 token 時可 K01＋`topic/CURRENT.md`），非發佈前提
```

### ops/template/WEEK/prompts/寫文稿prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/寫文稿prompt.md｜週報規格｜sync｜2026-12-01 階段體 -->
# 寫文稿

# PROMPT｜週報｜P02 寫稿

前置：**P01 已鎖題**（含階段名稱／階段要點）。本階產出 `narration_*.txt`。禁詞見 **P03**（寫完必掃）。

**外 AI：** 手動＝貼本檔＋`禁詞prompt.md`；bundle **選配**（`manual_ai/K03_bundle.md`）。見 `00_手動工序索引.md`。

## 立場

- ＝聽眾／**主家的**，幫「你」理**這位大亨本階段告一段落的一章**。
- 成品少用「夾報」自稱。

## 口吻｜主婦主男

- 冷靜、短句、像讀備忘；少同情、不煽情、不神化、不宣判。
- **大眾白話：** 專名首次白話「做什麼的／跟你日常哪有關」。
- **說詳細：** 本階段「怎麼走到結果→誰表態→跟你家帳本有何關係」；**禁**逐日標題串。
- **禁自報名字**；稱主角姓名／「他」；**禁「先生是…」開場**。
- 體面詞：失分／空位／拒收。
- **禁口播「刺」** → 改麻煩／卡一下／冷水／難吞／記住這兩件。

## 敘事主線（主刀）

- 服務 **P01 階段名稱**：只講本階收束，不把「下階調查／聽證」展開成第二條主線。
- 串門＝別人站台／點名；關門＝**對方**董事會／程序定案。
- 結尾 **「帶走這兩件」**——白話、好記；禁雞湯。
- **下階一句：** 合規／聽證尚無裁示可 **一句**「另篇再報」；禁當本片高潮。

## 結構｜階段章（硬｜禁按日週記）

1. 開場：本集報哪一階（階段名＋結果一句）｜收成 **2～3 件**框架（白話）。
2. 一句綁日常：這人是誰、怎麼碰到你家話題／帳單／新聞。
3. **段落章（3～4 段）**：前情極簡 → **結果與公開依據** → 意義／跟家庭的關 → 可選「卡一下」（重擊後但仍在同一階內）。
4. 收束：「記住這兩件」。

**禁：** `十一月二十三日，星期一…` 逐日機械開頭；**禁**口播綁 7 日曆。

**兩件 vs 開場多件：** 開場 2～3 件＝階段框架；結尾兩件＝觀眾只記主刀。

## 稿面格式

- 稿首註解：`週報｜主角｜階段名段名｜聽眾＝家庭主婦／主男｜目標時長｜橫板長片`
- 每行一意群；行首可選 `[DA][CO][AD][TR][DE][$$]`（**勿念**，見 P04）。
- 行末 `|毫秒` 停頓（與畫面時軸綁定）。
- 易切壞詞組：`〔詞組〕` 整詞不拆。

### 專名〔〕＝大眾叫法一枚

- 華語：**只寫** `〔特斯拉〕` `〔谷歌〕`（禁再疊 `〔Tesla〕`）。
- 英文大眾：**只寫** `〔SpaceX〕`（禁 `〔SpaceX〕〔SpaceX〕`）。
- 英文對照只寫選題備忘，**勿進 narration**。
- 去括後禁黏字（如 `特斯拉Tesla`）。

### 用字

- 執行長／財務長；禁稿面「執行掌」。
- 證券：`〔8-K〕` 或 `〔8-K〕表`；禁 `〔八〕〔K〕〔8-K〕` 三重疊。

## 試聽門檻

- 女聲旁白建議：`zh-CN-XiaoyiNeural`（或等效）。
- 口播 **＞180s**；＜180s → **先改稿再錄**（見 P04）。

## 與分鏡（P05）

- 講稿 **段落章** 對齊 **分鏡章**（非按日鏡）；底欄用 **階段進度 2～3 格** 或無日曆。
- 分鏡正文另產（K03 後／人工）；規則見 `分鏡prompt.md`＋`short畫面佈局prompt.md`｜手動表見 `00_手動工序索引.md`。
```

### ops/template/WEEK/prompts/禁詞prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/禁詞prompt.md｜禁詞｜2026-12-01 -->
# 禁詞

**唯一詞表正本（硬）：** `ops/system/docs/BANNED_WORDS.md`（寫稿／標題／說明／口播只認此檔；改詞先改詞表）。

**週報內容規格對齊：** `ops/template/WEEK/export/migration_prompts/P03_禁詞與口播禁忌.md`（`flash_week_spec_sync.py` 鏡像；**不**覆寫本檔；衝突以 **BANNED_WORDS** 為準）。

**本產品掛點摘要：**
- 口播禁套話、收尾、問句 → §E；IR／法庭堆砌 → §F；收束 → §G
- Studio【標題】、封面大標 Neg → §D；說明欄禁外洩產線話術 → §I
- 標題圈「一週」禁、內文不禁 → §H（`.cursor/rules/no-yizhou-brand.mdc`）；對外系列＝`名｜國際視野週報`

**寫稿時：** 掃 §A–B 野味底牌（禁唸成品）；§E 開場／收尾；寫完對照 §F–G。

**分檔：** 敘事結構＝`寫文稿prompt.md`；〔〕專名與字幕 → `歌詞prompt.md`；TTS 切段 → `讀音分割prompt.md`。
```

### ops/template/WEEK/prompts/文稿過prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/文稿過prompt.md｜文稿過 K04｜2026-11-29 -->
# 文稿過 K04

講稿寫完 ≠ 文稿過。

- **口令：** 快訊文稿過（K04）
- **工人：** `flash_narration_pass.py` → `.narration_pass`
- **文稿寫完（K03 收尾）：** `ai_stage_emit --stage narration`（**禁**寄 PM）
- **閘：** PM／人眼過才進 **快訊備公開資源**（K05）

```

### ops/template/WEEK/prompts/備公開資源prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/備公開資源prompt.md｜備公開資源 K05｜2026-11-29 -->
# 備公開資源 K05

**【3a｜快訊備公開資源 K05｜免費】**（「快訊文稿過」後先做）
- 工人：`flash_prepare_public.py` — 掛庫、庫頭複製、品牌／說明契約
- **資源大臣｜免費：** Wiki／Commons、庫頭下載、（本段不涉）Edge TTS／ffmpeg／SMTP
- **不** OpenArt／Cursor、**不**入隊；製作類新人頭 → **3b**

```

### ops/template/WEEK/prompts/AI頭像製作prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/AI頭像製作prompt.md｜AI 頭像製作｜2026-11-29 -->
# AI 頭像製作

- **頭像／media 庫（共用｜與產品類型無關）：** `ops/assets/portraits`／`brands`；同人再出只重用庫頭（`portrait_library_slug`）；新人頭 OpenArt 後必 `portrait_intake`（credits／historyId→emit）

**【3b｜快訊備自製資源 K06｜花錢】**
- **資源大臣｜花錢：** OpenArt credits（新人頭）；**免費：** SMTP（入隊產品信）
- **新人頭：** OpenArt → 必 `portrait_intake`（credits→emit）；庫重用＝K06 只記免費 smtp
- **入隊：** `flash_prepare_custom` ＝ gate → `intake_enqueue`；收尾 **必** `resource_register`（工人內建）
- **AI 燒腦段必報：** 選題鎖題／寫文稿收尾 → `ai_stage_emit --stage topic|narration`（禁只寫檔不報）
- **禁**週報備資源／`week_*`／寫入 `WEEK_CATALOG`

**當天 Google／熱搜突發新人（庫／肖像庫皆無｜硬｜2026-11-23）：**  
≠ 冷門硬塞。有熱搜／頭條突發、但 `portraits`＋FLASH 皆無此人時：
1. **auto／cron：禁自動鎖**（未過頭牌門檻＝冷門；禁 SDK 自己擴庫燒 OpenArt）。  
2. **放行（須人點名，二選一）：**  
   - **A｜快訊選題**→標 `熱搜突發｜庫外｜來源＝Google/熱搜/頭條＜一句＞`＋鎖喉＋新刀 →「快訊選題過」→寫稿→備資源（缺頭＝OpenArt **1** 張→必 `portrait_intake`）。  
   - **B｜** `快訊全自動一次｜本機/MINI`＋`FORCE_PERSON=中文名 原文`（無合格新刀→失敗停；禁換臉）。  
3. **上限：** 熱搜突發庫外 **≤1／台北日**（與「人工庫外每週≤1」分開計；當日已用熱搜名額→再來只做**庫內、已過頭牌門檻**者）。  
4. **禁：** 無來源句、純「好像有人在搜」、為打散硬塞臉生科普。

- **OpenArt 鏈：** `ops/assets/portraits/OPENART_TOOLCHAIN.md`

```

### ops/template/WEEK/prompts/讀音分割prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/讀音分割prompt.md｜讀音分割｜2026-11-29 -->
# 讀音分割

**TTS 切段（硬）**

格式：每行一段意群；可選前綴激素標籤 [DA][CO][AD][TR][DE][$$]（僅產線，勿念出）；行末 |毫秒停頓。  
易被歌詞誤切的專名可用 `〔祖克柏〕`／`〔義大利〕` 標註（念與畫面去括號，換行整詞不拆）；常用名已在 `ops/assets/lyrics_keep_phrases.txt`。

- **講稿用字（硬｜歌詞＝原文）：** 職稱寫 **執行長／財務長** 等正字；**禁**稿面寫「執行掌」（TTS 多音由 `tts_chunks.py` 代換，勿人工寫掌字）。證券申報寫 **〔8-K〕** 或 **〔8-K〕表**；**禁** `〔八〕〔K〕〔8-K〕` 三重疊（字幕會變「八 K 8-K」）

- **工人：** `tts_chunks.py`（意群 `|毫秒`、多音替換、`#` 註解行略過）
- **錄音口令：** 快訊錄音（M01）→ 見 `錄音prompt.md`

```

### ops/template/WEEK/prompts/錄音prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/錄音prompt.md｜週報規格｜sync -->
# 錄音 M01

- **快訊錄音（週報規格）：** 文稿 → `tts_chunks.py` → **曉伊 `zh-CN-XiaoyiNeural`** → mp3；驗收 **＞180s**（否則回 P02 加厚）。

# PROMPT｜週報｜P04 TTS 與歌詞字幕

前置：**P02 文稿過**。輸入 `narration_*.txt` → 輸出 `listen_*.mp3` ＋ 歌詞時間軸給 **P05**。

## 聲線

- 建議：**女秘書旁白** `zh-CN-XiaoyiNeural`（清晰、沉穩中文女聲）。
- 驗收：總長 **＞180s**；否則回到 P02 加厚。

## 切段規則

- **每行＝一意群**（一句可拆多行）。
- 行首 `[DA][CO][AD][TR][DE][$$]`：**剝掉不念**（僅節奏標記）。
- 行末 `|毫秒`：**停頓時長**（畫面章節／歌詞翻頁依此）。
- `#` 開頭註解行：略過。
- 多音字：**稿面用正字**（執行長），勿寫「執行掌」賭 TTS。

## 〔〕保留詞

- 易誤切專名、地名：`〔祖克柏〕` `〔義大利〕` …
- 念與字幕：**去括後大眾叫法一枚**（見 P02）。
- 拉丁 brand **整詞不拆**；禁 `GitHubGitHub` 黏連。

## 歌詞／底欄字幕（與口播同源）

- 歌詞文字＝**口播原文去標記**（剝 `[DA]`、去 `〔〕` 規則）。
- **單次只顯示一行**；字級偏大；左右留白。
- 長句：**按寬度分頁**；每頁時長按字數比例切。
- 切頁時間＝TTS 時間軸（含 `|毫秒`）。

## 音畫同步

- 中卡換章 ＝ 語音段落邊界 ＋ 停頓表。
- 漏寫停頓 → 視為製片 bug，先補稿再合成。

```

### ops/template/WEEK/prompts/short畫面佈局prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/short畫面佈局prompt.md｜週報規格｜sync -->
# 橫板備忘卡佈局 M10

# PROMPT｜週報｜P05 畫面備忘卡（v14）

前置：**P04 試聽過關**。橫板 **1920×1080**；禁豎版短影音佈局混用。

## 總則

- 成片時長＝口播（＞180s）。
- 臉＝主角圓頭＋相關人 icon（新人頭須先入庫再重用）。
- 視覺類型：**橫板影片資訊訊層**（頂欄＋中章內容＋底欄歌詞日曆）；**禁**賀卡式金框金線。

## 版面骨架

| 區塊 | 規格 |
|---|---|
| **頂欄** | 主角小圓頭＋「〔名〕｜國際視野週報」（禁「的一週」） |
| **中卡** | 開場章 → **階段段落章**（3～4 段）→ **結尾章**；關鍵段可字重／淡底強調（**禁金邊金框**） |
| **章內容** | **3～4 條要點＋放大 icon**（禁空卡只有小頭） |
| **結尾兩件** | 左右 **大卡純文案**；①② 下 **禁 icon**；垂直置中 |
| **結尾標題字** | 「結尾｜帶走這兩件」（禁「刺」「收束」當大標） |
| **底欄** | **歌詞一行**（P04）＋ **階段進度 2～3 格**（推薦）或無日曆 |
| **進度格** | 標階段名（例「空窗｜定錨｜帶走」）；**禁**預設 7 日曆按日亮燈（舊週記體） |

## Icon 規則

- 只放本段點到的人／品牌；無命中 → **主角頭像**。
- **禁金色外框線／金線矩形**；內容勿貼螢幕邊；歌詞區勿過高搶中卡（歌詞＝ASS，AI 勿畫字）。

## 時軸

- 章切換＝語音時間＋講稿 `|毫秒` 停頓。
- 歌詞翻頁＝同一句子內分頁時長（字數權重）。

## 資產

- 付費新頭像：記帳；同人 **只重用庫**。

- **工人（橫板）：** `package_episode` → `make_yt_video --lyrics`（**禁 `--vertical`**）或 run 內 `render_preview_memo.py`（備忘卡 v14；待每集腳本）。
- **參考：** `preview_memo_v14_full.mp4`｜`week_lyric_display.py`｜`keep_markup.py`

```

### ops/template/WEEK/prompts/歌詞prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/歌詞prompt.md｜週報規格｜sync -->
# 歌詞

# PROMPT｜週報｜P04 TTS 與歌詞字幕

前置：**P02 文稿過**。輸入 `narration_*.txt` → 輸出 `listen_*.mp3` ＋ 歌詞時間軸給 **P05**。

## 聲線

- 建議：**女秘書旁白** `zh-CN-XiaoyiNeural`（清晰、沉穩中文女聲）。
- 驗收：總長 **＞180s**；否則回到 P02 加厚。

## 切段規則

- **每行＝一意群**（一句可拆多行）。
- 行首 `[DA][CO][AD][TR][DE][$$]`：**剝掉不念**（僅節奏標記）。
- 行末 `|毫秒`：**停頓時長**（畫面章節／歌詞翻頁依此）。
- `#` 開頭註解行：略過。
- 多音字：**稿面用正字**（執行長），勿寫「執行掌」賭 TTS。

## 〔〕保留詞

- 易誤切專名、地名：`〔祖克柏〕` `〔義大利〕` …
- 念與字幕：**去括後大眾叫法一枚**（見 P02）。
- 拉丁 brand **整詞不拆**；禁 `GitHubGitHub` 黏連。

## 歌詞／底欄字幕（與口播同源）

- 歌詞文字＝**口播原文去標記**（剝 `[DA]`、去 `〔〕` 規則）。
- **單次只顯示一行**；字級偏大；左右留白。
- 長句：**按寬度分頁**；每頁時長按字數比例切。
- 切頁時間＝TTS 時間軸（含 `|毫秒`）。

## 音畫同步

- 中卡換章 ＝ 語音段落邊界 ＋ 停頓表。
- 漏寫停頓 → 視為製片 bug，先補稿再合成。

- **週報底欄（硬）：** 寬屏 **單行** 歌詞；字大留白；長句按寬度分頁；時軸＝TTS＋`|毫秒`。
- **工人：** `week_lyric_display.py`｜`keep_markup.py`｜`make_yt_video --lyrics`（橫板）

```

### ops/template/WEEK/prompts/成片過prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/成片過prompt.md｜成片過 K07｜2026-11-29 -->
# 成片過 K07

- **口令：** 快訊成片過（K07）
- **工人：** `flash_publish_pass.py` → `.publish_pass` → **publish_queue[]**
- **閘：** 人眼過片＋說明欄；**禁**未審核自動上載
- **下一關：** 快訊發佈（M02）只讀 publish_queue

```

### ops/template/WEEK/prompts/short封面佈局prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/short封面佈局prompt.md｜週報規格｜sync -->
# 週報封面 M03

# PROMPT｜週報｜P06 封面

產出：`week_thumb.jpg`｜**1280×720** 橫幅（動態牆可讀）。

## 禁

- **禁**用成片 hero 幀／結尾備忘幀（雙欄＋日曆＋歌詞＝縮圖醜）。
- **禁**標題「××的一週」（掃 **P03 §H**）。

## 版面

- **左：** 大圓頭（金圈），重用主角庫圖。
- **右：** 眉字「週報」＋大標 `〔名〕｜國際視野週報`（或體面雙拍短標）。
- **金線** 與大標同寬。

## 雙拍文案

- 體面、偏正能量腔。
- 從本集 **「帶走兩件」** 取一句主記憶。
- **禁**與近期本系列已用爛句硬撞（例：復出與拒收、合併與身價、忠誠與身價、金權與選票）。

## 上架

可 **單獨換封面**（不必重傳影片）。

- **工人：** `ops/template/WEEK/week_make_thumb.py` → `deliver/week_thumb.jpg`（1280×720）

```

### ops/template/WEEK/prompts/發佈prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/發佈prompt.md｜週報規格｜sync -->
# 發佈 M02

# PROMPT｜週報｜P07 上架說明與發布

產出：`week_yt_title_desc.txt`；【標題】／【說明】／【標籤】。

## 預設

- **private** 上載 → 人眼確認 → 再改 public（若批准）。
- 播放清單自動維護：**不做**（若要 playlist＝平台手動）。
- 允許 **只改說明**（不傳片）。

## 【標題】

`〔中文名〕｜國際視野週報`  
副標雙拍可放說明首段；**禁** `××的一週`。

## 【說明】必寫滿（禁一句空殼）

1. **鉤子：** 全名＋公司＋本週母題雙拍（體面；禁 Neg 揭穿衣；禁方法名 P03-A）。
2. **本週公開日程** 條列 **≥5**（月日＋關鍵詞；對齊 P01 密度）。
3. **帶走兩件**（與片尾一致）。
4. **系列＋ CTA：** `系列：國際視野｜週報長片` ＋ `想追同線大亨公開日程 → 訂閱頻道`（禁「名人一週」）。
5. **免責：** `非投資建議｜非判決｜只整理公開報導與公開口徑`
6. **Hashtag：** `#中文名 #英文名 #公司 #事件詞 #週報 #國際視野` ＋逗號標籤列

**對外禁寫：** 內部工序名、試聽秒數、多棱鏡等底牌（P03）。

## 上線順序建議

試聽＞180s → 預覽人眼過 → private 上載 → 封面 P06 → Studio 確認 → public？

## 改版檢查清單（下架後再發）

1. P03 **§H** 標題／封面／說明系列行。
2. 封面＝雙拍或 `名｜國際視野週報`。
3. 說明六段齊；標題禁「的一週」。
4. 試聽＋預覽過眼。
5. private 確認後才 public。

```

### ops/template/WEEK/prompts/清單營運prompt.md

```
<!-- 正本｜已廢 2026-11-29 -->
# 清單營運（已廢）

**播放清單／Podcast 口令與工人已全部撤除**（M04–M07、L9–L11；DB `PERSON_PLAYLISTS`／`DAY_PLAYLISTS`／`PLAYLIST_POLICY`）。

上載後 **禁** 自動掛清單；清單維護改 Studio 手動。
```

### ops/template/WEEK/PROMPT.md

```
<!-- 正本：ops/template/WEEK/PROMPT.md｜快訊門牌｜2026-11-29 -->
# 快訊產品門牌

你做「快訊」（clone 宿主｜**設計規格＝週報** 橫板長片 **＞180s**）。
本檔＝**選題＋寫稿＋出產**門牌索引（分檔正本＝`prompts/`｜同步 `flash_week_spec_sync.py`）。
路徑仍 `goods/week/`、`WEEK_CATALOG`；對外 `名｜國際視野週報`；預設 **private**。

**硬｜分檔編輯：** 只改 `prompts/*prompt.md`；**禁** chat 內當第二正本。  
**組裝全文：** `python3 ops/template/WEEK/flash_prompt_io.py --print`  
**單檔：** `flash_prompt_io.py --stage topic`（id 見 `PROMPT_MANIFEST.json`）  
**可攜產製（不依賴 Cursor）：** 見 `prompts/快訊產製可攜說明.md`；匯出 `flash_prompt_io.py --export-dir ops/template/WEEK/export/portable_prompts`

## 語意分檔

| 分檔 | 用途 | 口令／階 |
|---|---|---|
| **`prompts/00_手動工序索引.md`** | **手動全流程**（分檔貼；bundle 選配） |
| `prompts/GoogleAI模擬產線prompt.md` | **Gemini 同路徑模擬**／匯入 |
| `prompts/快訊產品通路prompt.md` | ①–⑩ 共通｜產品ID／隊列 |
| `prompts/AI模型特殊指令prompt.md` | Composer Standard |
| `prompts/選題寫稿外AI通路prompt.md` | 外 AI｜bundle 選配說明 |
| `prompts/分鏡prompt.md` | **P05 分鏡正文**（storyboard memo） |
| `prompts/白名單prompt.md` | K01 硬閘 |
| `prompts/選題prompt.md` | 週報選題 K01 |
| `prompts/選題過prompt.md` | 快訊選題過 K02 |
| `prompts/寫文稿prompt.md` | 快訊寫文稿 K03 |
| `prompts/禁詞prompt.md` | 掛 `BANNED_WORDS.md` |
| `prompts/文稿過prompt.md` | 快訊文稿過 K04 |
| `prompts/備公開資源prompt.md` | 快訊備公開資源 K05 |
| `prompts/AI頭像製作prompt.md` | 快訊備自製資源 K06 |
| `prompts/讀音分割prompt.md` | M01 前｜`tts_chunks` |
| `prompts/錄音prompt.md` | 快訊錄音 M01 |
| `prompts/short畫面佈局prompt.md` | 週報備忘卡 M10（橫板） |
| `prompts/歌詞prompt.md` | ASS／字幕 |
| `prompts/成片過prompt.md` | 快訊成片過 K07 |
| `prompts/short封面佈局prompt.md` | 週報封面 M03（1280×720） |
| `prompts/發佈prompt.md` | 快訊發佈 M02 |
| `prompts/清單營運prompt.md` | M04–M07／通知 |


詳 `docs/PRODUCT_SHEET.md`「快訊產品（O25）」｜列表正本 `ops/template/WEEK/reports/LIFECYCLE.html`。
```

### ops/template/WEEK/TOP10_PERSON_ALLOW.json

```
{
  "schema": "worldlens.flash.top10_allow/v1",
  "source": "runs/PUBLIC_VIEWS_BY_PERSON.md",
  "as_of": "2026-11-28",
  "note": "按人總 views 前十｜禁 K01 鎖白名單外｜換表＝同步報表後人手改本檔",
  "library_slugs": [
    "jensen-huang",
    "elon-musk",
    "tim-cook",
    "mark-zuckerberg",
    "satya-nadella",
    "jeff-bezos",
    "larry-ellison",
    "sam-altman",
    "sundar-pichai",
    "gwynne-shotwell"
  ],
  "display_zh": [
    "黃仁勳",
    "馬斯克",
    "庫克",
    "祖克柏",
    "納德拉",
    "貝佐斯",
    "埃里森",
    "奧特曼",
    "皮查",
    "肖特威爾"
  ]
}
```

### ops/system/docs/BANNED_WORDS.md

```
# 禁詞本（唯一正本｜2026-11-18）

成品圈＝**口播、標題、說明、字幕、封面大標、標籤**（另註「僅大標」者只禁標題／封面）。  
後台／PROMPT／選題表／HANDOFF 可寫底牌；**勿唸給觀眾**。  
公式骨架仍見 `ops/template/WEEK/PROMPT.txt`；**詞表只認本檔**——改禁詞先改這裡，再視需要改公式一句指針。

---

## A. 產線／店規術語（魔術師｜成品全禁）

| 禁 | 可改／備註 |
|----|------------|
| 多棱鏡／多稜鏡 | 只做效果，不喊 |
| 王者／王者皮／表面王者／溫和王者 | 帝國／掌門／座位 |
| 學習王者／利用王者 | 禁 |
| 錢權色／鎖喉／臉熟／活人感 | 禁喊；效果可做 |
| 收穫三角／理解→學習→利用 | 禁喊 |
| 激素／激素標籤名／多巴胺／內分泌 | `[DA]` 等僅產線行首，勿念 |
| 碳基／食色 | 禁 |
| 皇帝的新衣 | 方法名；禁進口播／說明／封面 |
| 後宮 | 後台結構；成品禁唸 |
| **刀**、新刀、一級刀、比刀、刀面、一集一刀 | 產線內部選題語；**成品全禁**（含頻道簡介、說明、CTA、#標籤）。可改：一集一事／新進展／焦點／訂閱不錯過更新 |

## B. 野味／底層口號（成品全禁）

| 禁 | 可改 |
|----|------|
| 拉下座 | 身價抖／終於晃了 |
| 高大上 | 很體面／很亮 |
| 羨慕恨 | 只做成情緒，不唸 |
| 枕邊 | 感情風波／忠誠質疑／形象裂縫 |
| 子嗣 | 孩子／公開親子爭議／五兄妹 |
| 黃暴 | 不寫露骨細節 |
| 肉慾 | 做成故事胃口；禁喊口號 |
| 美人計 | 少用當大標；口播慎 |

## C. 定罪／陰謀腔（成品全禁｜2026-11-18）

| 禁 | 可改 |
|----|------|
| 犯罪／犯罪意圖 | 違法指控／被控／法庭對打（勿定罪） |
| 陰謀／陰謀論 | 公司案／檢方敘事／公開對打 |

## D. Neg 大標詞（標題／封面禁｜口播也少用當主詞）

審判、爭、債、違約、打臉、舊賬、套現、公開審  

體面對仗例：協議／通訊賬、五席／接班席、算力窗／算力帳、忠誠／身價。

## E. 工式套話／報幕（口播禁）

| 類 | 禁句／詞 |
|----|----------|
| 問觀眾（開場／泛泛） | 你比較想看／還是想看／你怎麼看？（**開場一律禁**） |
| 問觀眾（收尾｜允｜2026-11-29） | **唯全文最末、≤1 句**：承接本集董事會／治理對立，**二選一問句**（例：如果你是董事會，你會選短期的股價信心，還是長期的公司治理？）**止於問號**；**禁**選邊教學腔、禁開場問句、禁免責包在問句前 |
| 留言區 CTA（口播禁｜2026-11-29） | 留言區說說你的看法。／留言區說說／到留言區 |
| 開場報幕 | 哈囉，國際視野。／先問你一句：／先別急著回答。 |
| 口播免責 | 報導整理／非判決／非投資建議（說明欄可寫） |
| 工式對立 | 錢在／權在；一派讀／另一派讀／左邊甲右邊乙／有人認為／也可以說 |
| 產線腔 | 把刀轉到；再補一句相鄰：；繞回來： |
| 收尾報幕 | 我是國際視野。／下集見。／才是這集要你帶走的。 |
| 盯盤三條 | 只跟三條／盯文件／後續我們再跟／任何操作清單預告 |
| 選邊教學 | 框架教學／我在讓你選邊／選邊教學腔／操控／框架 |
| 論文腔詞 | 深度、廣度、機制、母題、作業、高中 |

## F. 連播／結構軟點（非單字，寫稿自检）

- 禁連播同構收束：「可以把…擦亮；…才真正刺眼／晃」
- 禁中段 IR 清單堆砌（零件漲／需求萎／敘事新衣一連串）
- 法庭段禁堆「無可爭議」法條腔；一句鐵證＋一句反咬

## H. 「一週」**標題禁**（硬｜2026-11-24｜**內文不禁**）

**一句：** 「一週」「××的一週」**只禁當標題／封面大標／系列名／清單名**；**口播、講稿、說明內文、字幕**可照常寫「這一週／同一週／最近一週／一週備忘」。

頻道已有快訊按人 Podcast → 無需「××的一週」**對外標題線**。

| 禁（僅標題圈） | 可改 |
|----|------|
| Studio【標題】、縮圖大標、播放清單名、系列名、說明欄「系列：」行主力、標籤當主標 | `××｜國際視野週報`／`名｜雙拍`；Shorts＝`××｜國際視野快訊`＋Podcast |
| `××的一週`、`名人一週`、清單單字「一週」 | 見上 |

| **內文不禁（硬）** | 例 |
|----|------|
| 口播／講稿／narration | 這一週、同一週、最近一週、幫你念一週備忘 |
| 說明欄正文（非【標題】） | 本週公開日程條列、時間副詞 |
| 後台選題／PROMPT | 最近一週的公開日程 |

正本分工：`ops/template/WEEK/PROMPT.txt`（Podcast）｜`ops/template/WEEK/PROMPT.txt`（長片）｜`.cursor/rules/no-yizhou-brand.mdc`。

## I. 策略外洩（產線定位語｜成品全禁｜2026-11-28）

**一句：** 節奏、選題門檻、排異競品（快播／新聞台）等 **只存在後台**；簡介／說明／CTA **只講觀眾得到什麼** ＋ 免責。

| 禁（當口号或自介句） | 可改 |
|----|------|
| 熟臉、金權（說明欄定位句）、快播、新聞台、非快播、24h、一集一個焦點、精選上架、頭牌、門檻、底牌、湊數、批發感 | 具體題材或「幾分鐘看懂…」＋歡迎訂閱 |
| 對內比較句（不是××、我們不××） | 刪整句，改正面一句 |

## G. 自检（寫完掃一遍）

店規詞？野味口號？犯罪／陰謀？Neg 大標？報幕／問觀眾／三條？收束同構？**【標題】／封面**是否含「的一週」？（**內文、口播不禁**）
**外文原文缺／未緊鄰？（須〔華語〕〔原文〕成對；人名禁先堆中文再堆英文；見公式）**  
**同字對／拉丁貼拉丁？（禁〔X〕〔X〕；禁〔Gemini〕〔Neon〕無隔 → GitHubGitHub／GeminiNeon；見公式＋`ops/keep_markup.py`）**  
路人卡不卡？
```

## 收尾（本機）

- K00：`python3 ops/template/WEEK/flash_open_product.py`（已有 slug 則略過）
- 匯入後可選：`ai_stage_emit.py`、`flash_topic_register.py`
- 本機製片仍走 O25 工序 CLI（TTS／OpenArt 等）。
