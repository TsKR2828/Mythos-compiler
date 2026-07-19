from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from mythos.spacetime import build_slice_report
from mythos.storage import Database


YEARS = (-1000, -612, -299, 0, 1000, 1895, 2026)
MODES = ("attested", "extant")


def _javascript_reports(site: Path) -> list[dict[str, object]]:
    script = r"""
global.window = globalThis;
require(process.argv[1]);
require(process.argv[2]);
const years = JSON.parse(process.argv[3]);
const modes = JSON.parse(process.argv[4]);
const reports = [];
for (const year of years) {
  for (const mode of modes) {
    reports.push(globalThis.MYTHOS_SLICE_CORE.evaluate(
      globalThis.MYTHOS_ENTRIES, year, mode
    ));
  }
}
process.stdout.write(JSON.stringify(reports));
"""
    process = subprocess.run(
        [
            "node",
            "-e",
            script,
            str(site / "data" / "entries.js"),
            str(site / "assets" / "slice-core.js"),
            json.dumps(YEARS),
            json.dumps(MODES),
        ],
        capture_output=True,
        check=False,
        text=True,
        encoding="utf-8",
    )
    assert process.returncode == 0, process.stderr
    value = json.loads(process.stdout)
    assert isinstance(value, list)
    return value


@pytest.mark.parametrize("year", YEARS)
@pytest.mark.parametrize("mode", MODES)
def test_exported_javascript_slice_matches_python(
    site_database: Database,
    site_export_dir: Path,
    year: int,
    mode: str,
) -> None:
    reports = {
        (int(report["year"]), str(report["mode"])): report
        for report in _javascript_reports(site_export_dir)
    }
    javascript = reports[(year, mode)]
    python = build_slice_report(site_database, year, mode)
    python_ids = sorted(
        entry["entry_id"]
        for culture in python["results"]
        for entries in culture["entries_by_type"].values()
        for entry in entries
    )

    assert javascript["included"] == python_ids
    assert javascript["excluded"] == sorted(
        python["coverage"]["excluded"], key=lambda item: item["entry_id"]
    )
    assert javascript["coverage"] == {
        key: python["coverage"][key]
        for key in (
            "total_entries",
            "included_entries",
            "excluded_entries",
            "missing_claim",
            "interval_unsatisfied",
        )
    }
