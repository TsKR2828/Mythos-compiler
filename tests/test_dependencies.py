from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def test_only_whitelisted_dependencies_are_imported(project_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, "scripts/check_dependencies.py"],
        cwd=project_path,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "DEPENDENCY CHECK PASS" in result.stdout

