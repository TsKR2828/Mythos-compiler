# Round 3 驗收報告（round_3_review.md）

- 驗收人：Fable（獨立沙盒執行）
- 驗收日：2026-07-17
- 受驗 commit：`73885be32beec0a0cad583ee5f5a835de63265c0`
- 驗收環境：Python 3.12.3，全新 checkout + `.[dev]` 安裝

## 判決：✅ 收貨

## 獨立執行結果

| 項目 | 結果 |
| --- | --- |
| 全套測試 | **102 passed**（含 R1/R2 回歸） |
| mypy strict / layering / dependency | 36 檔零錯誤；全 PASS |
| schema 變更範圍 | 與 R1 基準之差異**恰為**三份 entry schema 各插入 `himalaya_tibetan` 一值（3 檔 3 行，位置依字母序），完全在 v1.3 授權範圍內 |
| 新基準線 | `r3_schema_manifest.sha256` 與驗收方獨立重算一致，**自本輪起取代 R1 manifest 為防篡改基準** |
| 種子包完整性 | `seed_entries.json` 與 10 份館員筆記之 SHA256 全數與策展原版一致，內容零改動 |
| build_seed E2E | checksum 閘門 → ingest → file+char 解析 → schema 驗證入庫,10 條全數建置,idempotent |
| **P0-13** | `slice --year -299 --mode attested` 恰為 ent_01SEED05(吉爾伽美什洪水)一條;`--mode extant` 恰為 ent_01SEED01(agnihotra)一條;coverage 逐條點名其餘條目並附排除原因分類(missing_claim / interval_unsatisfied)——**與規格寫死的期望完全一致** |
| Mutation 證明 | 三條(P0-08 相等端點、X-06 假精確 lint、P0-13 attested 語意)紅→綠紀錄具體可信,含實際錯誤輸出 |
| BLOCKED | 本輪無新增項 |

## 裁決

1. **`slice` 無 `--out` 參數**:§10.1 正典指令表(X-10 之權威來源)本就未列;實作以單一 JSON 輸出內嵌 `markdown` 欄位同時滿足 §8.5「JSON + Markdown 報告」。判定**符合規格**;§8.5 措辭與 §10.1 的對齊列入 v1.4 修訂。
2. **種子檔路徑**:實際位於 `input/seed_entries.json`,規格 §6.5 寫 `input/seed_entries/seed_entries.json`。內容 checksum 一致、閘門正常生效,屬部署擺放差異,不影響判決;v1.4 以實際路徑為準修訂。

## 生效事項

- ROADMAP:R3 → ✅ 收貨;R4(最終輪)解鎖
- 防篡改基準切換至 r3_schema_manifest
- v1.4 待辦:§8.5/§10.1 措辭對齊、§6.5 路徑修正、golden 編輯附註清洗規則(承 R2 觀察)
