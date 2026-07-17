# Mythos Compiler — Devlog（驗收台帳）

> 本檔只記**事實與判決**：資料血統登記、每輪驗收結果、BLOCKED 裁決。
> 撰寫者：專案擁有者 + Fable。Codex 不得寫入本檔（其備忘空間為 `dev-notes/`）。

---

## R0 — 前置

### 資料血統登記


| 檔案 | SHA256 | 來源 | 登記日 |
| --- | --- | --- | --- |
| tmi.csv | deff145d441ae395066798a0466dab18f18a888ffa64b974dfea6db2c00504cb | github.com/KatjaMellmann/TMI_as_CSV (CC BY 4.0) | 2026-07-15
aft.csv | 5214f213b2ef99dded16fcd4f5fca9b1e2c0675aff99ea475b1839c21f441ba1 | github.com/j-hagedorn/trilogy (CC BY-NC-SA 4.0 從嚴認定) | 2026-07-17
### Spec freeze

- [ ] spec v1.0 審閱完成，正式凍結（凍結後改動走版本號 v1.1+，並在此記錄變更原因）

---

## 驗收紀錄範本（每輪複製一份）

### R{N} 驗收 — {日期}

- Codex 交付 commit：`{hash}`
- Fable 獨立執行結果：
  - pytest：{通過數}/{總數}
  - mythos validate --all：{PASS/FAIL}
  - check_layering：{PASS/FAIL}
  - schemas/ sha256 比對：{一致/不一致}（R2 起）
  - mutation 證明抽查：{真實/可疑}
- BLOCKED 項目：{無 / 編號與裁決}
- **判決：✅ 收貨 / ❌ 退貨**
- 退貨清單：（逐條，附對應 P0/P1 編號）
- 複驗紀錄：（若有）

---

## BLOCKED 裁決紀錄

| 編號 | 規格章節 | 裁決 | 裁決人 | 是否觸發 spec 修訂 |
| --- | --- | --- | --- | --- |
BLOCKED-1 | §6.3 | 裁決成立:重複組 6 非 7、檔案無 BOM。規格作者計數錯誤 | Fable(已獨立複驗) | 是 → spec v1.1
Spec v1.0 → v1.1(2026-07-17):§6.3 資料勘誤 ×2 + P0-04 數字修正,詳規格檔修訂紀錄
