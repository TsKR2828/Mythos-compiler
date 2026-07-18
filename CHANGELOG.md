# Changelog

## [0.4.0] - 2026-07-18

### R4

- 以手寫 lexer／遞迴下降 parser 落實 frozen §9 EBNF，只接受 FIND、COMPARE、SLICE、TRACE；拒絕語法糖與額外動詞，錯誤含行、列與期望 token。
- 實作四動詞 executor、culture-area 彙整、motif／ATU 庫內追蹤、L3 SLICE 復用，以及通過 frozen `query_result.schema.json` 的 JSON envelope。
- 接通 `mythos query "<DSL>" [--out md|json]`；Markdown 固定回顯標題、來源附註、生成時間、原查詢，所有 CLI placeholder 清除，版本提升至 0.4.0。
- 依 v1.4 在 raw eligibility 後做句級 AFT 清洗，重建 1,492 筆 fixture 與 182 型 config；top-1 為 1,248、top-3 為 1,360、unclassified 為 0，並在 baseline 保留 v1 uncleaned 數據與實測差異說明。
- 新增 P0-10／P0-14 精確 seed fixture、schema output、parser negative、located error 與 query CLI 防回歸測試；全套 122 項，L4 正式納入 coverage。
- schemas 八檔相對 R3 manifest 零位元變動；無新增依賴、未修改 DEVLOG，R1–R3 對外行為保持回歸全綠。
- 新增 `reports/round_4_conformance.md`、`reports/final_conformance.md` 與三項真實紅→綠 `reports/round_4_mutations.md`。

## [0.3.0] - 2026-07-17

### R3

- 實作 `src/mythos/spacetime/intervals.py` 六種區間關係與相等／未知端點處理，並把 X-06 單點假精確規則接入所有 entry 新增與更新寫入閘門。
- 實作 §8.2 `attested`／`extant` 判定、SQLite `culture_area` expression index，以及按文化區與 entry type 分組的 SLICE JSON／Markdown 報告；coverage 逐筆列出 `missing_claim` 或 `interval_unsatisfied`。
- 接通 `mythos slice --year <int> --mode attested|extant`，新增 Python 3.10–3.12 相容的正典參數排列防回歸測試，版本提升至 0.3.0。
- 新增 manual study 匯入 adapter 與 `scripts/build_seed.py`：11 檔 checksum 閘門、十份館員筆記匯入、file+char → unit-local char provenance、schema/lint 驗證與十筆 entry idempotency。
- 依 v1.3 唯一授權變更，在三份既有 entry schema 的 `cultureArea` enum 與版本化 config 加入 `himalaya_tibetan`；其餘五份 schema 位元不變，換發 `reports/r3_schema_manifest.sha256`。
- 納入 R3 輸入封包與規格／驗收前置文件；種子文字、條目欄位與時間主張保持原始 checksum，Codex 未編輯 `DEVLOG.md`。
- 更新 `README.md` 與 `ROADMAP.md` 的 v1.3、R2 收貨、R3 待外部驗收、seed builder 與 SLICE 操作說明。
- 新增 15 項 R3 測試；全套 102 passed，coverage 91.11%，strict mypy、layering、dependency、seed E2E 與 schema 差異稽核全綠。
- 新增 `reports/round_3_conformance.md` 與三項真實紅→綠 `reports/round_3_mutations.md`（含 P0-13）。

## [0.2.0] - 2026-07-17

### R2

- 實作 `src/mythos/morphology/`：Propp 31 功能受控詞彙、UP/DOWN 內部格式、非法拒收與非阻擋順序警告。
- 實作 human/machine annotation layer 儲存與檢索；ATU classifier 絕不覆寫人工 motif、Propp 或 ATU。
- 實作三通道 ATU rule-based scorer：motif、Propp fragment、FTS5 keyword；候選最多五筆且皆附 basis，低於門檻輸出 unclassified。
- 加入 AFT checksum-gated golden builder，產出 1,492 則 `tests/golden` fixtures；26 則短文排除，守恆 1,492 + 26 = 1,518，182 型別。
- 加入 108 組 grid search 與可重現 `reports/atu_baseline.md`；top-1 83.6461%、top-3 91.0188%、unclassified 0%。
- 把 `mythos annotate propp|motif|atu` 與 `mythos classify atu` 由 placeholder 接上 L2，版本提升至 0.2.0。
- 新增 23 項 R2 測試；全套 86 passed，coverage 91.78%，strict mypy、layering、dependency 與 R1 schema manifest 比對全綠。
- 新增 `reports/round_2_conformance.md` 與三項真實紅→綠 `reports/round_2_mutations.md`。

## [0.1.0] - 2026-07-16

### R1

- 新增 `pyproject.toml`、`README.md`、`.gitignore` 與 `config/*.yaml`。
- 新增 `schemas/` 八份 Draft 2020-12 JSON Schema，完成後依 X-01 凍結。
- 新增 `src/mythos/storage/`：SQLite schema version gate、FTS5、schema registry 與交易式資料存取。
- 新增 `src/mythos/corpus/`：Gutenberg、Sacred Texts、CBETA TEI、Motif-Index、ATU 骨架匯入，可逆 splitter、ingest log 與 entry lint。
- 新增 `src/mythos/cli.py`：`init`、`ingest`、`import-motifs`、`import-atu-skeleton`、`entry add|show|lint`、`validate`、`stats`；後輪指令只保留明確的 `NotImplementedError` 邊界。
- 新增 `scripts/check_layering.py`、`scripts/check_dependencies.py` 與 `tests/` 63 項測試；`mypy --strict` 通過，R1 非 CLI 殼層 coverage 93.29%。
- 新增 `reports/round_1_conformance.md` 與 `reports/round_1_mutations.md`。
- 記錄已登記 Motif-Index 輸入與規格的可重現矛盾；未修改 `DEVLOG.md`。

### Generated artifacts (not versioned)

- `data/mythos.db`、`data/ingest_log/ingest_*.json`、`data/quarantine/motif_index_*.jsonl` 由 CLI 決定性產生並由 `.gitignore` 排除。
