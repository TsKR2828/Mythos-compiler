# R1 Mutation Proof

執行日：2026-07-16。每項均實際修改產品程式、執行指定測試觀察非零 exit code，再還原同一行並重跑轉綠。測試本身與 frozen schemas 均未修改。

## Mutation 1 — P0-02 license gate

- 產品碼：`src/mythos/corpus/ingest.py`
- 刻意破壞：把 `metadata.license == "unknown"` 改成不可能的 sentinel，使未知授權繞過拒收。
- 指令：`pytest -q tests/test_ingest_license.py::test_unknown_sacred_text_license_is_rejected_and_logged`
- 轉紅證據：exit `1`；`assert event["counts"]["rejected"] == 1` 實得 `0`；`1 failed in 0.48s`。
- 還原證據：同指令 exit `0`；`1 passed in 0.36s`。

## Mutation 2 — P0-03 reversible text units

- 產品碼：`src/mythos/corpus/splitter.py`
- 刻意破壞：在每個 unit 的切片文字尾端附加 `__MUTATION__`，使 offset 無法切回相同原文。
- 指令：`pytest -q tests/test_unit_roundtrip.py::test_english_spans_roundtrip_with_crlf_and_long_paragraph`
- 轉紅證據：exit `1`；`assert all(raw[char_start:char_end] == text ...)` 實得 `False`；`1 failed in 0.36s`。
- 還原證據：同指令 exit `0`；`1 passed in 0.23s`。

## Mutation 3 — P0-04 Motif checksum gate

- 產品碼：`src/mythos/corpus/importers/motif_index.py`
- 刻意破壞：令 checksum 比對條件恆為 false，使未登記檔案進入 parser。
- 指令：`pytest -q tests/test_motif_import.py::test_checksum_gate_rejects_any_other_file`
- 轉紅證據：exit `1`；預期 `MotifChecksumError`，實際未經 gate 而走到 `SourceFormatError: unexpected Motif-Index columns`；`1 failed in 0.47s`。
- 還原證據：同指令 exit `0`；`1 passed in 0.93s`。

## 還原後狀態

三處 mutation 均已移除；最終全量測試與型別檢查會在 `round_1_conformance.md` 登記。

