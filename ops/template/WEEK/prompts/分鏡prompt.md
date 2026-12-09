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