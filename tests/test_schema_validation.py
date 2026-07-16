from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema.validators import validator_for

from mythos.errors import SchemaValidationError
from mythos.ids import stable_id
from mythos.storage import SchemaRegistry
from tests.helpers import valid_narrative


def test_all_eight_schemas_meta_validate(schemas: SchemaRegistry) -> None:
    checked = schemas.meta_validate()
    assert len(checked) == 8
    assert checked == list(schemas.schemas)


def test_schema_files_are_draft_2020_12(project_path: Path) -> None:
    for path in sorted((project_path / "schemas").glob("*.schema.json")):
        schema = json.loads(path.read_text(encoding="utf-8"))
        validator_for(schema).check_schema(schema)
        assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"


def test_external_temporal_reference_resolves(schemas: SchemaRegistry) -> None:
    entry = valid_narrative(stable_id("unit", "schema unit"))
    entry["temporal"]["claims"] = [
        {
            "claim_kind": "composition",
            "interval": {"start": -320, "end": -280},
            "precision": "decade",
            "evidence_grade": "B",
            "basis": "published bibliography",
            "note": "",
        }
    ]
    schemas.validate_entry(entry)


def test_translation_requires_visible_translator_and_year(schemas: SchemaRegistry) -> None:
    document = {
        "doc_id": stable_id("doc", "translation"),
        "title": "Translation",
        "title_original": None,
        "authors": [],
        "doc_role": "translation",
        "lang": "en",
        "translation_of": stable_id("doc", "original"),
        "translator": None,
        "translation_year": None,
        "base_text_note": None,
        "provenance_platform": "manual",
        "provenance_url": "",
        "license": "public_domain",
        "license_note": "",
        "ingested_at": "2026-07-16T00:00:00+08:00",
        "checksum_sha256": "a" * 64,
    }
    with pytest.raises(SchemaValidationError):
        schemas.validate(document, "source_document.schema.json")
    document["translator"] = "unknown"
    document["translation_year"] = "unknown"
    schemas.validate(document, "source_document.schema.json")


def test_open_temporal_endpoint_requires_millennium(schemas: SchemaRegistry) -> None:
    claim = {
        "claim_kind": "tradition_active",
        "interval": {"start": None, "end": 100},
        "precision": "century",
        "evidence_grade": "D",
        "basis": "bibliography",
        "note": "",
    }
    with pytest.raises(SchemaValidationError):
        schemas.validate(claim, "temporal_claim.schema.json")

