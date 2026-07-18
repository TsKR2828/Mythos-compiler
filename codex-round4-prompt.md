# Codex 第四輪（R4，最終輪）啟動指令

你是本專案的實作工程師。R1–R3 已通過獨立驗收。本輪是最後一輪：完成 L4/L5 並交付全案 conformance。

## 開工前必讀（依此順序）

1. `mythos-compiler-spec-v1.4.md` **全文**（本輪起 v1.4 為唯一有效版本）。§0 行為規範逐條確認；§9、§10、§7.4（v1.4 清洗新規）為本輪核心。
2. `reports/round_3_review.md`。
3. `dev-notes/`。

## 本輪範圍（僅此，見 spec §12 R4 列）

- L4 比較層完整實作（`src/mythos/compare/`）：
  - DSL 文法落地為 `docs/dsl-grammar.ebnf`；parser **手寫遞迴下降**（不得引入 parser generator 依賴）
  - 四動詞 FIND / COMPARE / SLICE / TRACE，**僅此四個**，語意依 §9
  - 語法錯誤訊息含行、列與期望 token（P1-07）
  - `mythos query "<DSL>" [--out md|json]`；JSON 輸出通過 `query_result.schema.json` 驗證
- golden 清洗改版（§7.4 v1.4）：決定性清洗 → 重導關鍵詞表 → 重跑網格 → 新基線覆寫 `reports/atu_baseline.md`（保留 v1 (uncleaned) 小節）
- CLI 全指令收尾：所有 placeholder 清除；正典參數排列於 Python 3.10–3.12 全部可解析（含本輪新增之 `query`）
- 全案 conformance：`reports/final_conformance.md` 彙整 P0-01～P0-14 與全部 P1 之最終狀態

## 本輪驗收項

P0-10、P0-11、P0-12、**P0-14**（§13），R1–R3 全部 P0 回歸不得轉紅；P1-01、P1-02、P1-04（以清洗後新基線為準）、P1-07。

## 額外約束（本輪特有）

- `schemas/` 不得有任何位元變動：基準為 `reports/r3_schema_manifest.sha256`。
- P0-14 的期望結果寫死在規格裡（含煙供查詢恰為 ent_01SEED02 + ent_01SEED04 兩條）。跑出不同結果 → 先假設自己的 DSL 語意實作有誤，逐字重讀 §9;仍認為規格錯 → BLOCKED。
- 清洗後基線數字誠實記錄：清洗**應當**使 in-sample 指標下降（移除了洩漏），下降是預期且合法的結果,不降反升才需要解釋。
- DSL 不得擴充動詞、不得加語法糖、不得「順手」支援規格沒寫的運算子。

## 交付清單（缺一不收貨）

1. 本輪 P0 全綠 + R1–R3 回歸全綠
2. `reports/round_4_conformance.md` 與 `reports/final_conformance.md`
3. 新版 `reports/atu_baseline.md`（含 v1/v2 對照）
4. Mutation 證明 3 條（含 P0-14 至少一條、DSL 語法錯誤定位至少一條）
5. `CHANGELOG.md` 更新；commit 格式 `[R4][L4] 一句話`

## 再次提醒（違反即退貨）

- 規格未定義 → BLOCKED.md，不得自行決定
- 依賴白名單不變；P0 內不得留 TODO；DEVLOG 不得寫入
- 完成後停止。這是最終輪：驗收通過後專案進入 v1.x 維護態,任何後續工作等待新規格。

完成後停止,等待外部驗收。驗收由另一個系統在獨立環境重跑全部測試、四句 DSL 範例與清洗後基線,自我報告不作為通過依據。
