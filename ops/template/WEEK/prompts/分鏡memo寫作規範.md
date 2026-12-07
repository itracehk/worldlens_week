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