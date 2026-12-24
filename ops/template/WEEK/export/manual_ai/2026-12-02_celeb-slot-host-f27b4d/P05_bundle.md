# 手工 AI 輸入包｜P05｜產品ID=2026-12-02_celeb-slot-host-f27b4d
生成：2026-12-04 01:38 CST
## 怎麼用（選配｜非唯一入口）

**手動正本：** `ops/template/WEEK/prompts/00_手動工序索引.md` — 工人失敗也照表手貼分檔即可。

1. 可整檔貼本 bundle 給外 AI；或改用手動索引只貼單檔 `選題prompt.md` 等。
2. 依【任務】產出 → 寫入【須寫入】路徑。
3. 可選：`ai_stage_emit.py --stage topic|narration --slug … --note manual_ai`。
4. 分鏡：本包內 **P05_分鏡外AI告示** ＋ **分鏡外AI再製prompt**（無 K05 bundle）。

**勿**把本包當口播。
## 須寫入（輸出｜跑完應有）
- goods/week/2026-12-02_celeb-slot-host-f27b4d/deliver/storyboard_memo_v14.md
- goods/week/2026-12-02_celeb-slot-host-f27b4d/deliver/storyboard_compose.v1.json
- goods/week/2026-12-02_celeb-slot-host-f27b4d/assets/storyboard_refs/（本集資源副本）
- deliver/storyboard_openart_batches/*.md（手贴／外加｜目錄有啥算啥）
- 主路 CLI：flash_storyboard_openart.py --doc <該檔>
- （選配）ops/template/WEEK/export/manual_ai/2026-12-02_celeb-slot-host-f27b4d/P05_bundle.md

## 任務（SDK 同等殼）

```
你是 Worldlens OUT「匯報」工人。任務＝**P05 分鏡正文 only**（產品ID＝`2026-12-02_celeb-slot-host-f27b4d`）。

必讀（本包下文順序）：P05_分鏡外AI告示 → 分鏡外AI再製prompt → 分鏡memo寫作規範 → 分鏡prompt → short畫面佈局 → 分鏡合成機械軸。
輸入：topic/CURRENT.md＋audio/narration_v2_hormone.txt（勿換題改稿）。
輸出：**整份** `goods/week/2026-12-02_celeb-slot-host-f27b4d/out_source/storyboard_memo_v14.md`（或 `goods/week/2026-12-02_celeb-slot-host-f27b4d/deliver/storyboard_memo_v14.md`；階段章｜禁按日七鏡）。

P05 分鏡（硬｜優先於你自創時間軸）：
6. **分鏡獨立製作→人眼審核→才合併全片**；你只寫文字 memo，**不是**一次過做一支連續全片影片／全片 master 動畫。
7. 產線＝每鏡 `shot_NN.mp4` 單獨出片審核 → 工人 `--merge-shots` 才寫 `yt_upload.mp4`（見 bundle 內 P05 告示）。
8. **每一鏡時間零點都是 `00:00`**（鏡與鏡不共用時間碼）；圖層 2 與 JSON `in.at` 從該鏡 `00:00` 起；鏡標題 `（MM:SS–MM:SS）` 僅全片對講稿。
9. **禁** JSON：`duration_sec`、`global_in`／`global_out`、全片秒當 `in.at`；**禁**講稿 header「目標 235s」當各鏡片長真值（以口播 cue 為準）。
10. slug 必與任務產品ID **一字不差**；分鏡可先寫 `…/out_source/storyboard_memo_v14.md`，匯入後才進 `deliver/`。

勿生圖、勿 ffmpeg、勿 OpenArt CLI、勿描述「整片 235 秒連續合成」。
回覆先給路徑標題區塊＋全文 markdown，方便我覆寫檔案。

```

## 本集現況（輸入｜已有檔）

### goods/week/2026-12-02_celeb-slot-host-f27b4d/topic/CURRENT.md｜選題正本

```
# K01 選題鎖題表｜匯報（uid=week）
- **掃描時間**：2026-12-02 11:58 HKT
- **白名單**：`TOP10_PERSON_ALLOW.json`
- **本輪判定**：**LOCK（人手指定備選題）**

| 欄位 | 內容 |
|---|---|
| **主角** | 馬斯克 Elon Musk（SpaceX）｜`elon-musk` |
| **階段名稱** | 百萬軌道算力衛星獲批與兒童帳戶配股落地 |
| **階段起訖** | 2026-11-25（宣布啟動兒童帳戶配股）→ **2026-11-26（美國聯邦通訊委員會 FCC 正式批准 100 萬顆太空資料中心衛星）** 至 **2026-12-02（白宮公布帳戶總規模破 90 億美元與家長申領進度）** |
| **主線一句** | SpaceX 正式取得監管批准部署百萬顆軌道算力衛星，同步啟動向全美已啟動兒童投資帳戶分兩階段贈與每股一股、總值約 180 億美元股份的家庭財富配置計畫。 |
| **帶走候選** | ① 軌道算力網取得監管綠燈，人工智慧基礎設施正式從地面擴張至近地軌道；② 企業股權透過免稅兒童帳戶直接進入家庭帳本，但申領條件與閉鎖期限制決定了實際到手門檻。 |
| **行業標籤** | 航太／人工智慧基礎設施 |
| **階段要點清單** | 1. **兒童帳戶配股啟動**：2026 年 11 月 25 日馬斯克與 SpaceX 宣布，針對全美已啟動的兒童投資帳戶（Trump Accounts），由公司於 12 月先贈與一股 A 類普通股，馬斯克個人於 2027 年 6 月閉鎖期屆滿後再配發一股，按每股約 127.44 美元估算總值近 180 億美元。<br>2. **百萬軌道算力衛星獲批**：11 月 25 日簽發、26 日正式公布的命令中，美國聯邦通訊委員會（FCC）批准 SpaceX 在 500 至 1,002 公里近地軌道部署最多 100 萬顆「星智（Starmind）」軌道運算衛星，利用太陽能供電並透過星鏈回傳數據。<br>3. **部署里程碑與爭議留待下階**：執照設定 2033 年 11 月前首座軌道站上線、2035 年達 10%、2038 年達 50% 的硬指標；競爭對手亞馬遜與美國天文學會對夜空干擾及太空垃圾提出異議，留待下階工程驗證。<br>4. **家庭申領門檻定錨**：12 月 2 日白宮最新數據顯示帳戶總資產已突破 90 億美元，過去五天新增近百萬家長完成認領，但贈股僅限「已主動啟用」帳戶且須持有滿五年或至年滿 17 歲方可處分。 |
| **gate** | ① 帝國席（創辦人兼執行長）✓｜② 日常衛星通訊與新能源熟臉 ✓｜③ 華語熟臉 ✓｜④ 庫存可用肖像 ✓｜⑥ 創辦人型敘事空間足 ✓ |

```

### goods/week/2026-12-02_celeb-slot-host-f27b4d/README.md｜集 README

```
# 馬斯克｜軌道算力獲批與兒童帳戶配股

- 產品ID：`2026-12-02_celeb-slot-host-f27b4d`
- 標題：`馬斯克｜軌道算力獲批與兒童帳戶配股｜2026年12月2日`
- 講稿：`audio/narration_v2_hormone.txt`
- 狀態表：WEEK_CATALOG.items["2026-12-02_celeb-slot-host-f27b4d"]（部件格）
- 追蹤：口令 **快訊產品列表** O25

```

### goods/week/2026-12-02_celeb-slot-host-f27b4d/assets/portrait_library_slug.txt｜肖像庫 slug

```
elon-musk

```

### goods/week/2026-12-02_celeb-slot-host-f27b4d/audio/narration_v2_hormone.txt｜講稿正本（K06 選配）

```
# 匯報｜馬斯克｜百萬軌道算力衛星獲批與兒童帳戶配股落地｜聽眾＝家庭主婦／主男｜目標時長＝235s｜橫板長片
[DA]這一次我們來理一理〔馬斯克〕最近告一段落的一件大事。|450
過去這段時間，他旗下的太空探索技術公司〔SpaceX〕，同時拿下了兩項直接寫進監管文件與家庭帳本的定案。|500
第一件，是天上的算力網正式拿到美國聯邦通訊委員會的放行批文，準備把一百萬顆人工智慧資料中心衛星送上近地軌道。|450
第二件，是地上的股權分配方案正式啟動，公司與〔馬斯克〕本人承諾向全美已啟用的兒童投資帳戶分兩批贈送股票。|500
今天我們不聊遙遠的太空口號，只把這兩項已經落地的數字、時間表，還有跟你家生活與帳本有關的細節一次理清楚。|600

[CO]先說這個人為什麼總能牽動你家的日常話題。|400
〔馬斯克〕掌管的〔特斯拉〕與〔SpaceX〕，一邊影響著路面上的電動車與充電網路，另一邊透過星鏈衛星網路，把偏遠地區與航線上的通訊連成一片。|500
自從今年六月〔SpaceX〕完成首次公開募股上市之後，這家公司的每一次擴張，不再只是科技新聞，而是直接關係到能源消耗、通訊費率與資本市場的民生話題。|550
這一次，他把地面上最耗電、最吃冷卻水的人工智慧伺服器，直接搬到了距離地表五百到一千公里的太空中。|600

[TR]我們來看第一個已經落地的關鍵結果：百萬顆軌道算力衛星正式獲批。|450
美國聯邦通訊委員會在十一月二十六日正式對外公布，批准〔SpaceX〕部署名為星智的軌道運算衛星系統，上限高達一百萬顆。|500
為什麼非要把資料中心送上天？因為地面上蓋人工智慧機房，最大的瓶頸就是電力不夠用、散熱太花錢，還經常引發地方電費上漲的爭議。|450
按照監管批文的規劃，這些衛星在近地軌道幾乎可以全天候接收太陽能供電，算完的數據再透過雷射鏈路與星鏈網路傳回地面。|500
不過，批文拿到手只是第一關，監管機構也畫下了明確的考核時間表：二〇三三年十一月前必須有首座軌道運算站上線，二〇三五年完成一成部署，二〇三八年達到五成。|500
至於競爭對手〔亞馬遜〕質疑技術難度太高，以及天文學會擔心夜空觀測受到光害與太空碎片干擾，這些工程與環境協調，就留待下一階段驗證，我們另篇再報。|650

[DE]接著看第二個更貼近家庭帳本的定案：總值將近一百八十億美元的兒童帳戶配股計畫。|450
今年七月美國正式啟動了免稅兒童投資帳戶，為二〇二五年至二〇二八年出生的新生兒提供一千美元的財政種子基金，十八歲以下未成年人也都能由家長開戶。|500
〔馬斯克〕在十一月二十五日宣布，只要是已經主動啟用的兒童帳戶，〔SpaceX〕會在今年十二月先轉入一股公司普通股；等到明年六月〔馬斯克〕個人上市閉鎖期屆滿後，他自己再加碼配發一股。|550
按照十一月二十五日收盤價每股一百二十七點四四美元計算，每個符合資格的孩子能分到兩股，價值大約兩百五十五美元；若以全美約七千萬個潛在帳戶估算，總規模高達一百八十億美元。|500
白宮在十二月二日公布的最新統計顯示，目前全美已啟動的帳戶總資產已經突破九十億美元，消息公布後的短短五天內，就有將近一百萬名家長趕緊上網完成了認領。|550

[$$]聽到這裡，家庭帳本最關心的現實問題來了：這筆股票是不是人人自動入袋、隨時能賣？答案是否定的。|500
第一個卡關點在於主動申領。這不是自動發放的現金紅包，家長必須先在官方平台完成身分驗證並啟用帳戶，才能進入配股名單。|450
第二個限制在於閉鎖期。根據財政部規定，受贈的股票通常必須在帳戶內持有滿五年，或是等到孩子年滿十七歲那一年的年底才能動用，目的就是鎖住長期儲蓄，不讓短期套現。|500
第三個變數在於股權稀釋與公司營運。一次發出數千萬股新股，短期內會稀釋現有股東的持股比例，而未來龐大的衛星發射開支，也會持續考驗公司的現金流。|600

[CO]理完這整段進程，最後請你記住這兩件最關鍵的事。|450
第一件，人工智慧的基礎設施已經從地面電網正式跨入近地軌道，未來十年誰掌握了太空能源與算力通道，誰就握有新一代網路與通訊的定價權。|500
第二件，企業股權正透過政策性兒童帳戶直接走進普通家庭的長期資產配置，但看懂啟用門檻與五年閉鎖規則，才不會把長期儲蓄誤當成眼前的零用錢。|550
如果你是科技巨頭的董事會成員，面對高達數百億美元的太空算力基建投入，你會優先確保眼前的股東獲利穩定，還是押注十年後的軌道算力版圖？|600

```

### ops/template/WEEK/WEEK_CATALOG.json → items["2026-12-02_celeb-slot-host-f27b4d"]

```json
{
  "run": "2026-12-02_celeb-slot-host-f27b4d",
  "stage": "producing",
  "updated_at": "2026-12-03T13:15:32Z",
  "narration_uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/audio/narration_v2_hormone.txt",
  "portrait": {
    "library_slug": "elon-musk",
    "file_uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/assets/portrait.jpg",
    "source_uri": null,
    "attribution_uri": null,
    "meta_uri": null,
    "prompt_uri": null,
    "openart_history_id": null,
    "openart_resource_id": null
  },
  "deliver": {
    "vertical_uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/deliver/yt_upload.mp4",
    "thumb_uri": null,
    "title_desc_uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/deliver/week_yt_title_desc.txt",
    "cover_preview_uri": null,
    "video_uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/deliver/yt_upload.mp4"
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
      "uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/audio/archive/narration_v2_hormone_REV_20261202T160333Z.txt",
      "saved_at": "2026-12-02T16:03:33Z",
      "note": "外AI導入 chrome Downloads",
      "kind": "redo_snapshot",
      "source_uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/audio/narration_v2_hormone.txt",
      "part": "narration"
    },
    {
      "uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/audio/archive/narration_v2_hormone_REV_20261202T160333Z.txt",
      "saved_at": "2026-12-02T16:03:33Z",
      "note": "外AI導入 chrome Downloads",
      "kind": "write_snapshot",
      "source_uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/audio/narration_v2_hormone.txt"
    },
    {
      "uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/audio/archive/narration_v2_hormone_REV_20261202T160351Z.txt",
      "saved_at": "2026-12-02T16:03:51Z",
      "note": "external_ai_import",
      "kind": "redo_snapshot",
      "source_uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/audio/narration_v2_hormone.txt",
      "part": "narration"
    },
    {
      "uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/audio/archive/narration_v2_hormone_REV_20261202T160351Z.txt",
      "saved_at": "2026-12-02T16:03:51Z",
      "note": "external_ai_import",
      "kind": "write_snapshot",
      "source_uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/audio/narration_v2_hormone.txt"
    }
  ],
  "topic_archive": [],
  "audio_archive": [
    {
      "uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/audio/archive/ep_auto_1p2x_REV_20261202T182229Z.mp3",
      "saved_at": "2026-12-02T18:22:29Z",
      "note": "pre_tts",
      "kind": "redo_snapshot",
      "source_uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/audio/ep_auto_1p2x.mp3",
      "part": "audio"
    }
  ],
  "video_archive": [
    {
      "uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/deliver/archive/yt_upload_REV_20261203T131532Z.mp4",
      "saved_at": "2026-12-03T13:15:32Z",
      "note": "pre_ffmpeg",
      "kind": "redo_snapshot",
      "source_uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/deliver/yt_upload.mp4",
      "part": "video"
    }
  ],
  "portrait_run_archive": [],
  "last_error": "portrait_gate",
  "lifecycle": {
    "cur_no": 2,
    "cur_key": "narration",
    "topic_payload": {
      "studio_title": "馬斯克｜軌道算力獲批與兒童帳戶配股｜2026年12月2日",
      "gate_check": null,
      "vs_public": null,
      "hooks": [],
      "risks": null,
      "k01_at": "2026-12-02T16:03:33Z",
      "k02_at": null,
      "slot_reserved_at": "2026-12-02T23:36:06.519037+08:00",
      "slot_note": "flash_open_product",
      "storyboard_uri": "goods/week/2026-12-02_celeb-slot-host-f27b4d/deliver/storyboard_memo_v14.md"
    }
  },
  "product_code": "匯報",
  "topic_note": "外AI導入 chrome Downloads",
  "title": "馬斯克｜軌道算力獲批與兒童帳戶配股｜2026年12月2日"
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
讀 runs/HANDOFF.md｜chatlogs/2026-12-03_2111_compose正本.md｜thinkings/2026-12-03_2111_compose正本.md。
本集 2026-12-02_celeb-slot-host-f27b4d｜馬斯克題｜審片正本 deliver/storyboard_compose_preview_34s.mp4。
勿開 deliver/archive/yt_upload*、勿混 e1dc8a；舊上載見 yt_upload_STALE.txt。
試剪口令：week_capcut_worker --preview-sec 34 --compose-overlays。
全片 compose 多鏡串接未做；capcut_preview＝旁路 only。
下一動：人眼過鏡1 compose｜要則鏡2–7 compose 試剪｜或開工人全片 compose render。
```

## 本 chat｜收口（compose正本｜2026-12-03 21:11）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-03_2111_compose正本.md` |
| **策略** | `thinkings/2026-12-03_2111_compose正本.md` |
| **f27b4d** | 清 Huang 殘留；tg_hook 馬斯克；yt_upload 已 archive＋STALE 標記 |
| **審片** | **正本**＝`storyboard_compose_preview_34s.mp4`；工人盤 in/out 已接 compose |
| **旁路** | `storyboard_capcut_preview.mp4`（xfade、無鏡內 RES） |
| **備份** | `product_prompt_backup 匯報`（compose-preview-canonical） |

**下一動：** 驗 34s compose；選做鏡2+試剪或全片 compose 工人。

## 本 chat｜收口（分鏡資源O25｜2026-12-03 08:13）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-03_0813_分鏡資源O25.md` |
| **策略** | `thinkings/2026-12-03_0813_分鏡資源O25.md` |
| **資源** | `RES-000001`～`000014`；compose `lib_id` 六位；sync 可 refresh |
| **鏡1** | 34s compose 預覽 OK；shot_01 圖未本 chat 重生成 |
| **O25** | ②造劇本／看劇本｜③分鏡資源＋公開抄本集 |

**下一動：** 驗預覽；手測資源；選配重跑鏡1 OpenArt。

## 本 chat｜收口（分鏡透明底｜2026-12-02 02:24）

| 項 | 內容 |
|---|---|

（僅前 48 行；共 1879 行）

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
- **交付物：** `narration_*.txt`｜`listen_*.mp3`｜橫板 mp4｜`week_thumb.jpg`｜`week_yt_title_desc.txt`

# PROMPT｜匯報｜P00 產品與聽眾

你做 **「匯報」**：`國際視野｜匯報長片` 系列的橫板 YouTube 備忘節目。

## 產品硬規格

| 項 | 規格 |
|---|---|
| 代號 | 匯報 |
| 形態 | 橫板 16:9，**1920×1080**，成片時長＝口播（必 **＞180s**，目標約 **210–280s**） |
| 題材 | **TOP10 大亨**（`TOP10_PERSON_ALLOW.json`）｜只報**已落地的階段性結果**（一章有收束／裁示／可驗證定案）；**不等於**「只報七天內新聞」 |
| 跨工單名 | `匯報-xxx`（xxx＝主角短名） |
| Studio【標題】 | `〔中文名〕｜國際視野匯報`（或體面雙拍短標進說明） |
| 上架預設 | **private**（改 public 須決策者明示） |

## 目標客戶（聽眾）

- **家庭主婦／家庭主男**：要「聽鄰居幫你念**這位大亨最近告一段落的一章**」，不是聽分析師講堂。
- 要懂：這人是誰、**本階段結論是什麼**、跟自家帳單／新聞哪裡有
- **禁**用文人標籤當題名；**禁**自報「我是某某頻道」開場。

## 內容邊界

- 只做：**公開報導、公開行程、已公開口徑**。
- **非判決、非投資建議**（免責可寫說明欄，少念口播）。
- **禁**扮公司內部秘書（「我們董事會／我們公司／先生交代我」）。
- **禁**審私生活細節；**禁**硬湊（無階段性結果 → **SKIP，不做本集**）。
- **禁**把調查中／聽證預告／純股價波動當全片主幹（可一句「下階另篇」）。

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
| 0b | **開產品·外AI** | **K00 FULL** | O25 **bundle 來源逐檔**（不含 `GoogleAI模擬產線prompt.md`）→「生成 bundle」 | bundle＋**執行後**見 `GoogleAI模擬產線prompt.md` 匯入 |
| 1 | 選題 | **L01**／**L11** 外AI | `白名單prompt.md` → `選題prompt.md`（私情裂縫偏向｜廢行業打散）｜bundle＝`匯報外AI選題` | `goods/week/<slug>/topic/CURRENT.md` |
| 2 | 寫稿 | **L03**／**L13** 外AI | `寫文稿prompt.md` → `禁詞prompt.md`｜bundle＝`匯報外AI寫稿` | `goods/week/<slug>/audio/narration_v2_hormone.txt` |
| 3 | 分鏡 | **L35** `匯報分鏡` | `分鏡prompt.md` → `short畫面佈局prompt.md`（**中文 Prompt｜禁外框**）｜bundle＝`--step P05` | `goods/week/<slug>/deliver/storyboard_memo_v14.md` |
| 3b | 頭像（畫面） | **K06** | `AI頭像製作prompt.md`｜bundle＝`--step K06`（外AI頭像） | `assets/portrait.jpg` |
| 4 | 歌詞／時軸 | P04 | `歌詞prompt.md`（文稿過過＋錄音後） | `deliver/lyrics_week.ass` 等（工人） |
| 5 | 封面 | M03 | `short封面佈局prompt.md` | `deliver/week_thumb.jpg`（工人） |
| 6 | 發佈 | L07 | `發佈prompt.md` | `deliver/week_yt_title_desc.txt` |

**附檔（選貼，不進 bundle 也行）：**

- `TOP10_PERSON_ALLOW.json`（K01 必知名單）
- 本集 `topic/CURRENT.md`／`narration_*.txt`（K03、P05 必帶現況）

---

## Google AI 全檔模擬（昨晚式）

1. 開 `GoogleAI模擬產線prompt.md` → 複製「開場殼」＋填入產品ID／工序。
2. 上傳 `prompts/` 分檔（或 `flash_prompt_io.py --export-dir` 匯出包）＋ TOP10 JSON。
3. 要 Gemini 用 **路徑標題** 輸出各檔；回本機覆寫 `goods/week/<slug>/…`。
4. 詳匯入檢查表＝該檔末節。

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
| O25 **執行產生 bundle**＋**在 Finder 顯示**（須 o25-exec） | 產生 `export/manual_ai/<slug>/*_bundle.md`；上傳 Gemini（或改貼 `prompts/` 分檔） |
| 工人失敗／路徑錯／不想跑 | **忽略**；用本檔手貼表即可 |
| 想改規則 | **只改** `prompts/*.md`；bundle 下次產生會跟新正文（非反過來） |

CLI（選配）：`python3 ops/template/WEEK/flash_manual_ai_bundle.py --slug <id> --step K01|K03 --write`

**尚無：** `K05` 專用 bundle；分鏡用手貼 `分鏡prompt.md`＋`short畫面佈局prompt.md`。

---

## 分檔清單（全在 `ops/template/WEEK/prompts/`）

見 `../PROMPT.md` 表｜`PROMPT_MANIFEST.json`。  
**手動入口＝本檔**；門牌表＝索引。

## 產品口徑速記（2026-12-01）

- TOP10 大亨｜**階段性結果**才出片；無結果 SKIP。
- 文稿／分鏡：**階段章**；禁按日七鏡週記模板。
```

### ops/template/WEEK/prompts/分鏡prompt.md

```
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

- **正本：** `goods/week/<slug>/deliver/storyboard_memo_v14.md`
- **鏡數：** **6～8**；講稿「另篇／下階」→ **獨立一鏡**
- **命名：** 開場｜日常連結｜階段…｜（可選）下階｜結尾兩件

## 口徑（硬）

- **階段章**；禁按日七鏡週記。
- 每鏡對應講稿（關鍵數字／日期勿省）。
- **資訊圖優先：** 可掃讀圖＋字；不是裝飾抽象畫。
- **成片另疊：** ASS 歌詞可後製；靜幀以資訊清楚為先（標題／要點／標籤**須入畫**）。
- **動畫友善（硬｜2026-12-03）：** **全片只有 ffmpeg 背景板可不透明**；OpenArt 與圖層 2 素材一律 **透明／遮罩後疊加**，才能在背景板上分開運鏡。生圖產 **孤立圖層**（透明 PNG）；滑入／生長由 compose `effect` 處理，**禁**在 AI 圖內死鎖滿幅底色。

## 靜幀畫布（硬｜2026-12-03）

- **比例（硬）：** **橫板 16:9**＝**1920×1080**（YouTube 橫片安全區）；**廢** 1:1 滿幅中卡生圖。各鏡同一比例。
- **生圖＝透明底（硬）：** **Alpha 通道／透明 PNG／RGBA**；**禁** `#F6F3EC`、白、米色、棋盤格、任何實色滿幅底畫進 OpenArt。
- **圖片區（硬｜px，非百分比）：** 在 **1920×1080** 畫布上，主視覺外接框 **x∈[40,1840]、y∈[40,820]**（約 **1800×780px**）；留底給 ASS 歌詞（合成**不裁** OpenArt）。**禁**在 AI Prompt 只寫「安全區 72%」不寫 px（舊稿須改寫）。
- **雙時鐘（硬）：** 鏡標題 `（MM:SS – MM:SS）`＝**全片**錨點；**圖層 2** 與 compose JSON `layers[].in.at`＝**本鏡 `00:00` 起**（全片 `03:26`、本鏡自 `03:12`→圖層 2 寫 `00:14`）。「動畫節奏」可括註全片時間供編輯。
- **入庫／成片（硬）：** OpenArt → `apply_alpha_plate` → **`shot_XX.png`（RGBA）** 登 **`SHOT-NN-PLATE`**（本集資源）；ffmpeg **背景板**＝`#F6F3EC`；**圖層 2**＝盤與 `RES-xx` 的 `in`/`out`（見 `分鏡合成機械軸.md`）。禁把奶油底烤進 AI 圖（`WEEK_STORYBOARD_CREAM_FILL=1` 僅舊片相容）。
- **字級（硬｜手機可讀）：** 標題**超大粗體**置頂；①②③ 要點約標題**六至七成**、**禁細小字**；圖表錨點／數字**粗體大標**。
- **禁外框**（金／描邊／相框／卡框／螢幕框）。
- **必須中文 Prompt**（可末句補 `16:9 transparent PNG 1920x1080` 英文強化）。

## memo 一稿｜產線分流（硬｜2026-12-03）

寫作結構／欄位模板／交件清單／禁則 → **`分鏡memo寫作規範.md`**（P05 memo 正本）。

執行摘要：memo **一字不改給產線**；OpenArt 送前工人剝 URI；compose **只認 JSON**；K05 見 `備公開資源prompt.md`。

## 每鏡畫面必有（硬）

1. **短標題**（中卡標題入畫｜超大）
2. **①②③ 要點**（入畫｜大字）
3. **主圖表**＋各錨點**可讀繁中／數字**（大標籤）
4. 可選相關小圖示；禁無關大頭像搶版

## AI 視覺生成 Prompt｜固定殼（每鏡必套）

> 扁平商業資訊圖元素（非抽象藝術、非無字 logo），**16:9 橫板構圖 1920×1080**，透明背景／RGBA／transparent PNG（禁實色滿幅底、禁米色／白色實底、禁棋盤格）。**圖片區 x∈[40,1840] y∈[40,820]（1800×780px）**，勿縮成小方塊。字級硬規（必守）：標題超大粗體置頂；標題下三條要點字級加大（約標題六至七成）、禁細小字；圖表錨點與數字粗體大標；手機可讀。**上方居中超大標題「……」（必畫字）。標題下三條大字要點「①…」「②…」「③…」（必畫字）。**中部：（具體圖表＋每節點繁中大字標籤／數字，必畫字）。可選同段寫「右上角嵌入參考圖」＋ HTTPS（memo 一稿）；OpenArt 工人送前自動剝離，頭像／logo 由 **圖層 2**＋compose 疊。低飽和海軍藍／霧金／鼠尾草。無描邊外框。繁中大字清晰可讀、資訊完整。Isolated graphic elements on fully transparent background for video compositing.

## 每鏡欄位

```markdown
## 分鏡 N｜〔段名〕（00:00 – 00:xx）
- **對應講稿**：…
- **UI 版面配置與動畫拆層**：
  - **背景板**：`#F6F3EC`（ffmpeg｜非生圖）
  - **OpenArt 資源**：`SHOT-NN-PLATE`｜標題＋①②③＋主圖表（透明 PNG）
  - **圖層 2（進出背景板｜本鏡 0:00）**：`00:00` 起 ＋ `SHOT-NN-PLATE` 或 `RES-xx` ＋ `effect`／對位
  - **動畫節奏建議**：與圖層 2 逐條對齊…
  - **成片底欄**：…
- **AI 視覺生成 Prompt**：（套固定殼；16:9 透明底；可含嵌入 URI 全句；**須入畫**；**禁**滿幅 #F6F3EC 實底）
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
| `分鏡外AI再製prompt.md`（任務書）＋講稿＋定題＋slug＋（選）舊 memo | `deliver/storyboard_memo_v14.md`；JSON 可留在 memo 檔尾或另存 `storyboard_compose.v1.json` |

改版＝附舊 memo，要求 **欄位結構不變**、圖層 2 改為 **本鏡時鐘**、Prompt 改 **px 圖片區**。入庫後 `flash_storyboard_compose_intake --validate` → OpenArt → `--render-shots` 審鏡 → `--merge-shots`。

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
| **OpenArt 透明主視覺** | 本集生成 `deliver/storyboard_frames/shot_NN.png`；登記 **`SHOT-NN-PLATE`**（`kind: openart_plate`） | `resources` 一筆 ＋ `layers[]` 一筆（`in`/`out`/`effect`＝**如何疊上背景板**） |
| **圖層 2（動態合成）** | 公開／庫資源 `RES-xx` **以及** OpenArt 盤的時序、運鏡叙述 | **每一條**動態元素（含 `SHOT-*`、含 `RES-*`）→ `shots[].layers[]` |

**禁**只靠「圖層 2 淡入 `RES-01`」自然語言跑合成；**缺 OpenArt 盤的 `layers[]` 進出**＝與背景板脫節。無 compose JSON＝工人 **MISS**。寫 memo：**`分鏡memo寫作規範.md`**。

### 透明底（硬｜運鏡前提）

- **唯一可不透明全幅：** ffmpeg **背景板**（`canvas.bg`）。
- **OpenArt `SHOT-NN-PLATE`：** 必 **RGBA／透明 PNG**；工人 `apply_alpha_plate`；**禁**把 `#F6F3EC`／白／米色烤進盤（`WEEK_STORYBOARD_CREAM_FILL` 僅舊片）。
- **圖層 2 其餘素材：** 疊上背景板者須 **帶 Alpha 或形狀遮罩**（透明 PNG／SVG；肖像＝`crop: circle` 或小塊 JPEG，**禁**滿幅矩形實底蓋住運鏡區）。
- **理由：** 實色滿幅底＝第二塊背景板，fade／slide／ken_burns 只能挪整塊矩形，無法在奶油底上單獨控標題／要點／小圖。

## 審片／試剪正本（硬）

- **正確作法**＝`deliver/storyboard_compose_preview_<秒數>s.mp4`（`week_capcut_worker --compose-overlays --preview-sec N` → `week_storyboard_compose_render`）。
- 含：**圖層 1 ffmpeg 背景板** ＋ **OpenArt 透明盘 `in/out`** ＋ **RES 疊層**（與 `storyboard_compose.v1.json` 同一時鐘）；例：鏡 1 試看 `…_34s.mp4`。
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
      "title": "鏡1 OpenArt 透明主視覺（本集專用）"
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
          "in": { "at": "00:00.000", "effect": "fade", "dur_sec": 0.3 },
          "out": { "at": "00:34.000", "effect": "cut", "dur_sec": 0 }
        },
        {
          "rid": "RES-01",
          "z": 20,
          "anchor": "top-right",
          "w_pct": 14,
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
- **OpenArt 圖片區（px）：** 生圖階段訂 **x∈[40,1840] y∈[40,820]**；合成**不裁切** OpenArt。
- **effect（枚舉）：** `cut`｜`fade`｜`slide_left`｜`slide_up`｜`scale_in`｜`ken_burns`（僅 `openart_plate`）。
- **kind：** `commons`｜`openart_plate`｜`vector`｜`icon`｜`chart`（登記用；肖像可另 `portrait` 併入庫）。
- **reuse_key：** 全 OUT 唯一、可複用；缺則工人由 URI 指紋生成。
- **lib_id（硬）：** 工作區六位 `RES-NNNNNN`；validate 禁四位舊號、禁 `local_ref` 指庫路徑。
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
<!-- 正本：ops/template/WEEK/prompts/short畫面佈局prompt.md｜匯報規格｜2026-12-03｜16:9 透明元素層＋後製填色 -->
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
| **靜幀輸出（硬｜2026-12-03）** | **16:9（1920×1080）透明元素層**（PNG Alpha）；主視覺安全區置中約 **70～75%**；**#F6F3EC 僅後製底層**（文本滑入、圖表生長、歌詞 ASS 與進度格疊在上）；**廢** 1:1 滿幅 AI 實底 |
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
<!-- 正本：ops/template/WEEK/prompts/選題寫稿外AI通路prompt.md｜bundle＝選配｜2026-12-01 -->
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

## 分鏡（P05）

- **外 AI 再製整份 memo（推薦）**：先貼 **`prompts/P05_分鏡外AI告示.md`** ＋ **`分鏡外AI再製prompt.md`** ＋講稿；產物進 `out_source/`（**分鏡獨立→審鏡→合併**）
- **手動細讀規範**：`分鏡prompt.md` ＋ `分鏡memo寫作規範.md` ＋ `short畫面佈局prompt.md`
- **產物：** `deliver/storyboard_memo_v14.md`（建議檔尾含 ` ```storyboard-compose` JSON）；無 K05 bundle

## 產品口徑（摘要）

TOP10｜階段性結果才做；無結果 SKIP；禁按日週記。
```

### ops/template/WEEK/prompts/P05_分鏡外AI告示.md

```
<!-- 正本：ops/template/WEEK/prompts/P05_分鏡外AI告示.md｜匯報 P05｜貼外 AI 用 -->
# P05｜分鏡 memo｜外 AI 必讀（貼在講稿前）

## 你在寫什麼（硬）

- 產出 **一份** `storyboard_memo_v14.md`（多鏡章節），放集內 `out_source/` 等候匯入。
- **不是** 做一支連續全片影片、不是一支全片 master 時間軸、不是一次過描述「235 秒整片動畫」。

## 產線怎麼用你的手稿（硬）

1. **每鏡獨立**：OpenArt 生 `shot_NN.png` → 工人出 **`shot_NN.mp4`**（單鏡試看）
2. **人眼審** `deliver/storyboard_shots/` 各鏡
3. **全部通過後** 工人才 **合併** 成 `yt_upload.mp4`

你規劃的是 **N 個可獨立審核的鏡頭單元**，合併由工人做。

## 時間軸（硬｜最常錯）

### 每一鏡的開始時間點都是 `00:00`（硬）

- **鏡 1、鏡 2、……鏡 N 各自獨立**：工人把每一鏡當 **一支從頭播的短片** 渲染；**鏡與鏡之間不共用時間碼**。
- 因此：**每一鏡內**，第一個動畫／圖層 2 事件 **必從 `00:00` 起算**（主盤 `SHOT-NN-PLATE` 進場＝`00:00`，不是全片 `01:02`）。
- 鏡內後續事件只用 **本鏡** `00:xx`（例 `00:14`、`00:32`），**上限 ≤ 本鏡口播長**，勿寫到全片 `03:26`。
- compose JSON：**每個 `shots[]` 一鏡**；該鏡所有 `layers[].in.at`／`out.at` 皆以 **該鏡 `00:00.000` 為零點**，與 memo 圖層 2 逐字對齊。

| 位置 | 時鐘 |
|------|------|
| 鏡標題 `（MM:SS – MM:SS）` | **僅人讀**：全片口播錨點（對講稿用） |
| **圖層 2** 每一條 `00:xx` | **本鏡專用**；**開場必 `00:00`** |
| JSON `layers[].in.at` | **同圖層 2**（本鏡、`00:00` 起） |

**禁**

- 圖層 2 寫全片時間（例鏡 2 進場 `01:02`）
- 「動畫節奏」在圖層 2 混寫 `00:16（全片 00:50）` 當主要時鐘
- JSON：`duration_sec`、`global_in`、`global_out`、全片秒數當 `in.at`
- 用講稿 header「目標時長 235s」當成片／各鏡片長真值（**以錄音口播 cue 為準**）

## 任務書全文

必讀：`ops/template/WEEK/prompts/分鏡外AI再製prompt.md`（與本告示＋講稿＋**正確 slug** 一併貼給外 AI）。

## 匯入

檔名 **`storyboard_memo_v14.md`** → 本集 `out_source/` → O25「从 out_source 匯入」。
```

### ops/template/WEEK/prompts/分鏡外AI再製prompt.md

```
<!-- 正本：ops/template/WEEK/prompts/分鏡外AI再製prompt.md｜匯報 P05｜外 AI 單檔貼上｜2026-12-04 -->
# 匯報 P05｜外 AI 再製分鏡 memo（單檔任務書）

**用途：** 把本檔＋下方「輸入素材」貼給外 AI（ChatGPT／Claude 等），產出可入庫的 **`storyboard_memo_v14.md` 全文**（必要時同批含檔尾 compose JSON）。  
**正本細則：** `分鏡prompt.md`｜欄位模板 `分鏡memo寫作規範.md`｜版面 `short畫面佈局prompt.md`｜合成 `分鏡合成機械軸.md`  
**貼外 AI 告示（硬）：** `ops/template/WEEK/prompts/P05_分鏡外AI告示.md`

---

## 0. 產線模型（硬｜禁「一次過做全片」）

匯報成片 **不是** 外 AI 產出一支連續全片影片或全片 master 時間軸。流程：**每鏡** `shot_NN.mp4` → 人眼審核 → **`--merge-shots`** 才寫 `yt_upload.mp4`。

---

## 1. 你扮演的角色

你是 **國際視野匯報** 的 P05 分鏡編劇。依講稿寫 **6～8 鏡**；**每一鏡＝獨立審核單元**。每鏡含：**對應講稿、圖層 2（本鏡 0:00）、OpenArt Prompt、RES**。輸出供 **`out_source/storyboard_memo_v14.md`** 匯入。**禁**週記式「每天一鏡」；**禁**抽象無字空圖；靜幀須可讀繁中。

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
| 舊版 `storyboard_memo_v14.md` | **改版**：結構不變，只改文案／鏡數／資源 |
| TTS 分段長度或試聽稿 | 校準各鏡表頭 `（MM:SS – MM:SS）`（**片長以錄音 cue 為準**，勿鎖講稿 header 的「目標時長 235s」當成片真值） |
| K05 已定的 Commons URI | 直接寫入檔首 `RES-xx` 表 |

---

## 3. 產出格式（硬｜缺一＝不可入庫）

### 3.1 檔首

```markdown
# P05 分鏡備忘卡（v14｜橫板 16:9 透明背景動畫元素版）｜〔主角名〕｜〔本集短題〕
- **產品ID**：`<slug>`
- **肖像掛庫**：`<library_slug>`

## 動畫後製與公開資源直連 URI 總規範
- **背景板（ffmpeg）**：1920×1080，`#F6F3EC`（不寫進 OpenArt）
- **OpenArt**：每鏡 → `SHOT-NN-PLATE`（透明 PNG）
- **製作單位（硬）**：**一鏡＝一個獨立合成單元**（審核通過才與他鏡合併）
- **圖層 2 時鐘（硬）**：**本鏡內從 `00:00` 起**；表頭 `（MM:SS – MM:SS）`＝全片編輯錨點（僅供人對講稿，**勿**寫進圖層 2 的 `00:xx`）
- **RES-xx**：（編號）說明：`https://…`（全部 HTTPS，禁短鏈）
```

### 3.2 每鏡（6～8 鏡｜結構固定）

```markdown
## 分鏡 N｜〔段名〕（MM:SS – MM:SS）

- **對應講稿**：…（關鍵數字日期勿省）
- **UI 版面配置與動畫拆層**：
  - **背景板**：`#F6F3EC`（ffmpeg｜非生圖）
  - **OpenArt 資源**：`SHOT-NN-PLATE`｜標題＋①②③＋主圖表（透明 PNG）
  - **圖層 2（進出背景板｜本鏡 0:00）**：
    - `00:00` ＋ `SHOT-NN-PLATE` ＋ `effect`（例 fade / cut）
    - `00:xx` ＋ `RES-xx` ＋ effect／對位（例 slide_left、右上圓裁）
  - **動畫節奏建議**：…（**只用本鏡 `00:xx`**；若必提全片時間，寫在括註「全片對照」行，**不可**取代圖層 2 的 `00:xx`）
  - **成片底欄**：階段進度格 …｜ASS 單行歌詞
- **AI 視覺生成 Prompt**：
  > （見 §4 固定殼；填入本鏡文案）
```

鏡間用 `---` 分隔。講稿「另篇／下階」→ **獨立一鏡**。結尾鏡標題含「結尾｜帶走這兩件」、左右 **01／02** 大字欄。

### 3.3 檔尾機械軸（建議一次產出）

````markdown
## 機械軸（工人｜勿刪）

```storyboard-compose
{
  "schema": "worldlens.storyboard_compose/v1",
  "slug": "<slug>",
  "canvas": { "w": 1920, "h": 1080, "bg": "#F6F3EC", "fps": 25 },
  "resources": { ...每個 RES-xx 與 SHOT-NN-PLATE... },
  "shots": [ ...每鏡 layers[].in.at ＝本鏡相對... ]
}
```
````

JSON 細節見 `分鏡合成機械軸.md`；可另存 `deliver/storyboard_compose.v1.json`。

**JSON 禁（硬｜寫錯＝工人對不上）**

- **禁** `duration_sec`／`global_in`／`global_out`／全片單一時間軸
- **禁** `layers[].in.at` 用全片絕對秒（例鏡 2 寫 `68`）；**必** `MM:SS.sss` **本鏡相對**
- **禁** 自創 schema 欄位（`resolution`＋`background_color` 等）；**必** `worldlens.storyboard_compose/v1`＋`canvas`＋`shots[].id`
- 每鏡 `shots[]` 一筆；片長由工人依 **該鏡口播 cue** 填入，外 AI **勿**臆造全片 235s 比例縮放

---

## 4. AI 視覺生成 Prompt｜固定殼（每鏡必套、只替換〔〕內容）

> 扁平商業資訊圖元素（非抽象藝術、非無字 logo），**16:9 橫板構圖 1920×1080**，透明背景／RGBA／transparent PNG（禁實色滿幅底、禁米色／白色實底、禁棋盤格）。**圖片區 x∈[40,1840] y∈[40,820]（約 1800×780px，勿縮成小方塊）**，留底給成片歌詞；合成不裁切。字級硬規（必守）：標題超大粗體置頂；標題下三條要點字級加大（約標題六至七成）、禁細小字；圖表錨點與數字粗體大標；手機可讀。**上方居中超大標題「〔標題〕」（必畫字）。標題下三條大字要點「①…」「②…」「③…」（必畫字）。**中部：（〔圖表敘述＋每節點繁中大字標籤／數字〕，必畫字）。可選同段寫「右上角嵌入參考圖」＋ HTTPS（與檔首 RES 一致）。低飽和海軍藍／霧金／鼠尾草。無描邊外框。繁中大字清晰可讀、資訊完整。Isolated graphic elements on fully transparent background for video compositing. 16:9 transparent PNG 1920x1080.

**禁：** Prompt 內 `#F6F3EC`／白底滿幅；禁「無文字」「勿寫字」；禁用 **百分比** 代替 px 圖片區（舊稿「安全區 72%」須改寫成上句 px）。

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
- [ ] 檔首 RES 表齊；每鏡有 `SHOT-NN-PLATE`＋圖層 2≥1 條
- [ ] 圖層 2 時間皆 **≤ 本鏡長度**、自 `00:00` 起
- [ ] 每鏡 AI Prompt 含 **px 圖片區**＋透明底＋繁中入畫
- [ ] 檔尾 compose JSON（或標明「JSON 另檔」）且 `in.at` 與圖層 2 一致、**無** `global_*`／`duration_sec`
- [ ] 己知產線＝**分鏡獨立出片 → 審核 → 合併**（非一次過全片影片）
- [ ] 結尾鏡 01／02 雙欄；標題圈禁「一週」系列名

---

## 8. 入庫後（人／工人，非外 AI）

1. 存 `goods/week/<slug>/deliver/storyboard_memo_v14.md`
2. `flash_storyboard_compose_intake.py --slug <id> --validate`（或 `--intake`）
3. split／OpenArt → `flash_storyboard_openart.py --doc …`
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
3. **圖層三分（硬）**：**背景板**＝後製 ffmpeg 奶油底（不畫進 OpenArt）；**OpenArt 產物**＝本集資源 `SHOT-NN-PLATE`（標題①②③圖表透明 PNG）；**圖層 2**＝**所有元素如何進出背景板**（含 OpenArt 盤 ＋ `RES-xx`）。
4. **同一畫面可寫兩遍**：圖層 2 敘述與 **AI Prompt** 可重複；OpenArt 送 API 前由 `flash_storyboard_openart` **自動剝** wikimedia／「嵌入參考圖」句。

---

## 2. 檔名與前置

| 項目 | 規範 |
|------|------|
| 路徑 | `goods/week/<slug>/deliver/storyboard_memo_v14.md` |
| 標題行 | `# P05 分鏡備忘卡（v14｜橫板 16:9 透明背景動畫元素版）｜…` |
| 前置 | P01 定題、P02 講稿已定或近定 |
| 鏡數 | **6～8**；講稿「另篇／下階」→ 獨立一鏡 |

---

## 3. 檔首必備（全片一次）

```markdown
## 動畫後製與公開資源直連 URI 總規範
- **背景板（ffmpeg）**：成片 **1920×1080（16:9）**，底 **`#F6F3EC`**（compose `canvas.bg`；**非** OpenArt 內容、不寫進生圖）
- **OpenArt**：每鏡一張透明主視覺 → `storyboard_frames/shot_NN.png` → compose 登 **`SHOT-NN-PLATE`**（本 goods 專用；可選不入跨集庫）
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
  - **OpenArt 主視覺（資源）**：`SHOT-NN-PLATE`｜標題＋①②③＋主圖表（透明 PNG；Prompt 見下）
  - **圖層 2（動態合成｜進出背景板｜本鏡 0:00）**：
    - `00:00`（或本鏡內 `00:xx`）＋ **`SHOT-NN-PLATE`** ＋ `effect`（fade／cut／ken_burns）
    - `00:xx` ＋ **`RES-xx`** ＋ effect／對位（例 slide_left、右上圓裁）
  - **動畫節奏建議**：與圖層 2 逐條對齊（供人眼；**工人只認 JSON**）
  - **成片底欄**：階段進度 …｜…
- **AI 視覺生成 Prompt**：…（一整段；可含「右上角嵌入參考圖」+ HTTPS）
```

### 畫面內容（每鏡）

- 短標題、①②③ 要點、主圖表節點標籤：**須入畫、可讀繁中、字級加大**（見 `分鏡prompt.md`）
- **禁**抽象無字無字圖、滿幅米色／白底畫進 Prompt

---

## 5. AI 視覺生成 Prompt（套殼）

在固定殼上填入本鏡標題、要點、圖表文案；末句保留  
`Isolated graphic elements on fully transparent background for video compositing.`

固定殼正文見 **`分鏡prompt.md` §「AI 視覺生成 Prompt｜固定殼」**。

- **可**同段寫嵌入 URI（與圖層 2 一致）
- **禁** `#F6F3EC` 或實色滿幅底寫進生圖句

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

集內參考：`goods/week/2026-12-02_celeb-slot-host-f27b4d/deliver/storyboard_memo_v14.md`（內容範例；**圖層 2 若仍用全片時鐘＝舊稿**，新寫／外 AI 再製須改 **本鏡 0:00**＋ Prompt **px 圖片區**）。
```

## 收尾（本機）

- 分鏡→ `goods/week/2026-12-02_celeb-slot-host-f27b4d/out_source/storyboard_memo_v14.md` → O25 匯入 deliver
- 檢查：`python3 ops/template/WEEK/week_storyboard_cmd.py --slug 2026-12-02_celeb-slot-host-f27b4d --check`
- 合成：`week_capcut_worker.py --run goods/week/2026-12-02_celeb-slot-host-f27b4d --render-shots` → 審鏡 → `--merge-shots`
- 生圖：`flash_storyboard_openart.py --run goods/week/2026-12-02_celeb-slot-host-f27b4d`
- 規範更新請改 `ops/template/WEEK/prompts/` 分檔，勿只改本包。
