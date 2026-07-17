# Round 1 驗收報告

- 驗收人：Fable（獨立沙盒執行）
- 驗收日：2026-07-17
- 受驗 commit：`44df57577df36a16a384b42a46eaa657a23a7e17`（與交付聲明一致）
- 驗收環境：Linux 沙盒、Python 3.12、依 pyproject `.[dev]` 全新安裝

## 判決：✅ 收貨

## 獨立執行結果

| 項目 | 結果 | 備註 |
| --- | --- | --- |
| `pytest --cov` | 63 passed，coverage 93.29%（門檻 85%） | 與自報一致 |
| `mypy`（strict） | 27 檔零錯誤 | 與自報一致 |
| `scripts/check_layering.py` | PASS | |
| `scripts/check_dependencies.py` | PASS | 依賴僅 jsonschema / lxml / pydantic，全在 §14.2 白名單 |
| tmi.csv checksum | 與 DEVLOG 登記值一致 | 資料血統成立 |
| E2E：`init → import-motifs → validate --all → stats` | 全數成功 | 守恆式成立：46,302 = 46,234 有效 + 62 malformed + 6 duplicate；stored 46,949 = 46,234 + 715 implied；23 章非空、零孤兒 |
| R2–R4 未偷跑 | 確認 | morphology / spacetime / compare 僅 NotImplementedError 佔位，CLI 對應指令標示 placeholder |
| Mutation 證明 | 採信 | 三項（P0-02/03/04）紅→綠紀錄完整（reports/round_1_mutations.md） |
| schemas 防篡改基準 | 已建檔 | `r1_schema_manifest.sha256` 與驗收方獨立重算完全一致，自 R2 起逐輪比對 |

## BLOCKED 裁決

- **BLOCKED-1（重複組 6 非 7）：成立，採方案 A。** 驗收方以獨立留存之同 checksum 檔案複驗確認。規格錯誤源於規格作者將 malformed 空編碼誤入重複統計。已發布 spec v1.1 修正。
- **BLOCKED-2（無 BOM）：成立，採方案 A。** 實測檔案開頭無 BOM。spec v1.1 改為「UTF-8、無 BOM，讀取規定 `utf-8-sig` 容忍兩者」。
- 兩案處置符合 §0.3：未捏造資料、未自行裁決、逐案附證據。特此記錄為正向範例。

## 觀察事項（不影響判決）

1. `label_prefix_mismatches = 4`：MOTIF 欄前綴與 code 欄不一致的列，匯入器以 code 欄為真相、保留入庫並回報計數。規格對此情況未定義；此處置決定性且透明，追認為正確解讀。v1.2 已將此規則明文化。
2. coverage 排除 morphology/spacetime/compare 佔位套件與 CLI 殼層：合理；R2 起 morphology 必須納回計算。

## schemas 基準線（R2+ 逐輪比對用）

完整且已驗證的八檔數值以 `reports/r1_schema_manifest.sha256` 為準。

## R2 開工前置

1. repo 內以 `mythos-compiler-spec-v1.1.md` 取代 v1.0（含 input/ 內副本）。
2. ROADMAP：R1 → ✅；DEVLOG 補 R1 驗收紀錄與 BLOCKED-1/2 裁決列。
3. R2 啟動 prompt 由 Fable 另行產出（範圍：§7 形態學引擎 + golden corpus）。
