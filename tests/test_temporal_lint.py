from __future__ import annotations

from pathlib import Path

import pytest

from mythos.corpus.ingest import IngestService
from mythos.corpus.lint import lint_entry
from mythos.errors import MythosError
from mythos.storage import Database
from tests.helpers import valid_ritual


def _entry(database: Database, tmp_path: Path) -> dict[str, object]:
    source = tmp_path / "dated-source.txt"
    source.write_text("A dated ritual record.", encoding="utf-8")
    IngestService(database, root=tmp_path).ingest_file(source, "gutenberg")
    return valid_ritual(database.text_units()[0]["unit_id"])


def test_x06_false_precision_is_rejected_by_lint_and_direct_write(
    database: Database, tmp_path: Path
) -> None:
    entry = _entry(database, tmp_path)
    entry["temporal"] = {
        "claims": [
            {
                "claim_kind": "composition",
                "interval": {"start": 100, "end": 100},
                "precision": "year",
                "evidence_grade": "B",
                "basis": "undated secondary estimate",
                "note": "",
            }
        ]
    }
    assert "false_precision" in {finding.code for finding in lint_entry(database, entry)}
    with pytest.raises(MythosError, match="false_precision"):
        database.add_entry(entry)
    assert database.entries() == []


def test_grade_a_exact_year_passes_write_gate(database: Database, tmp_path: Path) -> None:
    entry = _entry(database, tmp_path)
    entry["temporal"] = {
        "claims": [
            {
                "claim_kind": "earliest_attestation",
                "interval": {"start": 100, "end": 100},
                "precision": "year",
                "evidence_grade": "A",
                "basis": "dated inscription",
                "note": "",
            }
        ]
    }
    database.add_entry(entry)
    assert database.get_entry(str(entry["entry_id"])) == entry


def test_x06_gate_also_applies_to_updates(database: Database, tmp_path: Path) -> None:
    entry = _entry(database, tmp_path)
    database.add_entry(entry)
    entry["temporal"] = {
        "claims": [
            {
                "claim_kind": "composition",
                "interval": {"start": -10, "end": -10},
                "precision": "day",
                "evidence_grade": "C",
                "basis": "estimate",
                "note": "",
            }
        ]
    }
    with pytest.raises(MythosError, match="false_precision"):
        database.update_entry(entry)
