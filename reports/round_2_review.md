# Round 2 驗收報告（round_2_review.md）

- 驗收人：Fable（獨立沙盒執行）
- 驗收日：2026-07-17
- 受驗 commit：`4030526b8025bc95e866873ae2712ad91ca7050a`
- 驗收環境：Linux 沙盒、**Python 3.12.3**（規格支援範圍 ≥3.10 內）、依 pyproject `.[dev]` 全新安裝

## 判決：❌ 退貨（單項缺陷，範圍窄）

## 退貨項

### R2-FIX-1：CLI 參數解析不可攜（P0 級）

- 現象：`mythos annotate propp --entry <id> M N Q ↑`（**規格 §10.1 之正典排列**）在 Python 3.12.3 下 argparse 直接失敗：`unrecognized arguments`。功能代碼置於 `--entry` 之前則可解析。
- 後果：`tests/test_cli_r2.py::test_r2_cli_annotate_and_classify_end_to_end` 在乾淨的受支援環境轉紅——**85 passed, 1 failed**，交付聲明「86 全綠」在驗收環境不成立。
- 根因：positional 值列於 optional 之後的排列，其解析行為隨 Python 版本而異；實作僅在交付方環境的直譯器版本上成立。
- 修復要求：
  1. §10.1 正典排列必須在 Python 3.10–3.12 全部可解析（實作方式自定：手動切參、`parse_known_args` 後處理等皆可，CLI 對外名稱與參數不得變動，X-10）。
  2. 新增一條測試明確以正典排列呼叫（防回歸）。
  3. 全套測試在 Python 3.12 重跑全綠後重新交付。
- 其餘程式碼**不得**趁修復夾帶變動。

## 已通過項目（複驗紀錄，修復後不需重審方法論）

| 項目 | 結果 |
| --- | --- |
| schemas 防篡改 | 八檔雜湊與 R1 基準完全一致，未動 |
| mypy strict / layering / dependency | 32 檔零錯誤；全 PASS |
| coverage | 91.78%（morphology 已納回計算，門檻 85%） |
| golden 建置 | `build_golden.py --check` verified；1,492 + 26 = 1,518、182 型別，與驗收方對 aft.csv 之獨立預計算一致；fixtures 未混入查詢資料庫 |
| 基線複現 | `build_atu_baseline.py --check` verified；top-1 1,248、top-3 1,358、unclassified 0，與報告位元級一致 |
| R1 回歸 | R1 各 P0 測試全綠（本次失敗者為 R2 新增測試） |

## 裁決與追認

1. **關鍵詞表由 golden 全文導出**：規格 §7.3 未定義關鍵詞表來源，而 X-08 禁用 Uther 描述後，repo 內唯一合法文本來源即 golden 本身；§7.4 亦明文授權以 golden 做權重搜尋。認定屬規格委任範圍內的決定，**追認**。報告以「in-sample / resubstitution baseline」誠實標示、未宣稱泛化能力，符合本專案精神，記為正向範例。v1.3 將明文化關鍵詞導出規則。
2. **網格目標排序自定**：同上，委任範圍內、決定性且完整記錄，追認。

## 觀察事項（不影響判決）

1. 洩漏探測：1,492 則中 37 則（2.5%）全文含編輯附註痕跡（如「type 402」、Aarne/Thompson 字樣），關鍵詞表因此混入 `aarne`、`uther` 等非敘事詞。in-sample 指標因此輕微虛胖。建議 v1.3 增訂決定性清洗規則（去除含型號附註之句），屬品質改善非合規問題。
2. unclassified 0%：門檻取網格最低值 0.02 之結果，與目標排序一致，合法；R3+ 若引入未見資料評估，此值預期回升。

## 修復後複驗程序

僅需：新 commit → 驗收方重跑全套 pytest（3.12）+ 正典排列煙霧測試。其餘項目沿用本報告紀錄。
