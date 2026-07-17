# R3 Conformance Report

規格：Mythos Compiler v1.3。輪次：R3（L3 only）。執行環境：Windows、Python 3.13.3、SQLite 3.49.1 + FTS5；另以 Python 3.11 實際重跑正典 CLI 解析。執行日：2026-07-17。R2 已驗收基線 commit：`99f4c3a7c20499788676ab0b641d3d4e1e40f2fc`。

## 結論

R3 的六種區間關係、§8.2 `as_of` 語意、culture-area index、SLICE JSON／Markdown 與逐筆 coverage、checksum-gated seed builder、file+char provenance 轉換及 X-06 寫入閘門均已完成。真實十筆示範資料在 astronomical year `-299` 的精確結果為 attested 僅 `ent_01SEED05…`、extant 僅 `ent_01SEED01…`；R1–R2 全套回歸保持全綠，未實作 R4。

## P0 驗收

| 編號 | 驗收指令／證據 | 實際輸出摘要 | 判定 |
| --- | --- | --- | --- |
| P0-01～07、P0-09、P0-12 回歸 | `pytest --cov=src/mythos --cov-report=term-missing` | 全套 `102 passed in 136.41s`；R1–R2 測試零退化 | PASS |
| P0-08 | `pytest tests/test_intervals.py tests/test_temporal_lint.py` | 7 tests：before / after / overlaps / contains / contained_by / meets、相等端點、null、反向區間、X-06 add/update gate 全綠 | PASS |
| P0-09 | `python scripts/check_layering.py` | `LAYERING PASS`；L3 僅向 L0/L1 依賴，L0 共用 temporal validation 不向上 import | PASS |
| P0-11 | `pytest tests/test_slice_coverage.py` | 3 passed；每筆 exclusion 含 entry ID、culture、required claim，原因恰分 `missing_claim`／`interval_unsatisfied`；Markdown 同步點名 | PASS |
| P0-13 | `pytest tests/test_slice_seed.py` | 3 passed；attested 精確一筆 `ent_01SEED05000000000000000000`，extant 精確一筆 `ent_01SEED01000000000000000000`；兩者 coverage 各點名其餘 9 筆 | PASS |
| X-02 | `python scripts/check_dependencies.py` | `DEPENDENCY CHECK PASS`；未新增依賴 | PASS |
| X-01 v1.3 授權差異 | R1 manifest 對 R3 manifest + `git diff -- schemas` | 僅 entry calendar/narrative/ritual 三個既有 `cultureArea` enum 行增加 `himalaya_tibetan`；motif/query/source/temporal/text_unit 五檔 byte-identical | PASS |
| Seed checksum gate | `pytest tests/test_slice_seed.py::test_seed_checksum_failure_aborts_before_database_writes` | 刻意污染館員筆記後 checksum mismatch；source_documents=0、entries=0 | PASS |

## P1 品質

| 編號 | 驗收指令／證據 | 實際輸出摘要 | 判定 |
| --- | --- | --- | --- |
| P1-01 | `mypy src` | `Success: no issues found in 36 source files` | PASS |
| P1-02 | `pytest --cov=src/mythos --cov-report=term-missing` | total 91.11%；R3 spacetime 正式納入，門檻 85% | PASS |
| P1-06 | 全新暫存 DB：`init → build_seed ×2 → slice attested/extant → validate --all` | 首跑 10 documents + 10 entries；次跑 documents/entries 各 skip 10；兩份 slice 非空且精確符合 P0-13；validate `PASS` | PASS |

## Seed 封包與 provenance

- `input/SHA256SUMS.txt` 的十份 `.txt` 與 `seed_entries.json` 共 11 筆，逐檔重算均一致；同值已由 Fable 登記於 `DEVLOG.md`，Codex 未修改該檔。
- builder 先完成全封包 checksum、10-entry 格式、唯一 ID、所有 char span 單一 unit 覆蓋與 entry schema preflight，再匯入資料。
- 十份文件均存為 `doc_role=study`、`provenance_platform=manual`、`license=permission_granted`；manual adapter 的一般預設仍為 `unknown`，未削弱 R1 授權拒收閘門。
- 建置後共有 10 source documents、24 reversible text units、10 entries。所有 entry evidence 已改寫為 `unit_…#cSTART-END`；四筆 ritual 的每個 procedure step 亦為 unit-local range 且 lint 可解析。
- 種子原始文字、條目欄位與時間主張未修改；轉換只發生於寫入資料庫的 deep copy。

## SLICE 語意與輸出

- `attested` 僅檢查 `earliest_attestation.interval.end <= year`；null end 不會自行推定。
- `extant` 僅檢查 `tradition_active` 的閉區間是否含該 astronomical year，起訖端點均納入。
- SQLite `entries_culture_area_idx` 對 `json_extract(payload_json, '$.culture_area')` 建立持久 index；報告依 culture area、entry type、entry ID 決定性排序。
- JSON 內含結構化 results、evidence-grade counts、coverage 與同內容 Markdown；Markdown 把 astronomical `-299` 顯示為 `300 BCE`。
- coverage 在全域與逐文化區均提供 total/included/excluded 計數，並逐筆列出所有沉默資料，不以聚合數字隱藏 entry。

## CLI 相容與 R4 邊界

- 正典排列 `slice --year -299 --mode attested` 由 `tests/test_cli_r3.py` 驗證；在 Python 3.13 全套與另裝依賴的 Python 3.11 均實際通過。程式與 pyproject 維持 Python `>=3.10` 語法／依賴契約，外部驗收可在 3.10–3.12 同一測試重播。
- `query` 與 `src/mythos/compare/` 仍是 R4 `NotImplementedError` 邊界；未加入 DSL parser、compare 或其他 R4 行為。

## Schema manifest

`reports/r3_schema_manifest.sha256` 八筆均已逐檔重算 `OK`。相對 R1 基準，變更清單恰為：

```text
schemas/entry_calendar.schema.json
schemas/entry_narrative.schema.json
schemas/entry_ritual.schema.json
```

每個 diff 都只有原 `cultureArea` enum 單行插入 `himalaya_tibetan`；不存在 EOF、格式或其他位元差異。`config/culture_areas.yaml` 同步加入該值並由 version 1.0 提升為 1.1。

## Mutation 證明

P0-08 相等端點、P0-08/X-06 等級閘門、P0-13 attested 比較方向三項產品 mutation 均先轉紅、精確還原後轉綠；完整指令、exit code 與 assertion 見 `reports/round_3_mutations.md`。

## 交付邊界

- 沒有新增 §14.2 白名單外依賴，沒有 P0 `TODO`／`FIXME`，沒有修改種子內容，也沒有新增 BLOCKED。
- `codex-round3-prompt.md`、spec v1.3、seed 封包、checksum 登記與 R2 fix 驗收文件均為本輪開始前由 Fable／專案擁有者提供；Codex 保留原樣。
- 完成本 commit 後停止，等待外部獨立驗收。
