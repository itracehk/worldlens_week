# 本項目 OUT

## OUT 路徑

本工作區根即 OUT。

### 禁寫死 path（硬｜本項目｜2026-11-21）

**不可以用絕對 path；不能寫死實樹／symlink 名。**  
**`OUT_ROOT`＝項目當前所在 link path**（經 symlink 進樹後的邏輯路徑：`pwd -L`，或腳本所在 OUT 根用 `pwd -L` 算出）。**禁** `pwd -P` 解成 Dropbox 實樹。

| 可 | 禁（寫死） |
|----|------------|
| 相對 OUT：`ops/`、`runs/`、`docs/` | `/Users/…`、`/Volumes/…`、任何本機實路徑 |
| `$OUT_ROOT`（＝當前 link path） | Dropbox／AI_jobs 實樹 path |
| 腳本預設：`dirname "$0"` → OUT＋`pwd -L` | 規則／口令／腳本寫死 `worldlens_prod`／`worldlens_jobs`／某 Home 名 |
| SSH Host 別名（如 `MINI_2014`） | 回覆／交接貼實路徑 |

Mini Home 可自備進樹 symlink（例 prod／dev）；**裝 cron／寫口令＝當下 `pwd -L`，不把名字寫進正本。**

頻道顯示名／口吻：`ops/PROMPT_PORTABLE.md`（改品牌只改該檔與 `ops/assets/channel/`）。禁止把專案英文代號寫死進規則。

## 何時啟用

1. 用戶用 Cursor **Open Folder** 打開本 OUT＝已選定本項目；**禁止**重掃／列項目清單  
2. 只寫本 OUT；不維護其他項目路徑或規則  
3. 不與其他項目互用進度／規則／runs  
4. Token／可訪問圈見同目錄 `TOKEN_AND_ACCESS.md`  
