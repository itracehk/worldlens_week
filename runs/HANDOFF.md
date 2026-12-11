# 交接｜2026-11-27｜事件 DB・火警・紀錄工人

> **用途：** 本檔＝**開新 chat 接上次尾巴**（複製開場、收口表、`## 產線現況`）。對話細節在 **`chatlogs/`**（口令 handoff 時各寫一份）；收口表只鏈 chatlog，不重複長問答。  
> **菜單：** `python3 ops/system/command_menu_print.py --html --open`  
> **庫：** flash `ops/template/WEEK/WEEK_CATALOG.json`｜~~匯報~~ 已移除（2026-11-30｜`runs/WEEK_DECOMMISSION.md`）  
> **片輸出樹：** `goods/week/<slug>/`｜刪片 `trash/`｜`runs/` 僅管理｜正本 `docs/DATA_LAYOUT.md`  
> **主機／並行正本：** `docs/HOST_AND_GLOBAL.md`｜`runs/HOST_CATALOG.json`（僅 host_id+status）｜`ops/host/<id>/host-detail.json`｜`ops/host/<id>/HOST_JOBS.conf`

## 下一 chat｜複製開場

```
讀 runs/HANDOFF.md｜本收口 市場YT報表（2026-12-11_1359）。
chatlogs/2026-12-11_1359_市場YT報表.md｜thinkings/2026-12-11_1359_市場YT報表.md
git main c783073（G02）｜Mini ~/worldlens_week 已 pull main
市場：runs/MARKET_YT_PERFORMANCE.json｜INSIGHTS 逐片＝成效庫 5 支長片；HTTP :9038/OPS_CONSOLE.html#ops-reports
口令：同步線上數據｜market_yt_performance.py｜market_yt_insights.py
講稿口徑仍見 2026-12-11_1014 講稿淨稿
下一動：Mini 若要報表 HTTP→weekMaker --ops；製片／cron 按需
```

## 本 chat｜收口（市場YT報表｜2026-12-11 13:59）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-11_1359_市場YT報表.md` |
| **策略** | `thinkings/2026-12-11_1359_市場YT報表.md` |
| **落地** | 市場工人＋reports-http｜insights 長片口徑｜G02→**c783073**｜Mini pull OK |
| **口徑** | 推 Mini＝G02 工作區 git only（本輪未 G01 文稿） |

**下一動：** Mini 重啟 reports-http 驗市場頁；MBP 分支 cursor/tts-lyrics-keep-markup 仍可比對 main。

## 本 chat｜收口（講稿淨稿｜2026-12-11 10:14）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-11_1014_講稿淨稿.md` |
| **策略** | `thinkings/2026-12-11_1014_講稿淨稿.md` |
| **落地** | `narration_format.py`｜廢 hormone 門牌｜strip 產線註解｜git `4626134`+`71a16d4`｜Mini `71a16d4` |
| **口徑** | 預覽秀原檔→normalize 後才淨稿；P05 片長＝TTS 實測 |

**下一動：** 近線集跑 normalize；MBP `CHANGES.jsonl` 未 commit 可忽略或另存。

## 本 chat｜收口（重製重傳｜2026-12-10 16:55）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-10_1655_重製重傳.md` |
| **策略** | `thinkings/2026-12-10_1655_重製重傳.md` |
| **落地** | Studio刪片登記+force M02；O25刪片/重傳鈕；重製鎖 UI bugfix；ybc 清理；LIFECYCLE 重印 |
| **口徑** | 手刪 YT 必頁面「刪片」再「重傳YT」；重製≠上載 |

**下一動：** 重啟 o25；人眼驗 7000a2 鎖／重製；public／封面按需 Studio。

## 本 chat｜收口（重製M11｜2026-12-10 12:24）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-10_1224_重製M11.md` |
| **策略** | `thinkings/2026-12-10_1224_重製M11.md` |
| **落地** | 重製旗標已有但 M11 仍灰 → JS WIP 閘未認 remake；修 unlock + workshop `data-remake-on`；lifecycle print |
| **口徑** | public 鎖與 remake 分軌；stale workshop fragment 需重印或 JS 即時解鎖 |

**下一動：** 人眼驗 M11 可點；製片；若要 Mini／git＝另口令。

## 本 chat｜收口（肖像上載｜2026-12-10 02:34）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-10_0234_肖像上載.md` |
| **策略** | `thinkings/2026-12-10_0234_肖像上載.md` |
| **落地** | 肖像閘+template 退役；title_desc 工人；上載登記；Mini SSH MINI_2014；Mini pull+weekMaker |
| **口徑** | 匯報不強制 portrait；G02 git 同步 Mini；O26/week_deploy_sync 仍廢 |

**下一動：** 庫戳若要入 git＝另 commit WEEK_CATALOG；合 g02／PR 另口令。

## 本 chat｜收口（M11關鍵字｜2026-12-10 01:43）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-10_0143_M11關鍵字.md` |
| **策略** | `thinkings/2026-12-10_0143_M11關鍵字.md` |
| **落地** | O25 0.23＋ffmpeg 靜默；kill 卡死 M11；bar 列高／多行 note／config 52px 行高 |
| **口徑** | 截斷 log 必 drain；列高問題非 row_gap |

**下一動：** 重渲 M11；驗兩行說明；可選 commit 修補。

## 本 chat｜收口（Mini驗收｜2026-12-09 17:34）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-09_1734_Mini驗收.md` |
| **策略** | `thinkings/2026-12-09_1734_Mini驗收.md` |
| **落地** | push cfce39e；Mini pull；weekMaker --lan；區網 LIFECYCLE HTTP 200 |
| **口徑** | 推 Mini＝G02 git；9037 o25／9038 reports |

**下一動：** 人眼驗 LIFECYCLE；製片聽測；合 base 另口令。

## 本 chat｜收口（歌詞整詞｜2026-12-09 17:24）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-09_1724_歌詞整詞.md` |
| **策略** | `thinkings/2026-12-09_1724_歌詞整詞.md` |
| **落地** | 單檔整詞 loader；flash 型 tts.config；廢 TTS 表／regex；規則與讀音 prompt 對齊 |
| **口徑** | 禁 py hardcode keep；禁 pronounce_table；多音靠稿面正字 |

**下一動：** 指定集重跑 TTS／出片聽測；必要時 cp flash 整詞正本。

## 本 chat｜收口（GitHub同步｜2026-12-09 17:06）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-09_1706_GitHub同步.md` |
| **策略** | `thinkings/2026-12-09_1706_GitHub同步.md` |
| **落地** | G01 goods_text；廢 docs 鏡像／O26／DEPLOY；Mini SSH key＋pull；weekMaker 不開 Opera；Mini `--lan` OK |
| **口徑** | 推 Mini＝G02+G1 git only；禁 worldlens_week_DEPLOY |

**下一動：** 人眼驗 Mini LIFECYCLE；若要合 main／PR 另開口令。

## 本 chat｜收口（O26推Mini｜2026-12-09 09:42）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-09_0942_O26推Mini.md` |
| **策略** | `thinkings/2026-12-09_0942_O26推Mini.md` |
| **落地** | O26 本機 DEPLOY＋zip＋rsync Mini；埠 923x；排除 goods／產品 DB |
| **口徑** | 推 Mini＝另 rsync；遠端成品目錄不刪 |

**下一動：** Mini `--lan` 人眼驗；其餘前收口（工具列／Plan B／git staged）另議。

## 本 chat｜收口（Maker工具列｜2026-12-09 09:05）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-09_0905_Maker工具列.md` |
| **策略** | `thinkings/2026-12-09_0905_Maker工具列.md` |
| **落地** | 六鈕 I/O 核對；G02／O26→頁底；YT＋goods→DB 同列 `lc-sync-pair`；已重產 LIFECYCLE |
| **口徑** | 頂欄＝日常｜頁底＝版控／DEPLOY｜強刷才見 |

**下一動：** 強刷驗排版＋六鈕彈層；續 Plan B／寫作開關／git staged 另議。

## 本 chat｜收口（MakerPlanB｜2026-12-09 08:41）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-09_0841_MakerPlanB.md` |
| **策略** | `thinkings/2026-12-09_0841_MakerPlanB.md` |
| **落地** | LIFECYCLE 動態 fetch＋workshop 獨立；write_ai 全段開關；H00 Plan B；M01／M10 確認 I/O |
| **口徑** | AI 可關＝手替＋TTS／ffmpeg；Vertex 本窗現金貴於 Cursor 池 |

**下一動：** 強刷驗確認窗 I/O／總開關；Plan B 手替一集試 M01→M10 或 CapCut。

## 本 chat｜收口（O26推Mini｜2026-12-09 07:08）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-09_0708_O26推Mini.md` |
| **策略** | `thinkings/2026-12-09_0708_O26推Mini.md` |
| **落地** | O26 本機 DEPLOY＋zip＋rsync Mini；埠 923x；排除 goods／產品 DB |
| **口徑** | 推 Mini＝另 rsync；遠端成品目錄不刪 |

**下一動：** Mini `--lan` 人眼驗；若續 git＝只 commit staged 分支。

## 本 chat｜收口（清缺片｜2026-12-09 01:53）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-09_0153_清缺片.md` |
| **策略** | `thinkings/2026-12-09_0153_清缺片.md` |
| **落地** | 刪 170 缺片 slug；保留 6；create-branch-and-commit **未完成**（staged 仍在） |
| **口徑** | 有片才留 goods；commit 只認 staged、禁再 add、禁 push |

**下一動：** 新分支 `cursor/tts-lyrics-keep-markup`＋只 commit staged；勿帶入 unstaged／vertex 未追蹤。

## 本 chat｜收口（板字分頁｜2026-12-09 01:42）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-09_0142_板字分頁.md` |
| **策略** | `thinkings/2026-12-09_0142_板字分頁.md` |
| **落地** | video_all UI｜歌詞＝TC Regular｜plate_layout.config＋只重渲工人｜Maker 廢日曆改分頁 10 |
| **口徑** | 禁 chat 幹粗活；字級／字型只認 config；L38＝Vertex→Pillow |

**下一動：** 要調字→改 `plate_layout.config.json` 再按只重渲全鏡／渲全鏡；列表用分頁翻。

## 本 chat｜收口（Maker埠O26｜2026-12-08 19:08）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-08_1908_Maker埠O26.md` |
| **策略** | `thinkings/2026-12-08_1908_Maker埠O26.md` |
| **落地** | MBP Maker→903x；O26 本機 DEPLOY＋zip＋rsync Mini（923x） |
| **口徑** | flash 876x｜MBP week 903x｜DEPLOY／Mini 923x；推 Mini 排除 goods／產品 DB |

**下一動：** Mini `--lan` 人眼驗 Maker；MBP 重啟 weekMaker 用 9038／9037。

## 本 chat｜收口（TTS歌詞設定｜2026-12-08 18:44）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-08_1844_TTS歌詞設定.md` |
| **策略** | `thinkings/2026-12-08_1844_TTS歌詞設定.md` |
| **落地** | TTS／lyrics／keep_markup 全面 config 化；整詞表自 flash cp MATCH |
| **口徑** | 禁 py hardcode；整詞唯一權威＝`lyrics_keep_phrases.txt`；〔〕≠ keep |

**下一動：** 改聲線／整詞／防黏只動三份 config＋兩份 assets；對 flash 再同步時先 cp 整詞正本。

## 本 chat｜收口（G01文稿庫｜2026-12-07 22:06）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-07_2206_G01文稿庫.md` |
| **策略** | `thinkings/2026-12-07_2206_G01文稿庫.md` |
| **落地** | week G01 工人＋全量 YT sync 覆寫 privacy＋analytics 重授權＋G01 push 5 集 |
| **口徑** | YT＞goods＞DB；無合格 privacy 不覆寫；G01 非閘門 |

**下一動：** 缺的第 6 支對帳 id 後再 sync＋G01a；保持 token_analytics 有效。

## 本 chat｜收口（O26DEPLOY｜2026-12-07 21:02）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-07_2102_O26DEPLOY.md` |
| **策略** | `thinkings/2026-12-07_2102_O26DEPLOY.md` |
| **落地** | `week_deploy_sync.sh`｜OPS O26｜o25 sync_deploy｜Maker 頂欄｜封存 12 目錄｜923x｜預設 zip｜Mini --lan |
| **口徑** | 中間檔＝O26 任務；DEPLOY／GitHub 不帶封存實體；Mini 保留遠端 goods |

**下一動：** Mini 人眼驗 Maker；需要再 O26＋推 Mini。

## 本 chat｜收口（goods路徑｜2026-12-06 17:29）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-06_1729_goods路徑.md` |
| **策略** | `thinkings/2026-12-06_1729_goods路徑.md` |
| **根因** | compose 成片後 `relative_to(OUT)` 遇 goods symlink resolve 炸 |
| **改動** | `week_storyboard_compose_render`｜`o25_local_exec._workfile_path`｜多工人→`out_rel`｜`flash_lifecycle_print._out_rel` |
| **集** | `2026-12-06_celeb-slot-host-4f18db`｜鏡1 OK |

**下一動：** 續逐鏡 render／OpenArt；路徑 helper 只認 `out_rel`。

## 本 chat｜收口（分鏡連修｜2026-12-06 17:11）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-06_1711_分鏡連修.md` |
| **策略** | `thinkings/2026-12-06_1711_分鏡連修.md` |
| **改動** | `flash_storyboard_openart.py`（推 run）｜`reports_local_http.py`（charset）｜`flash_shot_pieces.out_rel`｜`flash_lifecycle_print`（title／desc 路徑鏈＋全文） |
| **集** | `2026-12-06_celeb-slot-host-4f18db` |

**下一動：** 硬刷 workshop；續逐鏡 OpenArt／成片。

## 本 chat｜收口（修補同步｜2026-12-06 01:10｜來自 week-copilot）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-06_0110_修補同步.md` |
| **策略** | `thinkings/2026-12-06_0110_修補同步.md` |
| **來源** | `worldlens_week-copilot` 同日薩勒曼收口 chat |
| **改動** | `flash_yt_records_to_goods.py`、`flash_lifecycle_print.py` |

**下一動：** 開 o25＋硬刷 Week Maker 驗修補。

## 本 chat｜收口（week停埠｜2026-12-05 20:03）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-05_2003_week停埠.md` |
| **策略** | `thinkings/2026-12-05_2003_week停埠.md` |
| **改動** | `weekMaker.py` `--stop` + `stop_maker_sidecars()`；`weekMaker.sh` 註解 |
| **驗證** | `./weekMaker.sh --stop` 8768／8767 已停 exit 0 |

**下一動：** 要 UI 再 `./weekMaker.sh`；產片續 22adae。

## 本 chat｜收口（O25關閉鈕｜2026-12-05 14:42）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-05_1442_O25關閉鈕.md` |
| **策略** | `thinkings/2026-12-05_1442_O25關閉鈕.md` |
| **功能** | 頁首關閉系統；`/v1/o25_http/stop`；reports 備援；`--stop-all` |
| **狀態** | 已 stop-all；重開服務後再驗鈕 |
| **部署** | 別台＝整包 OUT＋secrets＋各機 cron（非雲端一鍵） |

**下一動：** 重開 O25 HTTP → 試關閉系統；或續 22adae 製片。

## 本 chat｜收口（Studio封面｜2026-12-05 12:08）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-05_1208_Studio封面.md` |
| **策略** | `thinkings/2026-12-05_1208_Studio封面.md` |
| **封面** | Studio AI `IMfvPakmJoRuk.png` → `deliver/thumb.jpg` |

**下一動：** merge → 發佈。

## 本 chat｜收口（合成回退｜2026-12-05 12:02）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-05_1202_合成回退.md` |
| **策略** | `thinkings/2026-12-05_1202_合成回退.md` |
| **放棄** | 本 chat 底盤 KB／PIL pregen／split 推鏡 |
| **對齊** | f27b4d compose + 六鏡重錄 + 建議對照產線改寫 |

**下一動：** 審六鏡 → merge → 發佈。

## 本 chat｜收口（阿爾諾成片｜2026-12-05 09:49）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-05_0949_阿爾諾成片.md` |
| **策略** | `thinkings/2026-12-05_0949_阿爾諾成片.md` |
| **回退** | 產品 004435 + 本集 archive；compose 預設不 scale plate |
| **上載** | `RES-000015` + portrait_intake；`portrait_intake` 補 `import os` |
| **動效** | `WEEK_COMPOSE_PLATE_KB` 修復；鏡 1 movie 已重錄 |

**下一動：** 審鏡 1 → 全鏡錄像／merge → 重上載。

## 本 chat｜收口（工人單工｜2026-12-05 01:32）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-05_0132_工人單工.md` |
| **策略** | `thinkings/2026-12-05_0132_工人單工.md` |
| **單工** | import 禁 export/assemble；四段外 AI 鏈文件化 |
| **脫庫** | `--sync-catalog`／`WORLDLENS_WORKER_SYNC_SYSTEM=1`；O25 import sync |
| **O25** | 匯入面板＋P05 step-io＋workshop③ CLI 複製鈕；已重刷 LIFECYCLE |

**下一動：** 22adae 製圖③；prompt 改動後 FULL bundle `--write`。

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
| **問答** | `chatlogs/2026-12-04_2247_Studio封面.md` |
| **策略** | `thinkings/2026-12-04_2247_Studio封面.md` |
| **封面** | Studio AI 已套用｜`human_pass`｜收據 thumb_source=studio_ai |
| **本機** | `deliver/thumb.jpg`、`out_source/IMNmibeqFaung.png` |

**下一動：** package_episode｜製片／發佈。

## 本 chat｜收口（O25製圖YT｜2026-12-04 22:43）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-04_2243_O25製圖YT.md` |
| **策略** | `thinkings/2026-12-04_2243_O25製圖YT.md` |
| **UI** | POST 更新｜job 先 done｜執行中鎖 backdrop |
| **OpenArt** | #F6F3EC｜flat 快取 mtime+size｜模板+shot3/4/6 |
| **YT** | meta-only 更新 PdD1DGPYe7g；兇手 package_episode（未改碼） |
| **備份** | `entity_backup --scope 產品`（OpenArt canvas） |

**下一動：** 修 package_episode｜可選重製圖｜③錄像。

## 本 chat｜收口（一鏡電影夾｜2026-12-04 19:07）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-04_1907_一鏡電影夾.md` |
| **策略** | `thinkings/2026-12-04_1907_一鏡電影夾.md` |
| **契約** | 電影門牌 `title_desc`｜成片 `movie.mp4`｜非 Shorts |
| **本集** | f27b4d 全鏡重切；舊夾 `*_FULL_20261204T105736Z` |
| **O25** | 來源列＋動作鈕就近；工序面板同分區 |
| **備份** | `entity_backup --scope 產品`（shot-movie-folder） |

**下一動：** 製圖→口播→錄像→merge。

## 本 chat｜收口（分鏡獨立件｜2026-12-04 18:05）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-04_1805_分鏡獨立件.md` |
| **策略** | `thinkings/2026-12-04_1805_分鏡獨立件.md` |
| **契約** | 一鏡＝自洽小片四件；YT＝merge concat |
| **工人／匯入** | `flash_shot_pieces`｜import→assemble |
| **prompt／FULL** | 告示＋再製已改｜`WEEK_FULL_bundle.md` 17:55 |
| **備份** | `entity_backup --scope 產品`（分鏡獨立件） |

**下一動：** 外 AI 件包匯入重跑｜收尾 o25 staging。

## 本 chat｜收口（分鏡shot匯入｜2026-12-04 11:30）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-04_1130_分鏡shot匯入.md` |
| **策略** | `thinkings/2026-12-04_1130_分鏡shot匯入.md` |
| **工人** | plate 必 xy；lib_id MD5（`compose_resource_id`）；Tesla 換檔 |
| **匯入** | out_source→deliver（slug+RES）；archive 舊 memo／compose／mp4 |
| **試看** | shot_01 43.4s｜shot_02 36.8s｜shot_03 65.4s｜shot4–6 未出 |

**下一動：** 過镜1–3 → shot4…6 或 merge。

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
| **問答** | `chatlogs/2026-12-02_0224_分鏡透明底.md` |
| **策略** | `thinkings/2026-12-02_0224_分鏡透明底.md` |
| **temp** | 字級加大＋透明／色鍵填色｜shot1–3｜`shots123_transparent_preview_5s.mp4` |
| **template** | 分鏡／佈局／歌詞門牌｜`storyboard_frame_postprocess`｜product_template memo｜歌詞 12→18 |
| **禁改** | `goods/week/2026-12-01_celeb-slot-host-e1dc8a/**` |
| **備份** | `entity_backup`＋`product_prompt_backup 匯報`｜sha256=`cae547fe` |

**下一動：** 跟新殼重跑分鏡 openart｜K00／L08｜O25。

## 本 chat｜收口（WEEK模板升版｜2026-12-02 01:52）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-02_0152_WEEK模板升版.md` |
| **策略** | `thinkings/2026-12-02_0152_WEEK模板升版.md` |
| **升版** | `promote --slug e1dc8a --confirm`｜archive `REV_20261201T174936Z`｜42 檔 |
| **目錄** | 補 `db_mirror`／`storyboard_frames`／`openart_batches`＋archive；工人 skeletons 固化 |
| **清理** | 實例草稿／頻道收據剔出模板；`#JensenHuang`→占位 |

**下一動：** K00 驗證｜封面 L08｜O25。

## 本 chat｜收口（匯報成片上載｜2026-12-02 01:42）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-02_0142_匯報成片上載.md` |
| **策略** | `thinkings/2026-12-02_0142_匯報成片上載.md` |
| **成片** | `deliver/yt_upload.mp4`｜shot＋10%｜歌詞 fs81｜7 shots |
| **上載** | `1OhyuGGjOXI`｜先 private→Studio public｜goods `upload/` 已對齊 |
| **工人** | `parse_yt_meta` 切標籤｜`write_upload_result`→`upload/` |
| **備份** | `entity_backup product:week`｜門牌 unchanged |

**下一動：** 封面；O25 確認營運格 privacy=public。

## 本 chat｜收口（DB閘門・門牌｜2026-12-01 21:37）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-01_2137_DB閘門與門牌.md` |
| **策略** | `thinkings/2026-12-01_2137_DB閘門與門牌.md` |
| **規則** | PRODUCT_SHEET／RULES_CANON／`no-db-to-goods-auto`（week＋flash） |
| **O25** | 禁 mkdir 假貨｜無樹不列｜清 stub 170 |
| **e1dc8a** | 標題＝講稿抬頭「私人風波→辭職空窗與復職定錨」 |
| **門牌** | 選題私情偏向｜廢行業打散｜分鏡中文｜禁外框（已備份） |

**下一動：** 強刷 O25；外 AI 用新選題／分鏡規；可補導入後 knife payload 覆寫。

## 本 chat｜收口（YT同步・執行log｜2026-12-01 15:28）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-01_1528_YT同步log.md` |
| **策略** | `thinkings/2026-12-01_1528_YT同步log.md` |
| **o25** | `0.13`｜`run_always_async`｜`job_cancel`｜admin jobs async |
| **程式** | `flash_yt_records_to_goods.py`｜`o25_local_exec.py`｜`flash_lifecycle_print.py`｜`flash_product_scaffold.py`（clone 略過實例分鏡） |

**下一動：** 實測頂欄同步（指定當日）；若要回滾 11 月誤同步庫列另開口令。

## 本 chat｜收口（Davit主頁・外AI bundle｜2026-12-01 12:23）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-01_1223_Davit主頁.md` |
| **策略** | `thinkings/2026-12-01_1223_Davit主頁.md` |
| **程式** | `flash_manual_ai_bundle.py`｜`flash_lifecycle_print.py`｜`command_menu_print.py`｜`video_ui_labels.py` |
| **路徑** | template `export/manual_ai/`｜K00 `export/WEEK_FULL_bundle.md` |
| **UI** | LIFECYCLE 頂應用說明｜標題 Davit Maker｜口令大小寫＋單詞別名 |

**下一動：** 外 AI 實測 bundle→Gemini；或接 slug 選題／寫稿（見 1036 chat）。

## 本 chat｜收口（試片轉選題｜2026-12-01 10:36）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-01_1036_匯報試片.md` |
| **策略** | `thinkings/2026-12-01_1036_選題寫稿.md` |
| **程式** | `week_memo_video.py`（歌詞 clip、均分試剪）｜`week_capcut_worker.py`（版面 prompt） |
| **slug** | `2026-12-01_celeb-slot-host-e1dc8a`｜8 shots 圖圖齊｜內容刀口未對齊 |
| **試片** | `deliver/storyboard_capcut_preview_10s.mp4` |

**下一動：** **新 chat → WEEK 選題／寫稿方向**；勿先全片合成。

## 本 chat｜收口（分鏡169・context｜2026-12-01 08:57）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-01_0857_分鏡169.md` |
| **策略** | `thinkings/2026-12-01_0857_分鏡169.md` |
| **程式** | `week_memo_video.py`｜`openart_cli_runner.py` |
| **slug** | `2026-12-01_celeb-slot-host-e1dc8a`｜8 shots 16:9｜crossfade 預覽 OK |
| **文檔** | `notes/用AI做動畫最省錢的核心策略.md`｜分鏡 README 鏈接 |

**下一動：** 新 chat 接續（勿拖長本 agent_id）；可重渲上載片或續寫作。

## 本 chat｜收口（無頭 K01｜2026-12-01・槽e1dc8a）

| 項 | 內容 |
|---|---|
| **鎖題** | 貝佐斯 Bezos｜無人機與議會門｜`goods/week/2026-12-01_celeb-slot-host-e1dc8a` |
| **刀** | Telegraph 2025-11-30：Darlington議會僅暫准基建，亞馬遜將每小時無人機架次砍半逾50%，貝佐斯十多年前空運願景再遭地方規劃與噪音卡關 |
| **vs public** | 近窗庫內無貝佐斯 uploaded public（11-30清庫）｜新刀｜可過 |

**下一動：** **快訊寫文稿**（W01｜本 slug）

**口令：** 快訊寫作｜產品ID `2026-12-01_celeb-slot-host-e1dc8a`

## 本 chat｜收口（portrait閘・K01勿動｜2026-12-01 00:02）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-12-01_0002_portrait閘.md` |
| **策略** | `thinkings/2026-12-01_0002_portrait閘.md` |
| **口徑** | 靜默發佈＝唯一上載閘；K01 top10＝產品特性 |
| **文檔** | `portrait_top10_archive.py`｜`portraits/INDEX.md`｜`_archive/README.md` |

**下一動：** 延續下架清庫收口｜`o25_local_exec` 重啟｜勿恢復 portrait_gate 硬閘

## 本 chat｜收口（下架清庫・O25執行｜2026-11-30 23:46）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-30_2346_下架清庫.md` |
| **策略** | `thinkings/2026-11-30_2346_下架清庫.md` |
| **變更** | `flash_offline_purge.py`｜`o25_local_exec.py`｜`flash_lifecycle_print.py`｜`INFRA_SET.json` |
| **清庫** | 下架本機 104｜庫 drop 104｜備份 -98 stamp｜trash ~350MB |

**下一動：** `o25_local_exec.py --stop` 再啟｜O25 K01 執行鈕 smoke｜口令 **影片列表**

## 本 chat｜收口（資源大臣・今日 UI｜2026-11-30 21:59）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-30_2159_資源大臣.md` |
| **策略** | `thinkings/2026-11-30_2159_資源大臣.md` |
| **變更** | `resource_minister.py`｜`ops_console_print.py` |
| **產物** | `reports/OPS_CONSOLE.html#ops-minister`（今日口徑已刷） |

**下一動：** 人眼驗 OPS 資源區｜O22/O24 若要全帳｜延續 catalog_steward／M03 見上表脈絡。

**口令：** 讀資源帳（O22）｜資源報表（O24）｜讀本地報表

## 本 chat｜收口（O25製片・OAuth｜2026-11-30 21:48）

| 项 | 内容 |
|---|---|
| **问答** | `chatlogs/2026-11-30_2148_O25製片.md` |
| **策略** | `thinkings/2026-11-30_2148_O25製片.md` |
| **变更** | `run_episode.sh`｜`flash_lifecycle_print.py`｜`flash_step_io.py`｜`o25_local_exec.py`｜`flash_prepare_public.py` |
| **产线** | ac3a46 已 public；331bf4 仅开壳；Analytics OAuth 完成（B 槽） |

**下一动：** `python3 ops/system/catalog_steward.py`｜O25 强刷｜o25-exec 重启（若 M00 拒跑）。

**口令：** 影片列表｜同步线上数据｜影片发佈（M02）

## 本 chat｜收口（工序IO・无队列｜2026-11-30 19:34）

| 项 | 内容 |
|---|---|
| **问答** | `chatlogs/2026-11-30_1934_工序IO.md` |
| **策略** | `thinkings/2026-11-30_1934_工序IO.md` |
| **变更** | `flash_step_io.py`｜O25 I/O 链 + workfile｜队列/cron 闸｜废 pass/锁 UI｜发佈伦理 conf |
| **产物** | `LIFECYCLE.html` 重生｜`o25_local_exec` workfile API |

**下一動：** 強刷 O25 + o25-exec｜`關 Cron發佈`｜封面 Studio 對過後按需 M03／M02。

**口令：** 影片列表｜影片發佈（M02）｜菜單

## 本 chat｜收口（零快訊第二波｜2026-11-30 17:04）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-30_1704_零快訊.md` |
| **策略** | `thinkings/2026-11-30_1704_零快訊.md` |
| **變更** | `OPS_CATALOG` 影片*／v10；`command_local_cli`；系統清快訊；O25 複製鍵；Cron製作；去 Shorts 標 |
| **產物** | `LIFECYCLE.html` 重生 |

**下一動：** 強刷菜單／O25 驗口令卡｜**影片選題**｜清 produce_queue 廢候選。

**口令：** 影片列表｜影片選題｜菜單

## 本 chat｜收口（影片系統分層｜2026-11-30 16:52）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-30_1652_影片系統.md` |
| **策略** | `thinkings/2026-11-30_1652_影片系統.md` |
| **變更** | `video_ui_labels`；系統去快訊詞；`product_uid=flash`；`o25_blurb`；O25/菜單顯示影片 |
| **備份** | `entity_backup` 產品（note 影片介面第一波） |

**下一動：** 強刷 O25／菜單｜處理 `produce_queue` 廢候選｜新題或 **cmd 遷移** 規劃。

**口令：** 影片列表（`flash_lifecycle_print.py --open`）｜菜單｜快訊選題（鍵名）

## 本 chat｜收口（O25 日曆・口令｜2026-11-30 16:25）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-30_1625_O25口令.md` |
| **策略** | `thinkings/2026-11-30_1625_O25口令.md` |
| **變更** | 日曆去 `__all__`；`command_menu_print` 共用口令列 CSS＋O25 嵌入結構；`flash_lifecycle_print` 引 `flash_commands_section_css` |
| **產物** | `ops/template/WEEK/reports/LIFECYCLE.html`（重生） |

**下一動：** 強刷 O25｜**快訊寫文稿**（`2026-11-30_celeb-slot-host-63be3d`）。

**口令：** 快訊寫文稿｜快訊產品列表（`flash_lifecycle_print.py --open`）｜菜單

## 本 chat｜收口（O25 版面｜2026-11-30 15:05）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-30_1505_O25版面.md` |
| **策略** | `thinkings/2026-11-30_1505_O25版面.md` |
| **根因** | `td`+內層共用 `*-ctl` → `display:flex` 破 table 欄 |
| **變更** | `flash_lifecycle_print.py`（extra=`*-review`；CSS 內層 flex；欄寬） |

**下一動：** 強刷 O25 驗①–⑨ 對齊｜**快訊寫文稿**（`2026-11-30_celeb-slot-host-63be3d`）。

**口令：** 快訊寫文稿｜`flash_lifecycle_print.py --open`｜菜單

## 本 chat｜收口（無【過】落地｜2026-11-30 13:49）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-30_1349_無過落地.md` |
| **策略** | `thinkings/2026-11-30_1349_無過落地.md` |
| **變更** | OPS 退休 K02/K04/K07｜O25 產物態｜enqueue 無 publish_pass｜backfill 229｜PRODUCT_SHEET + notes |
| **可選** | preflight 餘檢｜LIFECYCLE 內嵌 JS 文案｜Cron 關 silent_passes 呼叫 |

**下一動：** **快訊寫文稿**（slug `2026-11-30_celeb-slot-host-63be3d`）｜**菜單** 確認無【過】項。

**口令：** 快訊寫作｜快訊生命週期報（`flash_lifecycle_print.py --open`）｜菜單

## 本 chat｜收口（快訊系統移植｜flash_system_migration v2｜2026-11-30 12:12）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-30_1212_快訊移植.md` |
| **策略** | `thinkings/2026-11-30_1212_快訊移植.md` |
| **輸出** | `flash_system_migration/`（源＝`prompts/`；**禁**舊 `export/migration_prompts`） |
| **工人** | `ops/template/WEEK/flash_system_migration_build.py` |

**下一動：** 外遷驗收 **或** 接續 **快訊寫文稿**（`2026-11-30_celeb-slot-host-63be3d`）。

**口令：** 快訊寫作｜菜單｜（重建移植包）`flash_system_migration_build.py`

## 本 chat｜收口（無頭 K01｜2026-11-30・槽63be3d）

| 項 | 內容 |
|---|---|
| **鎖題** | 黃仁勳 Huang｜谷歌與晶片門｜`goods/week/2026-11-30_celeb-slot-host-63be3d` |
| **刀** | Taipei Times/Telegraph 2025-11-29~30：傳Meta重金洽購谷歌TPU分流、Gemini 3靠自研晶片逼位；黃訪台稱須跑得更快捍衛GPU領先 |
| **vs public** | 近作「訓令與AI門」11-29 public｜新刀｜可過 |

**下一動：** **快訊寫文稿**（W01｜本 slug）

**口令：** 快訊寫作｜產品ID `2026-11-30_celeb-slot-host-63be3d`

## 本 chat｜收口（K01 本機 bad_slug｜o25 對齊｜2026-11-30 11:09）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-30_1109_K01放行.md` |
| **策略** | `thinkings/2026-11-30_1109_K01放行.md` |
| **根因** | UI CLI＝`flash_auto_topic.sh`；sidecar 只認 `mbp_auto_topic.sh` → `_k01_`→`bad_slug` |
| **變更** | `ops/system/o25_local_exec.py` K01／B2 白名單＋log 路徑 |

**下一動：** 重啟 **o25-exec** → O25 強刷 → 本機 K01；通後 **快訊選題** 或 **開 Cron製作**。

**口令：** 快訊選題｜菜單｜開 Cron製作

## 本 chat｜收口（OPS 口令併頁・滿寬・大臣淺色｜2026-11-30 04:23）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-30_0423_OPS併頁.md` |
| **策略** | `thinkings/2026-11-30_0423_OPS併頁.md` |
| **正本** | `OPS_CONSOLE.html`｜`command_menu_print.py`｜`ops_console_print.py` |
| **變更** | 口令併 OPS｜大臣縮＋淺色｜風險表欄寬｜面板 100% 寬 |

**下一動：** 8765 硬刷驗三區；常態口令用 **菜單** 或 O25 連 OPS。

**口令：** 菜單｜快訊生命週期報｜讀資源帳

## 本 chat｜收口（匯報物理移除・reports 清｜2026-11-30 03:35）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-30_0335_匯報移除.md` |
| **策略** | `thinkings/2026-11-30_0335_匯報移除.md` |
| **交接** | `runs/WEEK_DECOMMISSION.md` |
| **變更** | 刪 WEEK 樹／備份；摘 product_codes；清 OPS week；刪 WEEK_LIFECYCLE HTML |

**下一動：** 快訊 **開 Cron製作** 或 **菜單**；勿匯報產線。

**口令：** 菜單｜開 Cron製作｜讀本地報表

## 本 chat｜收口（二次 handoff・無新改動｜2026-11-30 02:45）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-30_0245_二次收口.md` |
| **策略** | `thinkings/2026-11-30_0245_二次收口.md` |
| **鏈正文** | `chatlogs/2026-11-30_0244_快訊自洽.md` |
| **變更** | 無新產線／門牌；複式收口 stamp |

**下一動：** 同 02:44｜**開 Cron製作**｜**匯報製片鏈 parity**

**口令：** 開 Cron製作｜匯報製片鏈 parity｜菜單

## 本 chat｜收口（快訊基建自洽・host・cron｜2026-11-30 02:44）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-30_0244_快訊自洽.md` |
| **策略** | `thinkings/2026-11-30_0244_快訊自洽.md` |
| **FLASH** | Cron 收斂包內｜gate 路徑｜無 legacy_db｜索引／marker 正本 |
| **基建** | cronlogs｜host local｜path_audit 無 REDIRECT |
| **未做** | 匯報 parity｜各機 crontab 重裝 |

**下一動：** 本機 **開 Cron製作**；匯報線續製片鏈 parity。

**口令：** 開 Cron製作｜匯報製片鏈 parity｜菜單

## 本 chat｜收口（匯報快訊 parity・L03無頭｜2026-11-30 00:30）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-30_0030_匯報快訊parity.md` |
| **策略** | `thinkings/2026-11-30_0030_匯報快訊parity.md` |
| **L01** | `mbp_auto_week_topic`｜o25 L01 白名單｜O26 無頭選題 |
| **L03** | `cli_k03`→`mbp_auto_week_narration_once`｜`week_ai_stage_emit`｜>180s｜`WEEK_NARRATION_ONLY` |
| **未做** | top10 與快訊同源鏡像｜`week_topic_auto_gate`｜produce_queue／Mini 製片 |

**下一動：** `week_lifecycle_print.py --open` 在製 slug 點 L03 執行；或續 **匯報 top10 鏡像**。

**口令：** 匯報生命週期報｜匯報 top10 鏡像｜匯報製片鏈 parity

## 本 chat｜收口（匯報 O26・CLI・撤 O16｜2026-11-29 23:10）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_2310_匯報O26.md` |
| **策略** | `thinkings/2026-11-29_2310_匯報O26.md` |
| **O26** | 工序 L01–L08｜`lc-l01-*` id｜禁快訊產線文案 |
| **CLI** | `week_topic_lock.py`｜菜單 L01–L03 可複製 |
| **口令** | O16/O17 retired｜質量 cap2 註記 |

**下一動：** `week_lifecycle_print.py --open` 核對 L01 彈層；續匯報在製或 L03 chat 寫稿。

**口令：** O26｜匯報選題｜`command_menu_print.py --html --open`

## 本 chat｜收口（handoff 複 stamp｜2026-11-29 21:02）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_2102_門牌分檔.md` |
| **策略** | `thinkings/2026-11-29_2102_門牌分檔.md` |
| **變更** | 無新產線／門牌改動；延續 20:55 收口 |
| **鏈** | `chatlogs/2026-11-29_2055_門牌分檔.md` |

**下一動：** 同 20:55｜快訊生命週期報重刷｜O25 續在製。

**口令：** handoff 已寫｜快訊生命週期報｜O25 外開

## 本 chat｜收口（門牌分檔・O25執行釐清｜2026-11-29 20:55）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_2055_門牌分檔.md` |
| **策略** | `thinkings/2026-11-29_2055_門牌分檔.md` |
| **門牌** | 語意 18 分檔｜`flash_prompt_io`｜可攜 `快訊產製可攜說明.md` |
| **行為** | 外改 prompt 不自動改 Cursor chat；工人讀碟即新 |
| **O25** | 執行鈕≠全靜默；分 chat／本機／AI／工人 |

**下一動：** **快訊生命週期報** 重刷｜或匯出可攜包給外平台；續在製走 O25 本 chat 或本機 K03。

**口令：** 快訊生命週期報｜`flash_prompt_io.py --export-dir …`｜O25 外開

## 本 chat｜收口（O25 maker 列｜2026-11-29 20:16）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_2016_O25maker.md` |
| **策略** | `thinkings/2026-11-29_2016_O25maker.md` |
| **maker** | `host \| by whom`｜表頭 **maker**｜四象限 UI/Cron |
| **資料** | event `host` 優先｜UPLOAD 補缺｜禁硬預設機別 |
| **工人** | `ops/template/WEEK/flash_lifecycle_print.py` |

**下一動：** 8765 強刷核對 maker｜續在製 f44141 或 Cron 鏈（見菜單Cron 收口）。

**口令：** O25 外開｜`flash_lifecycle_print.py`｜產品ID `2026-11-29_celeb-slot-host-f44141`

## 本 chat｜收口（菜單 Cron・conf｜2026-11-29 20:16）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_2016_菜單Cron.md` |
| **策略** | `thinkings/2026-11-29_2016_菜單Cron.md` |
| **菜單** | 靜默 Cron 四鍵＋**A04**；廢 C01；`ensure_picks` 已對齊 |
| **conf** | `CRON_SCHEDULE_INDEX.md`｜slots **10:00,18:00**｜publish **10m** |
| **備份** | `entity_backup --scope 基建`（20:18 頃） |

**下一動：** **A04 讀 Cron 設定** → 改 conf → **開 Cron製作**＋**開 Cron發佈**（Mini 同步）｜**快訊上封面**（3a5bb1）。

**口令：** A04｜開 Cron製作｜開 Cron發佈｜`command_menu_print.py --html --open`

## 本 chat｜收口（靜默 Cron・口令全屏｜2026-11-29 17:17）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_1717_靜默Cron.md` |
| **策略** | `thinkings/2026-11-29_1717_靜默Cron.md` |
| **靜默** | 五段；**靜默審核**＝K07 工人入 `publish_queue[]` |
| **Cron** | **A02/B01** 製作｜**A03/B02** 發佈｜關製作不卸發佈 |
| **菜單** | 全寬 grid｜`command_menu_print.py --html` |

**下一動：** 視需要 **開 Cron製作**＋**開 Cron發佈**（Mini 同步）｜解禁 W01 前勿期望 auto tick｜**快訊上封面**（3a5bb1）。

**口令：** `command_menu_print.py --html --open`｜開 Cron製作｜開 Cron發佈｜產品ID `2026-11-29_celeb-slot-host-3a5bb1`

## 本 chat｜收口（快訊發佈・多頻道・庫校正｜2026-11-29 14:55）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_1455_發佈頻道.md` |
| **策略** | `thinkings/2026-11-29_1455_發佈頻道.md` |
| **預設發佈** | `m02_default_channel_key` → `upload_config.targets[0]`（大亨快訊） |
| **多頻道** | `--channel a,b`｜省略 `--channel`＝config 全 targets |
| **上載閘** | mismatch 硬拒；`channelId` 空→WARN+期望 UC 寫庫 |
| **校正** | `548acf` M02 reconcile 完成｜O25 ⑨ oembed 頻道名 |

**下一動：** **快訊上封面**（3a5bb1）｜可選上載庫批次 dry-run reconcile。

**口令：** O25 外開｜快訊發佈（dahang_kuaixun）｜產品ID `2026-11-29_celeb-slot-host-3a5bb1`

## 本 chat｜收口（選題微調・K01 試跑・還原｜2026-11-29 14:13）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_1413_選題還原.md` |
| **策略** | `thinkings/2026-11-29_1413_選題還原.md` |
| **門牌** | 試改已還原｜正本＝chat 開頭 **top10 白名單** `PROMPT.txt` |
| **測試** | 無頭 K01→埃里森槽已刪；token 已花留 event_log |

**下一動：** **3a5bb1** Studio／封面；若要「路人煩惱」口味→新 chat **備份物正本** 後再改【1】。

**口令：** O25 外開｜快訊上封面｜產品ID `2026-11-29_celeb-slot-host-3a5bb1`

## 本 chat｜收口（O25 Studio 說明・生命週期｜2026-11-29 09:27）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_0927_O25說明.md` |
| **策略** | `thinkings/2026-11-29_0927_O25說明.md` |
| **工人** | `flash_lifecycle_print.py`｜`yt-desc` ⑤⑥⑦（在製＋近線回看） |
| **在製／近線** | `2026-11-29_celeb-slot-host-3a5bb1`｜出庭與實驗門｜`yt_title_desc.txt` 已掛 kit |

**下一動：** O25 **強刷** 核對【說明】；續 Studio 或 **快訊上封面**（若未過⑧）。

**口令：** 生命週期 O25 外開｜`flash_lifecycle_print.py`｜產品ID `2026-11-29_celeb-slot-host-3a5bb1`

## 本 chat｜收口（SDK USAGE 略過・祖克柏寫稿完｜2026-11-29 09:06）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_0906_USAGE略過.md` |
| **策略** | `thinkings/2026-11-29_0906_USAGE略過.md` |
| **在製** | `2026-11-29_celeb-slot-host-3a5bb1`｜出庭與實驗門｜`mark-zuckerberg` |
| **講稿** | `goods/week/…3a5bb1/audio/narration_v2_hormone.txt` |
| **工人** | `flash_agent_progress` USAGE 提示改友好 |

**下一動：** **快訊文稿過** → **快訊備公開資源**（M00 前段）

**口令：** 快訊文稿過｜快訊備公開資源｜產品ID `2026-11-29_celeb-slot-host-3a5bb1`

## 本 chat｜收口（無頭 K01｜2026-11-29・槽3a5bb1）

| 項 | 內容 |
|---|---|
| **鎖題** | 祖克柏 Zuckerberg｜出庭與實驗門｜`goods/week/2026-11-29_celeb-slot-host-3a5bb1` |
| **刀** | Reuters/CNN 2025-11-23~25：Mercury停用臉書實驗顯示解封憂鬱焦慮較低後叫停；LA法院裁定祖克柏須親赴青年訴訟出庭 |
| **vs public** | 近作「訴狀與媒體門」11-28 public｜新刀｜可過 |

**下一動：** **快訊寫文稿**（W01｜本 slug）— **已完成**（見上收口 09:06）

**口令：** 快訊寫作｜產品ID `2026-11-29_celeb-slot-host-3a5bb1`

## 本 chat｜收口（top10 白名單・許偉明釋疑｜2026-11-29 08:46）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_0846_top10白名单.md` |
| **策略** | `thinkings/2026-11-29_0846_top10白名单.md` |
| **門牌** | `PROMPT.txt`｜`TOP10_PERSON_ALLOW.json`（2026-11-28 成效前十） |
| **工人** | `topic_auto_gate` 白名單硬閘；`tony-xu`＝FAIL |
| **在製** | `70a4e8` 許偉明＝降格題｜**建議廢** |

**下一動：** 廢 `70a4e8`；續 **快訊寫文稿**（`bdba16` 馬斯克）或白名單內重選題。

**口令：** `flash_topic_discard --slug 2026-11-29_celeb-slot-host-70a4e8`｜快訊寫作｜快訊選題

## 本 chat｜收口（無頭 K01｜2026-11-29・槽bdba16）

| 項 | 內容 |
|---|---|
| **鎖題** | 馬斯克 Musk｜沙國與算力門｜`goods/week/2026-11-29_celeb-slot-host-bdba16` |
| **刀** | Geo/華盛頓投資論壇 2025-11-29：xAI在沙特建500兆瓦首座海外資料中心並部署Grok |
| **vs public** | 近作「歐洲門與晶片節拍」11-28 public｜新刀｜可過 |

**下一動：** **快訊寫文稿**（W01｜本 slug）

**口令：** 快訊寫作｜產品ID `2026-11-29_celeb-slot-host-bdba16`

## 本 chat｜收口（8765 報表 HTTP・區網｜2026-11-29 08:23）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_0823_8765報表區網.md` |
| **策略** | `thinkings/2026-11-29_0823_8765報表區網.md` |
| **8765** | 五報表 HTTP＋`reports_http_nav`；菜單碟上 `ops/` 映射 |
| **區網** | `reports_local_http --lan`｜MBP `192.168.50.127:8765` |
| **外開** | 產線／產品／資源／菜單工人 `--open`（可 `--lan`） |

**下一動：** 手機驗證產品／產線／口令 URL；續 **快訊寫文稿**（`2026-11-29_celeb-slot-host-70a4e8`）。

**口令：** `快訊寫作`｜`python3 ops/system/command_menu_print.py --html --open --lan`

## 本 chat｜收口（O25 區網・手機 UI｜2026-11-29 08:03）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_0803_O25區網手機.md` |
| **策略** | `thinkings/2026-11-29_0803_O25區網手機.md` |
| **區網** | `--lan` on reports-http + o25-exec；JS 跟 host 連 8766 |
| **手機** | 標題 25vw 固定；日曆下拉；無庫況框；30s 側車同步 |
| **報表** | `reports/FLASH_LIFECYCLE.html`＋`.data.json`（已重刷） |

**下一動：** 區網驗證手機本機執行；續 **快訊寫文稿**（70a4e8 等表內在製）。

**口令：** `python3 ops/template/WEEK/flash_lifecycle_print.py --open --lan`

## 本 chat｜收口（無頭 K01｜2026-11-29・槽70a4e8）

| 項 | 內容 |
|---|---|
| **鎖題** | 許偉明 Xu｜單棧與開銷門｜`goods/week/2026-11-29_celeb-slot-host-70a4e8` |
| **刀** | Motley Fool/AP 2025-11-27：Tony Xu稱2026將DoorDash/Wolt/Deliveroo收成單一全球技術棧並推AI原生與自動送餐，CFO示警開銷拉高、盤後下挫 |
| **vs public** | 近窗無許偉明 uploaded public（11-28清庫）｜新刀｜可過 |

**下一動：** **快訊寫文稿**（W01｜本 slug）

**口令：** 快訊寫作｜產品ID `2026-11-29_celeb-slot-host-70a4e8`

## 本 chat｜收口（A上载・O25快照｜2026-11-29 06:57）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_0657_A上载O25.md` |
| **策略** | `thinkings/2026-11-29_0657_A上载O25.md` |
| **⑦** | 手動發 A/B + 本機執行；禁無參 queue_worker |
| **A** | API 啟用後上載 OK；OAuth 工人 O19a |
| **O25** | 聽/看 fallback；⑨營運＝重生報表／強刷 |

**下一動：** 驗 bdb126 近線⑨；若要做 **exec→自動刷新 O25** 開新需求。

**口令：** `python3 ops/template/WEEK/flash_lifecycle_print.py --open`

## 本 chat｜收口（無頭 K01｜2026-11-29・槽bdb126）

| 項 | 內容 |
|---|---|
| **鎖題** | 科里森 Collison｜牌照與監管門｜`goods/week/2026-11-29_celeb-slot-host-bdb126` |
| **刀** | The Paypers/NCRC 2025-11-27：社區金融聯盟促OCC否決Stripe旗下Bridge National Trust全國信託銀行牌照；指穩定幣託管避聯準會監管 |
| **vs public** | 近窗無科里森 uploaded public（11-28清庫）｜新刀｜可過 |

**下一動：** **快訊寫文稿**（W01｜本 slug）

**口令：** 快訊寫作｜產品ID `2026-11-29_celeb-slot-host-bdb126`

## 本 chat｜收口（O25 ① prompt・廢 CLI｜2026-11-29 04:54）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_0454_O25選題UI.md` |
| **策略** | `thinkings/2026-11-29_0454_O25選題UI.md` |
| **O25** | ① **prompt** 按鈕；`flash_auto_topic_agent` 與 PROMPT.txt 同源展示 |
| **廢** | 彈層複製 only；不本機執行 CLI |
| **報表** | `reports/FLASH_LIFECYCLE.html`＋`.data.json`（已重刷） |

**下一動：** 驗 O25 prompt／刀；埃里森 **快訊寫文稿**（`2026-11-29_celeb-slot-host-ad318a`）。

**口令：** 快訊寫作｜產品ID `2026-11-29_celeb-slot-host-ad318a`

## 本 chat｜收口（無頭 K01｜2026-11-29・槽ad318a）

| 項 | 內容 |
|---|---|
| **鎖題** | 埃里森 Ellison｜融資與信用門｜`goods/week/2026-11-29_celeb-slot-host-ad318a` |
| **刀** | FT/Reuters/Morgan Stanley 2025-11-28：銀行洽再借380億美元供Oracle與Vantage為OpenAI擴資料中心；五年CDS升至2022以來高點 |
| **vs public** | 近作「護盤與蒸發」2026-11-19_celeb-ellison-backstop-evaporate public｜新刀｜可過 |

**下一動：** **快訊寫文稿**（W01｜本 slug）

**口令：** 快訊寫作｜產品ID `2026-11-29_celeb-slot-host-ad318a`

## 本 chat｜收口（無頭 K01｜2026-11-29・槽4f25f0）

| 項 | 內容 |
|---|---|
| **鎖題** | 貝佐斯 Bezos｜片約與紀錄門｜`goods/week/2026-11-29_celeb-slot-host-4f25f0` |
| **刀** | NY Post/People/Independent 2025-11-28：Muse Films 宣布，Amazon MGM 四億美元《MELANIA》定檔 2026/1/30 院線；華郵利益揭露疑雲 |
| **vs public** | 近作「否決與稅補」2026-11-28_celeb-bezos-wawayanda-pilot-veto-taxbreak public｜新刀｜可過 |

**下一動：** **快訊寫文稿**（W01｜本 slug）

**口令：** 快訊寫作｜產品ID `2026-11-29_celeb-slot-host-4f25f0`

## 本 chat｜收口（無頭 K01｜2026-11-29）

| 項 | 內容 |
|---|---|
| **鎖題** | 祖克柏 Zuckerberg｜內參與出庭門｜`goods/week/2026-11-29_celeb-slot-host-a7f16d` |
| **刀** | Reuters/CNN 2025-11-23~25：Mercury 停用臉書實驗解封顯示抑鬱焦慮較低後叫停；法院裁定祖克柏須親自出庭 youth 訴 |
| **vs public** | 近作「訴狀與媒體門」2026-11-28_celeb-zuckerberg-sweden-scam-ads-police｜新刀｜可過 |

**下一動：** **快訊寫文稿**（W01｜本 slug）

**口令：** 快訊寫作｜產品ID `2026-11-29_celeb-slot-host-a7f16d`

## 本 chat｜收口（無頭 K01｜2026-11-29・廢候選）

| 項 | 內容 |
|---|---|
| **鎖題** | 黃仁勳 Huang｜訓令與AI門｜`goods/week/2026-11-29_celeb-slot-host-548acf` |
| **刀** | Business Insider 2025-11-26／Tom's Hardware 2025-11-28：財報後全員會議外洩，當面斥責要員工少用AI的管理層「你瘋了嗎」 |
| **vs public** | 近作「調查與聽證」2026-11-28_celeb-huang-probe-congress-dec｜新刀｜可過 |

**下一動：** **快訊寫文稿**（W01｜本 slug）

**口令：** 快訊寫作｜產品ID `2026-11-29_celeb-slot-host-548acf`

## 本 chat｜收口（無頭 K01｜2026-11-29・廢槽）

| 項 | 內容 |
|---|---|
| **鎖題** | 馬斯克 Musk｜召回與斷電門｜`goods/week/2026-11-29_celeb-slot-host-5dc8f7` |
| **刀** | Electrek/Bloomberg Law 2025-11-28：佛州集體訴訟指控 Powerwall 2 召回以 OTA 遠端放空，居家備援癱瘓 |
| **vs public** | 近作「谷歌與算力租約」「歐洲門與晶片節拍」11-28｜新刀｜可過 |
| **狀態** | **skipped**（候選廢） |

## 本 chat｜收口（O25 K01 進度｜2026-11-29 03:46）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_0346_O25K01進度.md` |
| **策略** | `thinkings/2026-11-29_0346_O25K01進度.md` |
| **工人** | `_flash_run_log.sh`｜`flash_agent_progress.py`｜O25【快訊選題】按鈕 |
| **emit** | `topic_candidates`→O25 刷新；K01 殼收尾 `flash_lifecycle_refresh` |
| **保留** | 分段產線 live log（至 tail 提示句）；**未**堵 W01 一鍵 |

**下一動：** O25【快訊選題】→ 終端跑 K01 → 重載頁；或鎖題過後寫稿。

**口令：** 快訊選題｜快訊寫作｜`python3 ops/template/WEEK/flash_lifecycle_print.py --open`

## 本 chat｜收口（O25廢同步｜2026-11-29 02:58）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_0258_O25廢同步.md` |
| **策略** | `thinkings/2026-11-29_0258_O25廢同步.md` |
| **O25** | 廢僅 `lc-lit`；侧車 JSON；emit 自動刷；禁 auto-poll |
| **工人** | `flash_lifecycle_refresh.py`｜`reports_local_http.py` |
| **報表** | `reports/FLASH_LIFECYCLE.html`＋`.data.json` |

**下一動：** 馬斯克 ⑤【過】或製錄像；奧特曼 ⑦發佈；O25 硬刷驗黃框【廢】。

**口令：** 快訊生命週期報 `--open`｜快訊製片過（stage video）

## 本 chat｜收口（⑦′去留言 CTA｜2026-11-29 01:11）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_0111_⑦去留言.md` |
| **策略** | `thinkings/2026-11-29_0111_⑦去留言.md` |
| **講稿** | `goods/week/2026-11-29_celeb-slot-host-cb7de5/audio/narration_v2_hormone.txt` |
| **門牌** | `ops/template/WEEK/PROMPT.txt`｜`PROMPT_EXTERNAL_SAFE.md`｜`BANNED_WORDS.md` §E｜`shorts-cover.mdc` |
| **備份** | `backup/product/week/`（⑦′去留言區CTA） |

**下一動：** **快訊文稿過**（奧特曼 cb7de5）→ 快訊備公開／自製資源。

**口令：** 快訊文稿過｜產品ID `2026-11-29_celeb-slot-host-cb7de5`

## 本 chat｜收口（歌詞週期 UI｜2026-11-29 01:05）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_0105_歌詞週期UI.md` |
| **策略** | `thinkings/2026-11-29_0105_歌詞週期UI.md` |
| **歌詞** | `FLASH/keep_markup.py`｜`WEEK/keep_markup`+`week_lyric_display` |
| **O25** | kit 鎖題②｜日曆 chip｜slug-day｜allRows｜字級 14px |
| **報表** | `reports/FLASH_LIFECYCLE.html` |

**下一動：** 快訊寫文稿｜奧特曼 cb7de5；Mini 馬斯克 google-spacex-lease（若仍在隊）。

**口令：** 快訊寫作｜產品ID `2026-11-29_celeb-slot-host-cb7de5`

## 本 chat｜收口（O25投機禁｜2026-11-29）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-29_0025_O25投機禁.md` |
| **策略** | `thinkings/2026-11-29_0025_O25投機禁.md` |
| **門牌** | 文稿寫完≠過；弱題⑤吸血鬼禁；K03 內建 emit |
| **工人** | `topic_auto_gate`｜`flash_lifecycle_print.py`（刀稿近線回看） |
| **報表** | `reports/FLASH_LIFECYCLE.html` |

**下一動：** O25 驗收；孫候選廢止；Mini 產片馬斯克。

**口令：** `快訊生命週期報`｜`flash_lifecycle_print.py --open`

## 本 chat｜收口（無頭 K01｜2026-11-29）

| 項 | 內容 |
|---|---|
| **鎖題** | 奧特曼 Altman｜訴訟與書庫門｜`goods/week/2026-11-29_celeb-slot-host-cb7de5` |
| **刀** | Hollywood Reporter 2025-11-28：OpenAI discovery 失利，須交出刪除盜版書訓練庫相關內部通訊 |
| **vs public** | 近作「廠商與外洩」11-28｜新刀（訴訟discovery）｜可過 |

**下一動：** **快訊寫文稿**（W01｜本 slug）

**口令：** 快訊寫作｜產品ID `2026-11-29_celeb-slot-host-cb7de5`

## 本 chat｜收口（無頭 K01｜2026-11-28）

| 項 | 內容 |
|---|---|
| **鎖題** | 孫正義 Son｜股價與拋售門｜`goods/week/2026-11-28_celeb-slot-host-0443b6` |
| **刀** | 日經 2026-11-28：SBG 株一月跌約39%，拋清 Nvidia 籌 OpenAI 後市場疑慮 |
| **vs public** | 近作「散戶債與算力帳」11-27 trash｜新刀｜可過 |
| **狀態** | **blocked**（投機主鉤禁） |

## 本 chat｜收口（無頭 auto FULL｜2026-11-28）

| 項 | 內容 |
|---|---|
| **鎖題** | 馬斯克 Musk｜谷歌與算力租約｜`goods/week/2026-11-28_celeb-musk-google-spacex-lease` |
| **刀** | CNBC 2026-11-28：Google 有意再加租 SpaceX 算力（Musk X） |
| **vs public** | 近作「歐洲門與晶片節拍」11-28｜可過 |
| **日 2 槽** | 馬斯克當日 public 1＋本題＝2 |
| **入隊** | `intake_enqueue` OK｜禁本機上載／`run_episode` |

**下一動：** Mini 產片（已入隊）

**口令：** 快訊製片 M00｜`runs/.auto_full_last_run.txt`

## 本 chat｜收口（無頭 auto 選題｜2026-11-28）

| 項 | 內容 |
|---|---|
| **鎖題** | 馬斯克 Musk｜谷歌與算力租約｜`goods/week/2026-11-28_celeb-musk-google-spacex-lease` |
| **刀** | CNBC 2026-11-28：Google 有意再加租 SpaceX 算力（Musk X） |
| **vs public** | 近作「歐洲門與晶片節拍」11-28｜可過 |
| **日 2 槽** | 馬斯克當日 public 1＋本題 K01＝2 |

**下一動：** **快訊寫文稿**（W01｜本 slug）

**口令：** 快訊寫作｜O25

## 下一 chat｜複製開場

```
讀 runs/HANDOFF.md 本收口（O25選題過鍵）＋「## 產線現況」。
快訊 O25：①在製＝刀／過／廢｜候選廢軌⑪○+廢前工序｜時間＝published 優先｜表頭可排序。
庫：5 題 K01 已入；部分 skipped（戴蒙／科里森等廢）—鎖題前確認 slug 仍在 draft。
下一動：快訊選題過（鎖剩餘候選）或重開廢掉之題；刷 O25 --open。
改門牌 O21a｜菜單 O00 --html --open｜並行待辦見「## 待辦｜新 chat 兩題」。
```

## 本 chat｜收口（O25選題過鍵｜2026-11-28）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-28_2202_選題過鍵.md` |
| **策略** | `thinkings/2026-11-28_2202_選題過鍵.md` |
| **修正** | O25 ① 中鍵 **過**（快訊選題過）；承接 `2026-11-28_2200_O25選題廢` |
| **報表** | `reports/FLASH_LIFECYCLE.html` |

**下一動：** **快訊選題過** 鎖在製候選。

**口令：** 快訊選題過｜O25 `--open`

## 本 chat｜收口（O25選題廢｜2026-11-28）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-28_2200_O25選題廢.md` |
| **策略** | `thinkings/2026-11-28_2200_O25選題廢.md` |
| **工人** | `flash_lifecycle_print.py`｜`flash_topic_discard.py`｜`flash_manifest.apply_wip_discard` |
| **報表** | `reports/FLASH_LIFECYCLE.html`（O25 `--open`） |
| **K01** | 5 slug + `knife_summary`；① 三鍵；★1 建議 |
| **廢** | `stage=skipped` + `discarded_from_*`；列表 **候選廢** 軌 |

**下一動：** **快訊選題過** 鎖在製候選；廢掉之題若要重做須新 register 或還原 catalog。

**口令：** 快訊生命週期報 O25｜快訊選題過選題過｜廢棄候選 `<slug>`

## 本 chat｜收口（O25態機｜2026-11-28）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-28_2050_O25態機.md` |
| **策略** | `thinkings/2026-11-28_2050_O25態機.md` |
| **工人** | `ops/template/WEEK/flash_lifecycle_print.py` |
| **報表** | `reports/FLASH_LIFECYCLE.html`（口令 **O25** `--open`） |
| **態規則** | 成功＝下一列表頭；④`produce_queue[]`；⑦`publish_queue[]`；禁薄章閘門 |
| **修復** | public 誤②；下架無 run 誤①（例 `2026-11-28_celeb-collison-wsj-tender-200b`） |

**下一動：** 產品單 O25 與用戶對照欄文案；必要時擴匯報生命週期報。

**口令：** 快訊生命週期報 O25

## 待辦｜新 chat 兩題（2026-11-28 晚）

| # | 主題 | 記錄 | 目標 |
|---|------|------|------|
| 1 | **Edge TTS（曉伊）** | 聯網非正式 API；$0 但有政策／斷線風險；資源大臣退路「無雲端備援」 | 評估備援＋可選後端抽象（`tts_chunks`）；必要時 `rate_card` 增 Azure／離線 |
| 2 | **入隊時機** | 何時寫 `queue[]`／`intake_enqueue`（相對文稿過、備公開／自製、錄音前） | 口令鏈與 `WEEK_CATALOG` stage 一致；禁幽靈 queue／過早入隊 |

**脈絡：** 資源大臣 dashboard 顯示 edge_tts 滲透高、火警低，但与 **入隊／製片順序** 不同軸。詳見本 chat 討論 Edge 聯網；入隊未在本 chat 改碼。

## 本 chat｜收口（資源大臣｜2026-11-28）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-28_1813_資源大臣.md` |
| **策略** | `thinkings/2026-11-28_1813_資源大臣.md` |
| **匯報** | 三階寫作／製片／發佈｜廢 D01 匯報出版 |
| **快訊備資源** | K05 公開 + K06 自製｜廢「快訊備資源」 |
| **資源大臣** | `resource_register`→event_log/CHANGES｜O22｜無獨立 DB |
| **菜單** | admin 納入 HTML｜K06→製片區｜O22→管理區 |

**下一動：** 可擴 mirror 至 M04–M09；產線 **快訊選題**／C01 見產線現況；改 PROMPT→**O21a**。

**口令：** 讀資源帳 O22｜菜單 O00｜快訊備公開 K05｜快訊備自製 K06

## 本 chat｜收口（備份還原｜2026-11-28）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-28_1641_備份還原.md` |
| **策略** | `thinkings/2026-11-28_1641_備份還原.md` |
| **batch** | `entity_backup_batch`｜例 `2026-11-28_163006`（16 物） |
| **一鍵還原** | `restore --scope 全部 --batch <id>`｜`--confirm-secrets`｜`batch list` |
| **口令表** | O21～O21c 本機 CLI｜`command_local_cli.py` |
| **未做** | 快訊取消製片／上封面；無 batch 的舊輪不可一鍵還原 |

**下一動：** 改 PROMPT 前先 **O21a**；要回朔 **O21c dry-run**；快訊流程變更另開 chat。

**口令：** 備份物正本｜還原全系統｜菜單 O00

## 本 chat｜收口（清庫删片｜2026-11-28）

| 項 | 內容 |
|---|---|
| **問答** | `chatlogs/2026-11-28_1618_清庫删片.md` |
| **策略** | `thinkings/2026-11-28_1618_清庫删片.md` |
| **文案** | `CHANNEL_COPY.md`｜`BANNED_WORDS` §I｜廢對外「大亨快訊」｜禁產線語外洩 |
| **Studio** | 目標名國際視野｜`@國際視野` 不可用｜簡介見正本｜線上 API 曾仍大亨快訊→須發布 |
| **同步** | steward `2026-11-28T08:17:36Z`｜public **100**｜views **6310**｜10 人 |
| **删片** | 28 支（12+11+5）`youtube_delete`｜`product_run_migrate`→`trash/week/` |
| **C01** | 仍 **write.off**｜節奏 conf 已 cap1 |

**下一動：** Studio 發布國際視野名／簡介｜冷卻後 handle｜可再列清單刪或 **快訊選題**｜gate OK 後 **A02**。

**口令：** 同步線上數據｜產品管理｜A02｜handoff

## 本 chat｜收口（節奏落地｜2026-11-28）

| 項 | 內容 |
|---|---|
| **為何** | 高頻 auto + 門檻自檢落空 → 燒 **tokens／quota／credits**，線上批發快播、低 views（**付費產量≠訂閱**）；正本 `GROWTH_STRATEGY.md` §踩坑 |
| **節奏** | 三份 `HOST_JOBS.conf`：`slots=10:00`｜`daily_cap=1`｜`same_person_daily_cap=1`（原 2h×多槽／cap 20–24 已廢） |
| **策略** | `GROWTH_STRATEGY.md` §節奏已對齊｜頻道 1–2 public/日｜禁快播 |
| **排名** | `catalog_steward` 收尾呼叫 `public_views_by_person_print.py` |
| **C01** | **仍停**（`write.off`／B01）｜conf 就緒後 **A02** 才裝 1 槽 crontab |
| **未做** | 未替你開 cron；未改 Mini 遠端 crontab（開 A02 時一併套用） |

**下一動：** 滿意 gate → **A02** 開寫作｜或人工 **快訊選題** 補第二支。

**口令：** A02｜B01｜同步線上數據

## 本 chat｜收口（原子備份｜2026-11-28）

| 項 | 內容 |
|---|---|
| **備份** | `backup/`｜`entity_backup.py`｜product+工人｜db/cursor/secrets |
| **廢庫** | `runs/product_prompt_backups/` 已刪 |
| **事件** | `entity_backup`／restore／diff → `event_log` |
| **views** | `PUBLIC_VIEWS_BY_PERSON.md`｜刪尾名人待 Studio |
| **頻率** | 見 §1316｜未決降頻 |
| **問答** | `chatlogs/2026-11-28_1406_原子備份.md` |
| **策略** | `thinkings/2026-11-28_1406_原子備份.md` |

**未做：** 刪片第二輪同步；PROMPT 改動；選題。

**下一動：** Studio 刪片 → **同步線上數據** → **快訊選題**（改門牌前先 **備份物正本**）。

**口令：** 備份物正本｜同步線上數據｜handoff

## 本 chat｜收口（發佈頻率｜2026-11-28）

| 項 | 內容 |
|---|---|
| **同步** | steward `2026-11-28T04:58:39Z`｜182 uploaded｜線上 183 片／6848 views／8 訂 |
| **頻率** | 11-13～28：16 日｜日均 ~11.4｜峰 25（11-23）｜`daily_cap=24`、同人 **≤2** |
| **釐清** | 「日更 1 條」＝策略復盤 **頻道**建議；產線≠頻道日產 1 |
| **路徑** | chatlogs／thinkings 在 OUT 根；非 `accessible/` |
| **問答** | `chatlogs/2026-11-28_1316_發佈頻率.md` |
| **策略** | `thinkings/2026-11-28_1316_發佈頻率.md` |

**未做：** 降頻決策／產線管理出貨圖；刪片第二輪同步。

**下一動：** PM 定頻道 cap vs 續實驗窗 → **快訊選題**（queue 空）。

**口令：** 同步線上數據｜產線管理｜handoff

## 本 chat｜收口（handoff規則｜2026-11-28）

| 項 | 內容 |
|---|---|
| **同步** | steward `2026-11-28T04:24:13Z`｜public 182／25 人／6880 views |
| **選題** | PROMPT ①–④ + ⑥創辦人狠；`PUBLIC_VIEWS_BY_PERSON.md` |
| **handoff** | 規則加 **timestamp 檔名**｜`.cursor/rules/handoff-chatlog.mdc` |
| **問答** | `chatlogs/2026-11-28_1255_handoff規則.md` |
| **策略** | `thinkings/2026-11-28_1255_策略行動與結果.md` |

**未做：** 刪片後第二輪同步；auto 驗證 ⑥。

**下一動：** 刪片 → **同步線上數據**｜**快訊選題** 試 ⑥。

**口令：** 菜單｜同步線上數據｜handoff

## 本 chat｜無頭 auto FULL（2026-11-28｜#8）

| 項 | 內容 |
|---|---|
| **鎖題** | 科里森 Collison｜身價與回購席｜`goods/week/2026-11-28_celeb-collison-wsj-tender-200b` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-28｜#7）

| 項 | 內容 |
|---|---|
| **鎖題** | 奧特曼 Altman｜廠商與外洩｜`goods/week/2026-11-28_celeb-altman-mixpanel-api-breach` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-28｜#6）

| 項 | 內容 |
|---|---|
| **鎖題** | 黃仁勳 Huang｜調查與聽證｜`goods/week/2026-11-28_celeb-huang-probe-congress-dec` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-28｜#5）

| 項 | 內容 |
|---|---|
| **鎖題** | 庫克 Cook｜交棒與否認｜`goods/week/2026-11-28_celeb-cook-ft-succession-gurman-deny` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-28｜#4）

| 項 | 內容 |
|---|---|
| **鎖題** | 貝佐斯 Bezos｜否決與稅補｜`goods/week/2026-11-28_celeb-bezos-wawayanda-pilot-veto-taxbreak` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-28｜#3）

| 項 | 內容 |
|---|---|
| **鎖題** | 納德拉 Nadella｜泡沫與現金流｜`goods/week/2026-11-28_celeb-nadella-handelsblatt-cashflow-ai-bubble` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-28｜#2）

| 項 | 內容 |
|---|---|
| **鎖題** | 馬斯克 Musk｜歐洲門與晶片節拍｜`goods/week/2026-11-28_celeb-musk-europe-plunge-ai5-cadence` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-28｜#1）

| 項 | 內容 |
|---|---|
| **鎖題** | 祖克柏 Zuckerberg｜訴狀與媒體門｜`goods/week/2026-11-28_celeb-zuckerberg-sweden-scam-ads-police` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-27｜#15）

| 項 | 內容 |
|---|---|
| **鎖題** | 馬斯克 Musk｜副評與董事長｜`goods/week/2026-11-27_celeb-musk-proxy-denholm-chair-vote` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-27｜#14）

| 項 | 內容 |
|---|---|
| **鎖題** | 克萊克 Clerc｜否聲與運河門｜`goods/week/2026-11-27_celeb-clerc-suez-sca-denial` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-27｜#13）

| 項 | 內容 |
|---|---|
| **鎖題** | 博廷 Botín｜核准與英倉席｜`goods/week/2026-11-27_celeb-botin-tsb-cma-uk-gate` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-27｜#12）

| 項 | 內容 |
|---|---|
| **鎖題** | 庫克 Cook｜追蹤與波蘭門｜`goods/week/2026-11-27_celeb-cook-poland-att-ad-probe` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-27｜#11）

| 項 | 內容 |
|---|---|
| **鎖題** | 肖特威爾 Shotwell｜贈股與幼童席｜`goods/week/2026-11-27_celeb-shotwell-youth-savings-spacex-gift` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 下一 chat｜複製開場

```
讀 runs/HANDOFF.md「## 本 chat｜收口（日清Podcast封面｜2026-11-27）」。
問答：chatlogs/2026-11-27_2224_日清封面.md
策略：thinkings/2026-11-27_策略行動與結果總表.md
日清方封：ops/template/WEEK/assets/day_playlist_covers/2026-11-27_playlist_cover.jpg（1280）
PLJ7LJBQLBkIs｜Studio 今日「自訂縮圖日上限」→約 24h 後再傳；勿狂試。
併行：Clerc/Cook 單筆 --thumb-only（隔日、錯開上傳）。
```

## 本 chat｜收口（日清Podcast封面｜2026-11-27）

| 項 | 內容 |
|---|---|
| **清單** | `今日快訊｜2026年11月27日`｜`PLJ7LJBQLBkIs` |
| **方封** | `make_day_playlist_cover.py`｜1280 jpg 已產 |
| **上傳** | Studio 手動失敗＝**每日自訂縮圖上限**（非圖壞） |
| **問答** | `chatlogs/2026-11-27_2224_日清封面.md` |
| **策略** | `thinkings/2026-11-27_策略行動與結果總表.md` |

**未做：** 日清 podcast 封面上線；`--upload` API（配額／限流）

**下一動：** 隔日 Studio 播清單→新增 Podcast 功能→上 jpg；若仍拒→查 Shorts 資格或人名 M6c

**口令：** 菜單 O00

---

## 本 chat｜收口（handoff三件套｜2026-11-27）

| 項 | 內容 |
|---|---|
| **規則** | handoff 三件套已寫入 `.cursor/rules/handoff-chatlog.mdc` |
| **11-13** | 兩集本機正本＝YT |
| **封面** | Clerc／Cook 429；pending_cover |
| **問答** | `chatlogs/2026-11-27_2141_handoff三件套.md` |
| **策略** | `thinkings/2026-11-27_策略行動與結果總表.md` |

**未做：** API 補兩支封面；11-23 歷史 thumb batch

**下一動：** 隔日單筆 `--thumb-only`（Clerc → Cook）

---

## 本 chat｜收口（11-13正本・429封面｜2026-11-27）

| 項 | 內容 |
|---|---|
| **11-13 正本** | Zuck `q3EMAPDvCyk`／Huang `Ug4iQwP0s1Y` 標題＋catalog 已齊 |
| **429 封面** | Clerc `yr-vAcCZAW4` thumb_failed 13:12；**停 batch** |
| **Cook 追蹤** | `NJ4MboD7s6Q` 本機 **pending_cover**（Studio 仍自動幀） |
| **問答** | `chatlogs/2026-11-27_2140_11-13與封面.md` |
| **策略** | `thinkings/2026-11-27_策略行動與結果總表.md` |

**未做：** 兩支 11-27 API 補封；11-23 歷史 thumb 批次。

**下一動：** 6～12h 後各跑一筆 `flash_youtube_upload.py --thumb-only`（Clerc → Cook）。

---

## 本 chat｜收口（產線・封面｜2026-11-27）

| 項 | 內容 |
|---|---|
| **肖特威爾** | `ijsOWkDxlVM`｜human_pass｜今日快訊清單已掛 |
| **封面待** | Altman／Bezos 人眼 pass｜產線表紅字已清（其餘真 pending＝收據） |
| **產線 UI** | KPI／日分頁／半小時格縮窄｜`api_set_*` 不出貨表 |
| **工人** | `reconcile_thumb_ship_labels`｜刷新前對齊收據 |
| **問答** | `chatlogs/2026-11-27_1656_產線封面.md` |

**未做：** quota 後 M08／全庫 M6b 歷史補掛

**下一動（可選）：** **快訊上封面**（要 API 收據）｜**產線管理** O11｜Mini 確認 Dropbox 含 attach 先於封面

**口令：** M08｜M6b｜O11｜菜單 O00

## 本 chat｜收口（日清單・報告｜2026-11-27）

| 項 | 內容 |
|---|---|
| **日清單** | `flash_day_playlist_sync.py`｜`今日快訊｜…`｜M6b｜上載自動掛 |
| **產線 UI** | 總標產線管理｜工廠健康度＝區塊｜Opera 末尾開（O11／O06） |
| **庫** | Barra 測試題 `skipped`｜非終態 0 |
| **問答** | `chatlogs/2026-11-27_1632_日清單報告.md` |

**未做：** 11/27 全集 M08 封面｜M6b 歷史全庫（quota）｜日清單 Podcast

**下一動（可選）：** **M08** 批量｜**M6b --day 2026-11-27**｜**產線管理** O11

**口令：** M6b｜M08｜O11｜O06｜菜單 O00

## 本 chat｜收口（火警三封・去重｜2026-11-27）

| 項 | 內容 |
|---|---|
| **問題** | 一次 C01 收到 3 封火警（皮查 `V4dBHg2ZTNI`） |
| **根因** | 三事件各響：`upload_failed`→`thumb_failed`→`queue_failed`；信面因 public 統一文案 |
| **修** | `ops_fire_alert` **slug 去重**｜`FIRE_SLUG_DEDUP_MIN=15`｜`fire_alert_edge.state.json` |
| **片** | 皮查 public｜`pending_cover`｜Altman／Bezos 同態 |
| **問答** | `chatlogs/2026-11-27_1548_火警去重.md` |

**未做：** 產線段重刷（O11）；三集 Studio 封面＋M08

**下一動（可選）：** 手動 thumb→**M08**｜quota 後 **M03**／**M09**｜**產線管理** O11

**口令：** M08｜M03｜產線管理｜快訊全自動一次 C01｜菜單 O00

## 本 chat｜無頭 auto FULL（2026-11-27｜#10）

| 項 | 內容 |
|---|---|
| **鎖題** | 皮查 Pichai｜休眠與軌道席｜`goods/week/2026-11-27_celeb-pichai-rest-orbit-tpu` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜收口（M09・掛片順序｜2026-11-27）

| 項 | 內容 |
|---|---|
| **口令 M09** | 快訊標題和封面-批量對齊｜`studio_refresh_day.sh`｜菜單出版欄 M09 |
| **事故** | C01 quota 滿→封面失敗；片已 public 但未進同名主角快訊清單 |
| **根因** | 原鏈：insert→**封面 raise**→掛清單在後＝**從未執行 attach** |
| **修** | `flash_youtube_upload.py`：**先 attach 再 apply_cover**；`queue_worker`：`thumb=pending` 時 `try_playlist_attach_partial` |
| **批量標題** | `studio_refresh_day` 20–23 約 25/79 起 quota 停｜23 日逐日補 |
| **問答** | `chatlogs/2026-11-27_1510_M09與掛片.md` |

**未做：** Mini 驗新 C01；20–23 M09 尾段；Bezos **M08**；全庫補 attach（quota）

**下一動（可選）：** quota 重置→`studio_refresh_day.sh 2026-11-23`｜漏清單 `flash_playlist_sync.py --attach-run`｜**產線管理** O11

**口令：** M09｜M06｜快訊全自動一次 C01｜快訊上封面 M03｜M08｜菜單 O00

## 本 chat｜收口（handoff 分工｜2026-11-27）

| 項 | 內容 |
|---|---|
| **問題** | 口令 handoff 只寫 `chatlogs/`、未更新 `runs/HANDOFF.md`（11/27 規則缺口） |
| **分工** | `chatlogs/`＝對話要點｜`runs/HANDOFF.md`＝新 chat 接尾巴＋產線現況 |
| **修規** | `handoff-chatlog.mdc` 分工表＋兩邊必做；`RULES_CANON.md` §B 補 chatlogs |
| **補檔** | 前輪補「封面／火警／M08」HANDOFF 收口（見下節） |
| **問答** | `chatlogs/2026-11-27_1416_handoff分工.md` |

**未做：** Bezos M08；Mini 驗新版 C01；**產線管理** 重刷現況段

**下一動（可選）：** 複製上欄開場開新 chat｜Bezos **M08**｜**產線管理** O11

**口令：** handoff｜M08｜產線管理｜菜單 O00

## 本 chat｜收口（封面／火警／M08｜2026-11-27）

| 項 | 內容 |
|---|---|
| **根因** | 片 public 後 `thumbnails.set` 403 `quotaExceeded`；HEAL 有 `video_id` 吞 rc→`queue_done`；catalog 缺頂層 `youtube`→產線漏列 |
| **事件** | `uploaded` insert 後 emit｜`thumb_uploaded`／`thumb_failed` 分開｜`run_episode` 禁重複 uploaded |
| **工人** | `flash_youtube_upload.py`｜`queue_worker` + `receipt_thumb_pending`｜`flash_manifest`（`effective_youtube`、reconcile）｜`pipeline_status_print` **封面待** |
| **火警** | `thumb_failed`→`ops_fire_alert`；`mail_report_pack` 紅卡 |
| **M08** | `flash_thumb_human_pass.py`｜菜單 M08｜`thumb_uploaded` note=`human_pass`（免 YT API／Cursor） |
| **片** | Nadella `2026-11-27_celeb-nadella-power-warm-shells` `dOshjrvgXnU`｜Bezos `2026-11-27_celeb-bezos-prometheus-coceo-manufacturing` `zmu2dNaVRSk` thumb pending |
| **問答** | `chatlogs/2026-11-27_1405_封面事件與火警.md` |

**未做：** Mini 未驗新版 C01；Bezos Studio 封面＋M08 登記；歷史集若僅 queue_done 可補 M08

**下一動（可選）：** Bezos 封面→**M08**｜口令 **產線管理** O11 看「封面待」｜quota 恢復後 M03／C01｜`pipeline_status_print.py` 刷新產線段

**口令：** M08 快訊封面人工過｜M03 快訊上封面｜產線管理｜handoff｜菜單 O00

## 本 chat｜收口（事件 DB・火警｜2026-11-27）

| 項 | 內容 |
|---|---|
| **紀錄工人** | `ops/system/catalog_report_emit.py`（`emit`／`record_event`）＝唯一對外寫 `runs/event_log/events.jsonl` |
| **火警工人** | `ops/system/ops_fire_alert.py`｜只掛 `append_event` 尾｜`classify_event`→衍生 `fire_alarm`+steward 寄 PjM｜**不重入** |
| **工人禁令** | 產線禁散落火警；成败皆 `catalog_report_emit --action … --note …` |
| **preflight** | 標題含發布日→略 API 全掃；quota 軟略過仍登 `preflight_online_gate` |
| **上載** | 直 `thumbnails.set`；失敗 `upload_failed` emit |
| **C01 本機** | `2026-11-27_celeb-huang-offshore-china-nvidia-training`｜`VK_PXAH-oXg` public |
| **口令** | **handoff** → `chatlogs/` + `runs/HANDOFF.md`（`handoff-chatlog.mdc`） |
| **文檔** | `ops/system/docs/EVENT_LOG_FIRE_ALERT.md`｜`chatlogs/2026-11-27_1316_event-log-fire-alert.md` |

**未做：** 全庫掃仍有否漏 `report_emit` 的工人；播放清單 attach quota 後日補掛；Mini cron C01 重開（等人／quota）

**下一動（可選）：** 口令 **產線管理** O11 看重點是否響火警｜quota 恢復後 **快訊出版**／開 cron｜**同步線上數據**

**口令：** 快訊全自動一次 C01｜產線管理01｜產線管理｜handoff｜菜單 O00

## 本 chat｜收口（標題日期＋Studio 覆蓋｜2026-11-27）

| 項 | 內容 |
|---|---|
| **標題／封面** | Studio 一行三段＋封面第三行小字日期｜`title_layout.py`／`PROMPT.txt`／`shorts-cover.mdc` |
| **路徑** | 無頭 scaffold 改 `goods/week/`；`product_run_migrate --apply` 搬 28 集；庫克 `BJJDTFjKjgY` |
| **上載** | 27 日 queue 兩支已製片上載（Zuck `3FFCAmjbqEk`、Son `Hl0V8Oi2iTU`）；3 支舊標題 `--studio-refresh` |
| **26 日** | public **18** 支全覆蓋（標題＋thumb）ok=18 |
| **工人** | `flash_youtube_upload.py`：`--studio-refresh`／`--meta-only`；B 槽 token 已擴 youtube 權限 |
| **批量腳本** | `studio_refresh_day.sh` 單日或區間｜13–23 dry-run ≈125 支｜20–23 區間已部分實跑（見下段 quota） |
| **C01** | 兩台同時 C01 會撞共用 OUT；設計＝單寫入庫機 |

**未做：** 11-13…11-23 區間實跑；`WEEK_UPLOAD_ID_INDEX` 標題字串手刷；**產線管理** 本 chat 未重跑

**下一動（可選）：** `studio_refresh_day.sh 2026-11-13 2026-11-23`（建議 `nohup`）｜口令 **同步線上數據**｜**產線管理** O11

**口令：** 快訊上封面（單集）｜菜單 O00｜讀本地報表 O01

## 本 chat｜收口（YT quota＋studio 批量｜2026-11-27）

| 項 | 內容 |
|---|---|
| **事故** | MBP `studio_refresh_day.sh 2026-11-20..2026-11-23`｜count≈79｜約 **[25/79]** 起 `HttpError 403` `quotaExceeded`（`videos().update`） |
| **原因** | 同日已耗：26 日 18 支 refresh、27 上載／refresh 等＋批量；**非 OAuth 壞**（前 ~24 支 OK） |
| **每支成本** | `--studio-refresh`≈list+update(50)+thumb(50)；**上載 insert≈1600**｜全頻道共用 **日桶 10k** |
| **快訊出版** | **製片本機仍可做**；**上載／上封面／Studio 改 meta** 當日桶空＝全掛，與 batch 同一原因 |
| **續做** | 等 **太平洋 0 點** 重設（台灣約 15–16 點）｜**按日**補跑（先 11-21 起）｜禁 79 支整段重跑 |
| **驗** | 終端 `DONE ok=… fail=…`；Studio 抽樣 11-21 slug（chesky／collison／dimon）比【標題】三行 |

**未做：** 20–23 批量尾段；13–19 日 batch；腳本 **quota 偵測停跑＋輸出剩餘 slug**（可選增強）

**下一動（可選）：** 配额重置後 `studio_refresh_day.sh 2026-11-21`（逐日）｜**快訊出版** 上载段再開｜口令 **產線管理** O11

**口令：** 快訊製片（不上載）｜快訊出版（要 quota）｜快訊上封面｜菜單 O00

## 本 chat｜收口（快訊寫稿 PROMPT｜2026-11-27）

| 項 | 內容 |
|---|---|
| **用戶稿** | Studio 尖峰四步（黃復出／忠誠身價）敘事公式 → 併入 `PROMPT.txt`【Studio 尖峰對照】 |
| **72h 診斷** | 庫內 48 public｜views≤6 vs ≥28 講稿對照｜主因：①通稿開場、③單段 IR 過長、開場雙線、臉熟刀口層級｜**未改單集講稿** |
| **最小修 prompt** | 【寫稿三閘】｜①劣開場禁例｜③≤200 字／機構≤2｜首行≤55 字｜脸熟重發刀口｜⑦′可省略 |
| **cheat** | 5 行濃縮只在 **PROMPT 內**｜**取消**「複製貼進每篇 narration」｜稿首可選一行 `# 結構：基本公式` |
| **產線** | `#` 行：`tts_chunks`／`make_yt_video`／`package_episode` 皆略過 → 不進 TTS／歌詞／【說明】 |
| **同步** | `GROWTH_STRATEGY.md` §1 一句｜HANDOFF 寫稿正本列（前段） |
| **未做** | `ai_stage_emit` 登記正本｜**同步線上數據** 重刷 views｜**產線管理** 重刷現況段｜低 views 單集重寫 |

**下一動（可選）：** 口令「快訊寫文稿」用新 PROMPT 出新稿｜或 **同步線上數據** 後再比 72h views｜Mini 待裝 crontab 見上段「半小時格」（若仍未跑 A02）

**口令：** 快訊寫文稿／快訊寫作｜產線管理 O11｜同步線上數據｜菜單 O00

---

## 本 chat｜收口（死連結＋路徑正本｜2026-11-26 午後）

| 項 | 內容 |
|---|---|
| **工人** | `ops/system/path_link_audit.py`｜口令 **O23 掃死連結**｜預設掃 docs／規則／OPS tools → **exit 0** |
| **Dropbox 垃圾** | 13 衝突副本＋`WEEK_CATALOG.bak` → `exports/archive_dropbox_conflicts_20261126/` |
| **OPS_CATALOG** | `tools`／`docs.product_catalog` 對齊 template；O23 入庫；O07–O08 指 `OPS_CATALOG` |
| **程式** | `pipeline_status_print`：`WEEK_CATALOG` 路徑｜`INVESTOR.html` → `PRODUCT_STATUS.html` |
| **文檔** | `PRODUCT_SHEET` 一輪清（工人表／庫正本）｜RULES／DATA_LAYOUT／HOST／規則三檔 |
| **占位** | `CURSOR_WEEKLY.*.off`、`MINI_AUTO_TOPIC.off`（legacy 對帳；寫作旗正本＝`host/*/write.on`） |
| **菜單** | `command_menu_print.py --write-md` 已刷 |

**未做：** 根目錄 `00_START_HERE.md`／`IMPORT.md` 等仍可能含舊 `PROMPT_PORTABLE` 字樣（未納 audit 預設掃描）｜全庫 YT＝**同步線上數據**｜產線現況段未本 chat 重刷

**口令：** 掃死連結 O23｜系統拓撲 O14｜產線管理 O11｜菜單 O00

---

## 本 chat｜收口（報表精簡＋產線 cron｜2026-11-26 晚）

| 項 | 內容 |
|---|---|
| **報表清單** | 正本三檔＋`CHANGES.jsonl`；工人 `reports_layout.py` |
| **磁碟清檔** | 刪 CEO／CFO／CLIENT／INVESTOR／ADMIN*／INDEX／PROJECT_RESOURCES.html 等 |
| **steward** | ~2764→~804 行；砍 `write_human_html` 鏈；`catalog_steward --summary`／`--offline` 驗通 |
| **庫 reports** | `WEEK_CATALOG.reports`＝panorama_md／pipeline／product（`catalog_steward --offline` 已寫） |
| **工人瘦** | `pipeline_status_publish` stub｜`mail_report_pack` 去 refresh／also-tg｜`notify_dispatch` 統一 `_RETIRED_NOTIFY_KINDS`＋去 IT 信 |
| **文檔** | `docs/PRODUCT_SHEET.md` 對齊 pm+pjm／三報表 |
| **產線口令** | O11／O16／O17 取消「MINI 外機」；`PIPELINE_STATUS_CRON.host`＝當前 OUT；cron 腳本本機裝 |
| **列表** | O07 角色｜O08 通知一覽 |

**未做：** 快訊寫作／出版 OPS_CATALOG 仍可能有「本機／MINI」舊敘述｜若要全庫 YT stats＝跑口令 **同步線上數據**（非 offline）

**口令：** 讀本地報表 O01｜產品 O06｜產線 O11｜開 cron 產線管理 O16

---

## 本 chat｜收口（精簡角色報表口令｜2026-11-26）

| 項 | 內容 |
|---|---|
| **角色** | 僅 **pm、pjm**；刪 admin/cto/cio/client/uploader/producer 等（不併入）｜`product_owners --sync` |
| **通知** | 刪 topic/narration/intake/scrap 信；現役 upload/product/ops｜`notify_list_print.py` |
| **報表刪** | `PIPELINE_STATUS.public`、`PRODUCT_STATUS_PM`、`CHANGES.html`；全景只 MD＋產線/產品 HTML |
| **口令廢** | O03–O05 客戶/投資人、O15 Cursor切帳；從 OPS_CATALOG+menu_layout 移除 |
| **外機** | 口令禁 `｜MINI` 後綴；chain 已改「當前 OUT」 |
| **C01 定義** | **快訊全自動一次＝快訊寫作（W01）+快訊出版（P01）**｜`ops/cron/flash_auto_full_once_publish.sh` |
| **W01** | 仍只寫作到入隊｜`flash_auto_full_once.sh` |
| **驗** | `json.load(OPS_CATALOG)`｜`command_menu_print.py --write-md` |

**狀態：** 產線 cron 對齊見上「報表精簡＋產線 cron」｜本段＝DB／口令預備

**口令：** 菜單｜通知一覽 O08｜產線 O11｜產品 O06

---

## 本 chat｜收口（產線管理｜2026-11-26 午）

| 項 | 內容 |
|---|---|
| **報表錯亂** | `pipeline_status_print.py`：開關正本＝各機 cron 表＋HTML 各機定時（`_merge_host_soft` 禁混全域 MBP/MINI 旗） |
| **KPI 誤讀** | 在製＝非終態；**產能上限**＝在庫+寫槽（非必出貨）；produced 積壓告警 |
| **對不上 YT** | 庫有 `video_id`+public 卻 **stage=produced** → 出貨清單只认 uploaded → 今日 0 |
| **根因** | `catalog_steward.register_episodes` 掃碟只用 `yt_upload_result.txt` 推 stage，覆寫庫內 uploaded |
| **修 steward** | 併用庫內 `video_id`；`build_item_once` 後禁降 uploaded |
| **修 manifest** | `reconcile_upload_stages()`｜本 chat 已修 **12** 筆 11-26 slug → `uploaded` |
| **修產線表** | `_item_counts_as_studio_ship`（stage 誤標仍計出貨日） |
| **驗** | 今日出貨 **12**｜`reports/PIPELINE_STATUS.html` 已刷 |

**未做：** Mini 出版心跳逾 30m（queue=1 時告警仍在）｜同步線上後 steward 是否再 drift（可再跑 reconcile）

**口令：** `產線管理`｜stage 修復：`python3 -c "… flash_manifest.reconcile_upload_stages() …"`（見 steward 落地）｜**O09 列通知**

---

# 交接｜2026-11-26｜產品管理報表｜7 日趨勢＋版面

## 本 chat｜收口（產品管理報表｜2026-11-26 午）

| 項 | 內容 |
|---|---|
| **7 日趨勢錯日** | 日窗誤用 `published_at`→44 集跑到錯日／窗外；**改** `_ship_at`（快訊）優先 `upload_history` 上載戳 |
| **數據時間** | `build_data_meta`＋頂欄 **data-banner**：報表產生｜FLASH 庫戳｜Views 最近同步｜受眾 Analytics｜未同步橘字提醒 |
| **受眾區** | 大 SVG 受眾圖→**雙欄橫條 %**（`aud-compact`），版面收窄 |
| **7 日圖數字** | Views／上架移出 SVG→**chart-foot** 七欄，防重疊 |
| **按人名** | 週卡切換→**單表四週同屏**（`name-matrix`） |
| **工人** | `ops/system/product_list_print.py`｜畫面 `reports/PRODUCT_STATUS.html`（已 `--no-steward-send` 刷過） |
| **成效** | 要線上 Views＝口令 **「同步線上數據」** 後再 **產品管理** |

**未做：** 目標畫像區塊仍兩欄長文（未要求縮）；PM 簡版仍無按人名表

---

# 交接｜2026-11-26｜MINI 18 槽＋說明去〔〕｜package 修（同日早段）

## 本 chat｜收口（A02／說明〔〕／產線槽｜早段）

| 項 | 內容 |
|---|---|
| **MINI A02** | `host_cron_store`＋schedule 吃 `--out-root`（pwd -L vs Dropbox `relative_to` 修） |
| **extra_slots** | `4d342972…/HOST_JOBS.conf` 含 `03:30`｜cron／`write.on` **18 槽**｜產線卡改讀各機 `write.on` |
| **定時** | 寫作＝A02｜出版＝另口令｜MBP `host_cron_remote`→172.16.0.2 常逾時→**Mini SSH 本機跑** |
| **說明〔〕** | `package_episode`＋`flash_youtube_upload` 用 `keep_markup.strip_keep_markup`｜有【標題】仍重產【說明】 |
| **庫克片** | `runs/2026-11-26_celeb-cook-india-global-penalty/deliver/yt_title_desc.txt` 已淨化｜**線上片**＝Studio 手貼【說明】首段 |
| **queue** | 馬斯克 depos 集曾入隊；產線刷新後以 `## 產線現況` 為準 |

**未做：** 已上線片批量改 Studio 說明｜廃全域 `MINI_AUTO_TOPIC.on`（各機 `write.on` 為準）

## 本 chat｜各機目錄＋HOST v3＋停出版修（2026-11-26 凌晨）

| 項 | 內容 |
|---|---|
| **HOST_CATALOG** | schema **v3.0**｜每機僅 `host_id`+`status`｜詳情 → `ops/host/<host_id>/host-detail.json` |
| **定時正本** | `ops/host/<host_id>/HOST_JOBS.conf`（`[job.flash_write]`／`[job.flash_publish]`／擴充例 `job.upload_p007`）｜範本 `ops/cron/HOST_JOBS.conf` |
| **產線卡** | 一機一卡｜hostname 標題｜`定時工作=` 單檔路徑 |
| **停出版事故** | Mini crontab 殘 `mbp_queue_once`；舊 off 只卸 `worldlens_queue_once` → UI 仍「出開」 |
| **修** | `cron_flash_publish_off.sh` 寫 `publish.off`＋卸兩 marker｜`host_registry`／產線讀軟停旗 |
| **ITRACE-MM 現況** | 出版 cron 已卸（`crontab` 無 queue）｜`flash_publish`=停｜寫作 **17 槽仍開** |
| **驗** | MBP：`產線管理` → ITRACE-MM **寫開｜出停**｜MBP2016 **出開**（本機寫作 off） |
| **未做** | `product_upload` worker（`HOST_JOBS` 僅範例區塊）｜Mini sync 後確認 `HOST_JOBS.conf` |

**下一 chat 可選：** 實作 `job.*` 的 `product_upload` worker；MBP 出版是否關（目前本機出開）。

## 下一 chat｜測試清單（優先）

| # | 測什麼 | 口令／命令 | 預期 |
|---|--------|------------|------|
| 1 | 頻道 UC＋標準 URL | `python3 ops/system/channel_registry.py --check` | A＝小秘書 `UCGWClg2WRO_UBmcy5D4fR3A`｜B＝大亨 `UCk5HsRpgBAfxgthEmhzJM3g`；各含 `youtube.com/channel/UC…` |
| 2 | meta  helper | `python3 -c "import sys;sys.path.insert(0,'ops/system');from channel_registry import channel_meta_for_key;print(channel_meta_for_key('xiaomishu'));print(channel_meta_for_key('dahang_kuaixun'))"` | 兩 dict 皆有 `channel_url`＋`channel_label` |
| 3 | 上載庫欄位 | `python3 ops/system/upload_record.py --get --product flash --slug 2026-11-25_celeb-musk-perrone-patent-suit`（或任一已上載 slug） | `by_channel.*` 含 `channel_id`｜`channel_url`｜`channel_label`｜`host_id`／`host_nickname` |
| 4 | schema | `rg '"schema"' runs/UPLOAD_CATALOG.json` | `worldlens.upload_catalog.v3.1` |
| 5 | 主機登錄 | `python3 ops/system/host_registry.py --list`／`--fleet` | `HOST_CATALOG` 僅 status｜詳情 `ops/host/*/host-detail.json` |
| 6 | 產線看板 | `python3 ops/system/pipeline_status_print.py --no-open` | 各機卡＋`publish.off`；不 SSH 掃 crontab |
| 7 | 菜單與口令 | `python3 ops/system/command_menu_print.py --html --open`＋對照 **O19–O20** | **頻道對帳**／**本機主機對帳**；O21–O22 併入 O20（別名仍可打舊名） |
| 8 | A 槽試上載（可選｜人放行） | 小秘書 OAuth 就緒後：`run_episode.sh goods/week/<slug> --upload-only`＋`upload_config` 指 `xiaomishu`｜**private** | `record_channel_upload` 新列 `channel_url`=小秘書標準網址 |

**本 chat 已落地（勿重複做）：**

- HOST **v3**＋`host-detail.json`＋`HOST_JOBS.conf`＋停出版腳本／產線讀旗（見上表）
- 頻道／上載 **v3.1**：`channel_meta_for_key`｜`CHANNEL_CATALOG` UC URL｜`upload_record` 補 `channel_url`

**下一 chat 可選開工（非測試必做）：**

- ~~`OPS_CATALOG` O21/O22~~（2026-11-26 已併入 **O20 本機主機對帳**）
- `week_youtube_upload` 對齊 `product_uid`＋`upload_record` 多 target
- `runs/HANDOFF.md` 以下舊段（`out_env`／O20 寫 A）＝歷史；以本段＋`docs/HOST_AND_GLOBAL.md` 為準

## 下一動（產品／營運）

1. 產線現況：ITRACE-MM 寫— 出停｜MBP2016 寫— 出停｜待出庫1｜首=`2026-11-28_celeb-musk-google-spacex-lease`｜在製1｜△燃料告警（正本＝`## 產線現況`）
2. **產品管理**：先 **同步線上數據** 再開報表（頂欄看 Views／受眾同步戳）
3. **跑完上表測試**（頻道 URL／上載 v3.1 仍有效）
4. **小秘書 A**：OAuth 就緒後試 **private** 上載
5. **匯報**：10 支 `publish_hold`
6. **戶外看板**：`ops/PIPELINE_STATUS.public.html`
7. **可選**：`HOST_JOBS` 擴充 worker｜MBP 是否停出版

## 本 chat｜頻道 URL＋上載紀錄 v3.1（2026-11-26）

| 項 | 內容 |
|---|---|
| **小秘書** | `UCGWClg2WRO_UBmcy5D4fR3A`｜`https://www.youtube.com/channel/UCGWClg2WRO_UBmcy5D4fR3A` |
| **國際視野**（B｜`dahang_kuaixun`｜廢名大亨快訊） | `UCk5HsRpgBAfxgthEmhzJM3g`｜`https://www.youtube.com/channel/UCk5HsRpgBAfxgthEmhzJM3g` |
| **上載庫** | `runs/UPLOAD_CATALOG.json` schema **v3.1**｜鍵 `product_uid/slug`｜每頻道 `channel_url` |
| **廢語意** | `~/.worldlens/out_env`／`DEP_ENV.json` slot 切換 → 改用 `CHANNEL_CATALOG`＋`upload_config.targets[]`＋`HOST_CATALOG` |

## 下一動（舊｜2026-11-25｜僅歷史參考）

<details>
<summary>展開舊「下一動」</summary>

1. 產線現況：寫作本機停／Mini停｜出版本機停／Mini停｜待出庫1｜首=`2026-11-25_celeb-shotwell-starship-booster-slip`｜在製1
2. ~~MBP O20 寫 out_env=A~~（已廢；見 HOST_AND_GLOBAL）
3. **A 槽 OAuth**｜**匯報**｜**戶外**｜**Android RD** — 同舊述

</details>

## 本 chat｜無頭 auto FULL（2026-11-26 晚｜#4）

| 項 | 內容 |
|---|---|
| **鎖題** | 皮查 Pichai｜令牌與計費席｜`2026-11-26_celeb-pichai-gemini-neon-api-record` |
| **入隊** | `intake_enqueue` OK｜queue 首＝上列 slug｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-26 晚｜#3）

| 項 | 內容 |
|---|---|
| **鎖題** | 納德拉 Nadella｜入股與雲約｜`2026-11-26_celeb-nadella-anthropic-azure-pact` |
| **入隊** | `intake_enqueue` OK｜queue 首＝上列 slug｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-26 晚｜#2）

| 項 | 內容 |
|---|---|
| **鎖題** | 祖克柏 Zuckerberg｜條款與對話席｜`2026-11-26_celeb-zuck-italy-whatsapp-ai-terms` |
| **入隊** | `intake_enqueue` OK｜queue 首＝上列 slug｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-26 晚｜#1）

| 項 | 內容 |
|---|---|
| **鎖題** | 貝佐斯 Bezos｜禁制與工會法｜`2026-11-26_celeb-bezos-perb-labor-injunction` |
| **入隊** | 已上載 public |

## 本 chat｜無頭 auto FULL（2026-11-27｜#8）

| 項 | 內容 |
|---|---|
| **鎖題** | 貝佐斯 Bezos｜復出與製造席｜`goods/week/2026-11-27_celeb-bezos-prometheus-coceo-manufacturing` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-27｜#7）

| 項 | 內容 |
|---|---|
| **鎖題** | 黃仁勳 Huang｜出境與訓練｜`goods/week/2026-11-27_celeb-huang-offshore-china-nvidia-training` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-27｜#6）

| 項 | 內容 |
|---|---|
| **鎖題** | 孫正義 Son｜散戶債與算力帳｜`runs/2026-11-27_celeb-son-retail-bond-ai-funding` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-27｜#5）

| 項 | 內容 |
|---|---|
| **鎖題** | 祖克柏 Zuckerberg｜租晶與換線｜`runs/2026-11-27_celeb-zuckerberg-meta-google-tpu-diversify` |
| **入隊** | `intake_enqueue` OK｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-27｜#4）

| 項 | 內容 |
|---|---|
| **鎖題** | 庫克 Cook｜地圖與廣告門｜`runs/2026-11-27_celeb-cook-dma-ads-maps-gatekeeper` |
| **入隊** | `intake_enqueue` OK｜queue 首＝上列 slug｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-27｜#3）

| 項 | 內容 |
|---|---|
| **鎖題** | 馬斯克 Musk｜承諾與車隊｜`runs/2026-11-27_celeb-musk-austin-robotaxi-pledge` |
| **入隊** | `intake_enqueue` OK｜queue 首＝上列 slug｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-27｜#2）

| 項 | 內容 |
|---|---|
| **鎖題** | 博廷 Botín｜放款與阿根廷｜`runs/2026-11-27_celeb-botin-argentina-credit-halt` |
| **入隊** | `intake_enqueue` OK｜queue 首＝上列 slug｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜無頭 auto FULL（2026-11-27｜#1）

| 項 | 內容 |
|---|---|
| **鎖題** | 貝佐斯 Bezos｜裁員與機械臂｜`runs/2026-11-27_celeb-bezos-layoff-vulcan-warehouse` |
| **入隊** | `intake_enqueue` OK｜queue 首＝上列 slug｜禁本機 `run_episode`／上載 |
| **marker** | `runs/.auto_full_last_run.txt` |

**下一動：** Mini 產片（已入隊）

## 本 chat｜收口（選題閘回滾＋4 行歌詞｜2026-11-27）

| 項 | 內容 |
|---|---|
| **試做** | `topic_knife_*`／兩段 FULL／`narration_knife_gate` → **已回滾**（對照 `~/playgroud/worldlens_copilot`） |
| **保留** | 豎片歌詞 **固定 4 行**：`make_yt_video.py`｜`PROMPT.txt` 歌詞條｜`shorts-cover.mdc` |
| **刪** | `TOPIC_NARRATION_MEMO.md`；選題工人 py／`TOPIC_PHASE_FLOW.md` |
| **對照** | 與 REF 僅差上述 3 檔歌詞；cron／`intake_enqueue`／`PRODUCT_SHEET` 已與 REF 齊 |

## 本 chat｜收口（產線對帳＋半小時格 slot｜2026-11-27）

| 項 | 內容 |
|---|---|
| **今日出貨** | 台北 11-27 **1** 筆｜貝佐斯｜裁員與機械臂｜00:03｜`kHo7DC5ORNU`（與 YT Studio 11-27 發布一致） |
| **報表誤讀** | `worldlens_copilot` 樹 `PIPELINE_STATUS.html`＝舊副本｜正本＝本 OUT `reports/PIPELINE_STATUS.html` |
| **庫克測試** | 已刪 `TOPIC_CANDIDATES`／HANDOFF 候選殘留（無 run） |
| **燃料誤報** | 占位 `CURSOR_WEEKLY.*.off` → 假停運｜event 曾 fuel OK｜waan；已刪旗＋`_weekly_pool_paused` |
| **C01 出停** | `publish.off`＝併入全自動對帳｜顯示 **出開** |
| **半小時格** | 同格列全 slot｜`HOST_JOBS` `extra_slots=01:30,01:40,01:50`｜schedule 15 槽 |
| **待裝 crontab** | 改 extra 後 Mini **開 cron 快訊全自動一次** |

**口令：** 產線管理 O11｜開 cron 快訊全自動 A02

## 產線現況

- 對帳：2026-11-29 19:56 UTC｜正本＝`ops/template/WEEK/WEEK_CATALOG.json`＋軟停檔｜口令「產線管理」
- 定時：ITRACE-MM 寫— 出停｜MBP2016 寫— 出停
- queue[]：2026-11-28_celeb-musk-google-spacex-lease
- 在製／非終態：queued:2026-11-28_celeb-musk-google-spacex-lease（共1）
- 最近上載：奧特曼 Altman｜訴訟與書庫門｜2026年11月29日｜`2026-11-29_celeb-slot-host-f44141`

（改這段＝再跑口令「產線管理」；勿手寫 queue／產片狀態）

## 本 chat｜本機 A/B＋Mini cron＋口令 O22（2026-11-25 晚）

| 項 | 內容 |
|---|---|
| **兩機分槽** | **`~/.worldlens/out_env`**（$HOME、**不經 Dropbox**）｜MBP＝`A`｜Mini＝`B`｜工人讀序：`OUT_ENV`→本機檔→`DEP_ENV.json` |
| **入口** | `ops/cron/_host_out_env.sh` 已接 `worldlens_queue_once`／`mbp|mini_auto_full_cron`／`mini_pipeline_status_cron` |
| **口令** | **O19** 讀狀態｜**O20/O21** **寫本機檔**（禁 `dep_env.py A|B`）｜**O22**＝Mini 寫 `B`｜全樹才 `--write-shared --slot` |
| **Mini cron** | 寫作 **17 槽 on**＋出版 **\*/10 on**｜audit **18/18**｜`out_env=B`｜`secrets/B`｜22:32 寫作 OK（Musk 入隊） |
| **MBP cron** | worldlens 行 **0**（本機寫作／出版 off） |
| **小秘書** | 頭像腳本 `ops/assets/channel/xiaomishu/make_profile_avatar.py` |
| **菜單** | `OPS_CATALOG` O19–O22 已更｜`command_menu_print.py --write-md` 已刷 |
| **禁** | 兩機輪流 O20/O21 改雲端 `DEP_ENV.json`；A/B **不分庫**（同一 `WEEK_CATALOG`） |

**驗 Mini：**

```bash
OUT_ROOT="$(pwd -L)" /bin/bash ops/cron/cron_crontab_audit.sh
ssh MINI_2014 'cat ~/.worldlens/out_env; tail -15 cronlogs/worldlens_queue.log'
```

## 本 chat｜cron conf 索引＋健康測＋菜單編號還原（2026-11-25 晚）

| 項 | 內容 |
|---|---|
| **cron conf** | 索引 `ops/cron/CRON_SCHEDULE_INDEX.md`｜新增 `WEEK_PUBLISH_SCHEDULE.conf`＋`flash_publish_schedule.py`｜`MINI_PIPELINE_STATUS_SCHEDULE.conf`＋`mini_pipeline_status_schedule.py`｜`cron_mini_pipeline_on/off.sh`｜`cron_crontab_audit.sh`｜開出版／產線管理裝前讀 conf（Mini **scp conf+snippet**） |
| **口令表** | `OPS_CATALOG` 已註 conf 路徑＋`local_cli`；編號仍 **A2/B/A5/A4**、**O16–O21**（曾試 A1／O 連號已**撤銷**；無 `pick_note`） |
| **菜單** | `python3 ops/system/command_menu_print.py --html` 已刷；外開＝`--html --open` |
| **健康測** | 煙霧 OK｜`dep_env` B｜遷移 dry `moved=0`｜13 集 `goods/week` URI｜燃料卡 **寫作 AI·Std**｜Composer **OK_SRC**｜log 尚無 `fast=off`（cron 全停） |
| **Mini SSH** | `verify_composer_standard.sh --host MINI`：SRC OK｜`cron_crontab_audit.sh`：兩機 worldlens 行 **0**（snippet 本機 15 寫作槽；Mini 未裝） |
| **下一動** | **A2** 開 Mini 寫作（scp）→ 一槽後重驗 Composer；對照 `cron_crontab_audit.sh` |

## 本 chat｜secrets A/B＋Altman 手動出庫＋環境口令（2026-11-25 晚）

| 項 | 內容 |
|---|---|
| **依賴環境** | 使用中 **B**｜`依賴環境`／`系統拓撲` 查狀態 |
| **A 套** | 人令「准拷 secrets」→ `ops/secrets/B/*` → `ops/secrets/A/`（chmod 600）；**待人手換帳** |
| **口令** | **O19** 依賴環境｜**O20** 環境切換A｜**O21** 環境切換B｜正本 `OPS_CATALOG`＋`command_local_cli.py`；菜單已 `--html` |
| **queue 教學** | 全停 cron 後仍可 **待出庫／在製**＝庫裡 queue[]＋非終態集；與定時器無關 |
| **Altman** | Mini `queue_failed`＝口播 **121.46s** 超 120s 閘；MBP 重 TTS **+24%**（117.6s）→ `run_episode --upload` public **`sB63sv4rdEQ`**｜目錄＝`goods/week/…` |
| **產線** | queue 已清空；failed 已結案 uploaded |

## 本 chat｜runs→goods 遷移（2026-11-25 晚續）

| 項 | 內容 |
|---|---|
| **工人** | `product_run_migrate.py --apply`｜**13** 集 `runs/2026-11-25_celeb-*` → `goods/week/…`｜`patch_item_uris` 寫 `WEEK_CATALOG` |
| **驗** | 二輪 dry `moved=0`；`runs/` 下無 `2026-11-25_celeb-*` 殘目錄；庫 `run_uri`＋子 URI 指 `goods/week` |
| **遷移包** | 舊 `migration_pack/` 已刪；要重建＝`python3 ops/system/migration_pack_build.py` |

## 本 chat｜產線燃料 AI 卡＋禁默認 Fast（2026-11-25 晚）

| 項 | 內容 |
|---|---|
| **問題** | 產線管理「燃料／費用」主卡誤標 **Cursor**（chat 意象）；應＝**寫作 AI 選模＋計費** |
| **修** | `ops/system/pipeline_status_print.py`：`build_fuel_block`／`render_fuel_html`；橫幅 `AI=composer-2.5·Std｜週池帳=…`；主卡 **寫作 AI**（$/M＋Standard·鎖）；SDK jobs／waan 週池縮在卡內 |
| **正本** | `runs/OPS_CATALOG.json` → `commands.rate_card.factory_ai`；`event_log` payload 加 `ai_model`（保留 `cursor_slot`） |
| **規則** | `.cursor/rules/no-ai-model-fast-default.mdc`（alwaysApply｜禁裸 `composer-2.5`／Auto）；`docs/RULES_CANON.md` A3＋§D |
| **驗證** | 已刷 `reports/PIPELINE_STATUS.html`（`pipeline_status_print.py --no-event --no-open`）；無頭鎖模＝`OUT_ROOT="$(pwd -L)" /bin/bash ops/cron/verify_composer_standard.sh` |
| **未做** | 未跑口令「產線管理」管家寄信 |

## 本 chat｜MINI 開 cron＋scp（2026-11-25 傍晚）

| 項 | 內容 |
|---|---|
| **事故** | 計畫 15 槽（含 17:00／17:10／17:15）未上載｜主因 Mini **實裝 crontab 仍 12 寫作槽**（Dropbox 未同步新 snippet 就 SSH 裝）｜非出版線卡 queue |
| **修** | `ops/cron/_cron_common.sh`：`_cron_scp_to_mini`＋裝前推 `MINI_AUTO_CRONTAB.snippet`／`FLASH_WRITE_SCHEDULE.conf`；行數不符 **exit 5**｜`cron_flash_write_on.sh` log **`Mini寫作=實裝/計畫`** |
| **燃料** | 已刪 `ops/cron/CURSOR_WEEKLY.waan.off`（人確認週池恢復） |
| **未做** | 本 chat **未**再跑 A2 MINI 實裝｜新 chat：`OUT_ROOT="$(pwd -L)" /bin/bash ops/cron/cron_flash_write_on.sh --host MINI` 或菜單 A2 |
| **Dropbox** | scp 與共享 OUT 同路徑；單次開口令、無死循環；裝 crontab 不改 snippet 檔 |

## 本 chat｜寫作時窗設定檔＋產線定時畫面（2026-11-25 午後）

| 項 | 內容 |
|---|---|
| **時窗正本** | `ops/cron/FLASH_WRITE_SCHEDULE.conf`｜底網 `interval_hours`＋可加 `extra_slots=`（與 2h 合併去重） |
| **工人** | `ops/cron/flash_write_schedule.py`（`--print` 預覽）｜套用＝`cron_flash_write_on.sh --host 本機\|MINI` |
| **口令** | **A2** → `開 cron 快訊寫作｜本機/MINI`（時窗禁 chat 改；只改 conf 再開） |
| **產線管理** | `reports/PIPELINE_STATUS.html` 區塊 **「快訊寫作定時」**＝全日 HH:MM chip（灰／藍下一槽） |
| **現 conf** | 每 2h + `extra_slots=17:00,17:10,17:15` → **15 槽**｜`daily_cap=20` |
| **續做** | 改時刻＝存 conf → A2 或 CLI 開寫作 cron；看槽＝`python3 ops/system/pipeline_status_print.py` |

## 本 chat｜Studio 寫稿規則＋試稿清場（2026-11-25）

| 項 | 內容 |
|---|---|
| **寫稿正本** | `PROMPT.txt`【Studio 尖峰】【寫稿三閘】｜cheat 只留 PROMPT、禁貼 narration｜`#` 行略過 TTS／歌詞／說明｜`BANNED_WORDS.md` §E｜`GROWTH_STRATEGY.md` |
| **尖峰參考** | 黃｜復出與拒收｜忠誠與身價（敘事公式）；劣開場例＝功能公告開頭 |
| **試稿（廢）** | `黄｜叙事與對刀` slug `2026-11-25_celeb-huang-x-post-tpu`：選題＋寫稿＋TTS 試聽→**移 trash/**｜未入庫｜`intake_blocked` event `20261125T083857583_…` |
| **TOPIC** | `ops/TOPIC_CANDIDATES.md`＝**無鎖定** |
| **未做** | 快訊備資源／製片／上載（人令禁上載） |
| **本 chat emit** | `topic_lock`＋`narration_write`（試稿 slug｜僅 log）；`narration_write` `flash-prompt-studio-2026-11-25`＝正本更新備忘 |

## 本 chat｜目錄＋MINI 停＋馬斯克出庫（2026-11-24）

| 項 | 內容 |
|---|---|
| **資料樹** | 片目錄→`goods/week|week/`；`trash/`；工人→`ops/template/WEEK|WEEK/`（`ops/products/` 已撤）；遷移腳本 `ops/system/product_run_migrate.py` |
| **工人** | `queue_worker`／`flash_manifest`／`intake_enqueue` 等已用 `resolve_episode_run`；`flash_manifest.episode_run_dir` 曾誤 `sys.path`→已修 |
| **MINI 全停** | 人令「stop all MINI cron」→ 三組 `.off`＋封存 `.on`＋ SSH Mini 硬卸 crontab |
| **馬斯克 slug** | 遷移中斷編碼→mp4 缺 moov；MBP 重編豎片＋`--upload-only` public OK；快訊清單已掛 |
| **emit 路徑** | `_paths.py` 已對 `template/`｜`catalog_report_emit`／`pipeline_status_print` 驗通 |

## 本 chat｜口令菜單 CLI＋goods 路徑（2026-11-24 夜）

| 項 | 內容 |
|---|---|
| **菜單** | 每口令下「本機 CLI」；點＝口令／雙擊＝CLI｜正本映射 `ops/system/command_local_cli.py` |
| **路徑** | 成品＝`goods/week|week/<slug>`；`runs/` 僅管理；正本 `ops/product_run_paths.py` |
| **現況列** | `handoff_next` 會把 `` `runs/<slug>` `` 改 `goods/*`；埃里森已遷移＋上載 `8qbsybus-D0` |
| **L4 做什麼** | MD 只顯 `do_card`；長 `do` 不嵌命令；CLI＝`week_list_print --narration-pass goods/week/<slug>` |
| **刷新** | `python3 ops/system/command_menu_print.py --html --open`（`--write-md` 可另寫 MD） |

**續做（可選）：** runs→goods 路徑收斂（2026-11-24 晚）本 chat 已結；下一動見上文「下一動」。

## 本 chat｜續 HANDOFF（2026-11-24 晚）

| 項 | 內容 |
|---|---|
| **emit** | `ops/system/_paths.py`：`products/` → `template/FLASH|WEEK|PORTABLE` |
| **驗** | `catalog_report_emit`（馬斯克 slug）＋`pipeline_status_print --dry-run` |
| **踩坑** | `docs/PITFALLS.md` 2026-11-24 條 |

## 本 chat｜shorts-cover 路徑（2026-11-24 晚）

| 項 | 內容 |
|---|---|
| **規則** | `.cursor/rules/shorts-cover.mdc`：globs→`goods/*`＋FLASH 工人；黃參考 thumb→`goods/week/…` |
| **附** | tts／preflight／PROMPT／PIPELINE 指向 `ops/template/WEEK` 正本 |

## 本 chat｜RD handoff URI（2026-11-24 晚）

| 項 | 內容 |
|---|---|
| **工人** | `rd_list_print`：`_canonical_uri`／`sync_from_handoffs`／`register` |
| **附** | `PROD_DB`→`ops/template/WEEK/WEEK_CATALOG.json`；idea `landed_db` 指 WEEK 正本 |
| **庫** | `RD_CATALOG.items` 空→`--rewrite-uris` 無需改 |

## 本 chat｜匯報 handoff URI（2026-11-24 晚）

| 項 | 內容 |
|---|---|
| **工人** | `week_list_print`：`_canonical_uri`／`run_uri`；登錄寫 `goods/week`｜`trash/week` |
| **維護** | `--rewrite-uris` 掃 WEEK_CATALOG（庫內已為 trash/week｜本輪無需改） |

## 本 chat｜工人 runs 路徑收斂（2026-11-24 晚）

| 項 | 內容 |
|---|---|
| **正本** | `product_run_paths` 增 `rel_from_run` |
| **程式** | mail_*／notify_dispatch／notify_upload／catalog_steward 熱榜／flash_playlist attach／rd register → `run_dir`／`resolve_run_arg` |
| **文檔** | `run_episode`／queue_worker／intake_enqueue／preflight／portrait_intake CLI 範例 → `goods/week/<slug>` |
| **驗** | 馬斯克 slug：`run_dir`＋`build_payload.run`＝`goods/week/…`；`runs/` 下無殘 episode 目錄 |

## 本 chat｜產品管理＋產線戶外（2026-11-24 傍晚）

| 項 | 內容 |
|---|---|
| **產品管理** | `PRODUCT_STATUS.html`＋`PRODUCT_STATUS_PM.html`；7 日趨勢 SVG |
| **同步** | 曾跑同步線上數據（FLASH） |
| **戶外** | Dropbox 分享 `ops/PIPELINE_STATUS.public.html`（CF Pages 已廢） |

## 本 chat｜黃復職＋選題稽核（2026-11-24 午後）

| 項 | 內容 |
|---|---|
| 補槍 | 快訊選題過 #1｜12h 比刀｜《信賴與歸位》｜`2zpdA9JYbto` |
| 選題錯入庫 | `topic_rule_miss`｜slug 黃復職｜event `20261124T070117674_MBP_topic_rule_miss_…` |

## 匯報庫

- **10 条**｜`匯報｜已下架｜待改版（封面標題）`｜禁 public 招牌至改版過

## 口令複製

```bash
python3 ops/template/WEEK/flash_manifest.py --queue
/bin/bash ops/template/WEEK/queue_worker.sh --check
python3 ops/system/pipeline_status_print.py --no-open
python3 ops/cron/flash_write_schedule.py --print
# 改寫作時刻後：OUT_ROOT="$(pwd -L)" /bin/bash ops/cron/cron_flash_write_on.sh --host MINI
# 單集上載（MBP 除錯）
/bin/bash ops/template/WEEK/run_episode.sh goods/week/<slug> --upload-only
```

## 硬規（複習）

- 口令須產品前綴｜快訊 ≠ 匯報  
- 發信唯 `notify_steward --send --event-id …`  
- 常態製片交 Mini；MBP 僅測通／除錯（本 chat 馬斯克＝除錯上載）  
- chat ≥50k 開新 chat 續本檔