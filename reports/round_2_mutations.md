# R2 Mutation Proof

執行日：2026-07-17。三項均實際修改產品程式、執行單一指定測試觀察非零 exit code，隨即還原同一邏輯並重跑轉綠。測試、generated fixture 與 frozen schemas 未在 mutation 中修改。

## Mutation 1 — P0-06 非法 Propp 代碼拒收

- 產品碼：`src/mythos/morphology/propp.py`
- 刻意破壞：非法代碼不再 raise，靜默回傳合法代碼 `B`。
- 指令：`pytest -q tests/test_propp.py::test_illegal_propp_code_is_rejected`
- 轉紅證據：exit `1`；`Failed: DID NOT RAISE <class 'mythos.errors.MorphologyError'>`；`1 failed in 0.57s`。
- 還原證據：同指令 exit `0`；`1 passed in 0.21s`。

## Mutation 2 — P0-07 低信心 unclassified 門檻

- 產品碼：`src/mythos/morphology/atu_classifier.py`
- 刻意破壞：刪除「最高候選分數低於 threshold」分支，只在完全沒有候選時輸出 unclassified。
- 指令：`pytest -q tests/test_atu_classifier.py::test_low_confidence_and_no_evidence_are_unclassified`
- 轉紅證據：exit `1`；期望 `unclassified`，實得 `classified`；`1 failed in 0.31s`。
- 還原證據：同指令 exit `0`；`1 passed in 0.27s`。

## Mutation 3 — P1-05 golden corpus 守恆

- 產品碼：`src/mythos/morphology/golden.py`
- 刻意破壞：把最低 trimmed text 長度由 300 改為 297，使一筆原本排除的 297 字元資料錯誤入選。
- 指令：`pytest -q tests/test_golden.py::test_golden_builder_checksum_counts_provenance_and_conservation`
- 轉紅證據：exit `1`；builder 回報 `observed source/eligible/excluded/types=(1518, 1493, 25, 182), expected=(1518, 1492, 26, 182)`；`1 failed in 0.59s`。
- 還原證據：同指令 exit `0`；`1 passed in 0.51s`。

## 還原後狀態

三處 mutation 已全部移除。最終產品狀態另由 `reports/round_2_conformance.md` 的全量 suite、生成器 `--check`、mypy 與 schema manifest 比對證明。
