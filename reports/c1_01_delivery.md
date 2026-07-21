# C1-01 Delivery

執行日：2026-07-21。協定：repo 根目錄 `content-pipeline-c1.md`。範圍：只登記並匯入《荊楚歲時記》正月段 source document；不新增 entry。

## 完整性與血統

| 項目 | 結果 |
| --- | --- |
| 原文路徑 | `input/c1_corpus/jingchu_suishiji/jingchu_zhengyue.txt` |
| 編碼 | UTF-8 PASS；1,383 bytes |
| 實測 SHA256 | `0892bd3030ec5728a2890bfdce8842cd3810fd37a334d07140243a0ccc969896` |
| 協定登記 SHA256 | `0892bd3030ec5728a2890bfdce8842cd3810fd37a334d07140243a0ccc969896` |
| 比對 | 完全一致，未修改原文湊數 |
| 登記 | 已寫入 `input/SHA256SUMS.txt` 與 `DEVLOG.md` 資料血統表 |

manual importer 依既有硬性授權閘門要求 explicit metadata；`jingchu_zhengyue.txt.metadata.json` 僅轉錄原文首兩行已明載的書名、作者、維基文庫公有領域來源與提供日期，未改原文內容。

## Ingest

指令：

```console
python -m mythos ingest --source input/c1_corpus/jingchu_suishiji --platform manual
```

結果：

```text
status              imported
imported             1
rejected             0
skipped              0
warning              0
checksum             0892bd3030ec5728a2890bfdce8842cd3810fd37a334d07140243a0ccc969896
source_document id   doc_7KP2J1TDC7Y5F0HFCZME2S7CP8
new text_units       2
ingested_at          2026-07-21T23:56:41+08:00
ingest log           data/ingest_log/ingest_20260721_235641.json
```

新 source document metadata：`primary_text`、`zh`、`public_domain`、manual platform；authors 為宗懍與杜公瞻（注）。

## Validate 與 Stats

`python -m mythos validate --all`：`PASS`，errors 0；唯一 warning 為既有 `BLOCKED-1` Motif-Index 規格勘誤，非 C1 新問題。

| 計數 | 匯入前 | 匯入後 | 增量 |
| --- | ---: | ---: | ---: |
| source_documents | 10 | 11 | +1 |
| text_units | 24 | 26 | +2 |
| entries | 10 | 10 | 0 |
| motifs | 46,949 | 46,949 | 0 |
| schemas | 8 | 8 | 0 |

新增 text_unit id 清單：

```text
unit_0X0Z4TMTWYSSG5NR7XKXFKR0MX
unit_4X8G9ZHY1T31NZHZGGJZXXV0PB
```

`mythos stats` 另確認 entries_by_type 維持 calendar_custom 3、narrative 3、ritual 4；本批沒有新增任何 entry。

## 交付邊界

本批新增擁有者提供的 C1 協定、原文、必要 manual metadata sidecar 與本報告，並只修改 `input/SHA256SUMS.txt`、`DEVLOG.md` 的血統登記。`schemas/`、引擎、站點、既有資料輸入與既有 entry 均未修改。
