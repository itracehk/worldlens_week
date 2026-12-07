# 資源說明｜RES-04

| 欄位 | 必填 | 值 |
|------|:----:|-----|
| **resource_id** | ✓ | `RES-000005` |
| **kind** | ✓ | `portrait` |
| **title** | ✓ | {{SUBJECT}} |
| **alias** | ✓ | {{SUBJECT}}｜Elon Musk｜Tesla／SpaceX |
| **description** | ✓ | OpenArt 自有頭像｜出片圓框／TTS；禁同人重畫。 |
| **primary_file** | ✓ | `source.jpg` |
| **source_uri** |  | — |
| **license** | ✓ | 自有製作資產（OpenArt）｜禁重做 |
| **acquisition** | ✓ | `製作` |
| **lib_id** |  | — |
| **library_slug** | ✓ | `{{LIBRARY_SLUG}}` |
| **related_slug** | ✓ | `{{LIBRARY_SLUG}}` |
| **reuse_key** |  | — |
| **openart_history_id** |  | — |
| **openart_resource_id** |  | — |
| **added_at** |  | — |
| **notes** |  | 同夾：`PROMPT.txt`、`ATTRIBUTION.txt`、`_src_*` |

## 重用

```bash
cp resources/portraits/{{LIBRARY_SLUG}}/portrait.jpg goods/week/<slug>/assets/portrait.jpg
echo {{LIBRARY_SLUG}} > goods/week/<slug>/assets/portrait_library_slug.txt
```

**模型（備註）：** `** OpenArt`


---
**集內：** `resource_id` 以 compose `RES-04` 為準； `primary_file`＝`RES-04.svg`； `lib_id`＝`RES-000005`
