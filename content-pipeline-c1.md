# 館藏編目協定 C1（content-pipeline-c1.md）

> 目的:規模化擴充館藏,同時不破壞「庫內沒有無出處知識」的地基。
> 分工:原文來自真實文獻;GPT 讀原文草擬條目(machine 層);人工複核升格(human 層);lint 與驗收照舊。
> 本協定是工作流程,不是工程規格;不動 schemas、不動程式碼。

---

## 一、鐵律(繼承自主規格)

1. **GPT 不是資料來源。**任何未入庫的「它記得的」內容,一律不採。條目的每一句主張必須能指向庫內 text_unit。
2. GPT 產出一律寫入 `annotation_layers.machine` 與草稿區;升格 human 層前必經人工複核。
3. 時間主張照 §5.4:區間 + 精確度 + A–D 證據等級;單點年份僅限 A 級。抓不準就寫寬、標 C/D,**寬而誠實勝過窄而虛構**。
4. 新條目以中文為主(title 可中英並列,summary 必為中文)。

## 二、每批次流程(一批 = 一部文獻)

```
① 選書     → 從書單挑一部,確認公有領域來源與授權
② 取文     → 下載純文字/TEI,放 input/corpus/<書名>/,SHA256 登記 DEVLOG
③ 入庫     → mythos ingest --source ... --platform <來源>
④ 抽段     → mythos entry 相關指令或直接查 unit,取出要編目的段落(含 unit_id 與字元座標)
⑤ GPT 編目 → 用第四節模板,一次餵一~三個段落,要求輸出 entry JSON 草稿
⑥ 機器檢   → mythos entry lint(evidence 可解析、X-06、schema 驗證)
⑦ 人工複核 → 第五節清單逐項打勾,通過者升格 human 層
⑧ 重匯站點 → mythos export-site --out-dir docs/ → commit → push
```

## 三、第一批書單(公有領域,中文優先)

| 文獻 | 來源 | 預期條目型 | 備註 |
| --- | --- | --- | --- |
| 《山海經》 | 維基文庫 | narrative(神怪地理) | 條目密度極高,單卷可出數十條 |
| 《搜神記》 | 維基文庫 | narrative(志怪) | 敘事完整,適合練 Propp 標註 |
| 《荊楚歲時記》 | 維基文庫 | calendar_custom | 歲時型的完美原料,逐月成條 |
| 《楚辭·九歌》 | 維基文庫 | ritual(祭歌) | 儀式詩;procedure 從文本推,證據等級老實標 |
| 《禮記》全本 | 維基文庫/ctext | ritual + calendar | 月令已有種子,可擴其餘各月與祭禮篇 |
| Prose Edda(Brodeur 譯 1916) | Gutenberg | narrative | 北歐神話主庫 |
| 《古事記》(Chamberlain 譯 1882) | Sacred Texts | narrative | 日本創世與神代卷 |
| 金枝(已在授權表) | Gutenberg | ritual 比較材料 | 當佐證文獻,非條目主源 |
| 漢傳焰口/煙供類儀軌 | CBETA | ritual | 順周堂需求;NC 條款注意,全文不出站 |

## 四、GPT 編目 prompt 模板(整段複製,替換〔〕)

```
你是「神話形態學編譯器」的編目員。你的工作是把我提供的原文段落整理成結構化條目草稿。

## 絕對規則
1. 你只能使用我在下方提供的原文。禁止使用你記憶中的任何版本、註釋、學術知識來「補完」內容。
2. 每個欄位若原文不足以支撐,填 null 或留空,並在 notes 說明「原文未載」。寧缺勿造。
3. 時間主張(temporal claims):除非我在「補充書目資訊」中提供,否則一律不填年代——留給複核者。你若填,只能依據我提供的資訊,並標明證據等級。
4. summary 用繁體中文,120 字內,只概括原文內容。
5. 儀軌類的 procedure:每一步必須附 evidence 欄位,值為該步驟依據的原文句子(逐字抄錄原文,供複核者定位),不得改寫後宣稱是原文。

## 條目 schema(輸出純 JSON,不要其他文字)
{
  "entry_type": "narrative | ritual | calendar_custom",
  "title": "中文標題(可附原文篇名)",
  "culture_area": "〔文化區代碼,見附表〕",
  "summary": "繁中摘要",
  "characters": [...],        // narrative 用
  "purpose": [...], "target": [...], "medium": [...],   // ritual 用,受控詞彙見附表
  "procedure": [{"step": 1, "action": "...", "evidence": "原文句子逐字"}],  // ritual 用
  "date_rule": {...}, "periodicity": "...",             // calendar 用
  "motif_candidates": ["若你認為對應某 Thompson 母題,列編碼,標記為候選"],
  "notes": "原文歧義、缺漏、你不確定的地方,逐條列出"
}

## 原文段落(unit: 〔unit_id〕, 出處: 〔書名卷篇〕)
〔貼上原文〕

## 補充書目資訊(複核者提供,可為空)
〔成書年代的學術共識區間、譯者、底本等;無則寫「無」〕
```

## 五、人工複核清單(升格 human 層前逐項)

- [ ] summary 只說了原文有的事?(對照原文讀一遍)
- [ ] procedure 每步的 evidence 句子真的在原文裡?(搜尋比對,一步都不能少)
- [ ] motif_candidates 逐一查庫:編碼存在、標籤語意相符?(GPT 最愛在這裡發明編碼)
- [ ] 時間主張是複核者依書目資訊填的,不是 GPT 猜的?證據等級誠實?
- [ ] culture_area、受控詞彙全部在詞彙表內?
- [ ] `mythos entry lint` 綠?
- [ ] notes 裡 GPT 自報的不確定處,都處理了?

## 六、C2 預告(另立協定)

母題索引中文對照層:46,949 條 label 之 LLM 翻譯,存為獨立翻譯層(不覆寫原文),逐章抽樣 3% 人工校對,站點顯示「中文(機譯)/英文原文」雙行。
