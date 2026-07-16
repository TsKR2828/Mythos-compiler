from __future__ import annotations

import json
from pathlib import Path

from mythos.audit import validate_all
from mythos.corpus.ingest import IngestService
from mythos.corpus.importers.motif_index import REGISTERED_TMI_SHA256, SOURCE_EDITION
from mythos.ids import stable_id
from mythos.jsonutil import canonical_json, iso_now
from mythos.storage import Database
from tests.helpers import valid_ritual


def test_validate_all_exposes_corruption_in_every_r1_record_family(
    database: Database, tmp_path: Path
) -> None:
    source = tmp_path / "source.txt"
    source.write_text("Evidence text.", encoding="utf-8")
    IngestService(database, root=tmp_path).ingest_file(source, "gutenberg")
    unit = database.text_units()[0]
    entry = valid_ritual(unit["unit_id"])
    database.add_entry(entry)

    orphan = {
        "motif_code": "A1.1",
        "chapter": "A",
        "label": "Orphan test node",
        "parent": "A1",
        "depth": 2,
        "source_edition": SOURCE_EDITION,
        "section_path": [],
        "biblio_raw": "",
        "implied": False,
        "source_row": 2,
    }
    broken_summary = {
        "source_rows": 10,
        "accepted_source_rows": 1,
        "quarantine_rows": 1,
        "chapter_counts": {"A": 1},
        "malformed_rows": 0,
        "duplicate_rows": 0,
    }
    with database.connection() as connection:
        document_row = connection.execute(
            "SELECT doc_id, payload_json FROM source_documents"
        ).fetchone()
        document = json.loads(document_row["payload_json"])
        document["title"] = ""
        connection.execute(
            "UPDATE source_documents SET payload_json = ? WHERE doc_id = ?",
            (canonical_json(document), document_row["doc_id"]),
        )
        unit_value = json.loads(
            connection.execute("SELECT payload_json FROM text_units").fetchone()[0]
        )
        unit_value["locator"] = ""
        connection.execute(
            "UPDATE text_units SET text = 'different', payload_json = ? WHERE unit_id = ?",
            (canonical_json(unit_value), unit["unit_id"]),
        )
        entry["evidence"] = []
        connection.execute(
            "UPDATE entries SET payload_json = ? WHERE entry_id = ?",
            (canonical_json(entry), entry["entry_id"]),
        )
        connection.execute(
            "INSERT INTO motifs(motif_code, chapter, parent, implied, source_row, payload_json) VALUES (?, ?, ?, 0, 2, ?)",
            (orphan["motif_code"], orphan["chapter"], orphan["parent"], canonical_json(orphan)),
        )
        connection.execute(
            "INSERT INTO imports(import_kind, checksum_sha256, source_path, imported_at, summary_json) VALUES ('motif_index', ?, ?, ?, ?)",
            (REGISTERED_TMI_SHA256, "fixture", iso_now(), canonical_json(broken_summary)),
        )

    report = validate_all(database)
    assert report["status"] == "FAIL"
    areas = {error["area"] for error in report["errors"]}
    assert {"source_document", "text_unit", "entry", "motif", "motif_import"}.issubset(areas)
    assert report["warnings"][0]["area"] == "BLOCKED-1"

