"""Temporal SLICE evaluation, culture grouping, coverage, and Markdown rendering."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from typing import Any, Literal, cast

from mythos.errors import MythosError
from mythos.jsonutil import iso_now
from mythos.spacetime.intervals import Interval, contains
from mythos.storage.database import Database

SliceMode = Literal["attested", "extant"]
_MODE_CLAIM = {
    "attested": "earliest_attestation",
    "extant": "tradition_active",
}
_ENTRY_TYPES = ("narrative", "ritual", "calendar_custom")
_GRADES = ("A", "B", "C", "D")


def _mode(value: str) -> SliceMode:
    if value not in _MODE_CLAIM:
        raise MythosError(f"unknown slice mode: {value}")
    return cast(SliceMode, value)


def _claims(entry: dict[str, Any], kind: str) -> list[dict[str, Any]]:
    temporal = entry.get("temporal")
    values = temporal.get("claims", []) if isinstance(temporal, dict) else []
    if not isinstance(values, list):
        return []
    return [
        claim
        for claim in values
        if isinstance(claim, dict) and claim.get("claim_kind") == kind
    ]


def matches_as_of(entry: dict[str, Any], year: int, mode: SliceMode) -> bool:
    """Apply the exact §8.2 predicate to one entry."""

    claims = _claims(entry, _MODE_CLAIM[mode])
    if mode == "attested":
        return any(
            isinstance(claim.get("interval"), dict)
            and isinstance(claim["interval"].get("end"), int)
            and claim["interval"]["end"] <= year
            for claim in claims
        )
    point = Interval(year, year)
    return any(
        isinstance(claim.get("interval"), dict)
        and contains(Interval.from_mapping(claim["interval"]), point)
        for claim in claims
    )


def as_of(
    entries: Iterable[dict[str, Any]], year: int, mode: SliceMode
) -> list[dict[str, Any]]:
    """Return entries satisfying §8.2 in stable entry-id order."""

    return sorted(
        (entry for entry in entries if matches_as_of(entry, year, mode)),
        key=lambda entry: str(entry.get("entry_id", "")),
    )


def _grade_counts(entry: dict[str, Any]) -> dict[str, int]:
    temporal = entry.get("temporal")
    claims = temporal.get("claims", []) if isinstance(temporal, dict) else []
    counts = Counter(
        str(claim.get("evidence_grade"))
        for claim in claims
        if isinstance(claim, dict) and claim.get("evidence_grade") in _GRADES
    )
    return {grade: counts[grade] for grade in _GRADES}


def _result_entry(entry: dict[str, Any]) -> dict[str, Any]:
    return {
        "entry_id": entry["entry_id"],
        "title": entry["title"],
        "entry_type": entry["entry_type"],
        "evidence_grade_counts": _grade_counts(entry),
    }


def build_slice_report(database: Database, year: int, mode: str) -> dict[str, Any]:
    """Build a JSON report with every indexed culture and every exclusion named."""

    checked_mode = _mode(mode)
    culture_index = database.culture_index()
    all_entries = [entry for entries in culture_index.values() for entry in entries]
    included = as_of(all_entries, year, checked_mode)
    included_ids = {str(entry["entry_id"]) for entry in included}
    required_claim = _MODE_CLAIM[checked_mode]

    exclusions: list[dict[str, Any]] = []
    results: list[dict[str, Any]] = []
    by_culture: dict[str, dict[str, Any]] = {}
    for culture_area, entries in culture_index.items():
        grouped: dict[str, list[dict[str, Any]]] = {name: [] for name in _ENTRY_TYPES}
        culture_exclusions: list[dict[str, Any]] = []
        for entry in entries:
            entry_id = str(entry["entry_id"])
            if entry_id in included_ids:
                grouped[str(entry["entry_type"])].append(_result_entry(entry))
                continue
            reason = "missing_claim" if not _claims(entry, required_claim) else "interval_unsatisfied"
            exclusion = {
                "entry_id": entry_id,
                "culture_area": culture_area,
                "reason": reason,
                "required_claim": required_claim,
            }
            exclusions.append(exclusion)
            culture_exclusions.append(exclusion)
        entry_count = sum(len(values) for values in grouped.values())
        results.append(
            {
                "culture_area": culture_area,
                "entry_count": entry_count,
                "entries_by_type": grouped,
            }
        )
        by_culture[culture_area] = {
            "total_entries": len(entries),
            "included_entries": entry_count,
            "excluded_entries": len(culture_exclusions),
            "missing_claim": sum(item["reason"] == "missing_claim" for item in culture_exclusions),
            "interval_unsatisfied": sum(
                item["reason"] == "interval_unsatisfied" for item in culture_exclusions
            ),
            "excluded": culture_exclusions,
        }

    report: dict[str, Any] = {
        "query": f"SLICE year={year} mode={checked_mode}",
        "query_type": "SLICE",
        "generated_at": iso_now(),
        "year": year,
        "mode": checked_mode,
        "results": results,
        "coverage": {
            "total_entries": len(all_entries),
            "included_entries": len(included),
            "excluded_entries": len(exclusions),
            "missing_claim": sum(item["reason"] == "missing_claim" for item in exclusions),
            "interval_unsatisfied": sum(
                item["reason"] == "interval_unsatisfied" for item in exclusions
            ),
            "excluded": exclusions,
            "by_culture": by_culture,
        },
        "attributions": [],
    }
    report["markdown"] = render_slice_markdown(report)
    return report


def _display_year(year: int) -> str:
    if year <= 0:
        return f"{1 - year} BCE"
    return f"{year} CE"


def render_slice_markdown(report: dict[str, Any]) -> str:
    """Render the JSON report into a stable human-readable Markdown report."""

    lines = [
        f"# Mythos SLICE: {_display_year(int(report['year']))}",
        "",
        f"- Mode: `{report['mode']}`",
        f"- Query: `{report['query']}`",
        f"- Generated: {report['generated_at']}",
    ]
    for culture in report["results"]:
        lines.extend(["", f"## {culture['culture_area']}", ""])
        if culture["entry_count"] == 0:
            lines.append("No entries matched this slice.")
        for entry_type in _ENTRY_TYPES:
            entries = culture["entries_by_type"][entry_type]
            if not entries:
                continue
            lines.extend(["", f"### {entry_type}", ""])
            for entry in entries:
                grades = ", ".join(
                    f"{grade}={count}"
                    for grade, count in entry["evidence_grade_counts"].items()
                )
                lines.append(
                    f"- `{entry['entry_id']}` — {entry['title']} (evidence grades: {grades})"
                )

    coverage = report["coverage"]
    lines.extend(
        [
            "",
            "## Coverage",
            "",
            (
                f"Included {coverage['included_entries']} of {coverage['total_entries']} entries; "
                f"excluded {coverage['excluded_entries']} "
                f"(missing claim: {coverage['missing_claim']}; "
                f"interval unsatisfied: {coverage['interval_unsatisfied']})."
            ),
        ]
    )
    for item in coverage["excluded"]:
        lines.append(
            f"- `{item['entry_id']}` ({item['culture_area']}): `{item['reason']}` "
            f"for `{item['required_claim']}`"
        )
    return "\n".join(lines) + "\n"
