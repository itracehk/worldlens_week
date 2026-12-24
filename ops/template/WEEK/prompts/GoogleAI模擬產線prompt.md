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