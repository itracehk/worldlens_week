# Token／可訪問圈（本 OUT 正本｜2026-11-18）

本檔為本 OUT 的 token／可訪問圈正本（不依賴目錄外規則檔）。

## Token 硬習慣

1. 新主題開新 chat；勿同一對話串無關廣掃。
2. 單檔 **>1MB** 不讀、不貼、不整檔 ingest；先壓成小 CSV／摘要。
3. 廣掃一次做完 → 落 `runs/` 小摘要 → **換 chat** 續做。
4. 已有 `runs/` 摘要時優先讀摘要，勿重掃源檔。
5. **自動選題（硬｜2026-11-18）：** 每輪只鎖 1 題 → 寫候選／HANDOFF → **立刻結束本 chat**；禁同 chat 續寫稿／產片。  
   **例外：** 用戶本則下令「選題」／「跑選題」→ **不適用**選完即停；同 chat 可續。

**專案 hooks（本 OUT，隨包）：** `.cursor/hooks.json`

| 事件 | 作用 |
|------|------|
| `beforeReadFile` → `block-large-read.py` | 擋 >1MB／Mail／`export.xml`｜`export.zip` |
| `postToolUse` Write → `remind-new-chat-after-runs.py` | 寫入 `runs/` 後注入「請開新 chat」 |

## 可訪問數據圈（物理目錄）

| 允許 | 說明 |
|------|------|
| 本 OUT `accessible/**` | **數據唯一落點**（單檔 ≤1MB） |
| 本 OUT `rules/`／`.cursor/rules`／README／HANDOFF | 店規與交接 |
| 本 OUT `runs/**` 小摘要／REPORT／SUMMARY／CSV | 優先讀 |
| 本 OUT Mini「製片」產線 | MBP「文稿過」→「備資源」掛隊後由 Mini 連跑；本機僅除錯／明示（見 `prod-auto-gate.mdc`） |

圈外（禁自動當輸入）：本機 Mail 庫、未壓過的大 export、其他項目 OUT、本 OUT `accessible/` 以外的任意數據路徑。

## 底層邏輯／構思／chatlogs（硬｜2026-12-24｜絕禁外傳）

| 禁區 | 說明 |
|------|------|
| `chatlogs/`、`thinkings/`、`notes/` | 對話紀錄、策略構思、筆記；**只存本機 OUT** |
| `runs/HANDOFF.md`、`runs/RETRAIN.md`、`runs/SESSION_*.md` | 交接、復訓、長問答 — **禁 G02 push** |
| `docs/` | 內規正本（多為 symlink）；禁上 GitHub |

**G02推工作區** 只許程式、工序設定、公開規則鏡像；`flash_g02_workspace.py` 暫存撞禁區會 `reset` 拒 push。Agent **禁**把上述內容貼進 issue／PR 描述／對外聊天。

**整庫 Mail 一律擋**（禁 Read／Grep／直接開 `.emlx`／`.mbox`）。

**項目外路徑（硬｜2026-11-18）：** 無本則**明確許可**（點名路徑或口令「准搜盤／准拷 secrets」）→ **禁止**搜索／列目錄／讀／拷貝**本 OUT 根以外**任何檔（含父層 `AI_jobs*`、其他 Dropbox 樹、`mdfind` 全域、`/Volumes/*` 外掛／旅行碟、其他專案 OUT）。缺 `ops/secrets/` → 只報告缺檔＋請人放入；**禁止**自行掃機找金鑰。

## 須人工審核才可跑

掃庫／廣掃／Mail／Health／history 大 export、不明大口徑讀盤腳本、**搜項目外／外掛碟** → 須本 chat 明確批准。

**粗活≠AI 逐步幹（硬）：** 掃目錄／郵件／廣掃＝粗活；不可隨便叫 AI 做。要做＝先寫好 worker／腳本再跑，以免燒 tokens。AI 角色見 `docs/PRODUCT_SHEET.md`。

**不算閘門：** Shorts 產線（TTS／包裝／出片／preflight／上載口令），見 `prod-auto-gate.mdc`。
