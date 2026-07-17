"""Whole-database conformance audit used by `mythos validate --all`."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from mythos.corpus.importers.motif_index import ALLOWED_CHAPTERS, REGISTERED_TMI_SHA256
from mythos.corpus.lint import lint_entry
from mythos.morphology import validate_propp_sequence
from mythos.storage.database import DATABASE_SCHEMA_VERSION, Database


def _record_error(errors: list[dict[str, str]], area: str, identity: str, error: Exception | str) -> None:
    errors.append({"area": area, "id": identity, "message": str(error)})


def validate_all(database: Database) -> dict[str, Any]:
    database.require_compatible()
    checked_schemas = database.schemas.meta_validate()
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    counts = {
        "schemas": len(checked_schemas),
        "source_documents": 0,
        "text_units": 0,
        "entries": 0,
        "motifs": 0,
    }

    with database.connection() as connection:
        documents = connection.execute(
            "SELECT doc_id, payload_json, raw_text FROM source_documents ORDER BY doc_id"
        ).fetchall()
        units = connection.execute(
            "SELECT unit_id, doc_id, char_start, char_end, text, payload_json FROM text_units ORDER BY doc_id, ordinal"
        ).fetchall()
        entries = connection.execute(
            "SELECT entry_id, payload_json FROM entries ORDER BY entry_id"
        ).fetchall()
        motifs = connection.execute(
            "SELECT motif_code, parent, implied, payload_json FROM motifs ORDER BY motif_code"
        ).fetchall()
        fts_count = int(connection.execute("SELECT COUNT(*) FROM text_units_fts").fetchone()[0])
        fts_integrity_error: str | None = None
        try:
            connection.execute(
                "INSERT INTO text_units_fts(text_units_fts, rank) VALUES ('integrity-check', 1)"
            )
        except sqlite3.DatabaseError as error:
            fts_integrity_error = str(error)
        import_row = connection.execute(
            "SELECT checksum_sha256, summary_json FROM imports WHERE import_kind = 'motif_index'"
        ).fetchone()

    raw_documents = {str(row["doc_id"]): str(row["raw_text"]) for row in documents}
    for row in documents:
        counts["source_documents"] += 1
        value = json.loads(str(row["payload_json"]))
        try:
            database.schemas.validate(value, "source_document.schema.json")
        except Exception as error:
            _record_error(errors, "source_document", str(row["doc_id"]), error)

    for row in units:
        counts["text_units"] += 1
        value = json.loads(str(row["payload_json"]))
        try:
            database.schemas.validate(value, "text_unit.schema.json")
        except Exception as error:
            _record_error(errors, "text_unit", str(row["unit_id"]), error)
        raw_text = raw_documents.get(str(row["doc_id"]))
        start = int(row["char_start"])
        end = int(row["char_end"])
        if raw_text is None or raw_text[start:end] != str(row["text"]):
            _record_error(errors, "text_unit", str(row["unit_id"]), "char range is not reversible")
    if fts_count != len(units):
        _record_error(errors, "fts5", "text_units_fts", f"FTS rows {fts_count} != units {len(units)}")
    if fts_integrity_error is not None:
        _record_error(errors, "fts5", "text_units_fts", f"FTS integrity failed: {fts_integrity_error}")

    for row in entries:
        counts["entries"] += 1
        value = json.loads(str(row["payload_json"]))
        findings = lint_entry(database, value)
        for finding in findings:
            if finding.severity == "error":
                _record_error(errors, "entry", str(row["entry_id"]), finding.message)
        if value.get("entry_type") == "narrative" and isinstance(
            value.get("propp_sequence"), list
        ):
            try:
                propp_validation = validate_propp_sequence(value["propp_sequence"])
            except Exception as error:
                _record_error(errors, "propp", str(row["entry_id"]), error)
            else:
                for violation in propp_validation.order_violations:
                    warnings.append(
                        {
                            "area": "propp_order",
                            "id": str(row["entry_id"]),
                            "message": str(violation.as_dict(display=True)),
                        }
                    )

    motif_codes = {str(row["motif_code"]) for row in motifs}
    for row in motifs:
        counts["motifs"] += 1
        value = json.loads(str(row["payload_json"]))
        try:
            database.schemas.validate(value, "motif.schema.json")
        except Exception as error:
            _record_error(errors, "motif", str(row["motif_code"]), error)
        parent = str(row["parent"])
        if parent not in ALLOWED_CHAPTERS and parent not in motif_codes:
            _record_error(errors, "motif", str(row["motif_code"]), f"orphan parent: {parent}")

    if import_row is not None:
        checksum = str(import_row["checksum_sha256"])
        summary = json.loads(str(import_row["summary_json"]))
        if checksum != REGISTERED_TMI_SHA256:
            _record_error(errors, "motif_import", checksum, "unregistered source checksum")
        source_rows = int(summary["source_rows"])
        accepted = int(summary["accepted_source_rows"])
        quarantined = int(summary["quarantine_rows"])
        if accepted + quarantined != source_rows:
            _record_error(
                errors,
                "motif_import",
                checksum,
                f"source conservation failed: {accepted} + {quarantined} != {source_rows}",
            )
        missing_chapters = set(ALLOWED_CHAPTERS).difference(summary["chapter_counts"])
        if missing_chapters:
            _record_error(errors, "motif_import", checksum, f"empty chapters: {sorted(missing_chapters)}")
        if int(summary["malformed_rows"]) != 62:
            _record_error(errors, "motif_import", checksum, "malformed count is not 62")
        if int(summary["duplicate_rows"]) != 7:
            warnings.append(
                {
                    "area": "BLOCKED-1",
                    "id": checksum,
                    "message": (
                        f"registered input has {summary['duplicate_rows']} duplicate rows, while spec says 7; "
                        "see BLOCKED.md"
                    ),
                }
            )

    return {
        "status": "PASS" if not errors else "FAIL",
        "database": str(database.path),
        "schema_version": DATABASE_SCHEMA_VERSION,
        "schemas_checked": checked_schemas,
        "counts": counts,
        "errors": errors,
        "warnings": warnings,
    }
