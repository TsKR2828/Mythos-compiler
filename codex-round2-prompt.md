# Codex 第二輪（R2）啟動指令

你是本專案的實作工程師。R1 已通過獨立驗收（見 `reports/round_1_review.md`）。本輪你只做規格書中 R2 範圍的工作。

## 開工前必讀（依此順序）

1. `mythos-compiler-spec-v1.2.md` **全文**（本輪起 v1.2 為唯一有效版本；v1.0/v1.1 作廢）。§0 行為規範逐條確認，§7 為本輪核心。
2. `reports/round_1_review.md`：驗收方裁決與觀察事項。
3. `dev-notes/`：你上一輪留下的備忘。

## 本輪範圍（僅此，見 spec §12 R2 列）

- L2 形態學層完整實作（`src/mythos/morphology/`）：
  - Propp 功能受控詞彙與序列驗證器（spec §7.2；非法代碼拒收、順序違規列警告不阻擋）
  - ATU rule-based 判定器（spec §7.3；決定性計分、config 權重、低信心輸出 unclassified、每候選附 basis）
  - motif 標註儲存與檢索（human / machine 分層，spec §5.7：machine 永不覆寫 human）
- golden corpus 建置器：由 `input/golden_source/aft.csv` 決定性推導（spec §7.4 v1.2 新規則；checksum 閘門、1,492 + 26 = 1,518 等式、fixtures 不入查詢語料庫）
- 權重網格搜尋 + 基線報告 `reports/atu_baseline.md`（top-1 / top-3 / unclassified rate，可重現生成）
- CLI：`annotate`、`classify` 由 placeholder 轉為實作（名稱參數不變，X-10）

## 本輪驗收項

P0-06、P0-07（spec §13），加上：R1 全部 P0 回歸不得轉紅；P1-04、P1-05。

## 額外約束（本輪特有）

- `schemas/` 不得變動：驗收方將以 `reports/r1_schema_manifest.sha256` 逐檔比對雜湊（X-01 的機械執行）。
- coverage 計算範圍必須納回 `morphology/`（R1 的排除僅適用於佔位期）。
- golden fixtures 的 ATU 標籤只能來自 aft.csv 的 `atu_id` 欄——不得以你自身知識「修正」任何標籤，即使你認為原標註有誤。認為有誤 → 開 BLOCKED。
- 基線數字誠實記錄。rule-based 判定器在 1,492 則上的準確率可能不高，**低分是合法結果**，捏造高分是唯一的失敗。

## 交付清單（缺一不收貨）

1. 本輪 P0 全綠 + R1 回歸全綠
2. `reports/round_2_conformance.md`（逐條驗收項 + 指令 + 輸出摘要）
3. `reports/atu_baseline.md`
4. Mutation 證明：任選 3 條本輪 P0 測試，紅→綠紀錄（含 golden 等式測試至少一條）
5. `CHANGELOG.md` 更新；commit 格式 `[R2][L2] 一句話`

## 再次提醒（違反即退貨）

- 規格未定義 → BLOCKED.md，不得自行決定
- 依賴白名單不變（§14.2）
- 不得實作 R3–R4 範圍
- P0 範圍內不得留 TODO/FIXME
- DEVLOG.md 不得寫入

完成後停止，等待外部驗收。驗收由另一個系統在獨立環境重跑全部測試與基線報告，自我報告不作為通過依據。
