# R5-FIX-1 Delivery

執行日：2026-07-20。修復基線：`5e046b181d820afd504bee747c73df144b51fdad`。產品修復 commit：`dc8704686b67782bff146d03276e493888f71641`。

## 修復內容

1. index 的儀軌 procedure 改由獨立 `renderProcedure` 決定性組裝；每一步 action 都有明確 `.procedure-action` 節點，四張儀軌卡的 `<details>` 預設 `open`，不再讓後續卡片看似沒有步驟。
2. 館藏、時光刀、母題三頁各加入需求指定的逐字導言；測試直接以完整字串核對匯出頁面。
3. 新增 `tests/test_index_rendering.py`：Node 實際載入匯出的 `entries.js` 與 `common.js`，逐條驗證四筆 ritual、合計 14 步的每個 action 文字都存在於 renderer 輸出的 HTML，並確認 procedure 預設展開。
4. 以 `mythos export-site --out-dir docs/` 實際重匯正式站點；license gate PASS，生成 metadata 指向產品修復 commit `dc870468…`。

## 驗證結果

| 項目 | 結果 |
| --- | --- |
| 防回歸測試 | `tests/test_index_rendering.py`: 2 passed |
| 全套測試 | 146 passed in 112.01s |
| strict mypy | 40 source files，零錯誤 |
| layering / dependencies | PASS / PASS |
| golden 授權掃描 | PASS |
| frozen schemas | 相對 HEAD 與 R3 manifest 均零變動 |
| 原始資料與輸出資料 | `input/`、`entries.js`、motif manifest 與 23 個 motif chapter 檔零變動；只有 `meta.js` 的 commit／生成時間依規格更新 |

## 交付邊界

本修復只變更站點 renderer、三頁導言、對應 CSS、測試、重匯站點檔與本說明。未修改 `schemas/`、`input/`、資料庫內容、seed、Motif-Index、golden fixtures、Python 引擎或既有 CLI 行為。
