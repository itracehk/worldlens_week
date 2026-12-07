# 本輪問答整理｜標題日期格式＋Studio 覆蓋＋產線路徑

整理時間：2026-11-27（本 chat）

---

## 1｜標題／封面新格式（定案）

**問：** Studio 標題與封面要加發布日。

**答（格式）：**

| 位置 | 格式 |
|------|------|
| Studio【標題】一行 | `名 原文｜體面雙拍｜YYYY年M月D日`（例：`庫克 Cook｜地圖與廣告門｜2026年11月27日`） |
| 封面 | 三行：① 名側 ② 雙拍 ③ 日期（比大標小 2 級、灰字） |

**已落地：** `ops/template/WEEK/title_layout.py`、`package_episode.py`、`make_yt_video.py`、`PROMPT.txt`、`shorts-cover.mdc`。

---

## 2｜庫克集找不到 `goods/week/…`（路徑在 `runs/`）

**問：** 本機沒有 `goods/week/2026-11-27_celeb-cook-dma-ads-maps-gatekeeper`；cron 製片在舊樹 `runs/`。

**答：**

- 原因：無頭 Agent 殼仍寫「建 `runs/<slug>`」，與 `flash_auto_full_once.sh` 要的 `goods/week/<slug>` marker 不一致；`product_run_paths.run_dir()` 找到 `runs/` 就在那裡製片。
- 處理：`flash_auto_topic_agent.py` 改為 **`goods/week/`**；`product_run_migrate.py --apply` 搬 28 集；庫克改標題後上載 **public** `BJJDTFjKjgY`。

---

## 3｜待出庫 2 集全做（庫克＋Zuck＋Son）

**問：** 改庫克標題／package／封面／上載；`queue[]` 兩筆。

**答：**

- 庫克：`preflight` 過（加日期後無同標題）→ 上載 OK。
- `queue[]` 當時為 Zuck、Son；已 **製片＋上載 public**：
  - `3FFCAmjbqEk` 祖克柏｜租晶與換線｜2026年11月27日
  - `Hl0V8Oi2iTU` 孫正義｜散戶債與算力帳｜2026年11月27日

---

## 4｜畫面上 3 支 27 日 public（舊兩段標題）

**問：** 馬斯克／博廷／貝佐斯三支已 public，依新格式覆蓋標題與封面。

**答：** 各跑 `package_episode` → 重出 thumb → `flash_youtube_upload.py --studio-refresh`（新增能力）：

| 標題（加日期後） | video_id |
|------------------|----------|
| 馬斯克 Musk｜承諾與車隊｜2026年11月27日 | `920tDRsfJws` |
| 博廷 Botín｜放款與阿根廷｜2026年11月27日 | `akk66J3Wvo4` |
| 貝佐斯 Bezos｜裁員與機械臂｜2026年11月27日 | `kHo7DC5ORNU` |

---

## 5｜兩台機各開「cron 快訊全自動一次」會互相干擾嗎？

**問：** 另一台機跑 C01 會不會撞？

**答：**

- **本機鎖**（`/tmp/worldlens_auto_full.lock`／`worldlens_mini_auto_full.lock`）只防**同一台**叠跑。
- **跨機無鎖**：共用 Dropbox `WEEK_CATALOG`／`queue[]`；C01 預設 `FORCE_AUTO_TOPIC=1` 不擋「今日已鎖」。
- **建議：** 僅一台開 C01 cron＋`write.on`（通常 Mini 寫入庫）；另一台 `write.off` 或勿掛 C01。同一 OUT 兩台同時 C01＋`queue_worker` 可能雙入隊、雙燒 token。

---

## 6｜26 日 public 全覆蓋

**问：** 「26 日全覆蓋」。

**答：** `2026-11-26_*` 且 uploaded＋public 共 **18 支**，批次 `--studio-refresh` 完成 **ok=18 fail=0**（標題尾 `｜2026年11月26日`）。

---

## 7｜Chat 外指令：按「slug 日期」批量改 Studio

**問：** 要一條 command line，例如 25 日全部。

**答：** 工人腳本：

```bash
cd "$(pwd -L)"
OUT_ROOT="$(pwd -L)" /bin/bash ops/template/WEEK/studio_refresh_day.sh 2026-11-25
OUT_ROOT="$(pwd -L)" /bin/bash ops/template/WEEK/studio_refresh_day.sh 2026-11-25 --dry-run
```

篩選：`WEEK_CATALOG` 中該日 slug、`stage=uploaded`、`privacy=public`、有 `video_id`。  
單支流程：`package_episode` → 重出 thumb → `--studio-refresh`（不重傳片）。

---

## 8｜日期區間 13 日–23 日

**問：** 支援範圍。

**答：** 腳本已支援區間（dry-run 約 **125** 支）：

```bash
OUT_ROOT="$(pwd -L)" /bin/bash ops/template/WEEK/studio_refresh_day.sh 2026-11-13 2026-11-23 --dry-run
OUT_ROOT="$(pwd -L)" /bin/bash ops/template/WEEK/studio_refresh_day.sh 2026-11-13 2026-11-23
# 或
OUT_ROOT="$(pwd -L)" /bin/bash ops/template/WEEK/studio_refresh_day.sh 2026-11-13..2026-11-23
```

---

## 9｜已改過的片再跑同一批次會怎樣？

**問：** 重複 `studio_refresh_day` 的影響。

**答：**

- **安全：** 不重傳、不新 `video_id`；標題已有日期不會變「兩段日期」。
- **行為：** 再寫一次同標題／同封面到 Studio；`package_episode` 會重產【說明】hook。
- **代價：** API／時間；已確認 OK 的日不必整批再跑。

---

## 附錄｜本次新增／強化的工人

| 項目 | 路徑 |
|------|------|
| 標題三段解析 | `ops/template/WEEK/title_layout.py` |
| Studio 只改 meta＋封面 | `flash_youtube_upload.py` 旗標：`--meta-only`、`--studio-refresh` |
| 按日批量 | `ops/template/WEEK/studio_refresh_day.sh` |
| B 槽 YouTube token | 改標題須 `youtube`＋`youtube.upload`（首次會瀏覽器授權） |

---

## 附錄｜27 日當日其他 public（本輪一併處理過的範例）

庫克 `BJJDTFjKjgY`、祖克柏 `3FFCAmjbqEk`、孫正義 `Hl0V8Oi2iTU` 等；26 日 18 支見 §6。

---

*本檔僅整理本 chat 問答；產線正本仍以 `docs/RULES_CANON.md`、`PROMPT.txt`、`shorts-cover.mdc` 為準。*