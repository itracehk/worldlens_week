# 影片產品樹模板（K00｜開產品）

占位符：`{{PRODUCT_ID}}`｜`{{STUDIO_TITLE}}`｜`{{LIBRARY_SLUG}}`｜`{{WORK_ORDER}}`｜`{{SUBJECT}}`｜`{{SUBJECT_EN}}`

**模板禁則（硬）：** 禁真人名、禁舊聞範例正文、禁 Commons 實連結當預設；全文僅骨架＋「待填」。K00 clone 後由選題／寫稿／外 AI 覆寫。網搜媒體請用本集 `audio/narration_*.txt`／`shot_pieces/…/narration.txt`，**勿**用模板殘句。

**製片模型（硬）：** 一鏡＝一支自洽電影｜`shot_NN/{narration,memo,compose,res,openart}` → `movie.mp4` → 串接 `yt_upload.mp4`。

**LIFECYCLE workshop：** 見 `deliver/WORKSHOP.md`（對齊 `?workshop=2026-12-02_celeb-slot-host-f27b4d` 按鈕鏈）。

工人：`flash_product_scaffold.py`｜K00＝完整 clone（有 `shot_pieces` 時自動 assemble 整檔 compose）
