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