"""Deterministic rule-based ATU candidate scorer (§7.3)."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, Iterable, Mapping, Sequence

import yaml  # type: ignore[import-untyped]

from mythos.errors import MorphologyError
from mythos.morphology.motif_store import AnnotationStore
from mythos.morphology.propp import normalize_propp_code, validate_propp_sequence
from mythos.paths import project_root
from mythos.storage.database import Database


_ATU = re.compile(r"^ATU ([0-9]+)([A-Z]?)(\*?)$")
_MOTIF = re.compile(r"^[A-Z][0-9]+(?:\.[0-9]+)*$")
_KEYWORD = re.compile(r"^[a-z][a-z0-9'-]*(?: [a-z][a-z0-9'-]*)*$")
_TOKEN = re.compile(r"[a-z][a-z']{2,}")
MAX_CANDIDATES: Final = 5


@dataclass(frozen=True)
class AtuWeights:
    motif: float
    propp: float
    keyword: float


@dataclass(frozen=True)
class AtuRule:
    atu_type: str
    motifs: tuple[str, ...]
    propp_fragments: tuple[tuple[str, ...], ...]
    keywords: tuple[str, ...]


@dataclass(frozen=True)
class ClassifierConfig:
    version: str
    engine_version: str
    weights: AtuWeights
    threshold: float
    normalization: float
    max_candidates: int
    rules: tuple[AtuRule, ...]


def _mapping(value: object, label: str) -> Mapping[str, object]:
    if not isinstance(value, dict):
        raise MorphologyError(f"{label} must be an object")
    return value


def _string_list(value: object, label: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise MorphologyError(f"{label} must be an array of strings")
    return tuple(value)


def _positive_float(value: object, label: str) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool) or float(value) <= 0:
        raise MorphologyError(f"{label} must be a positive number")
    return float(value)


def _parse_rule(value: object, index: int) -> AtuRule:
    record = _mapping(value, f"rules[{index}]")
    atu_type = record.get("type")
    if not isinstance(atu_type, str) or _ATU.fullmatch(atu_type) is None:
        raise MorphologyError(f"rules[{index}].type is not a normalized ATU type")
    motifs = _string_list(record.get("motifs", []), f"rules[{index}].motifs")
    invalid_motifs = [motif for motif in motifs if _MOTIF.fullmatch(motif) is None]
    if invalid_motifs:
        raise MorphologyError(f"rules[{index}] has invalid motifs: {invalid_motifs!r}")
    keywords = _string_list(record.get("keywords", []), f"rules[{index}].keywords")
    invalid_keywords = [keyword for keyword in keywords if _KEYWORD.fullmatch(keyword) is None]
    if invalid_keywords:
        raise MorphologyError(f"rules[{index}] has invalid keywords: {invalid_keywords!r}")
    raw_fragments = record.get("propp_fragments", [])
    if not isinstance(raw_fragments, list):
        raise MorphologyError(f"rules[{index}].propp_fragments must be an array")
    fragments: list[tuple[str, ...]] = []
    for fragment_index, raw_fragment in enumerate(raw_fragments):
        fragment = _string_list(
            raw_fragment, f"rules[{index}].propp_fragments[{fragment_index}]"
        )
        if not fragment:
            raise MorphologyError(f"rules[{index}] contains an empty Propp fragment")
        fragments.append(tuple(normalize_propp_code(code) for code in fragment))
    if len(set(motifs)) != len(motifs) or len(set(keywords)) != len(keywords):
        raise MorphologyError(f"rules[{index}] contains duplicate evidence terms")
    return AtuRule(
        atu_type=atu_type,
        motifs=motifs,
        propp_fragments=tuple(fragments),
        keywords=keywords,
    )


def classifier_config_from_data(value: object) -> ClassifierConfig:
    root = _mapping(value, "ATU rule config")
    version = root.get("version")
    engine_version = root.get("engine_version")
    if not isinstance(version, str) or not version:
        raise MorphologyError("ATU rule config version is required")
    if not isinstance(engine_version, str) or not engine_version:
        raise MorphologyError("ATU rule config engine_version is required")
    raw_weights = _mapping(root.get("weights"), "weights")
    weights = AtuWeights(
        motif=_positive_float(raw_weights.get("motif"), "weights.motif"),
        propp=_positive_float(raw_weights.get("propp"), "weights.propp"),
        keyword=_positive_float(raw_weights.get("keyword"), "weights.keyword"),
    )
    threshold_value = root.get("threshold")
    if (
        not isinstance(threshold_value, (int, float))
        or isinstance(threshold_value, bool)
        or not 0 <= float(threshold_value) <= 1
    ):
        raise MorphologyError("threshold must be between 0 and 1")
    normalization = _positive_float(root.get("normalization"), "normalization")
    max_candidates = root.get("max_candidates", MAX_CANDIDATES)
    if not isinstance(max_candidates, int) or isinstance(max_candidates, bool):
        raise MorphologyError("max_candidates must be an integer")
    if not 1 <= max_candidates <= MAX_CANDIDATES:
        raise MorphologyError(f"max_candidates must be between 1 and {MAX_CANDIDATES}")
    raw_rules = root.get("rules")
    if not isinstance(raw_rules, list) or not raw_rules:
        raise MorphologyError("ATU rule config requires a non-empty rules array")
    rules = tuple(_parse_rule(item, index) for index, item in enumerate(raw_rules))
    if len({rule.atu_type for rule in rules}) != len(rules):
        raise MorphologyError("ATU rule config contains duplicate types")
    return ClassifierConfig(
        version=version,
        engine_version=engine_version,
        weights=weights,
        threshold=float(threshold_value),
        normalization=normalization,
        max_candidates=max_candidates,
        rules=rules,
    )


def load_classifier_config(path: Path | None = None) -> ClassifierConfig:
    config_path = path or project_root() / "config" / "atu_rules.yaml"
    try:
        value = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise MorphologyError(f"invalid ATU rule YAML: {error}") from error
    return classifier_config_from_data(value)


def tokenize_text(text: str) -> frozenset[str]:
    """Tokenize English baseline text with stable Unicode-to-ASCII folding."""
    folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return frozenset(token.strip("'") for token in _TOKEN.findall(folded.lower()))


def _fragment_present(sequence: Sequence[str], fragment: Sequence[str]) -> bool:
    width = len(fragment)
    return any(tuple(sequence[index : index + width]) == tuple(fragment) for index in range(len(sequence) - width + 1))


def atu_sort_key(atu_type: str) -> tuple[int, str, str]:
    match = _ATU.fullmatch(atu_type)
    if match is None:
        return (2**31 - 1, atu_type, "")
    return (int(match.group(1)), match.group(2), match.group(3))


class RuleBasedAtuClassifier:
    def __init__(self, config: ClassifierConfig | None = None) -> None:
        self.config = config or load_classifier_config()

    def classify_text(
        self,
        *,
        motifs: Sequence[str],
        propp_sequence: Sequence[str],
        text: str,
    ) -> dict[str, Any]:
        return self.classify_hits(
            motifs=motifs,
            propp_sequence=propp_sequence,
            keyword_hits=tokenize_text(text),
        )

    def classify_hits(
        self,
        *,
        motifs: Sequence[str],
        propp_sequence: Sequence[str],
        keyword_hits: Iterable[str],
    ) -> dict[str, Any]:
        motif_set = set(motifs)
        propp = validate_propp_sequence(propp_sequence).sequence
        keyword_set = set(keyword_hits)
        candidates: list[dict[str, Any]] = []
        for rule in self.config.rules:
            motif_hits = sorted(motif_set.intersection(rule.motifs))
            fragment_hits = [
                fragment
                for fragment in rule.propp_fragments
                if _fragment_present(propp, fragment)
            ]
            matched_keywords = [
                keyword for keyword in rule.keywords if keyword in keyword_set
            ]
            raw_score = (
                len(motif_hits) * self.config.weights.motif
                + len(fragment_hits) * self.config.weights.propp
                + len(matched_keywords) * self.config.weights.keyword
            )
            if raw_score <= 0:
                continue
            basis = [*(f"motif:{motif}" for motif in motif_hits)]
            basis.extend(f"propp:{','.join(fragment)}" for fragment in fragment_hits)
            basis.extend(f"keyword:{keyword}" for keyword in matched_keywords)
            candidates.append(
                {
                    "type": rule.atu_type,
                    "score": round(min(1.0, raw_score / self.config.normalization), 6),
                    "basis": basis,
                    "engine_version": self.config.engine_version,
                }
            )
        candidates.sort(key=lambda item: (-float(item["score"]), atu_sort_key(str(item["type"]))))
        candidates = candidates[: self.config.max_candidates]
        if not candidates or float(candidates[0]["score"]) < self.config.threshold:
            return {
                "status": "unclassified",
                "type": "unclassified",
                "candidates": [],
                "engine_version": self.config.engine_version,
                "threshold": self.config.threshold,
            }
        return {
            "status": "classified",
            "type": candidates[0]["type"],
            "candidates": candidates,
            "engine_version": self.config.engine_version,
            "threshold": self.config.threshold,
        }

    def classify_entry(
        self,
        database: Database,
        entry_id: str,
        *,
        include_machine: bool = False,
    ) -> dict[str, Any]:
        entry = database.get_entry(entry_id)
        if entry is None:
            raise MorphologyError(f"entry not found: {entry_id}")
        if entry.get("entry_type") != "narrative":
            raise MorphologyError("ATU classification requires a narrative entry")
        store = AnnotationStore(database)
        motifs, propp = store.classifier_features(entry_id, include_machine=include_machine)
        unit_ids = _evidence_unit_ids(entry)
        keywords = {keyword for rule in self.config.rules for keyword in rule.keywords}
        keyword_hits = _fts_keyword_hits(database, unit_ids, keywords)
        result = self.classify_hits(
            motifs=motifs,
            propp_sequence=propp,
            keyword_hits=keyword_hits,
        )
        result["entry_id"] = entry_id
        result["include_machine"] = include_machine
        store.set_machine_atu_result(entry_id, result)
        return result


def _evidence_unit_ids(entry: Mapping[str, Any]) -> tuple[str, ...]:
    evidence = entry.get("evidence", [])
    if not isinstance(evidence, list):
        return ()
    values: list[str] = []
    for item in evidence:
        if not isinstance(item, dict):
            continue
        unit_ref = item.get("unit_ref")
        if isinstance(unit_ref, str):
            values.append(unit_ref.split("#", 1)[0])
    return tuple(dict.fromkeys(values))


def _fts_keyword_hits(
    database: Database, unit_ids: Sequence[str], keywords: Iterable[str]
) -> frozenset[str]:
    if not unit_ids:
        return frozenset()
    placeholders = ",".join("?" for _ in unit_ids)
    hits: set[str] = set()
    with database.connection() as connection:
        for keyword in sorted(set(keywords)):
            expression = '"' + keyword.replace('"', '""') + '"'
            row = connection.execute(
                f"SELECT 1 FROM text_units_fts WHERE text_units_fts MATCH ? AND unit_id IN ({placeholders}) LIMIT 1",
                (expression, *unit_ids),
            ).fetchone()
            if row is not None:
                hits.add(keyword)
    return frozenset(hits)
