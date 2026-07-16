from __future__ import annotations

from pathlib import Path

import pytest

from mythos.corpus.importers.cbeta import prepare_cbeta
from mythos.corpus.importers.common import decode_utf8
from mythos.errors import SourceFormatError


def test_cbeta_adapter_extracts_header_metadata_and_structural_text(tmp_path: Path) -> None:
    source = tmp_path / "sutra.xml"
    source.write_text(
        '''<?xml version="1.0" encoding="UTF-8"?>
        <TEI xmlns="http://www.tei-c.org/ns/1.0" xml:lang="zh">
          <teiHeader><fileDesc><titleStmt><title>Smoke Sutra</title><author>Anonymous</author></titleStmt></fileDesc></teiHeader>
          <text><body><div type="juan"><p><lb n="001"/>First line.</p></div></body></text>
        </TEI>''',
        encoding="utf-8",
    )
    prepared = prepare_cbeta(source)
    assert prepared.metadata.title == "Smoke Sutra"
    assert prepared.metadata.authors == ["Anonymous"]
    assert prepared.metadata.lang == "zh"
    assert prepared.metadata.license == "cc_by_nc_sa_4_0"
    assert prepared.split.raw_text == "First line."


def test_cbeta_adapter_rejects_malformed_xml(tmp_path: Path) -> None:
    source = tmp_path / "bad.xml"
    source.write_text("<TEI><broken></TEI>", encoding="utf-8")
    with pytest.raises(SourceFormatError, match="invalid CBETA TEI XML"):
        prepare_cbeta(source)


def test_utf8_decoder_rejects_undecodable_bytes() -> None:
    with pytest.raises(SourceFormatError, match="not valid UTF-8"):
        decode_utf8(b"\xff\xfe\xfa", "bad.txt")

