# WEEK 全流程外 AI 包｜FULL｜K00（開產品前）
生成：2026-12-18 18:20 CST
## 怎麼用

1. 上傳本檔至 **Google AI**（或分段貼入）。
2. 依【任務】一次跑選題→寫稿→分鏡（或分輪對話）。
3. **交件＝僅 WEEK_FULL 總包**（細節見下文 **`ops/template/WEEK/prompts/GoogleAI模擬產線prompt.md`**｜已嵌入本包）：
   - 合併後 **單一** `WEEK_FULL_<產品ID>——<短標>.md`（可四段貼上合併｜見 runbook）
   - 本機 week Maker【導入】或 `flash_week_full_unpack.py --file … --import`（自動拆檔＋assemble＋sync）
4. 尚未有產品ID：先本機 `flash_open_product.py` 再匯入（總包內舊 slug 可被工人改寫至新 ID）。

## 全流程須寫入（總包內 `## FILE:` 段｜非實體目錄樹）
- goods/week/<產品ID>/topic/CURRENT.md
- goods/week/<產品ID>/audio/narration_v2_hormone.txt
- goods/week/<產品ID>/out_source/shot_pieces/_memo_header.md（P05）
- goods/week/<產品ID>/out_source/shot_pieces/shot_NN/{narration,memo,compose,res}（P05 正路｜每鏡自洽小片）
- goods/week/<產品ID>/deliver/week_yt_title_desc.txt（建議）

## 任務（開場殼）

```
你是 Worldlens OUT「匯報」產線代理（uid=week｜橫板＞180s｜豪門宮鬥軸｜聽眾＝八卦中產｜僅階段性結果才出片）。

本包＝WEEK 全規範正文（選題→寫稿→分鏡→標題說明）；模擬本機 K01→K03→P05 全流程文字產出。

【開場｜P05】YouTube＝combine of shots；**one shot = one self-contained small movie**；交每鏡四件，禁只交整本 memo／compose／narration。

硬規則：
1. 產品ID＝`<產品ID（K00 配號後替換）>`（固定；開產品後不可改）。
2. **交件＝一個合併總包**（見「產出格式｜WEEK_FULL」＋**四段貼上**）：檔名 `WEEK_FULL_<產品ID>——<studio短標>.md`；內 `## FILE:` 多段。**禁** `goods/week/…` 實體樹。Gemini 顯示不全 → 出 4 part 標記段，人手 1→4 貼成單檔再導入。總包須含：
   - topic/CURRENT.md（**`# 選題｜` 條列**｜見 `選題prompt` 產出版型）｜audio/narration_v2_hormone.txt
   - out_source/shot_pieces/_memo_header.md
   - out_source/shot_pieces/shot_NN/ 四件（P05 正路）→ 本機匯入後 assemble
   - deliver/week_yt_title_desc.txt（建議）；openart＝split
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
讀 runs/HANDOFF.md｜本收口 FULL與選題（2026-12-13_2339）。
chatlogs/2026-12-13_2339_FULL與選題.md｜thinkings/2026-12-13_2339_FULL與選題.md
分支 cursor/tts-lyrics-keep-markup｜MBP+Mini git **d1773e5**（FULL bundle 含產出格式 B）
Mini：/Users/llm/worldlens_week｜stash pre-pull-20261213｜Maker http://192.168.50.174:9038/week/LIFECYCLE.html
6049c8：無頭選題失敗＝Cursor 週池滿（非 MISS_KEY）｜topic 未寫
下一動：6049c8 選題（Vertex／備用 key／手寫）｜O25 可選 tail DONE_ERROR｜PR→g02-workspace-versioning
```

## 本 chat｜收口（FULL與選題｜2026-12-13 23:39）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-13_2339_FULL與選題.md` |
| **策略** | `thinkings/2026-12-13_2339_FULL與選題.md` |
| **落地** | FULL 嵌 GoogleAI A/B｜**d1773e5** push｜Mini stash+pull+重印 LIFECYCLE |
| **阻擋** | `6049c8` cursor_sdk 選題｜`Weekly usage limit reached` |

**下一動：** 換 factory key 或 Vertex topic；handoff 三路徑已寫。

## 本 chat｜收口（上載史UI｜2026-12-13 22:30）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-13_2230_上載史UI.md` |
| **策略** | `thinkings/2026-12-13_2230_上載史UI.md` |
| **落地** | Maker 上載史 chip＋workshop 表｜**cc5ab24**｜Mini stash+pull+重印 |
| **口徑** | 展示讀 goods；多 id 已刪+public 同屏 |

**下一動：** PB 刪片；G01；worldlens.link；PR。

## 本 chat｜收口（YT同步口徑｜2026-12-13 22:10）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-13_2210_YT同步口徑.md` |
| **策略** | `thinkings/2026-12-13_2210_YT同步口徑.md` |
| **落地** | `flash_yt_records_to_goods.py` goods-only scope｜git **823b708**｜Mini pull+重印 LIFECYCLE |

（僅前 48 行；共 2331 行）

```

## WEEK 規範與 prompt 全文（PROMPT_MANIFEST 聯集｜每檔一次）

### ops/template/WEEK/prompts/00_手動工序索引.md

```
<!-- 正本：ops/template/WEEK/prompts/00_手動工序索引.md｜手改優先｜2026-12-09 Plan B -->
# WEEK 手動工序索引（正路）

**原則（硬）：**

1. **每道工序＝獨立 `*prompt.md`**，直接編輯即可；**不依賴** Cursor、SDK、bundle 工人。
2. **`ops/template/WEEK/export/manual_ai/<slug>/*_bundle.md`** ＝**選配中間產物**（template 內整合 `prompts/`＋本集現況；與分散上傳分檔**等價**）；產不出 bundle 照常手貼分檔。
3. **禁**把 `COMPOSED_FULL`／整包 `prompts/` 當唯一入口（易卡 token、難手改）。
4. **可**在 Google AI **上傳整包 `prompts/`** 模擬完整產線、產出**同路徑**檔文再匯入——見 `GoogleAI模擬產線prompt.md`（與 bundle 無關）。
5. **Plan B（硬｜必留）：** K00 開產品後＝完整骨架；**可手替全部** topic／narration／memo／compose／plate／mp3／mp4；**①口播｜M01**（TTS）與 **③錄像｜M10**（ffmpeg／capcut worker）**不依賴寫作 AI**；亦可 CapCut 手剪 `yt_upload.mp4` 後再上載。

---

## Plan B｜K00 後純手工（可跳過寫作 AI）

| 步 | 做什麼 | 路徑／口令 |
|---|---|---|
| 0 | **開產品** | Maker **K00** → `goods/week/<slug>/`（clone `product_template`） |
| 1 | 手替選題 | `topic/CURRENT.md` |
| 2 | 手替講稿 | `audio/narration_v2_hormone.txt` |
| 3 | 手替分鏡 | `deliver/storyboard_memo_v14.md`＋`storyboard_compose.v1.json` **或** `deliver/shot_pieces/shot_NN/{memo.md,compose.json}` |
| 4 | 手替畫面 | `deliver/shot_pieces/shot_NN/plate.png`（可跳過 L38） |
| 5 | **①口播｜M01** | Maker 逐鏡／全鏡 TTS＝`week_shot_audio_worker`；**或手丟** `shot_NN/audio.mp3` |
| 6 | **③錄像｜M10** | Maker 逐鏡／全鏡＝`week_capcut_worker`；**或手丟** `shot_NN/shot.mp4` → **併成YT成片** |
| 7 | **CapCut 手剪（可）** | 用 CapCut／他軟改 `deliver/yt_upload.mp4` → **蓋回同路徑** → 再 **M02 發佈**（上次用法） |
| 8 | 發佈 | Maker 發佈／`run_episode --upload-only` |

**禁誤解：** Plan B ≠ 廢 AI；＝**AI 全線掛了／太貴時仍能出片**。未 public 前手替自由；已 public 上片才鎖覆寫。

O25 代號 **H00**＝本表彈層說明。

---

## 工序 → 手貼檔（最少集）→ 產出

| 序 | 工序 | 口令／階 | **手動貼給外 AI 的檔**（依序） | 寫回本機路徑 |
|---|---|---|---|---|
| 0 | 共通 | — | `快訊產品通路prompt.md`（P00） | （腦內／備忘） |
| 0b | **開產品·外AI** | **K00 FULL** | 上傳 **`export/WEEK_FULL_bundle.md`**（`flash_manual_ai_bundle.py --slug _open_product_ --step FULL --write`；正文＝`PROMPT_MANIFEST` 全文）｜**廢** `manual_ai/<slug>/FULL_bundle.md` | 見 `GoogleAI模擬產線prompt.md` 匯入 |
| 1 | 選題 | **L01**／**L11** 外AI | `白名單prompt.md`（主角門檻｜廢top10）→ `選題prompt.md`（豪門宮鬥軸）｜bundle＝`匯報外AI選題` | `goods/week/<slug>/topic/CURRENT.md` |
| 2 | 寫稿 | **L03**／**L13** 外AI | `寫文稿prompt.md` → `禁詞prompt.md`｜bundle＝`匯報外AI寫稿` | `goods/week/<slug>/audio/narration_v2_hormone.txt` |
| 3 | 分鏡 | **L35** `匯報分鏡` | `P05_分鏡外AI告示.md` → `分鏡外AI再製prompt.md` → `分鏡prompt.md` → `分鏡memo寫作規範.md` → `short畫面佈局prompt.md` → `分鏡合成機械軸.md`｜或 `--step P05` | `out_source/shot_pieces/`（正路）／組回 `storyboard_memo_v14.md` |
| 3b | 頭像 | **選配｜非必** | 匯報長片**不要求**肖像／top10；K06 僅人手想補頭時 | （可無 `portrait.jpg`） |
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

### ops/template/WEEK/prompts/GoogleAI模擬產線prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/GoogleAI模擬產線prompt.md｜外平台＝本系統鏡像｜2026-12-18 WEEK_FULL 僅單檔交件 -->
# Google AI｜模擬 WEEK 產線（同路徑匯入）

## 用途（與昨晚流程對齊）

在 **Google AI（Gemini）** 一次帶齊匯報規範後，由模型扮演本 OUT 的 **選題 → 寫稿 →（可選）分鏡 → 標題說明**；  
**交件只須一個下載檔** `WEEK_FULL_<產品ID>….md`；本機 **拆檔工人** 會從總包內 `## FILE:` 段還原全部部件至 `goods/week/<slug>/`，**無需**你建 `goods/week/…` 目錄樹。

**三種餵法（擇一）：**

| 方式 | 適合 | 依賴 |
|---|---|---|
| **A｜全檔模擬（昨晚）** | 要在 Gemini 內連做 K01→K03→P05 | 上傳／貼 `prompts/` 全集 + P00 + BANNED 摘要 |
| **B｜手動分檔** | 省 token、好改規則 | `00_手動工序索引.md` 表，一階一貼 |
| **C｜bundle 選配** | 本機已產 bundle | 只貼 `export/manual_ai/<slug>/K01_bundle.md` 等（≈ A 的單檔版） |

## 給 Gemini 的開場殼（複製貼上）

```
你是 Worldlens OUT「匯報」產線代理（uid=week｜橫板 16:9 ＞180s｜豪門宮鬥軸｜聽眾＝八卦中產｜僅階段性結果才出片）。

硬規則：
1. **全流程文字交件＝一個合併後的總包**（見「產出格式｜WEEK_FULL」＋「四段貼上」）。建議檔名：`WEEK_FULL_<產品ID>——<studio短標>.md`（例：`…664243——具光謨｜長子家法與養母訴訟｜國際視野匯報.md`）。**禁** zip／`goods/week/…` 實體目錄樹；部件只在總包內 `## FILE:` 段。
2. 總包須含：選題（CURRENT）、全文講稿、P05（**正路**＝`shot_pieces/shot_NN/` 四件＋`_memo_header.md`；**禁**只交整本 memo 無件包）。
3. 禁止改產品ID（我給的 slug 與總包內路徑頭須一致；本機 K00 若配新號，匯入工人會改寫正文路徑）。
4. 選題／文稿／分鏡＝階段章；禁止按日七鏡週記。
5. 無階段性結果 → 回覆 SKIP 與原因，勿硬寫稿。
6. 我附上的 prompt 分檔優先於你自創規則。
7. 選題偏向：**帝王豪門宮鬥戲**（階段閘必過；**廢 top10**）；**比刀窗 72h public**；**廢強制行業打散**。
8. 分鏡「AI 視覺生成 Prompt」**必須中文**；**全部畫面禁外框**（見 `分鏡prompt`／`short畫面佈局`）。
9. P05＝**分鏡獨立製作→審各鏡→才合併**；圖層2／JSON＝**本鏡 0:00**；禁 `global_in`／`duration_sec`（見 bundle 內 `P05_分鏡外AI告示`）。

本輪產品ID=<貼我給的 slug>
本輪工序=<K01|K03|P05|K01+K03|全流程文字>
```

## 建議上傳包（A｜全檔模擬）

**必帶（可 zip `ops/template/WEEK/prompts/`）：**

- `00_手動工序索引.md`｜`快訊產品通路prompt.md`｜`白名單prompt.md`｜`選題prompt.md`
- `寫文稿prompt.md`｜`禁詞prompt.md`｜`分鏡prompt.md`｜`short畫面佈局prompt.md`｜`發佈prompt.md`
- 本集：`goods/week/<slug>/topic/CURRENT.md`（若有）

**建議附（不必全文）：**

- `ops/system/docs/BANNED_WORDS.md`（可只上傳 §E–G）

**可省略（省容量）：** `COMPOSED_FULL`、整份 `PRODUCT_SHEET`、`runs/*`、工人腳本文。

本機一鍵匯出鏡像目錄（選配）：

```bash
python3 ops/template/WEEK/flash_prompt_io.py --export-dir ops/template/WEEK/export/portable_prompts
```

把 `portable_prompts/` 丟進 Gemini 即 ≈昨晚「全 WEEK 文檔」（**廢**必帶 top10 JSON）。

---

## 產出格式｜WEEK_FULL（外 AI 全流程｜唯一交件）

**匯入本機前＝一個合併好的 Markdown 檔**（檔名須以 `WEEK_FULL_` 開頭、`.md` 結尾；可含中文短標）。  
檔內用 **`## FILE: \`goods/week/<產品ID>/…\``** 標記虛擬路徑；**不要在 Gemini／下載區建立真實 `goods/week/` 資料夾**。

### 介面受限｜四段輸出 → 人手合併（硬｜Gemini 長文）

若平台**無法一次顯示／下載整份長 md**，改 **連續 4 段** 輸出（仍屬同一總包；**禁**交 4 個獨立下載檔當最終交件）。每段首尾各一行標記（合併後刪除）：

`<!-- WEEK_FULL part N/4｜產品ID=<slug> -->`

| 段 | 內容（`## FILE:` 段） |
|---|---|
| **1/4** | 檔首 `# WEEK 全流程匯入總包｜…` → `topic/CURRENT.md` → `audio/narration_v2_hormone.txt`（講稿全文） |
| **2/4** | `shot_pieces/_memo_header.md` → `shot_01`～`shot_02` 各四件 |
| **3/4** | `shot_03`～`shot_04` 各四件 |
| **4/4** | `shot_05`～`shot_06` 各四件 → `deliver/week_yt_title_desc.txt` |

**人手合併：** 依 1→2→3→4 **原文順序貼成單一 `.md`**，刪除全部 `<!-- WEEK_FULL part … -->` 行，存檔後再導入。禁在段與段之間插說明文字破壞 fence。

每段格式：

```markdown
## FILE: `goods/week/<產品ID>/topic/CURRENT.md`

```markdown
（CURRENT 正文…）
```

## FILE: `goods/week/<產品ID>/audio/narration_v2_hormone.txt`

```text
（講稿全文…）
```

## FILE: `goods/week/<產品ID>/out_source/shot_pieces/_memo_header.md`
## FILE: `goods/week/<產品ID>/out_source/shot_pieces/shot_01/narration.txt`
## FILE: `goods/week/<產品ID>/out_source/shot_pieces/shot_01/memo.md`
## FILE: `goods/week/<產品ID>/out_source/shot_pieces/shot_01/compose.json`
## FILE: `goods/week/<產品ID>/out_source/shot_pieces/shot_01/res.md`
（鏡 02…N 同上四件）
## FILE: `goods/week/<產品ID>/deliver/week_yt_title_desc.txt`
```

- `compose.json` 段用 **\`\`\`json** fence**；講稿用 **\`\`\`text**。
- **禁** 只交 `shot_pieces` 無 `topic`／`audio`／標題說明；**禁** 總包內 slug 與任務產品ID 不一致不說明。
- 檔首可標 `# WEEK 全流程匯入總包｜<產品ID>`＋一句說明。
- **禁** 額外交 `storyboard_memo_v14.md` 整檔取代件包（除非本機明確要求 A2 相容路；預設全流程＝件包）。

### 外 AI 勿做（交件）

| 勿做 | 改做 |
|---|---|
| 下載 zip 含 `goods/week/<slug>/topic/…` 多檔 | 全部併入單一 `WEEK_FULL_….md` |
| 把 4 段當最終交件、不合併 | 合併成 **一個** `WEEK_FULL_….md` 再導入 |
| 多個獨立 `.md`／`.txt` 附件（非四段標記流程） | 改單檔總包或走四段合併 |
| 只交總包不寫 `## FILE:` 段 | 每部件一段，路徑照上表 |

## 匯回本機（人手｜導入）

1. 本機 **K00 開產品**（已有 `goods/week/<產品ID>/`）。
2. week Maker 該列 **【導入】→「選 WEEK_FULL 總包並導入」**（或終端 `flash_week_full_unpack.py --file <Downloads>/WEEK_FULL_….md --import`）。
3. 工人：**拆檔 → 寫 goods → assemble 分鏡 → sync 庫**；成功後進 **製片 workshop**。
4. 再跑本機：K05 資源／OpenArt 逐鏡／TTS／CapCut（Gemini 不做）。

> **本機進階（非外 AI）：** 分檔放 `out_source/` 仍可用 `flash_external_ai_import.py --dir …`；外 AI 全流程**不必**走此路。

## 與 bundle 的關係

- **全檔模擬（A）** ＝分散上傳 `prompts/`；**bundle（C）** ＝同一規範的單檔快照（**template `export/manual_ai/` 中間產物**，非 goods 部件）。
- 兩者 **等價擇一**；規則正本永遠是 `prompts/*.md`（改檔 → 重產 bundle 或重傳分檔）。

## 風險（記住兩條即可）

- 外 AI **不能**替你做 `flash_topic_register`／TTS／上載；路徑對齊只解決 **文案部件**。
- 貼太多舊版「一週五記」範例會帶偏 → 以 **2026-12-01 階段閘** 分檔為準。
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

- **餵法：** 上傳 **`export/WEEK_FULL_bundle.md`**（`--slug _open_product_ --step FULL --write`；含 `GoogleAI模擬產線prompt.md` 全文）或手貼 `prompts/` 分檔；**廢** `manual_ai/<slug>/FULL_bundle.md`。
- **外 AI 交件（硬）：** 合併後單檔 `WEEK_FULL_<slug>——<短標>.md`（內 `## FILE:`）；介面受限可 **4 part 貼上合併**（見 `GoogleAI模擬產線prompt.md`）。O25【導入】或 `flash_week_full_unpack --import`。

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
- **動畫友善（硬｜2026-12-09）：** ffmpeg **圖層 1**＝滿幅 `#F6F3EC`；OpenArt 主視覺 **同色滿幅實底**。**圖層 2 只准 `SHOT-NN-PLATE`**（禁 RES／URI 疊圖｜OpenArt 合不了外部資源）。

## 靜幀畫布（硬｜2026-12-04）

- **比例（硬）：** **橫板 16:9**＝**1920×1080**（YouTube 橫片安全區）；**廢** 1:1 滿幅中卡生圖。各鏡同一比例。
- **生圖＝畫布實底（硬）：** OpenArt 輸出 **滿幅實底 `#F6F3EC`／RGB(246,243,236)**（與 ffmpeg 圖層 1 同色）；**禁**透明／RGBA 鏤空／棋盤格／純白底。
- **構圖（硬｜寫進 Prompt 用白話，禁座標公式）：** 主視覺偏上與中部、底部留白給 ASS 歌詞；勿縮成小方塊置中。**禁**把 `x∈…`、`1920×1080 PNG`、解析度／檔名等**規格字畫進畫面**（模型會當正文繪出）。compose 落點 px 只寫在 **圖層 2／JSON**（見 `分鏡合成機械軸.md`），**不寫進** AI 視覺 Prompt。
- **雙時鐘（硬）：** 鏡標題 `（MM:SS – MM:SS）`＝**全片**錨點；**圖層 2** 與 compose JSON `layers[].in.at`＝**本鏡 `00:00` 起**（全片 `03:26`、本鏡自 `03:12`→圖層 2 寫 `00:14`）。「動畫節奏」可括註全片時間供編輯。
- **入庫／成片（硬）：** OpenArt → **`shot_pieces/…/plate.png`** 登 **`SHOT-NN-PLATE`**；ffmpeg **圖層 1**＝`#F6F3EC`；**圖層 2**＝**僅**盤 `in`/`out`＋**`x y w h`**（見 `分鏡合成機械軸.md`）。肖像／logo／圖表 → **畫進 Prompt／plate**。
- **盤落點（硬）：** JSON **必寫** `SHOT-NN-PLATE` 整數 `x y w h`；新稿預設 **`0 0 1920 1080`**。**禁** RES 層；**禁**缺 plate 因 portrait／slug 卡门。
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

> 扁平商業資訊圖元素（非抽象藝術、非無字 logo），16:9 橫板滿幅資訊圖，實底畫布色 #F6F3EC 奶油米（禁透明底、禁棋盤格、禁純白底）。主視覺偏上與中部、底部留白給字幕；勿縮成小方塊置中。字級硬規（必守）：標題超大粗體置頂；標題下三條要點字級加大（約標題六至七成）、禁細小字；圖表錨點與數字粗體大標；手機可讀。**上方居中超大標題「……」（必畫字）。標題下三條大字要點「①…」「②…」「③…」（必畫字）。**中部：（具體圖表＋每節點繁中大字標籤／數字，必畫字）。肖像／logo／角標若需要 → **直接畫進本圖**（禁另層 RES／URI 疊加）。低飽和海軍藍／霧金／鼠尾草。無描邊外框。繁中大字清晰可讀、資訊完整。Flat infographic on solid cream canvas #F6F3EC. Do NOT paint resolution, coordinates, or file-format text into the image.

## 每鏡欄位

```markdown
## 分鏡 N｜〔段名〕（00:00 – 00:xx）
- **對應講稿**：…
- **UI 版面配置與動畫拆層**：
  - **背景板**：`#F6F3EC`（ffmpeg｜非生圖）
  - **OpenArt 資源**：`SHOT-NN-PLATE`｜標題＋①②③＋主圖表（滿幅實底 `#F6F3EC`）
  - **圖層 2（進出背景板｜本鏡 0:00）**：`00:00` 起 ＋ **`SHOT-NN-PLATE`** ＋ `effect` ＋ **`x y w h`**（預設 `0 0 1920 1080`）
  - **動畫節奏建議**：與圖層 2 對齊…
  - **成片底欄**：…
- **AI 視覺生成 Prompt**：（套固定殼；16:9 滿幅實底 `#F6F3EC`；要畫的元素入畫；**禁**透明底；**禁** RES 疊層軸）
```

## 結尾鏡

- 「結尾｜帶走這兩件」；左右雙欄「01／02」；欄內寫入兩條帶走要旨（可讀短句｜大字）。

## compose 資源（硬｜2026-12-09｜plate-only）

| 層級 | 格式 | 用途 |
|------|------|------|
| **本集 compose** | `SHOT-NN-PLATE` | JSON `resources`／`layers[].rid` **唯一准許** |
| **肖像／logo** | 畫進 OpenArt Prompt | **禁** `RES-*`、禁 `storyboard_refs` 當合成輸入 |
| **掛庫（選）** | `library_slug` | 匯報長片＞180s｜**可不掛**｜主角不限 top10｜缺肖像 **不擋** |

## 機械軸（硬｜plate-only）

- **必交付：** `deliver/storyboard_compose.v1.json`（schema 見 `分鏡合成機械軸.md`）。
- **入出點／effect** 只認 JSON；每鏡 **一筆** `SHOT-NN-PLATE`。
- 工人：`flash_storyboard_compose_intake.py --validate`（自動剝 RES、對齊 slug）。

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

## 盤定位（硬｜plate-only｜2026-12-09）

- **畫布**：合成 **1920×1080**，原點 **左上 (0,0)**。
- **只准 `SHOT-NN-PLATE`**：每鏡圖層 2／JSON **一筆**；必給 **`x y w h`**；新稿預設 **`0 0 1920 1080`**。
- **禁 `RES-*`／URI 疊圖**：OpenArt 合不了外部資源；肖像／logo／圖表 → **畫進 Prompt／plate**。
- **禁卡门**：缺肖像庫、缺庫 slug、舊 RES 殘層 → 工人 **剝／WARN**，**不擋**拆鏡／成片。
- memo 圖層 2 與 compose **同一組 plate 數字**。

**禁**

- 圖層 2 寫全片時間（例鏡 2 進場 `01:02`）
- 「動畫節奏」在圖層 2 混寫 `00:16（全片 00:50）` 當主要時鐘
- JSON：`duration_sec`、`global_in`、`global_out`、全片秒數當 `in.at`
- 片長真值＝**錄音口播 cue**（TTS／`ep_auto` 實測）；**禁**讀講稿檔 header（講稿不再含目標時長）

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
| **定題** | `topic/CURRENT.md` 或標題＋主角〔名〕（不限 top10｜長片＞180s） |
| **講稿** | `audio/narration_*.txt` 全文（保留 `|毫秒` 若有） |
| **產品 ID** | `goods/week/<slug>` 的 slug 字串 |
| **肖像／庫 slug** | **選配**（匯報可不掛；禁因缺頭擋件） |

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
# P05 分鏡備忘卡（v14｜橫板 16:9 滿幅實底 #F6F3EC｜長片＞180s）｜〔主角名〕｜〔本集短題〕
- **產品ID**：`<slug>`
- **肖像／庫 slug**：選配（可空｜不限 top10）

## 動畫後製總規範（plate-only｜2026-12-09）
- **背景板（ffmpeg 圖層 1）**：1920×1080，`#F6F3EC`
- **OpenArt**：每鏡 → `SHOT-NN-PLATE`（滿幅實底；肖像／logo／圖表**入畫**）
- **製作單位（硬）**：**一鏡＝一個獨立合成單元**
- **圖層 2**：只寫 `SHOT-NN-PLATE` 進出（本鏡 `00:00` 起）；**禁 RES／URI 疊層**
- **不擋產線**：缺肖像庫／庫 slug／舊 RES → WARN，禁自造卡门
```

### 3.2 每鏡 `memo.md`（結構固定｜一檔一鏡）

```markdown
## 分鏡 N｜〔段名〕（MM:SS – MM:SS）

- **對應講稿**：…（關鍵數字日期勿省｜與同鏡 narration.txt 一致）
- **UI 版面配置與動畫拆層**：
  - **背景板**：`#F6F3EC`（ffmpeg｜非生圖）
  - **OpenArt 資源**：`SHOT-NN-PLATE`｜標題＋①②③＋主圖表（滿幅實底 `#F6F3EC`）
  - **圖層 2（進出背景板｜本鏡 0:00）**：
    - `00:00` ＋ `SHOT-NN-PLATE` ＋ `effect` ＋ **`x=0 y=0 w=1920 h=1080`**
  - **動畫節奏建議**：…（**只用本鏡 `00:xx`**）
  - **成片底欄**：…
- **AI 視覺生成 Prompt**：
  > （見 §4 固定殼；要畫元素入畫；禁 RES 軸）
```

講稿「另篇／下階」→ **獨立一鏡四件**。結尾鏡標題含「結尾｜帶走這兩件」。

### 3.3 每鏡 `compose.json`（一檔一鏡｜禁整片 shots[]）

```json
{
  "schema": "worldlens.storyboard_compose/v1",
  "slug": "<slug>",
  "canvas": { "w": 1920, "h": 1080, "bg": "#F6F3EC", "fps": 25 },
  "resources": { "SHOT-NN-PLATE": { "kind": "openart_plate" } },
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
- **res.md**：本鏡 `SHOT-NN-PLATE`（可註「plate-only｜無 RES」）

### 3.5 相容（非正路）

若工具一次只能吐單檔，可另附整份 `storyboard_memo_v14.md`＋檔尾 compose；入庫後本機 `--export` 拆成件。**評分仍以件齊為準。**

---

## 4. AI 視覺生成 Prompt｜固定殼（每鏡必套、只替換〔〕內容）

> 扁平商業資訊圖元素（非抽象藝術、非無字 logo），16:9 橫板滿幅資訊圖，實底畫布色 #F6F3EC 奶油米（禁透明底、禁棋盤格、禁純白底）。主視覺偏上與中部、底部留白給字幕；勿縮成小方塊置中。字級硬規（必守）：標題超大粗體置頂；標題下三條要點字級加大（約標題六至七成）、禁細小字；圖表錨點與數字粗體大標；手機可讀。**上方居中超大標題「〔標題〕」（必畫字）。標題下三條大字要點「①…」「②…」「③…」（必畫字）。**中部：（〔圖表敘述＋每節點繁中大字標籤／數字〕，必畫字）。肖像／logo 若需要 → **直接畫進本圖**（禁另層 RES）。低飽和海軍藍／霧金／鼠尾草。無描邊外框。繁中大字清晰可讀、資訊完整。Flat infographic on solid cream canvas #F6F3EC. Do NOT paint resolution, coordinates, or file-format text into the image.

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

## 6. 資源（摘要｜plate-only）

- 每鏡 OpenArt 盤：**`SHOT-NN-PLATE`**（圖層 2 唯一准許）。
- **禁** compose `RES-*`；缺肖像庫／slug **不擋**交件。

---

## 7. 自檢（交件前）

- [ ] 鏡數 6～8，階段章非週記
- [ ] **每鏡四件齊**：`narration.txt`／`memo.md`／`compose.json`／`res.md`
- [ ] 每鏡 compose **只含本鏡**＋**僅** `SHOT-*-PLATE`
- [ ] 圖層 2 時間皆 **≤ 本鏡長度**、自 `00:00` 起
- [ ] 每鏡 AI Prompt 套 **實底 `#F6F3EC` 固定殼**＋繁中入畫
- [ ] 每鏡 compose `in.at` 與 memo 一致、**無** `global_*`／`RES-*`
- [ ] `SHOT-NN-PLATE` **含整數 `x y w h`**（預設滿幅）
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
3. **圖層（硬｜2026-12-09）**：**背景板**＝`#F6F3EC`；**OpenArt**＝`SHOT-NN-PLATE`（標題①②③＋圖表／肖像／logo **一律入畫**）；**圖層 2 只寫盤進出**（禁 `RES-xx` URI 疊層｜OpenArt 合不了）。
4. **同一畫面可寫兩遍**：圖層 2 與 **AI Prompt** 可重複；要畫的元素寫進 Prompt，**勿**另開 RES 軸。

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
## 動畫後製總規範（plate-only｜2026-12-09）
- **背景板（ffmpeg）**：成片 **1920×1080（16:9）**，底 **`#F6F3EC`**
- **OpenArt**：每鏡一張 **滿幅實底** → `shot_pieces/…/plate.png` → **`SHOT-NN-PLATE`**
- **圖層 2**：只寫 **`SHOT-NN-PLATE`** 進出（本鏡 `00:00` 起）；**禁** RES／URI 疊層
- **雙時鐘**：表頭 `（MM:SS – MM:SS）`＝全片錨點；圖層 2 ＝本鏡相對
- **肖像／logo／圖表**：寫進各鏡 OpenArt Prompt **入畫**；匯報可不掛 portrait／庫 slug（**不擋**產線）
```

---

## 4. 每鏡必備欄位（硬）

```markdown
## 分鏡 N｜〔段名〕（00:00 – 00:xx）

- **對應講稿**：…（關鍵數字／日期勿省）
- **UI 版面配置與動畫拆層**：
  - **背景板**：`#F6F3EC` 全幅（compose；memo 一句即可）
  - **OpenArt 主視覺（資源）**：`SHOT-NN-PLATE`｜標題＋①②③＋主圖表（**滿幅實底 `#F6F3EC`**；Prompt 見下）
  - **圖層 2（動態合成｜進出背景板｜本鏡 0:00）**：
    - `00:00` ＋ **`SHOT-NN-PLATE`** ＋ `effect` ＋ **`x=0 y=0 w=1920 h=1080`**
  - **動畫節奏建議**：與圖層 2 對齊（供人眼；**工人只認 JSON**）
  - **成片底欄**：階段進度 …｜…
- **AI 視覺生成 Prompt**：…（一整段；肖像／logo／圖表入畫；禁 RES 軸）
```

### 畫面內容（每鏡）

- 短標題、①②③ 要點、主圖表節點標籤：**須入畫、可讀繁中、字級加大**（見 `分鏡prompt.md`）
- **禁**抽象無字圖、透明／RGBA 鏤空底、純白底、棋盤格

---

## 5. AI 視覺生成 Prompt（套殼）

在固定殼上填入本鏡標題、要點、圖表文案；**必**含實底 `#F6F3EC` 與末句  
`Flat infographic on solid cream canvas #F6F3EC. Do NOT paint resolution, coordinates, or file-format text into the image.`

固定殼正文見 **`分鏡prompt.md` §「AI 視覺生成 Prompt｜固定殼」**。

- 頭像／logo／數字 **畫進 Prompt**；**禁**另層 RES
- **禁** `transparent PNG`／`x∈…`／解析度字串寫進會入畫的 Prompt 句

---

## 6. 交件清單（與 memo 同批）

| 產物 | 誰寫 | 說明 |
|------|------|------|
| `storyboard_memo_v14.md` | 人／外 AI | 本規範 |
| `storyboard_compose.v1.json` | 人／Vertex／intake | 每鏡 **僅** `SHOT-*-PLATE` layer（plate-only） |
| `storyboard_openart_batches/batch_NN.md` | split 或手貼 | 正文＝各鏡 AI Prompt |
| `shot_pieces/…/plate.png` | OpenArt 工人 | 登 `SHOT-NN-PLATE` |

**MISS 條件：** 無 compose／無 plate layer／無 OpenArt Prompt。**不**因缺 RES／portrait／庫 slug 擋線。

---

## 7. 產線讀 memo（執行時、不改字）

| 階段 | 行為 |
|------|------|
| OpenArt | `--doc` batch／memo 鏡段；剥 URI 後生 **`shot_NN.png`→`SHOT-NN-PLATE`** |
| compose intake / validate | 自動剝 RES；只驗 `SHOT-*-PLATE`；slug 自動對齊 |
| 預覽 | `--compose-overlays --preview-sec N`；全鏡 `--render-shots` → `--merge-shots` |

---

## 8. 禁（寫 memo）

- 用週記式「每天一鏡」取代階段章
- compose／圖層 2 寫 `RES-*`／URI 疊層
- 因缺肖像庫／庫 slug 自造卡门擋拆鏡／成片
- 改 memo 方便工人（拆檔＝工人責任）

---

## 9. 範本實例

集內參考：`goods/week/2026-12-05_celeb-slot-host-22adae/deliver/storyboard_memo_v14.md`（**實底固定殼**）；`f27b4d`＝舊透明殼範例，勿再套。
```

### ops/template/WEEK/prompts/分鏡合成機械軸.md

```
<!-- 正本：ops/template/WEEK/prompts/分鏡合成機械軸.md｜P05 合成工人｜2026-12-09 廢 RES 疊層 -->
# P05｜分鏡合成機械軸（工人唯一可執行格式）

## 分工（硬）

| 給人看 | 給工人看 |
|--------|----------|
| `storyboard_memo_v14.md` 叙述、講稿對照、OpenArt 長 Prompt（**一稿不改**） | **`deliver/storyboard_compose.v1.json`**（本檔 schema） |
| 鏡內 **圖層 2** ＝**OpenArt 盤**進出背景板 | **每鏡 `layers[]`** 只含 `SHOT-NN-PLATE`（`in`／`out`／`effect`） |

## 圖層語意（硬｜memo ↔ compose）

| 名稱 | 是什麼 | compose 怎麼寫 |
|------|--------|----------------|
| **背景板**（memo 勿叫「圖層 1 生圖」） | ffmpeg `color`＝`canvas.bg`（例 `#F6F3EC`） | **不**進 `layers[]` |
| **OpenArt 滿幅資訊圖** | 本集 `shot_pieces/…/plate.png`；**實底 `#F6F3EC`**；登記 **`SHOT-NN-PLATE`** | `resources` 一筆 ＋ `layers[]` **僅此一筆**（常 **滿幅 1920×1080**） |

### 廢 RES／URI 疊圖（硬｜2026-12-09）

- **OpenArt 無法**把 Commons／logo **URI** 合成進生圖工作流。
- **compose 禁** `RES-*`：`resources`／`layers[].rid` **只准** `SHOT-NN-PLATE`（`kind=openart_plate`）。
- 肖像、logo、圖表、數字 → **畫進 OpenArt Prompt／plate 畫面**；**禁**另層 RES 疊加、禁 `storyboard_refs` 當合成輸入。
- 舊稿若仍有 `RES-*`：合成工人可略過或當相容；**新寫必 plate-only**。

**禁**只靠自然語言跑合成；**缺 OpenArt 盤的 `layers[]` 進出**＝與背景板脫節。無 compose JSON＝工人 **MISS**。寫 memo：**`分鏡memo寫作規範.md`**。

### 實底（硬）

- **圖層 1：** ffmpeg **背景板** `canvas.bg`＝`#F6F3EC`。
- **OpenArt `SHOT-NN-PLATE`：** **滿幅實底 `#F6F3EC`**；主標題①②③＋圖表**須入畫**；**禁**透明／RGBA 鏤空／棋盤格。
- **舊片相容：** `WEEK_STORYBOARD_CREAM_FILL=1`／透明舊盤僅救舊 `goods`；**新寫禁透明主盤**。

## 審片／試剪正本（硬）

- **正確作法**＝`deliver/storyboard_compose_preview_<秒數>s.mp4`（`week_capcut_worker --compose-overlays --preview-sec N`）。
- 含：**圖層 1 背景板** ＋ **OpenArt 盤 `in/out`**（與 compose 同一時鐘）。
- **旁路試剪**＝`storyboard_capcut_preview.mp4`（粗看節奏／歌詞，**不作**成片審核依據）。

## 產物路徑

- `goods/week/<slug>/deliver/storyboard_compose.v1.json`
- OpenArt 成片：`deliver/shot_pieces/shot_NN/plate.png` → `SHOT-NN-PLATE`

## Schema：`worldlens.storyboard_compose/v1`（plate-only）

```json
{
  "schema": "worldlens.storyboard_compose/v1",
  "slug": "<產品ID>",
  "canvas": { "w": 1920, "h": 1080, "bg": "#F6F3EC", "fps": 25 },
  "resources": {
    "SHOT-01-PLATE": {
      "reuse_key": "openart-<slug>-shot-01",
      "kind": "openart_plate",
      "uri": "deliver/shot_pieces/shot_01/plate.png",
      "title": "鏡1 OpenArt 滿幅資訊圖",
      "local_ref": "deliver/shot_pieces/shot_01/plate.png"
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
          "x": 0,
          "y": 0,
          "w": 1920,
          "h": 1080,
          "in": { "at": "00:00.000", "effect": "fade", "dur_sec": 0.3 },
          "out": { "at": "00:34.000", "effect": "cut", "dur_sec": 0 }
        }
      ]
    }
  ]
}
```

### 欄位（硬）

- **時間（硬｜本鏡 0:00）：** 表頭 `（MM:SS–MM:SS）`＝全片編輯錨點；**`layers[].in.at` / `out.at` 一律本鏡相對**（`00:00` 起）。工人＝**每鏡獨立渲染再 concat**；片長＝該鏡口播 cue 實長。
- **動畫結束≠鏡結束（硬）：** `out.at` 標運鏡結束；口播更長則凍結至 cue 結束。
- **口播切鏡（硬）：** 逐鏡 `--render-shots` **唯** memo **`對應講稿`** 對齊 TTS chunk。
- **落點（硬）：** 每條 `layers[]`（僅 `SHOT-NN-PLATE`）必整數 **`x` `y` `w` `h`**；新稿預設 **`0 0 1920 1080`**。
- **effect：** `cut`｜`fade`｜`slide_left`｜`slide_up`｜`scale_in`｜`ken_burns`（僅 `openart_plate`）。
- **kind（新稿）：** 只准 `openart_plate`。
- **禁：** `RES-*`、`commons` URI 疊層、`storyboard_refs` 當合成輸入、`duration_sec`／`global_in`／`global_out`。

## 外 AI 產出規則（與 memo 並存）

1. 照 `分鏡prompt.md` 寫完整 memo（人眼＋OpenArt Prompt；**要畫的元素寫進 Prompt，勿另開 RES**）。
2. **另輸出** `storyboard_compose.v1.json`：每鏡 **一個** `SHOT-NN-PLATE` resource ＋ **一條** layer。
3. memo 圖層 2 **只寫** `SHOT-NN-PLATE` 進出；**禁** `RES-xx` 淡入敘事當合成軸。

## 旁路｜keywords 動畫（硬｜2026-12-09｜不取代 plate）

- **正路 M10** 仍＝`plate.png`＋compose `SHOT-*-PLATE` → `movie.mp4`
- **旁路**＝**全鏡統一**：渲片吃 **`plate_layout.v1.json`**（`keywords_from_plate_layout`）；`--sync-*` 可鏡像進 compose。手調時間軸須 `shots[].keywords_manual: true`。
- **音軌（硬）**：`deliver/phase1_keywords_shots/keywords_shot_NN.mp4` **預設嵌入**同鏡 `shot_pieces/shot_NN/audio.mp3`（＋可選 review ASS）；僅 `--no-audio` 略過。
- **版面正本**：`ops/template/WEEK/plate_layout.config.json`（`layout`／`layout.bars`／`layout.keywords`／`fonts.sizes`）；plate 與 keywords 共用。
- `keywords[].in.at`／`effect`（本鏡 0:00 起）：`cut`｜`slide_*`｜`grow`（長條；禁全幅淡入底）
- `kind`：`title`｜`bullet`｜`chart_card`｜`bar`（`label`/`note`/`value`）｜`footer`

```bash
OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_compose_keywords_render.py \
  --run goods/week/<slug> --union
```

## 工人鏈

```bash
OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_storyboard_compose_intake.py \
  --slug <產品ID> --validate

OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py \
  --slug <產品ID> --compose-overlays --preview-sec 8
```

```

### ops/template/WEEK/prompts/白名單prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/白名單prompt.md｜廢 TOP10｜廢必肖像｜2026-12-09｜豪門宮鬥軸 -->
# 主角門檻（廢 top10｜廢必掛肖像）

**廢（2026-12-04／09）：**
- `TOP10_PERSON_ALLOW.json` **不再**當選題硬閘；**禁**「不在名單＝SKIP」。
- **匯報不要求肖像庫／`library_slug`**；缺頭、未掛庫 **不擋** 選題／寫稿／分鏡／成片。
- 成片＝橫板長片，口播 **＞180s**（非 Shorts）。

**聽眾正本：** **八卦中產**（見 `快訊產品通路prompt.md` P00、`寫文稿prompt.md`）。

## 審美疲勞（硬）

- **`TOPIC_PERSON_DEPRIORITIZE.json`**：疲勞人名（含黃仁勳）＋ **`topic_axes_not_daily`**（AI 算力等非每日軸）→ auto **SKIP**；例外 **LOCK／點名**。

## 題材硬軸（硬）

- **優先：** **帝王／豪門家族宮鬥戲**——繼承凍結、五子席、信託、親屬卡位、表面體面底下的防兒防女算計；須 **階段閘**（見 `選題prompt.md`）。
- **次選：** 其他大亨／家族 **階段性結果**（須 ①–③⑥＋④事實可核）；主角**不限**舊 top10 表；**禁**投機吸血鬼主鉤（見 `topic_auto_gate`）。

## register／K01／auto 共通

- **`library_slug`／肖像：** **選配**。有則可抄庫；無則照常鎖題。**禁**空 slug／缺頭當 FAIL。
- **auto 可鎖：** 過 **①–③⑥**＋**④事實可核**＋階段閘＋近 **72h** 可驗證新事實；無合格階段 → **SKIP／失敗停**（禁硬塞填槽）。
- **人工選題：** 候選 **寧可 0～3，禁湊滿 5 槽**。
- **降權實驗（須人點名）：** 管家型 CEO 等 **至多 1** 題；禁 ★1／#1 建議。

## 工人

- `topic_auto_gate.py`：校 **gate_check**、投機主鉤、**vs public**；**不**校 top10、**不**校必肖像。
- 選題全文：`選題prompt.md`。

```

### ops/template/WEEK/prompts/選題prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/選題prompt.md｜匯報規格｜sync｜2026-12-18 五標漏斗｜廢TOP10｜長片＞180s -->
# 選題

# PROMPT｜匯報｜P01 選題

前置：已讀 **P00**（聽眾＝**八卦中產**）。本階產出鎖題表，**不寫口播正文**。成片＝橫板長片，口播 **＞180s**。

**外 AI：** 手動＝`00_手動工序索引.md` 貼本分檔；bundle **選配**（`export/manual_ai/<slug>/K01_bundle.md`）。禁整包 `COMPOSED_FULL`。

## 選題漏斗（5 大核心篩選｜硬｜華語長青爆款）

從廣候選依序收斂；**任一步淘汰 → 不鎖題（SKIP）**。與下節「階段閘」「gate ①–④⑥」同時滿足才產出 `CURRENT.md`。

### 1. 受眾定位：鎖定「全球華人」，排除地方性品牌

- **淘汰：** 僅在單一國家／區域有影響力的企業（區域礦企、在地娛樂或地產等）；北美、歐洲、東南亞、大中華觀眾聽了仍像「外國在地新聞」→ 不選。
- **標準：** 品牌須**跨國普及**；華語觀眾一聽品牌即懂，**無文化／地理隔閡**（對應 gate **③**）。

### 2. 品牌滲透度：日常高頻消費品牌

- **淘汰：** 離普通人生活遠的 B2B 工業巨頭；或僅頂層符號、家庭日常碰不到的奢侈品／酒店獨立主軸。
- **標準：** 主角背後品牌須是**家庭每天會看到、摸到、用到**的國民級日常符號（客廳電視、廚房家電等），用「日常物品」拉近觀眾與豪門距離（對應 gate **②**）。

### 3. 時間維度：長尾常青（Evergreen），不追本週短線

- **淘汰：** 把「必須最近一週新聞」當硬門檻；跟風轉瞬即逝口水戰當主刀。
- **標準：** 選在 YouTube 上具**長期搜尋與推薦價值**的經典商業／豪門敘事；發布半年、一年後仍能持續進線（與「時間框：瓶頸＝階段收束」一致，≠七日曆密度）。

### 4. 戲劇衝突：反常識豪門人性與宮鬥張力

- **淘汰：** 平淡職業經理人交棒；單純財報／股價／產品發表當全片主軸。
- **標準：** 須有**極具話題的家族內部矛盾**——繼承規則與人性對撞、收養／過繼、親屬聯手訴訟等，能引發中產觀眾八卦共鳴與評論討論（主軸＝**帝王／豪門宮鬥戲**）。  
  **例（具光謨遺產軸）：** LG 集團——傳男不傳女長子家法、過繼堂姪接班、養母與親生女兒訴訟並要求解除收養等現實財閥戲。

### 5. 產線硬指標：已落槌的階段性結果

- **標準：** 整件事不能停於「據傳」「調查中」；須已到**可命名的法律或商業句點**，觀眾看完能帶走清晰結論與啟發（＝下節「階段閘」合格列）。  
  **例：** 首爾兩大法院先後判決養子勝訴、駁回解除收養等**已公開定案**（日期可寫進「階段起訖」收束日）。

## 題材（硬｜與漏斗對齊）

- **廢 top10 白名單硬閘**（`TOP10_PERSON_ALLOW.json` 不作 SKIP 依據）；主角**不限**該表。
- **廢必肖像／必掛 `library_slug`**（缺頭不擋鎖題）。
- **主軸：** **帝王／豪門家族宮鬥戲**（繼承、五子席、信託凍結、親屬對撞）＋漏斗 **⑤** 的階段性結果；例：LVMH 阿爾諾延任與子女接班卡位。
- **出片條件：** 可命名的 **階段收束** 才鎖題（董事會裁示、繼承協議、辭復職落槌、法院／和解落地…｜須「本階段起點—收束點」）。
- **時間框：** 敘事可跨月／年；**瓶頸＝階段收束＋Evergreen**，≠「最近一週日程密度」。
- **無結果：** 五標任一不過或階段閘不過 → **停（SKIP）**；禁硬湊長片、禁流水帳。

## 題材偏向（硬）

- **最愛：** 頂級豪門 **表面體面、底下防親生兒女如防賊** 的人性博弈（體面詞；禁小報髒字當大標，見禁詞）。
- 同輪「宮鬥裂縫→公開治理／繼承結果」且過階段閘 → **優於**純財報／純股價／純科技產品發表。
- **AI 算力／晶片／軌道算力：不是每日必須品**——頭條天天有也不必跟；**無**可命名階段收束 → **SKIP**（算力最多當豪門題背景一句）。
- 非豪門題仍可鎖（須階段閘＋①–④⑥）；**禁**為湊八卦硬寫未公開私密。
- **人手 LOCK（硬）：** `topic/CURRENT.md` 或 chat **LOCK** → 採納該題；自動排序不覆蓋；仍須階段閘。`library_slug`／肖像＝**選配**（匯報長片＞180s｜**禁**因缺頭／不在 top10 擋題）。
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

公開新聞／監管披露／財報／法院裁判／頻道近作。**先過五標漏斗** → **階段收束＞短線熱度**；**豪門宮鬥軸優先**；**跳過疲勞名單**。

## topic/CURRENT.md 產出版型（硬｜外 AI／WEEK_FULL）

**檔首一行＋英文冒號條列**（與 `product_template/topic/CURRENT.md` 同型；匯入 **原文落庫**，禁工人改表格）：

```markdown
# 選題｜<產品ID>
- **主角:** 中英文名（公司／家族）｜`library_slug`（可空）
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
- **gate:** 五標漏斗 ①–⑤ 全過｜①～④⑥ 自檢一行
```

- `studio_title` 體面雙拍見 `發佈prompt.md`（例：阿爾諾 Arnault｜九十五歲與五子席｜國際視野匯報）。

## 鎖題產出欄位

| 欄位 | 說明 |
|---|---|
| 主角 | 中英文名＋公司／家族｜`library_slug` 可空｜**不限 top10** |
| **階段名稱** | 短標題式 |
| **階段起訖** | 可跨週；標收束日 |
| 主線一句 | 本階段亮與收束（成品禁「刀」字） |
| 帶走候選 | 1～2 件（與片尾一致） |
| 行業標籤 | 可填 |
| **階段要點清單** | 3～5 條因果鏈 |
| gate | ①②③④⑥ 自檢一行 |

## 人物門檻（後台自檢，勿唸進成片）

| 代號 | 含義 | 對應漏斗 |
|---|---|---|
| ① | 帝國席（CEO／創辦人／家族掌門面孔） | ④ 宮鬥張力載體 |
| ② | 路人日常離不開其產品／服務（消費符號／品牌帝國） | **② 日常高頻品牌** |
| ③ | 華語熟臉（少科普即懂誰＋哪家） | **① 全球華人無隔閡** |
| ④ | 公開事實可核（來源可點名）；**廢**必掛肖像／top10 | **⑤ 落槌可核** |
| ⑥ | 創辦人／家族敘事空間足（降權實驗須人點名） | ④ 家族戲容量 |

- 候選 **寧可 0～3，禁湊滿 5 槽**。
- 降權實驗：**至多 1 人**；禁 ★1／#1。
- `gate` 產出行：**另註五標漏斗 ①–⑤ 是否全過**（一行）。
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

- **只寫口播正文**：檔內**禁** `#` 註解行；**禁** `聽眾＝`／`目標時長`／`橫板長片`／`匯報｜` 等產線詞（規則只在門牌，不進 `narration_*.txt`）。
- 每行一意群＝**純口播一句**（禁空行夾段）。
- **禁**行首 `[DA][CO][AD][TR][DE][$$]`（激素標已廢）；**禁**行末 `|毫秒`（段間停頓只認 `tts.config.json`）。
- 易切壞詞組：`〔詞組〕` 整詞不拆（見 P04／`lyrics_keep_phrases.txt`）。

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

格式：每行一段意群（純口播）；**禁** `[DA]` 等激素標與 `|毫秒`（已廢）。段間停頓＝`tts.config.json` 的 `pause`。  
易被歌詞誤切的專名可用 `〔祖克柏〕`／`〔義大利〕` 標註（念與畫面去括號，換行整詞不拆）；常用名已在 `ops/assets/lyrics_keep_phrases.txt`。

- **講稿用字（硬｜歌詞＝原文）：** 職稱寫 **執行長／財務長** 等正字；TTS **念原文**（禁詞對表／禁 `顯示|念法`／禁 regex 替換）。證券申報寫 **〔8-K〕** 或 **〔8-K〕表**；**禁** `〔八〕〔K〕〔8-K〕` 三重疊（字幕會變「八 K 8-K」）

- **工人：** `tts_chunks.py`（意群、停頓＝`tts.config.json`；講稿檔禁 `#` 產線註解）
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

- **每行＝一意群**（一句可拆多行）；講稿禁激素標／`|毫秒`。
- 段間停頓＝`tts.config.json`。
- `#` 開頭註解行：略過。
- 多音字：**稿面用正字**（執行長），勿寫「執行掌」賭 TTS。

## 〔〕保留詞

- 易誤切專名、地名：`〔祖克柏〕` `〔義大利〕` …
- 念與字幕：**去括後大眾叫法一枚**（見 P02）。
- 拉丁 brand **整詞不拆**；禁 `GitHubGitHub` 黏連。

## 歌詞／底欄字幕（與口播同源）

- 歌詞文字＝**口播去括**（`〔〕` 規則）。
- **單次只顯示一行**；字級偏大；左右留白。
- 長句：**按寬度分頁**；每頁時長按字數比例切。
- 切頁時間＝TTS 時間軸（含段間 pause）。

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

- 成片時長＝口播（**＞180s**｜匯報長片）。
- **廢必肖像：** 臉／主角圖若需要 → **畫進 OpenArt plate**；**禁**因缺 `portrait.jpg`／庫 slug 擋產線；主角**不限** top10。
- 視覺類型：**橫板影片資訊層**（頂欄＋中章內容＋底欄歌詞日曆）。
- **全部畫面禁外框（硬｜2026-12-01）：** 禁金／白／彩邊、矩形描邊、相框、賀卡框、卡片邊線、螢幕框、UI 金線；滿幅內容＋底色，**無邊框裝飾**。

## 版面骨架（成片合成｜≠ OpenArt 靜幀）

| 區塊 | 規格 |
|---|---|
| **頂欄** | 成片層：「〔名〕｜國際視野匯報」（禁「的一週」）；圓頭＝選配；**靜幀可不畫頂欄** |
| **中卡** | 開場章 → **階段段落章**（3～4 段）→ **結尾章**；關鍵段可字重／淡底強調（**禁任何外框線**） |
| **章內容** | **圖表＋可讀繁中（硬｜取消禁字）**：短標題＋①②③ 要點＋圖表／數字錨；禁抽象無字空圖；套話長文仍少用 |
| **靜幀輸出（硬｜2026-12-09）** | **16:9（1920×1080）滿幅實底 `#F6F3EC`**；主視覺偏上與中部、**底欄留白給 ASS 歌詞**；**圖層 2 只准 `SHOT-NN-PLATE`**（禁 RES／URI 疊圖）；肖像／logo 入畫；**禁**透明 PNG 主盤／棋盤格 |
| **結尾兩件** | 左右大區純文案意向；①② **禁 icon**；**禁描邊外框** |
| **結尾標題字** | 「結尾｜帶走這兩件」（禁「刺」「收束」當大標） |
| **底欄（成片）** | **歌詞一行＝ASS（P04）**＋可選階段進度格；**禁畫進 OpenArt 靜幀** |
| **進度格** | 標階段名（例「空窗｜定錨｜帶走」）；**禁** 7 日曆按日亮燈 |

## Icon 規則

- 只放本段點到的人／品牌（入畫即可）；**無**必掛庫頭。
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

- **每行＝一意群**（一句可拆多行）；講稿禁激素標／`|毫秒`（讀舊稿工人仍自動剝）。
- 段間停頓＝`tts.config.json`（與 TTS 切段一致）。
- `#` 開頭註解行：略過。
- 多音字：**稿面用正字**（執行長）；TTS 念原文，不靠表內替換。

## 〔〕保留詞

- 易誤切專名、地名：`〔祖克柏〕` `〔義大利〕` …
- 念與字幕：**去括後大眾叫法一枚**（見 P02）。
- 拉丁 brand **整詞不拆**；禁 `GitHubGitHub` 黏連。

## 歌詞／底欄字幕（與口播同源）

- 歌詞文字＝**口播去括**（`〔〕` 規則；禁 markdown 粗體）。
- **單次只顯示一行**；字級偏大；左右留白。
- **每行字數（硬｜2026-12-02）：** 橫板預設 **約 18 字**（舊 12＋6）；`WEEK_LYRIC_WRAP_MAX` 可覆寫。
- 長句：**按寬度分頁**；每頁時長按字數比例切。
- 切頁時間＝TTS 時間軸（含段間 pause）。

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
