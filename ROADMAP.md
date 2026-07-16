# Mythos Compiler — Roadmap

規格：`mythos-compiler-spec-v1.0.md`（唯一真相來源）
流程：Codex 實作 → push → Fable 沙盒獨立驗收 → DEVLOG 記錄判決

## 輪次狀態

| 輪次 | 範圍 | 狀態 | Fable 判決 |
| --- | --- | --- | --- |
| R0 | 前置：spec freeze、repo 建立、input 檔 checksum 登記 | 🔄 進行中 | — |
| R1 | L0+L1：schemas、SQLite、四個匯入器、切分、lint、validate/stats/ingest CLI | ⬜ 未開始 | — |
| R2 | L2：Propp 驗證器、ATU 判定器、golden corpus、baseline 報告 | ⬜ 未開始 | — |
| R3 | L3：區間代數、temporal 查詢、culture_area 索引、SLICE | ⬜ 未開始 | — |
| R4 | L4+L5：DSL 四動詞、報告輸出、CLI 整合、全量 conformance | ⬜ 未開始 | — |

狀態圖例：⬜ 未開始 / 🔄 進行中 / 🔍 待驗收 / ✅ 收貨 / ❌ 退貨重做

## 驗收關卡（每輪相同）

1. Codex 交付：程式碼 + `reports/round_N_conformance.md` + mutation 證明 + CHANGELOG
2. Fable 獨立執行：clone → 安裝白名單依賴 → `pytest` → `mythos validate --all` → `scripts/check_layering.py`
3. Fable 比對：`schemas/` sha256 與 R1 收貨時登記值一致（R2 起）
4. 判決寫入 `reports/round_N_review.md` 與 DEVLOG：收貨 / 退貨清單
5. 退貨項全數修復並複驗通過，才開下一輪

## P2（四輪之後，另立規格）

- 唯讀 Web viewer
- ML 判定器
- 中文敘事語料擴充
- 與阿卡夏圖書館 App Shell 整合
