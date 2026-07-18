from __future__ import annotations

import json
from pathlib import Path

import pytest

from mythos.cli import _parse_args, _parser, main
from mythos.spacetime.seed import build_seed
from mythos.storage import Database


_FIND = "FIND ritual WHERE purpose=offering AND medium=smoke ACROSS cultures"


def test_canonical_query_argument_order_is_parseable() -> None:
    args = _parse_args(_parser(), ["query", _FIND, "--out", "md"])
    assert args.command == "query"
    assert args.query == _FIND
    assert args.out == "md"


def test_query_cli_emits_schema_json_and_markdown(
    database: Database,
    project_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    build_seed(database, project_path / "input")
    monkeypatch.setenv("MYTHOS_DB", str(database.path))

    assert main(["query", _FIND, "--out", "json"]) == 0
    json_output = json.loads(capfd.readouterr().out)
    database.schemas.validate(json_output, "query_result.schema.json")
    assert [item["entry_id"] for item in json_output["results"]] == [
        "ent_01SEED02000000000000000000",
        "ent_01SEED04000000000000000000",
    ]

    assert main(["query", "SLICE year=-299 mode=attested", "--out", "md"]) == 0
    markdown = capfd.readouterr().out
    assert markdown.startswith("# Mythos SLICE query")
    assert "ent_01SEED05000000000000000000" in markdown


def test_query_cli_reports_located_syntax_errors(
    database: Database,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("MYTHOS_DB", str(database.path))
    assert main(["query", "FIND ritual WHERE medium='smoke'"]) == 2
    error = json.loads(capfd.readouterr().err)
    assert "line 1, column" in error["error"]
