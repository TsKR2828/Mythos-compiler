from __future__ import annotations

from pathlib import Path
from typing import Any

from mythos.corpus.ingest import IngestService
from mythos.ids import stable_id
from mythos.spacetime.slice import build_slice_report, matches_as_of
from mythos.storage import Database
from tests.helpers import valid_narrative


def _claim(kind: str, start: int, end: int) -> dict[str, Any]:
    return {
        "claim_kind": kind,
        "interval": {"start": start, "end": end},
        "precision": "century",
        "evidence_grade": "B",
        "basis": "bounded scholarly range",
        "note": "",
    }


def _add_entries(database: Database, tmp_path: Path) -> list[dict[str, Any]]:
    source = tmp_path / "slice-source.txt"
    source.write_text("A traceable slice fixture.", encoding="utf-8")
    IngestService(database, root=tmp_path).ingest_file(source, "gutenberg")
    unit_id = database.text_units()[0]["unit_id"]
    entries: list[dict[str, Any]] = []
    for name, claims in (
        ("missing", []),
        ("too-late", [_claim("earliest_attestation", -200, -100)]),
        ("included", [_claim("earliest_attestation", -500, -400)]),
    ):
        entry = valid_narrative(unit_id)
        entry["entry_id"] = stable_id("ent", f"slice coverage {name}")
        entry["title"] = name
        entry["temporal"]["claims"] = claims
        database.add_entry(entry)
        entries.append(entry)
    return entries


def test_slice_names_every_exclusion_and_reason(database: Database, tmp_path: Path) -> None:
    entries = _add_entries(database, tmp_path)
    report = build_slice_report(database, -299, "attested")

    result_entries = report["results"][0]["entries_by_type"]["narrative"]
    assert [entry["entry_id"] for entry in result_entries] == [entries[2]["entry_id"]]
    exclusions = {item["entry_id"]: item["reason"] for item in report["coverage"]["excluded"]}
    assert exclusions == {
        entries[0]["entry_id"]: "missing_claim",
        entries[1]["entry_id"]: "interval_unsatisfied",
    }
    assert report["coverage"]["total_entries"] == 3
    assert report["coverage"]["included_entries"] == 1
    assert report["coverage"]["excluded_entries"] == 2
    assert entries[0]["entry_id"] in report["markdown"]
    assert "## Coverage" in report["markdown"]


def test_attested_and_extant_predicates_follow_section_8_2() -> None:
    entry = {"temporal": {"claims": [_claim("earliest_attestation", -668, -612)]}}
    assert matches_as_of(entry, -299, "attested")
    assert not matches_as_of(entry, -700, "attested")
    entry = {"temporal": {"claims": [_claim("tradition_active", -500, -100)]}}
    assert matches_as_of(entry, -500, "extant")
    assert matches_as_of(entry, -100, "extant")
    assert not matches_as_of(entry, -99, "extant")


def test_database_has_persisted_culture_area_index(database: Database) -> None:
    with database.connection() as connection:
        row = connection.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'index' AND name = ?",
            ("entries_culture_area_idx",),
        ).fetchone()
    assert row is not None
    assert "json_extract" in str(row["sql"])
