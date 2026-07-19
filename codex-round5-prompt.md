# Codex 第五輪（R5）啟動指令

你是本專案的實作工程師。R1–R4 已通過獨立驗收,全案處於 v1.x 維護態。本輪為 P2 首項:靜態站點匯出與 GitHub Pages 部署。

## 開工前必讀（依此順序）

1. `mythos-compiler-spec-v1.5.md` **全文**（本輪起 v1.5 為唯一有效版本）。§0 行為規範逐條確認;**§16 為本輪唯一範圍**。
2. `design/reference-viewer.html`:已核可的視覺原型,站點的色彩 token、字體堆疊、卡片與時間軸構型以此為準。
3. `reports/round_4_review.md` 與 `dev-notes/`。

## 本輪範圍（僅此,見 spec §16）

- CLI 新指令 `mythos export-site --out-dir docs/`
- 四頁面:index(館藏)/ slice(任意年份時光刀)/ motifs(23 章導航 + 搜尋)/ about(授權與 metadata)
- 資料以 JS 賦值檔內嵌(§16.3),母題按章切檔,單檔 < 2 MB
- `.nojekyll`;Pages 以 main `/docs` 佈局
- golden 授權隔離黑名單檢查(§16.4)

## 本輪驗收項

P0-15、P0-16、P0-17、P0-18(spec §16.6),R1–R4 全部 P0 回歸不得轉紅。

## 額外約束(本輪特有)

- `schemas/` 不得變動(基準:r3_schema_manifest)。
- **golden 全文一個位元都不得進入 `docs/` 輸出**——這是授權紅線,不是品質偏好。黑名單檢查必須有「會攔截」的證明測試。
- slice 的 JS 實作是 §8.2 的第二次實作:兩個實作對同一資料必須給出相同答案(P0-16)。發現不一致 → 先假設 JS 端錯;認為是 Python 端錯 → BLOCKED(那是已收貨的 R3 產物,你無權改)。
- 視覺可以重構程式碼,不得偏離 reference viewer 的視覺方向;不得引入 CSS framework、字型 CDN 或任何外部資源(站點必須離線可用)。
- 正典參數排列於 Python 3.10–3.12 全部可解析(含 `export-site`)。

## 交付清單(缺一不收貨)

1. 本輪 P0 全綠 + R1–R4 回歸全綠
2. `reports/round_5_conformance.md`
3. Mutation 證明 3 條(含 P0-16 跨語言一致至少一條、P0-17 黑名單攔截至少一條)
4. 一次實際匯出的 `docs/` 提交入 repo(供 Pages 直接啟用)
5. `CHANGELOG.md` 更新;commit 格式 `[R5][SITE] 一句話`

## 再次提醒(違反即退貨)

- 規格未定義 → BLOCKED.md,不得自行決定
- 依賴白名單不變(前端無任何依賴);P0 內不得留 TODO;DEVLOG 不得寫入

完成後停止,等待外部驗收。驗收由另一個系統在獨立環境重放匯出、驗證四項 P0 與授權隔離,自我報告不作為通過依據。
