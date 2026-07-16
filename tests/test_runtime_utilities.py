from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pytest

from mythos.errors import DatabaseVersionError, MythosError
from mythos.ids import new_id, stable_id
from mythos.jsonutil import atomic_write_json, canonical_json, sha256_file
from mythos.paths import database_path, project_root
from mythos.storage import Database, SchemaRegistry


def test_id_and_json_helpers_are_deterministic(tmp_path: Path) -> None:
    assert stable_id("doc", "seed") == stable_id("doc", "seed")
    assert new_id("ent").startswith("ent_")
    assert len(new_id("unit").split("_", 1)[1]) == 26
    target = tmp_path / "nested" / "value.json"
    atomic_write_json(target, {"z": 1, "a": 2})
    assert canonical_json({"z": 1, "a": 2}) == '{"a":2,"z":1}'
    assert sha256_file(target) == sha256_file(target)


def test_configured_project_and_database_paths(
    monkeypatch: pytest.MonkeyPatch, project_path: Path, tmp_path: Path
) -> None:
    monkeypatch.setenv("MYTHOS_ROOT", str(project_path))
    assert project_root() == project_path
    configured_db = tmp_path / "configured.db"
    monkeypatch.setenv("MYTHOS_DB", str(configured_db))
    assert database_path() == configured_db.resolve()
    monkeypatch.delenv("MYTHOS_DB")
    assert database_path() == project_path / "data" / "mythos.db"


def test_invalid_configured_project_root(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("MYTHOS_ROOT", str(tmp_path))
    with pytest.raises(MythosError, match="not a Mythos project"):
        project_root()


def test_missing_and_non_mythos_databases_abort(tmp_path: Path) -> None:
    missing = Database(tmp_path / "missing.db", SchemaRegistry())
    with pytest.raises(DatabaseVersionError, match="does not exist"):
        missing.require_compatible()
    raw = tmp_path / "raw.db"
    connection = sqlite3.connect(raw)
    connection.execute("CREATE TABLE unrelated(value TEXT)")
    connection.close()
    with pytest.raises(DatabaseVersionError, match="no Mythos schema_info"):
        Database(raw, SchemaRegistry()).require_compatible()


def test_connection_rolls_back_on_exception(database: Database) -> None:
    with pytest.raises(RuntimeError):
        with database.connection() as connection:
            connection.execute(
                "INSERT INTO imports(import_kind, checksum_sha256, source_path, imported_at, summary_json) VALUES ('x', ?, 'x', 'x', '{}')",
                ("a" * 64,),
            )
            raise RuntimeError("force rollback")
    assert not database.import_exists("x", "a" * 64)


def test_database_read_helpers_cover_empty_and_filtered_results(
    database: Database, tmp_path: Path
) -> None:
    assert database.get_entry(stable_id("ent", "missing")) is None
    assert database.raw_document(stable_id("doc", "missing")) is None
    assert database.entries() == []
    assert database.motifs() == []
    source = tmp_path / "book.txt"
    source.write_text("Text.", encoding="utf-8")
    from mythos.corpus.ingest import IngestService

    outcome = IngestService(database, root=tmp_path).ingest_file(source, "gutenberg")
    assert outcome.checksum_sha256 is not None
    assert database.document_by_checksum(outcome.checksum_sha256) is not None
    assert len(database.source_documents()) == 1
    assert database.entries(stable_id("ent", "missing")) == []

