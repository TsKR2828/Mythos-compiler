from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import pytest

from mythos.audit import validate_all
from mythos.errors import SeedBuildError
from mythos.spacetime.seed import build_seed
from mythos.spacetime.slice import build_slice_report
from mythos.storage import Database

_AGNIHOTRA = "ent_01SEED01000000000000000000"
_GILGAMESH = "ent_01SEED05000000000000000000"


def _matched_ids(report: dict[str, Any]) -> list[str]:
    return [
        entry["entry_id"]
        for culture in report["results"]
        for entries in culture["entries_by_type"].values()
        for entry in entries
    ]


def test_registered_seed_build_is_traceable_and_idempotent(
    database: Database, project_path: Path
) -> None:
    first = build_seed(database, project_path / "input")
    assert first["checksum_files"] == 11
    assert first["documents"]["imported"] == 10
    assert first["entries"] == {"total": 10, "added": 10, "skipped": 0}
    assert validate_all(database)["status"] == "PASS"

    for document in database.source_documents():
        assert document["doc_role"] == "study"
        assert document["provenance_platform"] == "manual"
        assert document["license"] == "permission_granted"
    for entry in database.entries():
        assert all(item["unit_ref"].startswith("unit_") for item in entry["evidence"])
        if entry["entry_type"] == "ritual":
            assert all("#c" in step["evidence_ref"] for step in entry["procedure"])

    second = build_seed(database, project_path / "input")
    assert second["status"] == "skipped"
    assert second["documents"]["skipped"] == 10
    assert second["entries"] == {"total": 10, "added": 0, "skipped": 10}
    assert database.stats()["entries"] == 10


def test_seed_slice_has_exact_p0_13_results(database: Database, project_path: Path) -> None:
    build_seed(database, project_path / "input")
    attested = build_slice_report(database, -299, "attested")
    extant = build_slice_report(database, -299, "extant")

    assert _matched_ids(attested) == [_GILGAMESH]
    assert _matched_ids(extant) == [_AGNIHOTRA]
    assert {item["entry_id"] for item in attested["coverage"]["excluded"]} == {
        entry["entry_id"] for entry in database.entries() if entry["entry_id"] != _GILGAMESH
    }
    assert {item["entry_id"] for item in extant["coverage"]["excluded"]} == {
        entry["entry_id"] for entry in database.entries() if entry["entry_id"] != _AGNIHOTRA
    }
    assert attested["coverage"]["excluded_entries"] == 9
    assert extant["coverage"]["excluded_entries"] == 9
    assert _GILGAMESH in attested["markdown"]
    assert _AGNIHOTRA in extant["markdown"]


def test_seed_checksum_failure_aborts_before_database_writes(
    database: Database, project_path: Path, tmp_path: Path
) -> None:
    package = tmp_path / "seed-input"
    package.mkdir()
    shutil.copy2(project_path / "input" / "SHA256SUMS.txt", package)
    shutil.copy2(project_path / "input" / "seed_entries.json", package)
    shutil.copytree(project_path / "input" / "seed_corpus", package / "seed_corpus")
    with (package / "seed_corpus" / "agnihotra.txt").open("a", encoding="utf-8") as stream:
        stream.write("corruption")

    with pytest.raises(SeedBuildError, match="checksum mismatch"):
        build_seed(database, package)
    assert database.stats()["source_documents"] == 0
    assert database.stats()["entries"] == 0
