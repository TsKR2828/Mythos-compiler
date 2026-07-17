"""Checksum-gated, provenance-resolving builder for the registered R3 seed package."""

from __future__ import annotations

import json
import re
from copy import deepcopy
from pathlib import Path
from typing import Any

from mythos.corpus.importers.manual import prepare_manual
from mythos.corpus.ingest import IngestService
from mythos.corpus.lint import lint_entry
from mythos.corpus.splitter import make_text_units
from mythos.errors import SeedBuildError
from mythos.ids import stable_id
from mythos.jsonutil import sha256_file
from mythos.storage.database import Database

_CHECKSUM_LINE = re.compile(r"^(?P<digest>[0-9a-f]{64})  (?P<name>[^/\\]+)$")
_SEED_ENTRIES = "seed_entries.json"


def _manifest(package_root: Path) -> dict[str, str]:
    manifest_path = package_root / "SHA256SUMS.txt"
    if not manifest_path.is_file():
        raise SeedBuildError(f"seed checksum manifest does not exist: {manifest_path}")
    registered: dict[str, str] = {}
    for line_number, line in enumerate(
        manifest_path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        match = _CHECKSUM_LINE.fullmatch(line)
        if match is None:
            raise SeedBuildError(f"invalid SHA256SUMS line {line_number}")
        name = match.group("name")
        if name in registered:
            raise SeedBuildError(f"duplicate SHA256SUMS filename: {name}")
        registered[name] = match.group("digest")
    note_names = [name for name in registered if name.endswith(".txt")]
    if len(registered) != 11 or len(note_names) != 10 or _SEED_ENTRIES not in registered:
        raise SeedBuildError("seed manifest must name exactly ten .txt files and seed_entries.json")
    return registered


def _locate(package_root: Path, name: str) -> Path:
    candidates = (
        package_root / name,
        package_root / "seed_corpus" / name,
        package_root / "seed_entries" / name,
    )
    matches = [candidate for candidate in candidates if candidate.is_file()]
    if len(matches) != 1:
        raise SeedBuildError(
            f"registered seed file must resolve exactly once: {name} (found {len(matches)})"
        )
    return matches[0]


def verify_seed_checksums(package_root: Path) -> dict[str, Path]:
    """Resolve every registered file and abort unless all 11 digests match."""

    registered = _manifest(package_root)
    resolved: dict[str, Path] = {}
    for name, expected in registered.items():
        path = _locate(package_root, name)
        actual = sha256_file(path)
        if actual != expected:
            raise SeedBuildError(
                f"seed checksum mismatch for {name}: expected {expected}, got {actual}"
            )
        resolved[name] = path
    return resolved


def _load_entries(path: Path) -> list[dict[str, Any]]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SeedBuildError(f"cannot read seed entries: {error}") from error
    if not isinstance(value, dict) or value.get("format") != "mythos-seed/1":
        raise SeedBuildError("seed_entries.json has an unsupported format")
    entries = value.get("entries")
    if not isinstance(entries, list) or len(entries) != 10 or not all(
        isinstance(entry, dict) for entry in entries
    ):
        raise SeedBuildError("seed_entries.json must contain exactly ten entry objects")
    typed_entries = [entry for entry in entries if isinstance(entry, dict)]
    identities = [entry.get("entry_id") for entry in typed_entries]
    if len(set(identities)) != 10:
        raise SeedBuildError("seed entry IDs must be unique")
    return typed_entries


def _unit_ref(
    file_name: Any,
    start: Any,
    end: Any,
    units_by_file: dict[str, list[dict[str, Any]]],
) -> str:
    if not isinstance(file_name, str) or file_name not in units_by_file:
        raise SeedBuildError(f"unknown seed evidence file: {file_name!r}")
    if (
        not isinstance(start, int)
        or not isinstance(end, int)
        or isinstance(start, bool)
        or isinstance(end, bool)
        or start < 0
        or start >= end
    ):
        raise SeedBuildError(f"invalid seed evidence range: {start!r}-{end!r}")
    covering = [
        unit
        for unit in units_by_file[file_name]
        if int(unit["char_start"]) <= start and end <= int(unit["char_end"])
    ]
    if len(covering) != 1:
        raise SeedBuildError(
            f"seed evidence range must be covered by exactly one unit: {file_name}#c{start}-{end}"
        )
    unit = covering[0]
    local_start = start - int(unit["char_start"])
    local_end = end - int(unit["char_start"])
    return f"{unit['unit_id']}#c{local_start}-{local_end}"


def _resolve_entry(
    source: dict[str, Any], units_by_file: dict[str, list[dict[str, Any]]]
) -> dict[str, Any]:
    entry = deepcopy(source)
    evidence = entry.get("evidence")
    if not isinstance(evidence, list):
        raise SeedBuildError(f"seed entry has invalid evidence: {entry.get('entry_id')}")
    resolved_evidence: list[dict[str, Any]] = []
    for item in evidence:
        if not isinstance(item, dict):
            raise SeedBuildError(f"seed entry has invalid evidence: {entry.get('entry_id')}")
        resolved_evidence.append(
            {
                "unit_ref": _unit_ref(
                    item.get("file"),
                    item.get("char_start"),
                    item.get("char_end"),
                    units_by_file,
                ),
                "support_type": item.get("support_type"),
            }
        )
    entry["evidence"] = resolved_evidence

    if entry.get("entry_type") == "ritual":
        procedure = entry.get("procedure")
        if not isinstance(procedure, list):
            raise SeedBuildError(f"ritual seed has invalid procedure: {entry.get('entry_id')}")
        resolved_steps: list[dict[str, Any]] = []
        for step in procedure:
            if not isinstance(step, dict):
                raise SeedBuildError(f"ritual seed has invalid procedure: {entry.get('entry_id')}")
            resolved_steps.append(
                {
                    "step": step.get("step"),
                    "action": step.get("action"),
                    "evidence_ref": _unit_ref(
                        step.get("evidence_file"),
                        step.get("char_start"),
                        step.get("char_end"),
                        units_by_file,
                    ),
                }
            )
        entry["procedure"] = resolved_steps
    return entry


def _prepared_units(
    files: dict[str, Path], checksums: dict[str, str]
) -> dict[str, list[dict[str, Any]]]:
    units_by_file: dict[str, list[dict[str, Any]]] = {}
    for name in sorted(file_name for file_name in files if file_name.endswith(".txt")):
        prepared = prepare_manual(files[name])
        doc_id = stable_id("doc", checksums[name])
        units_by_file[name] = make_text_units(doc_id, prepared.split)
    return units_by_file


def build_seed(database: Database, package_root: Path) -> dict[str, Any]:
    """Verify, ingest, resolve, validate, and idempotently store the R3 seed package."""

    files = verify_seed_checksums(package_root)
    checksums = _manifest(package_root)
    seed_entries = _load_entries(files[_SEED_ENTRIES])
    units_by_file = _prepared_units(files, checksums)
    resolved_entries = [_resolve_entry(entry, units_by_file) for entry in seed_entries]
    for entry in resolved_entries:
        database.schemas.validate_entry(entry)

    database.require_compatible()
    for entry in resolved_entries:
        existing = database.get_entry(str(entry["entry_id"]))
        if existing is not None and existing != entry:
            raise SeedBuildError(f"seed entry ID already stores different content: {entry['entry_id']}")

    source_dir = package_root / "seed_corpus"
    ingest = IngestService(database, root=package_root.parent).ingest_path(
        source_dir,
        "manual",
        metadata_override={
            "license": "permission_granted",
            "license_note": "Curator-authored R3 seed supplied by the project owner.",
        },
    )
    if ingest["counts"]["rejected"] or ingest["counts"]["warning"]:
        raise SeedBuildError("one or more registered seed documents failed ingestion")
    for name in sorted(file_name for file_name in files if file_name.endswith(".txt")):
        document = database.document_by_checksum(checksums[name])
        if document is None or (
            document.get("provenance_platform") != "manual"
            or document.get("doc_role") != "study"
            or document.get("license") != "permission_granted"
        ):
            raise SeedBuildError(f"registered seed document has incompatible metadata: {name}")

    for entry in resolved_entries:
        findings = [finding for finding in lint_entry(database, entry) if finding.severity == "error"]
        if findings:
            detail = "; ".join(f"{finding.code}: {finding.message}" for finding in findings)
            raise SeedBuildError(f"seed entry lint failed for {entry['entry_id']}: {detail}")

    added = 0
    skipped = 0
    for entry in resolved_entries:
        if database.get_entry(str(entry["entry_id"])) is not None:
            skipped += 1
            continue
        database.add_entry(entry)
        added += 1
    return {
        "status": "built" if added else "skipped",
        "checksum_files": len(files),
        "documents": ingest["counts"],
        "entries": {"total": 10, "added": added, "skipped": skipped},
        "entry_ids": [entry["entry_id"] for entry in resolved_entries],
    }
