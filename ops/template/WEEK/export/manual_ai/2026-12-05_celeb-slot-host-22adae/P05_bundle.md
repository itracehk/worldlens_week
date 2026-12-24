# 手工 AI 輸入包｜P05｜產品ID=2026-12-05_celeb-slot-host-22adae
生成：2026-12-05 01:11 CST
## 怎麼用（選配｜非唯一入口）

**手動正本：** `ops/template/WEEK/prompts/00_手動工序索引.md` — 工人失敗也照表手貼分檔即可。

1. 可整檔貼本 bundle 給外 AI；或改用手動索引只貼單檔 `選題prompt.md` 等。
2. 依【任務】產出 → 寫入【須寫入】路徑。
3. 可選：`ai_stage_emit.py --stage topic|narration --slug … --note manual_ai`。
4. 分鏡：本包內 **P05_分鏡外AI告示** ＋ **分鏡外AI再製prompt**（無 K05 bundle）。

**勿**把本包當口播。
## 須寫入（輸出｜跑完應有）
- （正路）goods/week/2026-12-05_celeb-slot-host-22adae/deliver/shot_pieces/shot_NN/（一鏡一電影文字＋媒體）
- goods/week/2026-12-05_celeb-slot-host-22adae/deliver/storyboard_memo_v14.md（flash_shot_pieces --assemble）
- goods/week/2026-12-05_celeb-slot-host-22adae/deliver/storyboard_compose.v1.json（同上｜LIFECYCLE workshop ③ 閘）
- goods/week/2026-12-05_celeb-slot-host-22adae/assets/storyboard_refs/（K05 本集資源副本）
- 各鏡 openart.md→plate.png；audio.mp3→movie.mp4；--merge-shots→yt_upload.mp4
- （旁路）deliver/storyboard_openart_batches/*.md→flash_storyboard_openart.py --doc <檔>
- （選配）ops/template/WEEK/export/manual_ai/2026-12-05_celeb-slot-host-22adae/P05_bundle.md

## 任務（SDK 同等殼）

```
你是 Worldlens OUT「匯報」工人。任務＝**P05 分鏡獨立件**（產品ID＝`2026-12-05_celeb-slot-host-22adae`）。

【開場必遵】
- YouTube `yt_upload`＝**combine of shots**（工人串接）；你**不**寫一支長片。
- **One shot = one small self-contained movie.** 每鏡自洽：旁白＋memo＋compose＋RES；關掉他鏡仍能單獨渲 `shot_NN.mp4`。
- 交件＝每鏡四件；**禁**只交整本 narration／整本 memo／整本 compose。

必讀（本包下文順序）：P05_分鏡外AI告示 → 分鏡外AI再製prompt → 分鏡memo寫作規範 → 分鏡prompt → short畫面佈局 → 分鏡合成機械軸。
輸入：topic/CURRENT.md＋audio/narration_v2_hormone.txt（參考切段；**輸出拆成每鏡旁白件**）。
輸出根：`goods/week/2026-12-05_celeb-slot-host-22adae/out_source/shot_pieces/`
- `_memo_header.md`（一次）
- 每鏡 `shot_NN/narration.txt`＋`memo.md`＋`compose.json`＋`res.md`
（階段章｜禁按日七鏡）

P05 分鏡（硬｜優先於你自創時間軸）：
6. **模型：** `yt_upload.mp4`＝各鏡小片串接；**一鏡＝一支自洽小電影**（旁白＋畫面＋RES 齊才能單獨審）。
7. **P05 二擇一：** **A2**＝整檔 `storyboard_memo_v14.md`＋整檔 `storyboard_compose.v1.json`（匯入後 export 拆鏡）；**或**每鏡四件件包。主檔（選題／講稿／標題）必分。**禁**半套。
8. **分鏡獨立製作→人眼審核→才合併全片**；你寫的是 N 個自洽單元，**不是**一次過連續全片／全片 master 動畫。
9. 產線＝每鏡 `shot_NN.mp4` 單獨出片審核 → 工人 `--merge-shots` 才寫 `yt_upload.mp4`。
10. **每一鏡時間零點都是 `00:00`**；圖層 2 與 JSON `in.at` 從該鏡 `00:00` 起；鏡標題 `（MM:SS–MM:SS）` 僅全片對講稿。
11. **禁** JSON：`duration_sec`、`global_in`／`global_out`、全片秒當 `in.at`；片長以口播 cue 為準。
12. slug 必與任務產品ID **一字不差**；件包放 `…/out_source/shot_pieces/`，匯入後工人 `--assemble` 組整檔。

勿生圖、勿 ffmpeg、勿 OpenArt CLI、勿「整片 235 秒連續合成」。
回覆先列目錄樹，再逐鏡四件全文。

```

## 本集現況（輸入｜已有檔）

### goods/week/2026-12-05_celeb-slot-host-22adae/topic/CURRENT.md｜選題正本

```
# 選題｜2026-12-05_celeb-slot-host-22adae
- **主角:** 貝爾納·阿爾諾 Bernard Arnault｜LVMH（路易威登集團）｜`bernard-arnault`
- **studio_title:** 阿爾諾 Arnault｜九十五歲與五子席｜國際視野匯報
- **階段名稱:** 掌門延任九十五歲與家族股權定錨（人手 LOCK 指定）
- **階段起訖:** 2026年11月25日（監管文件披露）— 2026年12月底（股東會表決）
- **主線一句:** 七十七歲奢侈品掌門將最高治理任期上限延至九十五歲，並透過控股合併把家族投票權定錨在百分之六十五點五五，終結外界對五位子女提前接班的猜測。
- **帶走候選:**
  - 一、公司章程可以隨實控人意願改寫，在絕對股權面前，接班時間表永遠由掌門人說了算。
  - 二、頂級奢侈品集團用長期家族控股鎖死方向盤，目的是防範外部資本趁代際交接時分拆品牌。
- **行業標籤:** 精品零售／跨國消費集團
- **階段要點清單:**
  - 五位子女全數進入集團核心崗位各據山頭，外界長期揣測接班順序與內部卡位。
  - 控股公司 Agache 監管文件正式披露，將執行合夥人年齡上限從八十五歲大幅放寬至九十五歲。
  - 阿爾諾自身任期比長子擔任迪奧執行長的退休紅線還多出十年，實質再掌舵十八年。
  - 十二月底啟動 Agache 與基督山迪奧集團合併案，將家族控股投票權鎖定在百分之六十五點五五。
  - 精品市場進入消費降溫保衛戰，掌門人選擇親自壓陣、不把權力過早交給二代試錯。
- **gate:** ①帝國席過（LVMH創辦人兼主席）｜②鎖喉帝國過（全球最大精品消費集團定價權）｜③華語熟臉過（LV與迪奧掌門）｜④肖像待確認（人手LOCK擴庫）｜⑥創辦人狠過（創辦人實控＋章程改寫延任十八年）

```

### goods/week/2026-12-05_celeb-slot-host-22adae/README.md｜集 README

```
# 阿爾諾 Arnault｜九十五歲與五子席

- 產品ID：`2026-12-05_celeb-slot-host-22adae`
- 標題：`阿爾諾 Arnault｜九十五歲與五子席｜國際視野匯報`
- 來源：掌門延任九十五歲與家族股權定錨（人手 LOCK 指定）
- 刀一句：七十七歲奢侈品掌門將最高治理任期上限延至九十五歲，並透過控股合併把家族投票權定錨在百分之六十五點五五，終結外界對五位子女提前接班的猜測。
- 講稿：`audio/narration_v2_hormone.txt`
- 肖像：重用 `bernard-arnault`
- 狀態表：WEEK_CATALOG.items["2026-12-05_celeb-slot-host-22adae"]（部件格）
- 追蹤：口令 **快訊產品列表** O25

```

### goods/week/2026-12-05_celeb-slot-host-22adae/assets/portrait_library_slug.txt｜肖像庫 slug

```
bernard-arnault

```

### goods/week/2026-12-05_celeb-slot-host-22adae/audio/narration_v2_hormone.txt｜講稿正本（K06 選配）

```
# 匯報｜阿爾諾｜掌門延任九十五歲與家族股權定錨｜聽眾＝八卦中產｜目標時長 230s｜橫板長片
[DA]全球最大奢侈品集團的掌門人，剛剛給自己簽了一張做到九十五歲的工作合約。|650
[CO]這個人是七十七歲的〔貝爾納·阿爾諾〕，也就是〔路易威登〕集團的創辦人兼主席。|500
[TR]這份最新公開的股東文件裡，其實只敲定了兩件大事。|450
第一件，他把控股公司的掌門人退休年齡上限，一口氣拉高到九十五歲。|550
第二件，他透過結構合併，把整個家族的投票權死死鎖在百分之六十五以上。|650
[DE]你可能平常不一定天天買精品，但這件事其實就貼在我們日常消費的價格標籤上。|500
只要你走進百貨公司一樓，從包包、香水、手錶到美妝連鎖店，背後幾乎都繞不開這家公司。|550
[$$]這幾年精品不斷漲價，一款經典包動輒漲到十幾萬台幣，定價權全握在這位老掌門手裡。|500
他決定誰能進一樓最好的櫃位，也決定高端消費的風向往哪裡吹。|650
[CO]過去這兩年，商界和媒體最愛追的豪門連續劇，就是他家五個孩子的接班大戲。|500
他有兩段婚姻、四個兒子跟一個女兒，現在五個子女全部被安排進集團最核心的品牌當高管。|550
大女兒掌管〔迪奧〕時裝，大兒子坐鎮頂層家族控股，三個小兒子分別掌握手錶、珠寶和〔路易威登〕男裝。|600
外界天天都在猜，老爸到底偏心哪一位，甚至還傳出他每月舉辦家族午餐會，像面試一樣考驗五個孩子。|600
[AD]就連他自己過去定下的公司規矩，都白紙黑字寫著最高領導人滿八十五歲就得交出大權。|650
[DA]結果就在這幾天，一份最新的監管文件直接打破了所有人的眼鏡。|450
他趁著十二月底召開股東會前夕，正式修改了頂層控股公司〔Agache〕的公司章程。|550
[$$]原本八十五歲的退休紅線，被直接改寫成九十五歲。|500
這是什麼概念呢，今年七十七歲的〔阿爾諾〕，等於當眾宣布自己還要再掌舵整整十八年。|600
[CO]更耐人尋味的是，他自己大兒子在〔迪奧〕擔任執行長的年齡上限，依然維持在八十五歲。|550
換句話說，老爸在最頂層坐鎮的年限，比親生兒子在一線帶兵的退休線還要多出整整十年，誰也別想提前搶位子。|650
[TR]為了確保這十八年裡沒有任何外人或子女能聯手翻盤，他同時啟動了第二道防線。|500
他把家族最上層的〔Agache〕控股公司，跟底下的〔基督山迪奧〕集團進行合併重組。|550
[$$]經過這一輪股權調整，整個家族握有的投票權比例，被精準鎖定在百分之六十五點五五。|550
在商業規則裡，只要投票權接近三分之二門檻，任何重大的公司決策都是掌門人說了算。|500
[DE]不過，老掌門選擇在這個時間點親自壓陣，背後其實也有難吞的現實壓力。|500
全球精品市場在經歷了前幾年的瘋狂漲價之後，這兩年明顯感受到中產階級消費降溫的寒意。|550
連最核心的皮具和時裝部門，銷售成長都比過去慢了下來，股價也經歷了一波不小的震盪。|550
在業績最需要穩住軍心的時候，把價值數千億美元的跨國帝國交給二代去試錯，他誰都不放心。|650
[TR]聽完這整個階段的定案，今天幫你理出兩件最值得記住的事。|500
[DA]第一件，在絕對的股權結構面前，所謂的接班時間表，永遠是掌門人自己說了算。|550
章程是人寫的，只要手裡握有超過六成五的投票權，五個孩子就算各據山頭，退休年齡照樣可以往後延十八年。|600
[$$]第二件，面對大環境的消費逆風，頂級豪門寧可延後交棒，也要先把方向盤死死鎖在創辦人手裡。|550
對我們一般消費者來說，這意味著未來幾年精品的定價策略與品牌收縮，依然會維持這位老掌門一貫強硬的作風。|650

```

### ops/template/WEEK/WEEK_CATALOG.json → items["2026-12-05_celeb-slot-host-22adae"]

```json
{
  "run": "2026-12-05_celeb-slot-host-22adae",
  "stage": "draft",
  "updated_at": "2026-12-04T16:31:05Z",
  "narration_uri": "goods/week/2026-12-05_celeb-slot-host-22adae/audio/narration_v2_hormone.txt",
  "portrait": {
    "library_slug": "bernard-arnault",
    "file_uri": "goods/week/2026-12-05_celeb-slot-host-22adae/assets/portrait.jpg",
    "source_uri": null,
    "attribution_uri": null,
    "meta_uri": null,
    "prompt_uri": null,
    "openart_history_id": null,
    "openart_resource_id": null
  },
  "deliver": {
    "vertical_uri": null,
    "thumb_uri": null,
    "title_desc_uri": "goods/week/2026-12-05_celeb-slot-host-22adae/deliver/week_yt_title_desc.txt",
    "cover_preview_uri": null,
    "video_uri": null
  },
  "youtube": {
    "video_id": null,
    "watch_uri": null,
    "studio_uri": null,
    "privacy": null,
    "upload_status": null,
    "thumb_status": null,
    "title": null,
    "studio_synced_at": null
  },
  "channel_key": null,
  "channel_keys": [],
  "channel_id": null,
  "youtube_by_channel": {},
  "upload_history": [],
  "narration_archive": [
    {
      "uri": "goods/week/2026-12-05_celeb-slot-host-22adae/audio/archive/narration_v2_hormone_REV_20261204T161120Z.txt",
      "saved_at": "2026-12-04T16:11:20Z",
      "note": "WEEK_FULL arn95a→22adae",
      "kind": "redo_snapshot",
      "source_uri": "goods/week/2026-12-05_celeb-slot-host-22adae/audio/narration_v2_hormone.txt",
      "part": "narration"
    },
    {
      "uri": "goods/week/2026-12-05_celeb-slot-host-22adae/audio/archive/narration_v2_hormone_REV_20261204T161120Z.txt",
      "saved_at": "2026-12-04T16:11:20Z",
      "note": "WEEK_FULL arn95a→22adae",
      "kind": "write_snapshot",
      "source_uri": "goods/week/2026-12-05_celeb-slot-host-22adae/audio/narration_v2_hormone.txt"
    },
    {
      "uri": "goods/week/2026-12-05_celeb-slot-host-22adae/audio/archive/narration_v2_hormone_REV_20261204T161130Z.txt",
      "saved_at": "2026-12-04T16:11:30Z",
      "note": "external_ai_import",
      "kind": "redo_snapshot",
      "source_uri": "goods/week/2026-12-05_celeb-slot-host-22adae/audio/narration_v2_hormone.txt",
      "part": "narration"
    },
    {
      "uri": "goods/week/2026-12-05_celeb-slot-host-22adae/audio/archive/narration_v2_hormone_REV_20261204T161130Z.txt",
      "saved_at": "2026-12-04T16:11:30Z",
      "note": "external_ai_import",
      "kind": "write_snapshot",
      "source_uri": "goods/week/2026-12-05_celeb-slot-host-22adae/audio/narration_v2_hormone.txt"
    },
    {
      "uri": "goods/week/2026-12-05_celeb-slot-host-22adae/audio/archive/narration_v2_hormone_REV_20261204T163053Z.txt",
      "saved_at": "2026-12-04T16:30:53Z",
      "note": "還原選題條列",
      "kind": "redo_snapshot",
      "source_uri": "goods/week/2026-12-05_celeb-slot-host-22adae/audio/narration_v2_hormone.txt",
      "part": "narration"
    },
    {
      "uri": "goods/week/2026-12-05_celeb-slot-host-22adae/audio/archive/narration_v2_hormone_REV_20261204T163053Z.txt",
      "saved_at": "2026-12-04T16:30:53Z",
      "note": "還原選題條列",
      "kind": "write_snapshot",
      "source_uri": "goods/week/2026-12-05_celeb-slot-host-22adae/audio/narration_v2_hormone.txt"
    },
    {
      "uri": "goods/week/2026-12-05_celeb-slot-host-22adae/audio/archive/narration_v2_hormone_REV_20261204T163104Z.txt",
      "saved_at": "2026-12-04T16:31:04Z",
      "note": "external_ai_import",
      "kind": "redo_snapshot",
      "source_uri": "goods/week/2026-12-05_celeb-slot-host-22adae/audio/narration_v2_hormone.txt",
      "part": "narration"
    },
    {
      "uri": "goods/week/2026-12-05_celeb-slot-host-22adae/audio/archive/narration_v2_hormone_REV_20261204T163104Z.txt",
      "saved_at": "2026-12-04T16:31:04Z",
      "note": "external_ai_import",
      "kind": "write_snapshot",
      "source_uri": "goods/week/2026-12-05_celeb-slot-host-22adae/audio/narration_v2_hormone.txt"
    }
  ],
  "topic_archive": [],
  "audio_archive": [],
  "video_archive": [],
  "portrait_run_archive": [],
  "last_error": null,
  "lifecycle": {
    "cur_no": 2,
    "cur_key": "narration",
    "topic_payload": {
      "studio_title": "阿爾諾 Arnault｜九十五歲與五子席｜國際視野匯報",
      "gate_check": null,
      "vs_public": null,
      "hooks": [],
      "risks": null,
      "k01_at": "2026-12-04T16:30:53Z",
      "k02_at": null,
      "slot_reserved_at": "2026-12-05T00:08:38.612804+08:00",
      "slot_note": "flash_open_product",
      "knife_summary": "七十七歲奢侈品掌門將最高治理任期上限延至九十五歲，並透過控股合併把家族投票權定錨在百分之六十五點五五，終結外界對五位子女提前接班的猜測。",
      "topic_brief": "掌門延任九十五歲與家族股權定錨（人手 LOCK 指定）"
    }
  },
  "product_code": "匯報",
  "topic_note": "還原選題條列",
  "title": "阿爾諾 Arnault｜九十五歲與五子席｜國際視野匯報"
}
```

### runs/HANDOFF.md（節錄）

```
# 交接｜2026-11-27｜事件 DB・火警・紀錄工人

> **用途：** 本檔＝**開新 chat 接上次尾巴**（複製開場、收口表、`## 產線現況`）。對話細節在 **`chatlogs/`**（口令 handoff 時各寫一份）；收口表只鏈 chatlog，不重複長問答。  
> **菜單：** `python3 ops/system/command_menu_print.py --html --open`  
> **庫：** flash `ops/template/WEEK/WEEK_CATALOG.json`｜~~匯報~~ 已移除（2026-11-30｜`runs/WEEK_DECOMMISSION.md`）  
> **片輸出樹：** `goods/week/<slug>/`｜刪片 `trash/`｜`runs/` 僅管理｜正本 `docs/DATA_LAYOUT.md`  
> **主機／並行正本：** `docs/HOST_AND_GLOBAL.md`｜`runs/HOST_CATALOG.json`（僅 host_id+status）｜`ops/host/<id>/host-detail.json`｜`ops/host/<id>/HOST_JOBS.conf`

## 下一 chat｜複製開場

```
讀 runs/HANDOFF.md｜chatlogs/2026-12-05_0048_manifest聯集.md｜thinkings/2026-12-05_0048_manifest聯集.md。
主集 2026-12-05_celeb-slot-host-22adae｜阿爾諾｜6 鏡｜`# 選題｜` 條列 CURRENT｜memo 滿幅實底 #F6F3EC＋assemble｜library bernard-arnault。
外 AI 總包正本：ops/template/WEEK/export/WEEK_FULL_bundle.md（PROMPT_MANIFEST 27 檔聯集；改門牌後 --slug _open_product_ --step FULL --write）。廢 manual_ai/<slug>/FULL_bundle.md。
本集 P05：export/manual_ai/2026-12-05_celeb-slot-host-22adae/P05_bundle.md（已重產）。
參考 workshop：2026-12-02_celeb-slot-host-f27b4d（goods 仍舊透明殼範例；勿再套）。
匯入：out_source／WEEK_FULL→import（選題保留原文版型）；手改 O25 存檔前 archive。
下一動：22adae workshop ③ openart/mp3/mp4→merge；可選同步 shot_*/compose.json PLATE 0,0,1920,1080。
```

## 本 chat｜收口（manifest聯集｜2026-12-05 00:48）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-05_0048_manifest聯集.md` |
| **策略** | `thinkings/2026-12-05_0048_manifest聯集.md` |
| **bundle** | 改正本→重產 FULL（27 parts）；舊 FULL archive REV_20261204T164759Z |
| **工人** | `manifest_prompt_paths` 僅 manifest 聯集；22adae P05_bundle 重產 |
| **門牌** | P05 三檔入 manifest；索引／外 AI 通路指向 WEEK_FULL_bundle |

**下一動：** 22adae 製片③；改 prompt 必重 bundle。

## 本 chat｜收口（匯入手改｜2026-12-05 00:26）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-05_0026_匯入手改.md` |
| **策略** | `thinkings/2026-12-05_0026_匯入手改.md` |
| **22adae** | WEEK_FULL→unpack+import｜6 鏡｜K01 CURRENT 表格｜總包 archive |
| **工人／UI** | `flash_week_full_unpack`｜import 雙路｜LC 表渲染｜手改編輯器+archive 存檔 |
| **門牌** | WEEK_FULL 外 AI 文案｜選題 K01 版型｜FULL bundle 重產 |

**下一動：** 22adae 製片 workshop ③；分檔匯入／手改並行可用。

## 本 chat｜收口（Studio封面｜2026-12-04 22:47）

| 項 | 內容 |
|---|---|

（僅前 48 行；共 1966 行）

```

## 規範與 prompt 正文（本步必要｜已裁 PRODUCT_SHEET／整包門牌）

### ops/template/WEEK/prompts/快訊產品通路prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/快訊產品通路prompt.md｜匯報規格｜sync -->
# 快訊產品通路

- **代號（clone 宿主）：** 快訊｜**設計規格＝匯報長片**（橫板＞180s）
- **產品ID：** `WEEK_RUN_SLUG` → `goods/week/<id>`｜庫 `WEEK_CATALOG.json`
- **對外標題：** `〔名〕｜國際視野匯報`（**禁**標題圈「的一週」；口播可說這一週）
- **預設上架：** **private**（改 public 須明示）
- **交付物：** `narration_*.txt`｜`listen_*.mp3`｜橫板 mp4（YT＝多鏡 `shot_NN` 串接）｜P05 `deliver/shot_pieces/shot_NN/` 四件包｜`week_thumb.jpg`｜`week_yt_title_desc.txt`

# PROMPT｜匯報｜P00 產品與聽眾

你做 **「匯報」**：`國際視野｜匯報長片` 系列的橫板 YouTube 備忘節目。

## 產品硬規格

| 項 | 規格 |
|---|---|
| 代號 | 匯報 |
| 形態 | 橫板 16:9，**1920×1080**，成片時長＝口播（必 **＞180s**，目標約 **210–280s**） |
| 題材 | **帝王／豪門家族宮鬥**優先｜須**已落地的階段性結果**（見 `選題prompt.md`）；**廢 top10 白名單** |
| 跨工單名 | `匯報-xxx`（xxx＝主角短名） |
| Studio【標題】 | `〔中文名〕｜權力短標雙拍｜國際視野匯報`（例：`阿爾諾 Arnault｜九十五歲與五子席｜國際視野匯報`；禁 Neg／禁「的一週」） |
| 上架預設 | **private**（改 public 須決策者明示） |

## 目標客戶（聽眾）

- **八卦中產**：有消費力與商業常識；要聽「豪門體面底下的人性博弈與繼承算計」，不是分析師講堂或枯燥財報課。
- 要懂：這人是誰、**本階段結論是什麼**、跟自家荷包／消費哪裡有
- **禁**用文人標籤當題名；**禁**自報「我是某某頻道」開場。

## 內容邊界

- 只做：**公開報導、公開行程、已公開口徑**。
- **非判決、非投資建議**（免責可寫說明欄，少念口播）。
- **禁**扮公司內部秘書（「我們董事會／我們公司／先生交代我」）。
- **禁**審私生活細節；**禁**硬湊（無階段性結果 → **SKIP，不做本集**）。
- **禁**把調查中／聽證預告／純股價波動當全片主幹（可一句「下階另篇」）。
- **AI 算力不是每日必須品**（見 `選題prompt.md`）：無階段收束勿跟算力／晶片頭條；聽眾要豪門博弈，不是算力日報。

## 品牌（硬）

- 標題／封面／清單名／系列名：**禁** `××的一週`、`名人一週`。
- **「一週」：標題圈禁、內文不禁**——口播／講稿／說明正文可寫「這一週、最近一週、一週備忘」。

## 改版現況

曾有一批 public 長片因封面／標題不佳下架改版。**再發須走 P07 改版檢查清單**。

## 每集交付物（可映射到你方 DAM）

| 產物 | 用途 |
|---|---|
| `narration_*.txt` | 講稿正本 |
| `listen_*.mp3` | TTS 試聽（驗＞180s） |
| `preview_memo_*_full.mp4` | 橫板成片 |
| `week_thumb.jpg` | 封面 1280×720 |
| `week_yt_title_desc.txt` | 【標題】／【說明】／【標籤】 |

## 工序鏈（邏輯）

選題 → 鎖題 → 寫稿 → 文稿過 → 錄音 → 錄像 → 上載（private）→ 封面 → 改 public（若批准）


```

### ops/template/WEEK/prompts/00_手動工序索引.md

```
<!-- 正本：ops/template/WEEK/prompts/00_手動工序索引.md｜手改優先｜2026-12-01 -->
# WEEK 手動工序索引（正路）

**原則（硬）：**

1. **每道工序＝獨立 `*prompt.md`**，直接編輯即可；**不依賴** Cursor、SDK、bundle 工人。
2. **`ops/template/WEEK/export/manual_ai/<slug>/*_bundle.md`** ＝**選配中間產物**（template 內整合 `prompts/`＋本集現況；與分散上傳分檔**等價**）；產不出 bundle 照常手貼分檔。
3. **禁**把 `COMPOSED_FULL`／整包 `prompts/` 當唯一入口（易卡 token、難手改）。
4. **可**在 Google AI **上傳整包 `prompts/`** 模擬完整產線、產出**同路徑**檔文再匯入——見 `GoogleAI模擬產線prompt.md`（與 bundle 無關）。

---

## 工序 → 手貼檔（最少集）→ 產出

| 序 | 工序 | 口令／階 | **手動貼給外 AI 的檔**（依序） | 寫回本機路徑 |
|---|---|---|---|---|
| 0 | 共通 | — | `快訊產品通路prompt.md`（P00） | （腦內／備忘） |
| 0b | **開產品·外AI** | **K00 FULL** | 上傳 **`export/WEEK_FULL_bundle.md`**（`flash_manual_ai_bundle.py --slug _open_product_ --step FULL --write`；正文＝`PROMPT_MANIFEST` 全文）｜**廢** `manual_ai/<slug>/FULL_bundle.md` | 見 `GoogleAI模擬產線prompt.md` 匯入 |
| 1 | 選題 | **L01**／**L11** 外AI | `白名單prompt.md`（主角門檻｜廢top10）→ `選題prompt.md`（豪門宮鬥軸）｜bundle＝`匯報外AI選題` | `goods/week/<slug>/topic/CURRENT.md` |
| 2 | 寫稿 | **L03**／**L13** 外AI | `寫文稿prompt.md` → `禁詞prompt.md`｜bundle＝`匯報外AI寫稿` | `goods/week/<slug>/audio/narration_v2_hormone.txt` |
| 3 | 分鏡 | **L35** `匯報分鏡` | `P05_分鏡外AI告示.md` → `分鏡外AI再製prompt.md` → `分鏡prompt.md` → `分鏡memo寫作規範.md` → `short畫面佈局prompt.md` → `分鏡合成機械軸.md`｜或 `--step P05` | `out_source/shot_pieces/`（正路）／組回 `storyboard_memo_v14.md` |
| 3b | 頭像（畫面） | **K06** | `AI頭像製作prompt.md`｜bundle＝`--step K06`（外AI頭像） | `assets/portrait.jpg` |
| 4 | 歌詞／時軸 | P04 | `歌詞prompt.md`（文稿過過＋錄音後） | `deliver/lyrics_week.ass` 等（工人） |
| 5 | 封面 | M03 | `short封面佈局prompt.md` | `deliver/week_thumb.jpg`（工人） |
| 6 | 發佈 | L07 | `發佈prompt.md` | `deliver/week_yt_title_desc.txt` |

**附檔（選貼，不進 bundle 也行）：**

- 本集 `topic/CURRENT.md`／`narration_*.txt`（K03、P05 必帶現況）

---

## Google AI 全檔模擬（昨晚式）

1. 開 `GoogleAI模擬產線prompt.md` → 複製「開場殼」＋填入產品ID／工序。
2. 上傳 `prompts/` 分檔（或 `flash_prompt_io.py --export-dir` 匯出包）。
3. 要 Gemini 交 **`WEEK_FULL_<slug>….md` 單檔多段**（`## FILE:`｜見 `GoogleAI模擬產線prompt.md`）；丟 `out_source/` 後 `flash_week_full_unpack.py --import`。
4. 詳匯入＝該檔「匯回本機」；舊「每段 ### 路徑」僅相容手貼單檔。

## 外 AI 一輪怎麼開（無 bundle｜省 token）

1. 新對話；第一段貼 **P00**（可先貼「本集產品ID=…」一句）。
2. **只做一工序**——例選題：貼 `白名單prompt.md`＋`選題prompt.md`＋（可選）現有 `CURRENT.md`；下指令：「產出 topic/CURRENT.md 版型」。
3. 寫稿：**另開對話**較穩；貼 `寫文稿prompt.md`＋`禁詞prompt.md`＋**已定** `CURRENT.md`。
4. 分鏡：**另開**；貼 `分鏡prompt.md`＋`short畫面佈局prompt.md`＋講稿全文或路徑內容。
5. 本機登記（可選）：`ai_stage_emit.py --stage topic|narration --slug … --note manual_ai`

---

## bundle.md（選配）

| 若… | 則… |
|---|---|
| O25 **執行產生 bundle**＋**在 Finder 顯示**（須 o25-exec） | **全流程**＝`export/WEEK_FULL_bundle.md`；**單步**＝`export/manual_ai/<slug>/K01|K03|P05_bundle.md`（**無** per-slug `FULL_bundle`） |
| 工人失敗／路徑錯／不想跑 | **忽略**；用本檔手貼表即可 |
| 想改規則 | **只改** `prompts/*.md`；bundle 下次產生會跟新正文（非反過來） |

CLI（選配）：`python3 ops/template/WEEK/flash_manual_ai_bundle.py --slug <id> --step K01|K03 --write`

**尚無：** `K05` 專用 bundle；分鏡用手貼 `分鏡prompt.md`＋`short畫面佈局prompt.md`。

---

## 分檔清單（全在 `ops/template/WEEK/prompts/`）

見 `../PROMPT.md` 表｜`PROMPT_MANIFEST.json`。  
**手動入口＝本檔**；門牌表＝索引。

## 產品口徑速記（2026-12-01）

- **豪門宮鬥軸**｜聽眾＝八卦中產｜**階段性結果**才出片；無結果 SKIP。
- 文稿／分鏡：**階段章**；禁按日七鏡週記模板。
```

### ops/template/WEEK/prompts/分鏡prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/分鏡prompt.md｜匯報 P05｜2026-12-04｜16:9 滿幅實底 #F6F3EC＋公開資源 URI -->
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
- **動畫友善（硬｜2026-12-04）：** ffmpeg **圖層 1**＝滿幅 `#F6F3EC`；OpenArt 主視覺改 **同色滿幅實底**（透明 PNG 常失敗／破邊）。圖層 2＝`RES-xx` 等仍可透明疊加；滑入／生長由 compose `effect` 處理。

## 靜幀畫布（硬｜2026-12-04）

- **比例（硬）：** **橫板 16:9**＝**1920×1080**（YouTube 橫片安全區）；**廢** 1:1 滿幅中卡生圖。各鏡同一比例。
- **生圖＝畫布實底（硬）：** OpenArt 輸出 **滿幅實底 `#F6F3EC`／RGB(246,243,236)**（與 ffmpeg 圖層 1 同色）；**禁**透明／RGBA 鏤空／棋盤格／純白底。
- **構圖（硬｜寫進 Prompt 用白話，禁座標公式）：** 主視覺偏上與中部、底部留白給 ASS 歌詞；勿縮成小方塊置中。**禁**把 `x∈…`、`1920×1080 PNG`、解析度／檔名等**規格字畫進畫面**（模型會當正文繪出）。compose 落點 px 只寫在 **圖層 2／JSON**（見 `分鏡合成機械軸.md`），**不寫進** AI 視覺 Prompt。
- **雙時鐘（硬）：** 鏡標題 `（MM:SS – MM:SS）`＝**全片**錨點；**圖層 2** 與 compose JSON `layers[].in.at`＝**本鏡 `00:00` 起**（全片 `03:26`、本鏡自 `03:12`→圖層 2 寫 `00:14`）。「動畫節奏」可括註全片時間供編輯。
- **入庫／成片（硬）：** OpenArt → **`shot_pieces/…/plate.png`** 登 **`SHOT-NN-PLATE`**；ffmpeg **圖層 1**＝`#F6F3EC`；**圖層 2**＝盤與 `RES-xx` 的 `in`/`out`＋**`x y w h` px 落點**（見 `分鏡合成機械軸.md`）。
- **疊圖落點（硬）：** 圖層 2／JSON **必寫整數 `x` `y`**（`SHOT-NN-PLATE` 與 `RES-*` 同）；建議 `w` `h`。**禁**工人默認居中／`0:0`；**禁**只寫「右上角嵌入」不給座標。
- **lib_id（硬）：** compose `resources.*.lib_id`＝**主檔 MD5（32 hex）**；memo **rid 仍 `RES-01`…**；禁把庫目錄 `RES-000005` 當 lib_id（`resources_sync_goods` 不符＝FAIL）。
- **橫向 logo xywh：** SpaceX 類字標 **`h≥80`**、`w` 按約 8∶1（例 `400×80`）；角標 **`w=h` 160–220** 另寫一行，與字標勿重疊。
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

> 扁平商業資訊圖元素（非抽象藝術、非無字 logo），16:9 橫板滿幅資訊圖，實底畫布色 #F6F3EC 奶油米（禁透明底、禁棋盤格、禁純白底）。主視覺偏上與中部、底部留白給字幕；勿縮成小方塊置中。字級硬規（必守）：標題超大粗體置頂；標題下三條要點字級加大（約標題六至七成）、禁細小字；圖表錨點與數字粗體大標；手機可讀。**上方居中超大標題「……」（必畫字）。標題下三條大字要點「①…」「②…」「③…」（必畫字）。**中部：（具體圖表＋每節點繁中大字標籤／數字，必畫字）。可選同段寫「右上角嵌入參考圖」＋ HTTPS（memo 一稿）；OpenArt 工人送前自動剝離，頭像／logo 由 **圖層 2**＋compose 疊。低飽和海軍藍／霧金／鼠尾草。無描邊外框。繁中大字清晰可讀、資訊完整。Flat infographic on solid cream canvas #F6F3EC. Do NOT paint resolution, coordinates, or file-format text into the image.

## 每鏡欄位

```markdown
## 分鏡 N｜〔段名〕（00:00 – 00:xx）
- **對應講稿**：…
- **UI 版面配置與動畫拆層**：
  - **背景板**：`#F6F3EC`（ffmpeg｜非生圖）
  - **OpenArt 資源**：`SHOT-NN-PLATE`｜標題＋①②③＋主圖表（滿幅實底 `#F6F3EC`）
  - **圖層 2（進出背景板｜本鏡 0:00）**：`00:00` 起 ＋ `SHOT-NN-PLATE` 或 `RES-xx` ＋ `effect` ＋ **`x y w h` px**
  - **動畫節奏建議**：與圖層 2 逐條對齊…
  - **成片底欄**：…
- **AI 視覺生成 Prompt**：（套固定殼；16:9 滿幅實底 `#F6F3EC`；可含嵌入 URI 全句；**須入畫**；**禁**透明底；**禁**把座標／解析度規格字畫進圖）
```

## 結尾鏡

- 「結尾｜帶走這兩件」；左右雙欄「01／02」；欄內寫入兩條帶走要旨（可讀短句｜大字）。

## 資源編號（硬｜2026-12-03｜雙層）

| 層級 | 格式 | 用途 |
|------|------|------|
| **工作區庫** | `RES-NNNNNN`（**六位**） | 目錄 `resources/RES-000005/`＋`source.*`＋`META.md` |
| **本集 compose** | `RES-01`…`RES-99`（兩位連號） | memo 檔首表、JSON `resources` 鍵、`shots[].layers[].rid` |
| **肖像掛庫** | `library_slug`（例 `elon-musk`） | 對應庫目錄 `kind=portrait`；**不等於**集內 `RES-01` |

- compose 每一條 `RES-xx` **必附** `lib_id`＝工作區六位號；`local_ref`＝**僅**集內 `assets/…`（**禁**指 `resources/`）。
- memo 檔首只寫 **集內** `RES-01`＋HTTPS；庫號由 K05／`resources_sync_goods` 對表，勿在 memo 混寫六位號。
- **禁資源 DB（硬）：** 真相＝碟上目錄＋META；手測改庫後跑 sync（可 `--refresh-from-library`）；合成只吃集內 `local_ref`。
- OpenArt 盤：`SHOT-NN-PLATE` → `deliver/storyboard_frames/shot_NN.png`。

## 機械軸（硬｜2026-12-03｜合成工人）

- **必交付：** `deliver/storyboard_compose.v1.json`（schema 見 `分鏡合成機械軸.md`）。
- memo 內 **叙述** 可保留；**入出點／effect** 只認 JSON `shots[].layers[].in|out`。
- 每個 `RES-xx`（＋`lib_id`）、每鏡 `SHOT-NN-PLATE` 先入庫／抄入本集 `assets`，再被 layers 引用。
- 工人：`flash_storyboard_compose_intake.py --validate` → `resources_sync_goods.py`。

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
```

### ops/template/WEEK/prompts/分鏡合成機械軸.md

```
<!-- 正本：ops/template/WEEK/prompts/分鏡合成機械軸.md｜P05 合成工人｜2026-12-03 -->
# P05｜分鏡合成機械軸（工人唯一可執行格式）

## 分工（硬）

| 給人看 | 給工人看 |
|--------|----------|
| `storyboard_memo_v14.md` 叙述、講稿對照、OpenArt 長 Prompt（**一稿不改**） | **`deliver/storyboard_compose.v1.json`**（本檔 schema） |
| 檔首 `RES-xx` 總表；鏡內 **圖層 2** ＝**所有動態疊進背景板的進出** | **每鏡 `layers[]`** 必含 `in` / `out` 時間與 `effect`（含 `SHOT-NN-PLATE`） |
| Prompt 可含嵌入 URI（人眼） | OpenArt 送前剝 URI；疊加只認 compose |

## 圖層語意（硬｜memo ↔ compose）

| 名稱 | 是什麼 | compose 怎麼寫 |
|------|--------|----------------|
| **背景板**（memo 勿叫「圖層 1 生圖」） | ffmpeg `color`＝`canvas.bg`（例 `#F6F3EC`） | **不**進 `layers[]` |
| **OpenArt 滿幅資訊圖** | 本集 `shot_pieces/…/plate.png` 或 `storyboard_frames/shot_NN.png`；**實底 `#F6F3EC`**；登記 **`SHOT-NN-PLATE`** | `resources` 一筆 ＋ `layers[]` 一筆（`in`/`out`/`effect`；常 **滿幅 1920×1080**） |
| **圖層 2（動態合成）** | 公開／庫資源 `RES-xx` **以及** OpenArt 盤的時序、運鏡叙述 | **每一條**動態元素（含 `SHOT-*`、含 `RES-*`）→ `shots[].layers[]` |

**禁**只靠「圖層 2 淡入 `RES-01`」自然語言跑合成；**缺 OpenArt 盤的 `layers[]` 進出**＝與背景板脫節。無 compose JSON＝工人 **MISS**。寫 memo：**`分鏡memo寫作規範.md`**。

### 實底與疊加（硬｜2026-12-04）

- **圖層 1：** ffmpeg **背景板** `canvas.bg`＝`#F6F3EC`（合成底）。
- **OpenArt `SHOT-NN-PLATE`：** **滿幅實底 `#F6F3EC`**（與圖層 1 同色）；主標題①②③＋圖表**須入畫**；**禁**透明／RGBA 鏤空／棋盤格。
- **圖層 2 其餘素材：** `RES-xx` 等 **透明 PNG／SVG** 疊在盤上；肖像＝`crop: circle` 或小塊圖。
- **舊片相容：** `WEEK_STORYBOARD_CREAM_FILL=1`／透明舊盤僅救舊 `goods`；**新寫禁透明主盤**。

## 審片／試剪正本（硬）

- **正確作法**＝`deliver/storyboard_compose_preview_<秒數>s.mp4`（`week_capcut_worker --compose-overlays --preview-sec N` → `week_storyboard_compose_render`）。
- 含：**圖層 1 ffmpeg 背景板** ＋ **OpenArt 盤 `in/out`** ＋ **RES 疊層**（與 `storyboard_compose.v1.json` 同一時鐘）；例：鏡 1 試看 `…_34s.mp4`。
- **旁路試剪**＝`storyboard_capcut_preview.mp4`（xfade 換鏡、無鏡內 RES）；僅粗看節奏／歌詞，**不作**成片審核依據。

## 產物路徑

- `goods/week/<slug>/deliver/storyboard_compose.v1.json`
- 工作區庫：`resources/RES-NNNNNN/`（六位｜`META.md`＋`source.*`）
- 本集副本：`goods/week/<slug>/assets/storyboard_refs/`＋對應 `RES-xx.META.md`
- OpenArt 成片：`deliver/storyboard_frames/shot_NN.png` → `SHOT-NN-PLATE`

## Schema：`worldlens.storyboard_compose/v1`

```json
{
  "schema": "worldlens.storyboard_compose/v1",
  "slug": "<產品ID>",
  "canvas": { "w": 1920, "h": 1080, "bg": "#F6F3EC", "fps": 25 },
  "resources": {
    "RES-01": {
      "reuse_key": "elon-musk-royal-society-crop",
      "kind": "commons",
      "uri": "https://upload.wikimedia.org/wikipedia/commons/3/34/Elon_Musk_Royal_Society_%28crop2%29.jpg",
      "title": "馬斯克肖像",
      "license_note": "Commons｜署名見 META",
      "lib_id": "RES-000001",
      "local_ref": "assets/storyboard_refs/RES-01.jpg"
    },
    "SHOT-01-PLATE": {
      "reuse_key": "openart-2026-12-02-shot-01",
      "kind": "openart_plate",
      "uri": "deliver/storyboard_frames/shot_01.jpg",
      "title": "鏡1 OpenArt 滿幅資訊圖（本集專用）"
    }
  },
  "shots": [
    {
      "id": 1,
      "name": "開場｜雙軌定案總覽",
      "t0": "00:00.000",
      "t1": "00:34.000",
      "layers": [
        {
          "rid": "SHOT-01-PLATE",
          "z": 10,
          "x": 448,
          "y": 28,
          "w": 1024,
          "h": 1024,
          "in": { "at": "00:00.000", "effect": "fade", "dur_sec": 0.3 },
          "out": { "at": "00:34.000", "effect": "cut", "dur_sec": 0 }
        },
        {
          "rid": "RES-01",
          "z": 20,
          "x": 1680,
          "y": 56,
          "w": 268,
          "h": 268,
          "crop": "circle",
          "in": { "at": "00:04.000", "effect": "fade", "dur_sec": 0.5 },
          "out": { "at": "00:32.000", "effect": "fade", "dur_sec": 0.3 }
        }
      ]
    }
  ]
}
```

### 欄位（硬）

- **時間（硬｜本鏡 0:00）：** 表頭 `（MM:SS–MM:SS）`＝全片編輯錨點；**`layers[].in.at` / `out.at` 一律寫本鏡相對**（`00:00` 起）。例：分鏡 7 表頭 `03:12–03:55`，動畫 `03:26`→JSON **`00:14`**。工人合併＝**每鏡獨立渲染再 concat**；片長＝該鏡口播 cue 實長（**禁**全片時間比例縮放）。
- **動畫結束≠鏡結束（硬）：** `out.at` 僅標 **運鏡／進場結束**；口播 cue 更長時，合成 **凍結畫面**至 cue 結束（各分鏡 mp4 須含完整口播，合併才連得上）。
- **口播切鏡（硬）：** 逐鏡 `--render-shots` **唯** memo **`對應講稿`** 對齊 TTS chunk；**禁**表頭 `（00:00–00:xx）` 時間比例／權重四捨五入切分；對齊失敗＝`FAIL` 停線；漏句＝分割錯。
- **鏡長（硬）：** 每鏡口播＝`cues[本鏡首chunk]` 至 **`cues[下一鏡首chunk]`**（含末句 pause）；**禁**只卡上一 chunk 的 `wav` 結束秒（易切掉句尾如「另篇再報」）。
- **OpenArt 圖片區（px）：** 生圖階段訂 **x∈[40,1840] y∈[40,820]**；合成**不裁切、不縮放** OpenArt（`shot_*` 原像素疊上；`WEEK_COMPOSE_PLATE_SCALE=1` 才走舊 scale 路徑）。
- **落點（硬｜外 AI 必寫）：** **每條 `layers[]`（含 `SHOT-NN-PLATE` 與 `RES-*`）** **必**整數 **`x` `y`**；`w` `h` 建議與疊圖實檔像素一致（盤通常 1024×1024）。memo 圖層 2 **同數**。工人**只**用 JSON xy；**禁**默認居中／`0:0`；**禁**新稿只寫 anchor／w_pct。
- **橫向字標（例 RES-02 SpaceX）：** **`h` 建議 ≥80**；`w` 依 logo 橫縱比（約 **7–9∶1**）。角標方形 **`w=h` 160–220** 與字標**分層**落點，勿共用同一小框。
- **anchor（舊稿相容）：** 缺 xywh 時才用 `top-right` 等枚舉；新外 AI 交件 **勿依賴**。
- **effect（枚舉）：** `cut`｜`fade`｜`slide_left`｜`slide_up`｜`scale_in`｜`ken_burns`（僅 `openart_plate`）。
- **kind：** `commons`｜`openart_plate`｜`vector`｜`icon`｜`chart`（登記用；肖像可另 `portrait` 併入庫）。
- **reuse_key：** 全 OUT 唯一、可複用；缺則工人由 URI 指紋生成。
- **lib_id（硬）：** **主檔 MD5**（32 位小寫 hex，＝集內 `local_ref` 檔案內容指紋）；`resources_sync_goods` 校驗不符＝`FAIL`。舊稿 `RES-NNNNNN` 目錄名可留庫內，但 compose **須寫 MD5**（工人回填）。**memo 鏡層仍用 `RES-01`… 兩位 rid**；與 lib_id 分工：rid＝本集編號，lib_id＝防錯指紋。禁 `local_ref` 指 `resources/`。
- **local_ref（硬）：** 相對本集 goods；合成工人**不回落** `resources/`。
- **z：** 越大越靠前；**背景板**＝`canvas.bg`（ffmpeg），不寫入 layers；OpenArt 盤通常 `z` 低於 RES 小圖。
- **工人（硬）：** `week_storyboard_compose_render`：每鏡單獨 `render_shot_with_compose` → concat；層內時鐘＝**本鏡 0:00**（`timeline:local` 或 at≤鏡長）；圖層 1＝`canvas.bg`；**禁**合成時 crop OpenArt。

## 外 AI 產出規則（與 memo 並存）

1. 照 `分鏡prompt.md` 寫完整 memo（人眼＋OpenArt Prompt）。
2. **另輸出** `storyboard_compose.v1.json`（可貼檔尾 fenced）：

````markdown
## 機械軸（工人｜勿刪）

```storyboard-compose
{ ...完整 JSON... }
```
````

3. `resources` **必先列** memo 內每一個 `RES-xx` 與各鏡 OpenArt 盤 `SHOT-NN-PLATE`。
4. 每一條 memo **圖層 2**（`SHOT-NN-PLATE` 進出背景板 ＋ 各 `RES-xx`）→ `shots[].layers[]` 各一筆（含 `in`/`out`）。

## 工人鏈

```bash
# 解析／校驗／從 memo 抽 JSON
OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_storyboard_compose_intake.py \
  --slug <產品ID> --validate

# 下載 commons → visual_refs + 本集 storyboard_refs；回寫 local_ref
OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_storyboard_compose_intake.py \
  --slug <產品ID> --intake

# 舊稿無 JSON：粗轉一版（仍須人眼補 effect）
OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_storyboard_compose_intake.py \
  --slug <產品ID> --bootstrap-from-memo

# 鏡內合成試剪（審片正本）
OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py \
  --run goods/week/<slug> --preview-sec 34 --compose-overlays
# → deliver/storyboard_compose_preview_34s.mp4

# 逐鏡成片（審核）→ 合併上載版
OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py \
  --run goods/week/<slug> --render-shots
# 審 deliver/storyboard_shots/shot_NN.mp4 後：
OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py \
  --run goods/week/<slug> --merge-shots
```
```

### ops/template/WEEK/prompts/short畫面佈局prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/short畫面佈局prompt.md｜匯報規格｜2026-12-05｜16:9 滿幅實底與 ffmpeg 圖層1 同色 -->
# 橫板備忘卡佈局 M10

# PROMPT｜匯報｜P05 畫面備忘卡（v14）

前置：**P04 試聽過關**。橫板 **1920×1080**；禁豎版短影音佈局混用。

## 總則

- 成片時長＝口播（＞180s）。
- 臉＝主角圓頭＋相關人 icon（新人頭須先入庫再重用）。
- 視覺類型：**橫板影片資訊層**（頂欄＋中章內容＋底欄歌詞日曆）。
- **全部畫面禁外框（硬｜2026-12-01）：** 禁金／白／彩邊、矩形描邊、相框、賀卡框、卡片邊線、螢幕框、UI 金線；滿幅內容＋底色，**無邊框裝飾**。

## 版面骨架（成片合成｜≠ OpenArt 靜幀）

| 區塊 | 規格 |
|---|---|
| **頂欄** | 成片層：主角小圓頭＋「〔名〕｜國際視野匯報」（禁「的一週」）；**靜幀可不畫頂欄** |
| **中卡** | 開場章 → **階段段落章**（3～4 段）→ **結尾章**；關鍵段可字重／淡底強調（**禁任何外框線**） |
| **章內容** | **圖表＋可讀繁中（硬｜取消禁字）**：短標題＋①②③ 要點＋圖表／數字錨；禁抽象無字空圖；套話長文仍少用 |
| **靜幀輸出（硬｜2026-12-04）** | **16:9（1920×1080）滿幅實底 `#F6F3EC`**（與 ffmpeg **圖層 1** 同色；OpenArt 主資訊圖＝實底畫布）；主視覺偏上與中部、**底欄留白給 ASS 歌詞**（歌詞仍只疊在成片）；**圖層 2**＝`SHOT-NN-PLATE`（若需）＋`RES-xx` 透明疊加；**禁**透明 PNG 主盤／RGB 鏤空／棋盤格 |
| **結尾兩件** | 左右大區純文案意向；①② **禁 icon**；**禁描邊外框** |
| **結尾標題字** | 「結尾｜帶走這兩件」（禁「刺」「收束」當大標） |
| **底欄（成片）** | **歌詞一行＝ASS（P04）**＋可選階段進度格；**禁畫進 OpenArt 靜幀** |
| **進度格** | 標階段名（例「空窗｜定錨｜帶走」）；**禁** 7 日曆按日亮燈 |

## Icon 規則

- 只放本段點到的人／品牌；無命中 → **主角頭像**。
- **禁一切外框線／描邊矩形**；內容勿貼螢幕邊。
- **歌詞＝合成層（硬）：** AI 靜幀 **禁**預留歌詞色帶／底欄空白／進度格；勿用「給歌詞留白」壓縮中卡。

## 時軸

- 章切換＝語音時間＋講稿 `|毫秒` 停頓。
- 歌詞翻頁＝同一句子內分頁時長（字數權重）。

## 資產

- 付費新頭像：記帳；同人 **只重用庫**。
- **公開資源：** 分鏡 Prompt 可嵌入 Commons／Wiki **直連 URI**（見 `分鏡prompt.md`）；後製拆層對位。

- **工人（橫板）：** `package_episode` → `make_yt_video --lyrics`（**禁 `--vertical`**）或 run 內 `render_preview_memo.py`（備忘卡 v14；待每集腳本）。
- **參考：** `preview_memo_v14_full.mp4`｜`week_lyric_display.py`｜`keep_markup.py`
```

### ops/template/WEEK/prompts/選題寫稿外AI通路prompt.md

```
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

- **首選交件：** 單檔 **`WEEK_FULL_<slug>….md`**（段首 `## FILE:`｜見 `GoogleAI模擬產線prompt.md`）→ 本機 `flash_week_full_unpack.py --import`。
- **餵法：** 上傳 **`export/WEEK_FULL_bundle.md`**（`--slug _open_product_ --step FULL --write`；＝`PROMPT_MANIFEST` 聯集）或手貼 `prompts/` 分檔；**廢** `manual_ai/<slug>/FULL_bundle.md`。

## 分鏡（P05）

- **僅分鏡輪：** 貼 **`P05_分鏡外AI告示.md`** ＋ **`分鏡外AI再製prompt.md`** ＋講稿 → `out_source/shot_pieces/`（**分鏡獨立→審鏡→合併**）
- **手動細讀規範**：`分鏡prompt.md` ＋ `分鏡memo寫作規範.md` ＋ `short畫面佈局prompt.md`
- **產物：** `deliver/storyboard_memo_v14.md`（建議檔尾含 ` ```storyboard-compose` JSON）；無 K05 bundle

## 產品口徑（摘要）

豪門宮鬥軸｜八卦中產｜階段性結果才做；無結果 SKIP；禁按日週記。
```

### ops/template/WEEK/prompts/P05_分鏡外AI告示.md

```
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
- **整檔交（推薦簡法 A2）：** **`storyboard_memo_v14.md`（六鏡 memo 合併）** ＋ **`storyboard_compose.v1.json`（全鏡 compose 一份）** → 本機匯入後 **`--export` 拆** `shot_pieces/`，再 **`flash_storyboard_split` 產 openart**。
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
`flash_external_ai_import.py --from-out-source` 或 O25「从 out_source 匯入」。

**路徑 B｜全流程 WEEK_FULL：** 單檔 `WEEK_FULL_<slug>….md` → `flash_week_full_unpack.py --import`  
（或 `flash_external_ai_import.py --week-full <總包>`）。

**相容：** 單檔 **`storyboard_memo_v14.md`** → `out_source/` 根 → 同口令匯入（再視需要 `--export` 拆件）。
```

### ops/template/WEEK/prompts/分鏡外AI再製prompt.md

```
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

1. 件包放 `goods/week/<slug>/out_source/shot_pieces/` → O25 匯入（或 `flash_external_ai_import --from-out-source`）
2. 工人組整檔：`flash_shot_pieces.py --slug <id> --assemble`
3. `flash_storyboard_compose_intake.py --slug <id> --validate`（或 `--intake`）
4. split／OpenArt → `flash_storyboard_openart.py --doc …`
4. `week_capcut_worker.py --run goods/week/<slug> --render-shots` → 審各鏡 → `--merge-shots`
```

### ops/template/WEEK/prompts/分鏡memo寫作規範.md

```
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
```

## 收尾（本機）

- 分鏡件→ `goods/week/2026-12-05_celeb-slot-host-22adae/out_source/shot_pieces/shot_NN/` → O25 匯入（組整檔）
- 或本機：`python3 ops/template/WEEK/flash_shot_pieces.py --slug 2026-12-05_celeb-slot-host-22adae --assemble`
- 檢查：`python3 ops/template/WEEK/week_storyboard_cmd.py --slug 2026-12-05_celeb-slot-host-22adae --check`
- 合成：每鏡自洽小片 `--render-shot N` → 審 → `--merge-shots`＝YT
- 生圖：`flash_storyboard_openart.py --run goods/week/2026-12-05_celeb-slot-host-22adae`
- 規範更新請改 `ops/template/WEEK/prompts/` 分檔，勿只改本包。
