from __future__ import annotations

from pathlib import Path

import pytest

from mythos.errors import SiteLicenseError
from mythos.site import assert_site_license_safe, golden_signatures


def test_export_contains_required_license_and_no_golden_fragments(
    site_export_dir: Path,
    project_path: Path,
) -> None:
    about = (site_export_dir / "about.html").read_text(encoding="utf-8")
    assert "Mellmann" in about
    assert "CC BY 4.0" in about
    assert "10.17605/OSF.IO/XEB67" in about
    assert_site_license_safe(
        site_export_dir,
        signatures=golden_signatures(project_path),
    )


def test_license_gate_intercepts_a_golden_text_prefix(
    site_export_dir: Path,
    project_path: Path,
    tmp_path: Path,
) -> None:
    signature = golden_signatures(project_path)[0]
    rogue = tmp_path / "rogue"
    rogue.mkdir()
    (rogue / "leak.js").write_text(signature[2], encoding="utf-8")

    with pytest.raises(SiteLicenseError, match="golden text prefix"):
        assert_site_license_safe(rogue, signatures=[signature])

    (rogue / "leak.js").write_text(signature[1], encoding="utf-8")
    with pytest.raises(SiteLicenseError, match="golden tale_title"):
        assert_site_license_safe(rogue, signatures=[signature])
