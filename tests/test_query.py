from __future__ import annotations

from typing import Any

import pytest

from mythos.compare import (
    CompareQuery,
    FindQuery,
    SliceQuery,
    TraceQuery,
    execute_query,
    parse_query,
    render_query_markdown,
)
from mythos.errors import MythosError, QuerySyntaxError
from mythos.jsonutil import canonical_json
from mythos.morphology import AnnotationStore
from mythos.spacetime.seed import build_seed
from mythos.storage import Database


_SEED02 = "ent_01SEED02000000000000000000"
_SEED04 = "ent_01SEED04000000000000000000"
_SEED05 = "ent_01SEED05000000000000000000"


def _add_deluge_motif(database: Database) -> None:
    motif: dict[str, Any] = {
        "motif_code": "A1010",
        "chapter": "A",
        "label": "Deluge. Inundation of whole world or section.",
        "parent": "A",
        "depth": 1,
        "source_edition": "Thompson 1955-58 (public domain US)",
        "section_path": ["Creation"],
        "biblio_raw": "",
        "implied": False,
        "source_row": 2,
    }
    database.schemas.validate(motif, "motif.schema.json")
    with database.connection() as connection:
        connection.execute(
            """INSERT INTO motifs(
                   motif_code, chapter, parent, implied, source_row, payload_json
               ) VALUES (?, ?, ?, ?, ?, ?)""",
            ("A1010", "A", "A", 0, 2, canonical_json(motif)),
        )


def _result_entry_ids(report: dict[str, Any]) -> list[str]:
    return [str(item["entry_id"]) for item in report["results"]]


def _slice_entry_ids(report: dict[str, Any]) -> list[str]:
    return [
        str(entry["entry_id"])
        for culture in report["results"]
        for entries in culture["entries_by_type"].values()
        for entry in entries
    ]


def test_parser_accepts_only_the_four_canonical_forms() -> None:
    find = parse_query(
        "FIND ritual WHERE purpose=offering AND medium=smoke ACROSS cultures"
    )
    compare = parse_query("COMPARE motif(A1010) BY culture_area")
    feature = parse_query("COMPARE ritual_feature(medium=smoke) BY culture_area")
    slice_query = parse_query("SLICE year=-299 mode=attested SHOW coverage")
    trace = parse_query(f"TRACE motif FROM {_SEED05}")

    assert isinstance(find, FindQuery)
    assert [item.field for item in find.conditions] == ["purpose", "medium"]
    assert find.across_cultures is True
    assert isinstance(compare, CompareQuery) and compare.motif_code == "A1010"
    assert isinstance(feature, CompareQuery) and feature.feature is not None
    assert isinstance(slice_query, SliceQuery) and slice_query.year == -299
    assert slice_query.mode == "attested" and slice_query.show == "coverage"
    assert isinstance(trace, TraceQuery) and trace.entry_id == _SEED05


@pytest.mark.parametrize(
    "source",
    [
        "",
        "SEARCH ritual WHERE medium=smoke",
        "FIND ceremony WHERE medium=smoke",
        "COMPARE motifs(A1010) BY culture_area",
        "COMPARE motif(not-a-code) BY culture_area",
        "SLICE year=-299 mode=historic",
        f"TRACE story FROM {_SEED05}",
        "FIND ritual WHERE medium='smoke'",
    ],
)
def test_parser_rejects_grammar_extensions_with_locations(source: str) -> None:
    with pytest.raises(
        QuerySyntaxError, match=r"line 1, column [0-9]+: expected"
    ):
        parse_query(source)


def test_parser_reports_multiline_error_location() -> None:
    with pytest.raises(QuerySyntaxError, match=r"line 2, column 1: expected"):
        parse_query("FIND ritual WHERE purpose=offering\nOR medium=smoke")


def test_p0_14_seed_smoke_queries_are_exact_and_schema_valid(
    database: Database, project_path: Any
) -> None:
    build_seed(database, project_path / "input")
    _add_deluge_motif(database)
    reports = [
        execute_query(
            database,
            "FIND ritual WHERE purpose=offering AND medium=smoke ACROSS cultures",
        ),
        execute_query(database, "COMPARE motif(A1010) BY culture_area"),
        execute_query(database, "SLICE year=-299 mode=attested"),
        execute_query(database, f"TRACE motif FROM {_SEED05}"),
    ]
    for report in reports:
        database.schemas.validate(report, "query_result.schema.json")

    find, compare, slice_report, trace = reports
    assert _result_entry_ids(find) == [_SEED02, _SEED04]
    assert compare["results"] == [
        {
            "target": "motif",
            "motif_code": "A1010",
            "label": "Deluge",
            "culture_area": "west_asia_mesopotamian",
            "count": 1,
            "entries": [
                {
                    "entry_id": _SEED05,
                    "title": "The flood of Uta-napishtim (Gilgamesh XI)",
                    "entry_type": "narrative",
                    "culture_area": "west_asia_mesopotamian",
                }
            ],
        }
    ]
    assert _slice_entry_ids(slice_report) == [_SEED05]
    assert trace["results"][0]["identifier"] == "A1010"
    assert trace["results"][0]["entry_count"] == 1
    assert [
        entry["entry_id"]
        for distribution in trace["results"][0]["distribution"]
        for entry in distribution["entries"]
    ] == [_SEED05]


def test_ritual_feature_compare_and_atu_trace(
    database: Database, project_path: Any
) -> None:
    build_seed(database, project_path / "input")
    compare = execute_query(
        database, "COMPARE ritual_feature(medium=smoke) BY culture_area"
    )
    assert [row["culture_area"] for row in compare["results"]] == [
        "himalaya_tibetan",
        "west_asia_levantine",
    ]
    assert [row["count"] for row in compare["results"]] == [1, 1]

    AnnotationStore(database).annotate_atu_types(_SEED05, ["300"])
    trace = execute_query(database, f"TRACE atu FROM {_SEED05}")
    assert trace["results"][0]["identifier"] == "ATU 300"
    assert trace["results"][0]["entry_count"] == 1


def test_query_semantic_errors_are_explicit(
    database: Database, project_path: Any
) -> None:
    build_seed(database, project_path / "input")
    with pytest.raises(MythosError, match="unknown FIND field"):
        execute_query(database, "FIND ritual WHERE unknown=value")
    with pytest.raises(MythosError, match="motif not found"):
        execute_query(database, "COMPARE motif(A1010) BY culture_area")
    with pytest.raises(MythosError, match="entry not found"):
        execute_query(database, "TRACE motif FROM ent_00000000000000000000000000")


def test_markdown_contains_required_provenance_headers(
    database: Database, project_path: Any
) -> None:
    build_seed(database, project_path / "input")
    report = execute_query(database, "SLICE year=-299 mode=attested")
    markdown = render_query_markdown(report)
    assert markdown.startswith("# Mythos SLICE query\n")
    assert "- Source note:" in markdown
    assert "- Generated:" in markdown
    assert "- Original query: `SLICE year=-299 mode=attested`" in markdown
    assert _SEED05 in markdown
