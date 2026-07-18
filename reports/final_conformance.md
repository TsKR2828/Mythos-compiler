# Mythos Compiler v1.4 Final Conformance

執行日：2026-07-18。最終版本：0.4.0。此報告彙整 spec v1.4 §13 的 P0-01～P0-14 與全部 P1；R1、R2、R3 已分別由 Fable 獨立驗收收貨，R4 等待外部驗收。

## 最終判定

本地交付基準為 **122 passed、coverage 91.75%、strict mypy 38 檔零錯誤、layering PASS、dependency PASS、schemas 相對 R3 manifest 零位元差異**。全部 P0 與適用 P1 均為 PASS；P1-08 依 v1.4 明文由 P0-14(a) 取代。自外部驗收開始前，不再擴充行為或修改交付內容。

## P0-01～P0-14

| 編號 | 最終狀態 | 可執行證據與判定輸出 |
| --- | --- | --- |
| P0-01 | PASS | `pytest tests/test_schema_validation.py tests/test_storage.py tests/test_audit_failures.py`；八 schema meta-validation、各 entry 寫入與全庫 audit 均綠。Seed E2E 的 `validate_all` 為 `PASS`。 |
| P0-02 | PASS | `pytest tests/test_ingest_license.py`：2 passed；unknown license 被拒且事件可稽核。 |
| P0-03 | PASS | `pytest tests/test_unit_roundtrip.py`：3 passed；所有測試 unit 以 char span 切回原文完全一致。 |
| P0-04 | PASS | `pytest tests/test_motif_import.py`：6 passed；checksum gate、46,302 守恆、62 malformed + 6 duplicate、23 章非空、零孤兒。 |
| P0-05 | PASS | `pytest tests/test_entry_lint.py tests/test_lint_edges.py`：ritual procedure evidence_ref 可解析；缺 evidence／懸空 range 被阻擋。 |
| P0-06 | PASS | `pytest tests/test_propp.py`：非法功能碼拒絕，順序問題只 warning，UP/DOWN roundtrip 正確。 |
| P0-07 | PASS | `pytest tests/test_atu_classifier.py`：11 passed；候選 basis 非空、最多五筆、低於 threshold 為 unclassified、human/machine 隔離。 |
| P0-08 | PASS | `pytest tests/test_intervals.py tests/test_temporal_lint.py`：六關係、邊界、null、X-06 false precision 全綠。 |
| P0-09 | PASS | `python scripts/check_layering.py` → `LAYERING PASS`。 |
| P0-10 | PASS | `pytest tests/test_dsl_fixtures.py`：FIND／COMPARE／SLICE／TRACE 四例可執行且每份 JSON 通過 query schema。 |
| P0-11 | PASS | `pytest tests/test_slice_coverage.py`：coverage 點名所有未納入 entry，分 missing claim／interval unsatisfied。 |
| P0-12 | PASS | `pytest tests/test_idempotent.py`：3 passed；重複 checksum 無重複寫入，dry-run 無檔案或 DB side effect。 |
| P0-13 | PASS | `pytest tests/test_slice_seed.py`：attested -299 恰 Seed05；extant -299 恰 Seed01；各排除其餘九筆並逐筆點名。 |
| P0-14 | PASS | `pytest tests/test_dsl_seed.py`：FIND 恰 Seed02+04；COMPARE A1010 恰 Seed05／mesopotamian:1／`Deluge`；SLICE 恰 Seed05；TRACE A1010 恰自身。 |

## P1-01～P1-08

| 編號 | 最終狀態 | 可執行證據與判定輸出 |
| --- | --- | --- |
| P1-01 | PASS | `python -m mypy src/mythos` → 38 source files、零錯誤。 |
| P1-02 | PASS | `python -m pytest --cov=mythos --cov-report=term-missing` → 91.75%，高於 85%；CLI shell 依設定排除，L2/L3/L4 均納入。 |
| P1-03 | PASS | `pytest tests/test_motif_import.py tests/test_audit_failures.py`：quarantine 保存 source row、reason、raw JSON，可依 checksum 重試且 audit 守恆。 |
| P1-04 | PASS | `python scripts/build_atu_baseline.py --check`：v2 top-3 1,360/1,492 = 91.1528%，等於版本化新基線；報告與 config byte-reproducible。 |
| P1-05 | PASS | `python scripts/build_golden.py --check`：1,492 + 26 = 1,518，182 型，每筆保留 source/provenance，清洗後 contamination pattern 零命中。 |
| P1-06 | PASS | `pytest tests/test_slice_seed.py`：-299 報告非空，精確結果與 v1.3 寫死 seed expectation 一致，無時代錯置。 |
| P1-07 | PASS | `pytest tests/test_query.py::test_parser_reports_multiline_error_location` 與 negative matrix：所有語法錯誤含行、列、expected token。 |
| P1-08 | PASS（由 P0-14(a) 取代） | v1.4 §13 明文 superseded；P0-14(a) 的煙供 FIND 精確兩筆已通過。 |

## 可重現生成物

| 生成物 | Check 指令 | 最終摘要 |
| --- | --- | --- |
| golden fixture／manifest | `python scripts/build_golden.py --check` | source SHA `5214f2…41ba1`；fixture SHA `832e29…a6e62b`；1,492 eligible、26 excluded、182 types |
| ATU rules／baseline | `python scripts/build_atu_baseline.py --check` | config SHA `68081a…51385`；grid SHA `94f8f9…332cc`；108 combinations |
| schema 防篡改 | 重算 `schemas/*.json` SHA256 與 `reports/r3_schema_manifest.sha256` 比對 | 8/8 `OK`，零差異 |
| seed package | `pytest tests/test_slice_seed.py` | 11 checksum files；10 documents／10 entries；二次建置全 skip |

## CLI 與版本相容

`init`、`ingest`、`import-motifs`、`import-atu-skeleton`、`entry add|show|lint`、`validate`、`stats`、`annotate`、`classify`、`slice`、`query` 均為實作指令，無 placeholder。R2 annotate、R3 slice、R4 query 的正典參數排列已在隔離 CPython 3.10.20、3.11、3.12.13 各跑三項並各得 `3 passed`；主套件在 Python 3.13.3 全跑以捕捉較新 runtime 回歸。

## 防篡改與範圍

- `schemas/` 八檔與 Fable 驗收的 R3 基準逐位元一致；本輪沒有 schema 變更。
- `DEVLOG.md` 沒有 Codex 變動；原始 `input/golden_source/aft.csv`、Motif-Index、seed text／entry package 未修改。
- §14.2 白名單未擴張，沒有 parser generator；runtime dependency 仍只使用既有 jsonschema、lxml、pydantic、PyYAML。
- Web viewer、ML、擴充語料與任何第五個 DSL 動詞均未實作，留待新規格。

## 外部驗收入口

```console
python -m pip install -e ".[dev]"
python -m pytest --cov=mythos --cov-report=term-missing
python -m mypy src/mythos
python scripts/check_layering.py
python scripts/check_dependencies.py
python scripts/build_golden.py --check
python scripts/build_atu_baseline.py --check
pytest -q tests/test_dsl_fixtures.py tests/test_dsl_seed.py
```

本報告是自我稽核，不取代 Fable 的獨立沙盒驗收判決。
