# 週報產品｜自本 OUT 移除（2026-11-30）

## 狀態

| 項 | 值 |
|---|---|
| 方式 | **物理刪樹**（非軟下線） |
| 已刪 | `ops/template/WEEK/`（庫、工人、遷移包） |
| 已刪 | `ops/cron/mbp_auto_week_*`、`week_auto_topic_agent.py` 轉發 |
| 已刪 | `backup/product/week/`、`backup/db/week/`、`prompt_backup/`（舊匯出樹） |
| 已刪 | `reports/WEEK_LIFECYCLE.html`、`reports/WEEK_LIFECYCLE.data.json` |
| 登記 | `WEEK_CATALOG.product_codes` 已無 `week` |
| 口令 | `OPS_CATALOG.commands.week` 已空；菜單無週報分區 |
| 保留 | 快訊分軌 ban 文字（防混用）；`event_log` 歷史事件 |

## 外遷

遷移包**未留本 OUT**。若外系統仍需 prompt，請從遷出時的副本或 Dropbox 版本歷史取回。

## 還原（僅當尚有離線備份）

1. 從 Dropbox／舊機還原 `ops/template/WEEK/` 樹
2. 還原 `WEEK_CATALOG` 的 `week` `product_codes` 条目（見改動前 `entity_backup` 快訊 stamp）
3. 還原 `OPS_CATALOG` 週報口令鏈（同 backup）
4. `product_prompt_gate.py` 確認在線 → 刷新菜