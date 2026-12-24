<!-- 正本：ops/template/WEEK/prompts/GoogleSearch公開資源鏡prompt.md｜Google Search AI 模式｜外 AI prompt｜2026-12-23 -->
# 單鏡公開素材｜Google Search **AI 模式**（外 AI prompt）

**工序（硬）：**
1. Workshop **【②Google圖搜】** → 只寫 **`google_search_ai_prompt_shot_NN.md`**（檔名必帶鏡號；外 AI 用；**禁**自動開瀏覽器、禁直接跳 Google 圖搜）。
2. 人上傳該檔到 **Google Search → AI 模式** → 取得 **RES｜說明** 清單。
3. 人對說明裡的關鍵句 **Look Up／Search Google** → 下載 → CapCut；入產線再 `res.md` → **K05**。

**禁：** 工件代開 Google、全文複製貼上當主路、要求 AI 填穩定檔案直連 URI。

## 本鏡外 AI 執行塊（`week_gsearch_public_prompt.py` 填實值）

```
你是 Worldlens「匯報」單鏡公開素材編制員（uid=week｜16:9｜CapCut 合成用）。

## 任務
為【鏡 {{SHOT_NN}}｜{{SHOT_NAME}}】用即時搜尋整理 **3～6 件**可合法用於 YouTube 新聞／評論匯報的公開視覺素材清單，給剪輯師**人手 Look Up** 抓圖（不是取代下載）。

## 產品脈絡
- 產品ID：{{PRODUCT_ID}}
- 片名：{{PRODUCT_TITLE}}
- 鏡號：**{{SHOT_NN}}**（交件表與 CapCut 建議須標同一鏡號）
- 本鏡旁白（節錄）：
{{NARRATION_BLOCK}}

## 分鏡意圖（memo）
{{MEMO_BLOCK}}

## 畫面焦點（memo｜AI 視覺 Prompt 摘錄）
{{AI_VISUAL_BLOCK}}

## 本集已有 res（勿重複同一主題）
{{EXISTING_RES_BLOCK}}

## 你要做的事
1. 每條素材寫清楚：**畫面是什麼、為何對應本鏡旁白、授權類型**（Commons CC／PD／官方新聞稿等）。
2. **說明欄必含一句「建議 Look Up 關鍵字」**——完整中文（可短英），讓人右鍵 **Look Up** 或 **Search Google** 就能找到圖（例：「首爾汝矣島 LG 雙子星大廈總部日景」）。**勿**只寫 `wikimedia.org`。
3. 可註 Wikimedia **檔案頁**或 Commons 檔名；**沒有把握就不要寫 upload 直連**。
4. 韓國建築等註明尺度（如無全景自由）與「新聞評論可用／商業需 PM」若適用。

## 交件（Markdown 表格｜人複製到記事本或 res 草稿）
| RES | 說明 |
|-----|------|
| RES-01 | （一段：內容＋對應旁白＋授權＋**建議 Look Up：「…」**） |
| RES-02 | … |

最後列 **CapCut 疊層建議**（底圖／插入／logo 角標）各一行。

若缺料：給 3 組改搜尋語（中），不要空表。
```

## 工人

```bash
OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_gsearch_public_prompt.py \
  --run goods/week/<slug> --shot <N> --write
```

`--write` → `deliver/shot_pieces/shot_NN/google_search_ai_prompt_shot_NN.md`