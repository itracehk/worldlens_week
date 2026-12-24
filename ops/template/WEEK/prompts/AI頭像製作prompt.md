<!-- 正本：ops/template/WEEK/prompts/AI頭像製作prompt.md｜AI 頭像製作｜2026-11-29 -->
# AI 頭像製作

- **肖像庫（共用｜與產品類型無關）：** `resources/RES-NNNNNN/`（`kind=portrait`＋`library_slug`）；同人再出只重用庫頭；新人頭 OpenArt 後必 `portrait_intake`（credits／historyId→emit）。**硬：** `_PRIVATE-ARCHIVE-OUTSIDE`、`worldlens_week_PRIVATE-ARCHIVE-OUTSIDE` 及含 `PRIVATE` 外置樹 **絕對禁** commit／push；`G02推工作區` 會拒絕暫存。

**【3b｜快訊備自製資源 K06｜花錢】**
- **資源大臣｜花錢：** OpenArt credits（新人頭）；**免費：** SMTP（入隊產品信）
- **新人頭：** OpenArt → 必 `portrait_intake`（credits→emit）；庫重用＝K06 只記免費 smtp
- **入隊：** `flash_prepare_custom` ＝ gate → `intake_enqueue`；收尾 **必** `resource_register`（工人內建）
- **AI 燒腦段必報：** 選題鎖題／寫文稿收尾 → `ai_stage_emit --stage topic|narration`（禁只寫檔不報）
- **禁**匯報備資源／`week_*`／寫入 `WEEK_CATALOG`

**當天 Google／熱搜突發新人（庫／肖像庫皆無｜硬｜2026-11-23）：**  
≠ 冷門硬塞。有熱搜／頭條突發、但 `portraits`＋FLASH 皆無此人時：
1. **auto／cron：禁自動鎖**（未過頭牌門檻＝冷門；禁 SDK 自己擴庫燒 OpenArt）。  
2. **放行（須人點名，二選一）：**  
   - **A｜快訊選題**→標 `熱搜突發｜庫外｜來源＝Google/熱搜/頭條＜一句＞`＋鎖喉＋新刀 →「快訊選題過」→寫稿→備資源（缺頭＝OpenArt **1** 張→必 `portrait_intake`）。  
   - **B｜** `快訊全自動一次｜本機/MINI`＋`FORCE_PERSON=中文名 原文`（無合格新刀→失敗停；禁換臉）。  
3. **上限：** 熱搜突發庫外 **≤1／台北日**（與「人工庫外每週≤1」分開計；當日已用熱搜名額→再來只做**庫內、已過頭牌門檻**者）。  
4. **禁：** 無來源句、純「好像有人在搜」、為打散硬塞臉生科普。

- **OpenArt 鏈：** `ops/assets/portraits/OPENART_TOOLCHAIN.md`
