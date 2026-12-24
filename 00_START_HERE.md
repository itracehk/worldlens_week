# 國際視野｜完整復現包（2026-11-18）

與現行 OUT **同構**：`docs/`／`ops/`（含產片腳本＋資產）／`runs/`（無影音）／`.cursor/rules/`／`rules/`。

**刻意不含：** `ops/secrets/` 憑證、`*.mp4`／`*.mp3`、巢狀 `exports/`。

## 路徑原則

- 產線以**本 OUT 根**的相對路徑運作；可放任意磁碟／雲端同步資料夾。  
- 規則與交接**禁止**寫本機絕對路徑。  
- 項目切換＝你自己 **Open Folder** 換工作區。

## Cursor 怎麼用（本地）

1. 解壓／rsync 本包到目標目錄（見 `IMPORT.md`）  
2. **File → Open Folder** → 選該目錄當工作區根（Agent／終端／`.cursor/rules` 都相對此根）  
3. `pip3 install --user -r requirements.txt`；系統需 `python3`、`ffmpeg`  
4. 依 `ops/YOUTUBE_AUTH.md` 放入 `ops/secrets/client_secret.json` 並授權  
5. 口令：MBP「選題」→「選題過」→「寫文稿」→「文稿過」→「備資源」；Mini「製片」＋「上載」  
6. 規則入口：`docs/RULES_CANON.md`；`docs/` 各檔角色：`docs/README.md`

### 「New Project」是什麼

| 動作 | 用途 |
|------|------|
| **Open Folder** | 本地已有本包／OUT → **用這個**；不必先 New Project |
| 歡迎畫面新建／開資料夾 | 多半只是建空夾或開路徑的捷徑 |
| Agents Window **New Project** | **雲端**多 Agent 協作專案，**不是**本地復現本 OUT 的必要步驟 |

## 其他 AI 平台能否重現？

**不能整項目一比一。** 外平台只能當寫手；片與上架必須本機。

| 外平台可做 | 必須本機（本包＋Cursor／腳本） |
|------------|--------------------------------|
| 選題、查證、講稿、標題／說明 | TTS、豎片、封面合成、YouTube 上載／preflight |
| 貼 `ops/PROMPT_PORTABLE.md` 對齊調性 | `run_episode.sh`、資產路徑、secrets |

流程：外平台可代寫 → 交回本機「文稿過」→「備資源」→ Mini「製片」。  
免費／可能訓練平台勿貼完整底牌；可信本機專案才放全文（細節見 `ops/PROMPT_PORTABLE.md`）。

## 導入指令（可選）

```bash
DEST=./path/to/dest_out   # 任意相對或本機目標；勿寫進規則檔
mkdir -p "$DEST"
rsync -a ./ "$DEST/" --exclude '00_START_HERE.md' --exclude 'IMPORT.md'
```

詳見 **`IMPORT.md`**。
