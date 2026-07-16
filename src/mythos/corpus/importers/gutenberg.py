"""Project Gutenberg UTF-8 plain-text adapter."""

from __future__ import annotations

import re
from pathlib import Path

from mythos.corpus.importers.common import PreparedSource, decode_utf8
from mythos.corpus.splitter import split_english_prose
from mythos.models import SourceMetadata

_HEADER = re.compile(r"^(Title|Author|Language):\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)
_LANGUAGES = {
    "english": "en",
    "french": "fr",
    "german": "de",
    "spanish": "es",
    "italian": "it",
    "latin": "la",
    "greek": "el",
}


def prepare_gutenberg(path: Path) -> PreparedSource:
    text = decode_utf8(path.read_bytes(), str(path))
    header = {match.group(1).lower(): match.group(2).strip() for match in _HEADER.finditer(text[:20000])}
    language = header.get("language", "English").lower()
    metadata = SourceMetadata(
        title=header.get("title", path.stem),
        authors=[header["author"]] if header.get("author") else [],
        doc_role="primary_text",
        lang=_LANGUAGES.get(language, language[:3] if len(language) >= 2 else "en"),
        provenance_url="",
        license="public_domain_us",
        license_note="Project Gutenberg public-domain source per Mythos spec §6.1",
    )
    return PreparedSource(metadata=metadata, split=split_english_prose(text))

