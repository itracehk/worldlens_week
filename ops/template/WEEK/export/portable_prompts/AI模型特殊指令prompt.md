<!-- 正本：ops/template/WEEK/prompts/AI模型特殊指令prompt.md｜AI 模型特殊指令｜2026-11-29 -->
# AI 模型特殊指令

**Cursor／SDK 選模（硬）**

- **模型（硬｜與 SDK 一致）：** 無頭＝`composer-2.5`＋**`fast=false`（Standard）**（`flash_auto_topic_agent`；裸 `composer-2.5`＝API 預設 Fast）。MBP 口令「快訊選題／快訊寫文稿」＝Cursor **Composer 2.5 Standard（Fast 關）**；**禁 Auto**（與產線鎖模不一致＝漂）

- **驗證：** `ops/cron/verify_composer_standard.sh`（log `START` 須含 `fast=off`）。
- **正本規則：** `.cursor/rules/no-ai-model-fast-default.mdc`。
