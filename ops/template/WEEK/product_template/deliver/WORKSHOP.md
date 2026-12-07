# 製片 workshop｜LIFECYCLE 正路（對齊 f27b4d 模型）

開頁：`LIFECYCLE.html?workshop=<產品ID>`（與列表「製片workshop」同頁）。

## 工序順序（勿跳步）

1. **①劇本・分鏡**  
   - 正路：`deliver/shot_pieces/shot_NN/` 四件（`memo.md`／`compose.json`／`res.md`／`narration.txt`）  
   - 外 AI：`out_source/shot_pieces/` → `flash_external_ai_import --dir goods/week/<slug>/out_source`（會 `--assemble`）  
   - 整檔：`python3 ops/template/WEEK/flash_shot_pieces.py --slug <id> --assemble`  
   - 產出：`deliver/storyboard_memo_v14.md`＋`storyboard_compose.v1.json`（workshop ③ 必須）

2. **②頭像・疊圖**  
   - K05 庫資源 → `assets/storyboard_refs/`  
   - K06 OpenArt → `assets/portrait.jpg`

3. **③逐鏡**（每鏡自洽電影）  
   - `openart.md` → `plate.png`  
   - 旁白 → `audio.mp3`  
   - CapCut → `movie.mp4`（含本鏡音＋字）  
   - `title.txt`／`desc.txt`（Studio 標題／說明）

4. **④批次**（可選）  
   - `week_shot_audio_worker --render-shots`  
   - `week_capcut_worker --render-shots`

5. **⑤併軌**  
   - `week_capcut_worker --merge-shots` → `deliver/yt_upload.mp4`（各鏡 `movie.mp4` concat）  
   - 試聽：`--merge-shots` 於口播工人（非 YT 主路）

K00 clone 後若已有 `shot_pieces`，scaffold 會自動 `--assemble` 以亮 workshop ③ 鏈。