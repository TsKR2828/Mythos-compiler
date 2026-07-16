"""Runtime models for importer metadata and operation summaries."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class SourceMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1)
    title_original: str | None = None
    authors: list[str] = Field(default_factory=list)
    doc_role: Literal["primary_text", "translation", "study", "index"] = "primary_text"
    lang: str = "en"
    translation_of: str | None = None
    translator: str | None = None
    translation_year: int | Literal["unknown"] | None = None
    base_text_note: str | None = None
    provenance_url: str = ""
    license: str = "unknown"
    license_note: str = ""


class IngestOutcome(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["imported", "skipped", "rejected", "warning", "dry_run"]
    source: str
    checksum_sha256: str | None = None
    doc_id: str | None = None
    units: int = 0
    reason: str | None = None


class MotifImportSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["imported", "skipped", "dry_run"]
    checksum_sha256: str
    source_rows: int
    accepted_source_rows: int
    malformed_rows: int
    duplicate_rows: int
    duplicate_groups_including_empty: int
    quarantine_rows: int
    implied_nodes: int
    stored_nodes: int
    chapter_counts: dict[str, int]
    chapter_mismatches: int
    label_prefix_mismatches: int
    quarantine_file: str | None = None


class LintFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    severity: Literal["error", "warning"]
    code: str
    message: str
    path: str
    context: dict[str, Any] = Field(default_factory=dict)

