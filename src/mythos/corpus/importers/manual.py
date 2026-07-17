"""UTF-8 manual-document adapter with explicit-license gating."""

from __future__ import annotations

from pathlib import Path

from mythos.corpus.importers.common import PreparedSource, decode_utf8
from mythos.corpus.splitter import split_english_prose
from mythos.models import SourceMetadata


def _language(text: str) -> str:
    return "zh" if any("\u3400" <= character <= "\u9fff" for character in text) else "en"


def prepare_manual(path: Path) -> PreparedSource:
    """Prepare project-supplied prose while requiring callers to state its license."""

    text = decode_utf8(path.read_bytes(), str(path))
    metadata = SourceMetadata(
        title=path.stem,
        authors=[],
        doc_role="study",
        lang=_language(text),
        provenance_url="",
        license="unknown",
        license_note="Manual documents require explicit source-specific permission metadata.",
    )
    return PreparedSource(metadata=metadata, split=split_english_prose(text))
