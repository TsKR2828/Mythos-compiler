"""Project path discovery shared by CLI and library entry points."""

from __future__ import annotations

import os
from pathlib import Path

from mythos.errors import MythosError


def _looks_like_root(path: Path) -> bool:
    return (path / "schemas").is_dir() and (path / "config").is_dir()


def project_root() -> Path:
    configured = os.environ.get("MYTHOS_ROOT")
    if configured:
        candidate = Path(configured).expanduser().resolve()
        if _looks_like_root(candidate):
            return candidate
        raise MythosError(f"MYTHOS_ROOT is not a Mythos project: {candidate}")

    candidates = [Path.cwd(), *Path.cwd().parents]
    package_path = Path(__file__).resolve()
    candidates.extend(package_path.parents)
    for candidate in candidates:
        if _looks_like_root(candidate):
            return candidate
    raise MythosError("cannot locate project root containing schemas/ and config/")


def database_path() -> Path:
    configured = os.environ.get("MYTHOS_DB")
    if configured:
        return Path(configured).expanduser().resolve()
    return project_root() / "data" / "mythos.db"

