from __future__ import annotations

from pathlib import Path

import pytest

from mythos.storage import Database, SchemaRegistry


@pytest.fixture
def schemas() -> SchemaRegistry:
    return SchemaRegistry()


@pytest.fixture
def database(tmp_path: Path, schemas: SchemaRegistry) -> Database:
    value = Database(tmp_path / "mythos.db", schemas)
    value.initialize()
    return value


@pytest.fixture
def project_path() -> Path:
    return Path(__file__).resolve().parents[1]

