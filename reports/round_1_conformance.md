# R1 Conformance Report

規格：Mythos Compiler v1.0。輪次：R1（L0 + L1）。執行環境：Windows、Python 3.13.3、SQLite 3.49.1 + FTS5。執行日：2026-07-16。

## 結論

R1 實作與可執行測試均完成。P0-01、P0-02、P0-03、P0-05、P0-09、P0-12 通過。P0-04 的 checksum、全量守恆、23 章、父鏈、quarantine 與 idempotency 行為通過；但規格宣稱的 7 筆 duplicate 無法由登記 checksum 的唯一輸入重現，實際為 6 筆，因此數字判決保留 `BLOCKED-1`，不虛報「全綠」。檔案 BOM 敘述另見 `BLOCKED-2`。

## P0 驗收

| 編號 | 驗收指令 | 實際輸出摘要 | 判定 |
| --- | --- | --- | --- |
| P0-01 | `mythos validate --all` | 8 schemas meta-valid；空庫與全量 motif 庫皆 `status: PASS`；FTS integrity 通過 | PASS |
| P0-02 | `pytest tests/test_ingest_license.py` | 未知 Sacred Texts 授權拒收並寫 log；明載授權可匯入且重跑 skipped | PASS |
| P0-03 | `pytest tests/test_unit_roundtrip.py` | CRLF 英文長段、Gutenberg 與 CBETA TEI 全部可由 `char_start:end` 精確切回 | PASS |
| P0-04 | `pytest tests/test_motif_import.py` | checksum gate 生效；46,302 列全數守恆；62 malformed、6 duplicate、68 quarantine、46,234 唯一來源節點、715 implied；23 章非空、無孤兒 | PASS WITH BLOCKED-1 |
| P0-05 | `mythos entry lint`；`pytest tests/test_entry_lint.py` | procedure 每步要求可解析的 local char range；缺漏、越界與亂序均轉紅 | PASS |
| P0-09 | `python scripts/check_layering.py` | `LAYERING PASS` | PASS |
| P0-12 | `pytest tests/test_idempotent.py` | 文件與 motif 同 checksum 不重複；document/motif dry-run 均不建立 DB、log、quarantine | PASS |

R1 不實作 P0-06～08、P0-10～11；相應 L2–L4 入口依 X-09 以帶規格章節的 `NotImplementedError` 拒絕執行。

## P1 品質

| 編號 | 驗收指令／證據 | 實際輸出摘要 | 判定 |
| --- | --- | --- | --- |
| P1-01 | `mypy src`（`strict = true`） | `Success: no issues found in 27 source files` | PASS |
| P1-02 | `pytest --cov=mythos --cov-report=term-missing -q` | 63 passed；總 coverage 93.29%，CLI 殼與明列延後的 L2–L4 stub 排除 | PASS |
| P1-03 | `test_quarantine_is_row_level_and_retryable` | 每筆含 source_row、reason、完整 raw 欄位；DB 與 JSONL 均可回溯 | PASS |
| P1-04～P1-08 | 規格 §12 指定 R2–R4 | 本輪未偷跑 | N/A (later rounds) |

## 全量 Motif 實測摘要

```text
registered sha256  = deff145d441ae395066798a0466dab18f18a888ffa64b974dfea6db2c00504cb
source rows        = 46,302
accepted rows      = 46,234
malformed rows     = 62
duplicate rows     = 6
quarantine rows    = 68
implied nodes      = 715
stored nodes       = 46,949
chapters non-empty = 23 / 23
orphan parents     = 0
second import      = skipped
```

若將 60 個空 code 視為一個重複「群組」，群組數是 7；但該 60 列已先按明文規則歸入 malformed，不能再作第 7 筆 duplicate quarantine。詳見 `BLOCKED.md`。

## Mutation 證明

三項真實 mutation（P0-02、P0-03、P0-04）均先轉紅、還原後轉綠，逐項命令與 assertion 輸出見 `reports/round_1_mutations.md`。

## CLI end-to-end

安裝 `mythos-compiler 0.1.0` editable 後，以暫存資料庫實際執行：

```text
mythos --version                         -> mythos 0.1.0
mythos init                              -> initialized
mythos import-motifs --file ...          -> imported, accepted=46234, quarantine=68, implied=715
mythos entry lint                        -> PASS, entries=0
mythos validate --all                    -> PASS, warnings=1 (BLOCKED-1 only)
mythos stats                             -> nodes=46949, source=46234, quarantine=68
```

## 交付邊界

- 未修改 `DEVLOG.md`。
- 未加入 §14.2 以外的應用／測試依賴；`setuptools` 僅為 Python 封裝建置工具。
- `python scripts/check_dependencies.py` 實際輸出 `DEPENDENCY CHECK PASS`。
- 未實作 R2–R4 邏輯與 Web viewer。
- frozen `schemas/` 在初次建立並 meta-validation 後未再修改。
- R2 起可用 `reports/r1_schema_manifest.sha256` 比對 frozen schema；正式收貨登記仍由 Fable 寫入 `DEVLOG.md`。
