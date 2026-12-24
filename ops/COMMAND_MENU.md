# 口令菜單｜Worldlens

> 正本＝`runs/OPS_CATALOG.json` → `commands`（commands_v10）
> **點選卡：** `python3 ops/system/command_menu_print.py`（Agent 只貼 stdout；**禁**AI 重排）
> 口令菜單＝`menu_layout`（管理）｜影片工序＝`flash_menu_layout`（O25｜FLASH 插件）；外開＝Opera

**鏈：** 影片寫作＝選題＋寫文稿｜影片製片＝備資源＋錄音＋錄像｜影片發錄像｜影片發佈＝點名 M02（無隊列）｜（FLASH uid=flash）｜Cron製作＝可選定時一題｜Cron發佈＝已廢｜待辦＝靈感臨時｜硬：裸動詞拒；須影片*／菜單編號

**week Maker（O25）：** 2026-12-02｜week Maker＝O25 製作主頁；WEEK｜頂部應用說明｜K00=出生完整體｜bundle=export/manual_ai｜工序 I/O＝點格

**工序 I/O 正本：** `ops/template/WEEK/flash_step_io.py` （K00–K07、W01、M00–M03、M08–M09、H00；本頁點格彈層同步）。

---

## 重要｜管理

- **O12** · **待辦事項** — 跨產品｜列全部 idea 進度／待辦 · `python3 ops/system/rd_list_print.py` · _免費 $0_
- **O25** · **week Maker** — week Maker（O25） · `python3 ops/template/WEEK/flash_lifecycle_print.py --open` · _免費 $0_
- **O14** · **系統拓撲** — 跨產品｜stdout 開發／生產拓撲＋內外依賴 · `python3 ops/system/system_list_print.py` · _免費 $0_
- **O22** · **讀資源帳** — 管家｜資源大臣查帳 · `python3 ops/system/resource_minister.py status --last 30` · _免費 $0_
- **O24** · **資源報表** — 管家｜資源大臣補登＋報表 · `python3 ops/system/resource_minister.py backfill --from-changes --from-catalog && python3 ops/s…` · _免費 $0_

---

## 通知｜角色／帳

- **O07** · **角色列表** — 跨產品｜stdout 角色表 · `python3 ops/system/role_list_print.py` · _免費 $0_
- **O08** · **通知一覽** — 跨產品｜stdout 通知一覽 · `python3 ops/system/notify_list_print.py` · _免費 $0_
- **O09** · **列通知** — 跨產品｜列可寄 id（非 pending） · `python3 ops/system/notify_steward.py --list` · _免費 $0_
- **O10** · **管家出信** — 跨產品｜管家外寄 · `python3 ops/system/notify_steward.py --send --event-id <event_id>` · _免費 $0_
- **O19** · **頻道對帳** — 跨產品｜頻道 plugin｜upload_config · `python3 ops/system/channel_registry.py --check` · _免費 $0_
- **O20** · **本機主機對帳** — 跨產品｜主機 plugin｜register＋對帳 · `python3 ops/system/host_env.py --parallel` · _免費 $0_
- **O18** · **關停全部背景 cron** — 跨產品｜兩機全停｜CLI 可離線 · `OUT_ROOT="$(pwd -L)" /bin/bash ops/cron/cron_stop_all.sh` · _免費 $0_
- **O02** · **同步線上數據** — 跨產品｜同步線上｜含匯報 · `python3 ops/system/catalog_steward.py` · _掃碟 $0｜線上≈1 unit／片_
- **O26** · **同步DEPLOY** — 跨產品｜封存中間檔＋DEPLOY｜可推Mini · `〔無單段工人｜須 Cursor chat 或下方 SDK 全流程〕` · _免費 $0_
- **O01** · **讀本地報表** — 跨產品｜只讀本地｜註檔戳 · `cat reports/PROJECT_RESOURCES.md` · _免費 $0_
- **O00** · **菜單** — 跨產品｜stdout 口令表 · `python3 ops/system/command_menu_print.py --html --open` · _免費 $0_

---

## 其他

- **G01a** · **G01上載文稿** — G01｜文稿→GitHub｜手動上載 · `〔無單段工人｜須 Cursor chat 或下方 SDK 全流程〕` · _免費 $0_
- **G01b** · **G01下傳文稿** — G01｜GitHub→文稿｜手動下傳 · `〔無單段工人｜須 Cursor chat 或下方 SDK 全流程〕` · _免費 $0_
- **O19a** · **頻道OAuth對帳** — 跨產品｜頻道 OAuth｜audit＋auth · `python3 ops/system/youtube_channel_oauth.py --audit` · _免費 $0_
- **O21** · **備份產品門牌** — 跨產品｜門牌備份 · `OUT_ROOT="$(pwd -L)" python3 ops/system/entity_backup.py backup --scope 產品` · _免費 $0_
- **O21a** · **備份物正本** — 原子｜全庫備份 · `OUT_ROOT="$(pwd -L)" python3 ops/system/entity_backup.py backup --scope 全部` · _免費 $0_
- **O21b** · **還原產品門牌** — 跨產品｜門牌還原 · `OUT_ROOT="$(pwd -L)" python3 ops/system/entity_backup.py list --entity product:week OUT_ROOT="$…` · _免費 $0_
- **O21c** · **還原全系統** — 跨產品｜全系統還原點 · `OUT_ROOT="$(pwd -L)" python3 ops/system/entity_backup.py batch list OUT_ROOT="$(pwd -L)" python…` · _免費 $0_
- **O23** · **掃死連結** — 跨產品｜文檔路徑對帳 · `python3 ops/system/path_link_audit.py` · _免費 $0_

---

## 禁（ban）

- 單用舊「過」
- 全上／--full 當新口令（視同上載）
- MBP 常態 run_episode
- Mini 全盤掃 runs/*
- Mini 開 Cursor Desktop 做選題／寫稿（改無頭 SDK；Desktop 太慢）
- 未口令擅自改 crontab 時刻
- AI 手排／重寫口令菜單（必跑 command_menu_print）
- 客戶熱播用整張封面或 TG 連發多條
- multipart/related 多圖對 text/html 重複 add_related（會蓋圖）
- Mini 用 /usr/bin/flock（macOS 無）
- Mini 再開 launchd com.worldlens.queue-worker（改 crontab）
- 拆長尾／PROMPT_EVERGREEN（已撤｜2026-11-21）
- 匯報借用快訊*口令｜裸製片／上載（須匯報*正名）
- 匯報寫入 PRODUCT.queue／run_episode／queue_worker
- 對匯報執行快訊上載（未開匯報上載＝拒）
- 無產品前綴動詞默認快訊（禁：裸選題／寫文稿／製片／上載／上封面／出版／寫作…＝自動當快訊）
- 裸「上載」「發佈」「製片」「上封面」當快訊 alias（須「快訊*」或「匯報*」正名／菜單編號）
- 「快訊出版」「P01」當正名（2026-11-28 廢；改快訊製片＋快訊發佈）
- 「快訊備資源」當正名（2026-11-28 廢；改快訊備公開資源 K05＋快訊備自製資源 K06）
- 「匯報出版」「D01」當正名（2026-11-28 廢；改匯報製片＋匯報發佈）
- 把 preview hero／結尾備忘幀當匯報封面（須 week_make_thumb）
- 裸「全自動一次」（須「快訊全自動一次」／「匯報全自動一次」正名）
- 開 cron 快訊寫作／開 cron 快訊出版／停 cron 快訊出版／開 cron 快訊全自動一次 當正名（2026-11-29 廢；改 開／關 Cron製作／Cron發佈）
- C01 單槽含發佈（廢；改 Cron製作＋Cron發佈分頻）
- 口令產品管理／O06 product_list_print／PRODUCT_STATUS.html（已撤｜2026-11-29；見 PRODUCT_STATUS.off）
- 獨立口令產線管理頁 PIPELINE_STATUS（畫面併 O25｜2026-11-29）
- 開 cron 產線管理／關 cron 產線管理（O16／O17｜2026-11-29 撤；禁定時刷產線信）
- 停 cron 產線管理（O17 alias｜同上）

---

## 下一動（現況）

見 `runs/HANDOFF.md`。點選卡現況行由 `command_menu_print.py` 自動讀。
