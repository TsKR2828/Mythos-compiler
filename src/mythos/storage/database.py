"""SQLite/FTS5 persistence for R1 corpus data."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any, cast

from mythos.errors import DatabaseVersionError, MythosError
from mythos.jsonutil import canonical_json, iso_now
from mythos.storage.validation import SchemaRegistry, temporal_entry_issues

DATABASE_SCHEMA_VERSION = 1

_DDL = """
CREATE TABLE IF NOT EXISTS schema_info (
    version INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS source_documents (
    doc_id TEXT PRIMARY KEY,
    checksum_sha256 TEXT NOT NULL UNIQUE,
    payload_json TEXT NOT NULL,
    raw_text TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS text_units (
    unit_id TEXT PRIMARY KEY,
    doc_id TEXT NOT NULL REFERENCES source_documents(doc_id) ON DELETE CASCADE,
    ordinal INTEGER NOT NULL,
    locator TEXT NOT NULL,
    char_start INTEGER NOT NULL,
    char_end INTEGER NOT NULL,
    text TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    UNIQUE(doc_id, ordinal),
    CHECK(char_start >= 0),
    CHECK(char_end > char_start)
);

CREATE VIRTUAL TABLE IF NOT EXISTS text_units_fts USING fts5(
    unit_id UNINDEXED,
    text,
    content='text_units',
    content_rowid='rowid'
);

CREATE TRIGGER IF NOT EXISTS text_units_ai AFTER INSERT ON text_units BEGIN
    INSERT INTO text_units_fts(rowid, unit_id, text) VALUES (new.rowid, new.unit_id, new.text);
END;
CREATE TRIGGER IF NOT EXISTS text_units_ad AFTER DELETE ON text_units BEGIN
    INSERT INTO text_units_fts(text_units_fts, rowid, unit_id, text) VALUES ('delete', old.rowid, old.unit_id, old.text);
END;
CREATE TRIGGER IF NOT EXISTS text_units_au AFTER UPDATE ON text_units BEGIN
    INSERT INTO text_units_fts(text_units_fts, rowid, unit_id, text) VALUES ('delete', old.rowid, old.unit_id, old.text);
    INSERT INTO text_units_fts(rowid, unit_id, text) VALUES (new.rowid, new.unit_id, new.text);
END;

CREATE TABLE IF NOT EXISTS entries (
    entry_id TEXT PRIMARY KEY,
    entry_type TEXT NOT NULL CHECK(entry_type IN ('narrative', 'ritual', 'calendar_custom')),
    payload_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS entries_culture_area_idx
ON entries(json_extract(payload_json, '$.culture_area'));

CREATE TABLE IF NOT EXISTS motif_chapters (
    chapter TEXT PRIMARY KEY CHECK(chapter IN ('A','B','C','D','E','F','G','H','J','K','L','M','N','P','Q','R','S','T','U','V','W','X','Z'))
);

CREATE TABLE IF NOT EXISTS motifs (
    motif_code TEXT PRIMARY KEY,
    chapter TEXT NOT NULL REFERENCES motif_chapters(chapter),
    parent TEXT NOT NULL,
    implied INTEGER NOT NULL CHECK(implied IN (0, 1)),
    source_row INTEGER,
    payload_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS motifs_parent_idx ON motifs(parent);
CREATE INDEX IF NOT EXISTS motifs_chapter_idx ON motifs(chapter);

CREATE TABLE IF NOT EXISTS atu_types (
    atu_type TEXT PRIMARY KEY,
    category TEXT NOT NULL,
    summary TEXT NOT NULL CHECK(summary = ''),
    motifs_json TEXT NOT NULL,
    source_checksum TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS imports (
    import_kind TEXT NOT NULL,
    checksum_sha256 TEXT NOT NULL,
    source_path TEXT NOT NULL,
    imported_at TEXT NOT NULL,
    summary_json TEXT NOT NULL,
    PRIMARY KEY(import_kind, checksum_sha256)
);

CREATE TABLE IF NOT EXISTS quarantine (
    quarantine_id INTEGER PRIMARY KEY AUTOINCREMENT,
    import_kind TEXT NOT NULL,
    source_checksum TEXT NOT NULL,
    source_row INTEGER NOT NULL,
    reason TEXT NOT NULL,
    raw_json TEXT NOT NULL,
    UNIQUE(import_kind, source_checksum, source_row, reason)
);
"""

_CHAPTERS = tuple("ABCDEFGHJKLMNPQRSTUVWXZ")


class Database:
    def __init__(self, path: Path, schemas: SchemaRegistry | None = None) -> None:
        self.path = path
        self.schemas = schemas or SchemaRegistry()

    def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = self._connect_raw()
        try:
            connection.executescript(_DDL)
            row = connection.execute("SELECT version FROM schema_info").fetchone()
            if row is None:
                connection.execute(
                    "INSERT INTO schema_info(version, created_at) VALUES (?, ?)",
                    (DATABASE_SCHEMA_VERSION, iso_now()),
                )
            elif int(row[0]) != DATABASE_SCHEMA_VERSION:
                raise DatabaseVersionError(
                    f"database schema version {row[0]} != required {DATABASE_SCHEMA_VERSION}"
                )
            connection.executemany(
                "INSERT OR IGNORE INTO motif_chapters(chapter) VALUES (?)",
                ((chapter,) for chapter in _CHAPTERS),
            )
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def exists(self) -> bool:
        return self.path.is_file()

    def require_compatible(self) -> None:
        if not self.exists():
            raise DatabaseVersionError(f"database does not exist: {self.path}; run mythos init")
        connection = self._connect_raw()
        try:
            try:
                rows = connection.execute("SELECT version FROM schema_info").fetchall()
            except sqlite3.Error as error:
                raise DatabaseVersionError("database has no Mythos schema_info table") from error
            if len(rows) != 1 or int(rows[0][0]) != DATABASE_SCHEMA_VERSION:
                actual = [row[0] for row in rows]
                raise DatabaseVersionError(
                    f"database schema version {actual!r} != required {DATABASE_SCHEMA_VERSION}; automatic migration is forbidden"
                )
        finally:
            connection.close()

    def _connect_raw(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        return connection

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        self.require_compatible()
        connection = self._connect_raw()
        try:
            yield connection
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def document_by_checksum(self, checksum: str) -> dict[str, Any] | None:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT payload_json FROM source_documents WHERE checksum_sha256 = ?", (checksum,)
            ).fetchone()
        return None if row is None else json.loads(str(row[0]))

    def add_document(
        self,
        document: dict[str, Any],
        raw_text: str,
        units: Sequence[dict[str, Any]],
    ) -> None:
        self.schemas.validate(document, "source_document.schema.json")
        for unit in units:
            self.schemas.validate(unit, "text_unit.schema.json")
            start = int(unit["char_start"])
            end = int(unit["char_end"])
            if start >= end or raw_text[start:end] != unit["text"]:
                raise MythosError(f"text unit is not reversible: {unit['unit_id']}")
        with self.connection() as connection:
            connection.execute(
                "INSERT INTO source_documents(doc_id, checksum_sha256, payload_json, raw_text) VALUES (?, ?, ?, ?)",
                (
                    document["doc_id"],
                    document["checksum_sha256"],
                    canonical_json(document),
                    raw_text,
                ),
            )
            connection.executemany(
                """INSERT INTO text_units(
                       unit_id, doc_id, ordinal, locator, char_start, char_end, text, payload_json
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    (
                        unit["unit_id"], unit["doc_id"], unit["ordinal"], unit["locator"],
                        unit["char_start"], unit["char_end"], unit["text"], canonical_json(unit),
                    )
                    for unit in units
                ),
            )

    def add_entry(self, entry: dict[str, Any]) -> None:
        self._validate_entry_for_write(entry)
        with self.connection() as connection:
            connection.execute(
                "INSERT INTO entries(entry_id, entry_type, payload_json) VALUES (?, ?, ?)",
                (entry["entry_id"], entry["entry_type"], canonical_json(entry)),
            )

    def get_entry(self, entry_id: str) -> dict[str, Any] | None:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT payload_json FROM entries WHERE entry_id = ?", (entry_id,)
            ).fetchone()
        return None if row is None else json.loads(str(row[0]))

    def update_entry(self, entry: dict[str, Any]) -> None:
        """Replace one existing entry after applying the same frozen schema gate as insert."""
        self._validate_entry_for_write(entry)
        with self.connection() as connection:
            cursor = connection.execute(
                "UPDATE entries SET entry_type = ?, payload_json = ? WHERE entry_id = ?",
                (entry["entry_type"], canonical_json(entry), entry["entry_id"]),
            )
            if cursor.rowcount != 1:
                raise MythosError(f"entry not found: {entry['entry_id']}")

    def entries(self, entry_id: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT payload_json FROM entries"
        params: tuple[str, ...] = ()
        if entry_id is not None:
            query += " WHERE entry_id = ?"
            params = (entry_id,)
        query += " ORDER BY entry_id"
        with self.connection() as connection:
            rows = connection.execute(query, params).fetchall()
        return [json.loads(str(row[0])) for row in rows]

    def culture_index(self) -> dict[str, list[dict[str, Any]]]:
        """Return all entries grouped through the persisted culture-area expression index."""

        with self.connection() as connection:
            rows = connection.execute(
                """SELECT json_extract(payload_json, '$.culture_area') AS culture_area,
                          payload_json
                   FROM entries
                   ORDER BY culture_area, entry_type, entry_id"""
            ).fetchall()
        result: dict[str, list[dict[str, Any]]] = {}
        for row in rows:
            result.setdefault(str(row["culture_area"]), []).append(
                json.loads(str(row["payload_json"]))
            )
        return result

    def _validate_entry_for_write(self, entry: dict[str, Any]) -> None:
        """Apply schema and X-06 temporal lint gates to every direct entry write."""

        self.schemas.validate_entry(entry)
        issues = temporal_entry_issues(entry)
        if issues:
            detail = "; ".join(f"{code}: {message}" for code, message, _path in issues)
            raise MythosError(f"entry lint failed: {detail}")

    def source_documents(self) -> list[dict[str, Any]]:
        with self.connection() as connection:
            rows = connection.execute(
                "SELECT payload_json FROM source_documents ORDER BY doc_id"
            ).fetchall()
        return [json.loads(str(row[0])) for row in rows]

    def text_units(self) -> list[dict[str, Any]]:
        with self.connection() as connection:
            rows = connection.execute(
                "SELECT payload_json FROM text_units ORDER BY doc_id, ordinal"
            ).fetchall()
        return [json.loads(str(row[0])) for row in rows]

    def motifs(self) -> list[dict[str, Any]]:
        with self.connection() as connection:
            rows = connection.execute("SELECT payload_json FROM motifs ORDER BY motif_code").fetchall()
        return [json.loads(str(row[0])) for row in rows]

    def unit_record(self, unit_id: str) -> sqlite3.Row | None:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT unit_id, doc_id, char_start, char_end, text FROM text_units WHERE unit_id = ?",
                (unit_id,),
            ).fetchone()
        return cast(sqlite3.Row | None, row)

    def raw_document(self, doc_id: str) -> str | None:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT raw_text FROM source_documents WHERE doc_id = ?", (doc_id,)
            ).fetchone()
        return None if row is None else str(row[0])

    def import_exists(self, import_kind: str, checksum: str) -> bool:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT 1 FROM imports WHERE import_kind = ? AND checksum_sha256 = ?",
                (import_kind, checksum),
            ).fetchone()
        return row is not None

    def stats(self) -> dict[str, Any]:
        with self.connection() as connection:
            scalar_queries = {
                "source_documents": "SELECT COUNT(*) FROM source_documents",
                "text_units": "SELECT COUNT(*) FROM text_units",
                "entries": "SELECT COUNT(*) FROM entries",
                "motif_source_rows": "SELECT COUNT(*) FROM motifs WHERE implied = 0",
                "motif_implied_nodes": "SELECT COUNT(*) FROM motifs WHERE implied = 1",
                "motif_nodes": "SELECT COUNT(*) FROM motifs",
                "atu_types": "SELECT COUNT(*) FROM atu_types",
                "quarantine_rows": "SELECT COUNT(*) FROM quarantine",
                "imports": "SELECT COUNT(*) FROM imports",
            }
            result: dict[str, Any] = {
                name: int(connection.execute(query).fetchone()[0])
                for name, query in scalar_queries.items()
            }
            result["entries_by_type"] = {
                str(row[0]): int(row[1])
                for row in connection.execute(
                    "SELECT entry_type, COUNT(*) FROM entries GROUP BY entry_type ORDER BY entry_type"
                )
            }
            result["motifs_by_chapter"] = {
                str(row[0]): int(row[1])
                for row in connection.execute(
                    "SELECT chapter, COUNT(*) FROM motifs WHERE implied = 0 GROUP BY chapter ORDER BY chapter"
                )
            }
            result["quarantine_by_reason"] = {
                str(row[0]): int(row[1])
                for row in connection.execute(
                    "SELECT reason, COUNT(*) FROM quarantine GROUP BY reason ORDER BY reason"
                )
            }
        result["database"] = str(self.path)
        result["schema_version"] = DATABASE_SCHEMA_VERSION
        return result
