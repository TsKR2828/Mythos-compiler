"""Sacred Texts UTF-8 adapter with per-document license refusal by default."""

from __future__ import annotations

from pathlib import Path

from mythos.corpus.importers.common import PreparedSource, decode_utf8
from mythos.corpus.splitter import split_english_prose
from mythos.models import SourceMetadata


def prepare_sacred_text(path: Path) -> PreparedSource:
    text = decode_utf8(path.read_bytes(), str(path))
    metadata = SourceMetadata(
        title=path.stem,
        authors=[],
        doc_role="primary_text",
        lang="en",
        provenance_url="",
        license="unknown",
        license_note="Sacred Texts requires per-document license confirmation (§6.1)",
    )
    return PreparedSource(metadata=metadata, split=split_english_prose(text))

