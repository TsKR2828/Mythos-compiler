from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from mythos.site import CHAPTERS, MAX_MOTIF_FILE_BYTES


PAGES = {"index.html", "slice.html", "motifs.html", "about.html"}


def test_export_is_file_protocol_safe_and_complete(site_export_dir: Path) -> None:
    assert (site_export_dir / ".nojekyll").is_file()
    assert {path.name for path in site_export_dir.glob("*.html")} == PAGES
    all_text = "\n".join(
        path.read_text(encoding="utf-8", errors="ignore")
        for path in site_export_dir.rglob("*")
        if path.is_file()
    )
    assert "fetch(" not in all_text
    assert not re.search(r'(?:src|href)=["\']https?://', all_text, re.IGNORECASE)

    assignments = {
        "entries.js": "window.MYTHOS_ENTRIES=",
        "meta.js": "window.MYTHOS_META=",
        "motif_manifest.js": "window.MYTHOS_MOTIF_MANIFEST=",
    }
    for name, assignment in assignments.items():
        assert assignment in (site_export_dir / "data" / name).read_text(encoding="utf-8")

    assert 'src="data/entries.js"' in (site_export_dir / "index.html").read_text(
        encoding="utf-8"
    )
    assert 'src="data/entries.js"' in (site_export_dir / "slice.html").read_text(
        encoding="utf-8"
    )
    assert 'src="data/motif_manifest.js"' in (
        site_export_dir / "motifs.html"
    ).read_text(encoding="utf-8")


def test_motif_chapters_are_lazy_and_below_size_limit(site_export_dir: Path) -> None:
    motif_files = sorted((site_export_dir / "data").glob("motifs_*.js"))
    assert [path.stem.removeprefix("motifs_") for path in motif_files] == list(CHAPTERS)
    for path in motif_files:
        assert path.stat().st_size < MAX_MOTIF_FILE_BYTES

    motifs_html = (site_export_dir / "motifs.html").read_text(encoding="utf-8")
    assert not any(f'data/motifs_{chapter}.js' in motifs_html for chapter in CHAPTERS)
    loader = (site_export_dir / "assets" / "motifs.js").read_text(encoding="utf-8")
    assert 'script.src = `data/motifs_${chapter}.js`' in loader


def test_all_motif_assignment_files_execute_and_conserve_nodes(
    site_export_dir: Path,
) -> None:
    motif_files = [
        str(site_export_dir / "data" / f"motifs_{chapter}.js")
        for chapter in CHAPTERS
    ]
    script = r"""
global.window = globalThis;
for (const file of process.argv.slice(1)) require(file);
const counts = Object.fromEntries(
  Object.entries(globalThis.MYTHOS_MOTIFS).map(([key, value]) => [key, value.length])
);
process.stdout.write(JSON.stringify(counts));
"""
    process = subprocess.run(
        ["node", "-e", script, *motif_files],
        capture_output=True,
        check=False,
        text=True,
        encoding="utf-8",
    )
    assert process.returncode == 0, process.stderr
    counts = json.loads(process.stdout)
    assert list(counts) == list(CHAPTERS)
    assert sum(counts.values()) == 46_949
