# 項目資源全景（給人看｜打開即知｜不必問 AI）

> 機器 DB：`ops/template/WEEK/WEEK_CATALOG.json` ｜ 更新：`2026-12-18T10:35:24Z` ｜ 管家：`ops/catalog_steward.py`

## 怎麼用

- **代辦／卡在哪** → 最上「代辦」＋「卡點／阻塞」（讀 DB，不必問 AI）
- **找大頭照／來源／OpenArt id** → 下面「大頭庫」
- **找某集片子／Studio 狀態** → 「各集片子」（flash）
- **頻道圖／浮水印** → 「頻道資產」
- **規則正本** → 「文件指針」
- 口令 **讀本地報表**＝只讀本檔＋註「本輪未跑同步線上數據｜檔戳＝…」；要刷新說 **同步線上數據**（管家｜含flash＋匯報）；產線＝`reports/PIPELINE_STATUS.html`｜生命週期＝`ops/template/WEEK/reports/LIFECYCLE.html`

---

## 代辦（一眼｜不必問 AI）

1. queue 空 → **MBP 選題**開新一輪（或先清 blocked）

## 卡點／阻塞

- **queue 待產**：0（空）
- **blocked**（已入庫、未入隊）×0
- **failed** ×0

---

## 大頭庫（11）

| slug | 方式 | 檔 | 來源／OpenArt | 被哪些集用 |
|------|------|----|---------------|------------|
| `bernard-arnault` | 下載 | `resources/RES-000015/source.jpg` | https://upload.wikimedia.org/wikipedia/commons/d/de/Bernard_Arnault_%283%29_-_2017_%28cropped%29.jpg | — |
| `elon-musk` | 製作 | `resources/RES-000005/source.jpg` | hist `glfYGvJNJcIeCYG1UjBm` · res `D8MMM5kNGjikshRlpmsc` | — |
| `gwynne-shotwell` | 製作 | `resources/RES-000006/source.jpg` | hist `ZgojKR6JfQNpvoM6i2hj` · res `rztROzlrhQHS6oina87L` | — |
| `jeff-bezos` | 製作 | `resources/RES-000007/source.jpg` | hist `vUqJ2CxDELU0GJIoCURO` · res `PPkiHodL6u1A5gN67Eva` | — |
| `jensen-huang` | 製作 | `resources/RES-000008/source.jpg` | hist `7ZPxY1iYlxKmXRMuxyAI` · res `2nbAkT5m8GTqkgbV4Lm2` | — |
| `larry-ellison` | 製作 | `resources/RES-000009/source.jpg` | hist `knJRrfWMoFL0WKXM8Z1M` · res `ahe9bXMZWPxGy7S61z0V` | — |
| `mark-zuckerberg` | 製作 | `resources/RES-000010/source.jpg` | hist `HGKbqu9yjBlsQ0A62ZMb` · res `MZYXqfzFrn2BtIZsWyLf` | — |
| `sam-altman` | 製作 | `resources/RES-000011/source.jpg` | hist `K0rkYXyDxNleDxU7TXRt` · res `Bk6HUn2cfd3Zn6Cp3SJZ` | — |
| `satya-nadella` | 製作 | `resources/RES-000012/source.jpg` | hist `E8Z4E8PfhixmKHXa2lYs` · res `HBwiV7XqoZYETb3U0EJr` | — |
| `sundar-pichai` | 製作 | `resources/RES-000013/source.jpg` | hist `B3gfIG90vrVj3LtYfXLg` · res `nHRTKFH4AOXGm7pneQZs` | — |
| `tim-cook` | 製作 | `resources/RES-000014/source.jpg` | hist `nYWFYN0wh5XNnqGnL54V` · res `JYUDTCKf0kVWT0QyiKAE` | — |

### 大頭明細（路徑）

#### `bernard-arnault`
- 目錄：`resources/RES-000015`
- 出片檔：`resources/RES-000015/source.jpg`
- META：`resources/RES-000015/META.md`
- ATTRIBUTION：`resources/RES-000015/ATTRIBUTION.txt`
- PROMPT：`None`
- 別名：阿爾諾｜Bernard Arnault｜LVMH

#### `elon-musk`
- 目錄：`resources/RES-000005`
- 出片檔：`resources/RES-000005/source.jpg`
- META：`resources/RES-000005/META.md`
- ATTRIBUTION：`resources/RES-000005/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000005/PROMPT.txt`
- 別名：馬斯克｜Elon Musk｜Tesla／SpaceX
- 模型：nano-banana-2 image2image

#### `gwynne-shotwell`
- 目錄：`resources/RES-000006`
- 出片檔：`resources/RES-000006/source.jpg`
- META：`resources/RES-000006/META.md`
- ATTRIBUTION：`resources/RES-000006/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000006/PROMPT.txt`
- 別名：肖特威爾｜Gwynne Shotwell｜SpaceX
- 模型：nano-banana-2 image2image

#### `jeff-bezos`
- 目錄：`resources/RES-000007`
- 出片檔：`resources/RES-000007/source.jpg`
- META：`resources/RES-000007/META.md`
- ATTRIBUTION：`resources/RES-000007/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000007/PROMPT.txt`
- 別名：貝佐斯｜Jeff Bezos｜Amazon／Blue Origin
- 模型：nano-banana-2 image2image

#### `jensen-huang`
- 目錄：`resources/RES-000008`
- 出片檔：`resources/RES-000008/source.jpg`
- META：`resources/RES-000008/META.md`
- ATTRIBUTION：`resources/RES-000008/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000008/PROMPT.txt`
- 別名：黃仁勳｜Jensen Huang｜輝達
- 模型：nano-banana-2 image2image

#### `larry-ellison`
- 目錄：`resources/RES-000009`
- 出片檔：`resources/RES-000009/source.jpg`
- META：`resources/RES-000009/META.md`
- ATTRIBUTION：`resources/RES-000009/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000009/PROMPT.txt`
- 別名：艾利森｜Larry Ellison｜Oracle
- 模型：nano-banana-2 image2image

#### `mark-zuckerberg`
- 目錄：`resources/RES-000010`
- 出片檔：`resources/RES-000010/source.jpg`
- META：`resources/RES-000010/META.md`
- ATTRIBUTION：`resources/RES-000010/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000010/PROMPT.txt`
- 別名：祖克柏｜Mark Zuckerberg｜Meta
- 模型：nano-banana-2 image2image

#### `sam-altman`
- 目錄：`resources/RES-000011`
- 出片檔：`resources/RES-000011/source.jpg`
- META：`resources/RES-000011/META.md`
- ATTRIBUTION：`resources/RES-000011/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000011/PROMPT.txt`
- 別名：奧特曼｜Sam Altman｜OpenAI
- 模型：nano-banana-2 image2image

#### `satya-nadella`
- 目錄：`resources/RES-000012`
- 出片檔：`resources/RES-000012/source.jpg`
- META：`resources/RES-000012/META.md`
- ATTRIBUTION：`resources/RES-000012/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000012/PROMPT.txt`
- 別名：納德拉｜Satya Nadella｜Microsoft
- 模型：nano-banana-2 image2image

#### `sundar-pichai`
- 目錄：`resources/RES-000013`
- 出片檔：`resources/RES-000013/source.jpg`
- META：`resources/RES-000013/META.md`
- ATTRIBUTION：`resources/RES-000013/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000013/PROMPT.txt`
- 別名：皮查伊｜Sundar Pichai｜Google
- 模型：nano-banana-2 image2image

#### `tim-cook`
- 目錄：`resources/RES-000014`
- 出片檔：`resources/RES-000014/source.jpg`
- META：`resources/RES-000014/META.md`
- ATTRIBUTION：`resources/RES-000014/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000014/PROMPT.txt`
- 別名：庫克｜Tim Cook｜Apple
- 模型：nano-banana-2 image2image

---

## 各集片子（10）｜queue=0

| run | stage | 頭 | video_id | privacy | thumb |
|-----|-------|----|----------|---------|-------|
| `2026-12-01_celeb-slot-host-e1dc8a` | uploaded | `jensen-huang` | `—` | — | — |
| `2026-12-02_celeb-slot-host-f27b4d` | uploaded | `elon-musk` | `—` | — | — |
| `2026-12-05_celeb-slot-host-22adae` | uploaded | `bernard-arnault` | `—` | — | — |
| `2026-12-05_celeb-slot-host-31b1f6` | uploaded | `mohammed-bin-salman` | `—` | — | — |
| `2026-12-06_celeb-slot-host-4f18db` | uploaded | `mark-zuckerberg` | `—` | — | — |
| `2026-12-08_celeb-slot-host-7000a2` | queued | `paris-jackson` | `—` | — | — |
| `2026-12-13_celeb-slot-host-6049c8` | draft | `—` | `—` | — | — |
| `2026-12-18_celeb-slot-host-03a57a` | draft | `koo-kwang-mo` | `—` | — | — |
| `2026-12-18_celeb-slot-host-664243` | draft | `—` | `—` | — | — |
| `2026-12-18_celeb-slot-host-eddd2b` | draft | `—` | `—` | — | — |

### 按 stage

- **draft** ×4
- **queued** ×1
- **uploaded** ×5
---

## 匯報（10）｜正本 `ops/template/WEEK/WEEK_CATALOG.json`｜≠ flash queue

> 更新：`2026-12-18T10:35:24Z` ｜ 線上工人：`ops/week_online_refresh.py` ｜ 看庫＝**報表／更新**（口令「匯報庫」已撤）

| 跨 chat | run | 狀態 | 試聽秒 | video_id | privacy | views | 下一步 |
|---|---|---|---|---|---|---|---|
| **—** | `2026-12-18_celeb-slot-host-eddd2b` | — | — | `—` | — | — | — |
| **—** | `2026-12-18_celeb-slot-host-664243` | — | — | `—` | — | — | — |
| **—** | `2026-12-18_celeb-slot-host-03a57a` | — | — | `—` | — | — | — |
| **—** | `2026-12-13_celeb-slot-host-6049c8` | — | — | `—` | — | — | — |
| **—** | `2026-12-08_celeb-slot-host-7000a2` | — | — | `—` | — | — | — |
| **—** | `2026-12-06_celeb-slot-host-4f18db` | — | — | `—` | — | — | — |
| **—** | `2026-12-05_celeb-slot-host-31b1f6` | — | — | `—` | — | — | — |
| **—** | `2026-12-05_celeb-slot-host-22adae` | — | — | `—` | — | — | — |
| **—** | `2026-12-02_celeb-slot-host-f27b4d` | — | — | `—` | — | — | — |
| **—** | `2026-12-01_celeb-slot-host-e1dc8a` | — | — | `—` | — | — | — |

文稿過／登錄：`week_narration_pass.py`／`week_topic_register.py`（禁舊 `week_list_print`）。


---

## 頻道資產

- **channel_banner.png**：`ops/assets/channel/channel_banner.png`
- **channel_banner_text_only.png**：`ops/assets/channel/channel_banner_text_only.png`
- **folder_uri**：`ops/assets/channel`
- **profile_avatar_icon_only.png**：`ops/assets/channel/profile_avatar_icon_only.png`
- **video_watermark.png**：`ops/assets/channel/video_watermark.png`

### 頻道線上（同步線上數據）

- **同步**：`2026-11-30T14:56:45Z` ｜ token：`token_analytics.json`
- **頻道**：小秘書（`@小秘書007`）
- **訂閱**：0 ｜ **總觀看**：0 ｜ **上架片數**：0

### YPP／收益試探（給 PM）

管家同步時會**試探**能否讀 YouTube Analytics 的 `estimatedRevenue`（**不是** Studio 正式 YPP 審核 API）。
若頻道**尚未開通收益化／未入 YPP**，Google 常回 **401 Insufficient permission**——與 token 壞掉無關。

- **試探結果**：`likely_not_ypp_or_no_access`（**預期中**）
- **對 PM**：國際視野（B 頻道）現況＝**尚未達 YPP／未開收益**時的正常訊號；**不影響**逐片 views 與受眾同步。
- **怎麼確認**：Studio → **收益化**頁看是否已申請／審核中；達標後再跑 **同步線上數據** 試探應會變綠。
- **API 原文（節錄）**：401｜Insufficient permission to access this report（收益類指標）。

**公開門檻備註**（工人估算｜以 YouTube 官方當時規則為準）：
- 訂閱：現有 **0** ｜常見 Shorts 路徑參考 **1000**（尚差 **1000**）
- 90 天 Shorts 觀看參考門檻：**10,000,000**（本工人不代查 Studio 申請狀態）
- 門檻以 YouTube 當時官方為準；本工人不代替 Studio 申請狀態

**受眾近 28 日（摘要）**：
- 地區：—
- 年齡：13–17 歲 0.0%／18–24 歲 0.0%
- 流量：—

<details><summary>機器欄位（youtube_live 完整 JSON｜除錯用）</summary>

```json
{
  "synced_at": "2026-11-30T14:56:45Z",
  "channel": {
    "ok": true,
    "token": "token_analytics.json",
    "channel_id": "UCGWClg2WRO_UBmcy5D4fR3A",
    "title": "小秘書",
    "custom_url": "@小秘書007",
    "published_at": "2026-11-25T13:34:57.778674Z",
    "subscriber_count": 0,
    "hidden_subscriber_count": false,
    "view_count": 0,
    "video_count": 0,
    "privacy_status": "public",
    "is_linked": true,
    "made_for_kids": null,
    "long_uploads_status": "eligible"
  },
  "ypp_probe": {
    "status": "likely_not_ypp_or_no_access",
    "reason": "HttpError: <HttpError 401 when requesting https://youtubeanalytics.googleapis.com/v2/reports?ids=channel%3D%3DMINE&startDate=2026-11-02&endDate=2026-11-30&metrics=estimatedRevenue%2CestimatedAdRevenue%2CmonetizedPlaybacks&alt=json returned \"Insufficient permission to access this report.\". Details: \"",
    "estimated_revenue_usd": null,
    "window_days": 28
  },
  "ypp_gate": {
    "classic_or_shorts_subs_threshold": 1000,
    "shorts_views_90d_threshold": 10000000,
    "subscriber_count": 0,
    "subs_gap": 1000,
    "note": "門檻以 YouTube 當時官方為準；本工人不代替 Studio 申請狀態"
  },
  "audience": {
    "ok": true,
    "window_days": 28,
    "start": "2026-11-02",
    "end": "2026-11-30",
    "countries": [],
    "age_groups": [
      {
        "code": "age13-17",
        "label": "13–17 歲",
        "pct": 0.0
      },
      {
        "code": "age18-24",
        "label": "18–24 歲",
        "pct": 0.0
      },
      {
        "code": "age25-34",
        "label": "25–34 歲",
        "pct": 0.0
      },
      {
        "code": "age35-44",
        "label": "35–44 歲",
        "pct": 0.0
      },
      {
        "code": "age45-54",
        "label": "45–54 歲",
        "pct": 0.0
      },
      {
        "code": "age55-64",
        "label": "55–64 歲",
        "pct": 0.0
      },
      {
        "code": "age65-",
        "label": "65 歲以上",
        "pct": 0.0
      }
    ],
    "genders": [
      {
        "code": "female",
        "label": "女性",
        "pct": 0.0
      },
      {
        "code": "male",
        "label": "男性",
        "pct": 0.0
      },
      {
        "code": "userSpecified",
        "label": "由使用者指定",
        "pct": 0.0
      }
    ],
    "country_views_total": 0,
    "country_views_attributed": 0,
    "devices": [],
    "traffic": [],
    "subscribed_error": "HttpError: <HttpError 500 when requesting https://youtubeanalytics.googleapis.com/v2/reports?ids=channel%3D%3DMINE&startDate=2026-11-02&endDate=2026-11-30&metrics=views&dimensions=subscribedStatus&maxResults=25&sort=-views&alt=json returned \"An internal error has occurred.\". Details: \"[{'message': '",
    "subscribed": []
  }
}
```

</details>


---

## 郵件名單（DB｜會變動｜只改庫）

正本：`runs/OPS_CATALOG.json` → `roles`／`mail_lists`。改法：`python3 ops/flash_manifest.py --mail-list --role client --add a@b.com`

- **client**（客戶快覽）：（空）
- **investor**（投資人快覽）：（空）
- **admin**（管理者報表／上載通知）：（空）


---

## 文件指針

- **automation_pipeline**：`ops/system/docs/AUTOMATION_PIPELINE.md`
- **banned_words**：`ops/system/docs/BANNED_WORDS.md`
- **command_menu**：`ops/COMMAND_MENU.md`
- **content_direction**：`docs/CONTENT_DIRECTION.md`
- **handoff**：`runs/HANDOFF.md`
- **host_and_global**：`docs/HOST_AND_GLOBAL.md`
- **human_panorama**：`reports/PROJECT_RESOURCES.md`
- **machine_db**：`ops/template/WEEK/WEEK_CATALOG.json`
- **openart_toolchain**：`ops/assets/portraits/OPENART_TOOLCHAIN.md`
- **ops_catalog**：`runs/OPS_CATALOG.json`
- **portraits_index**：`ops/assets/portraits/INDEX.md`
- **product_sheet**：`docs/PRODUCT_SHEET.md`
- **rd_catalog**：`runs/RD_CATALOG.json`
- **rules_canon**：`docs/RULES_CANON.md`
- **week_catalog**：`ops/template/WEEK/WEEK_CATALOG.json`

---

## 機器讀寫

影片工序只認 `ops/template/WEEK/WEEK_CATALOG.json`；匯報只認 `ops/template/WEEK/WEEK_CATALOG.json`（分軌｜禁混 queue）。本 MD 給人掃讀；產線 `reports/PIPELINE_STATUS.html`｜生命週期 `ops/template/WEEK/reports/LIFECYCLE.html`；產品管理已撤。重跑管家會覆寫。

## 報表（口令刷新）

| 口令 | 檔 |
|------|-----|
| 影片產品｜產線 | `reports/PIPELINE_STATUS.html` |
| 影片列表（O25） | `ops/template/WEEK/reports/LIFECYCLE.html` |
| 市場研究｜YT 成效 | `reports/MARKET_YT_PERFORMANCE.html` |
| 市場研究｜頻道洞察 | `reports/MARKET_YT_INSIGHTS.html` |
