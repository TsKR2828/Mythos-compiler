from __future__ import annotations

from pathlib import Path

from mythos.site import export_site
from mythos.storage import Database


_COMMIT = "48a72504f59308a72b4d5ffe58dbad70b563bdec"


def _tree(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(item for item in root.rglob("*") if item.is_file())
    }


def test_export_is_byte_deterministic_except_generation_time(
    site_database: Database,
    project_path: Path,
    tmp_path: Path,
) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"
    later = tmp_path / "later"
    fixed = "2026-07-19T08:15:30+08:00"
    common = {"commit": _COMMIT, "root": project_path}

    export_site(site_database, first, generated_at=fixed, **common)
    export_site(site_database, second, generated_at=fixed, **common)
    export_site(
        site_database,
        later,
        generated_at="2026-07-19T08:15:31+08:00",
        **common,
    )

    first_tree = _tree(first)
    second_tree = _tree(second)
    later_tree = _tree(later)
    assert first_tree == second_tree
    assert first_tree.keys() == later_tree.keys()
    assert {
        name for name in first_tree if first_tree[name] != later_tree[name]
    } == {"data/meta.js"}
