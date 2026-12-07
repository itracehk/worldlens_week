# 圖案庫（自備・零訂閱）

**結論：** 出片**禁止無意義大圖**。只要底部小圓標（激素／關鍵詞）；`scene/` 大圖一律不進成片。

## 何時用圖案庫
| 用途 | 用庫？ | 說明 |
|------|--------|------|
| **大配圖 scene** | **禁止** | 壓字、多餘、無資訊量——`make_yt_video` 硬關 |
| 應景小圖標（激素／關鍵詞） | **關** | 底部小圓標多餘（2026-11-14）；`--icons` 才開 |
| 全屏寫實插畫 | **禁止** | 無資訊量 |
| 封面圓框（人） | **要** | 大頭照：先查 **`ops/assets/portraits/` 自有庫** → wiki／Commons → 才考慮 AI；付費 OpenArt 入庫後**禁重做**（見 `portraits/INDEX.md`） |
| 封面圓框（事物） | **要** | 公開符號（羅盤、$、火箭…） |
| 封面／片頭 | 圓框＋大字關鍵字 | 見 `shorts-cover.mdc` |

## 目錄

```
ops/assets/icons/
  hormone/     # 對講稿 [DA][CO][AD][TR][DE][$$]
  keyword/     # 小圖標
  scene/       # 大配圖（640×640 PNG）← 客戶「有畫面」靠這層
```

種子：`python3 ops/seed_scene_art.py`（扁平幾何，無名人臉；主線依賴，勿移 archive）

## 對應規則（`make_yt_video.py`）
1. **大配圖：** 關鍵詞 → `scene/<stem>.png`；否則激素 → scene；再否則 `hook`
2. **小圖標：** 激素 → `hormone/`；關鍵詞 → `keyword/`；都沒有 → PIL 圓形字元

| scene 檔 | 觸發（摘要） |
|----------|----------------|
| hearing.png | 聽證／國會／質詢／調查 |
| rocket.png | 火箭／發射／SpaceX／星鏈 |
| money.png | 合約／國庫／金錢／預算 |
| tycoon.png | 馬斯克／首富 |
| tribe.png | 甲乙／站隊／選邊 |
| stage.png | 舞台／鎂光燈 |
| desire.png | 情慾／枕邊 |
| clash.png | 叫陣／復仇／衝突 |
| contract.png | 取消／清單 |
| hook.png | 預設／多巴胺開場 |
| congress.png | 備援國會意象 |

## 先前為何「沒配圖」
- `scene/` 目錄曾是空的，產線只疊底部 **112px 小圓標**，客戶看起來像純黑底＋字  
- 現已種子大配圖並接到出片（上半換圖）

## 你怎麼換圖
- 同檔名覆蓋 `scene/*.png` 即可（建議 ≥512、透明或深底）  
- **不要**未授權名人臉、新聞社照片  

```bash
python3 ops/seed_scene_art.py
python3 ops/make_yt_video.py --run runs/<slug> --vertical
```
