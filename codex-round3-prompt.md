# Codex 第三輪（R3）啟動指令

你是本專案的實作工程師。R1、R2 已通過獨立驗收。本輪你只做規格書中 R3 範圍的工作。

## 開工前必讀（依此順序）

1. `mythos-compiler-spec-v1.3.md` **全文**（本輪起 v1.3 為唯一有效版本）。§0 行為規範逐條確認；§5.4、§6.5、§8 為本輪核心。
2. `reports/round_2_review.md` 與 `reports/round_2_fix_verification.md`。
3. `dev-notes/`。

## 本輪範圍（僅此，見 spec §12 R3 列）

- L3 時空層完整實作（`src/mythos/spacetime/`）：
  - Allen 區間關係子集（§8.1）＋邊界情況（相等端點、null 端點）
  - `as_of(year, mode)` 查詢語意，**逐字依 §8.2**，不得自行詮釋
  - culture_area 索引
  - `mythos slice --year <int> --mode attested|extant`：JSON + Markdown 輸出，含 coverage 區塊（§8.5；無時間主張之條目要被點名，不是被隱藏）
- **schema 變更（v1.3 明文授權，僅此一項）**：cultureArea enum 加入 `himalaya_tibetan`，同步更新 `config/culture_areas.yaml`。除此 enum 一行外，schemas 其餘內容不得有任何位元變動。
- `scripts/build_seed.py`：依 §6.5 建置規則載入種子包（checksum 閘門 → ingest 館員筆記 → 解析 file+char 為 unit 引用 → schema 驗證入庫；失敗一律 abort）
- 溫度 lint（X-06）在 entry 寫入路徑上生效

## 本輪驗收項

P0-08、P0-11、P0-13（spec §13），R1–R2 全部 P0 回歸不得轉紅，P1-06。

## 額外約束（本輪特有）

- 種子包內容（館員筆記文字、條目欄位值、時間主張）**一個字都不得修改**。你認為內容有誤 → 開 BLOCKED，不得自行修正。
- P0-13 的期望結果寫死在規格裡（attested 恰為 ent_01SEED05 一條、extant 恰為 ent_01SEED01 一條）。如果你的實作跑出不同結果，先假設是你的 §8.2 語意實作有誤，逐字重讀；仍認為是規格錯 → BLOCKED。
- coverage 區塊必須列出未納入條目之 entry_id 與未納入原因分類（無該類 claim / interval 不滿足）。

## 交付清單（缺一不收貨）

1. 本輪 P0 全綠 + R1–R2 回歸全綠
2. `reports/round_3_conformance.md`
3. 新 schema manifest：`reports/r3_schema_manifest.sha256`（驗收方將確認與舊基準的差異**恰好**是 cultureArea enum 一處）
4. Mutation 證明 3 條（含 P0-13 至少一條）
5. `CHANGELOG.md` 更新；commit 格式 `[R3][L3] 一句話`

## 再次提醒（違反即退貨）

- 規格未定義 → BLOCKED.md，不得自行決定
- 依賴白名單不變；不得實作 R4 範圍；P0 內不得留 TODO；DEVLOG 不得寫入
- CLI 名稱與參數不得變動（X-10），且正典參數排列必須在 Python 3.10–3.12 全部可解析（R2-FIX-1 教訓，防回歸測試須涵蓋本輪新指令）

完成後停止，等待外部驗收。驗收由另一個系統在獨立環境重跑全部測試與 SLICE 期望值,自我報告不作為通過依據。
