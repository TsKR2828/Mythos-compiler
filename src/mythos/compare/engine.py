"""Execution and rendering for the four frozen L4 query verbs."""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from mythos.compare.dsl import (
    CompareQuery,
    FindQuery,
    Query,
    SliceQuery,
    TraceQuery,
    parse_query,
)
from mythos.errors import MythosError
from mythos.jsonutil import iso_now
from mythos.spacetime.slice import build_slice_report
from mythos.storage.database import Database


def _entry_summary(entry: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "entry_id": entry["entry_id"],
        "title": entry["title"],
        "entry_type": entry["entry_type"],
        "culture_area": entry["culture_area"],
    }


def _field_matches(entry: Mapping[str, Any], field: str, value: str) -> bool:
    actual = entry.get(field)
    if isinstance(actual, list):
        return value in actual
    return isinstance(actual, str) and actual == value


def _require_known_field(entries: Sequence[Mapping[str, Any]], field: str, context: str) -> None:
    if not any(field in entry for entry in entries):
        raise MythosError(f"unknown {context} field: {field}")


def _annotation_values(entry: Mapping[str, Any], target: str) -> tuple[str, ...]:
    field = "motifs" if target == "motif" else "atu_types"
    value = entry.get(field)
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return tuple(dict.fromkeys(value))
    layers = entry.get("annotation_layers")
    human = layers.get("human") if isinstance(layers, dict) else None
    value = human.get(field) if isinstance(human, dict) else None
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return tuple(dict.fromkeys(value))
    return ()


def _motif_map(database: Database) -> dict[str, dict[str, Any]]:
    return {str(motif["motif_code"]): motif for motif in database.motifs()}


def _motif_display_label(motif: Mapping[str, Any]) -> str:
    """Return the Motif-Index heading before its following explanatory sentence."""

    raw_label = str(motif["label"])
    heading = raw_label.partition(".")[0].strip()
    return heading or raw_label


def _entry_attributions(database: Database, entries: Iterable[Mapping[str, Any]]) -> list[str]:
    documents = {
        str(document["doc_id"]): document for document in database.source_documents()
    }
    document_ids: set[str] = set()
    for entry in entries:
        evidence = entry.get("evidence")
        if not isinstance(evidence, list):
            continue
        for item in evidence:
            if not isinstance(item, dict) or not isinstance(item.get("unit_ref"), str):
                continue
            record = database.unit_record(item["unit_ref"].split("#", 1)[0])
            if record is not None:
                document_ids.add(str(record["doc_id"]))
    attributions: list[str] = []
    for document_id in sorted(document_ids):
        document = documents.get(document_id)
        if document is None:
            continue
        title = str(document.get("title") or document_id)
        license_name = str(document.get("license") or "license not recorded")
        attributions.append(f"{title} ({license_name})")
    return attributions


def _envelope(
    source: str,
    query_type: str,
    results: list[dict[str, Any]],
    coverage: dict[str, Any],
    attributions: list[str],
) -> dict[str, Any]:
    return {
        "query": source,
        "query_type": query_type,
        "generated_at": iso_now(),
        "results": results,
        "coverage": coverage,
        "attributions": list(dict.fromkeys(attributions)),
    }


def _execute_find(database: Database, source: str, query: FindQuery) -> dict[str, Any]:
    eligible = [
        entry for entry in database.entries() if entry.get("entry_type") == query.entry_type
    ]
    for condition in query.conditions:
        _require_known_field(eligible, condition.field, "FIND")
    matched = [
        entry
        for entry in eligible
        if all(
            _field_matches(entry, condition.field, condition.value)
            for condition in query.conditions
        )
    ]
    results = [_entry_summary(entry) for entry in matched]
    coverage = {
        "entry_type": query.entry_type,
        "eligible_entries": len(eligible),
        "matched_entries": len(matched),
        "excluded_entries": len(eligible) - len(matched),
        "across_cultures": query.across_cultures,
        "cultures_considered": sorted(
            {str(entry["culture_area"]) for entry in eligible}
        ),
    }
    return _envelope(
        source,
        "FIND",
        results,
        coverage,
        _entry_attributions(database, matched),
    )


def _group_entries(entries: Iterable[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for entry in entries:
        grouped[str(entry["culture_area"])].append(entry)
    return dict(sorted(grouped.items()))


def _execute_compare(
    database: Database, source: str, query: CompareQuery
) -> dict[str, Any]:
    entries = database.entries()
    attributions: list[str]
    if query.target == "motif":
        assert query.motif_code is not None
        motif = _motif_map(database).get(query.motif_code)
        if motif is None:
            raise MythosError(f"motif not found in motif_index: {query.motif_code}")
        eligible = [entry for entry in entries if entry.get("entry_type") == "narrative"]
        matched = [
            entry
            for entry in eligible
            if query.motif_code in _annotation_values(entry, "motif")
        ]
        grouped = _group_entries(matched)
        label = _motif_display_label(motif)
        results = [
            {
                "target": "motif",
                "motif_code": query.motif_code,
                "label": label,
                "culture_area": culture,
                "count": len(culture_entries),
                "entries": [_entry_summary(entry) for entry in culture_entries],
            }
            for culture, culture_entries in grouped.items()
        ]
        attributions = _entry_attributions(database, matched)
        source_edition = motif.get("source_edition")
        if isinstance(source_edition, str) and source_edition:
            attributions.append(source_edition)
        target_description: dict[str, Any] = {
            "kind": "motif",
            "motif_code": query.motif_code,
            "label": label,
        }
    else:
        assert query.feature is not None
        eligible = [entry for entry in entries if entry.get("entry_type") == "ritual"]
        _require_known_field(eligible, query.feature.field, "ritual_feature")
        matched = [
            entry
            for entry in eligible
            if _field_matches(entry, query.feature.field, query.feature.value)
        ]
        grouped = _group_entries(matched)
        results = [
            {
                "target": "ritual_feature",
                "field": query.feature.field,
                "value": query.feature.value,
                "culture_area": culture,
                "count": len(culture_entries),
                "entries": [_entry_summary(entry) for entry in culture_entries],
            }
            for culture, culture_entries in grouped.items()
        ]
        attributions = _entry_attributions(database, matched)
        target_description = {
            "kind": "ritual_feature",
            "field": query.feature.field,
            "value": query.feature.value,
        }
    coverage = {
        "target": target_description,
        "eligible_entries": len(eligible),
        "matched_entries": len(matched),
        "excluded_entries": len(eligible) - len(matched),
        "cultures_with_matches": len(grouped),
    }
    return _envelope(source, "COMPARE", results, coverage, attributions)


def _execute_slice(database: Database, source: str, query: SliceQuery) -> dict[str, Any]:
    slice_report = build_slice_report(database, query.year, query.mode)
    coverage = dict(slice_report["coverage"])
    if query.show is not None:
        coverage["requested_block"] = query.show
    return _envelope(
        source,
        "SLICE",
        list(slice_report["results"]),
        coverage,
        _entry_attributions(database, database.entries()),
    )


def _execute_trace(database: Database, source: str, query: TraceQuery) -> dict[str, Any]:
    origin = database.get_entry(query.entry_id)
    if origin is None:
        raise MythosError(f"entry not found: {query.entry_id}")
    identifiers = _annotation_values(origin, query.target)
    all_entries = database.entries()
    motifs = _motif_map(database) if query.target == "motif" else {}
    results: list[dict[str, Any]] = []
    attributed_entries: dict[str, dict[str, Any]] = {}
    for identifier in identifiers:
        matches = [
            entry
            for entry in all_entries
            if identifier in _annotation_values(entry, query.target)
        ]
        for entry in matches:
            attributed_entries[str(entry["entry_id"])] = entry
        grouped = _group_entries(matches)
        result: dict[str, Any] = {
            "target": query.target,
            "identifier": identifier,
            "entry_count": len(matches),
            "distribution": [
                {
                    "culture_area": culture,
                    "count": len(culture_entries),
                    "entries": [_entry_summary(entry) for entry in culture_entries],
                }
                for culture, culture_entries in grouped.items()
            ],
        }
        motif = motifs.get(identifier)
        if motif is not None:
            result["label"] = _motif_display_label(motif)
        results.append(result)
    attributions = _entry_attributions(database, attributed_entries.values())
    for identifier in identifiers:
        motif = motifs.get(identifier)
        source_edition = motif.get("source_edition") if motif is not None else None
        if isinstance(source_edition, str) and source_edition:
            attributions.append(source_edition)
    coverage = {
        "origin_entry_id": query.entry_id,
        "target": query.target,
        "identifiers_traced": len(identifiers),
        "matched_entries": len(attributed_entries),
        "total_entries": len(all_entries),
    }
    return _envelope(source, "TRACE", results, coverage, attributions)


def execute_query(database: Database, source: str) -> dict[str, Any]:
    """Parse, execute, and frozen-schema validate one L4 query."""

    query: Query = parse_query(source)
    database.require_compatible()
    if isinstance(query, FindQuery):
        report = _execute_find(database, source, query)
    elif isinstance(query, CompareQuery):
        report = _execute_compare(database, source, query)
    elif isinstance(query, SliceQuery):
        report = _execute_slice(database, source, query)
    else:
        report = _execute_trace(database, source, query)
    database.schemas.validate(report, "query_result.schema.json")
    return report


def render_query_markdown(report: Mapping[str, Any]) -> str:
    """Render the schema envelope with the four mandatory provenance headers."""

    attributions = report.get("attributions")
    if isinstance(attributions, list) and attributions:
        source_note = "; ".join(str(item) for item in attributions)
    else:
        source_note = "Stored Mythos corpus records and their entry-level evidence."
    lines = [
        f"# Mythos {report['query_type']} query",
        "",
        f"- Source note: {source_note}",
        f"- Generated: {report['generated_at']}",
        f"- Original query: `{report['query']}`",
        "",
        "## Results",
        "",
    ]
    results = report.get("results")
    if not isinstance(results, list) or not results:
        lines.append("No results.")
    else:
        for result in results:
            lines.append(f"- `{json.dumps(result, ensure_ascii=False, sort_keys=True)}`")
    lines.extend(
        [
            "",
            "## Coverage",
            "",
            f"`{json.dumps(report['coverage'], ensure_ascii=False, sort_keys=True)}`",
        ]
    )
    return "\n".join(lines) + "\n"
