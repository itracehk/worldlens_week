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

- **餵法：** 上傳 **`export/WEEK_FULL_bundle.md`**（`--slug _open_product_ --step FULL --write`；含 `GoogleAI模擬產線prompt.md` 全文＝**產出格式 A／B**）或手貼 `prompts/` 分檔；**廢** `manual_ai/<slug>/FULL_bundle.md`。
- **交件二擇一：** **A** 總包 `WEEK_FULL_<slug>….md` → `flash_week_full_unpack.py --import`；**B** 分檔 `out_source/` → `flash_external_ai_import.py --dir …`（見嵌入的 `GoogleAI模擬產線prompt.md`）。

## 分鏡（P05）

- **僅分鏡輪：** 貼 **`P05_分鏡外AI告示.md`** ＋ **`分鏡外AI再製prompt.md`** ＋講稿 → `out_source/shot_pieces/`（**分鏡獨立→審鏡→合併**）
- **手動細讀規範**：`分鏡prompt.md` ＋ `分鏡memo寫作規範.md` ＋ `short畫面佈局prompt.md`
- **產物：** `deliver/storyboard_memo_v14.md`（建議檔尾含 ` ```storyboard-compose` JSON）；無 K05 bundle

## 產品口徑（摘要）

豪門宮鬥軸｜八卦中產｜階段性結果才做；無結果 SKIP；禁按日週記。