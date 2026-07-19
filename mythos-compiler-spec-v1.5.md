# 神話形態學編譯器 Mythos Compiler — 完整規格 v1.5

> **修訂紀錄**
> v1.5（2026-07-19）：立案 R5（P2 首項）。新增 §16「靜態站點匯出與 GitHub Pages 部署」完整規格：`export-site` 指令、資料以 JS 賦值檔內嵌（相容 file:// 與 Pages）、SLICE 語意之 JS/Python 跨語言一致性驗收、golden 全文**不得**出站的授權隔離、視覺以已核可之 reference viewer 為準。§12 增列 R5。P0-15～P0-18 新增。
> v1.4（2026-07-18）：R4 開工前置。(a) §8.5 措辭與 §10.1 對齊：slice 以單一 JSON 輸出、內嵌 `markdown` 欄位（R3 實作追認）；(b) §6.5 種子檔路徑修正為 `input/seed_entries.json`；(c) §7.4 新增 golden 文本編輯附註之決定性清洗規則，並要求以清洗後語料重導關鍵詞表、重算基線（承 R2 觀察事項 1）；(d) 新增 P0-14：§9.2 四句 DSL 範例於種子語料上之精確期望結果；P1-08 由 P0-14 取代（原「≥3 文化區」於現行種子上不可滿足，改為精確條目清單）。
> v1.3（2026-07-17）：R3 開工前置。(a) §8.3 受控詞彙新增 `himalaya_tibetan`，並依 X-01 修訂流程**授權**四份 entry/query schema 之 cultureArea enum 同步加入該值（此為 v1.0 凍結後首次 schema 變更；R3 驗收通過時換發新 schema manifest 基準線）；(b) 新增 §6.5 示範條目種子包（10 條目 + 館員筆記語料，checksum 登記）與其決定性建置規則；(c) §13 新增 P0-13（SLICE 種子期望值，精確到條目清單）；(d) R2 洩漏清洗規則列入 §15 待辦（v1.4/R4 處理）。
> v1.2（2026-07-17）：R2 開工前置。(a) §6.1 新增 golden corpus 來源 aft.csv（trilogy 資料集）與其授權認定；(b) §7.4 全面改寫：golden corpus 改為由已登記之 aft.csv 決定性推導（1,492 則、182 型別），廢除人工挑選 60 則之規定；(c) §6.3 明文化 label_prefix_mismatch 處置規則（R1 驗收追認事項）。
> v1.1（2026-07-17）：R1 BLOCKED-1 裁決成立。§6.3 兩處勘誤：(a) tmi.csv 無 BOM（v1.0 誤載含 BOM；讀取仍規定 `utf-8-sig` 以容忍兩者）；(b) 有效編碼重複為 6 組（v1.0 誤計為 7，係將 malformed 空編碼誤入重複統計）。P0-04 數字同步修正。其餘條文無變更。
> v1.0（2026-07-15）：初版。

> **Mythos Compiler: A Cross-Cultural Mythology & Ritual Corpus, Morphology Engine, and Spatiotemporal Query System**
>
> 規格版本：v1.5（凍結中，經修訂流程變更）
> 規格作者：Claude Fable 5（規劃層）
> 實作執行：ChatGPT Codex（實作層，四輪運算）
> 專案擁有者：月月
> 本文件為唯一真相來源（Single Source of Truth）。實作與本文件衝突時，以本文件為準。

---

## 0. 實作者行為規範（Codex 服從條款）

本節效力凌駕於一切實作慣例、模型偏好與「最佳實踐」直覺。**先讀完本節才能寫第一行程式碼。**

### 0.1 絕對禁令

| 編號 | 禁令 |
| --- | --- |
| X-01 | 不得修改 `schemas/` 內任何 JSON Schema。Schema 為規格的一部分，僅能由規格修訂變更。 |
| X-02 | 不得引入本規格 §14.2 白名單以外的第三方依賴。 |
| X-03 | 遇到規格未定義的情況，**停止實作該項目**，在 `BLOCKED.md` 以指定格式回報（§0.3），不得自行決定。 |
| X-04 | 不得以 mock、stub、假資料讓驗收測試「看起來通過」。golden 測試資料只能來自 §6 指定來源。 |
| X-05 | 不得在 P0 範圍內留下 `TODO` / `FIXME` / `pass  # later` 佔位。 |
| X-06 | 不得將時間欄位以單一年份填入（違反 §5.4 區間模型），除非 evidence_grade 為 A 且來源明載精確日期。 |
| X-07 | 不得改寫、簡化、「大意化」儀軌程序步驟。每一步必須可回溯到原文段落（§5.6 provenance 規則）。 |
| X-08 | 不得複製 ATU 2004 年版（Uther）的描述文字進入資料庫（版權限制，§6.4）。僅存型號與自撰摘要。 |
| X-09 | 不得跨輪偷跑：每輪只實作該輪範圍（§12），後續輪次的介面以 `NotImplementedError` + 規格章節引用佔位。 |
| X-10 | 不得變更 CLI 指令名稱、參數名稱、輸出檔名格式（§11 為準）。 |

### 0.2 每輪交付義務

每輪運算結束時，必須交付：

1. 該輪範圍內所有 P0 驗收項通過（§13），並附 `reports/round_N_conformance.md`：逐條列出 P0/P1 項目編號、驗收指令、實際執行輸出摘要。
2. `CHANGELOG.md` 更新：本輪新增/變更檔案清單。
3. 測試可證偽性證明：任選 3 條 P0 測試，各做一次刻意破壞（mutation），附上測試確實轉紅的紀錄，再還原。防止空洞測試。

### 0.3 BLOCKED 回報格式

```markdown
## BLOCKED-{序號}
- 規格章節：§x.y
- 情況描述：（遇到什麼規格沒定義的狀況）
- 候選方案：A / B（最多兩個，各一句話）
- 影響範圍：（哪些模組被卡住）
- 已採取的暫時措施：無（不得有）
```

### 0.4 允許事項

- 內部 private 函式的命名與拆分自由。
- 效能優化，前提是不改變任何對外行為與輸出格式。
- 在 `dev-notes/` 留給下一輪的技術備忘（不算正式文件）。

---

## 1. 系統定位

### 1.1 一句話定義

把全世界的神話、宗教文本與儀軌記錄，收進同一個結構化語料庫；用形態學引擎（Propp / ATU / Thompson Motif）解析敘事結構；用時空層支援「橫切歷史某一年、比較各文明狀態」的查詢；用比較層追蹤母題與儀式的跨文化分布。

### 1.2 系統不是什麼（非目標，MVP 不做）

- 不是即時更新的百科（無爬蟲排程、無自動更新）
- 不做神話「真偽」或宗教教義的價值判斷
- 不做全文機器翻譯（庫內保存原文與既有公有領域譯本，不生成新譯文）
- 不做自動事實查核
- 不做使用者系統、權限、多人協作
- 不做 LLM 生成內容入庫（引擎判定結果須標記為 machine-generated，與人工標註嚴格分流，§5.7）
- Web UI 僅做唯讀檢視（P2），編輯一律走 CLI 與檔案

### 1.3 核心原則

1. **可回溯**：庫內每一條結構化資訊，必須能回溯到來源文獻的具體段落。無出處，不入庫。
2. **不確定性誠實化**：時間、地理、判定結果一律帶信心與證據等級，禁止假精確。
3. **原典與詮釋分層**：文本（text）、學術編碼（Motif/ATU）、機器判定（classifier output）是三種不同資料，物理上分表存放，不得混寫。
4. **決定性優先**：能用規則與查表解決的，不用機器學習；ML 元件必須放在可替換的介面之後。
5. **授權逐筆記錄**：每份匯入文獻記錄授權狀態，禁止匯入授權不明的資料。

### 1.4 主要使用情境

| 編號 | 情境 | 對應層 |
| --- | --- | --- |
| UC-1 | 查詢某母題（如洪水、以煙火為人神信使）在哪些文化出現、各自形態 | 比較層 |
| UC-2 | 橫切西元前 300 年，列出當時各文化區已見證的傳統、文本、儀式 | 時空層 |
| UC-3 | 餵入一則民間故事，輸出 Propp 功能序列與 ATU 型別候選 | 形態學層 |
| UC-4 | 查詢煙供類儀軌的跨文化對照（漢地煙供、吠陀 homa、燔祭等），含程序步驟與原文出處 | 比較層＋儀軌 schema |
| UC-5 | 查某節慶的日期規則、關聯儀式、背後神話 | 三型文件關係線 |

---

## 2. 名詞定義

| 名詞 | 定義 |
| --- | --- |
| 文獻（source_document） | 一份匯入的完整來源檔案（一本書、一部經、一份手稿的數位化版本）。 |
| 文本單元（text_unit） | 文獻切分後的最小可引用單位（章、節、段），有穩定 ID 與字元定位。 |
| 條目（entry） | 結構化的知識單位，分三型：narrative / ritual / calendar_custom（§5.3）。 |
| 母題（motif） | Thompson Motif-Index 編碼（如 A1010）。 |
| 型別（tale type） | ATU 編號（如 ATU 425C）。 |
| 功能（function） | Propp 31 功能之一（§7.2）。 |
| 文化區（culture_area） | 本系統自建的受控詞彙（§8.3），非國界。 |
| 見證（attestation） | 某條目「最早出現在現存文獻」的時間證據。 |
| 橫切查詢（slice query） | 給定年份，回傳該時點各文化區狀態的查詢（§8.5）。 |

---

## 3. Prior Art 與差異化

| 既有系統 | 提供什麼 | 缺什麼（本專案補的） |
| --- | --- | --- |
| MOMFER（Meertens Institute） | Motif-Index 的語意搜尋引擎 | 無全文語料、無時空維度、無儀軌 |
| Database of Religious History（DRH, UBC） | 專家問卷式的宗教群體時空資料 | 無文本層、無母題編碼、是非題粒度 |
| Ashliman Folktexts / verhalenbank / Sacred Texts Archive | 文本集 | 無結構化、無查詢語意 |
| ATU / Motif-Index（紙本學術基建） | 分類系統本身 | 從未與全文語料、時空模型整合 |
| 學界母題自動抽取研究 | 論文與 proposal | 無可用實作 |

**本專案的空白地帶宣稱**：同時具備（a）多文化全文語料、（b）形態學編譯引擎、（c）儀軌程序結構化、（d）時空橫切查詢、（e）中文佛道藏接入的系統，目前不存在。

**設計借鑑**（參考設計，不匯入資料）：DRH 對同一傳統允許多重日期範圍與學者分歧並存的做法，直接影響本規格 §5.4 時間模型。

---

## 4. 架構總覽

```
┌─────────────────────────────────────────────────────┐
│  L5 介面層      CLI（主要）＋ 唯讀 Web viewer（P2）   │
├─────────────────────────────────────────────────────┤
│  L4 比較層      Query DSL：FIND / COMPARE / SLICE /  │
│                 TRACE，跨文化報告輸出                 │
├─────────────────────────────────────────────────────┤
│  L3 時空層      區間時間模型、文化區索引、             │
│                 橫切查詢語意                          │
├─────────────────────────────────────────────────────┤
│  L2 形態學層    Propp 功能序列、ATU 判定、            │
│                 Motif 標註管理                        │
├─────────────────────────────────────────────────────┤
│  L1 語料層      文獻匯入、text_unit 切分、            │
│                 三型條目、Motif-Index 資料庫、授權表   │
├─────────────────────────────────────────────────────┤
│  L0 儲存層      SQLite（含 FTS5 全文索引）＋          │
│                 JSON Schema 驗證                      │
└─────────────────────────────────────────────────────┘
```

依賴方向嚴格由上往下，L2 不得 import L3/L4 的模組（以 `scripts/check_layering.py` 靜態檢查，P0-09）。

技術棧（與專案擁有者既有 repo 慣例一致）：

- Python 3.10+，型別註記全覆蓋（mypy --strict 通過為 P1）
- SQLite + FTS5（單檔資料庫，可攜）
- pydantic v2（執行期模型）+ jsonschema（輸出驗證）
- CLI：argparse（不用 click，減依賴）
- 無 web framework；P2 viewer 用標準庫 http.server 出靜態 JSON + 純 HTML/JS（沿用阿卡夏圖書館前端慣例）

---

## 5. 資料模型

所有 schema 以 `schemas/*.schema.json` 為權威定義，本節為語意說明。ID 一律為前綴 + ULID（如 `doc_01H...`、`ent_01H...`）。

### 5.1 source_document（文獻）

```json
{
  "doc_id": "doc_...",
  "title": "The Golden Bough (3rd ed., Vol. 1)",
  "title_original": null,
  "authors": ["James George Frazer"],
  "doc_role": "study",            // primary_text | translation | study | index
  "lang": "en",                   // ISO 639-1/3
  "translation_of": null,         // doc_id or null
  "translator": null,
  "translation_year": null,
  "base_text_note": null,         // 譯本所據底本說明
  "provenance_platform": "gutenberg",  // gutenberg | sacred_texts | cbeta | kanripo | manual
  "provenance_url": "...",
  "license": "public_domain_us",  // 受控詞彙，見 §6.1
  "license_note": "",
  "ingested_at": "2026-07-15T12:00:00+08:00",
  "checksum_sha256": "..."
}
```

規則：

- `translation_of` 非空時，`translator` 與 `translation_year` 必填（可為 `"unknown"`，不可為 null）——譯本濾鏡必須被看見。
- `license` 為 `unknown` 的文獻**禁止匯入**，匯入器直接拒收並記 log。

### 5.2 text_unit（文本單元）

```json
{
  "unit_id": "unit_...",
  "doc_id": "doc_...",
  "ordinal": 143,
  "locator": "ch. 3, §2",       // 人類可讀定位
  "char_start": 10234,          // 在文獻純文字中的字元偏移
  "char_end": 11458,
  "text": "..."
}
```

`char_start` / `char_end` 必須能在原始純文字檔中精確切回同一段（P0-03 驗證）。

### 5.3 entry（條目）— 三型

共同欄位：

```json
{
  "entry_id": "ent_...",
  "entry_type": "narrative | ritual | calendar_custom",
  "title": "...",
  "culture_area": "east_asia_sinitic",   // §8.3 受控詞彙
  "temporal": { ... },                    // §5.4
  "geo": { ... },                         // §8.4
  "summary": "...",                       // 自撰摘要，非原文複製
  "evidence": [ ... ],                    // §5.6，至少 1 條
  "relations": [ ... ],                   // §5.5
  "annotation_layers": { ... }            // §5.7
}
```

**narrative 專屬欄位**：

```json
{
  "characters": [{"name": "...", "role_propp": "hero | villain | donor | helper | princess | dispatcher | false_hero | other"}],
  "propp_sequence": null,      // 由 L2 寫入 annotation_layers，此處僅存人工確認版
  "atu_types": [],             // 人工確認的型號列表
  "motifs": []                 // 人工確認的 motif 編碼列表
}
```

**ritual 專屬欄位**：

```json
{
  "purpose": ["offering"],       // 受控詞彙：offering | purification | exorcism | funerary | healing | initiation | divination_rite | calendrical | vow | other
  "target": ["deities"],         // deities | ancestors | ghosts_spirits | nature_forces | buddhas_bodhisattvas | unspecified
  "medium": ["smoke", "fire"],   // 受控詞彙：smoke | fire | water | food | incense | libation | chant | dance | sacrifice_animal | sacrifice_bloodless | text_recitation | other
  "offerings": ["juniper", "grain"],   // 自由詞彙＋原文對照
  "officiant": "...",            // 執行者資格描述
  "timing_rule": "...",          // 時間條件（節氣/月相/特定日），自由文字＋可選結構化欄位
  "procedure": [
    {"step": 1, "action": "...", "evidence_ref": "unit_..#c120-340"}
  ]
}
```

規則（X-07 的落地）：`procedure` 為有序陣列，**每一步的 `evidence_ref` 必填**，指向 text_unit 內的字元範圍。lint 工具檢查步驟數 ≥ 1 且 evidence_ref 全部可解析（P0-05）。

**calendar_custom 專屬欄位**：

```json
{
  "date_rule": {
    "calendar": "lunisolar_chinese | gregorian | julian | islamic | hebrew | other",
    "rule_text": "農曆七月十五",
    "rule_struct": {"month": 7, "day": 15}   // 可為 null（規則無法結構化時）
  },
  "periodicity": "annual | monthly | multi_year | irregular",
  "linked_rituals": [],    // entry_id 列表
  "linked_narratives": []  // entry_id 列表
}
```

### 5.4 temporal（時間區間模型）— 本規格最重要的資料結構

**設計原則：神話沒有出生證明。** 任何時間主張必須指明「哪一種時間」與「證據多硬」。

```json
{
  "claims": [
    {
      "claim_kind": "earliest_attestation",  // earliest_attestation | composition | oral_origin_estimate | narrative_setting | tradition_active
      "interval": {"start": -320, "end": -280},   // 天文年號整數（西元前 300 年 = -299；見下方規則）
      "precision": "decade",   // day | year | decade | century | millennium
      "evidence_grade": "B",
      "basis": "unit_...",     // 支持此主張的 text_unit 或文獻書目
      "note": ""
    }
  ]
}
```

規則：

- 年份採**天文年號**（astronomical year numbering）：西元 1 年 = 1，西元前 1 年 = 0，西元前 300 年 = -299。全系統唯一表示法，匯入器負責轉換，CLI 輸出時轉回 BCE/CE 人類可讀格式。
- `interval.start <= interval.end` 恆成立；未知端點以 `null` 表示並要求 `precision: "millennium"` 以下不得使用（防止假開放區間）。
- **evidence_grade 受控詞彙**：
  - `A`：有紀年的實物證據（手稿、碑銘、簡牘）
  - `B`：學界共識範圍（多個獨立學術來源一致）
  - `C`：單一學者估計
  - `D`：傳統說法／無法考證
- 單點年份（start == end 且 precision == "year" 以上）僅允許 evidence_grade A（X-06）。
- `tradition_active` 用於「此傳統在此區間持續存在」，是 SLICE 查詢的主要依據之一。

### 5.5 relations（條目關係線）

```json
{"rel_type": "ritual_derives_from_narrative", "target": "ent_...", "evidence": ["unit_..."]}
```

受控詞彙：`ritual_derives_from_narrative`、`festival_performs_ritual`、`narrative_explains_custom`、`variant_of`、`shares_motif_with`（後者由系統自動生成，標記 `auto: true`）。

人工關係線必附 evidence；自動關係線必附生成規則版本號。

### 5.6 evidence / provenance（回溯鏈）

每條 entry 至少 1 條 evidence；每條 evidence 指向 `unit_id` + 可選字元範圍：

```json
{"unit_ref": "unit_01H...#c120-340", "support_type": "direct | paraphrase | scholarly_inference"}
```

這是館報 claim_trace 哲學的移植：**庫內沒有無出處的知識**。

### 5.7 annotation_layers（標註分層）

```json
{
  "human": {"motifs": [...], "atu": [...], "propp": [...], "annotator": "yueyue", "date": "..."},
  "machine": {"motifs": [...], "atu_candidates": [{"type": "ATU 425C", "score": 0.71, "engine_version": "0.2.0"}], "propp": [...]}
}
```

規則：machine 層永遠不覆寫 human 層；查詢預設回傳 human 層，`--include-machine` 才含機器判定，且輸出中明確標記。

### 5.8 motif_index（Thompson Motif-Index 資料庫）

```json
{"motif_code": "A1010", "chapter": "A", "label": "Deluge", "parent": "A1000", "depth": 2, "source_edition": "Thompson 1955-58 (public domain US)"}
```

- 章節受控集合：`A B C D E F G H J K L M N P Q R S T U V W X Z`（共 23 章；**無 I、O、Y**，這是原索引的設計，匯入器須以此驗證資料完整性）。
- 編碼樹狀結構必須可導航（父子鏈完整，無孤兒節點）——P0-04。

---

## 6. 語料策略與匯入規格（L1）

### 6.1 資料來源與授權表

| 來源 | 內容 | 授權狀態 | 匯入策略 |
| --- | --- | --- | --- |
| Thompson Motif-Index：TMI_as_CSV（Mellmann 2020, OSF DOI: 10.17605/OSF.IO/XEB67） | 母題分類全集之結構化 CSV（46,302 列） | **CC BY 4.0**（原索引本身為美國公有領域） | 全量匯入（§6.3）；所有含此資料的輸出須附 Mellmann 出處標註 |
| ATU 索引（Uther 2004） | 故事型別 | **有版權** | 僅存型號骨架＋自撰摘要，禁止複製描述文字（X-08） |
| Project Gutenberg | 神話文本、《金枝》等 | 公有領域 | 全文匯入 |
| Sacred Texts Archive | 宗教原典譯本 | 逐篇確認（多為 PD） | 逐篇記錄授權後匯入 |
| CBETA 電子佛典 | 漢傳佛典（含儀軌） | CC BY-NC-SA | 匯入，license 欄位如實記錄；衍生輸出遵守 NC 條款 |
| Kanripo 漢籍リポジトリ | 道藏等漢籍 | 逐篇確認 | 逐篇記錄授權後匯入 |
| DRH | 宗教史時空資料 | 開放取用 | **僅參考設計，不匯入資料**（避免授權與資料血統複雜化） |
| aft.csv（j-hagedorn/trilogy, Zenodo DOI: 10.5281/zenodo.6575263） | 1,518 則附 ATU 型號之民間故事全文（golden corpus 來源） | 從嚴認定 **CC BY-NC-SA 4.0**（repo LICENSE.md；README 稱 BY-SA 且聲明內容為 PD 或已獲授權，兩者矛盾取嚴） | 僅作測試 fixtures（golden corpus），不進查詢語料庫；輸出附 trilogy 出處標註 |

匯入器共同規則：

- 每次匯入寫入 `data/ingest_log/ingest_YYYYMMDD_HHMMSS.json`：來源、檔案清單、checksum、成功/失敗計數。
- 授權不明 → 拒收（§5.1）。
- 同一 checksum 重複匯入 → idempotent，跳過並記 log（不報錯、不重複建 doc）。

### 6.2 文本切分規格

- 英文散文：以雙換行切段；超過 2,000 字元的段落再以句界切分。
- 中文佛道藏（CBETA TEI-XML）：以 TEI 結構標籤（卷、品、段）切分，保留原始行號對照。
- 切分結果必須滿足 §5.2 的字元定位可逆性。

### 6.3 Motif-Index 匯入規格

輸入：`input/motif_index/tmi.csv`（TMI_as_CSV，Mellmann 2020）。
**唯一合法來源檔**，SHA256 已登記於 DEVLOG.md：`deff145d441ae395066798a0466dab18f18a888ffa64b974dfea6db2c00504cb`。
匯入器啟動時先驗 checksum，不符即 abort。匯入器不做網路抓取。

檔案格式（已實測確認）：

- UTF-8、**無 BOM**（讀取仍規定 `utf-8-sig`，容忍 BOM 有無），逗號分隔、雙引號包欄，1 標頭列 + 46,302 資料列。
- 十欄：`code`（母題編碼）、`[sorting field]`（排序鍵）、`1st ed.`、`chapter`、`division1`、`division2`、`division3`、`section ("tens")`、`MOTIF`（格式 `編碼. 標籤文字`）、`bibliographies`。

解析規則：

- `motif_code` ← `code` 欄；`label` ← `MOTIF` 欄去除開頭之 `編碼. ` 前綴；`chapter` ← 編碼首字母（並與 `chapter` 欄交叉驗證，不符列進 quarantine）。
- 階層：以點號編碼推導父鏈（`A162.2` 父為 `A162`，`A1.1` 父為 `A1`）；無點編碼的父為章節點；`division1–3` 與 `section` 欄存為區段 metadata（`section_path`），不參與父鏈。父鏈缺節點（如 `A162.2` 存在但 `A162` 不在檔中）時自動補 placeholder 節點並標記 `implied: true`。
- `bibliographies` 欄原文存入 `biblio_raw`，本期不解析。
- `MOTIF` 欄前綴編碼與 `code` 欄不一致（label_prefix_mismatch，實測 4 列）：以 `code` 欄為真相、正常入庫、計數回報於匯入摘要。（v1.2 明文化，追認 R1 實作處置。）
- **已知邊角案例（實測數字，驗收用）**：
  - `code` 為空或不符 `^[A-Z][0-9]+(\.[0-9]+)*$` 的列：實測 62 列 → 全數進 `quarantine/`，理由 `malformed_code`。
  - 重複 `motif_code`（僅計有效編碼）：實測 **6 組**（A162.2、E755.2.8、K1821.2、K561.1.1、S222、Z64），各多餘 1 筆 → 保留檔案順序第一筆，其餘進 `quarantine/`，理由 `duplicate_code`。決定性處理，不得合併、不得擇優。
- 匯入結果驗收等式（P0-04）：`資料庫條目數 + quarantine 列數 = 46,302`（即有效來源 46,234 + quarantine 68）；23 章皆非空；無孤兒節點（placeholder 補齊後）。

### 6.4 ATU 骨架匯入規格

- 僅建立：型號（含字母後綴）、型別大類（Animal Tales / Tales of Magic / …的區間對照表）、與 Motif 的對應（來自公有領域文獻可考的對應關係）。
- `summary` 欄位一律為空字串，待人工或後續自撰填入。**不得**從任何有版權來源複製。

### 6.5 示範條目種子包（R3 fixtures）

目的：提供第一批帶時間主張的真實條目，作為 L3 時空層的實料 fixtures。位置：`input/seed_corpus/`（10 份館員筆記 .txt）與 `input/seed_entries.json`（v1.4 依實際部署路徑修正）。全部檔案之 SHA256 以包內 `SHA256SUMS.txt` 為準並登記於 DEVLOG。

性質聲明：館員筆記為策展人自撰之次級摘要文件（`doc_role: "study"`、`provenance_platform: "manual"`），逐段附真實公有領域文獻書目；不含原典長引文。條目 evidence 之 `support_type` 依實情標 `paraphrase` 或 `scholarly_inference`。此為內容建置期以原典全文取代前的過渡形態。

建置規則（R3 實作 `scripts/build_seed.py`，決定性）：

1. 先驗 `SHA256SUMS.txt` 全部一致，不符即 abort。
2. 以既有 L1 匯入器 ingest `seed_corpus/`（平台 `manual`；§6.2 雙換行切段）。
3. `seed_entries.json` 內之 evidence 採預解析格式 `{file, char_start, char_end, support_type}`；`procedure` 步驟採 `{step, action, evidence_file, char_start, char_end}`。建置器將 `(file, char 區間)` 解析為涵蓋該區間之 text_unit，改寫為正式 `unit_…#c…` 引用後，經 schema 驗證寫入資料庫。區間跨 unit 或無法解析 → abort（不得靜默調整）。
4. 條目數恆為 10；重跑 idempotent。

---

## 7. 形態學引擎（L2）

### 7.1 引擎定位

L2 做三件事：(a) 管理 Propp 功能序列的表示與驗證；(b) 對 narrative 條目產生 ATU 型別候選（rule-based baseline）；(c) 管理 motif 標註的儲存與檢索。**不做**：訓練神經網路模型（ML 介面預留，實作為 P2）。

### 7.2 Propp 功能全集（受控詞彙，31 功能）

| 代碼 | 功能 | 代碼 | 功能 |
| --- | --- | --- | --- |
| β | absentation 離家 | G | spatial transference 空間轉移 |
| γ | interdiction 禁令 | H | struggle 交鋒 |
| δ | violation 違禁 | J | branding 標記 |
| ε | reconnaissance 刺探 | I | victory 勝利 |
| ζ | delivery 情報洩露 | K | liquidation 缺失消解 |
| η | trickery 詭計 | ↓ | return 歸返 |
| θ | complicity 中計 | Pr | pursuit 追逐 |
| A / a | villainy 加害 / lack 缺失 | Rs | rescue 獲救 |
| B | mediation 斡旋 | O | unrecognized arrival 隱身歸來 |
| C | counteraction 決意對抗 | L | unfounded claims 冒功 |
| ↑ | departure 出發 | M | difficult task 難題 |
| D | donor test 贈與者考驗 | N | solution 解題 |
| E | hero's reaction 主角反應 | Q | recognition 相認 |
| F | magical agent 獲得法寶 | Ex | exposure 揭穿 |
|  |  | T | transfiguration 變容 |
|  |  | U | punishment 懲罰 |
|  |  | W | wedding 婚禮/登基 |

儲存格式：`propp_sequence` 為代碼陣列（如 `["a", "B", "C", "↑", "D", "E", "F", "G", "H", "I", "K", "↓", "W"]`），內部以 ASCII 安全代碼存（`UP`/`DOWN` 代替箭頭），CLI 輸出時轉回符號。

序列驗證器（deterministic，P0-06）：

- 代碼必須屬於受控集合。
- 順序軟規則檢查：Propp 主張功能大致依上表順序出現。驗證器輸出 `order_violations` 清單（警告，不阻擋），因為真實文本存在倒敘與省略——**這是紀錄事實，不是判死刑**。

### 7.3 ATU 判定器（rule-based baseline）

輸入：narrative 條目（含 motif 標註、Propp 序列、全文）。
輸出：至多 5 個候選，各附分數與依據：

```json
{"type": "ATU 425C", "score": 0.71, "basis": ["motif:B640.1", "propp:M,N,Q"], "engine_version": "..."}
```

計分規則（決定性，寫死在 config/atu_rules.yaml）：

- motif 對應命中：每命中一條 +w1
- Propp 序列片段吻合：+w2
- FTS5 關鍵詞命中（型別關鍵詞表）：+w3
- 權重 w1–w3 放 config，預設值由第二輪以 golden set 網格搜尋後寫入報告（不是拍腦袋）。

**低信心處理（fail-mode 的一部分）**：最高分候選 < 門檻 → 輸出 `"unclassified"`，禁止硬給答案。

### 7.4 golden corpus（黃金測試集）

來源：`input/golden_source/aft.csv`（trilogy 資料集）。
**唯一合法來源檔**，SHA256 已登記於 DEVLOG.md：`5214f213b2ef99dded16fcd4f5fca9b1e2c0675aff99ea475b1839c21f441ba1`。
建置器啟動先驗 checksum，不符即 abort；不做網路抓取。

檔案格式（已實測確認）：UTF-8 CSV，1 標頭列 + 1,518 資料列，八欄：`atu_id`、`tale_title`、`provenance`、`notes`、`source`、`text`、`data_source`、`date_obtained`。

決定性推導規則：

- 合格條件：`atu_id` 非空且符合 `^[0-9]+[A-Z]?\*?$`（去除前後空白後），且 `text` 去除前後空白後長度 ≥ 300 字元。
- **驗收等式（實測）**：合格 1,492 則（不同 ATU 型別 182 個）、排除 26 則（全部因 text 過短）；1,492 + 26 = 1,518。
- 全體合格列即為 golden corpus，不做抽樣、不做人工挑選；每則 fixture 保留 `source` 與 `provenance` 欄以維持出處鏈。
- golden corpus 僅存在於 `tests/golden/`，屬測試 fixtures，**不得**匯入 `data/mythos.db` 查詢語料庫（授權隔離）。

**編輯附註清洗（v1.4）**：合格判定（選入規則）以原始 text 計算，維持 1,492 + 26 = 1,518 等式不變；選入後、建 fixture 前，對每則 text 施決定性清洗：以 `(?<=[.!?])\s+` 切句，移除命中 `(?i)(aarne|uther|thompson|type\s+[0-9]+[A-Za-z]?\*?)` 之句子，其餘原樣保留。關鍵詞表與權重須以**清洗後**語料重導、重跑網格，新基線覆寫 `reports/atu_baseline.md`（保留舊值於「v1 (uncleaned)」小節供對照）；P1-04 的比較基準自此改為新基線。

準確率指標定義：top-1 / top-3 accuracy、unclassified rate，於全體 1,492 則（清洗後文本）上計算。
**P0 不設準確率門檻**（門檻是研究結果不是規格拍板）；P0 要求：管線可跑、每個判定附 basis、指標報告可重現生成。實測基線寫入 `reports/atu_baseline.md`，P1 要求 top-3 ≥ 報告基線（防止後續輪次退化）。

---

## 8. 時空層（L3）

### 8.1 區間代數

實作 Allen 區間關係的子集：`before / after / overlaps / contains / contained_by / meets`。所有時間查詢語意以此定義，單元測試覆蓋每一種關係 × 邊界情況（相等端點、null 端點）。

### 8.2 時間查詢語意（規格寫死，Codex 不得自行詮釋）

`as_of(year, mode)` 對條目 e 的判定：

- `mode=attested`：e 存在 `earliest_attestation` claim 且 `interval.end <= year` → 「至 year 年，此條目已有文獻見證」。
- `mode=extant`：e 存在 `tradition_active` claim 且 `interval` contains year → 「year 年時此傳統活躍」。
- 條目無對應 claim → 不出現在結果，且 SLICE 報告的 `coverage` 區塊記錄「該文化區有 N 條條目因缺乏時間主張而未納入」。**沉默的資料要被點名，不是被隱藏。**

### 8.3 culture_area 受控詞彙

第一版受控詞彙表（config/culture_areas.yaml，可擴充但需版本化）：

```
east_asia_sinitic / east_asia_japonic / east_asia_koreanic /
south_asia_indic / southeast_asia / central_asia_steppe /
west_asia_mesopotamian / west_asia_levantine / west_asia_iranian /
anatolia / egypt_nile / greece_aegean / rome_italic / celtic /
germanic_norse / slavic / baltic / finno_ugric /
sub_saharan_west / sub_saharan_east / sub_saharan_south /
north_america_indigenous / mesoamerica / andes / amazonia /
oceania_polynesia / oceania_melanesia / oceania_micronesia / australia_indigenous /
himalaya_tibetan
```

規則：culture_area 是文化史單位不是現代國界；一條 entry 恰好一個主要 culture_area，可另有 `secondary_areas`。詞彙表變更視同 schema 變更（X-01 同級管制）。

### 8.4 geo（地理欄位）

```json
{"culture_area": "...", "secondary_areas": [], "region_note": "Ganges basin", "lat": null, "lon": null}
```

座標選填；有座標時必須附 evidence（考古遺址、明確地名）。

### 8.5 SLICE 查詢輸出

`mythos slice --year -299 --mode attested` 輸出單一 JSON（stdout），其中內嵌人類可讀之 `markdown` 欄位（v1.4 對齊 §10.1；不設 `--out` 參數）。報告內容：各 culture_area 一節，列出已見證的 traditions / entries（按 entry_type 分組）、每條附 evidence_grade 統計、附 coverage 區塊（§8.2）。

---

## 9. 比較層與 Query DSL（L4）

### 9.1 DSL 動詞（僅四個，禁止擴充）

```
FIND    <entry_type> WHERE <條件> [ACROSS cultures]
COMPARE motif(<code>) | ritual_feature(<欄位>=<值>) BY culture_area
SLICE   year=<年> [mode=attested|extant] [SHOW <區塊>]
TRACE   <motif|atu> FROM <entry_id>       # 追此條目的母題在庫內的分布
```

文法以 EBNF 寫入 `docs/dsl-grammar.ebnf`，parser 手寫遞迴下降（不引入 parser generator 依賴）。語法錯誤訊息必須指出行、列與期望的 token。

### 9.2 範例（同時作為驗收 fixture）

```
# UC-4 煙供跨文化對照
FIND ritual WHERE purpose=offering AND medium=smoke ACROSS cultures

# UC-1 洪水母題
COMPARE motif(A1010) BY culture_area

# UC-2 西元前 300 年橫切
SLICE year=-299 mode=attested

# 從某則敘事追母題分布
TRACE motif FROM ent_01H...
```

### 9.3 報告輸出

每個 DSL 查詢支援 `--out md|json`。Markdown 報告格式規格化（標題、來源附註、生成時間、查詢原文回顯），schema 驗證 JSON 輸出（schemas/query_result.schema.json）。

---

## 10. 介面層（L5）

### 10.1 CLI 指令總表（名稱寫死，X-10）

```
mythos init                          # 建立空資料庫
mythos ingest --source <dir> --platform <受控詞彙>
mythos import-motifs --file <path>
mythos import-atu-skeleton --file <path>
mythos entry add|show|lint [--id]
mythos annotate propp|motif|atu --entry <id> ...
mythos classify atu --entry <id> [--include-machine]
mythos query "<DSL 字串>" [--out md|json]
mythos slice --year <int> [--mode ...]
mythos validate --all                # 全庫 schema + provenance + lint
mythos stats                         # 庫存統計
```

### 10.2 Web viewer（P2，本期不實作）

唯讀、靜態輸出、無後端狀態。僅在 P0/P1 全綠後考慮。

---

## 11. 專案結構

```
mythos-compiler/
├── config/
│   ├── culture_areas.yaml
│   ├── atu_rules.yaml
│   ├── controlled_vocab.yaml      # purpose/target/medium 等受控詞彙
│   └── lint_rules.yaml
├── schemas/                        # X-01 管制區
│   ├── source_document.schema.json
│   ├── text_unit.schema.json
│   ├── entry_narrative.schema.json
│   ├── entry_ritual.schema.json
│   ├── entry_calendar.schema.json
│   ├── temporal_claim.schema.json
│   ├── motif.schema.json
│   └── query_result.schema.json
├── input/                          # 專案擁有者放置的原始檔
├── data/
│   ├── mythos.db                   # SQLite
│   ├── ingest_log/
│   └── quarantine/
├── src/mythos/
│   ├── storage/                    # L0
│   ├── corpus/                     # L1：ingest, splitter, importers
│   ├── morphology/                 # L2：propp, atu_classifier, motif_store
│   ├── spacetime/                  # L3：intervals, slice
│   ├── compare/                    # L4：dsl_parser, dsl_exec, reports
│   └── cli.py                      # L5
├── scripts/
│   └── check_layering.py
├── tests/
│   ├── golden/
│   └── test_*.py
├── reports/
├── docs/dsl-grammar.ebnf
├── BLOCKED.md
├── CHANGELOG.md
└── README.md
```

---

## 12. 四輪 Codex 切分

| 輪次 | 範圍 | 主要交付 | 對應驗收 |
| --- | --- | --- | --- |
| R1 | L0＋L1 全部 | repo 骨架、schemas 落地、SQLite 層、四個匯入器（Gutenberg 純文字、Sacred Texts、CBETA TEI、Motif-Index）、text_unit 切分、lint 工具、`validate`/`stats`/`ingest` CLI | P0-01～05、P0-09 |
| R2 | L2 全部 | Propp 序列驗證器、ATU rule-based 判定器、golden corpus 建置、baseline 報告 | P0-06～07、P1-04～05 |
| R3 | L3 全部 | 區間代數、temporal claim 查詢、culture_area 索引、SLICE | P0-08、P1-06 |
| R4 | L4＋L5 收尾 | DSL parser/executor、四動詞查詢、報告輸出、CLI 全指令整合、全量 conformance | P0-10～12、P1-07～08 |
| R5 | 靜態站點（P2 首項） | `export-site` 指令、四頁面站點、Pages 部署佈局 | P0-15～18 |

跨輪介面：每輪開始前先讀上一輪的 `reports/round_N_conformance.md` 與 `dev-notes/`；每輪不得修改前輪已通過驗收的對外行為（回歸測試全綠為每輪 P0 前置）。

---

## 13. 驗收標準

所有驗收項必須是**可執行指令＋可判定輸出**。

### P0（該輪必過，缺一即該輪不收貨）

| 編號 | 驗收項 | 驗收指令 |
| --- | --- | --- |
| P0-01 | 全部 schema 通過 meta-validation，任一 entry 樣本寫入後 `validate --all` 全綠 | `mythos validate --all` |
| P0-02 | 授權不明文獻被匯入器拒收並記 log | `pytest tests/test_ingest_license.py` |
| P0-03 | 任意 text_unit 的 char_start/end 能切回原文完全一致 | `pytest tests/test_unit_roundtrip.py` |
| P0-04 | tmi.csv checksum 閘門生效（不符即 abort）；`庫內條目 + quarantine = 46,302`；quarantine 恰為 62 筆 malformed + 6 筆 duplicate（共 68）；23 章皆非空；無孤兒節點 | `pytest tests/test_motif_import.py` |
| P0-05 | ritual.procedure 每步 evidence_ref 可解析；缺 evidence 的 entry 被 lint 攔下 | `mythos entry lint` + pytest |
| P0-06 | Propp 序列驗證器：非法代碼拒收、順序違規列入警告不阻擋 | `pytest tests/test_propp.py` |
| P0-07 | ATU 判定器每個候選附 basis；低於門檻輸出 unclassified | `pytest tests/test_atu_classifier.py` |
| P0-08 | 區間代數六關係 × 邊界情況全綠；X-06 假精確年份被 lint 攔下 | `pytest tests/test_intervals.py tests/test_temporal_lint.py` |
| P0-09 | 分層依賴檢查通過（L2 不 import L3/L4 等） | `python scripts/check_layering.py` |
| P0-10 | 四個 DSL 動詞的範例查詢（§9.2）全部可執行且輸出通過 schema 驗證 | `pytest tests/test_dsl_fixtures.py` |
| P0-11 | SLICE 輸出含 coverage 區塊；無時間主張的條目被點名而非消失 | `pytest tests/test_slice_coverage.py` |
| P0-12 | 同 checksum 重複匯入 idempotent；`--dry-run` 不寫任何檔 | `pytest tests/test_idempotent.py` |
| P0-13 | 種子包建置後：`slice --year -299 --mode attested` 結果**恰為** ent_01SEED05（吉爾伽美什洪水）一條；`--mode extant` 結果**恰為** ent_01SEED01（agnihotra）一條；coverage 區塊點名其餘條目（含計數） | `pytest tests/test_slice_seed.py` |
| P0-14 | §9.2 四句範例於種子語料之精確結果：(a) `FIND ritual WHERE purpose=offering AND medium=smoke ACROSS cultures` 恰為 ent_01SEED02（himalaya_tibetan）與 ent_01SEED04（west_asia_levantine）兩條；(b) `COMPARE motif(A1010) BY culture_area` 恰為 west_asia_mesopotamian: 1（ent_01SEED05），且附 motif_index 標籤 "Deluge"；(c) SLICE 同 P0-13；(d) `TRACE motif FROM ent_01SEED05…` 回傳 A1010 之庫內分布恰為自身一條 | `pytest tests/test_dsl_seed.py` |

### P1（應過）

| 編號 | 驗收項 |
| --- | --- |
| P1-01 | mypy --strict 全綠 |
| P1-02 | 測試覆蓋率 ≥ 85%（不含 CLI 殼層） |
| P1-03 | quarantine 機制：解析失敗行可回溯、可重試 |
| P1-04 | ATU top-3 accuracy ≥ `reports/atu_baseline.md` 記錄之基線 |
| P1-05 | golden corpus 恰為 1,492 則（等式 1,492 + 26 = 1,518 成立）、每則含出處欄位 |
| P1-06 | SLICE year=-299 在示範語料上產出非空報告且人工抽查無時代錯置 |
| P1-07 | DSL 語法錯誤訊息含行列與期望 token |
| P1-08 | （由 P0-14(a) 取代，見 v1.4 修訂紀錄） |

### P2（之後）

Web viewer、ML 判定器、週期性語料擴充、多語 UI、與阿卡夏圖書館 App Shell 整合。

---

## 14. 其他工程規範

### 14.1 fail_mode

```
來源檔缺失：            skip_with_warning（記 ingest_log）
單行解析失敗：          quarantine（不得靜默丟棄）
判定信心不足：          output_unclassified（不得硬給）
資料庫 schema 版本不符： abort（不得自動 migrate）
DSL 語法錯誤：          error_with_location
```

### 14.2 依賴白名單（X-02）

`pydantic`, `jsonschema`, `lxml`（CBETA TEI 解析）, `python-dateutil`, `PyYAML`, `rapidfuzz`, `pytest`, `pytest-cov`, `mypy`。其餘一律 BLOCKED 流程申請。

### 14.3 Commit 規範

`[R{輪次}][{層}] 一句話`，例：`[R1][L1] Motif-Index importer with orphan-node check`。

---

## 15. 開放問題（已知、待規格修訂解決，不歸 Codex 決定）

1. 中文敘事語料第一批選書（先儀軌、敘事層 R2 後補充）。

2. culture_area 詞彙表的細分粒度是否需要第二層。
3. ATU 自撰摘要的撰寫排程（人工工作，不在四輪內）。

---

## 16. R5：靜態站點匯出與 GitHub Pages 部署

### 16.1 定位

新增 CLI 指令 `mythos export-site --out-dir docs/`：讀取本機資料庫，產出免後端的唯讀靜態站點。部署目標為 GitHub Pages（repo Settings → Pages → main 分支 `/docs` 目錄）。無框架：純 HTML/CSS/JS，延續無 web framework 之依賴原則。

### 16.2 站點頁面（四頁，僅此）

1. `index.html` 館藏：全部 entries 卡片（含時間主張、證據等級章、儀軌程序摺疊），依 entry_type / culture_area 篩選。
2. `slice.html` 時光刀：**任意年份**輸入 + attested/extant 切換；§8.2 語意於瀏覽器端以 JS 重新實作；含 coverage 區塊（落選者點名 + 原因分類）。
3. `motifs.html` 母題檔案：23 章導航 + 標籤子字串搜尋。46,949 節點依章切分為資料檔,按需載入。
4. `about.html`：資料來源與授權標註（Mellmann CC BY 4.0 必列）、生成 metadata（commit、生成時間、庫存統計）。

### 16.3 資料內嵌規則（file:// 相容）

- 站點資料一律以 **JS 賦值檔**（`data/*.js`，內容為 `window.MYTHOS_xxx = {...};`）經 `<script src>` 載入。**禁止** `fetch()` 本地 JSON——`file://` 下瀏覽器同源政策會使其失效，站點必須「雙擊即可用」與「Pages 上可用」同時成立。
- 母題資料檔按章切分（`data/motifs_A.js` …），單檔不得超過 2 MB。

### 16.4 授權隔離（硬規則）

- **golden 語料（aft.csv 之故事全文與衍生 fixture）不得以任何形式出現在站點輸出**——公開網站即再散布,CC BY-NC-SA 條款風險不由站點承擔。站點可出現的資料僅限:motif index（CC BY,about 頁附 Mellmann 標註）、種子條目與館員筆記（本專案自撰）、統計數字。
- 匯出器內建黑名單檢查:輸出目錄任何檔案含 golden 文本片段（以 fixture 之 tale_title + text 前 80 字元比對）即 abort。

### 16.5 決定性與視覺

- 同一資料庫重複匯出,除 about 頁之生成時間欄位外,輸出**位元級一致**（檔案排序、JSON key 排序皆固定）。
- 視覺語言以 repo 內 `design/reference-viewer.html`（已核可之設計原型）為準:沿用其色彩 token、字體堆疊、卡片/時間軸構型。可重構程式碼,不可偏離視覺方向。

### 16.6 驗收（併入 §13）

| 編號 | 驗收項 | 驗收指令 |
| --- | --- | --- |
| P0-15 | 匯出決定性:同庫兩次匯出,除生成時間外位元級一致 | `pytest tests/test_export_determinism.py` |
| P0-16 | SLICE 跨語言一致:年份 {-1000, -612, -299, 0, 1000, 1895, 2026} × 兩模式,JS 端結果（以 node 或無頭解析執行匯出之 JS 邏輯）與 `mythos slice` Python 輸出之 included/excluded 集合完全一致 | `pytest tests/test_slice_parity.py` |
| P0-17 | 授權隔離:輸出目錄不含任何 golden 文本片段;about 頁含 Mellmann CC BY 標註;黑名單檢查機制有測試證明其會攔截 | `pytest tests/test_export_license.py` |
| P0-18 | file:// 相容:輸出無任何 `fetch(` 呼叫;所有資料經 script 標籤載入;`.nojekyll` 存在 | `pytest tests/test_export_offline.py` |

*— 規格終 —*
