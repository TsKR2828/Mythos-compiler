from __future__ import annotations

from pathlib import Path

from mythos.corpus.ingest import IngestService
from mythos.corpus.splitter import make_text_units, split_cbeta_tei, split_english_prose
from mythos.ids import stable_id
from mythos.storage import Database


def test_english_spans_roundtrip_with_crlf_and_long_paragraph() -> None:
    long_paragraph = ("A short sentence. " * 140).strip()
    raw = f"First paragraph.\r\n\r\n{long_paragraph}\r\n\r\nLast."
    split = split_english_prose(raw)
    units = make_text_units(stable_id("doc", "roundtrip"), split)
    assert len(units) >= 4
    assert all(raw[unit["char_start"]:unit["char_end"]] == unit["text"] for unit in units)
    assert all(unit["text"].strip() for unit in units)


def test_cbeta_tei_preserves_line_identifiers_and_roundtrips() -> None:
    xml = b'''<?xml version="1.0" encoding="UTF-8"?>
    <TEI xmlns="http://www.tei-c.org/ns/1.0" xml:lang="zh">
      <text><body><div type="juan" n="1">
        <p xml:id="p1"><lb n="T01n0001_p0001a01"/>Alpha<lb n="T01n0001_p0001a02"/>Beta</p>
        <p xml:id="p2">Gamma</p>
      </div></body></text>
    </TEI>'''
    split = split_cbeta_tei(xml)
    units = make_text_units(stable_id("doc", "cbeta"), split)
    assert len(units) == 2
    assert "T01n0001_p0001a01-T01n0001_p0001a02" in units[0]["locator"]
    assert all(split.raw_text[item["char_start"]:item["char_end"]] == item["text"] for item in units)


def test_database_roundtrip_after_gutenberg_ingest(database: Database, tmp_path: Path) -> None:
    source = tmp_path / "book.txt"
    source.write_bytes(b"Title: Test Book\r\nAuthor: A. Writer\r\nLanguage: English\r\n\r\nBody one.\r\n\r\nBody two.")
    outcome = IngestService(database, root=tmp_path).ingest_file(source, "gutenberg")
    assert outcome.status == "imported"
    for unit in database.text_units():
        raw = database.raw_document(unit["doc_id"])
        assert raw is not None
        assert raw[unit["char_start"]:unit["char_end"]] == unit["text"]

