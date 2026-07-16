#!/usr/bin/env python3
"""Fail when a lower Mythos layer imports a higher layer."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

LAYERS = {"storage": 0, "corpus": 1, "morphology": 2, "spacetime": 3, "compare": 4}


def module_layer(path: Path, source_root: Path) -> int | None:
    relative = path.relative_to(source_root)
    return LAYERS.get(relative.parts[1]) if len(relative.parts) > 1 else None


def imported_layer(name: str) -> int | None:
    parts = name.split(".")
    return LAYERS.get(parts[1]) if len(parts) > 1 and parts[0] == "mythos" else None


def main() -> int:
    project = Path(__file__).resolve().parents[1]
    source_root = project / "src" / "mythos"
    violations: list[str] = []
    for path in sorted(source_root.rglob("*.py")):
        current = module_layer(path, project / "src")
        if current is None:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            names: list[tuple[str, int]] = []
            if isinstance(node, ast.ImportFrom) and node.module:
                names.append((node.module, node.lineno))
            elif isinstance(node, ast.Import):
                names.extend((alias.name, node.lineno) for alias in node.names)
            for name, line in names:
                target = imported_layer(name)
                if target is not None and target > current:
                    violations.append(
                        f"{path.relative_to(project)}:{line}: L{current} imports L{target} ({name})"
                    )
    if violations:
        print("LAYERING FAIL")
        print("\n".join(violations))
        return 1
    print("LAYERING PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

