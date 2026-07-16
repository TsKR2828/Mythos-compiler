from __future__ import annotations

from pathlib import Path

from mythos.corpus.ingest import IngestService
from mythos.corpus.lint import lint_entry
from mythos.ids import stable_id
from mythos.storage import Database
from tests.helpers import valid_ritual


def _entry(database: Database, tmp_path: Path) -> dict[str, object]:
    source = tmp_path / "source.txt"
    source.write_text("Evidence text for linting.", encoding="utf-8")
    IngestService(database, root=tmp_path).ingest_file(source, "gutenberg")
    return valid_ritual(database.text_units()[0]["unit_id"])


def test_lint_reports_geo_relation_basis_and_reference_edges(
    database: Database, tmp_path: Path
) -> None:
    entry = _entry(database, tmp_path)
    unit_id = entry["evidence"][0]["unit_ref"]
    entry["evidence"] = [None]
    entry["geo"] = {
        "culture_area": "celtic",
        "secondary_areas": [],
        "region_note": "",
        "lat": 25.0,
        "lon": None,
    }
    entry["temporal"] = {
        "claims": [
            {
                "claim_kind": "composition",
                "interval": {"start": 1, "end": 2},
                "precision": "year",
                "evidence_grade": "A",
                "basis": stable_id("unit", "missing basis"),
                "note": "",
            },
            "not-a-claim",
        ]
    }
    entry["relations"] = [
        {
            "rel_type": "variant_of",
            "target": stable_id("ent", "target"),
            "evidence": ["not-a-unit-ref"],
        },
        {
            "rel_type": "shares_motif_with",
            "target": stable_id("ent", "auto-target"),
            "auto": True,
            "generation_rule": "v1",
        },
        "not-a-relation",
    ]
    entry["procedure"] = [
        {"step": 1, "action": "Action", "evidence_ref": unit_id},
        "not-a-step",
    ]
    codes = {finding.code for finding in lint_entry(database, entry)}
    assert {
        "schema",
        "invalid_unit_ref",
        "geo_culture_mismatch",
        "partial_coordinates",
        "unknown_unit",
        "missing_char_range",
        "procedure_order",
    }.issubset(codes)


def test_lint_reports_missing_evidence_coordinates_and_procedure(
    database: Database, tmp_path: Path
) -> None:
    entry = _entry(database, tmp_path)
    entry["evidence"] = []
    entry["geo"]["lat"] = 1.0
    entry["geo"]["lon"] = 2.0
    entry["procedure"] = []
    codes = {finding.code for finding in lint_entry(database, entry)}
    assert {"missing_evidence", "coordinates_without_evidence", "missing_procedure"}.issubset(codes)


def test_lint_reports_unknown_and_malformed_unit_references(
    database: Database, tmp_path: Path
) -> None:
    entry = _entry(database, tmp_path)
    entry["evidence"] = [
        {"unit_ref": stable_id("unit", "absent"), "support_type": "direct"},
        {"unit_ref": "malformed", "support_type": "direct"},
    ]
    codes = {finding.code for finding in lint_entry(database, entry)}
    assert {"unknown_unit", "invalid_unit_ref"}.issubset(codes)

