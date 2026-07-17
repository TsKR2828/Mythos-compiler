# R3 Mutation Proof

執行日：2026-07-17。三項均實際修改產品程式、執行單一指定測試觀察非零 exit code，隨即以精確反向 patch 還原並重跑轉綠。測試、種子封包與 schemas 未在 mutation 中修改。

## Mutation 1 — P0-08 相等端點

- 產品碼：`src/mythos/spacetime/intervals.py`
- 刻意破壞：把 `before` 的嚴格 `<` 改為 `<=`，讓相接端點同時被誤判為 before。
- 指令：`pytest tests/test_intervals.py::test_equal_endpoints_are_adjacent_not_strictly_ordered -q`
- 轉紅證據：exit `1`；`assert not before(left, right)` 失敗，實得 `True`；`1 failed in 0.16s`。
- 還原證據：與另兩項還原後一併重跑，exit `0`；三項共 `3 passed in 1.32s`。

## Mutation 2 — P0-08 / X-06 假精確年份

- 產品碼：`src/mythos/storage/validation.py`
- 刻意破壞：把單點 day/year 的唯一允許等級由 A 錯改為 B。
- 指令：`pytest tests/test_temporal_lint.py::test_x06_false_precision_is_rejected_by_lint_and_direct_write -q`
- 轉紅證據：exit `1`；B 級單點年份未產生 `false_precision`，findings 實得空集合；`1 failed in 0.50s`。
- 還原證據：與另兩項還原後一併重跑，exit `0`；三項共 `3 passed in 1.32s`。

## Mutation 3 — P0-13 attested 語意

- 產品碼：`src/mythos/spacetime/slice.py`
- 刻意破壞：把 §8.2 的 `interval.end <= year` 反轉為 `>=`。
- 指令：`pytest tests/test_slice_seed.py::test_seed_slice_has_exact_p0_13_results -q`
- 轉紅證據：exit `1`；attested 首筆錯成 `ent_01SEED10…` 且多出四筆，未得到唯一 `ent_01SEED05…`；`1 failed in 1.20s`。
- 還原證據：與另兩項還原後一併重跑，exit `0`；三項共 `3 passed in 1.32s`。

## 還原後狀態

三處 mutation 已全部移除。`git diff --check` 同次執行通過；最終全量 suite、mypy、layering、dependency、seed E2E 與 schema 差異稽核記錄於 `reports/round_3_conformance.md`。
