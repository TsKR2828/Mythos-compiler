from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def test_layering_script_passes(project_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, "scripts/check_layering.py"],
        cwd=project_path,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "LAYERING PASS" in result.stdout

