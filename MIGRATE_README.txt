完整復現包遷移說明｜2026-11-18

產線與規則在本 OUT 根；不含金鑰貼 chat。成片／mp3 可很大，本包刻意不含影音。

【路徑】腳本以 OUT **相對路徑**運作；可放任意磁碟／雲端同步資料夾。
勿在規則或腳本硬綁本機絕對路徑。

【Cursor】File → Open Folder 打開本 OUT 根即可。
Agents Window「New Project」＝雲端多 Agent，非本地復現必要步驟。

【外平台】只能選題／講稿／標題（見 ops/PROMPT_PORTABLE.md）；
TTS／豎片／上載必須本機。免費平台勿貼完整底牌。

現行入口：
- 規則索引：docs/RULES_CANON.md（禁讀 ops/archive/ 當現行）
- docs 角色地圖：docs/README.md（產品／費用＝非硬規）
- 口令：MBP「選題」→「選題過」→「寫文稿」→「文稿過」→「備資源」；Mini「製片」＋「上載」
            「上載」→ ops/run_episode.sh runs/<slug> --upload-only（預設 public）
- 舊名 ops/run_private_episode.sh＝wrapper → run_episode.sh
- 導入細節：00_START_HERE.md、IMPORT.md

刻意不外傳：ops/secrets/ 憑證、成片大檔。

新電腦／新項目：
1. 解壓本包到目標目錄 → Cursor Open Folder
2. python3、ffmpeg；pip3 install --user -r requirements.txt
3. 授權一次：ops/YOUTUBE_AUTH.md
4. 上載預設 public；防重發靠 preflight（本機 video_id＋線上同 ID／同標題）
5. 專案 hooks 已在 .cursor/hooks/；其餘全域（User Rules／secrets）：見 docs/HOST_AND_GLOBAL.md

另見 docs/RULES_CANON.md §A3 與 docs/HOST_AND_GLOBAL.md。
