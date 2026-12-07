# DEPRECATED｜2026-11-28 廢止

**`ops/TOPIC_CANDIDATES.md` 已取消。** 每支快訊＝`WEEK_CATALOG.json` → `items[slug]`，選題欄位在 **`lifecycle`**（狀態值＋`topic_payload`）。

| 要看什麼 | 去哪 |
|---------|------|
| 單集狀態／工序黃框 | 口令 **快訊生命週期報** O25 → `reports/FLASH_LIFECYCLE.html` |
| K01 入庫 | `python3 ops/template/WEEK/flash_topic_register.py --studio-title "名｜雙拍" …` |
| 庫正本 | `ops/template/WEEK/WEEK_CATALOG.json` |

歷史候選內容若需查：見 `trash/` 或 event_log；勿再寫本檔。