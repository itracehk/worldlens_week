# Cron 設定檔索引（金魚記憶｜正本）

改時間／間隔：**只改下列 `.conf`** → 對應「開／關 Cron…」口令（會讀 conf 重寫 snippet 再裝 crontab）。**禁**在 chat 手改 snippet。

| 產線 | 口令 | 設定檔 | 工人／殼 | snippet | 開關旗 |
|---|---|---|---|---|---|
| **讀設定** | **讀 Cron 設定**（A04） | 見下行 | `flash_write_schedule.py --print`／`flash_publish_schedule.py --print`／`cron_crontab_audit.sh` | — | — |
| **Cron製作** | 開／關 Cron製作 | `ops/cron/FLASH_WRITE_SCHEDULE.conf`＋`ops/host/<id>/HOST_JOBS.conf`［`job.flash_full_auto`］ | `flash_silent_produce_once.sh`（末段 **靜默審核**｜`flash_publish_pass`→`publish_queue[]`｜**每槽一題**） | `*_auto.crontab` | `write.on` |
| **Cron發佈** | 開／關 Cron發佈 | `ops/cron/WEEK_PUBLISH_SCHEDULE.conf` | `flash_silent_publish_once`：隊內**已審核**任一片→M02 public | `*_publish.crontab` | `publish.on` |
| 產線管理 O16 | O16 | `MINI_PIPELINE_STATUS_SCHEDULE.conf` | `mini_pipeline_status_cron.sh` | `MINI_PIPELINE_STATUS_CRONTAB.snippet` | `MINI_PIPELINE_STATUS` |
| 全停 | — | — | `cron_stop_all.sh` | — | 全線 `.off` |

**廢（2026-11-29）：** 舊 cronjob「C01 單槽寫作＋製片＋發佈」｜「開 cron 快訊全自動一次／寫作／出版」｜**無頭 SDK** → 一律 **靜默**。

**分軌頻率（硬）：** **Cron製作** 與 **Cron發佈** 各開各的 crontab；禁只開製作不開發佈導致 **publish_queue[]** 積壓。製作：`slots=10:00,18:00`｜`daily_cap=2`｜同人≤1；發佈：`interval_minutes=10`（可改 conf）。緣由 → `GROWTH_STRATEGY.md`。

驗證：`OUT_ROOT="$(pwd -L)" /bin/bash ops/cron/cron_crontab_audit.sh`  
Composer Standard：`verify_composer_standard.sh`  
靜默 vs O25 → `docs/PRODUCT_SHEET.md`「靜默工序 vs O25」