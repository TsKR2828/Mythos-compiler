"""Deterministic Thompson Motif-Index importer for the registered source."""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from mythos.errors import MotifChecksumError, SourceFormatError
from mythos.jsonutil import atomic_write_text, canonical_json, iso_now, sha256_file
from mythos.models import MotifImportSummary
from mythos.paths import project_root
from mythos.storage.database import Database

REGISTERED_TMI_SHA256 = "deff145d441ae395066798a0466dab18f18a888ffa64b974dfea6db2c00504cb"
SOURCE_EDITION = "Thompson 1955-58 (public domain US)"
ALLOWED_CHAPTERS = tuple("ABCDEFGHJKLMNPQRSTUVWXZ")
CODE_PATTERN = re.compile(r"^[A-Z][0-9]+(?:\.[0-9]+)*$")
EXPECTED_FIELDS = (
    "code", "[sorting field]", "1st ed.", "chapter", "division1", "division2",
    "division3", 'section ("tens")', "MOTIF", "bibliographies",
)


@dataclass(frozen=True)
class QuarantineRecord:
    source_row: int
    reason: str
    raw: dict[str, str]

    def as_dict(self) -> dict[str, Any]:
        return {"source_row": self.source_row, "reason": self.reason, "raw": self.raw}


@dataclass(frozen=True)
class MotifAnalysis:
    checksum: str
    source_rows: int
    motifs: tuple[dict[str, Any], ...]
    quarantine: tuple[QuarantineRecord, ...]
    malformed_rows: int
    duplicate_rows: int
    duplicate_groups_including_empty: int
    implied_nodes: int
    chapter_counts: dict[str, int]
    chapter_mismatches: int
    label_prefix_mismatches: int


def _parent_of(code: str) -> str:
    return code.rsplit(".", 1)[0] if "." in code else code[0]


def _make_implied(code: str) -> dict[str, Any]:
    return {
        "motif_code": code,
        "chapter": code[0],
        "label": f"[implied hierarchy node {code}]",
        "parent": _parent_of(code),
        "depth": code.count(".") + 1,
        "source_edition": SOURCE_EDITION,
        "section_path": [],
        "biblio_raw": "",
        "implied": True,
        "source_row": None,
    }


def analyze_motif_file(path: Path) -> MotifAnalysis:
    checksum = sha256_file(path)
    if checksum != REGISTERED_TMI_SHA256:
        raise MotifChecksumError(
            f"Motif-Index checksum mismatch: {checksum}; required {REGISTERED_TMI_SHA256}"
        )

    accepted: dict[str, dict[str, Any]] = {}
    quarantine: list[QuarantineRecord] = []
    chapter_counts: Counter[str] = Counter()
    all_codes: Counter[str] = Counter()
    malformed_rows = 0
    duplicate_rows = 0
    chapter_mismatches = 0
    label_prefix_mismatches = 0
    source_rows = 0

    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != EXPECTED_FIELDS:
            raise SourceFormatError(
                f"unexpected Motif-Index columns: {reader.fieldnames!r}; expected {EXPECTED_FIELDS!r}"
            )
        for source_row, row_value in enumerate(reader, start=2):
            source_rows += 1
            row = {key: value or "" for key, value in row_value.items() if key is not None}
            code = row["code"].strip()
            all_codes[code] += 1
            if not CODE_PATTERN.fullmatch(code) or code[:1] not in ALLOWED_CHAPTERS:
                malformed_rows += 1
                quarantine.append(QuarantineRecord(source_row, "malformed_code", row))
                continue
            if code in accepted:
                duplicate_rows += 1
                quarantine.append(QuarantineRecord(source_row, "duplicate_code", row))
                continue
            chapter = code[0]
            raw_chapter = row["chapter"].strip()
            if not raw_chapter or raw_chapter[0] != chapter:
                chapter_mismatches += 1
                quarantine.append(QuarantineRecord(source_row, "chapter_mismatch", row))
                continue
            motif_raw = row["MOTIF"].strip()
            exact_prefix = f"{code}."
            if motif_raw.startswith(exact_prefix):
                label = motif_raw[len(exact_prefix):].lstrip()
            else:
                label_prefix_mismatches += 1
                label = motif_raw
            if not label:
                quarantine.append(QuarantineRecord(source_row, "empty_label", row))
                continue
            section_path = [
                row[field].strip()
                for field in ("division1", "division2", "division3", 'section ("tens")')
                if row[field].strip()
            ]
            motif = {
                "motif_code": code,
                "chapter": chapter,
                "label": label,
                "parent": _parent_of(code),
                "depth": code.count(".") + 1,
                "source_edition": SOURCE_EDITION,
                "section_path": section_path,
                "biblio_raw": row["bibliographies"],
                "implied": False,
                "source_row": source_row,
            }
            accepted[code] = motif
            chapter_counts[chapter] += 1

    codes = set(accepted)
    implied: dict[str, dict[str, Any]] = {}
    pending = {
        str(motif["parent"])
        for motif in accepted.values()
        if str(motif["parent"]) not in ALLOWED_CHAPTERS and str(motif["parent"]) not in codes
    }
    while pending:
        code = pending.pop()
        if code in accepted or code in implied:
            continue
        node = _make_implied(code)
        implied[code] = node
        parent = str(node["parent"])
        if parent not in ALLOWED_CHAPTERS and parent not in accepted and parent not in implied:
            pending.add(parent)

    all_motifs = tuple([*accepted.values(), *implied.values()])
    duplicate_groups_including_empty = sum(1 for count in all_codes.values() if count > 1)
    return MotifAnalysis(
        checksum=checksum,
        source_rows=source_rows,
        motifs=all_motifs,
        quarantine=tuple(quarantine),
        malformed_rows=malformed_rows,
        duplicate_rows=duplicate_rows,
        duplicate_groups_including_empty=duplicate_groups_including_empty,
        implied_nodes=len(implied),
        chapter_counts=dict(sorted(chapter_counts.items())),
        chapter_mismatches=chapter_mismatches,
        label_prefix_mismatches=label_prefix_mismatches,
    )


def _summary(
    analysis: MotifAnalysis,
    status: Literal["imported", "skipped", "dry_run"],
    quarantine_file: Path | None,
) -> MotifImportSummary:
    accepted_source_rows = sum(1 for motif in analysis.motifs if not motif["implied"])
    return MotifImportSummary(
        status=status,
        checksum_sha256=analysis.checksum,
        source_rows=analysis.source_rows,
        accepted_source_rows=accepted_source_rows,
        malformed_rows=analysis.malformed_rows,
        duplicate_rows=analysis.duplicate_rows,
        duplicate_groups_including_empty=analysis.duplicate_groups_including_empty,
        quarantine_rows=len(analysis.quarantine),
        implied_nodes=analysis.implied_nodes,
        stored_nodes=len(analysis.motifs),
        chapter_counts=analysis.chapter_counts,
        chapter_mismatches=analysis.chapter_mismatches,
        label_prefix_mismatches=analysis.label_prefix_mismatches,
        quarantine_file=None if quarantine_file is None else str(quarantine_file),
    )


def import_motifs(
    database: Database,
    path: Path,
    *,
    dry_run: bool = False,
    root: Path | None = None,
) -> MotifImportSummary:
    analysis = analyze_motif_file(path)
    if dry_run:
        for motif in analysis.motifs:
            database.schemas.validate(motif, "motif.schema.json")
        return _summary(analysis, "dry_run", None)

    database.require_compatible()
    with database.connection() as connection:
        existing = connection.execute(
            "SELECT summary_json FROM imports WHERE import_kind = 'motif_index' AND checksum_sha256 = ?",
            (analysis.checksum,),
        ).fetchone()
    if existing is not None:
        value = json.loads(str(existing[0]))
        value["status"] = "skipped"
        return MotifImportSummary.model_validate(value)

    for motif in analysis.motifs:
        database.schemas.validate(motif, "motif.schema.json")

    actual_root = root or project_root()
    quarantine_path = actual_root / "data" / "quarantine" / f"motif_index_{analysis.checksum}.jsonl"
    quarantine_text = "".join(
        canonical_json(record.as_dict()) + "\n" for record in analysis.quarantine
    )
    atomic_write_text(quarantine_path, quarantine_text)

    summary = _summary(analysis, "imported", quarantine_path)
    with database.connection() as connection:
        connection.executemany(
            """INSERT INTO motifs(motif_code, chapter, parent, implied, source_row, payload_json)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                (
                    motif["motif_code"], motif["chapter"], motif["parent"],
                    int(bool(motif["implied"])), motif["source_row"], canonical_json(motif),
                )
                for motif in analysis.motifs
            ),
        )
        connection.executemany(
            """INSERT INTO quarantine(import_kind, source_checksum, source_row, reason, raw_json)
               VALUES ('motif_index', ?, ?, ?, ?)""",
            (
                (
                    analysis.checksum, record.source_row, record.reason,
                    canonical_json(record.raw),
                )
                for record in analysis.quarantine
            ),
        )
        connection.execute(
            """INSERT INTO imports(import_kind, checksum_sha256, source_path, imported_at, summary_json)
               VALUES ('motif_index', ?, ?, ?, ?)""",
            (analysis.checksum, str(path.resolve()), iso_now(), canonical_json(summary.model_dump())),
        )
    return summary
