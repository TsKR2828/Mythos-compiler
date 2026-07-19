# R5 Mutation Proof

執行日：2026-07-19～20。三項均實際修改產品程式、執行指定 P0 測試觀察非零 exit code，再以精確反向 patch 還原並重跑轉綠。測試、schemas、golden fixture、seed 與 Motif-Index 輸入均未在 mutation 中修改。

## Mutation 1 — P0-16 SLICE 跨語言一致

- 產品碼：`src/mythos/site/static/assets/slice-core.js`
- 刻意破壞：把 attested 的 `claim.interval.end <= year` 反轉為 `>= year`。
- 指令：`python -m pytest -q tests/test_slice_parity.py`
- 轉紅證據：exit `1`；七個 attested 年份全部 included set 不一致，extant 七例維持綠；`7 failed, 7 passed in 17.36s`。
- 還原證據：同指令 exit `0`；七個年份 × 兩模式的匯出 JS／Python included 與具名 excluded 全部相同；`14 passed in 16.89s`。

## Mutation 2 — P0-17 golden 全文黑名單

- 產品碼：`src/mythos/site/exporter.py`
- 刻意破壞：停用 `text[:80]` 是否存在於輸出檔的判斷，保留 title 判斷不動。
- 指令：`python -m pytest -q tests/test_export_license.py::test_license_gate_intercepts_a_golden_text_prefix`
- 轉紅證據：exit `1`；測試注入第一筆 golden 80 字 prefix 後，原應拋出的 `SiteLicenseError` 未發生；`1 failed in 15.19s`。
- 還原證據：同指令 exit `0`；80 字 prefix 與 tale title 兩種注入均由 gate 攔截；`1 passed in 16.35s`。

## Mutation 3 — P0-18 Pages／file:// 完整性

- 產品碼：`src/mythos/site/exporter.py`
- 刻意破壞：移除 `.nojekyll` 的生成與產物登記。
- 指令：`python -m pytest -q tests/test_export_offline.py::test_export_is_file_protocol_safe_and_complete`
- 轉紅證據：exit `1`；`(site_export_dir / ".nojekyll").is_file()` 為 false；`1 failed in 15.90s`。
- 還原證據：同指令 exit `0`；`.nojekyll`、四個 HTML、資料 script 標籤、零 `fetch(` 與零外部資源一併通過；`1 passed in 18.50s`。

## 還原後狀態

三處 mutation 已全部移除。最終全量 suite、coverage、mypy、layering、dependency、生成器重現、跨 Python CLI 與 schema 雜湊稽核記錄於 `reports/round_5_conformance.md`。
