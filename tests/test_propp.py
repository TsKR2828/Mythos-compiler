from __future__ import annotations

from pathlib import Path

import pytest

from mythos.audit import validate_all
from mythos.corpus.ingest import IngestService
from mythos.errors import MorphologyError
from mythos.morphology import (
    PROPP_CODES,
    PROPP_FUNCTION_COUNT,
    AnnotationStore,
    validate_propp_sequence,
)
from mythos.storage import Database
from tests.helpers import valid_narrative


def _stored_narrative(database: Database, tmp_path: Path) -> dict[str, object]:
    source = tmp_path / "propp.txt"
    source.write_text("A hero departs and returns.", encoding="utf-8")
    IngestService(database, root=tmp_path).ingest_file(source, "gutenberg")
    entry = valid_narrative(database.text_units()[0]["unit_id"])
    database.add_entry(entry)
    return entry


def test_propp_controlled_vocabulary_normalizes_arrows_and_has_31_slots() -> None:
    assert PROPP_FUNCTION_COUNT == 31
    assert len(PROPP_CODES) == 32  # A/a share one function slot.
    validation = validate_propp_sequence(
        ["a", "B", "C", "↑", "D", "E", "F", "G", "H", "I", "K", "↓", "W"]
    )
    assert validation.sequence[3] == "UP"
    assert validation.sequence[-2] == "DOWN"
    assert validation.display_sequence[3] == "↑"
    assert validation.display_sequence[-2] == "↓"
    assert validation.order_violations == ()


def test_illegal_propp_code_is_rejected() -> None:
    with pytest.raises(MorphologyError, match="illegal Propp code"):
        validate_propp_sequence(["B", "NOT_A_FUNCTION"])


def test_order_violation_is_a_non_blocking_warning() -> None:
    validation = validate_propp_sequence(["B", "A", "C"])
    assert validation.sequence == ("B", "A", "C")
    assert [item.as_dict() for item in validation.order_violations] == [
        {
            "previous_index": 0,
            "previous_code": "B",
            "current_index": 1,
            "current_code": "A",
        }
    ]
    assert validation.as_dict(display=True)["valid"] is True


def test_propp_annotation_persists_human_layer_without_overwriting_machine(
    database: Database, tmp_path: Path
) -> None:
    entry = _stored_narrative(database, tmp_path)
    stored = database.get_entry(str(entry["entry_id"]))
    assert stored is not None
    stored["annotation_layers"]["machine"]["propp_sequence"] = ["W"]
    database.update_entry(stored)

    store = AnnotationStore(database)
    validation = store.annotate_propp(str(entry["entry_id"]), ["B", "A", "↑"])
    assert len(validation.order_violations) == 1
    default_view = store.annotations(str(entry["entry_id"]))
    assert "machine" not in default_view
    assert default_view["human"]["propp_sequence"] == ["B", "A", "UP"]
    full_view = store.annotations(str(entry["entry_id"]), include_machine=True)
    assert full_view["machine"]["propp_sequence"] == ["W"]
    persisted = database.get_entry(str(entry["entry_id"]))
    assert persisted is not None
    assert persisted["propp_sequence"] == ["B", "A", "UP"]


def test_motif_and_atu_human_annotations_are_validated_and_retrievable(
    database: Database, tmp_path: Path
) -> None:
    entry = _stored_narrative(database, tmp_path)
    store = AnnotationStore(database)
    assert store.annotate_motifs(str(entry["entry_id"]), ["A1010", "B640.1"]) == [
        "A1010",
        "B640.1",
    ]
    assert store.annotate_atu_types(str(entry["entry_id"]), ["425C", "ATU 300"]) == [
        "ATU 425C",
        "ATU 300",
    ]
    view = store.annotations(str(entry["entry_id"]))
    assert view["human"]["motifs"] == ["A1010", "B640.1"]
    assert view["human"]["atu_types"] == ["ATU 425C", "ATU 300"]
    with pytest.raises(MorphologyError, match="duplicate motif"):
        store.annotate_motifs(str(entry["entry_id"]), ["A1010", "A1010"])
    with pytest.raises(MorphologyError, match="invalid motif"):
        store.annotate_motifs(str(entry["entry_id"]), ["bad"])
    with pytest.raises(MorphologyError, match="invalid human ATU"):
        store.annotate_atu_types(str(entry["entry_id"]), ["958E*"])


def test_annotation_store_rejects_missing_and_wrong_entry_types(
    database: Database, tmp_path: Path
) -> None:
    store = AnnotationStore(database)
    with pytest.raises(MorphologyError, match="entry not found"):
        store.annotate_propp("ent_00000000000000000000000000", ["B"])

    source = tmp_path / "ritual.txt"
    source.write_text("Offer incense.", encoding="utf-8")
    IngestService(database, root=tmp_path).ingest_file(source, "gutenberg")
    from tests.helpers import valid_ritual

    ritual = valid_ritual(database.text_units()[0]["unit_id"])
    database.add_entry(ritual)
    assert store.annotate_motifs(str(ritual["entry_id"]), ["A1010"]) == ["A1010"]
    with pytest.raises(MorphologyError, match="requires a narrative"):
        store.annotate_propp(str(ritual["entry_id"]), ["B"])


def test_whole_database_audit_rejects_illegal_codes_and_warns_on_order(
    database: Database, tmp_path: Path
) -> None:
    entry = _stored_narrative(database, tmp_path)
    stored = database.get_entry(str(entry["entry_id"]))
    assert stored is not None
    stored["propp_sequence"] = ["B", "A"]
    database.update_entry(stored)
    report = validate_all(database)
    assert report["status"] == "PASS"
    assert any(item["area"] == "propp_order" for item in report["warnings"])

    stored["propp_sequence"] = ["ILLEGAL"]
    database.update_entry(stored)
    failed = validate_all(database)
    assert failed["status"] == "FAIL"
    assert any(item["area"] == "propp" for item in failed["errors"])
