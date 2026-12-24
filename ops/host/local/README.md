# 本機身分槽（按 hostname）

每台機器一個子目錄（例 `MBP2016.local`），存放：

- `host_id`｜`host_token`｜`host_nickname`｜`host_remote.json`

**禁** `~/.worldlens`。Fleet 正本＝`runs/HOST_CATALOG.json`；SSH／IP 以庫內 `host-detail.remote` 為準。