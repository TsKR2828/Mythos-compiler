# R5-FIX-2 Delivery

執行日：2026-07-21。修復基線：`38e11e177e44158571662c1da3e0879a2638070d`。站點模板修復 commit：`35ec6bd082f3acbd7499d7d6c6a3433b0c018f47`。

## 修復內容

1. 四頁導覽顯示名稱由「二、時光刀」全面改為「二、時光書籤」。
2. `slice.html` 的 `<title>`、`<h1>`、section `<h2>` 全部改用「時光書籤」。
3. slice 導言逐字更新為工單指定文案；index 與 motifs 導言未變。
4. 新增顯示名稱防回歸斷言，覆蓋四頁導覽、slice title／h1／section、逐字導言，以及 `slice-year` 內部 id 保留。
5. 從模板修復 commit 執行 `mythos export-site --out-dir docs/`，正式 `docs/` 已重匯且 license gate PASS。

英文識別字 `SLICE`、`slice.html` 檔名、DSL 動詞與所有 `slice-*` 內部 id 均未變動。

## 驗證結果

| 項目 | 結果 |
| --- | --- |
| 更名／逐字導言測試 | targeted suite 7 passed |
| 全套測試 | 147 passed in 119.20s |
| strict mypy | 40 source files，零錯誤 |
| layering / dependencies | PASS / PASS |
| golden 授權掃描 | PASS |
| 舊名稱／舊導言掃描 | `src/mythos/site/static/`、`docs/`、`tests/` 零命中 |
| frozen schemas | 相對 `reports/r3_schema_manifest.sha256` 零變動 |
| 原始資料與引擎 | `input/`、Python engine、CLI、資料庫內容均零變動 |
| 站點資料檔 | `entries.js`、motif manifest、23 個 motif chapter 檔零變動；只有 `meta.js` 的 commit／生成時間依規格更新 |

## 交付邊界

本修復只變更站點顯示名稱、slice 導言、對應測試、exporter 重匯產物與本說明。既有 `reports/`、`DEVLOG.md`、`ROADMAP.md` 歷史紀錄均未改寫；`schemas/`、資料與引擎未修改。
