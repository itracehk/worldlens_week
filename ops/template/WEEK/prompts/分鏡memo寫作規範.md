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