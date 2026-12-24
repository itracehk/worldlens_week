<!-- 正本｜P04｜AI 寫入 story_panorama.v1.json -->
# P04｜故事全景腦圖｜AI 寫入（硬）

## 任務

讀本集 **選題**＋**全文講稿**，產出 **聽完整集後腦內總圖** 的邏輯腦圖（人物／組織／物／關係）。  
**不是**分鏡、**不是**多格漫畫、**不是** markdown 碎字或 `library_slug` 類欄位名。

## 輸出（硬）

**只輸出一個 JSON 物件**（禁前言、禁 ``` 以外文字；若必用圍欄則僅允許 ```json … ```）。

Schema＝`worldlens.story_panorama/v1`：

```json
{
  "schema": "worldlens.story_panorama/v1",
  "title": "一句話總題（≤36 字）",
  "logic_weight": "simple",
  "summary": "聽完整集後總印象（≤120 字）",
  "nodes": [
    {"id": "core", "kind": "event", "label": "總題", "media_ref": ""}
  ],
  "edges": [
    {"from": "core", "to": "p1", "label": ""},
    {"from": "p1", "to": "p2", "label": "訴訟"},
    {"from": "p2", "to": "p3", "label": "非婚生"},
    {"from": "p1", "to": "o1", "label": "爭奪"},
    {"from": "o1", "to": "ev1", "label": "凍結"},
    {"from": "ev1", "to": "org1", "label": "開庭"}
  ],
  "panoramas": []
}
```

- **nodes**：6～10 個為佳；`id` 英數底線；`kind`＝`person|org|object|event`；`label` 繁中 **≤24 字**；`media_ref` 可空字串。  
- **edges（硬｜禁星形圖）**：表達 **節點與節點之間** 的利益／訴訟／信託／從屬；`label` 短字（≤8 字）。  
  - **至少 3 條 edge 的 from 與 to 都不是 `core`**（橫向關係網，不是每個人都只連總題）。  
  - `core` 至多 **2 條** 出邊（總題只框住局，細線在人物／物之間）。  
  - **禁**「全部 edge 都有一端是 core」的輻射圖。  
  - 目標：聽眾能看出 **誰跟誰、什麼牽制什麼**，不是標籤雲。  
- **logic_weight**：節點＞7 或關係多＝`complex`，否則 `simple`。  
- **禁** slug、studio_、gate、LOCK、英文變數名入 `label`。

## 輸入（由工人附上）

- `topic/CURRENT.md`
- `audio/narration_v2_hormone.txt`（或本集講稿正本）

## 寫檔路徑（Cursor Agent 無頭）

`goods/week/<slug>/deliver/story_panorama.v1.json`  
寫完後本機工人會 `--render-svg`（Agent **不必**畫 SVG）。