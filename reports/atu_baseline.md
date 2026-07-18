# ATU rule-based baseline: golden v1 and v2

規格：`mythos-compiler-spec-v1.4.md` §7.3–§7.4。v2 評估集合為 checksum 閘門、raw-text eligibility 與指定句級清洗後的完整 AFT golden corpus，沒有抽樣或人工改標。

## 資料與可重現性

- AFT source SHA256：`5214f213b2ef99dded16fcd4f5fca9b1e2c0675aff99ea475b1839c21f441ba1`
- golden v2 fixture SHA256：`832e29deca354f5fb93a641114fdad99b35c04f0c7c33b2eb38c08de24a6e62b`
- v2 config SHA256：`68081a9e6103b6512ed17cabc4be0b60cb9b3a34699f966b67f9246103551385`
- v2 grid result SHA256：`94f8f94e6802207c8be99f3011e30ffa368c31285511584622199e2d2f0332cc`
- 樣本：1,492；ATU 型別：182；排除：26（全為 trimmed text < 300）
- 重現：`python scripts/build_golden.py --check`，再執行 `python scripts/build_atu_baseline.py --check`

## 方法與限制

eligibility 一律先用 raw text 判定；固定 1,492 筆後，再以 `(?<=[.!?])\s+` 切句，移除命中規格 §7.4 contamination pattern 的完整句子。每個 ATU 型別由清洗後全文，以固定 tokenizer、stopword 表、document-frequency 與 specificity 排序導出最多 16 個關鍵詞；不複製故事摘要。規格指定用同一 golden set 搜尋預設權重，因此以下是 **in-sample / resubstitution baseline**，不是未見資料上的泛化估計。

AFT 沒有 motif 或 Propp 標註，所以 w1、w2 在這份資料上不可辨識；網格仍完整枚舉兩者，並在指標同分時以距離名義中心 `(2.0, 1.0, 0.5, 0.05)` 最小者決勝。產品 scorer 已實作三個 evidence channel，ATU 425C 的 motif／Propp 規則採用規格 §7.3 的明文示例。

## v1 (uncleaned) 基準（R2 已驗收）

- fixture SHA256：`811fbf26fd64c1cd5a2892902d9e33b27b6b4cdfa88d91a09935019964f87bfb`
- config SHA256：`9a087a504885dd2997f62c41d2d498357972669c361bf59a1aeb068fc322b370`
- grid result SHA256：`e4dde6f1f05d370cbc0fcecb3ea11335d6437b0ae02646afedb069da60289981`
- 選定：w1=2.0、w2=1.0、w3=0.5、threshold=0.02

| 指標 | 正確／筆數 | 比率 |
| --- | ---: | ---: |
| top-1 accuracy | 1,248 / 1,492 | 83.6461% |
| top-3 accuracy | 1,358 / 1,492 | 91.0188% |
| unclassified rate | 0 / 1,492 | 0.0000% |

## v2 grid search（清洗後，R4 新基準）

- w1 motif：[1.0, 2.0, 3.0]
- w2 Propp：[0.5, 1.0, 1.5]
- w3 keyword：[0.25, 0.5, 1.0]
- threshold：[0.02, 0.05, 0.1, 0.2]
- normalization：20.0
- 組合數：108
- 目標排序：top-3 correct → top-1 correct → 較少 unclassified → 名義中心距離 → 較低門檻
- 選定：w1=2.0、w2=1.0、w3=0.5、threshold=0.02

## v2 baseline 結果（R4 後續基準）

| 指標 | 正確／筆數 | 比率 |
| --- | ---: | ---: |
| top-1 accuracy | 1,248 / 1,492 | 83.6461% |
| top-3 accuracy | 1,360 / 1,492 | 91.1528% |
| unclassified rate | 0 / 1,492 | 0.0000% |

每一個非 `unclassified` 候選均由產品 scorer 產生非空 `basis`；低於門檻時不硬給 ATU 型別。

清洗共改變 93 則 fixture、移除 7,627 個字元。重導全域關鍵詞後，有三則原本未進 top-3 的正解進入 top-3，另有一則移出，因此 v2 top-3 淨增 2（1,358 → 1,360）；這是清洗後重新導規則造成的決定性實測結果，未以「指標必須下降」反向調參。
