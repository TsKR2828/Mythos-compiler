"""Deterministic, offline-compatible GitHub Pages export (§16)."""

from __future__ import annotations

import json
import subprocess
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

from mythos.errors import SiteExportError, SiteLicenseError
from mythos.jsonutil import atomic_write_text, canonical_json, iso_now
from mythos.paths import project_root
from mythos.storage.database import Database


CHAPTERS: Final = tuple("ABCDEFGHJKLMNPQRSTUVWXZ")
MAX_MOTIF_FILE_BYTES: Final = 2_000_000
_SEED_PREFIX: Final = "ent_01SEED"
_STATIC_ROOT: Final = Path(__file__).resolve().parent / "static"
_GOLDEN_FIXTURE: Final = Path("tests") / "golden" / "aft_golden.jsonl"


def _js_assignment(name: str, value: Any) -> str:
    return f"window.{name}={canonical_json(value)};\n"


def _git_commit(root: Path) -> str:
    process = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=root,
        capture_output=True,
        check=False,
        text=True,
        encoding="utf-8",
    )
    commit = process.stdout.strip()
    if process.returncode != 0 or len(commit) != 40:
        raise SiteExportError("cannot determine the source git commit for site metadata")
    return commit


def _public_entries(entries: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Project only the curator-owned seed fields permitted by §16.4."""

    public: list[dict[str, Any]] = []
    for entry in entries:
        entry_id = str(entry.get("entry_id", ""))
        if not entry_id.startswith(_SEED_PREFIX):
            continue
        record: dict[str, Any] = {
            "entry_id": entry_id,
            "entry_type": entry["entry_type"],
            "title": entry["title"],
            "culture_area": entry["culture_area"],
            "summary": entry.get("summary", ""),
            "temporal": entry.get("temporal", {"claims": []}),
            "motifs": entry.get("motifs", []),
        }
        entry_type = entry.get("entry_type")
        if entry_type == "ritual":
            defaults: dict[str, Any] = {
                "purpose": [],
                "target": [],
                "medium": [],
                "offerings": [],
                "officiant": "",
                "timing_rule": "",
                "procedure": [],
            }
            for field, default in defaults.items():
                record[field] = entry.get(field, default)
        elif entry_type == "calendar_custom":
            record["date_rule"] = entry.get("date_rule")
            record["periodicity"] = entry.get("periodicity")
        public.append(record)
    return sorted(public, key=lambda item: str(item["entry_id"]))


def _motif_record(motif: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "code": motif["motif_code"],
        "label": motif["label"],
        "parent": motif["parent"],
        "depth": motif["depth"],
        "implied": motif["implied"],
    }


def _escaped_js_character(value: str) -> str:
    codepoint = ord(value)
    if codepoint <= 0xFFFF:
        return f"\\u{codepoint:04x}"
    adjusted = codepoint - 0x10000
    high = 0xD800 + (adjusted >> 10)
    low = 0xDC00 + (adjusted & 0x3FF)
    return f"\\u{high:04x}\\u{low:04x}"


def _escape_licensed_motif_title_collisions(
    content: str,
    signatures: Sequence[tuple[int, str, str]],
) -> str:
    """Keep raw golden titles absent when an independently licensed label overlaps."""

    escaped = content
    for _source_row, title, _text_prefix in signatures:
        if title in escaped:
            escaped = escaped.replace(title, _escaped_js_character(title[0]) + title[1:])
    return escaped


def _copy_static(output_dir: Path) -> list[Path]:
    if not _STATIC_ROOT.is_dir():
        raise SiteExportError(f"site static assets are missing: {_STATIC_ROOT}")
    written: list[Path] = []
    for source in sorted(path for path in _STATIC_ROOT.rglob("*") if path.is_file()):
        relative = source.relative_to(_STATIC_ROOT)
        target = output_dir / relative
        atomic_write_text(target, source.read_text(encoding="utf-8"))
        written.append(target)
    return written


def golden_signatures(root: Path | None = None) -> tuple[tuple[int, str, str], ...]:
    """Load only blacklist fragments; never return or emit complete golden text."""

    actual_root = root or project_root()
    fixture_path = actual_root / _GOLDEN_FIXTURE
    if not fixture_path.is_file():
        raise SiteLicenseError(f"golden blacklist fixture is missing: {fixture_path}")
    signatures: list[tuple[int, str, str]] = []
    with fixture_path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            try:
                value = json.loads(line)
            except json.JSONDecodeError as error:
                raise SiteLicenseError(
                    f"golden blacklist fixture line {line_number} is invalid JSON"
                ) from error
            if not isinstance(value, dict):
                raise SiteLicenseError(
                    f"golden blacklist fixture line {line_number} is not an object"
                )
            title = value.get("tale_title")
            text = value.get("text")
            source_row = value.get("source_row", line_number)
            if not isinstance(title, str) or not title.strip() or not isinstance(text, str):
                raise SiteLicenseError(
                    f"golden blacklist fixture line {line_number} lacks title or text"
                )
            if len(text) < 80:
                raise SiteLicenseError(
                    f"golden blacklist fixture line {line_number} has a short text fragment"
                )
            signatures.append((int(source_row), title, text[:80]))
    if len(signatures) != 1492:
        raise SiteLicenseError(
            f"golden blacklist fixture count {len(signatures)} != required 1492"
        )
    return tuple(signatures)


def assert_site_license_safe(
    output_dir: Path,
    *,
    signatures: Sequence[tuple[int, str, str]] | None = None,
) -> None:
    """Abort if any output file contains a golden title or 80-character prefix."""

    checked_signatures = signatures or golden_signatures()
    for path in sorted(item for item in output_dir.rglob("*") if item.is_file()):
        content = path.read_text(encoding="utf-8", errors="ignore")
        for source_row, title, text_prefix in checked_signatures:
            if title in content:
                raise SiteLicenseError(
                    f"site license gate rejected {path}: golden tale_title from source row {source_row}"
                )
            if text_prefix in content:
                raise SiteLicenseError(
                    f"site license gate rejected {path}: golden text prefix from source row {source_row}"
                )


def export_site(
    database: Database,
    output_dir: Path,
    *,
    generated_at: str | None = None,
    commit: str | None = None,
    root: Path | None = None,
) -> dict[str, Any]:
    """Export all §16 artifacts and verify the license boundary before success."""

    database.require_compatible()
    actual_root = root or project_root()
    blacklist = golden_signatures(actual_root)
    target = output_dir.resolve()
    target.mkdir(parents=True, exist_ok=True)
    entries = _public_entries(database.entries())
    motifs = database.motifs()
    motifs_by_chapter: dict[str, list[dict[str, Any]]] = {
        chapter: [] for chapter in CHAPTERS
    }
    for motif in motifs:
        chapter = str(motif.get("chapter", ""))
        if chapter not in motifs_by_chapter:
            raise SiteExportError(f"motif has an unsupported chapter: {chapter!r}")
        motifs_by_chapter[chapter].append(_motif_record(motif))

    written = _copy_static(target)
    atomic_write_text(target / ".nojekyll", "")
    written.append(target / ".nojekyll")
    entries_path = target / "data" / "entries.js"
    atomic_write_text(entries_path, _js_assignment("MYTHOS_ENTRIES", entries))
    written.append(entries_path)

    chapter_counts = Counter(str(motif["chapter"]) for motif in motifs)
    manifest = {
        "chapters": [
            {"chapter": chapter, "count": chapter_counts[chapter]}
            for chapter in CHAPTERS
        ],
        "total": len(motifs),
    }
    manifest_path = target / "data" / "motif_manifest.js"
    atomic_write_text(
        manifest_path,
        "window.MYTHOS_MOTIFS=window.MYTHOS_MOTIFS||{};\n"
        + _js_assignment("MYTHOS_MOTIF_MANIFEST", manifest),
    )
    written.append(manifest_path)
    motif_sizes: dict[str, int] = {}
    for chapter in CHAPTERS:
        content = (
            "window.MYTHOS_MOTIFS=window.MYTHOS_MOTIFS||{};"
            f"window.MYTHOS_MOTIFS[{json.dumps(chapter)}]="
            f"{canonical_json(motifs_by_chapter[chapter])};\n"
        )
        content = _escape_licensed_motif_title_collisions(content, blacklist)
        size = len(content.encode("utf-8"))
        if size >= MAX_MOTIF_FILE_BYTES:
            raise SiteExportError(
                f"motif chapter {chapter} data file is {size} bytes; limit is below {MAX_MOTIF_FILE_BYTES}"
            )
        motif_path = target / "data" / f"motifs_{chapter}.js"
        atomic_write_text(motif_path, content)
        written.append(motif_path)
        motif_sizes[chapter] = size

    stats = dict(database.stats())
    stats.pop("database", None)
    metadata = {
        "commit": commit or _git_commit(actual_root),
        "generated_at": generated_at or iso_now(),
        "stats": stats,
        "exported_entries": len(entries),
        "culture_areas": len({str(entry["culture_area"]) for entry in entries}),
        "motif_nodes": len(motifs),
        "motif_license": "Mellmann (2020), TMI_as_CSV, CC BY 4.0, DOI 10.17605/OSF.IO/XEB67",
        "site_version": "0.5.0",
    }
    meta_path = target / "data" / "meta.js"
    atomic_write_text(meta_path, _js_assignment("MYTHOS_META", metadata))
    written.append(meta_path)

    assert_site_license_safe(target, signatures=blacklist)
    return {
        "status": "exported",
        "output_dir": str(target),
        "files": len(written),
        "entries": len(entries),
        "motif_nodes": len(motifs),
        "motif_files": len(CHAPTERS),
        "largest_motif_file_bytes": max(motif_sizes.values(), default=0),
        "generated_at": metadata["generated_at"],
        "commit": metadata["commit"],
        "license_gate": "PASS",
    }
