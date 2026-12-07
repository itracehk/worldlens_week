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

## 疊圖定位（硬｜px｜禁籠統方位）

- **畫布**：合成 **1920×1080**，原點 **左上 (0,0)**；底欄歌詞約 **y≥820** 盡量不疊 RES。
- **每一條 `RES-xx`（圖層 2）** 必給 **外接框像素**：`x`、`y`、`w`、`h`（整數 px，左上＋寬高）。
- **`SHOT-NN-PLATE`（OpenArt 滿幅資訊圖｜圖層 2 第一條）** 必給 **`x`、`y`、`w`、`h`**（硬）；新稿預設 **`x=0 y=0 w=1920 h=1080`**（與實底畫布一致）。**工人只讀 JSON 落點；禁程式默認 `0:0`／禁自動居中。**
- **memo 圖層 2** 與 **compose JSON** 同一組數字；例：`00:00`＋`SHOT-03-PLATE`｜`x=0 y=0 w=1920 h=1080`；`00:08`＋`RES-02`｜`x=1680 y=56 w=250 h=60`。
- **資源對帳（硬）：** compose `resources` 每筆 Commons／肖像 **`lib_id`＝主檔 MD5**（intake 後工人寫入；外 AI 可留空或抄檔尾 JSON）。**rid（RES-01…）** 仍對 memo 兩位編號；勿把六位庫目錄號當 lib_id。
- **橫向 logo（RES-02 等字標｜硬｜新稿）：** 外接框建議 **`h≥80`**（手機可讀）；寬度按 SVG 橫縱比（SpaceX 類約 **8∶1**，例 `w=400 h=80` 或 `w=480 h=96`）。**禁** 全鏡統一 `h=56` 過小。角標／徽章（肖像、FCC、Tesla 圖章）可 **`w=h` 約 160–220**；字標與角標**分開** xywh，勿重疊。
- **禁** 只寫「右上角／左下／mid-right／w_pct 14%」**不給 xywh**；**RES 角標**勿壓 ASS 底欄（約 **y≥820**）。
- `anchor`／`w_pct` 僅作舊稿相容；**新稿以外 AI 必寫 xywh**（含 **SHOT-PLATE**）。

**禁**

- 圖層 2 寫全片時間（例鏡 2 進場 `01:02`）
- 「動畫節奏」在圖層 2 混寫 `00:16（全片 00:50）` 當主要時鐘
- JSON：`duration_sec`、`global_in`、`global_out`、全片秒數當 `in.at`
- 用講稿 header「目標時長 235s」當成片／各鏡片長真值（**以錄音口播 cue 為準**）

## 任務書全文

必讀：`ops/template/WEEK/prompts/分鏡外AI再製prompt.md`（與本告示＋講稿＋**正確 slug** 一併貼給外 AI）。

## 匯入

**路徑 A｜分檔（仍支援）：** `out_source/shot_pieces/shot_01/`…`shot_NN/`（四件齊）→  
`flash_external_ai_import.py --dir goods/week/<slug>/out_source` 或 O25「从 out_source 匯入」。

**路徑 B｜全流程 WEEK_FULL：** 單檔 `WEEK_FULL_<slug>….md` → `flash_week_full_unpack.py --import`  
（或 `flash_external_ai_import.py --week-full <總包>`）。

**相容：** 單檔 **`storyboard_memo_v14.md`** → `out_source/` 根 → 同口令匯入（再視需要 `--export` 拆件）。