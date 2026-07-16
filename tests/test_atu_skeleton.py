from __future__ import annotations

import json
from pathlib import Path

import pytest

from mythos.corpus.importers.atu_skeleton import import_atu_skeleton
from mythos.errors import SourceFormatError
from mythos.storage import Database


def test_atu_skeleton_keeps_number_category_and_empty_summary_only(
    database: Database, tmp_path: Path
) -> None:
    source = tmp_path / "atu.json"
    source.write_text(
        json.dumps(
            [
                {"type": "300", "category": "Tales of Magic", "motifs": ["A1"]},
                {"atu_type": "ATU 425C", "category": "Tales of Magic", "summary": ""},
            ]
        ),
        encoding="utf-8",
    )
    first = import_atu_skeleton(database, source)
    second = import_atu_skeleton(database, source)
    assert first["status"] == "imported"
    assert second["status"] == "skipped"
    with database.connection() as connection:
        rows = connection.execute(
            "SELECT atu_type, category, summary FROM atu_types ORDER BY atu_type"
        ).fetchall()
    assert [(row[0], row[1], row[2]) for row in rows] == [
        ("ATU 300", "Tales of Magic", ""),
        ("ATU 425C", "Tales of Magic", ""),
    ]


def test_atu_description_text_is_refused(database: Database, tmp_path: Path) -> None:
    source = tmp_path / "copyrighted.json"
    source.write_text(
        json.dumps([{"type": "300", "category": "Tales of Magic", "description": "copied"}]),
        encoding="utf-8",
    )
    with pytest.raises(SourceFormatError):
        import_atu_skeleton(database, source)


def test_atu_csv_and_dry_run_support_delimited_motifs(
    database: Database, tmp_path: Path
) -> None:
    source = tmp_path / "atu.csv"
    source.write_text(
        'atu_type,category,summary,motifs\n500,Animal Tales,,"A1; B2"\n',
        encoding="utf-8",
    )
    result = import_atu_skeleton(database, source, dry_run=True)
    assert result["status"] == "dry_run"
    assert result["types"] == 1
    assert database.stats()["atu_types"] == 0


@pytest.mark.parametrize(
    "value",
    [
        [{"type": "bad", "category": "x"}],
        [{"type": "1", "category": ""}],
        [{"type": "1", "category": "x", "motifs": 12}],
        [{"type": "1", "category": "x", "motifs": ["bad"]}],
        [{"type": "1", "category": "x"}, {"type": "1", "category": "x"}],
        {"types": "bad"},
    ],
)
def test_invalid_atu_skeleton_shapes_are_refused(
    database: Database, tmp_path: Path, value: object
) -> None:
    source = tmp_path / "invalid.json"
    source.write_text(json.dumps(value), encoding="utf-8")
    with pytest.raises(SourceFormatError):
        import_atu_skeleton(database, source)


def test_atu_unknown_file_extension_is_refused(database: Database, tmp_path: Path) -> None:
    source = tmp_path / "atu.txt"
    source.write_text("x", encoding="utf-8")
    with pytest.raises(SourceFormatError, match="must be .json or .csv"):
        import_atu_skeleton(database, source)
