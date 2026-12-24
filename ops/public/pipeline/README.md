# 產線戶外閱讀（Dropbox 分享）

- **硬｜2026-11-24**：**Cloudflare Pages 已取消**；戶外與以前 Pages 同用途 → **Dropbox 分享連結**開 HTML。
- **對內全量（PjM 信／本機）**：`ops/PIPELINE_STATUS.html`
- **對外精簡（可分享）**：`ops/PIPELINE_STATUS.public.html`（禁燃料／Cursor／OpenArt cr／庫 slug／crontab 細項）
- **做法**：在 Dropbox 對上列檔 **建立分享連結** → 貼信／TG／書籤（HTML 會隨產線刷新同步）
- **本目錄** `ops/public/pipeline/<token>/`：僅本機鏡像／封存；**勿** wrangler deploy
- 工人：`ops/system/pipeline_status_publish.py`（只寫本機｜`PAGES_RETIRED` 禁 deploy）
- `pipeline_status_publish_cmd`／`cloudflare_api_token`：**已停用**｜可刪 secrets