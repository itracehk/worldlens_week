<!-- 正本：ops/template/WEEK/prompts/禁詞prompt.md｜禁詞｜2026-12-01 -->
# 禁詞

**唯一詞表正本（硬）：** `ops/system/docs/BANNED_WORDS.md`（寫稿／標題／說明／口播只認此檔；改詞先改詞表）。

**匯報內容規格對齊：** `ops/template/WEEK/export/migration_prompts/P03_禁詞與口播禁忌.md`（`flash_week_spec_sync.py` 鏡像；**不**覆寫本檔；衝突以 **BANNED_WORDS** 為準）。

**本產品掛點摘要：**
- 口播禁套話、收尾、問句 → §E；IR／法庭堆砌 → §F；收束 → §G
- Studio【標題】、封面大標 Neg → §D；說明欄禁外洩產線話術 → §I
- 標題圈「一週」禁、內文不禁 → §H；【標題】**禁** `匯報`／`快訊`／`國際視野` 等欄目名（說明 hashtag 同禁，見 `發佈prompt.md`）

**寫稿時：** 掃 §A–B 野味底牌（禁唸成品）；§E 開場／收尾；**§J 新聞腔（絕對禁）**；寫完對照 §F–G。【標題】工人另掃 §J。

**分檔：** 敘事結構＝`寫文稿prompt.md`；〔〕專名與字幕 → `歌詞prompt.md`；TTS 切段 → `讀音分割prompt.md`。