from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from mythos.storage import Database
from tests.helpers import valid_ritual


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


def test_r1_cli_init_ingest_entry_validate_and_stats(
    project_path: Path, tmp_path: Path
) -> None:
    database_path = tmp_path / "cli.db"
    source = tmp_path / "book.txt"
    source.write_text("Title: CLI Book\n\nOffer incense now.", encoding="utf-8")

    assert _output(_run(project_path, database_path, "init"))["status"] == "initialized"
    event = _output(
        _run(
            project_path,
            database_path,
            "ingest",
            "--source",
            str(source),
            "--platform",
            "gutenberg",
        )
    )
    assert event["counts"]["imported"] == 1

    database = Database(database_path)
    unit_id = database.text_units()[0]["unit_id"]
    entry = valid_ritual(unit_id)
    entry_path = tmp_path / "entry.json"
    entry_path.write_text(json.dumps(entry), encoding="utf-8")
    added = _output(
        _run(project_path, database_path, "entry", "add", str(entry_path))
    )
    assert added["status"] == "added"
    shown = _output(
        _run(project_path, database_path, "entry", "show", "--id", entry["entry_id"])
    )
    assert shown == entry
    assert _output(_run(project_path, database_path, "entry", "lint"))["status"] == "PASS"
    assert _output(_run(project_path, database_path, "validate", "--all"))["status"] == "PASS"
    stats = _output(_run(project_path, database_path, "stats"))
    assert stats["source_documents"] == 1
    assert stats["entries"] == 1


def test_cli_init_dry_run_leaves_query_without_a_database(
    project_path: Path, tmp_path: Path
) -> None:
    database_path = tmp_path / "dry.db"
    result = _output(_run(project_path, database_path, "init", "--dry-run"))
    assert result["writes"] == 0
    assert not database_path.exists()
    deferred = _run(
        project_path,
        database_path,
        "query",
        "FIND ritual WHERE purpose=offering",
    )
    assert deferred.returncode == 2
    assert "database does not exist" in deferred.stderr
