# WEEK 全流程外 AI 包｜FULL｜K00（開產品前）
生成：2026-12-07 01:27 CST
## 怎麼用

1. 上傳本檔至 **Google AI**（或分段貼入）。
2. 依【任務】一次跑選題→寫稿→分鏡（或分輪對話）。
3. 產出 **WEEK_FULL_….md 單檔多段** → 放入 `goods/week/<產品ID>/out_source/` → `flash_week_full_unpack.py --import` 拆檔匯入。
4. 尚未有產品ID：先本機 `flash_open_product.py` 再匯入（路徑 slug 可與總包內舊 id 不同，工人會改寫）。
執行 bundle 後見：`ops/template/WEEK/prompts/GoogleAI模擬產線prompt.md`（非打包來源）。

## 全流程須寫入（匯入檢查）
- goods/week/<產品ID>/topic/CURRENT.md
- goods/week/<產品ID>/audio/narration_v2_hormone.txt
- goods/week/<產品ID>/out_source/shot_pieces/_memo_header.md（P05）
- goods/week/<產品ID>/out_source/shot_pieces/shot_NN/{narration,memo,compose,res}（P05 正路｜每鏡自洽小片）
- goods/week/<產品ID>/out_source/storyboard_memo_v14.md（相容｜非正路）
- goods/week/<產品ID>/deliver/week_yt_title_desc.txt（可選）

## 任務（開場殼）

```
你是 Worldlens OUT「匯報」產線代理（uid=week｜橫板＞180s｜豪門宮鬥軸｜聽眾＝八卦中產｜僅階段性結果才出片）。

本包＝WEEK 全規範正文（選題→寫稿→分鏡→標題說明）；模擬本機 K01→K03→P05 全流程文字產出。

【開場｜P05】YouTube＝combine of shots；**one shot = one self-contained small movie**；交每鏡四件，禁只交整本 memo／compose／narration。

硬規則：
1. 產品ID＝`<產品ID（K00 配號後替換）>`（固定；開產品後不可改）。
2. **交件＝單檔總包** `WEEK_FULL_<產品ID>——<studio短標>.md`；內用多段 **## FILE: `goods/week/<產品ID>/…`** ＋ fenced 正文（見 `GoogleAI模擬產線prompt.md`「產出格式」）。須含：
   - topic/CURRENT.md（**`# 選題｜` 條列**｜見 `選題prompt` 產出版型）｜audio/narration_v2_hormone.txt
   - out_source/shot_pieces/_memo_header.md
   - **A2 簡法：** storyboard_memo_v14.md + storyboard_compose.v1.json（整檔成對）→ 匯入 export 拆鏡
   - **或** out_source/shot_pieces/shot_NN/ 四件 → assemble
   - deliver/week_yt_title_desc.txt（建議）；標竿 f27b4d；openart＝split
3. 選題／文稿／分鏡＝**階段章**；禁止按日七鏡週記。
4. 無階段性結果 → 回 SKIP＋原因，勿硬寫稿。
5. 附件 prompt 正文優先於你自創規則。
P05 分鏡（硬｜優先於你自創時間軸）：
6. **模型：** `yt_upload.mp4`＝各鏡小片串接；**一鏡＝一支自洽小電影**（旁白＋畫面＋RES 齊才能單獨審）。
7. **P05 二擇一：** **A2**＝整檔 memo+compose（本機：匯入→`flash_shot_pieces --export`→split）；**或**每鏡四件件包（匯入→`--assemble`）。主檔必分。**禁**半套。
8. **分鏡獨立製作→人眼審核→才合併全片**；你寫的是 N 個自洽單元，**不是**一次過連續全片／全片 master 動畫。
9. 產線＝每鏡 `shot_NN.mp4` 單獨出片審核 → 工人 `--merge-shots` 才寫 `yt_upload.mp4`。
10. **每一鏡時間零點都是 `00:00`**；圖層 2 與 JSON `in.at` 從該鏡 `00:00` 起；鏡標題 `（MM:SS–MM:SS）` 僅全片對講稿。
11. **禁** JSON：`duration_sec`、`global_in`／`global_out`、全片秒當 `in.at`；片長以口播 cue 為準。
12. slug 必與任務產品ID **一字不差**；件包放 `…/out_source/shot_pieces/`，匯入後工人 `--assemble` 組整檔。

本輪工序＝**全流程文字**（K01+K03+P05；頭像／TTS 略過或只文字建議）。
P05 正路＝`out_source/shot_pieces/`（O25 匯入後 assemble）；整本 memo 僅相容。

```

### runs/HANDOFF.md（節錄）

```
# 交接｜2026-11-27｜事件 DB・火警・紀錄工人

> **用途：** 本檔＝**開新 chat 接上次尾巴**（複製開場、收口表、`## 產線現況`）。對話細節在 **`chatlogs/`**（口令 handoff 時各寫一份）；收口表只鏈 chatlog，不重複長問答。  
> **菜單：** `python3 ops/system/command_menu_print.py --html --open`  
> **庫：** flash `ops/template/WEEK/WEEK_CATALOG.json`｜~~匯報~~ 已移除（2026-11-30｜`runs/WEEK_DECOMMISSION.md`）  
> **片輸出樹：** `goods/week/<slug>/`｜刪片 `trash/`｜`runs/` 僅管理｜正本 `docs/DATA_LAYOUT.md`  
> **主機／並行正本：** `docs/HOST_AND_GLOBAL.md`｜`runs/HOST_CATALOG.json`（僅 host_id+status）｜`ops/host/<id>/host-detail.json`｜`ops/host/<id>/HOST_JOBS.conf`

## 下一 chat｜複製開場

```
讀 runs/HANDOFF.md｜chatlogs/2026-12-06_1729_goods路徑.md｜thinkings/2026-12-06_1729_goods路徑.md。
集：2026-12-06_celeb-slot-host-4f18db。goods/＝symlink；路徑一律 out_rel（goods/week/…）。
續：--render-shot N／OpenArt；新碼禁裸 relative_to(OUT)。
```

## 本 chat｜收口（goods路徑｜2026-12-06 17:29）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-06_1729_goods路徑.md` |
| **策略** | `thinkings/2026-12-06_1729_goods路徑.md` |
| **根因** | compose 成片後 `relative_to(OUT)` 遇 goods symlink resolve 炸 |
| **改動** | `week_storyboard_compose_render`｜`o25_local_exec._workfile_path`｜多工人→`out_rel`｜`flash_lifecycle_print._out_rel` |
| **集** | `2026-12-06_celeb-slot-host-4f18db`｜鏡1 OK |

**下一動：** 續逐鏡 render／OpenArt；路徑 helper 只認 `out_rel`。

## 本 chat｜收口（分鏡連修｜2026-12-06 17:11）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-06_1711_分鏡連修.md` |
| **策略** | `thinkings/2026-12-06_1711_分鏡連修.md` |
| **改動** | `flash_storyboard_openart.py`（推 run）｜`reports_local_http.py`（charset）｜`flash_shot_pieces.out_rel`｜`flash_lifecycle_print`（title／desc 路徑鏈＋全文） |
| **集** | `2026-12-06_celeb-slot-host-4f18db` |

**下一動：** 硬刷 workshop；續逐鏡 OpenArt／成片。

## 本 chat｜收口（修補同步｜2026-12-06 01:10｜來自 week-copilot）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-06_0110_修補同步.md` |
| **策略** | `thinkings/2026-12-06_0110_修補同步.md` |
| **來源** | `worldlens_week-copilot` 同日薩勒曼收口 chat |
| **改動** | `flash_yt_records_to_goods.py`、`flash_lifecycle_print.py` |


（僅前 48 行；共 2064 行）

```

## WEEK 規範與 prompt 全文（PROMPT_MANIFEST 聯集｜每檔一次）

### ops/template/WEEK/prompts/00_手動工序索引.md

```
<!-- 正本：ops/template/WEEK/prompts/00_手動工序索引.md｜手改優先｜2026-12-01 -->
# WEEK 手動工序索引（正路）

**原則（硬）：**

1. **每道工序＝獨立 `*prompt.md`**，直接編輯即可；**不依賴** Cursor、SDK、bundle 工人。
2. **`ops/template/WEEK/export/manual_ai/<slug>/*_bundle.md`** ＝**選配中間產物**（template 內整合 `prompts/`＋本集現況；與分散上傳分檔**等價**）；產不出 bundle 照常手貼分檔。
3. **禁**把 `COMPOSED_FULL`／整包 `prompts/` 當唯一入口（易卡 token、難手改）。
4. **可**在 Google AI **上傳整包 `prompts/`** 模擬完整產線、產出**同路徑**檔文再匯入——見 `GoogleAI模擬產線prompt.md`（與 bundle 無關）。

---

## 工序 → 手貼檔（最少集）→ 產出

| 序 | 工序 | 口令／階 | **手動貼給外 AI 的檔**（依序） | 寫回本機路徑 |
|---|---|---|---|---|
| 0 | 共通 | — | `快訊產品通路prompt.md`（P00） | （腦內／備忘） |
| 0b | **開產品·外AI** | **K00 FULL** | 上傳 **`export/WEEK_FULL_bundle.md`**（`flash_manual_ai_bundle.py --slug _open_product_ --step FULL --write`；正文＝`PROMPT_MANIFEST` 全文）｜**廢** `manual_ai/<slug>/FULL_bundle.md` | 見 `GoogleAI模擬產線prompt.md` 匯入 |
| 1 | 選題 | **L01**／**L11** 外AI | `白名單prompt.md`（主角門檻｜廢top10）→ `選題prompt.md`（豪門宮鬥軸）｜bundle＝`匯報外AI選題` | `goods/week/<slug>/topic/CURRENT.md` |
| 2 | 寫稿 | **L03**／**L13** 外AI | `寫文稿prompt.md` → `禁詞prompt.md`｜bundle＝`匯報外AI寫稿` | `goods/week/<slug>/audio/narration_v2_hormone.txt` |
| 3 | 分鏡 | **L35** `匯報分鏡` | `P05_分鏡外AI告示.md` → `分鏡外AI再製prompt.md` → `分鏡prompt.md` → `分鏡memo寫作規範.md` → `short畫面佈局prompt.md` → `分鏡合成機械軸.md`｜或 `--step P05` | `out_source/shot_pieces/`（正路）／組回 `storyboard_memo_v14.md` |
| 3b | 頭像（畫面） | **K06** | `AI頭像製作prompt.md`｜bundle＝`--step K06`（外AI頭像） | `assets/portrait.jpg` |
| 4 | 歌詞／時軸 | P04 | `歌詞prompt.md`（文稿過過＋錄音後） | `deliver/lyrics_week.ass` 等（工人） |
| 5 | 封面 | M03 | `short封面佈局prompt.md` | `deliver/week_thumb.jpg`（工人） |
| 6 | 發佈 | L07 | `發佈prompt.md` | `deliver/week_yt_title_desc.txt` |

**附檔（選貼，不進 bundle 也行）：**

- 本集 `topic/CURRENT.md`／`narration_*.txt`（K03、P05 必帶現況）

---

## Google AI 全檔模擬（昨晚式）

1. 開 `GoogleAI模擬產線prompt.md` → 複製「開場殼」＋填入產品ID／工序。
2. 上傳 `prompts/` 分檔（或 `flash_prompt_io.py --export-dir` 匯出包）。
3. 要 Gemini 交 **`WEEK_FULL_<slug>….md` 單檔多段**（`## FILE:`｜見 `GoogleAI模擬產線prompt.md`）；丟 `out_source/` 後 `flash_week_full_unpack.py --import`。
4. 詳匯入＝該檔「匯回本機」；舊「每段 ### 路徑」僅相容手貼單檔。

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
| O25 **執行產生 bundle**＋**在 Finder 顯示**（須 o25-exec） | **全流程**＝`export/WEEK_FULL_bundle.md`；**單步**＝`export/manual_ai/<slug>/K01|K03|P05_bundle.md`（**無** per-slug `FULL_bundle`） |
| 工人失敗／路徑錯／不想跑 | **忽略**；用本檔手貼表即可 |
| 想改規則 | **只改** `prompts/*.md`；bundle 下次產生會跟新正文（非反過來） |

CLI（選配）：`python3 ops/template/WEEK/flash_manual_ai_bundle.py --slug <id> --step K01|K03 --write`

**尚無：** `K05` 專用 bundle；分鏡用手貼 `分鏡prompt.md`＋`short畫面佈局prompt.md`。

---

## 分檔清單（全在 `ops/template/WEEK/prompts/`）

見 `../PROMPT.md` 表｜`PROMPT_MANIFEST.json`。  
**手動入口＝本檔**；門牌表＝索引。

## 產品口徑速記（2026-12-01）

- **豪門宮鬥軸**｜聽眾＝八卦中產｜**階段性結果**才出片；無結果 SKIP。
- 文稿／分鏡：**階段章**；禁按日七鏡週記模板。
```

### ops/template/WEEK/prompts/快訊產品通路prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/快訊產品通路prompt.md｜匯報規格｜sync -->
# 快訊產品通路

- **代號（clone 宿主）：** 快訊｜**設計規格＝匯報長片**（橫板＞180s）
- **產品ID：** `WEEK_RUN_SLUG` → `goods/week/<id>`｜庫 `WEEK_CATALOG.json`
- **對外標題：** `〔名〕｜國際視野匯報`（**禁**標題圈「的一週」；口播可說這一週）
- **預設上架：** **private**（改 public 須明示）
- **交付物：** `narration_*.txt`｜`listen_*.mp3`｜橫板 mp4（YT＝多鏡 `shot_NN` 串接）｜P05 `deliver/shot_pieces/shot_NN/` 四件包｜`week_thumb.jpg`｜`week_yt_title_desc.txt`

# PROMPT｜匯報｜P00 產品與聽眾

你做 **「匯報」**：`國際視野｜匯報長片` 系列的橫板 YouTube 備忘節目。

## 產品硬規格

| 項 | 規格 |
|---|---|
| 代號 | 匯報 |
| 形態 | 橫板 16:9，**1920×1080**，成片時長＝口播（必 **＞180s**，目標約 **210–280s**） |
| 題材 | **帝王／豪門家族宮鬥**優先｜須**已落地的階段性結果**（見 `選題prompt.md`）；**廢 top10 白名單** |
| 跨工單名 | `匯報-xxx`（xxx＝主角短名） |
| Studio【標題】 | `〔中文名〕｜權力短標雙拍｜國際視野匯報`（例：`阿爾諾 Arnault｜九十五歲與五子席｜國際視野匯報`；禁 Neg／禁「的一週」） |
| 上架預設 | **private**（改 public 須決策者明示） |

## 目標客戶（聽眾）

- **八卦中產**：有消費力與商業常識；要聽「豪門體面底下的人性博弈與繼承算計」，不是分析師講堂或枯燥財報課。
- 要懂：這人是誰、**本階段結論是什麼**、跟自家荷包／消費哪裡有
- **禁**用文人標籤當題名；**禁**自報「我是某某頻道」開場。

## 內容邊界

- 只做：**公開報導、公開行程、已公開口徑**。
- **非判決、非投資建議**（免責可寫說明欄，少念口播）。
- **禁**扮公司內部秘書（「我們董事會／我們公司／先生交代我」）。
- **禁**審私生活細節；**禁**硬湊（無階段性結果 → **SKIP，不做本集**）。
- **禁**把調查中／聽證預告／純股價波動當全片主幹（可一句「下階另篇」）。
- **AI 算力不是每日必須品**（見 `選題prompt.md`）：無階段收束勿跟算力／晶片頭條；聽眾要豪門博弈，不是算力日報。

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
<!-- 正本：ops/template/WEEK/prompts/選題寫稿外AI通路prompt.md｜bundle＝選配｜2026-12-05 WEEK_FULL -->
# 匯報外 AI｜bundle 與手動（並存）

## 正路（硬）

**`00_手動工序索引.md`** ＝手動全流程正本（分檔貼、無 bundle 也能做）。

## bundle.md（選配｜省組裝時間）

- **week Maker（O25）** 工序格 **「執行（產生 bundle.md）」** 或  
  `flash_manual_ai_bundle.py --slug <id> --step K01|K03 --write`
- 成功 → 可整檔貼 `ops/template/WEEK/export/manual_ai/<id>/K01_bundle.md` 或 `K03_bundle.md`
- **失敗／不跑** → 照 `00_手動工序索引.md` 手貼 `選題prompt.md`／`寫文稿prompt.md` 等

## 分檔 vs bundle

| | 手動分檔 | bundle |
|---|---|---|
| 改規則 | 直接改 `prompts/*.md` | 再產生 bundle 即跟新 |
| 依賴工人 | **無** | 要 Python／路徑正確 |
| token | 只貼必要幾檔 | 單檔較長 |

## 全流程外 AI（K01+K03+P05）

- **首選交件：** 單檔 **`WEEK_FULL_<slug>….md`**（段首 `## FILE:`｜見 `GoogleAI模擬產線prompt.md`）→ 本機 `flash_week_full_unpack.py --import`。
- **餵法：** 上傳 **`export/WEEK_FULL_bundle.md`**（`--slug _open_product_ --step FULL --write`；＝`PROMPT_MANIFEST` 聯集）或手貼 `prompts/` 分檔；**廢** `manual_ai/<slug>/FULL_bundle.md`。

## 分鏡（P05）

- **僅分鏡輪：** 貼 **`P05_分鏡外AI告示.md`** ＋ **`分鏡外AI再製prompt.md`** ＋講稿 → `out_source/shot_pieces/`（**分鏡獨立→審鏡→合併**）
- **手動細讀規範**：`分鏡prompt.md` ＋ `分鏡memo寫作規範.md` ＋ `short畫面佈局prompt.md`
- **產物：** `deliver/storyboard_memo_v14.md`（建議檔尾含 ` ```storyboard-compose` JSON）；無 K05 bundle

## 產品口徑（摘要）

豪門宮鬥軸｜八卦中產｜階段性結果才做；無結果 SKIP；禁按日週記。
```

### ops/template/WEEK/prompts/分鏡prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/分鏡prompt.md｜匯報 P05｜2026-12-03｜16:9 透明元素＋公開資源 URI -->
# 分鏡

# PROMPT｜匯報｜P05b 分鏡正文（storyboard memo）

前置：**P01 已定題**｜**P02 講稿已定或近定**。  
**寫 memo 正本（硬）**＝`分鏡memo寫作規範.md`（結構／欄位／交件／禁則）。  
版面硬規＝`short畫面佈局prompt.md`（P05a）。本檔＝工序口徑＋固定殼（P05b）。  
**外 AI 整份再製（硬｜2026-12-04）**＝先貼 **`prompts/P05_分鏡外AI告示.md`** ＋ **`分鏡外AI再製prompt.md`** ＋講稿／定題／**正確 slug**；產物進 `out_source/`。**分鏡獨立製作→審各鏡→合併**；禁全片 master 時間軸／`global_in`／`duration_sec`。

## 取消禁字（硬｜首條｜2026-12-02）

- **取消**一切「禁字／無文字／無長文／少文字硬／只許幾何暗示」口徑。
- 靜幀 **必須有可讀繁中**：短標題、①②③ 要點、節點／數字標籤——以人眼掃得懂為準。
- **禁**在「AI 視覺生成 Prompt」裡再寫「無文字段落」「無可讀長文」「勿寫字」等導致抽象空圖的句子。
- 仍要：數字／專名準；少套話；**禁抽象無字 logo 畫**。

## 本步產出

- **正本（產線讀）：** `deliver/storyboard_memo_v14.md`＋`deliver/storyboard_compose.v1.json`
- **分鏡獨立件（外 AI／人眼改單鏡｜硬｜2026-12-04）：** `deliver/shot_pieces/shot_NN/{narration.txt,memo.md,compose.json,res.md}`  
  - 拆：`flash_shot_pieces.py --slug <id> --export`｜組：`--assemble`
  - 外 AI 交件正路＝`out_source/shot_pieces/`（**禁**只交整份講稿／memo／compose 當唯一產物）
- **鏡數：** **6～8**；講稿「另篇／下階」→ **獨立一鏡**
- **命名：** 開場｜日常連結｜階段…｜（可選）下階｜結尾兩件

## 口徑（硬）

- **階段章**；禁按日七鏡週記。
- 每鏡對應講稿（關鍵數字／日期勿省）。
- **資訊圖優先：** 可掃讀圖＋字；不是裝飾抽象畫。
- **成片另疊：** ASS 歌詞可後製；靜幀以資訊清楚為先（標題／要點／標籤**須入畫**）。
- **動畫友善（硬｜2026-12-04）：** ffmpeg **圖層 1**＝滿幅 `#F6F3EC`；OpenArt 主視覺改 **同色滿幅實底**（透明 PNG 常失敗／破邊）。圖層 2＝`RES-xx` 等仍可透明疊加；滑入／生長由 compose `effect` 處理。

## 靜幀畫布（硬｜2026-12-04）

- **比例（硬）：** **橫板 16:9**＝**1920×1080**（YouTube 橫片安全區）；**廢** 1:1 滿幅中卡生圖。各鏡同一比例。
- **生圖＝畫布實底（硬）：** OpenArt 輸出 **滿幅實底 `#F6F3EC`／RGB(246,243,236)**（與 ffmpeg 圖層 1 同色）；**禁**透明／RGBA 鏤空／棋盤格／純白底。
- **構圖（硬｜寫進 Prompt 用白話，禁座標公式）：** 主視覺偏上與中部、底部留白給 ASS 歌詞；勿縮成小方塊置中。**禁**把 `x∈…`、`1920×1080 PNG`、解析度／檔名等**規格字畫進畫面**（模型會當正文繪出）。compose 落點 px 只寫在 **圖層 2／JSON**（見 `分鏡合成機械軸.md`），**不寫進** AI 視覺 Prompt。
- **雙時鐘（硬）：** 鏡標題 `（MM:SS – MM:SS）`＝**全片**錨點；**圖層 2** 與 compose JSON `layers[].in.at`＝**本鏡 `00:00` 起**（全片 `03:26`、本鏡自 `03:12`→圖層 2 寫 `00:14`）。「動畫節奏」可括註全片時間供編輯。
- **入庫／成片（硬）：** OpenArt → **`shot_pieces/…/plate.png`** 登 **`SHOT-NN-PLATE`**；ffmpeg **圖層 1**＝`#F6F3EC`；**圖層 2**＝盤與 `RES-xx` 的 `in`/`out`＋**`x y w h` px 落點**（見 `分鏡合成機械軸.md`）。
- **疊圖落點（硬）：** 圖層 2／JSON **必寫整數 `x` `y`**（`SHOT-NN-PLATE` 與 `RES-*` 同）；建議 `w` `h`。**禁**工人默認居中／`0:0`；**禁**只寫「右上角嵌入」不給座標。
- **lib_id（硬）：** compose `resources.*.lib_id`＝**主檔 MD5（32 hex）**；memo **rid 仍 `RES-01`…**；禁把庫目錄 `RES-000005` 當 lib_id（`resources_sync_goods` 不符＝FAIL）。
- **橫向 logo xywh：** SpaceX 類字標 **`h≥80`**、`w` 按約 8∶1（例 `400×80`）；角標 **`w=h` 160–220** 另寫一行，與字標勿重疊。
- **字級（硬｜手機可讀）：** 標題**超大粗體**置頂；①②③ 要點約標題**六至七成**、**禁細小字**；圖表錨點／數字**粗體大標**。
- **禁外框**（金／描邊／相框／卡框／螢幕框）。
- **必須中文 Prompt**（可末句英補：solid cream canvas `#F6F3EC`；**禁**寫 `transparent PNG`／座標公式進 Prompt）。

## memo 一稿｜產線分流（硬｜2026-12-03）

寫作結構／欄位模板／交件清單／禁則 → **`分鏡memo寫作規範.md`**（P05 memo 正本）。

執行摘要：memo **一字不改給產線**；OpenArt 送前工人剝 URI；compose **只認 JSON**；K05 見 `備公開資源prompt.md`。

## 每鏡畫面必有（硬）

1. **短標題**（中卡標題入畫｜超大）
2. **①②③ 要點**（入畫｜大字）
3. **主圖表**＋各錨點**可讀繁中／數字**（大標籤）
4. 可選相關小圖示；禁無關大頭像搶版

## AI 視覺生成 Prompt｜固定殼（每鏡必套）

> 扁平商業資訊圖元素（非抽象藝術、非無字 logo），16:9 橫板滿幅資訊圖，實底畫布色 #F6F3EC 奶油米（禁透明底、禁棋盤格、禁純白底）。主視覺偏上與中部、底部留白給字幕；勿縮成小方塊置中。字級硬規（必守）：標題超大粗體置頂；標題下三條要點字級加大（約標題六至七成）、禁細小字；圖表錨點與數字粗體大標；手機可讀。**上方居中超大標題「……」（必畫字）。標題下三條大字要點「①…」「②…」「③…」（必畫字）。**中部：（具體圖表＋每節點繁中大字標籤／數字，必畫字）。可選同段寫「右上角嵌入參考圖」＋ HTTPS（memo 一稿）；OpenArt 工人送前自動剝離，頭像／logo 由 **圖層 2**＋compose 疊。低飽和海軍藍／霧金／鼠尾草。無描邊外框。繁中大字清晰可讀、資訊完整。Flat infographic on solid cream canvas #F6F3EC. Do NOT paint resolution, coordinates, or file-format text into the image.

## 每鏡欄位

```markdown
## 分鏡 N｜〔段名〕（00:00 – 00:xx）
- **對應講稿**：…
- **UI 版面配置與動畫拆層**：
  - **背景板**：`#F6F3EC`（ffmpeg｜非生圖）
  - **OpenArt 資源**：`SHOT-NN-PLATE`｜標題＋①②③＋主圖表（滿幅實底 `#F6F3EC`）
  - **圖層 2（進出背景板｜本鏡 0:00）**：`00:00` 起 ＋ `SHOT-NN-PLATE` 或 `RES-xx` ＋ `effect` ＋ **`x y w h` px**
  - **動畫節奏建議**：與圖層 2 逐條對齊…
  - **成片底欄**：…
- **AI 視覺生成 Prompt**：（套固定殼；16:9 滿幅實底 `#F6F3EC`；可含嵌入 URI 全句；**須入畫**；**禁**透明底；**禁**把座標／解析度規格字畫進圖）
```

## 結尾鏡

- 「結尾｜帶走這兩件」；左右雙欄「01／02」；欄內寫入兩條帶走要旨（可讀短句｜大字）。

## 資源編號（硬｜2026-12-03｜雙層）

| 層級 | 格式 | 用途 |
|------|------|------|
| **工作區庫** | `RES-NNNNNN`（**六位**） | 目錄 `resources/RES-000005/`＋`source.*`＋`META.md` |
| **本集 compose** | `RES-01`…`RES-99`（兩位連號） | memo 檔首表、JSON `resources` 鍵、`shots[].layers[].rid` |
| **肖像掛庫** | `library_slug`（例 `elon-musk`） | 對應庫目錄 `kind=portrait`；**不等於**集內 `RES-01` |

- compose 每一條 `RES-xx` **必附** `lib_id`＝工作區六位號；`local_ref`＝**僅**集內 `assets/…`（**禁**指 `resources/`）。
- memo 檔首只寫 **集內** `RES-01`＋HTTPS；庫號由 K05／`resources_sync_goods` 對表，勿在 memo 混寫六位號。
- **禁資源 DB（硬）：** 真相＝碟上目錄＋META；手測改庫後跑 sync（可 `--refresh-from-library`）；合成只吃集內 `local_ref`。
- OpenArt 盤：`SHOT-NN-PLATE` → `deliver/storyboard_frames/shot_NN.png`。

## 機械軸（硬｜2026-12-03｜合成工人）

- **必交付：** `deliver/storyboard_compose.v1.json`（schema 見 `分鏡合成機械軸.md`）。
- memo 內 **叙述** 可保留；**入出點／effect** 只認 JSON `shots[].layers[].in|out`。
- 每個 `RES-xx`（＋`lib_id`）、每鏡 `SHOT-NN-PLATE` 先入庫／抄入本集 `assets`，再被 layers 引用。
- 工人：`flash_storyboard_compose_intake.py --validate` → `resources_sync_goods.py`。

## 外 AI 再製｜貼什麼、收什麼

| 貼給外 AI | 收回存檔 |
|-----------|----------|
| `分鏡外AI再製prompt.md`（任務書）＋講稿＋定題＋slug＋（選）舊 memo／舊件 | **正路：** `out_source/shot_pieces/shot_NN/` 四件＋`_memo_header.md`；匯入後 `--assemble` → 整檔 memo／compose |
| （相容）同上 | 整份 `storyboard_memo_v14.md`（再 `--export` 拆件） |

改版＝附舊 **件** 或舊 memo，要求 **欄位結構不變**、圖層 2＝**本鏡時鐘**、Prompt＝**px 圖片區**。入庫後 `flash_storyboard_compose_intake --validate` → OpenArt → `--render-shots` 審鏡 → `--merge-shots`。

## 生圖

- 生圖句＝memo「AI 視覺生成 Prompt」原文；送 OpenArt 前工人剝 wikimedia／嵌入句（見 **memo 一稿｜產線分流**）；工人禁再包工序殼。
- `flash_storyboard_split` → `flash_storyboard_openart.py --doc <batch>`（OpenArt **16:9**；入庫後 cream fill）。
- 關填色（除錯）：`WEEK_STORYBOARD_CREAM_FILL=0`。
- OpenArt 出圖後：各鏡登記為 `SHOT-NN-PLATE`；**一鏡多圖素** 可拆多 `rid` 入庫（向量圖、圖表、頭像），禁只當「頭像庫」特例。
```

### ops/template/WEEK/prompts/P05_分鏡外AI告示.md

```
<!-- 正本：ops/template/WEEK/prompts/P05_分鏡外AI告示.md｜匯報 P05｜貼外 AI 用 -->
# P05｜分鏡｜外 AI 必讀（貼在講稿前）

## 【外 AI 必遵｜開場三句】

1. **YouTube 上片 `yt_upload.mp4`＝多支小電影串接**（工人 `--merge-shots`／concat），**不是**你一次寫成的一支長片。
2. **一鏡＝一支自洽電影（片長不限）**：該鏡自己的旁白、memo、compose、RES、**標題／說明**、畫面、口播、成片；**關掉其他鏡仍須能聽懂、看懂、渲得出**。**禁**當成 YouTube Shorts 時長／規格限制。
3. **你的交件＝每鏡四件**（`narration.txt`＋`memo.md`＋`compose.json`＋`res.md`）；工人另產 `title_desc.txt`（本鏡電影門牌）。**禁**只交一份整本講稿／整本 memo／整本 compose。

## 標竿集（照此結構交件）

工序標竿：**`goods/week/2026-12-02_celeb-slot-host-f27b4d/`**（匯入→export/assemble→**split**→Workshop 逐鏡 OpenArt／口播／錄像→merge）。終態：六鏡齊 **`openart.md`** + 整檔 memo／compose；**`openart` 本機 split**，外 AI 不寫。

## 你在寫什麼（硬｜2026-12-04｜分鏡獨立件）

- **主交件＝每鏡四件**（禁只丟一份整本 memo／整本 compose／整份講稿當唯一產物）：
  - `shot_NN/narration.txt`｜**本鏡旁白件**（本鏡口播全文；自洽）
  - `shot_NN/memo.md`｜**本鏡 memo 章**（含 `## 分鏡 N｜…`；自洽）
  - `shot_NN/compose.json`｜**本鏡 compose**（`shots` **只含本鏡**；`resources` **只含本鏡用到的 rid**）
  - `shot_NN/res.md`｜**本鏡 RES／盤表**（本鏡小電影用得到的資源）
- **工人補齊電影門牌（硬）：** `shot_NN/title_desc.txt`＝【標題】＋【說明】＋【標籤】（格式同全集 `week_yt_title_desc`；標題＝`名｜本鏡題｜日期`，禁「一週」入標題圈；**說明＝整段本鏡口播，片長不限**）
- 放集內 `out_source/shot_pieces/shot_NN/` 等候匯入；可另附 `_memo_header.md`（檔首 RES 總表）。
- **整檔交（推薦簡法 A2）：** **`storyboard_memo_v14.md`** ＋ **`storyboard_compose.v1.json`** → 本機**匯入** → **`flash_shot_pieces --export`** → **`flash_storyboard_split` 產 openart**（三步各一工人）。
- **件包交：** 每鏡四件放 `shot_NN/` → 匯入 **`--assemble` 組整檔** → split 產 openart。
- **主檔始終分開：** 選題／全文講稿／標題說明；**禁**只交半套 shot_pieces。
- **不是** 做一支連續全片影片、不是一支全片 master 時間軸、不是一次過描述「235 秒整片動畫」。
- **自洽檢驗：** 若只給人 `shot_03` 夾，應能單獨做出 `movie.mp4`＋讀懂標題說明；勿寫「同上鏡／見全片／承接上段未交代資源」。

## 產線怎麼用你的手稿（硬）

**心智模型（硬）：** 一支 YouTube 上片＝**多支自洽電影串接**。  
**一鏡＝一支自洽電影**（片長不限；旁白、memo、compose、RES、`title_desc`、plate、audio、movie）；缺關鍵件＝該鏡不完整，**不能**靠「全片上下文」補洞。

1. **匯入件包** → 組 `storyboard_memo_v14.md`＋`storyboard_compose.v1.json`（工人拼圖用；審片仍按鏡）
2. **每鏡獨立**：OpenArt → `plate.png` → 口播 `audio.mp3` → **`movie.mp4`**（＝該鏡電影）＋`title_desc.txt`
3. **人眼審** 各鏡電影（標題／說明／聽口播／看畫面）
4. **全部通過後** 工人才 **concat** 成 `yt_upload.mp4`

你規劃的是 **N 支可單獨上審的電影**，不是一條不可拆的長片腳本，也**不是** Shorts 時長規格。

**成片（硬）**：每鏡 `layers[].out`＝動畫節奏結束點；**本鏡口播未結束前畫面凍結在最後合成狀態**（工人 `WEEK_COMPOSE_HOLD_FRAME`，預設開）。JSON `t1`／memo 表頭片長＝**口播 cue 長**，可長於動畫結束時刻。

## 時間軸（硬｜最常錯）

### 每一鏡的開始時間點都是 `00:00`（硬）

- **鏡 1、鏡 2、……鏡 N 各自獨立**：工人把每一鏡當 **一支從頭播的電影** 渲染；**鏡與鏡之間不共用時間碼**。
- 因此：**每一鏡內**，第一個動畫／圖層 2 事件 **必從 `00:00` 起算**（主盤 `SHOT-NN-PLATE` 進場＝`00:00`，不是全片 `01:02`）。
- 鏡內後續事件只用 **本鏡** `00:xx`（例 `00:14`、`00:32`），**上限 ≤ 本鏡口播長**，勿寫到全片 `03:26`。
- compose JSON：**每個 `shots[]` 一鏡**；該鏡所有 `layers[].in.at`／`out.at` 皆以 **該鏡 `00:00.000` 為零點**，與 memo 圖層 2 逐字對齊。

| 位置 | 時鐘 |
|------|------|
| 鏡標題 `（MM:SS – MM:SS）` | **僅人讀**：全片口播錨點（對講稿用） |
| **圖層 2** 每一條 `00:xx` | **本鏡專用**；**開場必 `00:00`** |
| JSON `layers[].in.at` | **同圖層 2**（本鏡、`00:00` 起） |

## 疊圖定位（硬｜px｜禁籠統方位）

- **畫布**：合成 **1920×1080**，原點 **左上 (0,0)**；底欄歌詞約 **y≥820** 盡量不疊 RES。
- **每一條 `RES-xx`（圖層 2）** 必給 **外接框像素**：`x`、`y`、`w`、`h`（整數 px，左上＋寬高）。
- **`SHOT-NN-PLATE`（OpenArt 滿幅資訊圖｜圖層 2 第一條）** 必給 **`x`、`y`、`w`、`h`**（硬）；新稿預設 **`x=0 y=0 w=1920 h=1080`**（與實底畫布一致）。**工人只讀 JSON 落點；禁程式默認 `0:0`／禁自動居中。**
- **memo 圖層 2** 與 **compose JSON** 同一組數字；例：`00:00`＋`SHOT-03-PLATE`｜`x=0 y=0 w=1920 h=1080`；`00:08`＋`RES-02`｜`x=1680 y=56 w=250 h=60`。
- **資源對帳（硬）：** compose `resources` 每筆 Commons／肖像 **`lib_id`＝主檔 MD5**（intake 後工人寫入；外 AI 可留空或抄檔尾 JSON）。**rid（RES-01…）** 仍對 memo 兩位編號；勿把六位庫目錄號當 lib_id。
- **橫向 logo（RES-02 等字標｜硬｜新稿）：** 外接框建議 **`h≥80`**（手機可讀）；寬度按 SVG 橫縱比（SpaceX 類約 **8∶1**，例 `w=400 h=80` 或 `w=480 h=96`）。**禁** 全鏡統一 `h=56` 過小。角標／徽章（肖像、FCC、Tesla 圖章）可 **`w=h` 約 160–220**；字標與角標**分開** xywh，勿重疊。
- **禁** 只寫「右上角／左下／mid-right／w_pct 14%」**不給 xywh**；**RES 角標**勿壓 ASS 底欄（約 **y≥820**）。
- `anchor`／`w_pct` 僅作舊稿相容；**新稿以外 AI 必寫 xywh**（含 **SHOT-PLATE**）。

**禁**

- 圖層 2 寫全片時間（例鏡 2 進場 `01:02`）
- 「動畫節奏」在圖層 2 混寫 `00:16（全片 00:50）` 當主要時鐘
- JSON：`duration_sec`、`global_in`、`global_out`、全片秒數當 `in.at`
- 用講稿 header「目標時長 235s」當成片／各鏡片長真值（**以錄音口播 cue 為準**）

## 任務書全文

必讀：`ops/template/WEEK/prompts/分鏡外AI再製prompt.md`（與本告示＋講稿＋**正確 slug** 一併貼給外 AI）。

## 匯入

**路徑 A｜分檔（仍支援）：** `out_source/shot_pieces/shot_01/`…`shot_NN/`（四件齊）→  
`flash_external_ai_import.py --dir goods/week/<slug>/out_source` 或 O25「从 out_source 匯入」。

**路徑 B｜全流程 WEEK_FULL：** 單檔 `WEEK_FULL_<slug>….md` → `flash_week_full_unpack.py --import`  
（或 `flash_external_ai_import.py --week-full <總包>`）。

**相容：** 單檔 **`storyboard_memo_v14.md`** → `out_source/` 根 → 同口令匯入（再視需要 `--export` 拆件）。
```

### ops/template/WEEK/prompts/分鏡外AI再製prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/分鏡外AI再製prompt.md｜匯報 P05｜外 AI 單檔貼上｜2026-12-04 -->
# 匯報 P05｜外 AI 再製分鏡（任務書｜每鏡＝自洽小片）

**用途：** 貼給外 AI（Gemini／Google AI 等）→ 產出可入庫的 **每鏡獨立四件**。  
**正本細則：** `分鏡prompt.md`｜`分鏡memo寫作規範.md`｜`short畫面佈局prompt.md`｜`分鏡合成機械軸.md`  
**必先貼：** `ops/template/WEEK/prompts/P05_分鏡外AI告示.md`  
**組件工人：** `flash_shot_pieces.py --assemble`｜`--export`

---

## 【外 AI 必遵｜開場｜請逐字遵守】

> **YouTube 成片＝combine of shots。**  
> **One shot = one small self-contained movie.**  
> 每一鏡必須自洽：旁白、畫面說明、compose、RES 齊全；**不可**依賴「全片上下文」才能渲／才能懂。  
> 你的工作＝寫出 **N 支可單獨渲染的自洽電影規格（片長不限，非 Shorts）**；工人之後才把它們 **串成** `yt_upload.mp4`。  
> **禁止**只輸出：一份整本 `narration`、一份整本 `storyboard_memo_v14.md`、一份含全部鏡的 `compose.json` 當唯一交件。

---

## 0. 產線模型（硬）

| 單位 | 是什麼 | 你交什麼 |
|------|--------|----------|
| **一鏡** | 一支小電影 `shot_NN.mp4` | 四件：`narration.txt`＋`memo.md`＋`compose.json`＋`res.md` |
| **上片** | `yt_upload.mp4` | **你不交**；工人 `--merge-shots` 串接各鏡小片 |

流程：每鏡四件 → 匯入／組整檔 → 每鏡渲 `shot_NN.mp4` → 人眼審 → **concat**＝YT。

---

## 1. 你扮演的角色

你是 **國際視野匯報** 的 P05 分鏡編劇＋**每鏡小片規格書作者**。依講稿切 **6～8 鏡**；**每一鏡＝一支自洽小電影的完整規格**。每鏡必交四件。輸出：`out_source/shot_pieces/shot_NN/`。**禁**週記「每天一鏡」；**禁**抽象無字空圖；靜幀須可讀繁中。  
**自洽：** 單獨抽出 `shot_K` 四件，應能做出該鏡小片；勿「同上」「見檔首未抄進本鏡 res」「承接上鏡未結束的 layer」。

---

## 2. 貼給模型的輸入（人備好再貼）

| 必帶 | 內容 |
|------|------|
| **定題** | `topic/CURRENT.md` 或標題＋主角〔名〕 |
| **講稿** | `audio/narration_*.txt` 全文（保留 `|毫秒` 若有） |
| **產品 ID** | `goods/week/<slug>` 的 slug 字串 |
| **肖像掛庫** | `library_slug`（例 `elon-musk`），用於檔首 metadata |

| 選帶 | 用途 |
|------|------|
| 舊版 `shot_pieces/shot_NN/*` 或整本 memo | **改版**：結構不變，只改文案／鏡數／資源；**仍按鏡交四件** |
| TTS 分段長度或試聽稿 | 校準各鏡表頭 `（MM:SS – MM:SS）`（片長以口播 cue 為準） |
| K05 已定的 Commons URI | 寫入 `_memo_header` RES 表，**並抄進各鏡 `res.md`／compose.resources**（本鏡自洽） |

---

## 3. 產出格式（硬｜缺一＝不可入庫｜**主＝每鏡四件**）

目錄樹（交件根＝`out_source/shot_pieces/`）：

```text
shot_pieces/
  _memo_header.md          ← 檔首（產品ID／肖像／RES 總表｜一次）
  shot_01/
    narration.txt          ← 本鏡旁白件（口播原文；可含 |毫秒）
    memo.md                ← 僅本鏡「## 分鏡 1｜…」章
    compose.json           ← 僅本鏡 shots[0]＋本鏡用到的 resources
    res.md                 ← 本鏡 RES／SHOT-PLATE 表
  shot_02/ …
```

### 3.1 `_memo_header.md`（一次）

```markdown
# P05 分鏡備忘卡（v14｜橫板 16:9 滿幅實底 #F6F3EC）｜〔主角名〕｜〔本集短題〕
- **產品ID**：`<slug>`
- **肖像掛庫**：`<library_slug>`

## 動畫後製與公開資源直連 URI 總規範
- **背景板（ffmpeg 圖層 1）**：1920×1080，`#F6F3EC`（與 OpenArt 實底同色）
- **OpenArt**：每鏡 → `SHOT-NN-PLATE`（**滿幅實底 `#F6F3EC`** 資訊圖）
- **製作單位（硬）**：**一鏡＝一個獨立合成單元**（審核通過才與他鏡合併）
- **圖層 2 時鐘（硬）**：**本鏡內從 `00:00` 起**；表頭 `（MM:SS – MM:SS）`＝全片編輯錨點（僅供人對講稿，**勿**寫進圖層 2 的 `00:xx`）
- **RES-xx**：（編號）說明：`https://…`（全部 HTTPS，禁短鏈）
```

### 3.2 每鏡 `memo.md`（結構固定｜一檔一鏡）

```markdown
## 分鏡 N｜〔段名〕（MM:SS – MM:SS）

- **對應講稿**：…（關鍵數字日期勿省｜與同鏡 narration.txt 一致）
- **UI 版面配置與動畫拆層**：
  - **背景板**：`#F6F3EC`（ffmpeg｜非生圖）
  - **OpenArt 資源**：`SHOT-NN-PLATE`｜標題＋①②③＋主圖表（滿幅實底 `#F6F3EC`）
  - **圖層 2（進出背景板｜本鏡 0:00）**：
    - `00:00` ＋ `SHOT-NN-PLATE` ＋ `effect` ＋ **落點 `x y w h`（px｜必寫）**
    - `00:xx` ＋ `RES-xx` ＋ `effect` ＋ **落點 `x y w h`（px）**
  - **動畫節奏建議**：…（**只用本鏡 `00:xx`**）
  - **成片底欄**：…
- **AI 視覺生成 Prompt**：
  > （見 §4 固定殼；填入本鏡文案）
```

講稿「另篇／下階」→ **獨立一鏡四件**。結尾鏡標題含「結尾｜帶走這兩件」。

### 3.3 每鏡 `compose.json`（一檔一鏡｜禁整片 shots[]）

```json
{
  "schema": "worldlens.storyboard_compose/v1",
  "slug": "<slug>",
  "canvas": { "w": 1920, "h": 1080, "bg": "#F6F3EC", "fps": 25 },
  "resources": { "RES-xx": { }, "SHOT-NN-PLATE": { } },
  "shots": [ { "id": N, "name": "…", "t0": "00:00.000", "t1": "00:xx.000", "layers": [ ] } ],
  "piece": { "shot_id": N, "kind": "shot_piece" }
}
```

- `resources`／`shots` **只含本鏡**；他鏡資料勿塞進本檔。
- JSON 細節見 `分鏡合成機械軸.md`。

**JSON 禁（硬｜寫錯＝工人對不上）**

- **禁** `duration_sec`／`global_in`／`global_out`／全片單一時間軸
- **禁** `layers[].in.at` 用全片絕對秒；**必** `MM:SS.sss` **本鏡相對**
- **禁** 自創 schema；**必** `worldlens.storyboard_compose/v1`＋`canvas`＋`shots[].id`
- **禁** 把 6～8 鏡全塞進同一個 `compose.json`（那是工人 assemble 後的整檔）

### 3.4 每鏡 `narration.txt`／`res.md`

- **narration.txt**：本鏡口播全文（與 memo「對應講稿」對齊；可含 `|毫秒`）
- **res.md**：本鏡用到的 `RES-xx`／`SHOT-NN-PLATE` 列表（編號＋HTTPS／local_ref）

### 3.5 相容（非正路）

若工具一次只能吐單檔，可另附整份 `storyboard_memo_v14.md`＋檔尾 compose；入庫後本機 `--export` 拆成件。**評分仍以件齊為準。**

---

## 4. AI 視覺生成 Prompt｜固定殼（每鏡必套、只替換〔〕內容）

> 扁平商業資訊圖元素（非抽象藝術、非無字 logo），16:9 橫板滿幅資訊圖，實底畫布色 #F6F3EC 奶油米（禁透明底、禁棋盤格、禁純白底）。主視覺偏上與中部、底部留白給字幕；勿縮成小方塊置中。字級硬規（必守）：標題超大粗體置頂；標題下三條要點字級加大（約標題六至七成）、禁細小字；圖表錨點與數字粗體大標；手機可讀。**上方居中超大標題「〔標題〕」（必畫字）。標題下三條大字要點「①…」「②…」「③…」（必畫字）。**中部：（〔圖表敘述＋每節點繁中大字標籤／數字〕，必畫字）。可選同段寫「右上角嵌入參考圖」＋ HTTPS（與檔首 RES 一致）。低飽和海軍藍／霧金／鼠尾草。無描邊外框。繁中大字清晰可讀、資訊完整。Flat infographic on solid cream canvas #F6F3EC. Do NOT paint resolution, coordinates, or file-format text into the image.

**禁：** 透明／RGBA 鏤空／棋盤格／純白底；禁「無文字」「勿寫字」；**禁**把 `x∈…`、`1920×1080 PNG`、解析度等規格字寫進 Prompt 當會入畫的句子（模型會畫成正文）。compose 落點 px 只寫 JSON／圖層 2。

---

## 5. 雙時鐘對照（硬｜易錯）

| 寫在哪 | 用什麼時鐘 | 例 |
|--------|------------|-----|
| 鏡標題 `（… – …）` | **全片**口播錨點 | `（03:12 – 03:55）` |
| **圖層 2** 每條 `00:xx` | **本鏡 0:00** | 全片 `03:26` 且本鏡自 `03:12` 起 → 圖層 2 寫 **`00:14`** |
| JSON `layers[].in.at` | **同圖層 2**（本鏡相對） | `"at": "00:14.000"` |

工人：**每鏡獨立渲染** → 人眼審 `storyboard_shots/shot_NN.mp4` → 通過後才合併 `yt_upload.mp4`。**禁**臆造全片時間比例縮放。

**動畫節奏建議｜反例（禁）**：圖層 2 已寫 `00:14`，同段又寫「00:14（全片 03:26）」當兩套時鐘混在一起；或 JSON `global_in: 204` 搭配鏡內 `in.at: 0`。

---

## 6. 資源編號（摘要）

- 檔首 **`RES-01`…**（兩位）＋ HTTPS；鏡內只引用編號。
- 每鏡 OpenArt 盤：**`SHOT-NN-PLATE`**（必在圖層 2 有進場）。
- 缺圖：**`待 K05`**，禁假 Commons 連結。

---

## 7. 自檢（交件前）

- [ ] 鏡數 6～8，階段章非週記
- [ ] **每鏡四件齊**：`narration.txt`／`memo.md`／`compose.json`／`res.md`
- [ ] `_memo_header.md` 有產品ID＋RES 總表
- [ ] 每鏡 compose **只含本鏡** `shots`＋本鏡 `resources`
- [ ] 檔首／res 表齊；每鏡有 `SHOT-NN-PLATE`＋圖層 2≥1 條
- [ ] 圖層 2 時間皆 **≤ 本鏡長度**、自 `00:00` 起
- [ ] 每鏡 AI Prompt 套 **實底 `#F6F3EC` 固定殼**＋繁中入畫（禁透明底／禁座標公式入畫）
- [ ] 每鏡 compose `in.at` 與 memo 圖層 2 一致、**無** `global_*`／`duration_sec`
- [ ] 每條 **`SHOT-NN-PLATE` 與 `RES-*` layer** **含整數 `x` `y`**
- [ ] 己知產線＝**件包匯入 → 組整檔 → 分鏡獨立出片 → 審核 → 合併**
- [ ] 結尾鏡 01／02 雙欄；標題圈禁「一週」系列名

---

## 8. 入庫後（人／工人，非外 AI）

1. 件包放 `goods/week/<slug>/out_source/shot_pieces/` → O25 匯入（或 `flash_external_ai_import --dir goods/week/<slug>/out_source`）
2. 工人組整檔：`flash_shot_pieces.py --slug <id> --assemble`
3. `flash_storyboard_compose_intake.py --slug <id> --validate`（或 `--intake`）
4. split／OpenArt → `flash_storyboard_openart.py --doc …`
4. `week_capcut_worker.py --run goods/week/<slug> --render-shots` → 審各鏡 → `--merge-shots`
```

### ops/template/WEEK/prompts/分鏡memo寫作規範.md

```
<!-- 正本：ops/template/WEEK/prompts/分鏡memo寫作規範.md｜P05 memo｜2026-12-03 -->
# P05｜分鏡 memo 寫作規範（`storyboard_memo_v14.md`）

**適用：** 匯報 `goods/week/<slug>/deliver/storyboard_memo_v14.md`  
**讀者：** 外 AI、編輯、PM  
**配套：** 工序口徑 `分鏡prompt.md`｜合成 `分鏡合成機械軸.md`｜版面 `short畫面佈局prompt.md`  
**外 AI：** `prompts/P05_分鏡外AI告示.md` ＋ `分鏡外AI再製prompt.md`（**分鏡獨立**出片、審核後合併；禁一次過全片時間軸）

---

## 1. 核心原則（硬）

1. **一稿正本**：memo 寫完即給產線；**禁** Agent／工人為 OpenArt「拆句改檔」。
2. **叙述與機械軸並行**：人讀 **memo**；工人疊層 **`storyboard_compose.v1.json`**（時間／effect **只認 JSON**）。
3. **圖層三分（硬）**：**背景板（ffmpeg 圖層 1）**＝滿幅 `#F6F3EC`；**OpenArt 產物**＝`SHOT-NN-PLATE`（標題①②③＋主圖表，**滿幅實底 `#F6F3EC`**，與圖層 1 同色）；**圖層 2**＝盤進出＋`RES-xx` 等透明疊加（`effect`＋`x y w h`）。
4. **同一畫面可寫兩遍**：圖層 2 敘述與 **AI Prompt** 可重複；OpenArt 送 API 前由 `flash_storyboard_openart` **自動剝** wikimedia／「嵌入參考圖」句。

---

## 2. 檔名與前置

| 項目 | 規範 |
|------|------|
| 路徑 | `goods/week/<slug>/deliver/storyboard_memo_v14.md` |
| 標題行 | `# P05 分鏡備忘卡（v14｜橫板 16:9 畫布實底 #F6F3EC）｜…` |
| 前置 | P01 定題、P02 講稿已定或近定 |
| 鏡數 | **6～8**；講稿「另篇／下階」→ 獨立一鏡 |

---

## 3. 檔首必備（全片一次）

```markdown
## 動畫後製與公開資源直連 URI 總規範
- **背景板（ffmpeg）**：成片 **1920×1080（16:9）**，底 **`#F6F3EC`**（compose `canvas.bg`；**非** OpenArt 內容、不寫進生圖）
- **OpenArt**：每鏡一張 **滿幅實底** 主視覺 → `shot_pieces/…/plate.png`（或 `storyboard_frames/shot_NN.png`）→ compose 登 **`SHOT-NN-PLATE`**
- **圖層 2 運鏡**：標題淡入、要點滑入、盤整體入場／換鏡＝**寫在圖層 2 時間軸**（**本鏡 `00:00` 起**），對齊 JSON `layers[].in.at`
- **雙時鐘**：表頭 `（MM:SS – MM:SS）`＝全片錨點；圖層 2 ＝本鏡相對（例表頭 `03:12–03:55`，層內 `00:14`＝全片 `03:26`）
- **公開資源直連 URI（後製獨立圖層疊加）**：
  - `RES-01`（…）：`https://…`
  - `RES-02`（…）：`https://…`
  …（本集用到的全部 RES，HTTPS 直連，禁短鏈）
```

`RES-xx` 編號全集連號；鏡內只**引用**編號，不重定義新 URL（除非本鏡獨有資源，先入檔首表）。

**與工作區庫（硬）：** 檔首 **`RES-01`＝本集短號**；跨集正本＝`resources/RES-NNNNNN/`（六位）。寫 memo **勿**把六位庫號當鏡內 rid；`storyboard_compose.v1.json` 用 `lib_id` 橋接（見 `分鏡prompt.md` §資源編號）。

---

## 4. 每鏡必備欄位（硬）

```markdown
## 分鏡 N｜〔段名〕（00:00 – 00:xx）

- **對應講稿**：…（關鍵數字／日期勿省）
- **UI 版面配置與動畫拆層**：
  - **背景板**：`#F6F3EC` 全幅（compose；memo 一句即可）
  - **OpenArt 主視覺（資源）**：`SHOT-NN-PLATE`｜標題＋①②③＋主圖表（**滿幅實底 `#F6F3EC`**；Prompt 見下）
  - **圖層 2（動態合成｜進出背景板｜本鏡 0:00）**：
    - `00:00`（或本鏡內 `00:xx`）＋ **`SHOT-NN-PLATE`** ＋ `effect`（fade／cut／ken_burns）
    - `00:xx` ＋ **`RES-xx`** ＋ `effect` ＋ **`x y w h`（px｜1920×1080 左上為 0）**（例 `x=56 y=620 w=211 h=211`）；**禁**只寫「右上／左下」不給數字
  - **動畫節奏建議**：與圖層 2 逐條對齊（供人眼；**工人只認 JSON**）
  - **成片底欄**：階段進度 …｜…
- **AI 視覺生成 Prompt**：…（一整段；可含「右上角嵌入參考圖」+ HTTPS）
```

### 畫面內容（每鏡）

- 短標題、①②③ 要點、主圖表節點標籤：**須入畫、可讀繁中、字級加大**（見 `分鏡prompt.md`）
- **禁**抽象無字圖、透明／RGBA 鏤空底、純白底、棋盤格

---

## 5. AI 視覺生成 Prompt（套殼）

在固定殼上填入本鏡標題、要點、圖表文案；**必**含實底 `#F6F3EC` 與末句  
`Flat infographic on solid cream canvas #F6F3EC. Do NOT paint resolution, coordinates, or file-format text into the image.`

固定殼正文見 **`分鏡prompt.md` §「AI 視覺生成 Prompt｜固定殼」**。

- **可**同段寫嵌入 URI（OpenArt 工人預設剝離；頭像／logo 由圖層 2）
- **禁** `transparent PNG`／`x∈…`／解析度字串寫進會入畫的 Prompt 句

---

## 6. 交件清單（與 memo 同批）

| 產物 | 誰寫 | 說明 |
|------|------|------|
| `storyboard_memo_v14.md` | 人／外 AI | 本規範 |
| `storyboard_compose.v1.json` | 人 bootstrap 或 `flash_storyboard_compose_intake --bootstrap-from-memo` | `layers[].in.at` 對齊 memo 圖層 2（含 `SHOT-*` 與 `RES-*`） |
| `storyboard_openart_batches/batch_NN.md` | split 或手貼 | 正文＝各鏡 AI Prompt（可與 memo 同句） |
| `storyboard_frames/shot_NN.jpg` | OpenArt 工人 | 入庫後登 `SHOT-NN-PLATE` |

**MISS 條件：** 有 Prompt 無圖層 2（含盤進出）；有圖層 2 無 OpenArt Prompt／無 `SHOT-NN-PLATE`；無 compose JSON 卻要疊任何動態層。

---

## 7. 產線讀 memo（執行時、不改字）

| 階段 | 行為 |
|------|------|
| OpenArt | `--doc` batch／memo 鏡段；剥 URI 後生 **`shot_NN.png`→`SHOT-NN-PLATE`** |
| compose intake / validate | RES 對檔首；鏡 `layers` 對 **圖層 2**（盤＋RES 每條一層） |
| 預覽 | `--compose-overlays --preview-sec N` 單鏡試剪；全鏡 `--render-shots` → 審核 → `--merge-shots` |

除錯送全句進 OpenArt：`WEEK_OPENART_KEEP_COMPOSE_REFS=1`（非產線預設）。

---

## 8. 禁（寫 memo）

- 用週記式「每天一鏡」取代階段章
- 只口頭「右下放个 logo」、檔首無 `RES-xx` HTTPS
- 臆造 Commons 連結；缺資源寫 **`待 K05`**
- 改 memo 方便工人（剝句、拆檔＝工人責任）

---

## 9. 範本實例

集內參考：`goods/week/2026-12-05_celeb-slot-host-22adae/deliver/storyboard_memo_v14.md`（**實底固定殼**）；`f27b4d`＝舊透明殼範例，勿再套。
```

### ops/template/WEEK/prompts/分鏡合成機械軸.md

```
<!-- 正本：ops/template/WEEK/prompts/分鏡合成機械軸.md｜P05 合成工人｜2026-12-03 -->
# P05｜分鏡合成機械軸（工人唯一可執行格式）

## 分工（硬）

| 給人看 | 給工人看 |
|--------|----------|
| `storyboard_memo_v14.md` 叙述、講稿對照、OpenArt 長 Prompt（**一稿不改**） | **`deliver/storyboard_compose.v1.json`**（本檔 schema） |
| 檔首 `RES-xx` 總表；鏡內 **圖層 2** ＝**所有動態疊進背景板的進出** | **每鏡 `layers[]`** 必含 `in` / `out` 時間與 `effect`（含 `SHOT-NN-PLATE`） |
| Prompt 可含嵌入 URI（人眼） | OpenArt 送前剝 URI；疊加只認 compose |

## 圖層語意（硬｜memo ↔ compose）

| 名稱 | 是什麼 | compose 怎麼寫 |
|------|--------|----------------|
| **背景板**（memo 勿叫「圖層 1 生圖」） | ffmpeg `color`＝`canvas.bg`（例 `#F6F3EC`） | **不**進 `layers[]` |
| **OpenArt 滿幅資訊圖** | 本集 `shot_pieces/…/plate.png` 或 `storyboard_frames/shot_NN.png`；**實底 `#F6F3EC`**；登記 **`SHOT-NN-PLATE`** | `resources` 一筆 ＋ `layers[]` 一筆（`in`/`out`/`effect`；常 **滿幅 1920×1080**） |
| **圖層 2（動態合成）** | 公開／庫資源 `RES-xx` **以及** OpenArt 盤的時序、運鏡叙述 | **每一條**動態元素（含 `SHOT-*`、含 `RES-*`）→ `shots[].layers[]` |

**禁**只靠「圖層 2 淡入 `RES-01`」自然語言跑合成；**缺 OpenArt 盤的 `layers[]` 進出**＝與背景板脫節。無 compose JSON＝工人 **MISS**。寫 memo：**`分鏡memo寫作規範.md`**。

### 實底與疊加（硬｜2026-12-04）

- **圖層 1：** ffmpeg **背景板** `canvas.bg`＝`#F6F3EC`（合成底）。
- **OpenArt `SHOT-NN-PLATE`：** **滿幅實底 `#F6F3EC`**（與圖層 1 同色）；主標題①②③＋圖表**須入畫**；**禁**透明／RGBA 鏤空／棋盤格。
- **圖層 2 其餘素材：** `RES-xx` 等 **透明 PNG／SVG** 疊在盤上；肖像＝`crop: circle` 或小塊圖。
- **舊片相容：** `WEEK_STORYBOARD_CREAM_FILL=1`／透明舊盤僅救舊 `goods`；**新寫禁透明主盤**。

## 審片／試剪正本（硬）

- **正確作法**＝`deliver/storyboard_compose_preview_<秒數>s.mp4`（`week_capcut_worker --compose-overlays --preview-sec N` → `week_storyboard_compose_render`）。
- 含：**圖層 1 ffmpeg 背景板** ＋ **OpenArt 盤 `in/out`** ＋ **RES 疊層**（與 `storyboard_compose.v1.json` 同一時鐘）；例：鏡 1 試看 `…_34s.mp4`。
- **旁路試剪**＝`storyboard_capcut_preview.mp4`（xfade 換鏡、無鏡內 RES）；僅粗看節奏／歌詞，**不作**成片審核依據。

## 產物路徑

- `goods/week/<slug>/deliver/storyboard_compose.v1.json`
- 工作區庫：`resources/RES-NNNNNN/`（六位｜`META.md`＋`source.*`）
- 本集副本：`goods/week/<slug>/assets/storyboard_refs/`＋對應 `RES-xx.META.md`
- OpenArt 成片：`deliver/storyboard_frames/shot_NN.png` → `SHOT-NN-PLATE`

## Schema：`worldlens.storyboard_compose/v1`

```json
{
  "schema": "worldlens.storyboard_compose/v1",
  "slug": "<產品ID>",
  "canvas": { "w": 1920, "h": 1080, "bg": "#F6F3EC", "fps": 25 },
  "resources": {
    "RES-01": {
      "reuse_key": "elon-musk-royal-society-crop",
      "kind": "commons",
      "uri": "https://upload.wikimedia.org/wikipedia/commons/3/34/Elon_Musk_Royal_Society_%28crop2%29.jpg",
      "title": "馬斯克肖像",
      "license_note": "Commons｜署名見 META",
      "lib_id": "RES-000001",
      "local_ref": "assets/storyboard_refs/RES-01.jpg"
    },
    "SHOT-01-PLATE": {
      "reuse_key": "openart-2026-12-02-shot-01",
      "kind": "openart_plate",
      "uri": "deliver/storyboard_frames/shot_01.jpg",
      "title": "鏡1 OpenArt 滿幅資訊圖（本集專用）"
    }
  },
  "shots": [
    {
      "id": 1,
      "name": "開場｜雙軌定案總覽",
      "t0": "00:00.000",
      "t1": "00:34.000",
      "layers": [
        {
          "rid": "SHOT-01-PLATE",
          "z": 10,
          "x": 448,
          "y": 28,
          "w": 1024,
          "h": 1024,
          "in": { "at": "00:00.000", "effect": "fade", "dur_sec": 0.3 },
          "out": { "at": "00:34.000", "effect": "cut", "dur_sec": 0 }
        },
        {
          "rid": "RES-01",
          "z": 20,
          "x": 1680,
          "y": 56,
          "w": 268,
          "h": 268,
          "crop": "circle",
          "in": { "at": "00:04.000", "effect": "fade", "dur_sec": 0.5 },
          "out": { "at": "00:32.000", "effect": "fade", "dur_sec": 0.3 }
        }
      ]
    }
  ]
}
```

### 欄位（硬）

- **時間（硬｜本鏡 0:00）：** 表頭 `（MM:SS–MM:SS）`＝全片編輯錨點；**`layers[].in.at` / `out.at` 一律寫本鏡相對**（`00:00` 起）。例：分鏡 7 表頭 `03:12–03:55`，動畫 `03:26`→JSON **`00:14`**。工人合併＝**每鏡獨立渲染再 concat**；片長＝該鏡口播 cue 實長（**禁**全片時間比例縮放）。
- **動畫結束≠鏡結束（硬）：** `out.at` 僅標 **運鏡／進場結束**；口播 cue 更長時，合成 **凍結畫面**至 cue 結束（各分鏡 mp4 須含完整口播，合併才連得上）。
- **口播切鏡（硬）：** 逐鏡 `--render-shots` **唯** memo **`對應講稿`** 對齊 TTS chunk；**禁**表頭 `（00:00–00:xx）` 時間比例／權重四捨五入切分；對齊失敗＝`FAIL` 停線；漏句＝分割錯。
- **鏡長（硬）：** 每鏡口播＝`cues[本鏡首chunk]` 至 **`cues[下一鏡首chunk]`**（含末句 pause）；**禁**只卡上一 chunk 的 `wav` 結束秒（易切掉句尾如「另篇再報」）。
- **OpenArt 圖片區（px）：** 生圖階段訂 **x∈[40,1840] y∈[40,820]**；合成**不裁切、不縮放** OpenArt（`shot_*` 原像素疊上；`WEEK_COMPOSE_PLATE_SCALE=1` 才走舊 scale 路徑）。
- **落點（硬｜外 AI 必寫）：** **每條 `layers[]`（含 `SHOT-NN-PLATE` 與 `RES-*`）** **必**整數 **`x` `y`**；`w` `h` 建議與疊圖實檔像素一致（盤通常 1024×1024）。memo 圖層 2 **同數**。工人**只**用 JSON xy；**禁**默認居中／`0:0`；**禁**新稿只寫 anchor／w_pct。
- **橫向字標（例 RES-02 SpaceX）：** **`h` 建議 ≥80**；`w` 依 logo 橫縱比（約 **7–9∶1**）。角標方形 **`w=h` 160–220** 與字標**分層**落點，勿共用同一小框。
- **anchor（舊稿相容）：** 缺 xywh 時才用 `top-right` 等枚舉；新外 AI 交件 **勿依賴**。
- **effect（枚舉）：** `cut`｜`fade`｜`slide_left`｜`slide_up`｜`scale_in`｜`ken_burns`（僅 `openart_plate`）。
- **kind：** `commons`｜`openart_plate`｜`vector`｜`icon`｜`chart`（登記用；肖像可另 `portrait` 併入庫）。
- **reuse_key：** 全 OUT 唯一、可複用；缺則工人由 URI 指紋生成。
- **lib_id（硬）：** **主檔 MD5**（32 位小寫 hex，＝集內 `local_ref` 檔案內容指紋）；`resources_sync_goods` 校驗不符＝`FAIL`。舊稿 `RES-NNNNNN` 目錄名可留庫內，但 compose **須寫 MD5**（工人回填）。**memo 鏡層仍用 `RES-01`… 兩位 rid**；與 lib_id 分工：rid＝本集編號，lib_id＝防錯指紋。禁 `local_ref` 指 `resources/`。
- **local_ref（硬）：** 相對本集 goods；合成工人**不回落** `resources/`。
- **z：** 越大越靠前；**背景板**＝`canvas.bg`（ffmpeg），不寫入 layers；OpenArt 盤通常 `z` 低於 RES 小圖。
- **工人（硬）：** `week_storyboard_compose_render`：每鏡單獨 `render_shot_with_compose` → concat；層內時鐘＝**本鏡 0:00**（`timeline:local` 或 at≤鏡長）；圖層 1＝`canvas.bg`；**禁**合成時 crop OpenArt。

## 外 AI 產出規則（與 memo 並存）

1. 照 `分鏡prompt.md` 寫完整 memo（人眼＋OpenArt Prompt）。
2. **另輸出** `storyboard_compose.v1.json`（可貼檔尾 fenced）：

````markdown
## 機械軸（工人｜勿刪）

```storyboard-compose
{ ...完整 JSON... }
```
````

3. `resources` **必先列** memo 內每一個 `RES-xx` 與各鏡 OpenArt 盤 `SHOT-NN-PLATE`。
4. 每一條 memo **圖層 2**（`SHOT-NN-PLATE` 進出背景板 ＋ 各 `RES-xx`）→ `shots[].layers[]` 各一筆（含 `in`/`out`）。

## 工人鏈

```bash
# 解析／校驗／從 memo 抽 JSON
OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_storyboard_compose_intake.py \
  --slug <產品ID> --validate

# 下載 commons → visual_refs + 本集 storyboard_refs；回寫 local_ref
OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_storyboard_compose_intake.py \
  --slug <產品ID> --intake

# 舊稿無 JSON：粗轉一版（仍須人眼補 effect）
OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_storyboard_compose_intake.py \
  --slug <產品ID> --bootstrap-from-memo

# 鏡內合成試剪（審片正本）
OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py \
  --run goods/week/<slug> --preview-sec 34 --compose-overlays
# → deliver/storyboard_compose_preview_34s.mp4

# 逐鏡成片（審核）→ 合併上載版
OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py \
  --run goods/week/<slug> --render-shots
# 審 deliver/storyboard_shots/shot_NN.mp4 後：
OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py \
  --run goods/week/<slug> --merge-shots
```
```

### ops/template/WEEK/prompts/白名單prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/白名單prompt.md｜廢 TOP10｜2026-12-04｜豪門宮鬥軸 -->
# 主角門檻（廢 top10 JSON 硬閘）

**廢（2026-12-04）：** `TOP10_PERSON_ALLOW.json` **不再**當選題硬閘；檔可留作歷史參考，**禁**「不在名單＝SKIP」。

**聽眾正本：** **八卦中產**（見 `快訊產品通路prompt.md` P00、`寫文稿prompt.md`）。

## 審美疲勞（硬）

- **`TOPIC_PERSON_DEPRIORITIZE.json`**：疲勞人名（含黃仁勳）＋ **`topic_axes_not_daily`**（AI 算力等非每日軸）→ auto **SKIP**；例外 **LOCK／點名**。

## 題材硬軸（硬）

- **優先：** **帝王／豪門家族宮鬥戲**——繼承凍結、五子席、信託、親屬卡位、表面體面底下的防兒防女算計；須 **階段閘**（見 `選題prompt.md`）。
- **次選：** 其他頂級大亨 **階段性結果**（仍須 ①–④⑥＋可掛肖像）；**禁**冷門臉、禁投機吸血鬼主鉤（見 `topic_auto_gate` 弱題規則）。

## register／K01／auto 共通

- **`portrait.library_slug`：** 須 **真實可掛庫**＋**④已有肖像**（或本輪 OpenArt 補頭）；**禁**空 slug／臆造人。
- **auto 可鎖：** 過 **①–④⑥**＋階段閘＋近 **72h** 可驗證新事實（見 `選題prompt.md`）；無合格階段 → **SKIP／失敗停**（禁硬塞填槽）。
- **人工選題：** 候選 **寧可 0～3，禁湊滿 5 槽**。
- **降權實驗（須人點名）：** 管家型 CEO 等 **至多 1** 題；禁 ★1／#1 建議。

## 工人

- `topic_auto_gate.py`：校 **gate_check**、投機主鉤、**vs public**；**不**再校 top10。
- 選題全文：`選題prompt.md`。
```

### ops/template/WEEK/prompts/選題prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/選題prompt.md｜匯報規格｜sync｜2026-12-04 廢TOP10｜豪門宮鬥｜八卦中產 -->
# 選題

# PROMPT｜匯報｜P01 選題

前置：已讀 **P00**（聽眾＝**八卦中產**）。本階產出鎖題表，**不寫口播正文**。

**外 AI：** 手動＝`00_手動工序索引.md` 貼本分檔；bundle **選配**（`export/manual_ai/<slug>/K01_bundle.md`）。禁整包 `COMPOSED_FULL`。

## 題材（硬｜2026-12-04）

- **廢 top10 白名單硬閘**（`TOP10_PERSON_ALLOW.json` 不作 SKIP 依據）。
- **主軸：** **帝王／豪門家族宮鬥戲**（繼承、五子席、信託凍結、親屬對撞）＋可命名的 **階段性結果**；例：LVMH 阿爾諾延任與子女接班卡位。
- **出片條件：** 該主角／家族有一個可命名的 **階段收束** 才鎖題。例：董事會裁示、繼承協議落地、辭職—復職落槌、處分／和解落地…（須「本階段起點—收束點」）。
- **時間框：** 敘事可跨週；**瓶頸＝階段收束**，≠「最近一週日程密度」。
- **無結果：** 掃過仍無合格豪門軸或階段 → **停（SKIP）**；禁硬湊長片、禁流水帳。

## 題材偏向（硬）

- **最愛：** 頂級豪門 **表面體面、底下防親生兒女如防賊** 的人性博弈（體面詞；禁小報髒字當大標，見禁詞）。
- 同輪「宮鬥裂縫→公開治理／繼承結果」且過階段閘 → **優於**純財報／純股價／純科技產品發表。
- **AI 算力／晶片／軌道算力：不是每日必須品**——頭條天天有也不必跟；**無**可命名階段收束 → **SKIP**（算力最多當豪門題背景一句）。
- 非豪門題仍可鎖（須階段閘＋①–④⑥）；**禁**為湊八卦硬寫未公開私密。
- **人手 LOCK（硬）：** `topic/CURRENT.md` 或 chat **LOCK** → 採納該題；自動排序不覆蓋；仍須階段閘＋可掛 `library_slug`。
- 成品標題可體面雙拍權力對撞（見 `發佈prompt.md`）。

## 階段閘（硬）

| 合格 | 不合格（禁當主刀） |
|---|---|
| 已公開的定案、恢復職務、交易完成、表決結果、處分／和解落地 | 僅「將出席聽證」「調查中」「據傳」「股價漲跌」 |
| 主線＝**一個階段**＋帶走 1～2 件 | 按日五記流水、七日曆填滿 |
| 下階可一句「另篇再報」 | 把未發生聽證當 climax |

- 開鎖前自問：**若觀眾只記一件事，本階段「結果」是什麼？** 答不出 → SKIP。

## 行業

- **廢**科技／金融強制輪播、防「同一科技臉」配額。
- 行業標籤可填、不作硬閘；跟 **豪門軸＋階段閘** 即可。

## 對 public 比刀（硬｜蓋過「同臉可再做」）

- **窗 72 小時：** 同人 `library_slug` 若近 **72h** 內 **YouTube public** 且標題／關鍵軸重疊 → **硬排除**。
- 僅 public 計入；工人 `topic_vs_public.py`。
- 比刀禁整檔讀 `WEEK_CATALOG.json`。

## 審美疲勞（硬｜2026-12-04｜PM）

- **黃仁勳**｜`jensen-huang`：**預設禁選**（auto **SKIP**；人工掃候選 **不列**）。
- 正本：`ops/template/WEEK/TOPIC_PERSON_DEPRIORITIZE.json`（換人＝人手改 JSON）。
- **例外：** 你本則 chat **明確點名**再做黃仁勳｜`topic/CURRENT.md` **LOCK** 寫定他｜`FORCE_PERSON=黃仁勳`。
- 同型：**禁**再鎖純 AI 算力／晶片股價稿當主軸；有豪門階段題時 **優先別臉**。

## 非每日必報軸（硬｜2026-12-04｜PM）

- **AI 算力、GPU、晶片產能、軌道／太空資料中心** 等：**禁**當「每天非得做一集」的預設跟進題。
- 關鍵字表：`TOPIC_PERSON_DEPRIORITIZE.json` → `topic_axes_not_daily`（與疲勞人名同檔）。
- **可報唯一條件：** 算力線 **次要**；主刀＝**階段已收束**的治理／繼承／宮鬥／監管定案（例：辭復職、信託表決——算力只作場景）。
- **禁**「今天又漲 GPU／又批衛星」當全片主幹；**禁**用算力熱度替無結果日硬填槽。

## 候選來源

公開新聞／監管披露／財報／頻道近作。**階段收束＞熱度**；**豪門宮鬥軸優先**；**跳過疲勞名單**。

## topic/CURRENT.md 產出版型（硬｜外 AI／WEEK_FULL）

**檔首一行＋英文冒號條列**（與 `product_template/topic/CURRENT.md` 同型；匯入 **原文落庫**，禁工人改表格）：

```markdown
# 選題｜<產品ID>
- **主角:** 中英文名（公司／家族）｜`library_slug`
- **studio_title:** 〔中文名〕〔英文名〕｜權力衝突短標｜國際視野匯報
- **階段名稱:** …
- **階段起訖:** 起點 — **收束日**
- **主線一句:** …
- **帶走候選:**
  - 一、…
  - 二、…
- **行業標籤:** …
- **階段要點清單:**
  - …（3～5 條）
- **gate:** ①～④⑥ 自檢一行
```

- `studio_title` 體面雙拍見 `發佈prompt.md`（例：阿爾諾 Arnault｜九十五歲與五子席｜國際視野匯報）。

## 鎖題產出欄位

| 欄位 | 說明 |
|---|---|
| 主角 | 中英文名＋公司／家族｜`library_slug` |
| **階段名稱** | 短標題式 |
| **階段起訖** | 可跨週；標收束日 |
| 主線一句 | 本階段亮與收束（成品禁「刀」字） |
| 帶走候選 | 1～2 件（與片尾一致） |
| 行業標籤 | 可填 |
| **階段要點清單** | 3～5 條因果鏈 |
| gate | ①②③④⑥ 自檢一行 |

## 人物門檻（後台自檢，勿唸進成片）

| 代號 | 含義 |
|---|---|
| ① | 帝國席（CEO／創辦人／家族掌門面孔） |
| ② | 路人日常離不開其產品／服務（豪門題可改：消費符號／品牌帝國） |
| ③ | 華語熟臉（少科普即懂誰＋哪家） |
| ④ | 已有可用肖像 |
| ⑥ | 創辦人／家族敘事空間足（降權實驗須人點名） |

- 候選 **寧可 0～3，禁湊滿 5 槽**。
- 降權實驗：**至多 1 人**；禁 ★1／#1。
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
<!-- 正本：ops/template/WEEK/prompts/寫文稿prompt.md｜匯報規格｜sync｜2026-12-04 八卦中產 -->
# 寫文稿

# PROMPT｜匯報｜P02 寫稿

前置：**P01 已鎖題**（含階段名稱／階段要點）。本階產出 `narration_*.txt`。禁詞見 **P03**（寫完必掃）。

**外 AI：** 手動＝貼本檔＋`禁詞prompt.md`；bundle **選配**（`manual_ai/K03_bundle.md`）。見 `00_手動工序索引.md`。

## 立場

- ＝聽眾／**八卦中產的你**，幫「你」理**這位豪門主角本階段告一段落的一章**。
- 成品少用「夾報」自稱。

## 口吻｜八卦中產

- **聽眾＝八卦中產：** 有消費力與基本商業常識；不愛枯燥財經課；最愛「頂級豪門表面體面、私底下防親生兒女如防賊」的人性博弈與宮鬥細節（仍用體面詞，禁小報髒字進口播）。
- 冷靜、短句、像熟人幫你念備忘；少同情、不煽情、不神化、不宣判。
- **大眾白話：** 專名首次白話「做什麼的／跟你荷包哪有關」。
- **說詳細：** 本階段「誰讓步、誰被晾著、信託／表決怎麼卡位→跟你消費與新聞哪裡有關」；**禁**逐日標題串。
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

- 稿首註解：`匯報｜主角｜階段名段名｜聽眾＝八卦中產｜目標時長｜橫板長片`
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

**匯報內容規格對齊：** `ops/template/WEEK/export/migration_prompts/P03_禁詞與口播禁忌.md`（`flash_week_spec_sync.py` 鏡像；**不**覆寫本檔；衝突以 **BANNED_WORDS** 為準）。

**本產品掛點摘要：**
- 口播禁套話、收尾、問句 → §E；IR／法庭堆砌 → §F；收束 → §G
- Studio【標題】、封面大標 Neg → §D；說明欄禁外洩產線話術 → §I
- 標題圈「一週」禁、內文不禁 → §H（`.cursor/rules/no-yizhou-brand.mdc`）；對外系列＝`名｜國際視野匯報`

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
<!-- 正本：ops/template/WEEK/prompts/備公開資源prompt.md｜備公開資源 K05｜2026-12-03｜分鏡 URI 銜接 -->
# 備公開資源 K05

**【3a｜匯報備公開資源 K05｜免費】**（文稿／分鏡前或並行）
- 工人：`flash_prepare_public.py` — 掛庫、庫頭複製、品牌／說明契約
- **資源大臣｜免費：** Wiki／Commons、庫頭下載、（本段不涉）Edge TTS／ffmpeg／SMTP
- **不** OpenArt／Cursor、**不**入隊；製作類新人頭 → **3b**

## 與 P05 分鏡銜接（硬｜2026-12-03）

- **目的：** 分鏡生圖／後製拆層時有 **可驗證直連 URI**，勿只靠文字描述。
- **寫回：** 每鏡 `storyboard_memo_v14.md` 的 **`公開資源 URI`** 與 **`AI 視覺生成 Prompt`**（見 `分鏡prompt.md`）。
- **來源優先：** 本機 K05 工人產物 → 庫頭／`assets/` 既有檔 → Commons `Special:FilePath/…`／MediaWiki API **HTTPS 直連**。
- **禁** 假鏈、熱鏈盜圖、無授權圖床；缺資源 → 該鏡標 `待 K05`，勿瞎填。
- **庫編號（硬）：** 下載／掛庫後登 **`resources/RES-NNNNNN/`**（六位｜`META.template.md`）；集內分鏡仍用 **`RES-01`…**；`resources_sync_goods.py` 抄本集集＋寫 compose `lib_id`。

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
- **禁**匯報備資源／`week_*`／寫入 `WEEK_CATALOG`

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
<!-- 正本：ops/template/WEEK/prompts/錄音prompt.md｜匯報規格｜sync -->
# 錄音 M01

- **快訊錄音（匯報規格）：** 文稿 → `tts_chunks.py` → **曉伊 `zh-CN-XiaoyiNeural`** → mp3；驗收 **＞180s**（否則回 P02 加厚）。

# PROMPT｜匯報｜P04 TTS 與歌詞字幕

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
<!-- 正本：ops/template/WEEK/prompts/short畫面佈局prompt.md｜匯報規格｜2026-12-05｜16:9 滿幅實底與 ffmpeg 圖層1 同色 -->
# 橫板備忘卡佈局 M10

# PROMPT｜匯報｜P05 畫面備忘卡（v14）

前置：**P04 試聽過關**。橫板 **1920×1080**；禁豎版短影音佈局混用。

## 總則

- 成片時長＝口播（＞180s）。
- 臉＝主角圓頭＋相關人 icon（新人頭須先入庫再重用）。
- 視覺類型：**橫板影片資訊層**（頂欄＋中章內容＋底欄歌詞日曆）。
- **全部畫面禁外框（硬｜2026-12-01）：** 禁金／白／彩邊、矩形描邊、相框、賀卡框、卡片邊線、螢幕框、UI 金線；滿幅內容＋底色，**無邊框裝飾**。

## 版面骨架（成片合成｜≠ OpenArt 靜幀）

| 區塊 | 規格 |
|---|---|
| **頂欄** | 成片層：主角小圓頭＋「〔名〕｜國際視野匯報」（禁「的一週」）；**靜幀可不畫頂欄** |
| **中卡** | 開場章 → **階段段落章**（3～4 段）→ **結尾章**；關鍵段可字重／淡底強調（**禁任何外框線**） |
| **章內容** | **圖表＋可讀繁中（硬｜取消禁字）**：短標題＋①②③ 要點＋圖表／數字錨；禁抽象無字空圖；套話長文仍少用 |
| **靜幀輸出（硬｜2026-12-04）** | **16:9（1920×1080）滿幅實底 `#F6F3EC`**（與 ffmpeg **圖層 1** 同色；OpenArt 主資訊圖＝實底畫布）；主視覺偏上與中部、**底欄留白給 ASS 歌詞**（歌詞仍只疊在成片）；**圖層 2**＝`SHOT-NN-PLATE`（若需）＋`RES-xx` 透明疊加；**禁**透明 PNG 主盤／RGB 鏤空／棋盤格 |
| **結尾兩件** | 左右大區純文案意向；①② **禁 icon**；**禁描邊外框** |
| **結尾標題字** | 「結尾｜帶走這兩件」（禁「刺」「收束」當大標） |
| **底欄（成片）** | **歌詞一行＝ASS（P04）**＋可選階段進度格；**禁畫進 OpenArt 靜幀** |
| **進度格** | 標階段名（例「空窗｜定錨｜帶走」）；**禁** 7 日曆按日亮燈 |

## Icon 規則

- 只放本段點到的人／品牌；無命中 → **主角頭像**。
- **禁一切外框線／描邊矩形**；內容勿貼螢幕邊。
- **歌詞＝合成層（硬）：** AI 靜幀 **禁**預留歌詞色帶／底欄空白／進度格；勿用「給歌詞留白」壓縮中卡。

## 時軸

- 章切換＝語音時間＋講稿 `|毫秒` 停頓。
- 歌詞翻頁＝同一句子內分頁時長（字數權重）。

## 資產

- 付費新頭像：記帳；同人 **只重用庫**。
- **公開資源：** 分鏡 Prompt 可嵌入 Commons／Wiki **直連 URI**（見 `分鏡prompt.md`）；後製拆層對位。

- **工人（橫板）：** `package_episode` → `make_yt_video --lyrics`（**禁 `--vertical`**）或 run 內 `render_preview_memo.py`（備忘卡 v14；待每集腳本）。
- **參考：** `preview_memo_v14_full.mp4`｜`week_lyric_display.py`｜`keep_markup.py`
```

### ops/template/WEEK/prompts/歌詞prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/歌詞prompt.md｜匯報規格｜sync -->
# 歌詞

# PROMPT｜匯報｜P04 TTS 與歌詞字幕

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
- **每行字數（硬｜2026-12-02）：** 橫板預設 **約 18 字**（舊 12＋6）；`WEEK_LYRIC_WRAP_MAX` 可覆寫。
- 長句：**按寬度分頁**；每頁時長按字數比例切。
- 切頁時間＝TTS 時間軸（含 `|毫秒`）。

## 音畫同步

- 中卡換章 ＝ 語音段落邊界 ＋ 停頓表。
- 漏寫停頓 → 視為製片 bug，先補稿再合成。

- **匯報底欄（硬）：** 寬屏 **單行** 歌詞；約 **18 字／行**；字大留白；長句按寬度分頁；時軸＝TTS＋`|毫秒`。
- **工人：** `week_memo_video.write_ass_week`｜`week_lyric_display.py`｜`keep_markup.py`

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
<!-- 正本：ops/template/WEEK/prompts/short封面佈局prompt.md｜匯報規格｜sync -->
# 匯報封面 M03

# PROMPT｜匯報｜P06 封面

產出：`week_thumb.jpg`｜**1280×720** 橫幅（動態牆可讀）。

## 禁

- **禁**用成片 hero 幀／結尾備忘幀（雙欄＋日曆＋歌詞＝縮圖醜）。
- **禁**標題「××的一週」（掃 **P03 §H**）。

## 版面

- **左：** 大圓頭（金圈），重用主角庫圖。
- **右：** 眉字「匯報」＋大標 **雙拍**（`〔名〕｜衝突短標｜國際視野匯報` 或縮一行權力對撞句；與 Studio【標題】同軸）。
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
<!-- 正本：ops/template/WEEK/prompts/發佈prompt.md｜匯報規格｜sync -->
# 發佈 M02

# PROMPT｜匯報｜P07 上架說明與發布

產出：`week_yt_title_desc.txt`；【標題】／【說明】／【標籤】。

## 預設

- **private** 上載 → 人眼確認 → 再改 public（若批准）。
- 播放清單自動維護：**不做**（若要 playlist＝平台手動）。
- 允許 **只改說明**（不傳片）。

## 【標題】

- **體面雙拍升級（硬｜2026-12-04）：** `〔中文名〕〔英文名〕｜權力衝突短標｜國際視野匯報`  
  例：`阿爾諾 Arnault｜九十五歲與五子席｜國際視野匯報`（突出繼承對撞；仍掃 P03 Neg／禁「的一週」）。
- 簡式可退：`〔中文名〕｜國際視野匯報`（雙拍細節放說明首段）。

## 【說明】必寫滿（禁一句空殼）

1. **鉤子：** 全名＋公司＋本週母題雙拍（體面；禁 Neg 揭穿衣；禁方法名 P03-A）。
2. **本週公開日程** 條列 **≥5**（月日＋關鍵詞；對齊 P01 密度）。
3. **帶走兩件**（與片尾一致）。
4. **系列＋ CTA：** `系列：國際視野｜匯報長片` ＋ `想追同線大亨公開日程 → 訂閱頻道`（禁「名人一週」）。
5. **免責：** `非投資建議｜非判決｜只整理公開報導與公開口徑`
6. **Hashtag：** `#中文名 #英文名 #公司 #事件詞 #匯報 #國際視野` ＋逗號標籤列

**對外禁寫：** 內部工序名、試聽秒數、多棱鏡等底牌（P03）。

## 上線順序建議

試聽＞180s → 預覽人眼過 → private 上載 → 封面 P06 → Studio 確認 → public？

## 改版檢查清單（下架後再發）

1. P03 **§H** 標題／封面／說明系列行。
2. 封面＝雙拍或 `名｜國際視野匯報`。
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

你做「快訊」（clone 宿主｜**設計規格＝匯報** 橫板長片 **＞180s**）。
本檔＝**選題＋寫稿＋出產**門牌索引（分檔正本＝`prompts/`｜同步 `flash_week_spec_sync.py`）。
路徑仍 `goods/week/`、`WEEK_CATALOG`；對外 `名｜國際視野匯報`；預設 **private**。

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
| `prompts/分鏡prompt.md` | **P05 分鏡正文**（中文 Prompt｜禁外框） |
| `prompts/白名單prompt.md` | K01 主角門檻（廢 top10） |
| `prompts/選題prompt.md` | 匯報選題 K01（豪門宮鬥軸） |
| `prompts/選題過prompt.md` | 快訊選題過 K02 |
| `prompts/寫文稿prompt.md` | 快訊寫文稿 K03 |
| `prompts/禁詞prompt.md` | 掛 `BANNED_WORDS.md` |
| `prompts/文稿過prompt.md` | 快訊文稿過 K04 |
| `prompts/備公開資源prompt.md` | 快訊備公開資源 K05 |
| `prompts/AI頭像製作prompt.md` | 快訊備自製資源 K06 |
| `prompts/讀音分割prompt.md` | M01 前｜`tts_chunks` |
| `prompts/錄音prompt.md` | 快訊錄音 M01 |
| `prompts/short畫面佈局prompt.md` | 匯報備忘卡 M10（橫板） |
| `prompts/歌詞prompt.md` | ASS／字幕 |
| `prompts/成片過prompt.md` | 快訊成片過 K07 |
| `prompts/short封面佈局prompt.md` | 匯報封面 M03（1280×720） |
| `prompts/發佈prompt.md` | 快訊發佈 M02 |
| `prompts/清單營運prompt.md` | M04–M07／通知 |


詳 `docs/PRODUCT_SHEET.md`「快訊產品（O25）」｜列表正本 `ops/template/WEEK/reports/LIFECYCLE.html`。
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
| Studio【標題】、縮圖大標、播放清單名、系列名、說明欄「系列：」行主力、標籤當主標 | `××｜國際視野匯報`／`名｜雙拍`；Shorts＝`××｜國際視野快訊`＋Podcast |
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
