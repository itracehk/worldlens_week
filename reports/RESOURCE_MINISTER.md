# 資源大臣 Dashboard｜按資源彙總

- **更新：** 2026-11-29T19:51:56Z
- **帳本：** `runs/resource_minister/ledger.jsonl`（1938 筆工序登記）
- **涵蓋集數：** 240（在線 105｜下架 103｜作廢 14｜未知 17）
- **讀法：** 條長＝工序次數；估計用量＝庫態＋event_log（OpenArt＝新頭 credits≈）
- **HTML：** [`reports/RESOURCE_MINISTER.html`](RESOURCE_MINISTER.html)

## 資源依賴度｜單點風險

主鏈：`K01 → K02 → K03 → K05 → K06 → M01 → M10 → M02 → M03`

- **event_log 火警：** 16 筆｜失敗源 45 筆
- **火警類型：** queue_blocked×34、youtube_api×8、agent_fail×7、intake_blocked×3、queue_stuck×2、入庫×2
- **失敗 src：** queue_failed×6、thumb_failed×5、upload_failed×2、intake_blocked×2、agent_fail×1

- **致命單點（門牌＋滲透＋火警）：** quota, google_api, cursor, token, edge_tts, ffmpeg, youtube_api
- **高風險：** portrait_library, wiki, commons

| 風險 | 資源 | 火警 | 失敗 | 欠缺時 | 工序 | 下游 | 滲透 | 退路 |
|---:|---|---:|---:|---|---|---:|---:|---|
| **致命** | 泛用 quota | 13 | 34 | 上載／縮圖日桶耗盡→發佈停｜火警×13 | L07,M06,C01 | 1 | 68.8% | 隔日桶／降頻 |
| **致命** | Google API（YT／OAuth） | 7 | 10 | YT OAuth／token 失效→發佈／sync 停｜火警×7 | L08,M06 | 1 | 91.2% | 重授權（人工） |
| **中** | OpenArt credits | 2 | 3 | 僅 **新人頭** 路徑停｜火警×2 | K06,C01,M00 | 4 | 1.7% | K05 庫頭／commons |
| **中** | credits 點數 | 2 | 3 | 同 openart｜火警×2 | C01,M00 | 0 | 1.7% | K05 |
| **致命** | Cursor tokens／訂閱池 | 1 | 6 | 選題／寫稿／無頭入庫全停｜Mini 寫作段死亡｜火警×1 | K01,K02,K03,L01,L03,C01,W01 | 8 | 67.1% | 無（須 Composer Standard） |
| **致命** | LLM tokens | 1 | 6 | 同 cursor｜LLM 輸出斷｜火警×1 | K02,L01,L03,C01,W01 | 7 | 67.1% | 無 |
| **致命** | 曉伊語音（Edge TTS） | 0 | 0 | 無音檔→錄像／入隊／發佈鏈全停 | M01,C01,M00,L05 | 3 | 93.3% | 無雲端 TTS 備援 |
| **致命** | ffmpeg 本機 | 0 | 1 | 無竖片→佇列不消化 | M10,L06,C01,M00 | 2 | 87.9% | 無 |
| **高** | 庫頭下載／重用 | 0 | 3 | 無庫頭→多數集無法 $0 備圖 | K05,C01,M00 | 5 | 85.4% | K06 OpenArt（花錢） |
| **致命** | YouTube API（upload＋other） | 0 | 0 | 上載／縮圖 API 全停 | — | 1 | 91.2% | 手動 Studio／隔日桶 |
| **高** | Wiki／百科 | 0 | 0 | K05 掛庫／百科失敗→備資源段卡 | K05,C01,M00 | 5 | 85.4% | commons／庫頭 |
| **高** | Commons 下載 | 0 | 0 | 肖像來源斷→K05 卡 | K05 | 5 | 85.4% | wiki／庫頭 |
| **邊緣** | SMTP | 0 | 0 | PM／客戶信沉默｜**產線可續** | K02,K03,K06,K06_REUSE,L03,M00,C01,W01 | 7 | 77.5% | tg／event_log |
| **邊緣** | Telegram 通知 | 0 | 0 | TG 通知停｜**產線可續** | K02,L07,C01 | 7 | 75.0% | smtp／event_log |

### 解讀

- **火警／失敗** 來自 `runs/event_log/events.jsonl`＋`ops_fire_alert` 分類（與實際 PjM 通知同源）
- **下游工序數**：主鏈越靠前卡住，後段工序越難跑
- **滲透率**＝資源大臣帳本｜**風險**＝門牌＋滲透＋火警加權

### 火警實證 Top（資源）

- `quota`｜火警 13｜失敗 34｜最近 2026-11-28T22:46:47Z
- `youtube_other`｜火警 13｜失敗 34｜最近 2026-11-28T22:46:47Z
- `youtube_upload`｜火警 13｜失敗 29｜最近 2026-11-28T22:46:47Z
- `google_api`｜火警 7｜失敗 10｜最近 2026-11-28T22:46:47Z
- `openart`｜火警 2｜失敗 3｜最近 2026-11-28T16:01:59Z
- `credit`｜火警 2｜失敗 3｜最近 2026-11-28T16:01:59Z
- `cursor`｜火警 1｜失敗 6｜最近 2026-11-27T12:00:22Z
- `token`｜火警 1｜失敗 6｜最近 2026-11-27T12:00:22Z
- `portrait_library`｜火警 0｜失敗 3｜最近 —
- `ffmpeg`｜火警 0｜失敗 1｜最近 —

## 免費資源｜用量

| 資源 | 工序次數 | 涉及集數 | 估計用量 | 在線 | 下架 | 作廢 | 未知 |
|---|---:|---:|---|---:|---:|---:|---:|
| SMTP | 841 | 186 | ≈843 次 SMTP | 478 | 305 | 21 | 24 |
| Telegram 通知 | 684 | 180 | ≈453 次 TG | 383 | 251 | 3 | 40 |
| 曉伊語音（Edge TTS） | 224 | 224 | ≈149 集配音 | 104 | 103 | 6 | 10 |
| ffmpeg 本機 | 212 | 211 | ≈180 支出片 | 105 | 103 | 3 | 0 |
| Commons 下載 | 205 | 205 | ≈224 集 | 100 | 102 | 3 | 0 |
| 庫頭下載／重用 | 205 | 205 | ≈224 集庫頭｜3 庫 slug | 100 | 102 | 3 | 0 |
| Wiki／百科 | 205 | 205 | ≈224 集 $0 備圖 | 100 | 102 | 3 | 0 |


## 花錢資源｜用量

| 資源 | 工序次數 | 涉及集數 | 估計用量 | 在線 | 下架 | 作廢 | 未知 |
|---|---:|---:|---|---:|---:|---:|---:|
| Cursor tokens／訂閱池 | 547 | 161 | ≈164 集寫作 | 312 | 180 | 21 | 23 |
| LLM tokens | 547 | 161 | ≈164 集 LLM | 312 | 180 | 21 | 23 |
| Google API（YT／OAuth｜推定＝YouTube 工序） | 444 | 219 | ≈225 次 YT 粗估 | 215 | 210 | 0 | 19 |
| 泛用 quota | 190 | 165 | ≈193 次 API 粗估 | 95 | 76 | 0 | 19 |
| credits 點數 | 4 | 4 | ≈120 credits | 0 | 4 | 0 | 0 |
| OpenArt credits | 4 | 4 | ≈120 credits｜4 顆新頭 | 0 | 4 | 0 | 0 |
| YouTube API（upload＋other） | 444 | 219 | ≈217 上載 + 8 封面 API | 215 | 210 | 0 | 19 |

## 口徑

- 同一集多道工序會重複計入各資源（例如選題＋寫稿皆計 cursor／token）
- `youtube_upload` 與 `youtube_other` 於上表合併為 **YouTube API** 列
- **估計口徑：** 見 `runs/resource_minister/dashboard.json` → `usage_estimates`
- 未逐 slug 列帳；要追單集請用 O22 `status --last`

