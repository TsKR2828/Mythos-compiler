from __future__ import annotations

import json
from pathlib import Path

import pytest

from mythos.cli import _parse_args, _parser, main
from mythos.spacetime.seed import build_seed
from mythos.storage import Database


def test_canonical_slice_argument_order_is_parseable() -> None:
    args = _parse_args(
        _parser(),
        ["slice", "--year", "-299", "--mode", "attested"],
    )
    assert args.command == "slice"
    assert args.year == -299
    assert args.mode == "attested"


def test_slice_cli_emits_json_with_markdown_report(
    database: Database,
    project_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    build_seed(database, project_path / "input")
    monkeypatch.setenv("MYTHOS_DB", str(database.path))
    assert main(["slice", "--year", "-299", "--mode", "attested"]) == 0
    output = capfd.readouterr().out
    value = json.loads(output)
    assert value["coverage"]["included_entries"] == 1
    assert "ent_01SEED05000000000000000000" in value["markdown"]
