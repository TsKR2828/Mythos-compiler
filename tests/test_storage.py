from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from mythos.audit import validate_all
from mythos.corpus.ingest import IngestService
from mythos.errors import DatabaseVersionError
from mythos.storage import Database, SchemaRegistry


def test_fts5_tracks_inserted_text_units(database: Database, tmp_path: Path) -> None:
    source = tmp_path / "book.txt"
    source.write_text("A dragon sleeps.\n\nA hero arrives.", encoding="utf-8")
    IngestService(database, root=tmp_path).ingest_file(source, "gutenberg")
    with database.connection() as connection:
        matches = connection.execute(
            "SELECT unit_id FROM text_units_fts WHERE text_units_fts MATCH 'dragon'"
        ).fetchall()
    assert len(matches) == 1
    assert validate_all(database)["status"] == "PASS"


def test_incompatible_database_aborts_without_migration(tmp_path: Path) -> None:
    database = Database(tmp_path / "version.db", SchemaRegistry())
    database.initialize()
    connection = sqlite3.connect(database.path)
    connection.execute("UPDATE schema_info SET version = 99")
    connection.commit()
    connection.close()
    with pytest.raises(DatabaseVersionError, match="automatic migration is forbidden"):
        database.require_compatible()
    connection = sqlite3.connect(database.path)
    assert connection.execute("SELECT version FROM schema_info").fetchone()[0] == 99
    connection.close()


def test_initialize_is_idempotent(database: Database) -> None:
    database.initialize()
    with database.connection() as connection:
        assert connection.execute("SELECT COUNT(*) FROM schema_info").fetchone()[0] == 1

