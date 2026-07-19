"""Argparse CLI whose command names are fixed by specification §10.1."""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any, Sequence

from mythos.audit import validate_all
from mythos.compare import execute_query, render_query_markdown
from mythos.corpus.importers.atu_skeleton import import_atu_skeleton
from mythos.corpus.importers.motif_index import import_motifs
from mythos.corpus.ingest import IngestService
from mythos.corpus.ingest_log import write_ingest_log
from mythos.corpus.lint import lint_entry
from mythos.errors import MythosError
from mythos.ids import new_id
from mythos.jsonutil import iso_now
from mythos.morphology import AnnotationStore, RuleBasedAtuClassifier
from mythos.morphology.propp import display_propp_code, validate_propp_sequence
from mythos.paths import database_path, project_root
from mythos.site import export_site
from mythos.spacetime import build_slice_report
from mythos.storage.database import Database


def _json(value: Any, *, stream: Any | None = None) -> None:
    if stream is None:
        stream = sys.stdout
    print(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True), file=stream)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mythos", description="Mythos Compiler R5")
    parser.add_argument("--version", action="version", version="mythos 0.5.0")
    commands = parser.add_subparsers(dest="command", required=True)

    init = commands.add_parser("init", help="create an empty SQLite/FTS5 database")
    init.add_argument("--dry-run", action="store_true")

    ingest = commands.add_parser("ingest", help="ingest licensed corpus documents")
    ingest.add_argument("--source", type=Path, required=True)
    ingest.add_argument(
        "--platform", choices=("gutenberg", "sacred_texts", "cbeta", "manual"), required=True
    )
    ingest.add_argument("--dry-run", action="store_true")

    motifs = commands.add_parser("import-motifs", help="import the registered Motif-Index CSV")
    motifs.add_argument("--file", type=Path, required=True)
    motifs.add_argument("--dry-run", action="store_true")

    atu = commands.add_parser("import-atu-skeleton", help="import copyright-safe ATU numbers")
    atu.add_argument("--file", type=Path, required=True)
    atu.add_argument("--dry-run", action="store_true")

    entry = commands.add_parser("entry", help="add, show, or lint entries")
    entry_commands = entry.add_subparsers(dest="entry_command", required=True)
    entry_add = entry_commands.add_parser("add")
    entry_add.add_argument("file", nargs="?", default="-", help="entry JSON file or - for stdin")
    entry_add.add_argument("--dry-run", action="store_true")
    entry_show = entry_commands.add_parser("show")
    entry_show.add_argument("--id", required=True)
    entry_lint = entry_commands.add_parser("lint")
    entry_lint.add_argument("--id")

    validate = commands.add_parser("validate", help="validate all schemas and stored records")
    validate.add_argument("--all", action="store_true", help="validate the complete database")

    commands.add_parser("stats", help="show corpus inventory counts")

    annotate = commands.add_parser("annotate", help="store a human L2 annotation")
    annotate.add_argument("kind", choices=("propp", "motif", "atu"))
    annotate.add_argument("--entry", required=True)
    annotate.add_argument("values", nargs="*")

    classify = commands.add_parser("classify", help="run an L2 rule-based classifier")
    classify_commands = classify.add_subparsers(dest="classify_command", required=True)
    classify_atu = classify_commands.add_parser("atu")
    classify_atu.add_argument("--entry", required=True)
    classify_atu.add_argument("--include-machine", action="store_true")

    query = commands.add_parser("query", help="execute a constrained L4 DSL query")
    query.add_argument("query")
    query.add_argument("--out", choices=("md", "json"), default="json")

    slice_command = commands.add_parser("slice", help="query entries by temporal claim")
    slice_command.add_argument("--year", type=int, required=True)
    slice_command.add_argument("--mode", choices=("attested", "extant"), default="attested")

    site = commands.add_parser("export-site", help="export the offline static viewer")
    site.add_argument("--out-dir", type=Path, required=True)
    return parser


def _parse_args(
    parser: argparse.ArgumentParser, argv: Sequence[str] | None = None
) -> argparse.Namespace:
    args, trailing = parser.parse_known_args(argv)
    if trailing:
        values = getattr(args, "values", None)
        if (
            args.command != "annotate"
            or not isinstance(values, list)
            or any(value.startswith("-") for value in trailing)
        ):
            parser.error(f"unrecognized arguments: {' '.join(trailing)}")
        values.extend(trailing)
    return args


def _read_entry(file_name: str) -> dict[str, Any]:
    if file_name == "-":
        value = json.load(sys.stdin)
    else:
        value = json.loads(Path(file_name).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise MythosError("entry input must be one JSON object")
    if "entry_id" not in value:
        value["entry_id"] = new_id("ent")
    return value


def _prepare_entry_morphology(entry: dict[str, Any]) -> dict[str, Any] | None:
    if entry.get("entry_type") != "narrative":
        return None
    sequence = entry.get("propp_sequence")
    if not isinstance(sequence, list):
        return None
    validation = validate_propp_sequence(sequence)
    entry["propp_sequence"] = list(validation.sequence)
    layers = entry.get("annotation_layers")
    if isinstance(layers, dict) and isinstance(layers.get("human"), dict):
        layers["human"]["propp_sequence"] = list(validation.sequence)
    return validation.as_dict(display=True)


def _display_entry(entry: dict[str, Any]) -> dict[str, Any]:
    value = deepcopy(entry)
    sequence = value.get("propp_sequence")
    if isinstance(sequence, list):
        value["propp_sequence"] = [display_propp_code(str(code)) for code in sequence]
    layers = value.get("annotation_layers")
    if isinstance(layers, dict):
        for layer_name in ("human", "machine"):
            layer = layers.get(layer_name)
            if isinstance(layer, dict) and isinstance(layer.get("propp_sequence"), list):
                layer["propp_sequence"] = [
                    display_propp_code(str(code)) for code in layer["propp_sequence"]
                ]
    return value


def _log_import(operation: str, source: Path, result: dict[str, Any]) -> str:
    event = {
        "operation": operation,
        "started_at": iso_now(),
        "completed_at": iso_now(),
        "source": str(source),
        "files": [
            {
                "path": str(source),
                "checksum_sha256": result.get("checksum_sha256"),
                "status": result.get("status"),
            }
        ],
        "counts": {str(result.get("status")): 1},
        "summary": result,
        "dry_run": False,
    }
    return str(write_ingest_log(project_root() / "data" / "ingest_log", event))


def _run(args: argparse.Namespace) -> int:
    database = Database(database_path())
    if args.command == "init":
        if args.dry_run:
            _json({"status": "dry_run", "database": str(database.path), "writes": 0})
        else:
            database.initialize()
            _json({"status": "initialized", "database": str(database.path), "schema_version": 1})
        return 0

    if args.command == "ingest":
        service = IngestService(database)
        _json(service.ingest_path(args.source, args.platform, dry_run=args.dry_run))
        return 0

    if args.command == "import-motifs":
        result = import_motifs(database, args.file, dry_run=args.dry_run)
        motif_value = result.model_dump()
        if not args.dry_run:
            motif_value["log_file"] = _log_import("import-motifs", args.file, motif_value)
        _json(motif_value)
        return 0

    if args.command == "import-atu-skeleton":
        atu_value = import_atu_skeleton(database, args.file, dry_run=args.dry_run)
        if not args.dry_run:
            atu_value["log_file"] = _log_import("import-atu-skeleton", args.file, atu_value)
        _json(atu_value)
        return 0

    if args.command == "entry":
        database.require_compatible()
        if args.entry_command == "add":
            entry_value = _read_entry(args.file)
            lint_findings = lint_entry(database, entry_value)
            errors = [finding for finding in lint_findings if finding.severity == "error"]
            if errors:
                _json(
                    {"status": "FAIL", "findings": [item.model_dump() for item in lint_findings]},
                    stream=sys.stderr,
                )
                return 1
            propp_report = _prepare_entry_morphology(entry_value)
            if not args.dry_run:
                database.add_entry(entry_value)
            add_result = {
                "status": "dry_run" if args.dry_run else "added",
                "entry_id": entry_value["entry_id"],
                "findings": [item.model_dump() for item in lint_findings],
            }
            if propp_report is not None:
                add_result["propp"] = propp_report
            _json(add_result)
            return 0
        if args.entry_command == "show":
            shown_entry = database.get_entry(args.id)
            if shown_entry is None:
                raise MythosError(f"entry not found: {args.id}")
            _json(_display_entry(shown_entry))
            return 0
        stored_entries = database.entries(args.id)
        reported_findings = [
            {"entry_id": stored_entry.get("entry_id"), **item.model_dump()}
            for stored_entry in stored_entries
            for item in lint_entry(database, stored_entry)
        ]
        status = "PASS" if not any(item["severity"] == "error" for item in reported_findings) else "FAIL"
        _json({"status": status, "entries_checked": len(stored_entries), "findings": reported_findings})
        return 0 if status == "PASS" else 1

    if args.command == "validate":
        report = validate_all(database)
        _json(report)
        return 0 if report["status"] == "PASS" else 1

    if args.command == "stats":
        database.require_compatible()
        _json(database.stats())
        return 0

    if args.command == "annotate":
        database.require_compatible()
        store = AnnotationStore(database)
        if args.kind == "propp":
            validation = store.annotate_propp(args.entry, args.values)
            _json(
                {
                    "status": "annotated",
                    "entry_id": args.entry,
                    "kind": "propp",
                    **validation.as_dict(display=True),
                }
            )
        elif args.kind == "motif":
            values = store.annotate_motifs(args.entry, args.values)
            _json(
                {
                    "status": "annotated",
                    "entry_id": args.entry,
                    "kind": "motif",
                    "values": values,
                }
            )
        else:
            values = store.annotate_atu_types(args.entry, args.values)
            _json(
                {
                    "status": "annotated",
                    "entry_id": args.entry,
                    "kind": "atu",
                    "values": values,
                }
            )
        return 0
    if args.command == "classify":
        database.require_compatible()
        classifier_result = RuleBasedAtuClassifier().classify_entry(
            database,
            args.entry,
            include_machine=args.include_machine,
        )
        _json(classifier_result)
        return 0
    if args.command == "slice":
        database.require_compatible()
        _json(build_slice_report(database, args.year, args.mode))
        return 0
    if args.command == "query":
        query_report = execute_query(database, args.query)
        if args.out == "md":
            print(render_query_markdown(query_report), end="")
        else:
            _json(query_report)
        return 0
    if args.command == "export-site":
        _json(export_site(database, args.out_dir))
        return 0
    raise MythosError(f"unsupported command: {args.command}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = _parse_args(parser, argv)
    try:
        return _run(args)
    except (MythosError, sqlite3.Error, OSError, json.JSONDecodeError) as error:
        _json({"status": "ERROR", "error": str(error)}, stream=sys.stderr)
        return 2
