# R4 Conformance Report

規格：Mythos Compiler v1.4。輪次：R4（L4 + L5 收尾）。執行環境：Windows、Python 3.13.3、SQLite 3.49.1 + FTS5；正典 CLI 解析另於隔離 Python 3.10.20、3.11、3.12.13 實跑。執行日：2026-07-18。R3 已驗收基線 commit：`73885be32beec0a0cad583ee5f5a835de63265c0`。

## 結論

R4 已完成 frozen §9 EBNF、手寫 lexer／遞迴下降 parser、FIND／COMPARE／SLICE／TRACE executor、schema-validated JSON、規格化 Markdown 與 `mythos query` CLI；所有 placeholder 已移除。§7.4 golden v2 清洗、規則重導與新 baseline 已完成，v1 uncleaned 數據保留。R1–R3 回歸、P0-14 精確 seed 結果、strict mypy、coverage、layering、依賴白名單及 frozen schema 稽核全綠。

## R4 P0 驗收

| 編號 | 驗收指令／證據 | 實際輸出摘要 | 判定 |
| --- | --- | --- | --- |
| R1–R3 P0 回歸 | `python -m pytest --cov=mythos --cov-report=term-missing` | 全套 `122 passed`；既有 L0–L3 行為零退化 | PASS |
| P0-10 | `pytest -q tests/test_dsl_fixtures.py` | §9.2 四動詞皆可執行；四份 JSON 均通過 frozen `query_result.schema.json` | PASS |
| P0-11 | `pytest -q tests/test_slice_coverage.py` | 3 passed；SLICE coverage 保留逐 entry exclusion 與缺 claim／區間不符原因 | PASS |
| P0-12 | `pytest -q tests/test_idempotent.py` | 3 passed；同 checksum 跳過，dry-run 無 DB／log／quarantine 寫入 | PASS |
| P0-14 | `pytest -q tests/test_dsl_seed.py` | FIND 恰 Seed02+04；COMPARE A1010 恰 mesopotamian:1 Seed05 且 label `Deluge`；SLICE 恰 Seed05；TRACE A1010 分布恰 Seed05 自身 | PASS |
| CLI 正典排列 | 隔離 Python 3.10／3.11／3.12 各跑 R2–R4 canonical parse tests | 每個 runtime 均 `3 passed`；包含 `query "<DSL>" --out md` | PASS |
| X-02 | `python scripts/check_dependencies.py` | `DEPENDENCY CHECK PASS`；未新增依賴 | PASS |
| X-01 frozen schemas | 逐檔重算 SHA256 並與 `reports/r3_schema_manifest.sha256` 比對 | 八檔完全一致，零位元變動 | PASS |

## R4 P1 品質

| 編號 | 驗收指令／證據 | 實際輸出摘要 | 判定 |
| --- | --- | --- | --- |
| P1-01 | `python -m mypy src/mythos` | `Success: no issues found in 38 source files` | PASS |
| P1-02 | `python -m pytest --cov=mythos --cov-report=term-missing` | total 91.75%；L4 compare 已正式納入，門檻 85% | PASS |
| P1-04 | `python scripts/build_atu_baseline.py --check` | 清洗後 top-1 1,248/1,492；top-3 1,360/1,492 = 91.1528%；unclassified 0；與報告 byte-identical | PASS |
| P1-07 | parser negative fixtures + multiline location mutation | 所有錯誤含 `line`、`column` 與 `expected` token；第二行首字精確為 2:1 | PASS |

## DSL 與報告邊界

- `docs/dsl-grammar.ebnf` 只列四個動詞；parser 不接受引號、OR、額外動詞、未知 target、無效 motif code、未知 mode 或 trailing token。
- FIND 以明文 AND 合取並可標記 `ACROSS cultures`；COMPARE 支援 motif 或 ritual direct feature，按 `culture_area` 決定性排序；SLICE 直接復用已驗收 §8.2；TRACE 只讀 human/top-level motif 或 ATU，不混入 machine layer。
- `--out json` 產生且先驗 frozen query envelope；`--out md` 固定包含標題、來源附註、生成時間、原查詢回顯、results 與 coverage。
- COMPARE motif 要求 motif_index 中存在該碼；顯示標籤決定性取庫內 Motif-Index label 的首個標題段，故真實 `Deluge. Inundation…` 產生規格寫死的 `Deluge`，沒有 A1010 特例硬編碼；`source_edition` 同樣來自庫內節點。

## Golden v2 與 baseline 血統

```text
AFT source SHA256       = 5214f213b2ef99dded16fcd4f5fca9b1e2c0675aff99ea475b1839c21f441ba1
v1 fixture SHA256       = 811fbf26fd64c1cd5a2892902d9e33b27b6b4cdfa88d91a09935019964f87bfb
v1 config SHA256        = 9a087a504885dd2997f62c41d2d498357972669c361bf59a1aeb068fc322b370
v1 grid SHA256          = e4dde6f1f05d370cbc0fcecb3ea11335d6437b0ae02646afedb069da60289981
v2 fixture SHA256       = 832e29deca354f5fb93a641114fdad99b35c04f0c7c33b2eb38c08de24a6e62b
v2 config SHA256        = 68081a9e6103b6512ed17cabc4be0b60cb9b3a34699f966b67f9246103551385
v2 grid SHA256          = 94f8f94e6802207c8be99f3011e30ffa368c31285511584622199e2d2f0332cc
source / eligible       = 1,518 / 1,492
excluded / ATU types    = 26 / 182
```

eligibility 仍先在 raw text 判定，故守恆式未變；其後依規格 regex 切句並移除污染句。清洗改變 93 篇、移除 7,627 字元；重導後三筆正解進 top-3、一筆移出，故 top-3 淨增 2。此非預設方向，報告如實記錄且未為指標方向調參。

## Mutation 證明

P0-14 AND→OR、P1-07 column off-by-one、§7.4 清洗條件反轉三項產品 mutation 均實際轉紅、精確還原後轉綠；完整 assertion 與時間見 `reports/round_4_mutations.md`。

## 交付邊界

- `schemas/`、`DEVLOG.md` 與原始 seed／AFT／Motif-Index 輸入未修改；R4 spec、prompt 與 R3 review 是開工前由專案擁有者／Fable 提供，原樣納入。
- 沒有新增 §14.2 白名單外依賴，沒有 P0 `TODO`／`FIXME`，沒有新增 BLOCKED。
- R4 完成後停止，等待外部獨立驗收；通過後才進入 v1.x 維護態。
