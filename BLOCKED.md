# BLOCKED

## BLOCKED-1
- 規格章節：§6.3、§13 P0-04
- 情況描述：DEVLOG 登記 checksum `deff145d441ae395066798a0466dab18f18a888ffa64b974dfea6db2c00504cb` 的唯一合法 `tmi.csv` 全量解析後共有 46,302 筆資料列與 62 筆 malformed，但只有 6 筆重複列（6 組非空 `motif_code`），無法同時滿足規格所稱 7 組重複及「62 筆 malformed + 7 筆 duplicate」；若把出現 60 次的空字串也算一個 duplicate group，群組數會是 7，但同一批列已依規則先歸為 malformed，不能再捏造一筆 duplicate quarantine。實際守恆式為 46,234 筆唯一合法來源列 + 68 筆 quarantine = 46,302。
- 候選方案：A / 規格修訂為 6 筆 duplicate，維持 `motif_code ← code`；B / 規格明定另一套可重現的第 7 筆 duplicate 判定規則並發布 v1.1。
- 影響範圍：Motif-Index 匯入器的 P0-04 數量判決與 R1 全綠聲明。
- 已採取的暫時措施：無（不得有）

## BLOCKED-2
- 規格章節：§6.3
- 情況描述：同一份已登記 checksum 的 `tmi.csv` 開頭位元組為 `22 63 6f 64`（`"cod`），沒有 UTF-8 BOM；與規格「UTF-8（含 BOM）」的實測敘述衝突。
- 候選方案：A / 規格修訂為「UTF-8，BOM 選用」；B / 專案擁有者提供含 BOM 且重新登記 checksum 的來源檔。
- 影響範圍：Motif-Index 輸入編碼前置條件；內容仍可由 `utf-8-sig` 決定性解析。
- 已採取的暫時措施：無（不得有）
