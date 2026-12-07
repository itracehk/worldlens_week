<!-- 正本：ops/template/WEEK/prompts/GoogleAI模擬產線prompt.md｜外平台＝本系統鏡像｜2026-12-05 WEEK_FULL 單檔交件 -->
# Google AI｜模擬 WEEK 產線（同路徑匯入）

## 用途（與昨晚流程對齊）

在 **Google AI（Gemini）** 一次帶齊匯報規範後，由模型扮演本 OUT 的 **選題 → 寫稿 →（可選）分鏡 → 標題說明**；  
產出 **路徑與本系統相同**，複製回本機 `goods/week/<slug>/` 即視為匯入，**無需** Cursor／bundle。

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
1. **全流程文字交件**＝`WEEK_FULL_….md` 或分檔（照標竿 **`goods/week/2026-12-02_celeb-slot-host-f27b4d/`**）。**主檔必分**（選題條列、全文講稿、標題說明）。**P05 簡法：** 交 **整檔 `storyboard_memo_v14.md` + 整檔 `storyboard_compose.v1.json`**（六鏡合併在兩檔內）；本機匯入 **export 拆鏡** + **split 產 openart**。或交每鏡四件件包（二擇一）。
2. 禁止改產品ID（我給的 slug 與總包內路徑頭須一致；本機 K00 若配新號，匯入工人會改寫正文路徑）。
3. 選題／文稿／分鏡＝階段章；禁止按日七鏡週記。
4. 無階段性結果 → 回覆 SKIP 與原因，勿硬寫稿。
5. 我附上的 prompt 分檔優先於你自創規則。
6. 選題偏向：**帝王豪門宮鬥戲**（階段閘必過；**廢 top10**）；**比刀窗 72h public**；**廢強制行業打散**。
7. 分鏡「AI 視覺生成 Prompt」**必須中文**；**全部畫面禁外框**（見 `分鏡prompt`／`short畫面佈局`）。
8. P05＝**分鏡獨立製作→審各鏡→才合併**；圖層2／JSON＝**本鏡 0:00**；禁 `global_in`／`duration_sec`（見 bundle 內 `P05_分鏡外AI告示`）。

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

## 產出格式 B（分檔｜仍支援｜與 A 二選一）

直接產出獨立檔，複製到 `goods/week/<產品ID>/out_source/`：

- `CURRENT.md`（`# 選題｜` 條列）
- `narration_v2_hormone.txt`
- `shot_pieces/shot_NN/…`（P05 四件）
- `week_yt_title_desc.txt`（可選）

匯入：

```bash
python3 ops/template/WEEK/flash_external_ai_import.py \
  --slug <產品ID> --dir goods/week/<產品ID>/out_source --confirm-overwrite
```

單階（只 K01 或只 K03）＝只放對應檔再匯入。

---

## 產出格式 A（細節｜WEEK_FULL）

**一個下載檔**內按段列出全部部件；每段：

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
## FILE: `goods/week/<產品ID>/out_source/storyboard_memo_v14.md`
（**A2｜六鏡 memo 合併**；檔首規範＋各 `## 分鏡 N｜`）
## FILE: `goods/week/<產品ID>/out_source/storyboard_compose.v1.json`
（**A2｜與上成對**；`shots[]` 含全鏡；**禁**只交 memo 無 compose）
## FILE: `goods/week/<產品ID>/deliver/storyboard_memo_v14.md`
（相容｜路徑亦可寫 deliver/；與 out_source 擇一）
## FILE: `goods/week/<產品ID>/deliver/storyboard_compose.v1.json`
## FILE: `goods/week/<產品ID>/deliver/week_yt_title_desc.txt`
```

- `compose.json` 段用 **\`\`\`json** fence**；講稿用 **\`\`\`text**。
- **禁** 只交 `shot_pieces` 無 `topic`／`audio`／標題說明；**禁** 總包內 slug 與任務產品ID 不一致不說明。
- 檔首可標 `# WEEK 全流程匯入總包｜<產品ID>`＋一句說明。
- 全流程可交 **A 總包** 或 **B 分檔**；勿只留總包又不跑拆檔工人。

## 匯回本機（匯入檢查）

**B 分檔：** 檔入 `out_source/` → `flash_external_ai_import.py --dir goods/week/<產品ID>/out_source --confirm-overwrite`（O25 同）。

**A 總包：**

1. K00 已有本集目錄 → 總包存入 `goods/week/<產品ID>/out_source/WEEK_FULL_….md`。
2. 拆檔＋匯入（覆寫前 archive｜shot_pieces→assemble；**總包本檔移入** `out_source/archive/`）：
   ```bash
   python3 ops/template/WEEK/flash_week_full_unpack.py \
     --slug <產品ID> --file goods/week/<產品ID>/out_source/WEEK_FULL_….md --import
   ```
3. 或 O25【導入】同等 API；成功後 LIFECYCLE **製片 workshop** ③ 鏈可用。
4. 再跑本機：K05 資源／OpenArt 逐鏡／TTS／CapCut（Gemini 不做）。

## 與 bundle 的關係

- **全檔模擬（A）** ＝分散上傳 `prompts/`；**bundle（C）** ＝同一規範的單檔快照（**template `export/manual_ai/` 中間產物**，非 goods 部件）。
- 兩者 **等價擇一**；規則正本永遠是 `prompts/*.md`（改檔 → 重產 bundle 或重傳分檔）。

## 風險（記住兩條即可）

- 外 AI **不能**替你做 `flash_topic_register`／TTS／上載；路徑對齊只解決 **文案部件**。
- 貼太多舊版「一週五記」範例會帶偏 → 以 **2026-12-01 階段閘** 分檔為準。