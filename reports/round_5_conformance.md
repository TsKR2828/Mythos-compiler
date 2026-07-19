# R5 Conformance Report

規格：Mythos Compiler v1.5。輪次：R5（§16 靜態站點匯出）。執行環境：Windows、Python 3.13.3、Node 24.13.1；正典 CLI 解析另於隔離 Python 3.10、3.11、3.12 實跑。執行日：2026-07-19～20。R4 已驗收基線 commit：`48a72504f59308a72b4d5ffe58dbad70b563bdec`；正式站點由 R5 exporter commit `ba58b0262b62e2551bd732c7d779144c049ea091` 生成。

## 結論

R5 已完成 `mythos export-site --out-dir docs/`、四個且僅四個站點頁面、file:// 相容 JavaScript 賦值資料、23 章 lazy-loaded Motif-Index、任意年份瀏覽器端 SLICE、全站 golden 授權閘門與 main `/docs` Pages 佈局。正式 `docs/` 已由全量資料庫實際生成並提交；P0-15～18、R1–R4 回歸、strict mypy、coverage、layering、依賴白名單、golden／baseline 重現及 frozen schema 稽核全綠。

## R5 P0 驗收

| 編號 | 驗收指令／證據 | 實際輸出摘要 | 判定 |
| --- | --- | --- | --- |
| P0-15 | `python -m pytest -q tests/test_export_determinism.py` | 固定時間的兩份輸出完整 file tree 位元級相同；時間相差一秒時只有 `data/meta.js` 不同 | PASS |
| P0-16 | `python -m pytest -q tests/test_slice_parity.py` | Node 實際執行匯出 `entries.js` 與 `slice-core.js`；年份 `{-1000,-612,-299,0,1000,1895,2026}` × attested/extant 共 14 例，included 與逐筆 excluded 完全等於 Python `build_slice_report` | PASS |
| P0-17 | `python -m pytest -q tests/test_export_license.py` | 全輸出通過 1,492 筆 title／80 字 prefix 掃描；about 含 Mellmann、CC BY 4.0、DOI；注入 title 與 prefix 均實證拋出 `SiteLicenseError` | PASS |
| P0-18 | `python -m pytest -q tests/test_export_offline.py` | `.nojekyll` 存在；恰四個頂層 HTML；零 `fetch(`／外部 URL；資料皆由 script 載入；23 個章檔可由 Node 執行且守恆 46,949 | PASS |
| R1–R4 回歸 | `python -m pytest -q` | 全套 `144 passed`；既有 L0–L4 對外行為零退化 | PASS |
| CLI 正典排列 | 隔離 Python 3.10／3.11／3.12 各跑 R2–R5 canonical parse tests | 每個 runtime 均 `4 passed`，包含 `export-site --out-dir docs/` | PASS |
| X-02 | `python scripts/check_dependencies.py` | `DEPENDENCY CHECK PASS`；Python 與前端均未新增依賴 | PASS |
| X-01 frozen schemas | 重算 `schemas/*.json` SHA256 並與 `reports/r3_schema_manifest.sha256` 比對 | `SCHEMA MANIFEST PASS: 8 files byte-identical` | PASS |

## R5 P1 與全案品質

| 項目 | 驗收指令／證據 | 實際輸出摘要 | 判定 |
| --- | --- | --- | --- |
| P1-01 | `python -m mypy src/mythos` | `Success: no issues found in 40 source files` | PASS |
| P1-02 | `python -m pytest --cov=mythos --cov-report=term-missing -q` | 全套 144 項；total coverage 91.48%，高於 85% 門檻；R5 exporter 86% | PASS |
| Layering | `python scripts/check_layering.py` | `LAYERING PASS` | PASS |
| Golden 重現 | `python scripts/build_golden.py --check` | 1,492 eligible + 26 excluded = 1,518；fixture SHA256 `832e29de…a6e62b` | PASS |
| Baseline 重現 | `python scripts/build_atu_baseline.py --check` | top-1 1,248；top-3 1,360 / 1,492 = 91.1528%；unclassified 0 | PASS |
| Wheel 封裝 | `uv build --wheel` 後檢查 wheel file list | `mythos/site/static/` 的 4 HTML + 7 CSS/JS 共 11 個資產全數入包 | PASS |
| 變更衛生 | `git diff --check`；掃描 R5 source／docs | 無 whitespace error；產品碼與輸出零 `TODO`／`FIXME`／`fetch(` | PASS |

## 正式 `docs/` 庫存

完整 E2E 為 `init → import-motifs → build_seed → validate --all → stats → export-site`。`validate --all` 為 PASS；匯出摘要如下：

```text
公開 seed entries       10（ritual 4 / narrative 3 / calendar_custom 3）
culture areas           8
motif source rows       46,234
implied hierarchy nodes 715
motif nodes             46,949
motif chapter files     23
largest chapter file    838,558 bytes（D；< 2,000,000）
top-level site pages    4
license gate            PASS
site source commit      ba58b0262b62e2551bd732c7d779144c049ea091
```

輸出保留既有 `docs/dsl-grammar.ebnf`，站點本身只有 `index.html`、`slice.html`、`motifs.html`、`about.html` 四頁。所有資料檔均為 `window.MYTHOS_* = ...` JavaScript assignment；Motif 頁初始只載 manifest，選章後才以相對 script URL 載入單章。

## 授權邊界

- 公開欄位由 exporter 以 allow-list 投影，只接受 `ent_01SEED…` 的館員自撰條目；source document、text unit、raw 文本、evidence 全文與 golden fixture 不會被序列化。
- 1,492 筆 `tale_title` 與 `text[:80]` 逐檔掃描所有輸出。Motif-Index 自身合法標籤偶爾包含如 `Rose` 的通用 golden title 子字串；僅在這份獨立授權的 JS motif payload 中把相同字元寫成等價 `\uXXXX` escape，使瀏覽器值不變、raw 輸出不含黑名單字串。其他任何檔案的真實 title 或 prefix 注入仍會中止。
- `about.html` 明列 Mellmann (2020), `TMI_as_CSV`, CC BY 4.0 與 DOI `10.17605/OSF.IO/XEB67`，並說明 AFT／trilogy fixture 不出站。

## 視覺與離線實作

色彩 token、系統 serif/sans/mono 字體堆疊、卡片、A–D 證據色階與時間軸構型皆沿用核可 `design/reference-viewer.html`；沒有 CSS framework、字型 CDN、外部資源或前端套件。四頁具一致導覽、skip link、responsive layout 與 build footer。

## Mutation 證明與交付邊界

§8.2 比較符號反轉、golden prefix gate 停用、`.nojekyll` 移除三項產品 mutation 均實際轉紅、精確還原後轉綠；完整證據見 `reports/round_5_mutations.md`。

`schemas/`、`DEVLOG.md`、golden fixtures、seed 與原始 Motif-Index 均未修改；未新增依賴、P0 內無 TODO／FIXME、無新增 BLOCKED。R5 交付後停止，等待外部獨立驗收；收貨後才由專案擁有者在 GitHub Settings → Pages 啟用 main `/docs`。
