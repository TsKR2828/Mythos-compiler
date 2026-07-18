from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from mythos.errors import GoldenChecksumError
from mythos.jsonutil import sha256_file
from mythos.morphology.baseline import build_atu_baseline
from mythos.morphology.golden import (
    ATU_ID_PATTERN,
    CONTAMINATION_PATTERN,
    EXPECTED_DISTINCT_TYPES,
    EXPECTED_ELIGIBLE_ROWS,
    EXPECTED_EXCLUDED_ROWS,
    EXPECTED_SOURCE_ROWS,
    FIXTURE_NAME,
    MANIFEST_NAME,
    REGISTERED_AFT_SHA256,
    build_golden_corpus,
    clean_fixture_text,
    load_golden_fixtures,
    read_golden_source,
)
from mythos.storage import Database


def test_golden_builder_checksum_counts_provenance_and_conservation(
    project_path: Path, database: Database
) -> None:
    before = database.stats()
    result = build_golden_corpus(check=True)
    fixtures = load_golden_fixtures()
    manifest_path = project_path / "tests" / "golden" / MANIFEST_NAME
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert result["status"] == "verified"
    assert result["source_sha256"] == REGISTERED_AFT_SHA256
    assert result["source_rows"] == EXPECTED_SOURCE_ROWS
    assert result["eligible_rows"] == EXPECTED_ELIGIBLE_ROWS
    assert result["excluded_rows"] == EXPECTED_EXCLUDED_ROWS
    assert result["eligible_rows"] + result["excluded_rows"] == result["source_rows"]
    assert result["distinct_atu_types"] == EXPECTED_DISTINCT_TYPES
    assert len(fixtures) == EXPECTED_ELIGIBLE_ROWS
    assert len({fixture["atu_id"] for fixture in fixtures}) == EXPECTED_DISTINCT_TYPES
    assert all(ATU_ID_PATTERN.fullmatch(str(fixture["atu_id"])) for fixture in fixtures)
    assert all(len(str(fixture["text"]).strip()) >= 300 for fixture in fixtures)
    assert all("source" in fixture and "provenance" in fixture for fixture in fixtures)
    assert all(item["reasons"] == ["short_text"] for item in manifest["excluded"])
    assert manifest["version"] == "2.0"
    assert manifest["eligibility"]["evaluated_on"] == "raw_text_before_cleaning"
    assert manifest["cleaning"]["applied_after_selection"] is True
    assert not any(
        CONTAMINATION_PATTERN.search(str(fixture["text"])) for fixture in fixtures
    )
    fixture_path = project_path / "tests" / "golden" / FIXTURE_NAME
    assert manifest["fixture_sha256"] == "832e29deca354f5fb93a641114fdad99b35c04f0c7c33b2eb38c08de24a6e62b"
    assert sha256_file(fixture_path) == manifest["fixture_sha256"]
    assert database.stats() == before


def test_golden_checksum_gate_aborts_before_parsing(
    project_path: Path, tmp_path: Path
) -> None:
    source = project_path / "input" / "golden_source" / "aft.csv"
    altered = tmp_path / "aft.csv"
    shutil.copyfile(source, altered)
    with altered.open("ab") as stream:
        stream.write(b"\n")
    with pytest.raises(GoldenChecksumError, match="registered"):
        read_golden_source(altered)


def test_golden_cleaning_removes_whole_contaminated_sentences_only() -> None:
    raw = (
        "The tale itself remains intact. "
        "See Aarne and Thompson, Type 300. "
        "Its final narrative sentence remains too!"
    )
    assert clean_fixture_text(raw) == (
        "The tale itself remains intact. Its final narrative sentence remains too!"
    )


def test_baseline_report_and_rules_are_byte_reproducible(project_path: Path) -> None:
    result = build_atu_baseline(check=True)
    report = (project_path / "reports" / "atu_baseline.md").read_text(encoding="utf-8")
    assert result["status"] == "verified"
    assert result["grid_combinations"] == 108
    assert result["examples"] == EXPECTED_ELIGIBLE_ROWS
    assert result["top1_correct"] == 1248
    assert result["top3_correct"] == 1360
    assert result["top3_accuracy"] == pytest.approx(0.91152815)
    assert result["unclassified"] == 0
    assert "in-sample / resubstitution baseline" in report
    assert "v1 (uncleaned) 基準" in report
    assert "1,358 / 1,492" in report
    assert "v2 baseline 結果" in report
    assert "1,360 / 1,492" in report
