"""Cross-record entry lint rules that JSON Schema cannot express."""

from __future__ import annotations

import re
from typing import Any

from mythos.errors import SchemaValidationError
from mythos.models import LintFinding
from mythos.storage.database import Database
from mythos.storage.validation import temporal_entry_issues

_UNIT_REF = re.compile(
    r"^(?P<unit>unit_[0-9A-HJKMNP-TV-Z]{26})(?:#c(?P<start>[0-9]+)-(?P<end>[0-9]+))?$"
)


def _finding(code: str, message: str, path: str, **context: Any) -> LintFinding:
    return LintFinding(
        severity="error", code=code, message=message, path=path, context=context
    )


def _check_unit_ref(
    database: Database,
    value: Any,
    path: str,
    *,
    require_range: bool = False,
) -> list[LintFinding]:
    if not isinstance(value, str):
        return [_finding("invalid_unit_ref", "unit reference must be a string", path)]
    match = _UNIT_REF.fullmatch(value)
    if match is None:
        return [_finding("invalid_unit_ref", f"invalid unit reference: {value}", path)]
    if require_range and match.group("start") is None:
        return [_finding("missing_char_range", "unit reference requires #cSTART-END", path)]
    row = database.unit_record(match.group("unit"))
    if row is None:
        return [_finding("unknown_unit", f"text unit does not exist: {match.group('unit')}", path)]
    if match.group("start") is not None:
        start = int(match.group("start"))
        end = int(match.group("end"))
        text = str(row["text"])
        if start >= end or end > len(text):
            return [
                _finding(
                    "invalid_char_range",
                    f"range {start}-{end} is outside text unit length {len(text)}",
                    path,
                )
            ]
    return []


def lint_entry(database: Database, entry: dict[str, Any]) -> list[LintFinding]:
    findings: list[LintFinding] = []
    try:
        database.schemas.validate_entry(entry)
    except SchemaValidationError as error:
        findings.append(_finding("schema", str(error), "$"))

    evidence = entry.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        findings.append(_finding("missing_evidence", "entry requires at least one evidence item", "$.evidence"))
    else:
        for index, item in enumerate(evidence):
            value = item.get("unit_ref") if isinstance(item, dict) else None
            findings.extend(_check_unit_ref(database, value, f"$.evidence[{index}].unit_ref"))

    geo = entry.get("geo")
    if isinstance(geo, dict):
        if geo.get("culture_area") != entry.get("culture_area"):
            findings.append(
                _finding(
                    "geo_culture_mismatch",
                    "geo.culture_area must equal entry.culture_area",
                    "$.geo.culture_area",
                )
            )
        has_lat = geo.get("lat") is not None
        has_lon = geo.get("lon") is not None
        if has_lat != has_lon:
            findings.append(
                _finding("partial_coordinates", "lat and lon must be supplied together", "$.geo")
            )
        if has_lat and (not isinstance(evidence, list) or not evidence):
            findings.append(
                _finding("coordinates_without_evidence", "coordinates require entry evidence", "$.geo")
            )

    for code, message, path in temporal_entry_issues(entry):
        findings.append(_finding(code, message, path))

    temporal = entry.get("temporal")
    claims = temporal.get("claims", []) if isinstance(temporal, dict) else []
    if isinstance(claims, list):
        for index, claim in enumerate(claims):
            if not isinstance(claim, dict):
                continue
            basis = claim.get("basis")
            if isinstance(basis, str) and basis.startswith("unit_"):
                findings.extend(
                    _check_unit_ref(database, basis, f"$.temporal.claims[{index}].basis")
                )

    relations = entry.get("relations")
    if isinstance(relations, list):
        for relation_index, relation in enumerate(relations):
            if not isinstance(relation, dict) or relation.get("auto") is True:
                continue
            relation_evidence = relation.get("evidence", [])
            if isinstance(relation_evidence, list):
                for evidence_index, value in enumerate(relation_evidence):
                    findings.extend(
                        _check_unit_ref(
                            database,
                            value,
                            f"$.relations[{relation_index}].evidence[{evidence_index}]",
                        )
                    )

    if entry.get("entry_type") == "ritual":
        procedure = entry.get("procedure")
        if not isinstance(procedure, list) or not procedure:
            findings.append(
                _finding(
                    "missing_procedure", "ritual procedure requires at least one step", "$.procedure"
                )
            )
        else:
            observed_steps: list[Any] = []
            for index, step in enumerate(procedure):
                if not isinstance(step, dict):
                    continue
                observed_steps.append(step.get("step"))
                findings.extend(
                    _check_unit_ref(
                        database,
                        step.get("evidence_ref"),
                        f"$.procedure[{index}].evidence_ref",
                        require_range=True,
                    )
                )
            expected_steps = list(range(1, len(procedure) + 1))
            if observed_steps != expected_steps:
                findings.append(
                    _finding(
                        "procedure_order",
                        f"procedure steps must be exactly {expected_steps}",
                        "$.procedure",
                        observed=observed_steps,
                    )
                )
    return findings
