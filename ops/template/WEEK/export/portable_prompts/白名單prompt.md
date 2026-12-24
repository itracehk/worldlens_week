<!-- 正本：ops/template/WEEK/prompts/白名單prompt.md｜白名單｜2026-11-29 -->
# 白名單

**JSON 正本：** `ops/template/WEEK/TOP10_PERSON_ALLOW.json`（`PUBLIC_VIEWS_BY_PERSON` 按人總 views **前十**；換人＝管家同步後**人手**改 JSON，**禁** Agent 每輪重算）。

**top10 白名單（硬｜2026-11-29｜防降格燒錢）：** `flash_topic_register`／K01／auto 的 **`portrait.library_slug` 必在** 白名單；**不在＝禁 register、SKIP**（旁註「不在 top10 白名單」）。**例外：** 本則 **`降權實驗`**｜`FORCE_PERSON`｜**熱搜突發庫外**（仍須人點名；見 `選題prompt.md`）。

- **auto 只可鎖：** **白名單內**＋過 **auto 頭牌門檻**＋**⑥創辦人狠**＋當日 **一級刀**；**禁**用「同人曾有 public」替非白名單開後門。
- 無可鎖＋無 ≈72h 新刀 → **SKIP／失敗停**（禁降頻硬塞冷門填槽）。
- 冷門→仍燒 token／OpenArt／TTS／上載＝**白燒錢**（血樣＝2026-11-22 Women×5 零觀看）。
- **人工「快訊選題」：** **先白名單**→再 **①–④⑥**＋五點刀軸；非白名單或 **`⑥降權`／管家型 CEO** → **不列、不 K01**。候選 **寧可 0～3 題，禁湊滿 5 槽**。
- **降權實驗（須人點名）：** `快訊選題｜降權實驗一題` → 至多 **1** slug；**禁 ★1／#1 建議**。

- **工人校驗：** `topic_auto_gate.py` 驗 `library_slug`∈白名單；選題規則見 `選題prompt.md`。