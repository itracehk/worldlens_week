<!-- 正本：ops/template/WEEK/PROMPT.md｜快訊門牌｜2026-11-29 -->
# 快訊產品門牌

你做「快訊」（產品代號 **快訊**｜Shorts＜120s）。
本檔＝**選題＋寫稿＋出產**門牌索引（分檔正本＝`prompts/`）（2026-11-22｜一產品一文件包｜`ops/template/WEEK/`｜門牌 `PROMPT.md`｜與匯報完全獨立）。
**禁**當匯報正本；匯報只認 `ops/template/WEEK/PROMPT.txt`。

**硬｜分檔編輯：** 只改 `prompts/*prompt.md`；**禁** chat 內當第二正本。  
**組裝全文：** `python3 ops/template/WEEK/flash_prompt_io.py --print`  
**單檔：** `flash_prompt_io.py --stage topic`（id 見 `PROMPT_MANIFEST.json`）  
**可攜產製（不依賴 Cursor）：** 見 `prompts/快訊產製可攜說明.md`；匯出 `flash_prompt_io.py --export-dir ops/template/WEEK/export/portable_prompts`

## 語意分檔

| 分檔 | 用途 | 口令／階 |
|---|---|---|
| `prompts/快訊產品通路prompt.md` | ①–⑩ 共通｜產品ID／隊列 |
| `prompts/AI模型特殊指令prompt.md` | Composer Standard |
| `prompts/白名單prompt.md` | K01 硬閘 |
| `prompts/選題prompt.md` | 快訊選題 K01 |
| `prompts/選題過prompt.md` | 快訊選題過 K02 |
| `prompts/寫文稿prompt.md` | 快訊寫文稿 K03 |
| `prompts/禁詞prompt.md` | 掛 `BANNED_WORDS.md` |
| `prompts/文稿過prompt.md` | 快訊文稿過 K04 |
| `prompts/備公開資源prompt.md` | 快訊備公開資源 K05 |
| `prompts/AI頭像製作prompt.md` | 快訊備自製資源 K06 |
| `prompts/讀音分割prompt.md` | M01 前｜`tts_chunks` |
| `prompts/錄音prompt.md` | 快訊錄音 M01 |
| `prompts/short畫面佈局prompt.md` | 快訊錄像 M10 |
| `prompts/歌詞prompt.md` | ASS／字幕 |
| `prompts/成片過prompt.md` | 快訊成片過 K07 |
| `prompts/short封面佈局prompt.md` | 快訊上封面 M03 |
| `prompts/發佈prompt.md` | 快訊發佈 M02 |
| `prompts/清單營運prompt.md` | M04–M07／通知 |


詳 `docs/PRODUCT_SHEET.md`「快訊產品（O25）」｜列表正本 `ops/template/WEEK/reports/LIFECYCLE.html`。
