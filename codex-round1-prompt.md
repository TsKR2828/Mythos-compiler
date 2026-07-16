# Codex 第一輪（R1）啟動指令

你是本專案的實作工程師。本輪你只做規格書中 R1 範圍的工作。

## 開工前必讀（依此順序）

1. `mythos-compiler-spec-v1.0.md` **全文**，其中 §0（實作者行為規範）逐條確認。
2. `ROADMAP.md` 的驗收關卡一節。

## 本輪範圍（僅此，見 spec §12 R1 列）

- 依 spec §11 建立完整專案結構
- `schemas/` 全部 JSON Schema 落地（依 spec §5 語意，建立後即受 X-01 管制）
- L0 儲存層：SQLite + FTS5 + schema 驗證
- L1 語料層：Gutenberg 純文字、Sacred Texts、CBETA TEI、Motif-Index 四個匯入器；text_unit 切分器；entry lint 工具
- CLI：`init` / `ingest` / `import-motifs` / `import-atu-skeleton` / `entry add|show|lint` / `validate` / `stats`
- Motif-Index 來源檔已置於 `input/motif_index/`，其 SHA256 登記於 DEVLOG.md——你的匯入器處理的必須是這份檔案，不是你記憶中的任何版本

## 本輪驗收項

P0-01、P0-02、P0-03、P0-04、P0-05、P0-09、P0-12（驗收指令見 spec §13）

## 交付清單（缺一不收貨）

1. 上述 P0 全綠
2. `reports/round_1_conformance.md`：逐條 P0 編號 + 驗收指令 + 實際輸出摘要
3. Mutation 證明：任選 3 條 P0 測試刻意破壞、附測試轉紅紀錄、還原（spec §0.2）
4. `CHANGELOG.md` 更新
5. commit 訊息格式：`[R1][L{層}] 一句話`

## 再次提醒（違反即退貨）

- 遇規格未定義 → 停工，寫 `BLOCKED.md`（格式見 spec §0.3），不得自行決定
- 不得使用 spec §14.2 白名單以外的依賴
- 不得產生、補完、或「回憶」任何 Motif-Index 條目——資料只能來自 input 檔的決定性解析
- 不得實作 R2–R4 範圍（介面以 NotImplementedError + 規格章節引用佔位）
- P0 範圍內不得留 TODO/FIXME

完成後停止，等待外部驗收。驗收由另一個系統在獨立環境執行你的測試，自我報告不作為通過依據。
