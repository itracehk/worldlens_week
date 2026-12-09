# WEEK 工人｜單工單義（硬）

一腳本＝一件事。**禁**順手代跑下游工人（見 `.cursor/rules/worker-do-complete-no-self-gate.mdc`）。

## 脫離系統（硬）

- **正本**＝`goods/week/<slug>/`（或 `--run` 指到的集目錄）；**無庫亦可跑**。
- **預設**：工人只讀寫碟上檔；**不**寫 `WEEK_CATALOG`、不 refresh lifecycle。
- **可選同步**（O25／管家）：`WORLDLENS_WORKER_SYNC_SYSTEM=1` 或匯入 `--sync-catalog`。
- 實作：`ops/template/WEEK/worker_standalone.py`（與 `WORLDLENS_DB_STRICT` 正交）。

| 工人 | 脫庫 |
|------|------|
| `flash_shot_pieces` | 是（`--slug` → goods 路徑） |
| `flash_storyboard_split` | 是（`--run goods/week/<slug>`） |
| `flash_storyboard_openart --doc` | 是 |
| `flash_external_ai_import` | 預設是；`--sync-catalog` 才掛庫 |
| `flash_week_full_unpack` | 拆檔是；`--import` 跟匯入規則 |

## 外 AI → 分鏡製圖（A2 正路）

| 順序 | 工人 | 只做 |
|------|------|------|
| 1 | `flash_week_full_unpack.py` | WEEK_FULL 總包 → `out_source` 分檔（可選 `--import` 僅呼叫匯入） |
| 2 | `flash_external_ai_import.py --dir …` | staging → `goods/week/<slug>/` 正本；archive；A2 時挪衝突 `out_source/shot_pieces` |
| 3 | `flash_shot_pieces.py --export` | `deliver/storyboard_memo_v14.md`＋`compose.v1.json` → `deliver/shot_pieces/shot_NN/` |
| 4 | `flash_storyboard_split.py --run goods/week/<slug>` | 寫每鏡 `openart.md`（＋ batches 旁路） |
| 5 | `flash_storyboard_openart.py --doc …/shot_NN/openart.md` | **一檔一鏡** plate（禁代跑 split） |

**件包路徑：** 步 2 只 copy 件 → 步 3 改 `--assemble`（組整檔 memo+compose），再步 4。

**匯入收尾（仍屬匯入工人）：** 匯入 topic／narration 時 `ai_stage_emit`；標題類檔 `flash_run_readme`；每次 `flash_lifecycle_print` 刷新列表。≠ 分鏡拆鏡。

## 其它常用（各一義）

| 工人 | 只做 |
|------|------|
| `cron/flash_vertex_storyboard.py` | **P05**｜Vertex｜**只**寫整檔 memo＋compose（A2） |
| `cron/flash_auto_storyboard_once.sh` | **P05**｜Cursor SDK 靜默｜整檔 memo＋compose（`FLASH_STAGE=storyboard`） |
| `cron/flash_plates_run.py` | **L38** 分派｜`stages.plates`＝openart／vertex（write_ai.config） |
| `cron/flash_vertex_plates.py` | **L38**｜Vertex 產 `plate_layout.v1.json` → Pillow 渲 `plate.png`（`--shot N` 逐鏡） |
| `flash_storyboard_openart.py --doc` | **L38**｜OpenArt 一檔一鏡 plate（plates→openart 時由 flash_plates_run 呼叫） |
| `week_plate_layout.py` | layout JSON → `plate.png`（可 `--demo`｜Maker「只重渲」｜僅 Vertex layout 路） |
| `flash_write_ai_run.py --stage storyboard` | **P05** 分派寫整檔（cursor_sdk／vertex）；加 `--export` 才連做 L36 |
| `flash_shot_pieces.py --export` | **L36 拆鏡**｜整檔 → `shot_pieces/shot_NN/{memo,compose,…}` |
| `flash_shot_pieces.py --assemble` | **L37 組整檔**｜`shot_pieces/` → 整檔 memo+compose |
| `flash_shot_pieces.py --check` | 對照講稿 chunk，不寫檔 |
| `flash_manual_ai_bundle.py` | 產外 AI 貼文 bundle，不寫 goods |

標竿集結構：`goods/week/2026-12-02_celeb-slot-host-f27b4d/`。