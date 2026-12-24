# 完整復現｜導入清單

## 已含（可直接跑產線邏輯）

- 全部 `ops/*.py`、`run_episode.sh`、prompt、`AUTOMATION_PIPELINE.md`
- `ops/assets/`（channel／portraits／icons／保詞）
- `docs/`（地圖見 `docs/README.md`）、`.cursor/rules/`、`rules/`、`MIGRATE_README.txt`
- `runs/`：講稿／標題／縮圖等文字與圖；**無**成片／TTS 音檔（需本機重產）
- `requirements.txt`
- 路徑／Cursor／外平台邊界說明：`00_START_HERE.md`

## 你必須另補

| 項目 | 做法 |
|------|------|
| YouTube OAuth | `ops/secrets/client_secret.json`＋依 `YOUTUBE_AUTH.md` 產 token |
| ffmpeg | 本機安裝 |
| 成片／mp3 | 對要重發的集再跑 `run_episode.sh`（或自原 OUT 另拷大檔） |

## 路徑與 Cursor

- 一律 **OUT 相對路徑**；規則／交接禁寫本機絕對路徑。  
- 本地復現＝**Open Folder** 打開本包解壓後的根；不必 Agents「New Project」。  

## 外平台邊界（摘要）

- 可：選題／講稿／標題（貼 `PROMPT_PORTABLE`＋寫稿用 `PROMPT_FLASH.txt`）  
- 不可：宣稱已上傳、代替本機 TTS／出片／上載、叫用戶貼金鑰  
- 完整頻道效果＝本機 OUT，不是單靠 ChatGPT／Gemini／Claude

## 若頻道／品牌要改名

改 `ops/PROMPT_PORTABLE.md`、`ops/PROMPT_FLASH.txt`；Studio 頭像／浮水印在 `ops/assets/channel/`。規則層不綁定固定英文代號。
