from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from mythos.cli import _parse_args, _parser
from mythos.corpus.ingest import IngestService
from mythos.storage import Database
from tests.helpers import valid_narrative


def _run(project: Path, database: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["MYTHOS_DB"] = str(database)
    environment["PYTHONIOENCODING"] = "utf-8"
    source_path = str(project / "src")
    environment["PYTHONPATH"] = (
        source_path
        if not environment.get("PYTHONPATH")
        else source_path + os.pathsep + environment["PYTHONPATH"]
    )
    return subprocess.run(
        [sys.executable, "-m", "mythos", *arguments],
        cwd=project,
        env=environment,
        text=True,
        encoding="utf-8",
        capture_output=True,
        check=False,
    )


def _output(result: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    assert result.returncode == 0, result.stdout + result.stderr
    value = json.loads(result.stdout)
    assert isinstance(value, dict)
    return value


def test_canonical_annotate_argument_order_is_parseable() -> None:
    entry_id = "ent_00000000000000000000000000"
    args = _parse_args(
        _parser(),
        ["annotate", "propp", "--entry", entry_id, "M", "N", "Q", "↑"],
    )
    assert args.command == "annotate"
    assert args.kind == "propp"
    assert args.entry == entry_id
    assert args.values == ["M", "N", "Q", "↑"]


def test_r2_cli_annotate_and_classify_end_to_end(
    project_path: Path, tmp_path: Path
) -> None:
    database_path = tmp_path / "r2-cli.db"
    database = Database(database_path)
    database.initialize()
    source = tmp_path / "story.txt"
    source.write_text("A narrative whose structural evidence drives classification.", encoding="utf-8")
    IngestService(database, root=tmp_path).ingest_file(source, "gutenberg")
    entry = valid_narrative(database.text_units()[0]["unit_id"])
    entry_path = tmp_path / "entry.json"
    entry_path.write_text(json.dumps(entry), encoding="utf-8")
    assert _output(
        _run(project_path, database_path, "entry", "add", str(entry_path))
    )["status"] == "added"
    entry_id = entry["entry_id"]

    propp = _output(
        _run(
            project_path,
            database_path,
            "annotate",
            "propp",
            "--entry",
            entry_id,
            "M",
            "N",
            "Q",
            "↑",
        )
    )
    assert propp["status"] == "annotated"
    assert propp["sequence"][-1] == "↑"
    assert propp["order_violations"]
    assert _output(
        _run(
            project_path,
            database_path,
            "annotate",
            "motif",
            "--entry",
            entry_id,
            "B640.1",
        )
    )["values"] == ["B640.1"]
    assert _output(
        _run(
            project_path,
            database_path,
            "annotate",
            "atu",
            "--entry",
            entry_id,
            "300",
        )
    )["values"] == ["ATU 300"]

    classified = _output(
        _run(project_path, database_path, "classify", "atu", "--entry", entry_id)
    )
    assert classified["status"] == "classified"
    assert classified["type"] == "ATU 425C"
    assert classified["candidates"][0]["basis"][:2] == [
        "motif:B640.1",
        "propp:M,N,Q",
    ]
    shown = _output(
        _run(project_path, database_path, "entry", "show", "--id", entry_id)
    )
    assert shown["propp_sequence"][-1] == "↑"
    assert shown["annotation_layers"]["human"]["propp_sequence"][-1] == "↑"
    assert shown["atu_types"] == ["ATU 300"]
    assert shown["annotation_layers"]["human"]["atu_types"] == ["ATU 300"]
    assert shown["annotation_layers"]["machine"]["atu_classifier"]["type"] == "ATU 425C"

    included = _output(
        _run(
            project_path,
            database_path,
            "classify",
            "atu",
            "--entry",
            entry_id,
            "--include-machine",
        )
    )
    assert included["include_machine"] is True


def test_r2_cli_rejects_illegal_propp_code(project_path: Path, tmp_path: Path) -> None:
    database_path = tmp_path / "invalid-cli.db"
    database = Database(database_path)
    database.initialize()
    source = tmp_path / "story.txt"
    source.write_text("A source unit.", encoding="utf-8")
    IngestService(database, root=tmp_path).ingest_file(source, "gutenberg")
    entry = valid_narrative(database.text_units()[0]["unit_id"])
    entry["propp_sequence"] = ["INVALID"]
    entry_path = tmp_path / "invalid-entry.json"
    entry_path.write_text(json.dumps(entry), encoding="utf-8")
    result = _run(
        project_path,
        database_path,
        "entry",
        "add",
        str(entry_path),
    )
    assert result.returncode == 2
    assert "illegal Propp code" in result.stderr
    assert database.entries() == []
