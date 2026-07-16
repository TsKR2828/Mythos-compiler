"""CBETA TEI adapter."""

from __future__ import annotations

from pathlib import Path

from lxml import etree  # type: ignore[import-untyped]

from mythos.corpus.importers.common import PreparedSource
from mythos.corpus.splitter import split_cbeta_tei
from mythos.errors import SourceFormatError
from mythos.models import SourceMetadata


def _first_text(root: etree._Element, local_name: str) -> str | None:
    for element in root.iter():
        if etree.QName(element).localname == local_name:
            value = "".join(element.itertext()).strip()
            if value:
                return value
    return None


def prepare_cbeta(path: Path) -> PreparedSource:
    data = path.read_bytes()
    parser = etree.XMLParser(resolve_entities=False, no_network=True, recover=False, huge_tree=False)
    try:
        root = etree.fromstring(data, parser=parser)
    except etree.XMLSyntaxError as error:
        raise SourceFormatError(f"invalid CBETA TEI XML: {error}") from error
    title = _first_text(root, "title") or path.stem
    authors = [
        "".join(element.itertext()).strip()
        for element in root.iter()
        if etree.QName(element).localname == "author" and "".join(element.itertext()).strip()
    ]
    language = root.get("{http://www.w3.org/XML/1998/namespace}lang", "zh")
    metadata = SourceMetadata(
        title=title,
        title_original=title,
        authors=authors,
        doc_role="primary_text",
        lang=language,
        provenance_url="",
        license="cc_by_nc_sa_4_0",
        license_note="CBETA source license recorded per Mythos spec §6.1",
    )
    return PreparedSource(metadata=metadata, split=split_cbeta_tei(data))
