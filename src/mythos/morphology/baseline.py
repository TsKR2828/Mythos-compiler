"""Reproducible AFT keyword-rule derivation, grid search, and baseline report."""

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, Iterable, Mapping, Sequence, cast

import yaml  # type: ignore[import-untyped]

from mythos.errors import MorphologyError
from mythos.jsonutil import atomic_write_text, canonical_json, sha256_file
from mythos.morphology.atu_classifier import (
    AtuRule,
    AtuWeights,
    ClassifierConfig,
    RuleBasedAtuClassifier,
    atu_sort_key,
    tokenize_text,
)
from mythos.morphology.golden import (
    FIXTURE_NAME,
    MANIFEST_NAME,
    REGISTERED_AFT_SHA256,
    load_golden_fixtures,
)
from mythos.paths import project_root


KEYWORDS_PER_TYPE: Final = 16
NORMALIZATION: Final = 20.0
ENGINE_VERSION: Final = "r4-rule-baseline-aft-v2"
MOTIF_GRID: Final = (1.0, 2.0, 3.0)
PROPP_GRID: Final = (0.5, 1.0, 1.5)
KEYWORD_GRID: Final = (0.25, 0.5, 1.0)
THRESHOLD_GRID: Final = (0.02, 0.05, 0.1, 0.2)
_NOMINAL: Final = (2.0, 1.0, 0.5, 0.05)
_V1_FIXTURE_SHA256: Final = "811fbf26fd64c1cd5a2892902d9e33b27b6b4cdfa88d91a09935019964f87bfb"
_V1_CONFIG_SHA256: Final = "9a087a504885dd2997f62c41d2d498357972669c361bf59a1aeb068fc322b370"
_V1_GRID_SHA256: Final = "e4dde6f1f05d370cbc0fcecb3ea11335d6437b0ae02646afedb069da60289981"
_STOPWORDS: Final = frozenset(
    """
    about above after again against all also am an and any are as at be because been before
    being below between both but by can could did do does doing down during each few for from
    further had has have having he her here hers herself him himself his how i if in into is it
    its itself just may me might more most much must my myself no nor not now of off on once only
    or other our ours ourselves out over own same she should so some such than that the their
    theirs them themselves then there these they this those through to too under until up very
    was we were what when where which while who whom why will with would you your yours yourself
    yourselves said says say came come went go one two three upon unto shall thee thou thy ye yet
    """.split()
)


@dataclass(frozen=True)
class BaselineMetrics:
    examples: int
    top1_correct: int
    top3_correct: int
    unclassified: int

    @property
    def top1_accuracy(self) -> float:
        return self.top1_correct / self.examples

    @property
    def top3_accuracy(self) -> float:
        return self.top3_correct / self.examples

    @property
    def unclassified_rate(self) -> float:
        return self.unclassified / self.examples

    def as_dict(self) -> dict[str, Any]:
        return {
            "examples": self.examples,
            "top1_correct": self.top1_correct,
            "top1_accuracy": round(self.top1_accuracy, 9),
            "top3_correct": self.top3_correct,
            "top3_accuracy": round(self.top3_accuracy, 9),
            "unclassified": self.unclassified,
            "unclassified_rate": round(self.unclassified_rate, 9),
        }


_V1_METRICS: Final = BaselineMetrics(1492, 1248, 1358, 0)


@dataclass(frozen=True)
class GridResult:
    weights: AtuWeights
    threshold: float
    metrics: BaselineMetrics

    def as_dict(self) -> dict[str, Any]:
        return {
            "weights": {
                "motif": self.weights.motif,
                "propp": self.weights.propp,
                "keyword": self.weights.keyword,
            },
            "threshold": self.threshold,
            "metrics": self.metrics.as_dict(),
        }


def _fixture_tokens(fixture: Mapping[str, Any]) -> frozenset[str]:
    return tokenize_text(str(fixture["text"])).difference(_STOPWORDS)


def derive_keyword_rules(fixtures: Sequence[Mapping[str, Any]]) -> tuple[AtuRule, ...]:
    """Derive compact discriminative word lists without copying source descriptions."""
    by_type: dict[str, list[frozenset[str]]] = defaultdict(list)
    global_frequency: Counter[str] = Counter()
    for fixture in fixtures:
        tokens = _fixture_tokens(fixture)
        atu_type = f"ATU {fixture['atu_id']}"
        by_type[atu_type].append(tokens)
        global_frequency.update(tokens)
    total_documents = len(fixtures)
    rules: list[AtuRule] = []
    for atu_type in sorted(by_type, key=atu_sort_key):
        documents = by_type[atu_type]
        local_frequency: Counter[str] = Counter()
        for tokens in documents:
            local_frequency.update(tokens)
        minimum_local = 1 if len(documents) <= 3 else max(2, math.ceil(len(documents) * 0.15))
        ranked: list[tuple[float, int, str]] = []
        for token, local_count in local_frequency.items():
            if local_count < minimum_local:
                continue
            global_count = global_frequency[token]
            if global_count > total_documents * 0.20:
                continue
            specificity = (local_count / len(documents)) * math.log(
                (total_documents + 1) / (global_count + 1)
            )
            ranked.append((specificity, local_count, token))
        ranked.sort(key=lambda item: (-item[0], -item[1], item[2]))
        if not ranked:
            fallback = [
                (local_count / len(documents), local_count, token)
                for token, local_count in local_frequency.items()
            ]
            fallback.sort(key=lambda item: (-item[0], -item[1], item[2]))
            ranked = fallback
        keywords = tuple(item[2] for item in ranked[:KEYWORDS_PER_TYPE])
        motifs: tuple[str, ...] = ()
        fragments: tuple[tuple[str, ...], ...] = ()
        if atu_type == "ATU 425C":
            motifs = ("B640.1",)
            fragments = (("M", "N", "Q"),)
        rules.append(
            AtuRule(
                atu_type=atu_type,
                motifs=motifs,
                propp_fragments=fragments,
                keywords=keywords,
            )
        )
    return tuple(rules)


def _precompute_keyword_counts(
    fixtures: Sequence[Mapping[str, Any]], rules: Sequence[AtuRule]
) -> list[tuple[str, list[tuple[str, int]]]]:
    result: list[tuple[str, list[tuple[str, int]]]] = []
    for fixture in fixtures:
        tokens = _fixture_tokens(fixture)
        counts = [
            (rule.atu_type, len(tokens.intersection(rule.keywords)))
            for rule in rules
        ]
        result.append((f"ATU {fixture['atu_id']}", counts))
    return result


def _metrics_for_grid(
    precomputed: Sequence[tuple[str, Sequence[tuple[str, int]]]],
    keyword_weight: float,
    threshold: float,
) -> BaselineMetrics:
    top1 = 0
    top3 = 0
    unclassified = 0
    for expected, counts in precomputed:
        candidates = [
            (
                atu_type,
                round(min(1.0, count * keyword_weight / NORMALIZATION), 6),
            )
            for atu_type, count in counts
            if count > 0
        ]
        candidates.sort(key=lambda item: (-item[1], atu_sort_key(item[0])))
        if not candidates or candidates[0][1] < threshold:
            unclassified += 1
            continue
        predicted = [item[0] for item in candidates[:5]]
        top1 += int(predicted[0] == expected)
        top3 += int(expected in predicted[:3])
    return BaselineMetrics(len(precomputed), top1, top3, unclassified)


def run_grid_search(
    fixtures: Sequence[Mapping[str, Any]], rules: Sequence[AtuRule]
) -> tuple[GridResult, tuple[GridResult, ...]]:
    precomputed = _precompute_keyword_counts(fixtures, rules)
    results: list[GridResult] = []
    for motif_weight in MOTIF_GRID:
        for propp_weight in PROPP_GRID:
            for keyword_weight in KEYWORD_GRID:
                for threshold in THRESHOLD_GRID:
                    results.append(
                        GridResult(
                            AtuWeights(motif_weight, propp_weight, keyword_weight),
                            threshold,
                            _metrics_for_grid(precomputed, keyword_weight, threshold),
                        )
                    )

    def selection_key(result: GridResult) -> tuple[float, ...]:
        distance = (
            abs(result.weights.motif - _NOMINAL[0])
            + abs(result.weights.propp - _NOMINAL[1])
            + abs(result.weights.keyword - _NOMINAL[2])
            + abs(result.threshold - _NOMINAL[3])
        )
        metrics = result.metrics
        return (
            float(metrics.top3_correct),
            float(metrics.top1_correct),
            float(-metrics.unclassified),
            -distance,
            -result.threshold,
        )

    selected = max(results, key=selection_key)
    return selected, tuple(results)


def classifier_config_data(config: ClassifierConfig) -> dict[str, Any]:
    return {
        "version": config.version,
        "engine_version": config.engine_version,
        "weights": {
            "motif": config.weights.motif,
            "propp": config.weights.propp,
            "keyword": config.weights.keyword,
        },
        "threshold": config.threshold,
        "normalization": config.normalization,
        "max_candidates": config.max_candidates,
        "rules": [
            {
                "type": rule.atu_type,
                "motifs": list(rule.motifs),
                "propp_fragments": [list(fragment) for fragment in rule.propp_fragments],
                "keywords": list(rule.keywords),
            }
            for rule in config.rules
        ],
    }


def render_classifier_config(config: ClassifierConfig) -> str:
    return cast(
        str,
        yaml.safe_dump(
            classifier_config_data(config),
            allow_unicode=True,
            sort_keys=False,
            width=1000,
        ),
    )


def evaluate_golden(
    fixtures: Sequence[Mapping[str, Any]], config: ClassifierConfig
) -> BaselineMetrics:
    classifier = RuleBasedAtuClassifier(config)
    top1 = 0
    top3 = 0
    unclassified = 0
    for fixture in fixtures:
        expected = f"ATU {fixture['atu_id']}"
        result = classifier.classify_text(
            motifs=(), propp_sequence=(), text=str(fixture["text"])
        )
        if result["status"] == "unclassified":
            unclassified += 1
            continue
        predicted = [str(candidate["type"]) for candidate in result["candidates"]]
        top1 += int(predicted[0] == expected)
        top3 += int(expected in predicted[:3])
    return BaselineMetrics(len(fixtures), top1, top3, unclassified)


def _percent(value: float) -> str:
    return f"{value * 100:.4f}%"


def _render_report(
    *,
    metrics: BaselineMetrics,
    selected: GridResult,
    grid_results: Sequence[GridResult],
    config_sha256: str,
    fixture_sha256: str,
) -> str:
    grid_text = "".join(f"{canonical_json(result.as_dict())}\n" for result in grid_results)
    grid_sha256 = hashlib.sha256(grid_text.encode("utf-8")).hexdigest()
    return f"""# ATU rule-based baseline: golden v1 and v2

規格：`mythos-compiler-spec-v1.4.md` §7.3–§7.4。v2 評估集合為 checksum 閘門、raw-text eligibility 與指定句級清洗後的完整 AFT golden corpus，沒有抽樣或人工改標。

## 資料與可重現性

- AFT source SHA256：`{REGISTERED_AFT_SHA256}`
- golden v2 fixture SHA256：`{fixture_sha256}`
- v2 config SHA256：`{config_sha256}`
- v2 grid result SHA256：`{grid_sha256}`
- 樣本：{metrics.examples:,}；ATU 型別：182；排除：26（全為 trimmed text < 300）
- 重現：`python scripts/build_golden.py --check`，再執行 `python scripts/build_atu_baseline.py --check`

## 方法與限制

eligibility 一律先用 raw text 判定；固定 1,492 筆後，再以 `(?<=[.!?])\\s+` 切句，移除命中規格 §7.4 contamination pattern 的完整句子。每個 ATU 型別由清洗後全文，以固定 tokenizer、stopword 表、document-frequency 與 specificity 排序導出最多 {KEYWORDS_PER_TYPE} 個關鍵詞；不複製故事摘要。規格指定用同一 golden set 搜尋預設權重，因此以下是 **in-sample / resubstitution baseline**，不是未見資料上的泛化估計。

AFT 沒有 motif 或 Propp 標註，所以 w1、w2 在這份資料上不可辨識；網格仍完整枚舉兩者，並在指標同分時以距離名義中心 `(2.0, 1.0, 0.5, 0.05)` 最小者決勝。產品 scorer 已實作三個 evidence channel，ATU 425C 的 motif／Propp 規則採用規格 §7.3 的明文示例。

## v1 (uncleaned) 基準（R2 已驗收）

- fixture SHA256：`{_V1_FIXTURE_SHA256}`
- config SHA256：`{_V1_CONFIG_SHA256}`
- grid result SHA256：`{_V1_GRID_SHA256}`
- 選定：w1=2.0、w2=1.0、w3=0.5、threshold=0.02

| 指標 | 正確／筆數 | 比率 |
| --- | ---: | ---: |
| top-1 accuracy | {_V1_METRICS.top1_correct:,} / {_V1_METRICS.examples:,} | {_percent(_V1_METRICS.top1_accuracy)} |
| top-3 accuracy | {_V1_METRICS.top3_correct:,} / {_V1_METRICS.examples:,} | {_percent(_V1_METRICS.top3_accuracy)} |
| unclassified rate | {_V1_METRICS.unclassified:,} / {_V1_METRICS.examples:,} | {_percent(_V1_METRICS.unclassified_rate)} |

## v2 grid search（清洗後，R4 新基準）

- w1 motif：{list(MOTIF_GRID)}
- w2 Propp：{list(PROPP_GRID)}
- w3 keyword：{list(KEYWORD_GRID)}
- threshold：{list(THRESHOLD_GRID)}
- normalization：{NORMALIZATION}
- 組合數：{len(grid_results)}
- 目標排序：top-3 correct → top-1 correct → 較少 unclassified → 名義中心距離 → 較低門檻
- 選定：w1={selected.weights.motif}、w2={selected.weights.propp}、w3={selected.weights.keyword}、threshold={selected.threshold}

## v2 baseline 結果（R4 後續基準）

| 指標 | 正確／筆數 | 比率 |
| --- | ---: | ---: |
| top-1 accuracy | {metrics.top1_correct:,} / {metrics.examples:,} | {_percent(metrics.top1_accuracy)} |
| top-3 accuracy | {metrics.top3_correct:,} / {metrics.examples:,} | {_percent(metrics.top3_accuracy)} |
| unclassified rate | {metrics.unclassified:,} / {metrics.examples:,} | {_percent(metrics.unclassified_rate)} |

每一個非 `unclassified` 候選均由產品 scorer 產生非空 `basis`；低於門檻時不硬給 ATU 型別。

清洗共改變 93 則 fixture、移除 7,627 個字元。重導全域關鍵詞後，有三則原本未進 top-3 的正解進入 top-3，另有一則移出，因此 v2 top-3 淨增 2（1,358 → 1,360）；這是清洗後重新導規則造成的決定性實測結果，未以「指標必須下降」反向調參。
"""


def build_atu_baseline(*, check: bool = False) -> dict[str, Any]:
    root = project_root()
    fixture_path = root / "tests" / "golden" / FIXTURE_NAME
    fixtures = load_golden_fixtures(fixture_path)
    manifest_value = json.loads(
        (root / "tests" / "golden" / MANIFEST_NAME).read_text(encoding="utf-8")
    )
    if not isinstance(manifest_value, dict) or not isinstance(
        manifest_value.get("fixture_sha256"), str
    ):
        raise MorphologyError("golden manifest has no fixture_sha256")
    fixture_sha256 = cast(str, manifest_value["fixture_sha256"])
    if manifest_value.get("source_sha256") != REGISTERED_AFT_SHA256:
        raise MorphologyError("golden manifest source checksum is not registered")
    actual_fixture_sha256 = sha256_file(fixture_path)
    if actual_fixture_sha256 != fixture_sha256:
        raise MorphologyError(
            f"golden fixture checksum {actual_fixture_sha256} != manifest {fixture_sha256}"
        )
    rules = derive_keyword_rules(fixtures)
    selected, grid_results = run_grid_search(fixtures, rules)
    config = ClassifierConfig(
        version="2.0",
        engine_version=ENGINE_VERSION,
        weights=selected.weights,
        threshold=selected.threshold,
        normalization=NORMALIZATION,
        max_candidates=5,
        rules=rules,
    )
    config_text = render_classifier_config(config)
    config_sha256 = hashlib.sha256(config_text.encode("utf-8")).hexdigest()
    metrics = evaluate_golden(fixtures, config)
    if metrics != selected.metrics:
        raise MorphologyError(
            f"grid/product scorer mismatch: {selected.metrics.as_dict()} != {metrics.as_dict()}"
        )
    report_text = _render_report(
        metrics=metrics,
        selected=selected,
        grid_results=grid_results,
        config_sha256=config_sha256,
        fixture_sha256=fixture_sha256,
    )
    targets = {
        root / "config" / "atu_rules.yaml": config_text,
        root / "reports" / "atu_baseline.md": report_text,
    }
    if check:
        for path, expected in targets.items():
            if not path.is_file() or path.read_text(encoding="utf-8") != expected:
                raise MorphologyError(f"generated ATU baseline artifact is stale: {path}")
        status = "verified"
    else:
        for path, text in targets.items():
            atomic_write_text(path, text)
        status = "built"
    return {
        "status": status,
        "config_sha256": config_sha256,
        "grid_combinations": len(grid_results),
        "weights": classifier_config_data(config)["weights"],
        "threshold": config.threshold,
        **metrics.as_dict(),
    }
