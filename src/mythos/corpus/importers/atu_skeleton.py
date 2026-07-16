"""Copyright-safe ATU number skeleton importer."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

from mythos.errors import SourceFormatError
from mythos.jsonutil import canonical_json, iso_now, sha256_file
from mythos.storage.database import Database

_ATU = re.compile(r"^(?:ATU )?[0-9]+[A-Za-z]*$")
_MOTIF = re.compile(r"^[A-Z][0-9]+(?:\.[0-9]+)*$")


def _normalize(record: dict[str, Any]) -> dict[str, Any]:
    raw_type = str(record.get("atu_type", record.get("type", ""))).strip()
    if not _ATU.fullmatch(raw_type):
        raise SourceFormatError(f"invalid ATU type: {raw_type!r}")
    atu_type = raw_type if raw_type.startswith("ATU ") else f"ATU {raw_type}"
    category = str(record.get("category", "")).strip()
    if not category:
        raise SourceFormatError(f"ATU category is required for {atu_type}")
    summary = str(record.get("summary", ""))
    description = str(record.get("description", ""))
    if summary or description:
        raise SourceFormatError(
            f"copyright-safe ATU skeleton forbids description/summary text: {atu_type}"
        )
    raw_motifs = record.get("motifs", [])
    if isinstance(raw_motifs, str):
        motifs = [part.strip() for part in re.split(r"[;,]", raw_motifs) if part.strip()]
    elif isinstance(raw_motifs, list):
        motifs = [str(part).strip() for part in raw_motifs]
    else:
        raise SourceFormatError(f"motifs must be an array or delimited string: {atu_type}")
    invalid = [motif for motif in motifs if not _MOTIF.fullmatch(motif)]
    if invalid:
        raise SourceFormatError(f"invalid motif codes for {atu_type}: {invalid!r}")
    return {"atu_type": atu_type, "category": category, "summary": "", "motifs": motifs}


def _read(path: Path) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".json":
        value = json.loads(path.read_text(encoding="utf-8"))
        rows = value.get("types") if isinstance(value, dict) else value
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise SourceFormatError("ATU JSON must be an array or an object with a types array")
        return [_normalize(row) for row in rows]
    if path.suffix.lower() == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            return [_normalize(dict(row)) for row in csv.DictReader(stream)]
    raise SourceFormatError("ATU skeleton input must be .json or .csv")


def import_atu_skeleton(database: Database, path: Path, *, dry_run: bool = False) -> dict[str, Any]:
    checksum = sha256_file(path)
    rows = _read(path)
    if len({row["atu_type"] for row in rows}) != len(rows):
        raise SourceFormatError("duplicate ATU type in skeleton input")
    summary: dict[str, Any] = {
        "status": "dry_run" if dry_run else "imported",
        "checksum_sha256": checksum,
        "types": len(rows),
        "source": str(path),
    }
    if dry_run:
        return summary
    database.require_compatible()
    with database.connection() as connection:
        existing = connection.execute(
            "SELECT summary_json FROM imports WHERE import_kind = 'atu_skeleton' AND checksum_sha256 = ?",
            (checksum,),
        ).fetchone()
        if existing is not None:
            loaded = json.loads(str(existing[0]))
            if not isinstance(loaded, dict):
                raise SourceFormatError("stored ATU import summary is not an object")
            result: dict[str, Any] = loaded
            result["status"] = "skipped"
            return result
        connection.executemany(
            """INSERT INTO atu_types(atu_type, category, summary, motifs_json, source_checksum)
               VALUES (?, ?, '', ?, ?)""",
            (
                (row["atu_type"], row["category"], canonical_json(row["motifs"]), checksum)
                for row in rows
            ),
        )
        connection.execute(
            """INSERT INTO imports(import_kind, checksum_sha256, source_path, imported_at, summary_json)
               VALUES ('atu_skeleton', ?, ?, ?, ?)""",
            (checksum, str(path.resolve()), iso_now(), canonical_json(summary)),
        )
    return summary
