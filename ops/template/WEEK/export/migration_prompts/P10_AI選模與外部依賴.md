# PROMPT｜快訊｜P10 AI 選模與外部依賴

## AI 寫作選模（選題／寫稿）

| 項 | 規格 |
|---|---|
| 用途 | 選題掃新聞、寫 narration（燒 token 段） |
| 模型族 | **Composer 2.5** 或等效長文推理模型 |
| 變體 | **Standard（關 Fast）**｜裸用預設 Fast＝品質／計費漂移 |
| 禁 | **Auto** 自動選模當產線預設；禁與鎖模不一致 |

無 Cursor 環境：用你方**最強非快速檔**鎖同一模型 ID；選題與寫稿**同模**。

## 外部服務依賴（按工序）

| 依賴 | 工序 | 必選／選配 | 備註 |
|---|---|---|---|
| **新聞／搜尋 API** | K01 選題 | 必（人或 AI） | 核對近 7 日公開事實；禁臆造 |
| **TTS**（曉伊類 Neural 中文女聲） | M01 | 必 | 免費 Edge 類或付費語音 API |
| **ffmpeg** | M10 | 必 | 豎片合成、歌詞燒錄、時軸 |
| **YouTube Data API** | M02 | 必 | 上片＋改 meta；預設 **public** |
| **肖像庫／檔案儲存** | K05–K06 | 必 | 重用頭像；新人 0–1 張 |
| **AI 圖像生成** | K06 | 選配 | 僅庫外缺頭；**禁**同人重燒 |
| **Wiki／Commons** | K05 | 選配 $0 | 品牌／參考圖 |

## 產物契約（路徑可改，語義勿變）

```
<slug>/
  audio/narration_v2_hormone.txt
  audio/*.mp3
  assets/portrait.jpg（或庫引用）
  deliver/yt_upload_vertical.mp4
  deliver/thumb.jpg
  deliver/yt_title_desc.txt
  .narration_pass   # K04 閘標記（概念）
  .publish_pass     # K07 閘標記（概念）
```

## 隊列與索引（概念）

|  artifact | 用途 |
|---|---|
| 產品目錄 `items[slug]` | 題載、lifecycle、`video_id`、privacy |
| 製片隊列 | K06 後入隊→M01→M10 |
| 發布隊列 | K07 後才可 M02 |
| 上載索引 | slug↔YouTube `video_id` 對帳 |

## 通知（選配）

public 上載 OK → PM 簡卡；可選 email／TG。**禁**繞過單一發信閘直 SMTP。

## 資源記帳（選配）

token、credits、API 次數宜按 slug **登記**（免費／付費分欄），供 ROI 檢視。