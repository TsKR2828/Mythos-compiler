from __future__ import annotations

from pathlib import Path

import pytest

from mythos.corpus.ingest import IngestService
from mythos.errors import MorphologyError
from mythos.morphology import (
    AnnotationStore,
    RuleBasedAtuClassifier,
    classifier_config_from_data,
    load_classifier_config,
)
from mythos.storage import Database
from tests.helpers import valid_narrative, valid_ritual


def _config(*, threshold: float = 0.1, extra_rules: int = 0):
    rules = [
        {
            "type": "ATU 425C",
            "motifs": ["B640.1"],
            "propp_fragments": [["M", "N", "Q"]],
            "keywords": ["serpent"],
        }
    ]
    rules.extend(
        {
            "type": f"ATU {1000 + index}",
            "motifs": [],
            "propp_fragments": [],
            "keywords": ["serpent"],
        }
        for index in range(extra_rules)
    )
    return classifier_config_from_data(
        {
            "version": "test",
            "engine_version": "test-engine",
            "weights": {"motif": 2.0, "propp": 1.0, "keyword": 0.5},
            "threshold": threshold,
            "normalization": 4.0,
            "max_candidates": 5,
            "rules": rules,
        }
    )


def test_candidates_have_basis_scores_versions_and_are_capped_at_five() -> None:
    result = RuleBasedAtuClassifier(_config(extra_rules=7)).classify_text(
        motifs=["B640.1"],
        propp_sequence=["M", "N", "Q"],
        text="The serpent waits.",
    )
    assert result["status"] == "classified"
    assert result["type"] == "ATU 425C"
    assert len(result["candidates"]) == 5
    first = result["candidates"][0]
    assert first == {
        "type": "ATU 425C",
        "score": 0.875,
        "basis": ["motif:B640.1", "propp:M,N,Q", "keyword:serpent"],
        "engine_version": "test-engine",
    }
    assert all(candidate["basis"] for candidate in result["candidates"])


def test_low_confidence_and_no_evidence_are_unclassified() -> None:
    classifier = RuleBasedAtuClassifier(_config(threshold=0.5))
    low = classifier.classify_text(motifs=[], propp_sequence=[], text="serpent")
    assert low["status"] == "unclassified"
    assert low["type"] == "unclassified"
    assert low["candidates"] == []
    none = classifier.classify_text(motifs=[], propp_sequence=[], text="no matching token")
    assert none["status"] == "unclassified"


def test_database_classification_uses_fts_and_writes_only_machine_layer(
    database: Database, tmp_path: Path
) -> None:
    source = tmp_path / "tale.txt"
    source.write_text("A serpent waits beside the road.", encoding="utf-8")
    IngestService(database, root=tmp_path).ingest_file(source, "gutenberg")
    entry = valid_narrative(database.text_units()[0]["unit_id"])
    entry["atu_types"] = ["ATU 300"]
    entry["annotation_layers"]["human"]["atu_types"] = ["ATU 300"]
    database.add_entry(entry)

    result = RuleBasedAtuClassifier(_config()).classify_entry(
        database, entry["entry_id"]
    )
    assert result["type"] == "ATU 425C"
    shown = database.get_entry(entry["entry_id"])
    assert shown is not None
    assert shown["atu_types"] == ["ATU 300"]
    assert shown["annotation_layers"]["human"]["atu_types"] == ["ATU 300"]
    assert shown["annotation_layers"]["machine"]["atu_classifier"] == result
    assert "machine" not in AnnotationStore(database).annotations(entry["entry_id"])


def test_machine_features_are_opt_in(database: Database, tmp_path: Path) -> None:
    source = tmp_path / "quiet.txt"
    source.write_text("Nothing lexical matches this entry.", encoding="utf-8")
    IngestService(database, root=tmp_path).ingest_file(source, "gutenberg")
    entry = valid_narrative(database.text_units()[0]["unit_id"])
    entry["annotation_layers"]["machine"] = {
        "motifs": ["B640.1"],
        "propp_sequence": ["M", "N", "Q"],
    }
    database.add_entry(entry)
    classifier = RuleBasedAtuClassifier(_config())
    assert classifier.classify_entry(database, entry["entry_id"])["status"] == "unclassified"
    assert (
        classifier.classify_entry(database, entry["entry_id"], include_machine=True)["type"]
        == "ATU 425C"
    )


def test_classifier_rejects_missing_or_non_narrative_entries(
    database: Database, tmp_path: Path
) -> None:
    classifier = RuleBasedAtuClassifier(_config())
    with pytest.raises(MorphologyError, match="entry not found"):
        classifier.classify_entry(database, "ent_00000000000000000000000000")
    source = tmp_path / "ritual.txt"
    source.write_text("Offer incense.", encoding="utf-8")
    IngestService(database, root=tmp_path).ingest_file(source, "gutenberg")
    ritual = valid_ritual(database.text_units()[0]["unit_id"])
    database.add_entry(ritual)
    with pytest.raises(MorphologyError, match="requires a narrative"):
        classifier.classify_entry(database, ritual["entry_id"])


@pytest.mark.parametrize(
    "change, message",
    [
        ({"weights": None}, "weights must be an object"),
        ({"threshold": 2}, "threshold must be between"),
        ({"normalization": 0}, "normalization must be a positive"),
        ({"max_candidates": 6}, "max_candidates must be between"),
        ({"rules": []}, "non-empty rules"),
    ],
)
def test_invalid_classifier_config_is_rejected(change: dict[str, object], message: str) -> None:
    data: dict[str, object] = {
        "version": "test",
        "engine_version": "test",
        "weights": {"motif": 1, "propp": 1, "keyword": 1},
        "threshold": 0.1,
        "normalization": 1,
        "max_candidates": 5,
        "rules": [
            {"type": "ATU 1", "motifs": [], "propp_fragments": [], "keywords": ["word"]}
        ],
    }
    data.update(change)
    with pytest.raises(MorphologyError, match=message):
        classifier_config_from_data(data)


def test_repository_classifier_config_loads(project_path: Path) -> None:
    config = load_classifier_config(project_path / "config" / "atu_rules.yaml")
    assert config.engine_version == "r2-rule-baseline-aft-v1"
    assert len(config.rules) == 182
