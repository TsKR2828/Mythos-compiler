from __future__ import annotations

from pathlib import Path

import pytest

from mythos.corpus.importers.motif_index import import_motifs
from mythos.site import export_site
from mythos.spacetime.seed import build_seed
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


@pytest.fixture(scope="session")
def site_database(tmp_path_factory: pytest.TempPathFactory) -> Database:
    root = Path(__file__).resolve().parents[1]
    temporary_root = tmp_path_factory.mktemp("r5-site-database")
    value = Database(temporary_root / "mythos.db")
    value.initialize()
    import_motifs(
        value,
        root / "input" / "motif_index" / "tmi.csv",
        root=temporary_root,
    )
    build_seed(value, root / "input")
    return value


@pytest.fixture(scope="session")
def site_export_dir(
    tmp_path_factory: pytest.TempPathFactory,
    site_database: Database,
) -> Path:
    root = Path(__file__).resolve().parents[1]
    output = tmp_path_factory.mktemp("r5-site-export")
    export_site(
        site_database,
        output,
        generated_at="2026-07-19T00:00:00+08:00",
        commit="48a72504f59308a72b4d5ffe58dbad70b563bdec",
        root=root,
    )
    return output
