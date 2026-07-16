from __future__ import annotations

from pathlib import Path

from mythos.corpus.ingest import IngestService
from mythos.corpus.importers.motif_index import import_motifs
from mythos.storage import Database, SchemaRegistry


def test_document_checksum_is_idempotent(database: Database, tmp_path: Path) -> None:
    source = tmp_path / "book.txt"
    source.write_text("Title: Book\n\nParagraph.", encoding="utf-8")
    service = IngestService(database, root=tmp_path)
    first = service.ingest_file(source, "gutenberg")
    second = service.ingest_file(source, "gutenberg")
    assert first.status == "imported"
    assert second.status == "skipped"
    assert database.stats()["source_documents"] == 1


def test_document_dry_run_writes_no_database_or_log(tmp_path: Path) -> None:
    source = tmp_path / "book.txt"
    source.write_text("Title: Book\n\nParagraph.", encoding="utf-8")
    database = Database(tmp_path / "never-created.db", SchemaRegistry())
    result = IngestService(database, root=tmp_path / "operation-root").ingest_path(
        source, "gutenberg", dry_run=True
    )
    assert result["counts"]["dry_run"] == 1
    assert not database.path.exists()
    assert not (tmp_path / "operation-root" / "data").exists()


def test_motif_dry_run_writes_no_database_or_quarantine(
    tmp_path: Path, project_path: Path
) -> None:
    database = Database(tmp_path / "never-created.db", SchemaRegistry())
    source = project_path / "input" / "motif_index" / "tmi.csv"
    summary = import_motifs(database, source, dry_run=True, root=tmp_path)
    assert summary.status == "dry_run"
    assert summary.source_rows == 46_302
    assert not database.path.exists()
    assert not (tmp_path / "data").exists()

