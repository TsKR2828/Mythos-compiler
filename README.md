# Mythos Compiler

Mythos Compiler 將可授權的神話、宗教文本與儀軌資料匯入可回溯的 SQLite/FTS5 語料庫。本版本依規格 v1.5 涵蓋 L0 儲存、L1 語料、L2 形態學、L3 時空查詢、L4 受限比較 DSL，以及 R5 的離線靜態閱覽站匯出。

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

預設資料庫是 `data/mythos.db`，可用環境變數 `MYTHOS_DB` 指到另一個位置。R1 的 init／匯入指令接受 `--dry-run`；dry run 不建立資料庫、log 或 quarantine 檔。

## CLI

```console
mythos init
mythos ingest --source <dir> --platform gutenberg|sacred_texts|cbeta|manual
mythos import-motifs --file input/motif_index/tmi.csv
mythos import-atu-skeleton --file <json-or-csv>
mythos entry add <entry.json>
mythos entry show --id <entry_id>
mythos entry lint [--id <entry_id>]
mythos validate --all
mythos stats
mythos annotate propp --entry <entry_id> a B C UP D E F
mythos annotate motif --entry <entry_id> A1010 B640.1
mythos annotate atu --entry <entry_id> 300 425C
mythos classify atu --entry <entry_id> [--include-machine]
mythos query "FIND ritual WHERE purpose=offering AND medium=smoke ACROSS cultures" --out json
mythos query "COMPARE motif(A1010) BY culture_area" --out md
mythos slice --year -299 --mode attested|extant
mythos export-site --out-dir docs/
```

一般文本匯入可在來源檔旁放置 `<檔名>.metadata.json`。欄位沿用 `source_document` schema，但 `doc_id`、`ingested_at`、`checksum_sha256` 由匯入器產生；`content_file` 可用於目錄層級的 `manifest.json`。Sacred Texts 必須逐檔明載非 `unknown` 授權，否則依規格拒收。Gutenberg 與 CBETA 會使用規格授權表的來源預設值，但 sidecar 可補齊書目資訊。

Motif-Index 的唯一合法輸入 checksum 受硬性閘門保護。R1 發現的重複數與 BOM 規格矛盾已由 Fable 裁決並在 v1.1 修正；歷史證據保留於 `BLOCKED.md` 與 R1 報告。

## R2 morphology 與 golden corpus

Propp 內部以 `UP`／`DOWN` 儲存，CLI 顯示為 `↑`／`↓`。順序倒置是 warning，非法代碼才拒收。人工註記預設可見；rule-based ATU classifier 只寫 machine layer，不會覆寫人工 ATU、motif 或 Propp。

```console
python scripts/build_golden.py --check
python scripts/build_atu_baseline.py --check
pytest -q tests/test_propp.py tests/test_atu_classifier.py tests/test_golden.py
```

`input/golden_source/aft.csv` 與 `tests/golden/` 衍生 fixture 依 CC BY-NC-SA 4.0 從嚴認定，只用於測試與 baseline，禁止匯入 `data/mythos.db`。v1.4 在 raw-text eligibility 固定後移除 ATU 索引編輯句，並以清洗後的 1,492 則 fixture 重導規則；v1／v2 可重現權重、限制與 top-1/top-3 指標見 `reports/atu_baseline.md`。

## R3 spacetime 與示範種子

L3 提供六種區間關係、§8.2 `attested`／`extant` 語意、SQLite culture-area 索引，以及同時含結構化 JSON 與 Markdown 的 SLICE 報告。coverage 會逐筆列出未納入的 entry ID，並區分缺少所需 claim 與 interval 不符合。

```console
mythos init
python scripts/build_seed.py
mythos slice --year -299 --mode attested
pytest -q tests/test_intervals.py tests/test_temporal_lint.py tests/test_slice_coverage.py tests/test_slice_seed.py
```

`build_seed.py` 先驗 `input/SHA256SUMS.txt` 的 11 筆登記值，再以 manual study 文件匯入十份館員筆記，把全檔 char span 決定性轉成 unit-local provenance，最後經 schema 與 lint 閘門寫入十筆條目；重跑只會跳過相同內容。

## R4 query DSL

L4 只接受 `FIND`、`COMPARE`、`SLICE`、`TRACE` 四個動詞；完整 EBNF 見 `docs/dsl-grammar.ebnf`。Parser 是零額外依賴的手寫遞迴下降實作，語法錯誤會指出行、列與期望 token。`--out json` 先通過 frozen `query_result.schema.json` 才輸出；`--out md` 固定包含標題、來源附註、生成時間與原查詢。

```console
mythos query "SLICE year=-299 mode=attested" --out json
mythos query "TRACE motif FROM ent_01SEED05000000000000000000" --out md
pytest -q tests/test_dsl_fixtures.py tests/test_dsl_seed.py tests/test_cli_r4.py
```

R4 完成後專案進入 v1.x 維護狀態；ML 分類與語料擴充仍屬另立規格的 P2。

## R5 離線閱覽站

`export-site` 讀取目前的 SQLite 資料庫，輸出四個純 HTML/CSS/JavaScript 頁面：館藏、任意年份 SLICE、23 章 Motif-Index 與來源／授權資訊。資料經 `window.MYTHOS_*` 賦值檔載入，不使用 `fetch()`、外部字型、前端套件或 CDN，因此可以直接以 `file://` 開啟，也能從 GitHub Pages 的 main `/docs` 發佈。

```console
mythos init
mythos import-motifs --file input/motif_index/tmi.csv
python scripts/build_seed.py
mythos export-site --out-dir docs/
```

每章 motif 檔在匯出時強制小於 2 MB。只有 CC BY 4.0 的 Motif-Index 與館員自撰 seed metadata 可以進站；1,492 筆 golden fixture 的篇名與 80 字全文前綴會在整個輸出上接受授權黑名單掃描，命中即中止。repo 內 `docs/` 是可直接發佈的實際匯出，待 R5 外部驗收收貨後再於 GitHub Pages 啟用。
