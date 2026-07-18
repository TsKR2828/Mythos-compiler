# R4 Mutation Proof

執行日：2026-07-18。三項均實際修改產品程式、執行指定測試觀察非零 exit code，再以精確反向 patch 還原並重跑轉綠。測試、schemas、fixture 與 seed 輸入未在 mutation 中修改。

## Mutation 1 — P0-14 FIND 的 AND 語意

- 產品碼：`src/mythos/compare/engine.py`
- 刻意破壞：把 FIND 多條 condition 的 `all(...)` 改為 `any(...)`，使規格的 AND 被錯當成 OR。
- 指令：`python -m pytest -q tests/test_dsl_seed.py`
- 轉紅證據：exit `1`；P0-14 期望 Seed02 + Seed04，實得首筆 Seed01 且額外多兩筆（包含 Seed03）；`1 failed in 2.25s`。
- 還原證據：同指令 exit `0`；`1 passed in 1.22s`。

## Mutation 2 — P1-07 語法錯誤欄位定位

- 產品碼：`src/mythos/compare/dsl.py`
- 刻意破壞：錯誤 formatter 將實際 `column` 人為加一。
- 指令：`python -m pytest -q tests/test_query.py::test_parser_reports_multiline_error_location`
- 轉紅證據：exit `1`；第二行首字 `OR` 被錯報為 `line 2, column 2`，未符合正確的 `line 2, column 1: expected ...`；`1 failed in 0.36s`。
- 還原證據：同指令 exit `0`；`1 passed in 0.24s`。

## Mutation 3 — §7.4 golden 句級清洗

- 產品碼：`src/mythos/morphology/golden.py`
- 刻意破壞：把保留「未命中污染 pattern」的條件反轉，變成只保留污染句。
- 指令：`python -m pytest -q tests/test_golden.py::test_golden_cleaning_removes_whole_contaminated_sentences_only`
- 轉紅證據：exit `1`；預期保留兩句敘事，實得僅 `See Aarne and Thompson, Type 300.`；`1 failed in 0.16s`。
- 還原證據：同指令 exit `0`；`1 passed in 0.07s`；接續 `python scripts/build_golden.py --check` exit `0`，fixture SHA256 恢復 `832e29de…a6e62b`。

## 還原後狀態

三處 mutation 已全部移除。最終全量 suite、mypy、layering、dependency、生成器重現與 schema 雜湊稽核記錄於 `reports/round_4_conformance.md`。
