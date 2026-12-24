<!-- 正本：ops/template/WEEK/prompts/故事全景腦圖prompt.md｜P04｜匯報 -->
# P04｜故事全景腦圖（本機必備｜華麗版選配）

## 定義（硬）

- **全景**＝聽完整集口播後，聽眾腦裡應剩下的 **總畫面**；重點是 **邏輯聯繫**，不是多格漫畫、不是分鏡拼貼。
- **本機腦圖**（`story_panorama.v1.json`＋`story_panorama_preview.svg`）＝**必備**。
- **華麗版腦圖**（`story_panorama_fancy.png`）＝**可無**；若做，**須**與 JSON／SVG **同拓撲**（好看次要）｜門牌 `故事全景華麗版外AIprompt.md`。

## 工序順序（新集｜硬）

**講稿定稿 → P04 本機腦圖 →（選配）外 AI 華麗腦圖 → P05 分鏡 → CapCut**

分鏡應與全景節點一致；CapCut 你自己裁切／移動，產線不預設鏡頭路徑。

## CapCut 備忘（人為）

| logic_weight | CapCut 底圖（邏輯正確為首要） |
|---|---|
| 任一律 | **預設本機** `story_panorama_preview.svg`（或自匯高清 PNG）當邏輯鏡 |
| 任一律 | **華麗 png** 僅當人眼已 **逐條對過** 與 JSON 一致；否則 **不用** |
| `complex` | **禁**拿未對過的華麗圖當邏輯依據 |

花哨素材：**事後手貼小圖** 在 CapCut，不要求母圖一次畫滿。

## AI 寫入（正路｜同 K01／K03／P05）

```bash
OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/cron/flash_write_ai_run.py \
  --stage panorama --slug <slug>
```

分派＝`write_ai.config.json`（`cursor_sdk`｜`vertex`）。門牌＝`故事全景AI寫入prompt.md`。

## 本機後處理／規則草稿（選配）

```bash
OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_story_panorama.py \
  --run goods/week/<slug> --bootstrap
```

- 改關係：手改 `deliver/story_panorama.v1.json` 後 `--render-svg`
- 外 AI：同工人 `--bootstrap` 會寫 `story_panorama_fancy_prompt.md`；圖回 `deliver/story_panorama_fancy.png`
- **Google 講稿問法（選配）**：門牌 `故事全景Google講稿問法.md` → 圖／PDF／問法 txt 存 `outsource_media/`

## 路徑

| 檔 | 用途 |
|---|---|
| `deliver/story_panorama.v1.json` | 節點／邊｜`logic_weight`｜可選 `panoramas[]` 多張世界 |
| `deliver/story_panorama_preview.svg` | workshop 預覽 |
| `deliver/story_panorama_fancy_prompt.md` | 外 AI 選配 |
| `deliver/story_panorama_fancy.png` | 華麗版選配 |