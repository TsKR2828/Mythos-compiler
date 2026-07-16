from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from mythos.audit import validate_all
from mythos.corpus.ingest import IngestService
from mythos.corpus.lint import lint_entry
from mythos.storage import Database
from tests.helpers import valid_ritual


def _unit(database: Database, tmp_path: Path) -> str:
    source = tmp_path / "ritual.txt"
    source.write_text("Offer incense now.\n\nClose the rite.", encoding="utf-8")
    outcome = IngestService(database, root=tmp_path).ingest_file(source, "gutenberg")
    assert outcome.doc_id is not None
    return database.text_units()[0]["unit_id"]


def test_valid_ritual_procedure_resolves_every_evidence_ref(
    database: Database, tmp_path: Path
) -> None:
    entry = valid_ritual(_unit(database, tmp_path))
    assert lint_entry(database, entry) == []
    database.add_entry(entry)
    assert database.get_entry(entry["entry_id"]) == entry
    assert validate_all(database)["status"] == "PASS"


def test_missing_step_evidence_is_rejected(database: Database, tmp_path: Path) -> None:
    entry = valid_ritual(_unit(database, tmp_path))
    del entry["procedure"][0]["evidence_ref"]
    findings = lint_entry(database, entry)
    codes = {finding.code for finding in findings}
    assert "schema" in codes
    assert "invalid_unit_ref" in codes


def test_out_of_range_step_evidence_is_rejected(database: Database, tmp_path: Path) -> None:
    entry = valid_ritual(_unit(database, tmp_path))
    entry["procedure"][0]["evidence_ref"] = f"{entry['evidence'][0]['unit_ref']}#c0-9999"
    assert "invalid_char_range" in {finding.code for finding in lint_entry(database, entry)}


def test_false_precision_and_reversed_interval_are_rejected(
    database: Database, tmp_path: Path
) -> None:
    entry = valid_ritual(_unit(database, tmp_path))
    entry["temporal"]["claims"] = [
        {
            "claim_kind": "composition",
            "interval": {"start": 100, "end": 100},
            "precision": "year",
            "evidence_grade": "B",
            "basis": "published source",
            "note": "",
        },
        {
            "claim_kind": "tradition_active",
            "interval": {"start": 200, "end": 100},
            "precision": "century",
            "evidence_grade": "C",
            "basis": "published source",
            "note": "",
        },
    ]
    codes = {finding.code for finding in lint_entry(database, entry)}
    assert {"false_precision", "reversed_interval"}.issubset(codes)


def test_procedure_steps_are_exactly_ordered(database: Database, tmp_path: Path) -> None:
    entry = valid_ritual(_unit(database, tmp_path))
    second = deepcopy(entry["procedure"][0])
    second["step"] = 3
    entry["procedure"].append(second)
    assert "procedure_order" in {finding.code for finding in lint_entry(database, entry)}
