from __future__ import annotations

import json
from pathlib import Path

import pytest

from mythos.cli import _parse_args, _parser, main
from mythos.storage import Database


def test_canonical_export_site_argument_order_is_parseable() -> None:
    args = _parse_args(_parser(), ["export-site", "--out-dir", "docs/"])
    assert args.command == "export-site"
    assert args.out_dir == Path("docs")


def test_export_site_cli_runs_license_gate(
    site_database: Database,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    output = tmp_path / "docs"
    monkeypatch.setenv("MYTHOS_DB", str(site_database.path))
    assert main(["export-site", "--out-dir", str(output)]) == 0
    result = json.loads(capfd.readouterr().out)
    assert result["status"] == "exported"
    assert result["license_gate"] == "PASS"
    assert result["motif_nodes"] == 46_949
    assert (output / "index.html").is_file()
