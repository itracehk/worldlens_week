# upload｜營運／上載收據

| 檔 | 用途 |
|---|---|
| `yt_upload_result.txt` | **現行**活躍上載 |
| `upload_history.json` | **全上載史**（含 `deleted`）｜G01 正本 |
| `deleted/<video_id>.txt` | 已刪線上片收據 |

`preflight_upload`／上載工人寫入 `yt_upload_result*`；**同步 goods→DB** 優先讀本目錄＋`upload_history.json`。
