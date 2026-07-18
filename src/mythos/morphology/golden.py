"""Deterministic AFT golden-corpus builder with licensing isolation (§7.4)."""

from __future__ import annotations

import csv
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from mythos.errors import GoldenChecksumError, MorphologyError, SourceFormatError
from mythos.jsonutil import atomic_write_text, canonical_json, sha256_file
from mythos.paths import project_root


REGISTERED_AFT_SHA256: Final = "5214f213b2ef99dded16fcd4f5fca9b1e2c0675aff99ea475b1839c21f441ba1"
AFT_COLUMNS: Final = (
    "atu_id",
    "tale_title",
    "provenance",
    "notes",
    "source",
    "text",
    "data_source",
    "date_obtained",
)
ATU_ID_PATTERN: Final = re.compile(r"^[0-9]+[A-Z]?\*?$")
MIN_TEXT_CHARS: Final = 300
EXPECTED_SOURCE_ROWS: Final = 1518
EXPECTED_ELIGIBLE_ROWS: Final = 1492
EXPECTED_EXCLUDED_ROWS: Final = 26
EXPECTED_DISTINCT_TYPES: Final = 182
FIXTURE_NAME: Final = "aft_golden.jsonl"
MANIFEST_NAME: Final = "aft_manifest.json"
SENTENCE_SPLIT_PATTERN: Final = re.compile(r"(?<=[.!?])\s+")
CONTAMINATION_PATTERN: Final = re.compile(
    r"(aarne|uther|thompson|type\s+[0-9]+[A-Za-z]?\*?)", re.IGNORECASE
)


@dataclass(frozen=True)
class GoldenCorpus:
    source_path: Path
    fixtures: tuple[dict[str, Any], ...]
    excluded: tuple[dict[str, Any], ...]

    @property
    def fixture_text(self) -> str:
        return "".join(f"{canonical_json(fixture)}\n" for fixture in self.fixtures)

    def manifest(self) -> dict[str, Any]:
        fixture_bytes = self.fixture_text.encode("utf-8")
        return {
            "version": "2.0",
            "spec_reference": "mythos-compiler-spec-v1.4.md §7.4",
            "source_file": "input/golden_source/aft.csv",
            "source_sha256": REGISTERED_AFT_SHA256,
            "license": "CC BY-NC-SA 4.0",
            "eligibility": {
                "atu_id_pattern": ATU_ID_PATTERN.pattern,
                "minimum_trimmed_text_characters": MIN_TEXT_CHARS,
                "evaluated_on": "raw_text_before_cleaning",
            },
            "cleaning": {
                "applied_after_selection": True,
                "sentence_split_pattern": SENTENCE_SPLIT_PATTERN.pattern,
                "removed_sentence_pattern": CONTAMINATION_PATTERN.pattern,
                "case_insensitive": True,
            },
            "counts": {
                "source_rows": EXPECTED_SOURCE_ROWS,
                "eligible_rows": len(self.fixtures),
                "excluded_rows": len(self.excluded),
                "distinct_atu_types": len(
                    {str(fixture["atu_id"]) for fixture in self.fixtures}
                ),
            },
            "fixture_file": FIXTURE_NAME,
            "fixture_sha256": hashlib.sha256(fixture_bytes).hexdigest(),
            "excluded": list(self.excluded),
        }


def _row_reasons(atu_id: str, text: str) -> list[str]:
    reasons: list[str] = []
    if not atu_id or ATU_ID_PATTERN.fullmatch(atu_id) is None:
        reasons.append("invalid_atu_id")
    if len(text.strip()) < MIN_TEXT_CHARS:
        reasons.append("short_text")
    return reasons


def clean_fixture_text(text: str) -> str:
    """Remove ATU-index citation sentences after raw-text eligibility is fixed."""

    sentences = SENTENCE_SPLIT_PATTERN.split(text)
    return " ".join(
        sentence for sentence in sentences if CONTAMINATION_PATTERN.search(sentence) is None
    )


def read_golden_source(path: Path) -> GoldenCorpus:
    checksum = sha256_file(path)
    if checksum != REGISTERED_AFT_SHA256:
        raise GoldenChecksumError(
            f"AFT checksum {checksum} != registered {REGISTERED_AFT_SHA256}"
        )
    fixtures: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != AFT_COLUMNS:
            raise SourceFormatError(
                f"unexpected AFT columns: {reader.fieldnames!r}; expected {list(AFT_COLUMNS)!r}"
            )
        for source_row, raw_row in enumerate(reader, start=2):
            if None in raw_row or any(raw_row[column] is None for column in AFT_COLUMNS):
                raise SourceFormatError(f"malformed AFT CSV row {source_row}")
            row = {column: str(raw_row[column]) for column in AFT_COLUMNS}
            atu_id = row["atu_id"].strip()
            reasons = _row_reasons(atu_id, row["text"])
            if reasons:
                excluded.append(
                    {"source_row": source_row, "atu_id": atu_id, "reasons": reasons}
                )
                continue
            row["atu_id"] = atu_id
            row["text"] = clean_fixture_text(row["text"])
            fixtures.append({"source_row": source_row, **row})
    _assert_expected_counts(fixtures, excluded)
    return GoldenCorpus(path.resolve(), tuple(fixtures), tuple(excluded))


def _assert_expected_counts(
    fixtures: list[dict[str, Any]], excluded: list[dict[str, Any]]
) -> None:
    source_rows = len(fixtures) + len(excluded)
    distinct_types = len({str(fixture["atu_id"]) for fixture in fixtures})
    observed = (source_rows, len(fixtures), len(excluded), distinct_types)
    expected = (
        EXPECTED_SOURCE_ROWS,
        EXPECTED_ELIGIBLE_ROWS,
        EXPECTED_EXCLUDED_ROWS,
        EXPECTED_DISTINCT_TYPES,
    )
    if observed != expected:
        raise SourceFormatError(
            "AFT golden conservation failed: "
            f"observed source/eligible/excluded/types={observed}, expected={expected}"
        )


def build_golden_corpus(
    source: Path | None = None,
    output_dir: Path | None = None,
    *,
    check: bool = False,
) -> dict[str, Any]:
    root = project_root()
    source_path = source or root / "input" / "golden_source" / "aft.csv"
    target_dir = output_dir or root / "tests" / "golden"
    corpus = read_golden_source(source_path)
    fixture_text = corpus.fixture_text
    manifest_text = json.dumps(
        corpus.manifest(), ensure_ascii=False, indent=2, sort_keys=True
    ) + "\n"
    targets = {
        target_dir / FIXTURE_NAME: fixture_text,
        target_dir / MANIFEST_NAME: manifest_text,
    }
    if check:
        for path, expected_text in targets.items():
            if not path.is_file() or path.read_text(encoding="utf-8") != expected_text:
                raise MorphologyError(f"generated golden artifact is stale: {path}")
        status = "verified"
    else:
        for path, text in targets.items():
            atomic_write_text(path, text)
        status = "built"
    manifest = corpus.manifest()
    return {
        "status": status,
        "source_sha256": manifest["source_sha256"],
        "fixture_sha256": manifest["fixture_sha256"],
        **manifest["counts"],
        "output_dir": str(target_dir.resolve()),
    }


def load_golden_fixtures(path: Path | None = None) -> list[dict[str, Any]]:
    root = project_root()
    fixture_path = path or root / "tests" / "golden" / FIXTURE_NAME
    fixtures: list[dict[str, Any]] = []
    with fixture_path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            try:
                value = json.loads(line)
            except json.JSONDecodeError as error:
                raise MorphologyError(
                    f"invalid golden fixture JSON at line {line_number}: {error}"
                ) from error
            if not isinstance(value, dict):
                raise MorphologyError(f"golden fixture line {line_number} is not an object")
            missing = set(AFT_COLUMNS).difference(value)
            if missing:
                raise MorphologyError(
                    f"golden fixture line {line_number} lacks fields: {sorted(missing)}"
                )
            fixtures.append(value)
    if len(fixtures) != EXPECTED_ELIGIBLE_ROWS:
        raise MorphologyError(
            f"golden fixture count {len(fixtures)} != {EXPECTED_ELIGIBLE_ROWS}"
        )
    return fixtures
