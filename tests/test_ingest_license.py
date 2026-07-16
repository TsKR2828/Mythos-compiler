from __future__ import annotations

import json
from pathlib import Path

from mythos.corpus.ingest import IngestService
from mythos.storage import Database


def test_unknown_sacred_text_license_is_rejected_and_logged(
    database: Database, tmp_path: Path
) -> None:
    source_dir = tmp_path / "sacred"
    source_dir.mkdir()
    (source_dir / "hymn.txt").write_text("A sacred hymn.\n\nA second stanza.", encoding="utf-8")
    service = IngestService(database, root=tmp_path)

    event = service.ingest_path(source_dir, "sacred_texts")

    assert event["counts"]["rejected"] == 1
    assert database.stats()["source_documents"] == 0
    logs = list((tmp_path / "data" / "ingest_log").glob("ingest_*.json"))
    assert len(logs) == 1
    recorded = json.loads(logs[0].read_text(encoding="utf-8"))
    assert recorded["files"][0]["status"] == "rejected"
    assert "unknown license" in recorded["files"][0]["reason"]


def test_confirmed_sacred_text_license_imports(database: Database, tmp_path: Path) -> None:
    source_dir = tmp_path / "sacred"
    source_dir.mkdir()
    source = source_dir / "hymn.txt"
    source.write_text("First stanza.\n\nSecond stanza.", encoding="utf-8")
    source.with_name("hymn.txt.metadata.json").write_text(
        json.dumps(
            {
                "title": "Licensed Hymn",
                "license": "public_domain",
                "license_note": "verified public-domain edition",
                "provenance_url": "https://example.invalid/hymn",
            }
        ),
        encoding="utf-8",
    )
    service = IngestService(database, root=tmp_path)

    first = service.ingest_path(source_dir, "sacred_texts")
    second = service.ingest_path(source_dir, "sacred_texts")

    assert first["counts"]["imported"] == 1
    assert second["counts"]["skipped"] == 1
    assert database.stats()["source_documents"] == 1
    assert database.stats()["text_units"] == 2

