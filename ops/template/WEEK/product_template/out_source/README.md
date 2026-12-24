# out_source｜外 AI 匯入等候

先把外 AI 產出 **放本目錄**（勿直接覆寫 `topic/`／`audio/`／`deliver/` 正本）。

## 標竿集（結構照抄）

本產線已跑通範例：**`goods/week/2026-12-02_celeb-slot-host-f27b4d/`**

| 層 | 要有什麼 |
|----|----------|
| **集根** | `topic/CURRENT.md`｜`audio/narration_v2_hormone.txt` |
| **deliver 整檔** | `storyboard_memo_v14.md`｜`storyboard_compose.v1.json`｜`week_yt_title_desc.txt` |
| **deliver 每鏡** | `shot_pieces/shot_NN/`：`narration.txt`＋`memo.md`＋`compose.json`＋`res.md`＋**`openart.md`**（製圖輸入｜split 或匯入後工人寫）＋`title.txt`／`desc.txt`（可後補） |
| **匯入後 out_source** | 可只留 `README.md`、封面圖等；**正本在 deliver** |

**禁** 只交「半套 WEEK_FULL」（只有 `out_source/shot_pieces`、缺主檔／缺整檔 memo／slug 用臨時號）。22adae 那類 arn95a 總包＝**特例封存**，勿再當輸入。

## 外 AI 交件（主檔必分｜memo 可合併）

**必須獨立保留（主檔）：**

- `CURRENT.md`（`# 選題｜` 條列）
- `narration_v2_hormone.txt`（全文講稿）
- `week_yt_title_desc.txt`（或 `deliver/` 同文）
- A2 不交每鏡件時：**勿**缺整檔 compose；拆鏡後本機才有各鏡 `narration`／`res` 等

**允許合併（二擇一交法）：**

| 交法 | 外 AI 交什麼 | 本機 |
|------|----------------|------|
| **A2（簡）** | 整檔 **`storyboard_memo_v14.md`** ＋ 整檔 **`storyboard_compose.v1.json`** | 匯入 → **`flash_shot_pieces --export`** → **`flash_storyboard_split`** |
| **件包** | 每鏡 `shot_NN/{narration,memo,compose,res}` | 匯入 → **`flash_shot_pieces --assemble`** → split |

主檔（選題／全文講稿／標題說明）**始終分檔**。**`openart.md` 外 AI 不寫**。

## 工序（與 `2026-12-02_celeb-slot-host-f27b4d` 相同）

```
① 選題／講稿 → goods/week/<slug>/topic + audio（本機或外 AI 主檔匯入）
② P05 外 AI → out_source：主檔 +（A2 整檔 memo+compose **或** shot_pieces 件包）
③ 匯入 → deliver 整檔（或件 copy）；**另跑** export 或 assemble 拆／組 shot_pieces
④ flash_storyboard_split → 每鏡 openart.md + batches（製圖輸入）
⑤ Workshop ③：OpenArt --doc shot_NN/openart.md → plate → 口播 → 錄像 → movie.mp4
⑥ merge → yt_upload.mp4｜發佈（本集 f27b4d 已走完至 YT private）
```

**製圖只吃** `deliver/shot_pieces/shot_NN/openart.md`（與 f27b4d 六鏡齊檔相同）。

## P05 貼文

`ops/template/WEEK/prompts/P05_分鏡外AI告示.md`  
＋ `分鏡外AI再製prompt.md` ＋講稿；slug 必為 **`{{PRODUCT_ID}}`**。

## 匯入

```bash
python3 ops/template/WEEK/flash_external_ai_import.py \
  --slug <產品ID> --dir goods/week/<產品ID>/out_source --confirm-overwrite
```

WEEK_FULL 總包見 `prompts/GoogleAI模擬產線prompt.md`（須含上表**全部主檔路徑**，非半套）。

O25【導入】同等；覆寫前 archive。  
**A2：** 若 `out_source` 同時有整檔 memo+compose 與舊 `shot_pieces/` → 匯入時**自動**整夾挪到 `out_source/archive/shot_pieces_A2_*`；拆鏡＝**你**跑 `--export`。

工人分工：`ops/template/WEEK/WORKER_JOBS.md`