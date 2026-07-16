from __future__ import annotations

import json
from pathlib import Path

import pytest

from mythos.audit import validate_all
from mythos.corpus.importers.motif_index import ALLOWED_CHAPTERS, import_motifs
from mythos.errors import MotifChecksumError
from mythos.storage import Database, SchemaRegistry


@pytest.fixture(scope="module")
def imported(tmp_path_factory: pytest.TempPathFactory) -> tuple[Database, object, Path]:
    root = tmp_path_factory.mktemp("motif")
    database = Database(root / "mythos.db", SchemaRegistry())
    database.initialize()
    source = Path(__file__).resolve().parents[1] / "input" / "motif_index" / "tmi.csv"
    summary = import_motifs(database, source, root=root)
    return database, summary, root


def test_registered_motif_file_conserves_every_source_row(imported: tuple[Database, object, Path]) -> None:
    _, summary, _ = imported
    assert summary.source_rows == 46_302
    assert summary.accepted_source_rows == 46_234
    assert summary.quarantine_rows == 68
    assert summary.accepted_source_rows + summary.quarantine_rows == summary.source_rows
    assert summary.malformed_rows == 62
    assert summary.duplicate_rows == 6
    assert summary.duplicate_groups_including_empty == 7


def test_all_chapters_and_parent_chains_are_complete(imported: tuple[Database, object, Path]) -> None:
    database, summary, _ = imported
    assert set(summary.chapter_counts) == set(ALLOWED_CHAPTERS)
    assert all(count > 0 for count in summary.chapter_counts.values())
    assert summary.implied_nodes == 715
    with database.connection() as connection:
        orphan_count = connection.execute(
            """SELECT COUNT(*) FROM motifs child
               WHERE length(child.parent) > 1
                 AND NOT EXISTS (SELECT 1 FROM motifs parent WHERE parent.motif_code = child.parent)"""
        ).fetchone()[0]
    assert orphan_count == 0


def test_quarantine_is_row_level_and_retryable(imported: tuple[Database, object, Path]) -> None:
    database, summary, _ = imported
    path = Path(summary.quarantine_file)
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert len(records) == 68
    assert {record["reason"] for record in records} == {"malformed_code", "duplicate_code"}
    assert all(record["source_row"] >= 2 and isinstance(record["raw"], dict) for record in records)
    assert database.stats()["quarantine_by_reason"] == {
        "duplicate_code": 6,
        "malformed_code": 62,
    }


def test_same_checksum_is_idempotent(imported: tuple[Database, object, Path]) -> None:
    database, _, root = imported
    source = Path(__file__).resolve().parents[1] / "input" / "motif_index" / "tmi.csv"
    before = database.stats()
    second = import_motifs(database, source, root=root)
    after = database.stats()
    assert second.status == "skipped"
    assert before == after


def test_checksum_gate_rejects_any_other_file(database: Database, tmp_path: Path) -> None:
    bad = tmp_path / "tmi.csv"
    bad.write_text('"code","MOTIF"\n"A0","A0. Creator."\n', encoding="utf-8")
    with pytest.raises(MotifChecksumError):
        import_motifs(database, bad, root=tmp_path)
    assert database.stats()["motif_nodes"] == 0


def test_database_validation_names_the_spec_input_blocker(imported: tuple[Database, object, Path]) -> None:
    database, _, _ = imported
    report = validate_all(database)
    assert report["status"] == "PASS"
    assert report["errors"] == []
    assert report["warnings"][0]["area"] == "BLOCKED-1"

