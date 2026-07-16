#!/usr/bin/env python3
"""Verify source and tests import only stdlib or specification §14.2 packages."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ALLOWED_THIRD_PARTY = {
    "pydantic",
    "jsonschema",
    "lxml",
    "dateutil",
    "yaml",
    "rapidfuzz",
    "pytest",
    "mypy",
}
LOCAL_ROOTS = {"mythos", "tests"}


def main() -> int:
    project = Path(__file__).resolve().parents[1]
    violations: list[str] = []
    paths = [
        *sorted((project / "src").rglob("*.py")),
        *sorted((project / "tests").rglob("*.py")),
        *sorted((project / "scripts").glob("*.py")),
    ]
    for path in paths:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            names: list[tuple[str, int]] = []
            if isinstance(node, ast.Import):
                names.extend((alias.name, node.lineno) for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names.append((node.module, node.lineno))
            for name, line in names:
                root = name.split(".", 1)[0]
                if (
                    root not in sys.stdlib_module_names
                    and root not in ALLOWED_THIRD_PARTY
                    and root not in LOCAL_ROOTS
                ):
                    violations.append(
                        f"{path.relative_to(project)}:{line}: dependency is not in §14.2: {name}"
                    )
    if violations:
        print("DEPENDENCY CHECK FAIL")
        print("\n".join(violations))
        return 1
    print("DEPENDENCY CHECK PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

