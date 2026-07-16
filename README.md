# Mythos Compiler

Mythos Compiler 將可授權的神話、宗教文本與儀軌資料匯入可回溯的 SQLite/FTS5 語料庫。本版本是規格 v1.0 的 R1 實作，只涵蓋 L0 儲存層與 L1 語料層；L2–L4 介面會明確拒絕執行，留待後續輪次。

## 環境

- Python 3.10+
- SQLite 必須含 FTS5
- 第三方套件僅使用規格 §14.2 白名單；`setuptools` 只作 Python 封裝建置工具

```console
python -m pip install -e ".[dev]"
mythos init
mythos validate --all
pytest
python scripts/check_layering.py
```

預設資料庫是 `data/mythos.db`，可用環境變數 `MYTHOS_DB` 指到另一個位置。所有資料寫入指令接受 `--dry-run`；dry run 不建立資料庫、log 或 quarantine 檔。

## R1 CLI

```console
mythos init
mythos ingest --source <dir> --platform gutenberg|sacred_texts|cbeta
mythos import-motifs --file input/motif_index/tmi.csv
mythos import-atu-skeleton --file <json-or-csv>
mythos entry add <entry.json>
mythos entry show --id <entry_id>
mythos entry lint [--id <entry_id>]
mythos validate --all
mythos stats
```

一般文本匯入可在來源檔旁放置 `<檔名>.metadata.json`。欄位沿用 `source_document` schema，但 `doc_id`、`ingested_at`、`checksum_sha256` 由匯入器產生；`content_file` 可用於目錄層級的 `manifest.json`。Sacred Texts 必須逐檔明載非 `unknown` 授權，否則依規格拒收。Gutenberg 與 CBETA 會使用規格授權表的來源預設值，但 sidecar 可補齊書目資訊。

Motif-Index 的唯一合法輸入 checksum 受硬性閘門保護。已知規格與該檔實際重複數不一致，詳見 `BLOCKED.md`；實作不會捏造資料來湊數。

