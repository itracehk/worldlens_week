# 項目資源全景（給人看｜打開即知｜不必問 AI）

> 機器 DB：`ops/template/WEEK/WEEK_CATALOG.json` ｜ 更新：`2026-12-10T08:42:33Z` ｜ 管家：`ops/catalog_steward.py`

## 怎麼用

- **代辦／卡在哪** → 最上「代辦」＋「卡點／阻塞」（讀 DB，不必問 AI）
- **找大頭照／來源／OpenArt id** → 下面「大頭庫」
- **找某集片子／Studio 狀態** → 「各集片子」（flash）
- **頻道圖／浮水印** → 「頻道資產」
- **規則正本** → 「文件指針」
- 口令 **讀本地報表**＝只讀本檔＋註「本輪未跑同步線上數據｜檔戳＝…」；要刷新說 **同步線上數據**（管家｜含flash＋匯報）；產線＝`reports/PIPELINE_STATUS.html`｜生命週期＝`ops/template/WEEK/reports/LIFECYCLE.html`

---

## 代辦（一眼｜不必問 AI）

1. queue 空 → **MBP 選題**開新一輪（或先清 blocked）

## 卡點／阻塞

- **queue 待產**：0（空）
- **blocked**（已入庫、未入隊）×0
- **failed** ×0

---

## 大頭庫（11）

| slug | 方式 | 檔 | 來源／OpenArt | 被哪些集用 |
|------|------|----|---------------|------------|
| `bernard-arnault` | 下載 | `resources/RES-000015/source.jpg` | https://upload.wikimedia.org/wikipedia/commons/d/de/Bernard_Arnault_%283%29_-_2017_%28cropped%29.jpg | — |
| `elon-musk` | 製作 | `resources/RES-000005/source.jpg` | hist `glfYGvJNJcIeCYG1UjBm` · res `D8MMM5kNGjikshRlpmsc` | — |
| `gwynne-shotwell` | 製作 | `resources/RES-000006/source.jpg` | hist `ZgojKR6JfQNpvoM6i2hj` · res `rztROzlrhQHS6oina87L` | — |
| `jeff-bezos` | 製作 | `resources/RES-000007/source.jpg` | hist `vUqJ2CxDELU0GJIoCURO` · res `PPkiHodL6u1A5gN67Eva` | — |
| `jensen-huang` | 製作 | `resources/RES-000008/source.jpg` | hist `7ZPxY1iYlxKmXRMuxyAI` · res `2nbAkT5m8GTqkgbV4Lm2` | — |
| `larry-ellison` | 製作 | `resources/RES-000009/source.jpg` | hist `knJRrfWMoFL0WKXM8Z1M` · res `ahe9bXMZWPxGy7S61z0V` | — |
| `mark-zuckerberg` | 製作 | `resources/RES-000010/source.jpg` | hist `HGKbqu9yjBlsQ0A62ZMb` · res `MZYXqfzFrn2BtIZsWyLf` | — |
| `sam-altman` | 製作 | `resources/RES-000011/source.jpg` | hist `K0rkYXyDxNleDxU7TXRt` · res `Bk6HUn2cfd3Zn6Cp3SJZ` | — |
| `satya-nadella` | 製作 | `resources/RES-000012/source.jpg` | hist `E8Z4E8PfhixmKHXa2lYs` · res `HBwiV7XqoZYETb3U0EJr` | — |
| `sundar-pichai` | 製作 | `resources/RES-000013/source.jpg` | hist `B3gfIG90vrVj3LtYfXLg` · res `nHRTKFH4AOXGm7pneQZs` | — |
| `tim-cook` | 製作 | `resources/RES-000014/source.jpg` | hist `nYWFYN0wh5XNnqGnL54V` · res `JYUDTCKf0kVWT0QyiKAE` | — |

### 大頭明細（路徑）

#### `bernard-arnault`
- 目錄：`resources/RES-000015`
- 出片檔：`resources/RES-000015/source.jpg`
- META：`resources/RES-000015/META.md`
- ATTRIBUTION：`resources/RES-000015/ATTRIBUTION.txt`
- PROMPT：`None`
- 別名：阿爾諾｜Bernard Arnault｜LVMH

#### `elon-musk`
- 目錄：`resources/RES-000005`
- 出片檔：`resources/RES-000005/source.jpg`
- META：`resources/RES-000005/META.md`
- ATTRIBUTION：`resources/RES-000005/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000005/PROMPT.txt`
- 別名：馬斯克｜Elon Musk｜Tesla／SpaceX
- 模型：nano-banana-2 image2image

#### `gwynne-shotwell`
- 目錄：`resources/RES-000006`
- 出片檔：`resources/RES-000006/source.jpg`
- META：`resources/RES-000006/META.md`
- ATTRIBUTION：`resources/RES-000006/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000006/PROMPT.txt`
- 別名：肖特威爾｜Gwynne Shotwell｜SpaceX
- 模型：nano-banana-2 image2image

#### `jeff-bezos`
- 目錄：`resources/RES-000007`
- 出片檔：`resources/RES-000007/source.jpg`
- META：`resources/RES-000007/META.md`
- ATTRIBUTION：`resources/RES-000007/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000007/PROMPT.txt`
- 別名：貝佐斯｜Jeff Bezos｜Amazon／Blue Origin
- 模型：nano-banana-2 image2image

#### `jensen-huang`
- 目錄：`resources/RES-000008`
- 出片檔：`resources/RES-000008/source.jpg`
- META：`resources/RES-000008/META.md`
- ATTRIBUTION：`resources/RES-000008/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000008/PROMPT.txt`
- 別名：黃仁勳｜Jensen Huang｜輝達
- 模型：nano-banana-2 image2image

#### `larry-ellison`
- 目錄：`resources/RES-000009`
- 出片檔：`resources/RES-000009/source.jpg`
- META：`resources/RES-000009/META.md`
- ATTRIBUTION：`resources/RES-000009/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000009/PROMPT.txt`
- 別名：艾利森｜Larry Ellison｜Oracle
- 模型：nano-banana-2 image2image

#### `mark-zuckerberg`
- 目錄：`resources/RES-000010`
- 出片檔：`resources/RES-000010/source.jpg`
- META：`resources/RES-000010/META.md`
- ATTRIBUTION：`resources/RES-000010/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000010/PROMPT.txt`
- 別名：祖克柏｜Mark Zuckerberg｜Meta
- 模型：nano-banana-2 image2image

#### `sam-altman`
- 目錄：`resources/RES-000011`
- 出片檔：`resources/RES-000011/source.jpg`
- META：`resources/RES-000011/META.md`
- ATTRIBUTION：`resources/RES-000011/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000011/PROMPT.txt`
- 別名：奧特曼｜Sam Altman｜OpenAI
- 模型：nano-banana-2 image2image

#### `satya-nadella`
- 目錄：`resources/RES-000012`
- 出片檔：`resources/RES-000012/source.jpg`
- META：`resources/RES-000012/META.md`
- ATTRIBUTION：`resources/RES-000012/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000012/PROMPT.txt`
- 別名：納德拉｜Satya Nadella｜Microsoft
- 模型：nano-banana-2 image2image

#### `sundar-pichai`
- 目錄：`resources/RES-000013`
- 出片檔：`resources/RES-000013/source.jpg`
- META：`resources/RES-000013/META.md`
- ATTRIBUTION：`resources/RES-000013/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000013/PROMPT.txt`
- 別名：皮查伊｜Sundar Pichai｜Google
- 模型：nano-banana-2 image2image

#### `tim-cook`
- 目錄：`resources/RES-000014`
- 出片檔：`resources/RES-000014/source.jpg`
- META：`resources/RES-000014/META.md`
- ATTRIBUTION：`resources/RES-000014/ATTRIBUTION.txt`
- PROMPT：`resources/RES-000014/PROMPT.txt`
- 別名：庫克｜Tim Cook｜Apple
- 模型：nano-banana-2 image2image

---

## 各集片子（177）｜queue=0

| run | stage | 頭 | video_id | privacy | thumb |
|-----|-------|----|----------|---------|-------|
| `2026-11-19_celeb-botin-dynasty-clients` | uploaded | `—` | `1JgmBoEf_Vw` | — | — |
| `2026-11-19_celeb-chesky-agent-housing` | uploaded | `—` | `rR752hUutEM` | — | — |
| `2026-11-19_celeb-collison-tax-rails` | uploaded | `—` | `-KshNHowEpM` | — | — |
| `2026-11-19_celeb-cook-succession-chair` | uploaded | `—` | `maBaO8zcCsM` | — | — |
| `2026-11-19_celeb-cook-succession-chair-r2` | uploaded | `—` | `oiMrZ2S2G9A` | public | — |
| `2026-11-19_celeb-dimon-credit-cockroaches` | uploaded | `—` | `pSYnnhCYmYk` | — | — |
| `2026-11-19_celeb-dimon-credit-cockroaches-r2` | uploaded | `—` | `DhIZObJrPxU` | — | — |
| `2026-11-19_celeb-fraser-patch-downtime` | uploaded | `—` | `5QybbKmWnqk` | — | — |
| `2026-11-19_celeb-ketchum-utility-merger` | uploaded | `—` | `9niqCXRPbIY` | — | — |
| `2026-11-19_celeb-shotwell-five-hundred-moon` | uploaded | `—` | `-tA9l3EJVsA` | public | — |
| `2026-11-19_celeb-son-anthropic-regret` | uploaded | `—` | `2r3jCTVUitw` | — | — |
| `2026-11-19_celeb-spiegel-specs-teens` | uploaded | `—` | `-s--C6ID1sI` | — | — |
| `2026-11-19_celeb-wolfe-swipe-private` | uploaded | `—` | `auij80N5wGs` | — | — |
| `2026-11-20_celeb-altman-dots-plus` | uploaded | `—` | `2TmnvPgK2KU` | — | — |
| `2026-11-20_celeb-altman-ipo-anthropic` | uploaded | `—` | `kqG-PW2kZzQ` | public | — |
| `2026-11-20_celeb-barra-parma-decouple` | uploaded | `—` | `ouwdEWqruYA` | — | — |
| `2026-11-20_celeb-bezos-leo-blast` | uploaded | `—` | `the4rz3fY70` | public | — |
| `2026-11-20_celeb-bezos-superheavy-lineup` | uploaded | `—` | `cPtC7o9ixEY` | — | — |
| `2026-11-20_celeb-cook-agent-permissions` | uploaded | `—` | `n5VOIp_iglw` | — | — |
| `2026-11-20_celeb-cook-dma-ads-maps` | uploaded | `—` | `oxLg5QUNObA` | public | — |
| `2026-11-20_celeb-ellison-debt-stargate` | uploaded | `—` | `gBdpS4GnveA` | — | — |
| `2026-11-20_celeb-huang-return-board` | uploaded | `—` | `k3Emv47BRkM` | public | — |
| `2026-11-20_celeb-kress-china-four` | uploaded | `—` | `yMMoya7N_rA` | — | — |
| `2026-11-20_celeb-musk-merge-networth` | uploaded | `—` | `pQKOMmjyrtU` | public | — |
| `2026-11-20_celeb-musk-rooftop-cell` | uploaded | `—` | `KkVfEWYTByw` | — | — |
| `2026-11-20_celeb-nadella-buyout-agents` | uploaded | `—` | `P2bAnLO2ytU` | public | — |
| `2026-11-20_celeb-nadella-customers-rent` | uploaded | `—` | `y9k4w7IutP4` | — | — |
| `2026-11-20_celeb-pichai-search-glasses` | uploaded | `—` | `UCf6ka_35lI` | — | — |
| `2026-11-20_celeb-pichai-suncatcher-orbit` | uploaded | `—` | `OuA5LpLtO_k` | — | — |
| `2026-11-20_celeb-shotwell-v3-blast` | uploaded | `—` | `vbYv_uCG1vY` | public | — |
| `2026-11-20_celeb-son-asia-plunge` | uploaded | `—` | `Z4W6i2mx1Cc` | — | — |
| `2026-11-20_celeb-son-ohio-modules` | uploaded | `—` | `Kb6ZuiAYITQ` | — | — |
| `2026-11-20_celeb-su-sia-saudi-gw` | uploaded | `—` | `JlH9epfTzKs` | — | — |
| `2026-11-20_celeb-zuck-crawl-pause` | uploaded | `—` | `_ZR21voLDk0` | — | — |
| `2026-11-20_celeb-zuck-protect-sell` | uploaded | `—` | `GJTiW9jHxiI` | public | — |
| `2026-11-21_celeb-barra-dinner-fmvss` | uploaded | `—` | `4mEUUQIwgYM` | — | — |
| `2026-11-21_celeb-botin-poland-banks` | uploaded | `—` | `g9MrKNOmJBE` | — | — |
| `2026-11-21_celeb-chesky-council-str` | uploaded | `—` | `r3PYw2bU50o` | — | — |
| `2026-11-21_celeb-collison-stablecoin-treasury` | uploaded | `—` | `qYayygDx0S8` | — | — |
| `2026-11-21_celeb-dimon-argentina-shelve` | uploaded | `—` | `Af4D5xFK4C0` | — | — |
| `2026-11-21_celeb-ellison-wealth-slide` | uploaded | `—` | `0R0oDciVdmc` | — | — |
| `2026-11-21_celeb-fraser-cfo-cards` | uploaded | `—` | `WFgW9bGcFHE` | — | — |
| `2026-11-21_celeb-fraser-rwa-model` | uploaded | `—` | `aqJdpG14xhU` | — | — |
| `2026-11-21_celeb-huang-bubble-employee` | uploaded | `—` | `zkKelhxTjiQ` | — | — |
| `2026-11-21_celeb-ketchum-google-nuclear` | uploaded | `—` | `-N8ED3_Nj8I` | — | — |
| `2026-11-21_celeb-mcmillon-nasdaq-outlook` | uploaded | `—` | `iiNGXEACgNY` | — | — |
| `2026-11-21_celeb-musk-saudi-grok` | uploaded | `—` | `-Xe5nAEYn5Q` | public | — |
| `2026-11-21_celeb-su-worldlabs-scientist` | uploaded | `—` | `7w8Jz05jJUk` | — | — |
| `2026-11-22_celeb-altman-memo-gemini` | uploaded | `—` | `skuCifTNukk` | public | — |
| `2026-11-22_celeb-aponte-msc-handoff` | uploaded | `—` | `7nxeYGJ7jEQ` | — | — |
| `2026-11-22_celeb-bettencourt-lan-stake` | uploaded | `—` | `OxnJIk8ni8Q` | — | — |
| `2026-11-22_celeb-botin-tax-regulation` | uploaded | `—` | `_quk1Zp2-Nw` | — | — |
| `2026-11-22_celeb-clerc-lingang-warehouse` | uploaded | `—` | `pLfKoQqvHZE` | — | — |
| `2026-11-22_celeb-cook-china-qwen` | uploaded | `—` | `LN6D4nKCIm4` | public | — |
| `2026-11-22_celeb-dimon-ai-payback` | uploaded | `—` | `IWbzcFTn61s` | — | — |
| `2026-11-22_celeb-ellison-bonds-turin` | uploaded | `—` | `1rEkp3ghaQk` | public | — |
| `2026-11-22_celeb-koch-campus-rent` | uploaded | `—` | `tdbBvBo9ulY` | — | — |
| `2026-11-22_celeb-kress-h200-export` | uploaded | `—` | `2zYtlq2Bwp8` | — | — |
| `2026-11-22_celeb-mars-kellanova-shelf` | uploaded | `—` | `_EjxtTULxMc` | — | — |
| `2026-11-22_celeb-musk-france-fsd` | uploaded | `—` | `f_v3TnnSSTs` | public | — |
| `2026-11-22_celeb-pichai-double-bubble` | uploaded | `—` | `z-gYOITphVk` | public | — |
| `2026-11-22_celeb-shotwell-micro-macro` | uploaded | `—` | `viLph_4_jSU` | public | — |
| `2026-11-22_celeb-son-hynix-rumor` | uploaded | `—` | `nLh5hMpUZoY` | — | — |
| `2026-11-22_celeb-spiegel-australia-age-bank` | uploaded | `—` | `xA_3snG4NuI` | — | — |
| `2026-11-22_celeb-walton-health-campus` | uploaded | `—` | `d8DwHqrXCgE` | — | — |
| `2026-11-22_celeb-xu-platform-spend` | uploaded | `—` | `bK0ISn96a0g` | — | — |
| `2026-11-22_celeb-zuck-power-trading` | uploaded | `—` | `imC6QbptI80` | public | — |
| `2026-11-23_celeb-altman-chatgpt-reality` | uploaded | `—` | `8BT_6FOZv-A` | public | — |
| `2026-11-23_celeb-altman-codex-marathon` | uploaded | `—` | `6NcLmdK1WFo` | public | — |
| `2026-11-23_celeb-barra-ai-reorg` | uploaded | `—` | `PhCtDnkVdKU` | — | — |
| `2026-11-23_celeb-barra-cop30-belem` | uploaded | `—` | `aY8ffi78KGM` | — | — |
| `2026-11-23_celeb-bezos-inventor-return` | uploaded | `—` | `RN1ZhlZZZyw` | — | — |
| `2026-11-23_celeb-bezos-ip-ai` | uploaded | `—` | `IFCKL3ZWyBw` | — | — |
| `2026-11-23_celeb-botin-coliving-spain` | uploaded | `—` | `8Ey7TrRiyyg` | — | — |
| `2026-11-23_celeb-buffett-waterline-handoff` | uploaded | `—` | `Wxjr731ksn8` | — | — |
| `2026-11-23_celeb-clerc-pss-europe` | uploaded | `—` | `iySpGNCPeVM` | — | — |
| `2026-11-23_celeb-clerc-suez-return` | uploaded | `—` | `WOxggmzu3OI` | — | — |
| `2026-11-23_celeb-cook-boe-display` | uploaded | `—` | `Zyqfz3A3jlA` | — | — |
| `2026-11-23_celeb-cook-gurman-stay` | uploaded | `—` | `JpTxUKsyuwc` | public | — |
| `2026-11-23_celeb-ellison-board-health` | uploaded | `—` | `0AMC1L2ZZRk` | — | — |
| `2026-11-23_celeb-huang-bessent-export` | uploaded | `—` | `QqiTOoQvcbs` | public | — |
| `2026-11-23_celeb-huang-bubble-earnings` | uploaded | `—` | `cgtEovb_gmk` | public | — |
| `2026-11-23_celeb-musk-ai5-tapeout` | uploaded | `—` | `5dM_WT1gUgw` | — | — |
| `2026-11-23_celeb-musk-grok-feedback` | uploaded | `—` | `zm2EsiLhqFE` | — | — |
| `2026-11-23_celeb-nadella-agent-metering` | uploaded | `—` | `if5b4m3H4Z0` | public | — |
| `2026-11-23_celeb-nadella-patch-outage` | uploaded | `—` | `4kdFONHnliU` | public | — |
| `2026-11-23_celeb-pichai-cloud-backlog` | uploaded | `—` | `er-2y6ZSOm0` | — | — |
| `2026-11-23_celeb-shotwell-falcon-150` | uploaded | `—` | `YXrRNSmqEqY` | public | — |
| `2026-11-23_celeb-son-retail-bond-plunge` | uploaded | `—` | `9q96Iq8rchY` | — | — |
| `2026-11-23_celeb-son-stargate-antitrust` | uploaded | `—` | `s-Jz8xpZy2o` | — | — |
| `2026-11-23_celeb-walmsley-dei-ranking` | uploaded | `—` | `A1EToHh_edY` | — | — |
| `2026-11-23_celeb-zuck-mercury-files` | uploaded | `—` | `Z0etPUwSfpE` | public | — |
| `2026-11-24_celeb-altman-ive-device` | uploaded | `—` | `APs6aPGGjWs` | public | — |
| `2026-11-24_celeb-barra-nexperia-line` | uploaded | `—` | `HSFJU93bqaI` | — | — |
| `2026-11-24_celeb-bezos-italy-customs` | uploaded | `—` | `tUfYzz4riuE` | public | — |
| `2026-11-24_celeb-botin-friendly-mna` | uploaded | `—` | `J85tUMcA1NU` | — | — |
| `2026-11-24_celeb-cook-india-tariff` | uploaded | `—` | `JfqdWt7SSHE` | — | — |
| `2026-11-24_celeb-ellison-rank-slide` | uploaded | `—` | `8qbsybus-D0` | public | — |
| `2026-11-24_celeb-huang-ceo-reinstate` | uploaded | `—` | `_nyri3iatpA` | public | — |
| `2026-11-24_celeb-musk-grok-states-suit` | uploaded | `—` | `GbM022j3wjM` | public | — |
| `2026-11-24_celeb-musk-ukraine-d2c` | uploaded | `—` | `kUWE_BSvkPk` | — | — |
| `2026-11-24_celeb-nadella-buyout-workforce` | uploaded | `—` | `Tyom64KaM9c` | public | — |
| `2026-11-24_celeb-pichai-adtech-breakup` | uploaded | `—` | `xuWn4xeYsmU` | public | — |
| `2026-11-24_celeb-shotwell-sentinel-500` | uploaded | `—` | `Jmj4ywr2p5k` | — | — |
| `2026-11-24_celeb-son-ampere-close` | uploaded | `—` | `rD9RPDlOkbM` | — | — |
| `2026-11-24_celeb-zuck-scam-ads-probe` | uploaded | `—` | `7uk1YsXRCGg` | public | — |
| `2026-11-25_celeb-altman-ipo-exposure-wsj` | uploaded | `—` | `sB63sv4rdEQ` | public | — |
| `2026-11-25_celeb-bezos-leo-enterprise-beta` | uploaded | `—` | `MKAtgV8ae2M` | public | — |
| `2026-11-25_celeb-cook-sales-channel` | uploaded | `—` | `-3IZ9cGdrCI` | public | — |
| `2026-11-25_celeb-cook-succession-ternus` | uploaded | `—` | `4VPr7ROcb9I` | public | — |
| `2026-11-25_celeb-ellison-rebound-third` | uploaded | `—` | `dJWn6h7OnOg` | public | — |
| `2026-11-25_celeb-huang-burry-memo-enron` | uploaded | `—` | `NHlziL0Hdp0` | public | — |
| `2026-11-25_celeb-huang-h200-china-desk` | uploaded | `—` | `6sxmg2ixdDU` | public | — |
| `2026-11-25_celeb-musk-fsd-license-cold` | uploaded | `—` | `6r3ZApLUKts` | — | — |
| `2026-11-25_celeb-musk-perrone-patent-suit` | uploaded | `—` | `vtyyGSTs5P8` | public | — |
| `2026-11-25_celeb-nadella-memo-commercial` | uploaded | `—` | `1K8CVO0Z_nA` | public | — |
| `2026-11-25_celeb-pichai-gemini-api-ground` | uploaded | `—` | `HrXfaB17JFE` | public | — |
| `2026-11-25_celeb-shotwell-kyivstar-d2c` | uploaded | `—` | `4JK_3KF5wQ0` | public | — |
| `2026-11-25_celeb-shotwell-starship-booster-slip` | uploaded | `—` | `Oj2gnhGsgLo` | public | — |
| `2026-11-25_celeb-son-gemini-selloff` | uploaded | `—` | `sYBWtUAtgwY` | — | — |
| `2026-11-25_celeb-zuck-google-tpu-deal` | uploaded | `—` | `d-J7M6JpPmM` | public | — |
| `2026-11-26_celeb-altman-voice-paid-subscriber` | uploaded | `—` | `x9bbWB9xKFg` | public | — |
| `2026-11-26_celeb-bezos-drone-faa-waco` | uploaded | `—` | `J8ONPYyj0Kw` | public | — |
| `2026-11-26_celeb-bezos-perb-labor-injunction` | uploaded | `—` | `dGz_JVsKhxk` | public | — |
| `2026-11-26_celeb-cook-broadcom-amp-asic` | uploaded | `—` | `ypkGCEajNyw` | public | — |
| `2026-11-26_celeb-cook-india-global-penalty` | uploaded | `—` | `bUQWZSPLgR4` | public | — |
| `2026-11-26_celeb-ellison-analyst-openai-pawn` | uploaded | `—` | `sLesiSyrfR0` | public | — |
| `2026-11-26_celeb-huang-asic-customer-seat` | uploaded | `—` | `1-mR2PRwqac` | public | — |
| `2026-11-26_celeb-huang-insane-ai-mandate` | uploaded | `—` | `md4ku0djxfw` | public | — |
| `2026-11-26_celeb-musk-doge-depo-block` | uploaded | `—` | `E_cqDmwL0Pk` | public | — |
| `2026-11-26_celeb-musk-spacex-trump-account-share` | uploaded | `—` | `US55zRVfXTU` | public | — |
| `2026-11-26_celeb-nadella-anthropic-azure-pact` | uploaded | `—` | `wIXFBc8wRQM` | public | — |
| `2026-11-26_celeb-nadella-eu-dma-cloud` | uploaded | `—` | `9eAXWBxMjvY` | public | — |
| `2026-11-26_celeb-pichai-gemini-neon-api-record` | uploaded | `—` | `Ib0VI-NQuhc` | public | — |
| `2026-11-26_celeb-pichai-trillion-rest-podcast` | uploaded | `—` | `3BXaQ3kJlsk` | public | — |
| `2026-11-26_celeb-shotwell-transporter-scrub-rideshare` | uploaded | `—` | `0ZHg-c2vz_0` | public | — |
| `2026-11-26_celeb-son-lordstown-stargate-factory` | uploaded | `—` | `oKtjAL9BlgE` | — | — |
| `2026-11-26_celeb-zuck-class-action-scam-ads` | uploaded | `—` | `XhUifYxxP_Y` | public | — |
| `2026-11-26_celeb-zuck-italy-whatsapp-ai-terms` | uploaded | `—` | `hoc6rSe_90I` | public | — |
| `2026-11-27_celeb-altman-nato-unclass-network` | uploaded | `—` | `p77WePiVJJ0` | public | — |
| `2026-11-27_celeb-bezos-layoff-vulcan-warehouse` | uploaded | `—` | `kHo7DC5ORNU` | public | — |
| `2026-11-27_celeb-bezos-prometheus-coceo-manufacturing` | uploaded | `—` | `zmu2dNaVRSk` | public | — |
| `2026-11-27_celeb-botin-argentina-credit-halt` | uploaded | `—` | `akk66J3Wvo4` | — | — |
| `2026-11-27_celeb-botin-tsb-cma-uk-gate` | uploaded | `—` | `PCXdzruTMJE` | — | — |
| `2026-11-27_celeb-clerc-suez-sca-denial` | uploaded | `—` | `yr-vAcCZAW4` | — | — |
| `2026-11-27_celeb-cook-dma-ads-maps-gatekeeper` | uploaded | `—` | `BJJDTFjKjgY` | public | — |
| `2026-11-27_celeb-cook-poland-att-ad-probe` | uploaded | `—` | `NJ4MboD7s6Q` | public | — |
| `2026-11-27_celeb-huang-offshore-china-nvidia-training` | uploaded | `—` | `VK_PXAH-oXg` | public | — |
| `2026-11-27_celeb-musk-austin-robotaxi-pledge` | uploaded | `—` | `920tDRsfJws` | public | — |
| `2026-11-27_celeb-musk-proxy-denholm-chair-vote` | uploaded | `—` | `L_IVFFkkspg` | public | — |
| `2026-11-27_celeb-nadella-power-warm-shells` | uploaded | `—` | `dOshjrvgXnU` | public | — |
| `2026-11-27_celeb-pichai-rest-orbit-tpu` | uploaded | `—` | `V4dBHg2ZTNI` | public | — |
| `2026-11-27_celeb-shotwell-youth-savings-spacex-gift` | uploaded | `—` | `ijsOWkDxlVM` | public | — |
| `2026-11-27_celeb-son-retail-bond-ai-funding` | uploaded | `—` | `Hl0V8Oi2iTU` | — | — |
| `2026-11-27_celeb-zuckerberg-meta-google-tpu-diversify` | uploaded | `—` | `3FFCAmjbqEk` | public | — |
| `2026-11-28_celeb-altman-mixpanel-api-breach` | uploaded | `—` | `xPQobWqS9AY` | public | — |
| `2026-11-28_celeb-bezos-wawayanda-pilot-veto-taxbreak` | uploaded | `—` | `ZzH97svx-pc` | public | — |
| `2026-11-28_celeb-collison-wsj-tender-200b` | uploaded | `—` | `5nPQJt3WoeQ` | — | — |
| `2026-11-28_celeb-cook-ft-succession-gurman-deny` | uploaded | `—` | `pivuSN0xpkA` | public | — |
| `2026-11-28_celeb-huang-probe-congress-dec` | uploaded | `—` | `hiWgBeYMJqA` | public | — |
| `2026-11-28_celeb-musk-europe-plunge-ai5-cadence` | uploaded | `—` | `uadac6tEy78` | public | — |
| `2026-11-28_celeb-nadella-handelsblatt-cashflow-ai-bubble` | uploaded | `—` | `L2fYFUl-0ek` | public | — |
| `2026-11-28_celeb-zuckerberg-sweden-scam-ads-police` | uploaded | `—` | `4jtYtgzxiog` | public | — |
| `2026-11-29_celeb-slot-host-3a5bb1` | uploaded | `—` | `HsKRi99uRT0` | public | — |
| `2026-11-29_celeb-slot-host-548acf` | uploaded | `—` | `1z_kjmSet08` | public | — |
| `2026-11-29_celeb-slot-host-bdb126` | uploaded | `—` | `xbCPxU9__vg` | — | — |
| `2026-11-29_celeb-slot-host-bdba16` | uploaded | `—` | `d15a9vTUWuE` | — | — |
| `2026-11-29_celeb-slot-host-f44141` | uploaded | `—` | `3zA4XAWP8Sk` | public | — |
| `2026-11-30_celeb-slot-host-63be3d` | uploaded | `—` | `90fvH5-qjKs` | public | — |
| `2026-11-30_celeb-slot-host-ac3a46` | uploaded | `—` | `vv0JLLxGgYk` | public | — |
| `2026-12-01_celeb-slot-host-4f63c2` | draft | `jensen-huang` | `—` | — | — |
| `2026-12-01_celeb-slot-host-e1dc8a` | uploaded | `jensen-huang` | `1OhyuGGjOXI` | public | deferred |
| `2026-12-02_celeb-slot-host-f27b4d` | uploaded | `elon-musk` | `PdD1DGPYe7g` | public | human_pass |
| `2026-12-05_celeb-slot-host-22adae` | uploaded | `bernard-arnault` | `VfD57DSwfT8` | public | deferred |
| `2026-12-05_celeb-slot-host-31b1f6` | uploaded | `mohammed-bin-salman` | `VVzp4mp__oQ` | public | — |
| `2026-12-06_celeb-slot-host-4f18db` | uploaded | `mark-zuckerberg` | `jStH7_584dc` | public | deferred |
| `2026-12-08_celeb-slot-host-7000a2` | produced | `paris-jackson` | `—` | — | deferred |

### 按 stage

- **draft** ×1
- **produced** ×1
- **uploaded** ×175
---

## 匯報（177）｜正本 `ops/template/WEEK/WEEK_CATALOG.json`｜≠ flash queue

> 更新：`2026-12-10T08:42:33Z` ｜ 線上工人：`ops/week_online_refresh.py` ｜ 看庫＝**報表／更新**（口令「匯報庫」已撤）

| 跨 chat | run | 狀態 | 試聽秒 | video_id | privacy | views | 下一步 |
|---|---|---|---|---|---|---|---|
| **—** | `2026-12-08_celeb-slot-host-7000a2` | — | — | `—` | — | — | — |
| **—** | `2026-12-06_celeb-slot-host-4f18db` | — | — | `jStH7_584dc` | public | — | — |
| **—** | `2026-12-05_celeb-slot-host-31b1f6` | — | — | `VVzp4mp__oQ` | public | — | — |
| **—** | `2026-12-05_celeb-slot-host-22adae` | — | — | `VfD57DSwfT8` | public | — | — |
| **—** | `2026-12-02_celeb-slot-host-f27b4d` | — | — | `PdD1DGPYe7g` | public | — | — |
| **—** | `2026-12-01_celeb-slot-host-e1dc8a` | — | — | `1OhyuGGjOXI` | public | — | — |
| **—** | `2026-12-01_celeb-slot-host-4f63c2` | — | — | `—` | — | — | — |
| **—** | `2026-11-30_celeb-slot-host-ac3a46` | — | — | `vv0JLLxGgYk` | public | — | — |
| **—** | `2026-11-30_celeb-slot-host-63be3d` | — | — | `90fvH5-qjKs` | public | — | — |
| **—** | `2026-11-29_celeb-slot-host-f44141` | — | — | `3zA4XAWP8Sk` | public | — | — |
| **—** | `2026-11-29_celeb-slot-host-bdba16` | — | — | `d15a9vTUWuE` | — | — | — |
| **—** | `2026-11-29_celeb-slot-host-bdb126` | — | — | `xbCPxU9__vg` | — | — | — |
| **—** | `2026-11-29_celeb-slot-host-548acf` | — | — | `1z_kjmSet08` | public | — | — |
| **—** | `2026-11-29_celeb-slot-host-3a5bb1` | — | — | `HsKRi99uRT0` | public | — | — |
| **—** | `2026-11-28_celeb-zuckerberg-sweden-scam-ads-police` | — | — | `4jtYtgzxiog` | public | — | — |
| **—** | `2026-11-28_celeb-nadella-handelsblatt-cashflow-ai-bubble` | — | — | `L2fYFUl-0ek` | public | — | — |
| **—** | `2026-11-28_celeb-musk-europe-plunge-ai5-cadence` | — | — | `uadac6tEy78` | public | — | — |
| **—** | `2026-11-28_celeb-huang-probe-congress-dec` | — | — | `hiWgBeYMJqA` | public | — | — |
| **—** | `2026-11-28_celeb-cook-ft-succession-gurman-deny` | — | — | `pivuSN0xpkA` | public | — | — |
| **—** | `2026-11-28_celeb-collison-wsj-tender-200b` | — | — | `5nPQJt3WoeQ` | — | — | — |
| **—** | `2026-11-28_celeb-bezos-wawayanda-pilot-veto-taxbreak` | — | — | `ZzH97svx-pc` | public | — | — |
| **—** | `2026-11-28_celeb-altman-mixpanel-api-breach` | — | — | `xPQobWqS9AY` | public | — | — |
| **—** | `2026-11-27_celeb-zuckerberg-meta-google-tpu-diversify` | — | — | `3FFCAmjbqEk` | public | — | — |
| **—** | `2026-11-27_celeb-son-retail-bond-ai-funding` | — | — | `Hl0V8Oi2iTU` | — | — | — |
| **—** | `2026-11-27_celeb-shotwell-youth-savings-spacex-gift` | — | — | `ijsOWkDxlVM` | public | — | — |
| **—** | `2026-11-27_celeb-pichai-rest-orbit-tpu` | — | — | `V4dBHg2ZTNI` | public | — | — |
| **—** | `2026-11-27_celeb-nadella-power-warm-shells` | — | — | `dOshjrvgXnU` | public | — | — |
| **—** | `2026-11-27_celeb-musk-proxy-denholm-chair-vote` | — | — | `L_IVFFkkspg` | public | — | — |
| **—** | `2026-11-27_celeb-musk-austin-robotaxi-pledge` | — | — | `920tDRsfJws` | public | — | — |
| **—** | `2026-11-27_celeb-huang-offshore-china-nvidia-training` | — | — | `VK_PXAH-oXg` | public | — | — |
| **—** | `2026-11-27_celeb-cook-poland-att-ad-probe` | — | — | `NJ4MboD7s6Q` | public | — | — |
| **—** | `2026-11-27_celeb-cook-dma-ads-maps-gatekeeper` | — | — | `BJJDTFjKjgY` | public | — | — |
| **—** | `2026-11-27_celeb-clerc-suez-sca-denial` | — | — | `yr-vAcCZAW4` | — | — | — |
| **—** | `2026-11-27_celeb-botin-tsb-cma-uk-gate` | — | — | `PCXdzruTMJE` | — | — | — |
| **—** | `2026-11-27_celeb-botin-argentina-credit-halt` | — | — | `akk66J3Wvo4` | — | — | — |
| **—** | `2026-11-27_celeb-bezos-prometheus-coceo-manufacturing` | — | — | `zmu2dNaVRSk` | public | — | — |
| **—** | `2026-11-27_celeb-bezos-layoff-vulcan-warehouse` | — | — | `kHo7DC5ORNU` | public | — | — |
| **—** | `2026-11-27_celeb-altman-nato-unclass-network` | — | — | `p77WePiVJJ0` | public | — | — |
| **—** | `2026-11-26_celeb-zuck-italy-whatsapp-ai-terms` | — | — | `hoc6rSe_90I` | public | — | — |
| **—** | `2026-11-26_celeb-zuck-class-action-scam-ads` | — | — | `XhUifYxxP_Y` | public | — | — |
| **—** | `2026-11-26_celeb-son-lordstown-stargate-factory` | — | — | `oKtjAL9BlgE` | — | — | — |
| **—** | `2026-11-26_celeb-shotwell-transporter-scrub-rideshare` | — | — | `0ZHg-c2vz_0` | public | — | — |
| **—** | `2026-11-26_celeb-pichai-trillion-rest-podcast` | — | — | `3BXaQ3kJlsk` | public | — | — |
| **—** | `2026-11-26_celeb-pichai-gemini-neon-api-record` | — | — | `Ib0VI-NQuhc` | public | — | — |
| **—** | `2026-11-26_celeb-nadella-eu-dma-cloud` | — | — | `9eAXWBxMjvY` | public | — | — |
| **—** | `2026-11-26_celeb-nadella-anthropic-azure-pact` | — | — | `wIXFBc8wRQM` | public | — | — |
| **—** | `2026-11-26_celeb-musk-spacex-trump-account-share` | — | — | `US55zRVfXTU` | public | — | — |
| **—** | `2026-11-26_celeb-musk-doge-depo-block` | — | — | `E_cqDmwL0Pk` | public | — | — |
| **—** | `2026-11-26_celeb-huang-insane-ai-mandate` | — | — | `md4ku0djxfw` | public | — | — |
| **—** | `2026-11-26_celeb-huang-asic-customer-seat` | — | — | `1-mR2PRwqac` | public | — | — |
| **—** | `2026-11-26_celeb-ellison-analyst-openai-pawn` | — | — | `sLesiSyrfR0` | public | — | — |
| **—** | `2026-11-26_celeb-cook-india-global-penalty` | — | — | `bUQWZSPLgR4` | public | — | — |
| **—** | `2026-11-26_celeb-cook-broadcom-amp-asic` | — | — | `ypkGCEajNyw` | public | — | — |
| **—** | `2026-11-26_celeb-bezos-perb-labor-injunction` | — | — | `dGz_JVsKhxk` | public | — | — |
| **—** | `2026-11-26_celeb-bezos-drone-faa-waco` | — | — | `J8ONPYyj0Kw` | public | — | — |
| **—** | `2026-11-26_celeb-altman-voice-paid-subscriber` | — | — | `x9bbWB9xKFg` | public | — | — |
| **—** | `2026-11-25_celeb-zuck-google-tpu-deal` | — | — | `d-J7M6JpPmM` | public | — | — |
| **—** | `2026-11-25_celeb-son-gemini-selloff` | — | — | `sYBWtUAtgwY` | — | — | — |
| **—** | `2026-11-25_celeb-shotwell-starship-booster-slip` | — | — | `Oj2gnhGsgLo` | public | — | — |
| **—** | `2026-11-25_celeb-shotwell-kyivstar-d2c` | — | — | `4JK_3KF5wQ0` | public | — | — |
| **—** | `2026-11-25_celeb-pichai-gemini-api-ground` | — | — | `HrXfaB17JFE` | public | — | — |
| **—** | `2026-11-25_celeb-nadella-memo-commercial` | — | — | `1K8CVO0Z_nA` | public | — | — |
| **—** | `2026-11-25_celeb-musk-perrone-patent-suit` | — | — | `vtyyGSTs5P8` | public | — | — |
| **—** | `2026-11-25_celeb-musk-fsd-license-cold` | — | — | `6r3ZApLUKts` | — | — | — |
| **—** | `2026-11-25_celeb-huang-h200-china-desk` | — | — | `6sxmg2ixdDU` | public | — | — |
| **—** | `2026-11-25_celeb-huang-burry-memo-enron` | — | — | `NHlziL0Hdp0` | public | — | — |
| **—** | `2026-11-25_celeb-ellison-rebound-third` | — | — | `dJWn6h7OnOg` | public | — | — |
| **—** | `2026-11-25_celeb-cook-succession-ternus` | — | — | `4VPr7ROcb9I` | public | — | — |
| **—** | `2026-11-25_celeb-cook-sales-channel` | — | — | `-3IZ9cGdrCI` | public | — | — |
| **—** | `2026-11-25_celeb-bezos-leo-enterprise-beta` | — | — | `MKAtgV8ae2M` | public | — | — |
| **—** | `2026-11-25_celeb-altman-ipo-exposure-wsj` | — | — | `sB63sv4rdEQ` | public | — | — |
| **—** | `2026-11-24_celeb-zuck-scam-ads-probe` | — | — | `7uk1YsXRCGg` | public | — | — |
| **—** | `2026-11-24_celeb-son-ampere-close` | — | — | `rD9RPDlOkbM` | — | — | — |
| **—** | `2026-11-24_celeb-shotwell-sentinel-500` | — | — | `Jmj4ywr2p5k` | — | — | — |
| **—** | `2026-11-24_celeb-pichai-adtech-breakup` | — | — | `xuWn4xeYsmU` | public | — | — |
| **—** | `2026-11-24_celeb-nadella-buyout-workforce` | — | — | `Tyom64KaM9c` | public | — | — |
| **—** | `2026-11-24_celeb-musk-ukraine-d2c` | — | — | `kUWE_BSvkPk` | — | — | — |
| **—** | `2026-11-24_celeb-musk-grok-states-suit` | — | — | `GbM022j3wjM` | public | — | — |
| **—** | `2026-11-24_celeb-huang-ceo-reinstate` | — | — | `_nyri3iatpA` | public | — | — |
| **—** | `2026-11-24_celeb-ellison-rank-slide` | — | — | `8qbsybus-D0` | public | — | — |
| **—** | `2026-11-24_celeb-cook-india-tariff` | — | — | `JfqdWt7SSHE` | — | — | — |
| **—** | `2026-11-24_celeb-botin-friendly-mna` | — | — | `J85tUMcA1NU` | — | — | — |
| **—** | `2026-11-24_celeb-bezos-italy-customs` | — | — | `tUfYzz4riuE` | public | — | — |
| **—** | `2026-11-24_celeb-barra-nexperia-line` | — | — | `HSFJU93bqaI` | — | — | — |
| **—** | `2026-11-24_celeb-altman-ive-device` | — | — | `APs6aPGGjWs` | public | — | — |
| **—** | `2026-11-23_celeb-zuck-mercury-files` | — | — | `Z0etPUwSfpE` | public | — | — |
| **—** | `2026-11-23_celeb-walmsley-dei-ranking` | — | — | `A1EToHh_edY` | — | — | — |
| **—** | `2026-11-23_celeb-son-stargate-antitrust` | — | — | `s-Jz8xpZy2o` | — | — | — |
| **—** | `2026-11-23_celeb-son-retail-bond-plunge` | — | — | `9q96Iq8rchY` | — | — | — |
| **—** | `2026-11-23_celeb-shotwell-falcon-150` | — | — | `YXrRNSmqEqY` | public | — | — |
| **—** | `2026-11-23_celeb-pichai-cloud-backlog` | — | — | `er-2y6ZSOm0` | — | — | — |
| **—** | `2026-11-23_celeb-nadella-patch-outage` | — | — | `4kdFONHnliU` | public | — | — |
| **—** | `2026-11-23_celeb-nadella-agent-metering` | — | — | `if5b4m3H4Z0` | public | — | — |
| **—** | `2026-11-23_celeb-musk-grok-feedback` | — | — | `zm2EsiLhqFE` | — | — | — |
| **—** | `2026-11-23_celeb-musk-ai5-tapeout` | — | — | `5dM_WT1gUgw` | — | — | — |
| **—** | `2026-11-23_celeb-huang-bubble-earnings` | — | — | `cgtEovb_gmk` | public | — | — |
| **—** | `2026-11-23_celeb-huang-bessent-export` | — | — | `QqiTOoQvcbs` | public | — | — |
| **—** | `2026-11-23_celeb-ellison-board-health` | — | — | `0AMC1L2ZZRk` | — | — | — |
| **—** | `2026-11-23_celeb-cook-gurman-stay` | — | — | `JpTxUKsyuwc` | public | — | — |
| **—** | `2026-11-23_celeb-cook-boe-display` | — | — | `Zyqfz3A3jlA` | — | — | — |
| **—** | `2026-11-23_celeb-clerc-suez-return` | — | — | `WOxggmzu3OI` | — | — | — |
| **—** | `2026-11-23_celeb-clerc-pss-europe` | — | — | `iySpGNCPeVM` | — | — | — |
| **—** | `2026-11-23_celeb-buffett-waterline-handoff` | — | — | `Wxjr731ksn8` | — | — | — |
| **—** | `2026-11-23_celeb-botin-coliving-spain` | — | — | `8Ey7TrRiyyg` | — | — | — |
| **—** | `2026-11-23_celeb-bezos-ip-ai` | — | — | `IFCKL3ZWyBw` | — | — | — |
| **—** | `2026-11-23_celeb-bezos-inventor-return` | — | — | `RN1ZhlZZZyw` | — | — | — |
| **—** | `2026-11-23_celeb-barra-cop30-belem` | — | — | `aY8ffi78KGM` | — | — | — |
| **—** | `2026-11-23_celeb-barra-ai-reorg` | — | — | `PhCtDnkVdKU` | — | — | — |
| **—** | `2026-11-23_celeb-altman-codex-marathon` | — | — | `6NcLmdK1WFo` | public | — | — |
| **—** | `2026-11-23_celeb-altman-chatgpt-reality` | — | — | `8BT_6FOZv-A` | public | — | — |
| **—** | `2026-11-22_celeb-zuck-power-trading` | — | — | `imC6QbptI80` | public | — | — |
| **—** | `2026-11-22_celeb-xu-platform-spend` | — | — | `bK0ISn96a0g` | — | — | — |
| **—** | `2026-11-22_celeb-walton-health-campus` | — | — | `d8DwHqrXCgE` | — | — | — |
| **—** | `2026-11-22_celeb-spiegel-australia-age-bank` | — | — | `xA_3snG4NuI` | — | — | — |
| **—** | `2026-11-22_celeb-son-hynix-rumor` | — | — | `nLh5hMpUZoY` | — | — | — |
| **—** | `2026-11-22_celeb-shotwell-micro-macro` | — | — | `viLph_4_jSU` | public | — | — |
| **—** | `2026-11-22_celeb-pichai-double-bubble` | — | — | `z-gYOITphVk` | public | — | — |
| **—** | `2026-11-22_celeb-musk-france-fsd` | — | — | `f_v3TnnSSTs` | public | — | — |
| **—** | `2026-11-22_celeb-mars-kellanova-shelf` | — | — | `_EjxtTULxMc` | — | — | — |
| **—** | `2026-11-22_celeb-kress-h200-export` | — | — | `2zYtlq2Bwp8` | — | — | — |
| **—** | `2026-11-22_celeb-koch-campus-rent` | — | — | `tdbBvBo9ulY` | — | — | — |
| **—** | `2026-11-22_celeb-ellison-bonds-turin` | — | — | `1rEkp3ghaQk` | public | — | — |
| **—** | `2026-11-22_celeb-dimon-ai-payback` | — | — | `IWbzcFTn61s` | — | — | — |
| **—** | `2026-11-22_celeb-cook-china-qwen` | — | — | `LN6D4nKCIm4` | public | — | — |
| **—** | `2026-11-22_celeb-clerc-lingang-warehouse` | — | — | `pLfKoQqvHZE` | — | — | — |
| **—** | `2026-11-22_celeb-botin-tax-regulation` | — | — | `_quk1Zp2-Nw` | — | — | — |
| **—** | `2026-11-22_celeb-bettencourt-lan-stake` | — | — | `OxnJIk8ni8Q` | — | — | — |
| **—** | `2026-11-22_celeb-aponte-msc-handoff` | — | — | `7nxeYGJ7jEQ` | — | — | — |
| **—** | `2026-11-22_celeb-altman-memo-gemini` | — | — | `skuCifTNukk` | public | — | — |
| **—** | `2026-11-21_celeb-su-worldlabs-scientist` | — | — | `7w8Jz05jJUk` | — | — | — |
| **—** | `2026-11-21_celeb-musk-saudi-grok` | — | — | `-Xe5nAEYn5Q` | public | — | — |
| **—** | `2026-11-21_celeb-mcmillon-nasdaq-outlook` | — | — | `iiNGXEACgNY` | — | — | — |
| **—** | `2026-11-21_celeb-ketchum-google-nuclear` | — | — | `-N8ED3_Nj8I` | — | — | — |
| **—** | `2026-11-21_celeb-huang-bubble-employee` | — | — | `zkKelhxTjiQ` | — | — | — |
| **—** | `2026-11-21_celeb-fraser-rwa-model` | — | — | `aqJdpG14xhU` | — | — | — |
| **—** | `2026-11-21_celeb-fraser-cfo-cards` | — | — | `WFgW9bGcFHE` | — | — | — |
| **—** | `2026-11-21_celeb-ellison-wealth-slide` | — | — | `0R0oDciVdmc` | — | — | — |
| **—** | `2026-11-21_celeb-dimon-argentina-shelve` | — | — | `Af4D5xFK4C0` | — | — | — |
| **—** | `2026-11-21_celeb-collison-stablecoin-treasury` | — | — | `qYayygDx0S8` | — | — | — |
| **—** | `2026-11-21_celeb-chesky-council-str` | — | — | `r3PYw2bU50o` | — | — | — |
| **—** | `2026-11-21_celeb-botin-poland-banks` | — | — | `g9MrKNOmJBE` | — | — | — |
| **—** | `2026-11-21_celeb-barra-dinner-fmvss` | — | — | `4mEUUQIwgYM` | — | — | — |
| **—** | `2026-11-20_celeb-zuck-protect-sell` | — | — | `GJTiW9jHxiI` | public | — | — |
| **—** | `2026-11-20_celeb-zuck-crawl-pause` | — | — | `_ZR21voLDk0` | — | — | — |
| **—** | `2026-11-20_celeb-su-sia-saudi-gw` | — | — | `JlH9epfTzKs` | — | — | — |
| **—** | `2026-11-20_celeb-son-ohio-modules` | — | — | `Kb6ZuiAYITQ` | — | — | — |
| **—** | `2026-11-20_celeb-son-asia-plunge` | — | — | `Z4W6i2mx1Cc` | — | — | — |
| **—** | `2026-11-20_celeb-shotwell-v3-blast` | — | — | `vbYv_uCG1vY` | public | — | — |
| **—** | `2026-11-20_celeb-pichai-suncatcher-orbit` | — | — | `OuA5LpLtO_k` | — | — | — |
| **—** | `2026-11-20_celeb-pichai-search-glasses` | — | — | `UCf6ka_35lI` | — | — | — |
| **—** | `2026-11-20_celeb-nadella-customers-rent` | — | — | `y9k4w7IutP4` | — | — | — |
| **—** | `2026-11-20_celeb-nadella-buyout-agents` | — | — | `P2bAnLO2ytU` | public | — | — |
| **—** | `2026-11-20_celeb-musk-rooftop-cell` | — | — | `KkVfEWYTByw` | — | — | — |
| **—** | `2026-11-20_celeb-musk-merge-networth` | — | — | `pQKOMmjyrtU` | public | — | — |
| **—** | `2026-11-20_celeb-kress-china-four` | — | — | `yMMoya7N_rA` | — | — | — |
| **—** | `2026-11-20_celeb-huang-return-board` | — | — | `k3Emv47BRkM` | public | — | — |
| **—** | `2026-11-20_celeb-ellison-debt-stargate` | — | — | `gBdpS4GnveA` | — | — | — |
| **—** | `2026-11-20_celeb-cook-dma-ads-maps` | — | — | `oxLg5QUNObA` | public | — | — |
| **—** | `2026-11-20_celeb-cook-agent-permissions` | — | — | `n5VOIp_iglw` | — | — | — |
| **—** | `2026-11-20_celeb-bezos-superheavy-lineup` | — | — | `cPtC7o9ixEY` | — | — | — |
| **—** | `2026-11-20_celeb-bezos-leo-blast` | — | — | `the4rz3fY70` | public | — | — |
| **—** | `2026-11-20_celeb-barra-parma-decouple` | — | — | `ouwdEWqruYA` | — | — | — |
| **—** | `2026-11-20_celeb-altman-ipo-anthropic` | — | — | `kqG-PW2kZzQ` | public | — | — |
| **—** | `2026-11-20_celeb-altman-dots-plus` | — | — | `2TmnvPgK2KU` | — | — | — |
| **—** | `2026-11-19_celeb-wolfe-swipe-private` | — | — | `auij80N5wGs` | — | — | — |
| **—** | `2026-11-19_celeb-spiegel-specs-teens` | — | — | `-s--C6ID1sI` | — | — | — |
| **—** | `2026-11-19_celeb-son-anthropic-regret` | — | — | `2r3jCTVUitw` | — | — | — |
| **—** | `2026-11-19_celeb-shotwell-five-hundred-moon` | — | — | `-tA9l3EJVsA` | public | — | — |
| **—** | `2026-11-19_celeb-ketchum-utility-merger` | — | — | `9niqCXRPbIY` | — | — | — |
| **—** | `2026-11-19_celeb-fraser-patch-downtime` | — | — | `5QybbKmWnqk` | — | — | — |
| **—** | `2026-11-19_celeb-dimon-credit-cockroaches-r2` | — | — | `DhIZObJrPxU` | — | — | — |
| **—** | `2026-11-19_celeb-dimon-credit-cockroaches` | — | — | `pSYnnhCYmYk` | — | — | — |
| **—** | `2026-11-19_celeb-cook-succession-chair-r2` | — | — | `oiMrZ2S2G9A` | public | — | — |
| **—** | `2026-11-19_celeb-cook-succession-chair` | — | — | `maBaO8zcCsM` | — | — | — |
| **—** | `2026-11-19_celeb-collison-tax-rails` | — | — | `-KshNHowEpM` | — | — | — |
| **—** | `2026-11-19_celeb-chesky-agent-housing` | — | — | `rR752hUutEM` | — | — | — |
| **—** | `2026-11-19_celeb-botin-dynasty-clients` | — | — | `1JgmBoEf_Vw` | — | — | — |

文稿過／登錄：`week_narration_pass.py`／`week_topic_register.py`（禁舊 `week_list_print`）。


---

## 頻道資產

- **channel_banner.png**：`ops/assets/channel/channel_banner.png`
- **channel_banner_text_only.png**：`ops/assets/channel/channel_banner_text_only.png`
- **folder_uri**：`ops/assets/channel`
- **profile_avatar_icon_only.png**：`ops/assets/channel/profile_avatar_icon_only.png`
- **video_watermark.png**：`ops/assets/channel/video_watermark.png`

### 頻道線上（同步線上數據）

- **同步**：`2026-11-30T14:56:45Z` ｜ token：`token_analytics.json`
- **頻道**：小秘書（`@小秘書007`）
- **訂閱**：0 ｜ **總觀看**：0 ｜ **上架片數**：0

### YPP／收益試探（給 PM）

管家同步時會**試探**能否讀 YouTube Analytics 的 `estimatedRevenue`（**不是** Studio 正式 YPP 審核 API）。
若頻道**尚未開通收益化／未入 YPP**，Google 常回 **401 Insufficient permission**——與 token 壞掉無關。

- **試探結果**：`likely_not_ypp_or_no_access`（**預期中**）
- **對 PM**：國際視野（B 頻道）現況＝**尚未達 YPP／未開收益**時的正常訊號；**不影響**逐片 views 與受眾同步。
- **怎麼確認**：Studio → **收益化**頁看是否已申請／審核中；達標後再跑 **同步線上數據** 試探應會變綠。
- **API 原文（節錄）**：401｜Insufficient permission to access this report（收益類指標）。

**公開門檻備註**（工人估算｜以 YouTube 官方當時規則為準）：
- 訂閱：現有 **0** ｜常見 Shorts 路徑參考 **1000**（尚差 **1000**）
- 90 天 Shorts 觀看參考門檻：**10,000,000**（本工人不代查 Studio 申請狀態）
- 門檻以 YouTube 當時官方為準；本工人不代替 Studio 申請狀態

**受眾近 28 日（摘要）**：
- 地區：—
- 年齡：13–17 歲 0.0%／18–24 歲 0.0%
- 流量：—

<details><summary>機器欄位（youtube_live 完整 JSON｜除錯用）</summary>

```json
{
  "synced_at": "2026-11-30T14:56:45Z",
  "channel": {
    "ok": true,
    "token": "token_analytics.json",
    "channel_id": "UCGWClg2WRO_UBmcy5D4fR3A",
    "title": "小秘書",
    "custom_url": "@小秘書007",
    "published_at": "2026-11-25T13:34:57.778674Z",
    "subscriber_count": 0,
    "hidden_subscriber_count": false,
    "view_count": 0,
    "video_count": 0,
    "privacy_status": "public",
    "is_linked": true,
    "made_for_kids": null,
    "long_uploads_status": "eligible"
  },
  "ypp_probe": {
    "status": "likely_not_ypp_or_no_access",
    "reason": "HttpError: <HttpError 401 when requesting https://youtubeanalytics.googleapis.com/v2/reports?ids=channel%3D%3DMINE&startDate=2026-11-02&endDate=2026-11-30&metrics=estimatedRevenue%2CestimatedAdRevenue%2CmonetizedPlaybacks&alt=json returned \"Insufficient permission to access this report.\". Details: \"",
    "estimated_revenue_usd": null,
    "window_days": 28
  },
  "ypp_gate": {
    "classic_or_shorts_subs_threshold": 1000,
    "shorts_views_90d_threshold": 10000000,
    "subscriber_count": 0,
    "subs_gap": 1000,
    "note": "門檻以 YouTube 當時官方為準；本工人不代替 Studio 申請狀態"
  },
  "audience": {
    "ok": true,
    "window_days": 28,
    "start": "2026-11-02",
    "end": "2026-11-30",
    "countries": [],
    "age_groups": [
      {
        "code": "age13-17",
        "label": "13–17 歲",
        "pct": 0.0
      },
      {
        "code": "age18-24",
        "label": "18–24 歲",
        "pct": 0.0
      },
      {
        "code": "age25-34",
        "label": "25–34 歲",
        "pct": 0.0
      },
      {
        "code": "age35-44",
        "label": "35–44 歲",
        "pct": 0.0
      },
      {
        "code": "age45-54",
        "label": "45–54 歲",
        "pct": 0.0
      },
      {
        "code": "age55-64",
        "label": "55–64 歲",
        "pct": 0.0
      },
      {
        "code": "age65-",
        "label": "65 歲以上",
        "pct": 0.0
      }
    ],
    "genders": [
      {
        "code": "female",
        "label": "女性",
        "pct": 0.0
      },
      {
        "code": "male",
        "label": "男性",
        "pct": 0.0
      },
      {
        "code": "userSpecified",
        "label": "由使用者指定",
        "pct": 0.0
      }
    ],
    "country_views_total": 0,
    "country_views_attributed": 0,
    "devices": [],
    "traffic": [],
    "subscribed_error": "HttpError: <HttpError 500 when requesting https://youtubeanalytics.googleapis.com/v2/reports?ids=channel%3D%3DMINE&startDate=2026-11-02&endDate=2026-11-30&metrics=views&dimensions=subscribedStatus&maxResults=25&sort=-views&alt=json returned \"An internal error has occurred.\". Details: \"[{'message': '",
    "subscribed": []
  }
}
```

</details>


---

## 郵件名單（DB｜會變動｜只改庫）

正本：`runs/OPS_CATALOG.json` → `roles`／`mail_lists`。改法：`python3 ops/flash_manifest.py --mail-list --role client --add a@b.com`

- **client**（客戶快覽）：（空）
- **investor**（投資人快覽）：（空）
- **admin**（管理者報表／上載通知）：（空）


---

## 文件指針

- **automation_pipeline**：`ops/system/docs/AUTOMATION_PIPELINE.md`
- **banned_words**：`ops/system/docs/BANNED_WORDS.md`
- **command_menu**：`ops/COMMAND_MENU.md`
- **content_direction**：`docs/CONTENT_DIRECTION.md`
- **handoff**：`runs/HANDOFF.md`
- **host_and_global**：`docs/HOST_AND_GLOBAL.md`
- **human_panorama**：`reports/PROJECT_RESOURCES.md`
- **machine_db**：`ops/template/WEEK/WEEK_CATALOG.json`
- **openart_toolchain**：`ops/assets/portraits/OPENART_TOOLCHAIN.md`
- **ops_catalog**：`runs/OPS_CATALOG.json`
- **portraits_index**：`ops/assets/portraits/INDEX.md`
- **product_sheet**：`docs/PRODUCT_SHEET.md`
- **rd_catalog**：`runs/RD_CATALOG.json`
- **rules_canon**：`docs/RULES_CANON.md`
- **week_catalog**：`ops/template/WEEK/WEEK_CATALOG.json`

---

## 機器讀寫

影片工序只認 `ops/template/WEEK/WEEK_CATALOG.json`；匯報只認 `ops/template/WEEK/WEEK_CATALOG.json`（分軌｜禁混 queue）。本 MD 給人掃讀；產線 `reports/PIPELINE_STATUS.html`｜生命週期 `ops/template/WEEK/reports/LIFECYCLE.html`；產品管理已撤。重跑管家會覆寫。

## 報表（口令刷新）

| 口令 | 檔 |
|------|-----|
| 影片產品｜產線 | `reports/PIPELINE_STATUS.html` |
| 影片列表（O25） | `ops/template/WEEK/reports/LIFECYCLE.html` |
