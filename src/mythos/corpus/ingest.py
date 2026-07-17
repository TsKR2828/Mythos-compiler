"""License-gated, checksum-idempotent document ingestion."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from pydantic import ValidationError

from mythos.corpus.importers import (
    prepare_cbeta,
    prepare_gutenberg,
    prepare_manual,
    prepare_sacred_text,
)
from mythos.corpus.importers.common import PreparedSource
from mythos.corpus.ingest_log import write_ingest_log
from mythos.corpus.splitter import make_text_units
from mythos.errors import LicenseRejectedError, SourceFormatError
from mythos.ids import stable_id
from mythos.jsonutil import iso_now, sha256_file
from mythos.models import IngestOutcome, SourceMetadata
from mythos.paths import project_root
from mythos.storage.database import Database

Platform = Literal["gutenberg", "sacred_texts", "cbeta", "manual"]

_EXTENSIONS: dict[str, set[str]] = {
    "gutenberg": {".txt"},
    "sacred_texts": {".txt"},
    "cbeta": {".xml", ".tei"},
    "manual": {".txt"},
}


class IngestService:
    def __init__(self, database: Database, root: Path | None = None) -> None:
        self.database = database
        self.root = root or project_root()

    def _prepare(self, path: Path, platform: Platform) -> PreparedSource:
        adapters = {
            "gutenberg": prepare_gutenberg,
            "sacred_texts": prepare_sacred_text,
            "cbeta": prepare_cbeta,
            "manual": prepare_manual,
        }
        return adapters[platform](path)

    def _read_sidecar(self, source: Path) -> dict[str, Any]:
        sidecar = source.with_name(source.name + ".metadata.json")
        if not sidecar.exists():
            return {}
        value = json.loads(sidecar.read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise SourceFormatError(f"metadata sidecar must be an object: {sidecar}")
        return value

    def _discover(self, source: Path, platform: Platform) -> list[tuple[Path, dict[str, Any]]]:
        if source.is_file():
            return [(source, self._read_sidecar(source))]
        manifest = source / "manifest.json"
        if manifest.is_file():
            value = json.loads(manifest.read_text(encoding="utf-8"))
            documents = value.get("documents") if isinstance(value, dict) else None
            if not isinstance(documents, list):
                raise SourceFormatError("manifest.json must contain a documents array")
            result: list[tuple[Path, dict[str, Any]]] = []
            for record in documents:
                if not isinstance(record, dict) or not isinstance(record.get("content_file"), str):
                    raise SourceFormatError("each manifest document requires string content_file")
                metadata = {key: item for key, item in record.items() if key != "content_file"}
                result.append(((source / record["content_file"]).resolve(), metadata))
            return result
        return [
            (path, self._read_sidecar(path))
            for path in sorted(source.rglob("*"))
            if path.is_file() and path.suffix.lower() in _EXTENSIONS[platform]
        ]

    @staticmethod
    def _merge_metadata(default: SourceMetadata, override: dict[str, Any]) -> SourceMetadata:
        generated_fields = {"doc_id", "ingested_at", "checksum_sha256", "provenance_platform", "content_file"}
        unsupported = generated_fields.intersection(override)
        if unsupported:
            names = ", ".join(sorted(unsupported))
            raise SourceFormatError(f"metadata fields are importer-controlled: {names}")
        merged = default.model_dump()
        merged.update(override)
        try:
            return SourceMetadata.model_validate(merged)
        except ValidationError as error:
            raise SourceFormatError(f"invalid source metadata: {error}") from error

    def ingest_file(
        self,
        source: Path,
        platform: Platform,
        *,
        metadata_override: dict[str, Any] | None = None,
        dry_run: bool = False,
    ) -> IngestOutcome:
        checksum = sha256_file(source)
        if not dry_run and self.database.document_by_checksum(checksum) is not None:
            return IngestOutcome(
                status="skipped", source=str(source), checksum_sha256=checksum,
                reason="checksum_already_ingested",
            )
        prepared = self._prepare(source, platform)
        metadata = self._merge_metadata(prepared.metadata, metadata_override or {})
        if metadata.license == "unknown":
            raise LicenseRejectedError(f"unknown license: {source}")

        doc_id = stable_id("doc", checksum)
        document = {
            "doc_id": doc_id,
            **metadata.model_dump(),
            "provenance_platform": platform,
            "ingested_at": iso_now(),
            "checksum_sha256": checksum,
        }
        units = make_text_units(doc_id, prepared.split)
        self.database.schemas.validate(document, "source_document.schema.json")
        for unit in units:
            self.database.schemas.validate(unit, "text_unit.schema.json")
            if prepared.split.raw_text[unit["char_start"]:unit["char_end"]] != unit["text"]:
                raise SourceFormatError(f"non-reversible split for {source}")
        if dry_run:
            return IngestOutcome(
                status="dry_run", source=str(source), checksum_sha256=checksum,
                doc_id=doc_id, units=len(units),
            )
        self.database.add_document(document, prepared.split.raw_text, units)
        return IngestOutcome(
            status="imported", source=str(source), checksum_sha256=checksum,
            doc_id=doc_id, units=len(units),
        )

    def ingest_path(
        self,
        source: Path,
        platform: Platform,
        *,
        dry_run: bool = False,
        metadata_override: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        started = iso_now()
        outcomes: list[IngestOutcome] = []
        if not source.exists():
            outcomes.append(IngestOutcome(status="warning", source=str(source), reason="source_missing"))
        else:
            if not dry_run:
                self.database.require_compatible()
            for path, metadata in self._discover(source, platform):
                if not path.is_file():
                    outcomes.append(IngestOutcome(status="warning", source=str(path), reason="source_missing"))
                    continue
                try:
                    merged_override = dict(metadata_override or {})
                    merged_override.update(metadata)
                    outcomes.append(
                        self.ingest_file(
                            path,
                            platform,
                            metadata_override=merged_override,
                            dry_run=dry_run,
                        )
                    )
                except LicenseRejectedError as error:
                    outcomes.append(
                        IngestOutcome(
                            status="rejected", source=str(path), checksum_sha256=sha256_file(path),
                            reason=str(error),
                        )
                    )
                except SourceFormatError as error:
                    outcomes.append(
                        IngestOutcome(status="rejected", source=str(path), reason=str(error))
                    )

        counts = {name: 0 for name in ("imported", "skipped", "rejected", "warning", "dry_run")}
        for outcome in outcomes:
            counts[outcome.status] += 1
        event: dict[str, Any] = {
            "operation": "ingest",
            "started_at": started,
            "completed_at": iso_now(),
            "source": str(source),
            "platform": platform,
            "files": [outcome.model_dump() for outcome in outcomes],
            "counts": counts,
            "dry_run": dry_run,
        }
        if not dry_run:
            event["log_file"] = str(write_ingest_log(self.root / "data" / "ingest_log", event))
        return event
