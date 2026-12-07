# 影片產品樹模板（K00｜開產品）

來源：`goods/week/2026-12-02_celeb-slot-host-f27b4d/`（promote 2026-12-05）

占位符：`{{PRODUCT_ID}}`｜`{{STUDIO_TITLE}}`｜`{{LIBRARY_SLUG}}`｜`{{WORK_ORDER}}`｜`{{SUBJECT}}`｜`{{SUBJECT_EN}}`
模板禁真人名；不含實例 mp4／png（一鏡一電影文字模型在 `deliver/shot_pieces/shot_01/`）。

**製片模型（硬）：** 一鏡＝一支自洽電影｜`shot_NN/{narration,memo,compose,res,openart}` → `movie.mp4` → 串接 `yt_upload.mp4`。

**LIFECYCLE workshop：** 見 `deliver/WORKSHOP.md`（對齊 `?workshop=2026-12-02_celeb-slot-host-f27b4d` 按鈕鏈）。

工人：`flash_product_scaffold.py`｜K00＝完整 clone（有 `shot_pieces` 時自動 assemble 整檔 compose）
