<!-- 正本：ops/template/WEEK/prompts/白名單prompt.md｜廢 TOP10｜2026-12-04｜豪門宮鬥軸 -->
# 主角門檻（廢 top10 JSON 硬閘）

**廢（2026-12-04）：** `TOP10_PERSON_ALLOW.json` **不再**當選題硬閘；檔可留作歷史參考，**禁**「不在名單＝SKIP」。

**聽眾正本：** **八卦中產**（見 `快訊產品通路prompt.md` P00、`寫文稿prompt.md`）。

## 審美疲勞（硬）

- **`TOPIC_PERSON_DEPRIORITIZE.json`**：疲勞人名（含黃仁勳）＋ **`topic_axes_not_daily`**（AI 算力等非每日軸）→ auto **SKIP**；例外 **LOCK／點名**。

## 題材硬軸（硬）

- **優先：** **帝王／豪門家族宮鬥戲**——繼承凍結、五子席、信託、親屬卡位、表面體面底下的防兒防女算計；須 **階段閘**（見 `選題prompt.md`）。
- **次選：** 其他頂級大亨 **階段性結果**（仍須 ①–④⑥＋可掛肖像）；**禁**冷門臉、禁投機吸血鬼主鉤（見 `topic_auto_gate` 弱題規則）。

## register／K01／auto 共通

- **`portrait.library_slug`：** 須 **真實可掛庫**＋**④已有肖像**（或本輪 OpenArt 補頭）；**禁**空 slug／臆造人。
- **auto 可鎖：** 過 **①–④⑥**＋階段閘＋近 **72h** 可驗證新事實（見 `選題prompt.md`）；無合格階段 → **SKIP／失敗停**（禁硬塞填槽）。
- **人工選題：** 候選 **寧可 0～3，禁湊滿 5 槽**。
- **降權實驗（須人點名）：** 管家型 CEO 等 **至多 1** 題；禁 ★1／#1 建議。

## 工人

- `topic_auto_gate.py`：校 **gate_check**、投機主鉤、**vs public**；**不**再校 top10。
- 選題全文：`選題prompt.md`。