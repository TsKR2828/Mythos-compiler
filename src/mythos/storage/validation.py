"""Load, meta-validate, and apply the frozen JSON Schemas."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from jsonschema import FormatChecker  # type: ignore[import-untyped]
from jsonschema.protocols import Validator  # type: ignore[import-untyped]
from jsonschema.validators import validator_for  # type: ignore[import-untyped]

from mythos.errors import SchemaValidationError
from mythos.paths import project_root

SCHEMA_FILES = (
    "source_document.schema.json",
    "text_unit.schema.json",
    "entry_narrative.schema.json",
    "entry_ritual.schema.json",
    "entry_calendar.schema.json",
    "temporal_claim.schema.json",
    "motif.schema.json",
    "query_result.schema.json",
)

_TEMPORAL_SCHEMA_ID = "https://mythos.local/schemas/temporal_claim.schema.json"


def temporal_entry_issues(entry: dict[str, Any]) -> list[tuple[str, str, str]]:
    """Return cross-field temporal issues shared by lint and the L0 write gate."""

    temporal = entry.get("temporal")
    claims = temporal.get("claims", []) if isinstance(temporal, dict) else []
    if not isinstance(claims, list):
        return []
    issues: list[tuple[str, str, str]] = []
    for index, claim in enumerate(claims):
        if not isinstance(claim, dict):
            continue
        interval = claim.get("interval")
        if not isinstance(interval, dict):
            continue
        start = interval.get("start")
        end = interval.get("end")
        if not isinstance(start, int) or not isinstance(end, int):
            continue
        if start > end:
            issues.append(
                (
                    "reversed_interval",
                    "temporal interval start must be <= end",
                    f"$.temporal.claims[{index}].interval",
                )
            )
        if (
            start == end
            and claim.get("precision") in {"day", "year"}
            and claim.get("evidence_grade") != "A"
        ):
            issues.append(
                (
                    "false_precision",
                    "exact day/year claims require evidence grade A (X-06)",
                    f"$.temporal.claims[{index}]",
                )
            )
    return issues


def _inline_external_refs(value: Any, temporal_schema: dict[str, Any]) -> Any:
    if isinstance(value, dict):
        if value.get("$ref") == _TEMPORAL_SCHEMA_ID and len(value) == 1:
            return deepcopy(temporal_schema)
        return {
            key: _inline_external_refs(item, temporal_schema)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_inline_external_refs(item, temporal_schema) for item in value]
    return value


class SchemaRegistry:
    """In-memory registry whose files are the authoritative schemas/ values."""

    def __init__(self, schema_dir: Path | None = None) -> None:
        self.schema_dir = schema_dir or project_root() / "schemas"
        self.schemas: dict[str, dict[str, Any]] = {}
        for filename in SCHEMA_FILES:
            path = self.schema_dir / filename
            schema = json.loads(path.read_text(encoding="utf-8"))
            schema_class = validator_for(schema)
            schema_class.check_schema(schema)
            self.schemas[filename] = schema
        temporal_schema = self.schemas["temporal_claim.schema.json"]
        self._resolved_schemas = {
            filename: _inline_external_refs(schema, temporal_schema)
            for filename, schema in self.schemas.items()
        }

    def meta_validate(self) -> list[str]:
        checked: list[str] = []
        for filename, schema in self.schemas.items():
            validator_for(schema).check_schema(schema)
            checked.append(filename)
        return checked

    def validate(self, value: Any, schema_name: str) -> None:
        schema = self._resolved_schemas[schema_name]
        validator_class = validator_for(schema)
        validator: Validator = validator_class(
            schema,
            format_checker=FormatChecker(),
        )
        errors = sorted(validator.iter_errors(value), key=lambda error: list(error.absolute_path))
        if not errors:
            return
        messages: list[str] = []
        for error in errors:
            location = "$"
            for part in error.absolute_path:
                location += f"[{part}]" if isinstance(part, int) else f".{part}"
            messages.append(f"{location}: {error.message}")
        raise SchemaValidationError(f"{schema_name} validation failed: " + "; ".join(messages))

    def validate_entry(self, entry: dict[str, Any]) -> None:
        entry_type = entry.get("entry_type")
        mapping = {
            "narrative": "entry_narrative.schema.json",
            "ritual": "entry_ritual.schema.json",
            "calendar_custom": "entry_calendar.schema.json",
        }
        schema_name = mapping.get(str(entry_type))
        if schema_name is None:
            raise SchemaValidationError(f"unknown entry_type: {entry_type!r}")
        self.validate(entry, schema_name)
