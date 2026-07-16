from __future__ import annotations

import json
from pathlib import Path

import pytest

from mythos.corpus.ingest import IngestService
from mythos.errors import SourceFormatError
from mythos.storage import Database


def test_manifest_supplies_per_document_metadata(database: Database, tmp_path: Path) -> None:
    source = tmp_path / "corpus"
    source.mkdir()
    (source / "text.txt").write_text("Licensed text.", encoding="utf-8")
    (source / "manifest.json").write_text(
        json.dumps(
            {
                "documents": [
                    {
                        "content_file": "text.txt",
                        "title": "Manifest Title",
                        "license": "public_domain",
                        "license_note": "checked",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    event = IngestService(database, root=tmp_path).ingest_path(source, "sacred_texts")
    assert event["counts"]["imported"] == 1
    assert database.source_documents()[0]["title"] == "Manifest Title"


@pytest.mark.parametrize(
    "manifest",
    [
        [],
        {"documents": "not-an-array"},
        {"documents": [{}]},
    ],
)
def test_invalid_manifest_structure_is_rejected_before_writes(
    database: Database, tmp_path: Path, manifest: object
) -> None:
    source = tmp_path / "corpus"
    source.mkdir()
    (source / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(SourceFormatError):
        IngestService(database, root=tmp_path)._discover(source, "sacred_texts")


def test_sidecar_must_be_an_object(database: Database, tmp_path: Path) -> None:
    source = tmp_path / "text.txt"
    source.write_text("Text.", encoding="utf-8")
    source.with_name("text.txt.metadata.json").write_text("[]", encoding="utf-8")
    with pytest.raises(SourceFormatError, match="must be an object"):
        IngestService(database, root=tmp_path)._read_sidecar(source)


def test_importer_controlled_metadata_cannot_be_overridden(
    database: Database, tmp_path: Path
) -> None:
    source = tmp_path / "text.txt"
    source.write_text("Text.", encoding="utf-8")
    with pytest.raises(SourceFormatError, match="importer-controlled"):
        IngestService(database, root=tmp_path).ingest_file(
            source, "gutenberg", metadata_override={"checksum_sha256": "0" * 64}
        )


def test_invalid_metadata_model_is_rejected(database: Database, tmp_path: Path) -> None:
    source = tmp_path / "text.txt"
    source.write_text("Text.", encoding="utf-8")
    with pytest.raises(SourceFormatError, match="invalid source metadata"):
        IngestService(database, root=tmp_path).ingest_file(
            source, "gutenberg", metadata_override={"title": ""}
        )


def test_missing_source_warns_and_writes_log(database: Database, tmp_path: Path) -> None:
    event = IngestService(database, root=tmp_path).ingest_path(
        tmp_path / "missing", "gutenberg"
    )
    assert event["counts"]["warning"] == 1
    assert event["files"][0]["reason"] == "source_missing"


def test_invalid_utf8_file_is_rejected_and_logged(database: Database, tmp_path: Path) -> None:
    source = tmp_path / "bad.txt"
    source.write_bytes(b"\xff\xfe\xfa")
    event = IngestService(database, root=tmp_path).ingest_path(source, "gutenberg")
    assert event["counts"]["rejected"] == 1
    assert "not valid UTF-8" in event["files"][0]["reason"]

