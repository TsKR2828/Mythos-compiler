"""Reversible English and TEI text-unit splitters."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from lxml import etree  # type: ignore[import-untyped]

from mythos.errors import SourceFormatError
from mythos.ids import stable_id

_PARAGRAPH_BREAK = re.compile(r"(?:[ \t]*\r?\n){2,}")
_SENTENCE_END = re.compile(r"[.!?][\"'’”)]*(?:\s+|$)")
_TEI_BLOCK_TAGS = {"p", "lg", "ab"}


@dataclass(frozen=True)
class TextSpan:
    start: int
    end: int
    locator: str


@dataclass(frozen=True)
class SplitDocument:
    raw_text: str
    spans: tuple[TextSpan, ...]


def _trim_span(text: str, start: int, end: int) -> tuple[int, int] | None:
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return None if start == end else (start, end)


def _split_long_paragraph(text: str, start: int, end: int, locator: str) -> list[TextSpan]:
    if end - start <= 2000:
        return [TextSpan(start, end, locator)]

    sentence_ends = [start + match.end() for match in _SENTENCE_END.finditer(text[start:end])]
    if not sentence_ends or sentence_ends[-1] < end:
        sentence_ends.append(end)

    result: list[TextSpan] = []
    unit_start = start
    last_acceptable: int | None = None
    part = 1
    for sentence_end in sentence_ends:
        if sentence_end - unit_start <= 2000:
            last_acceptable = sentence_end
            continue
        if last_acceptable is not None and last_acceptable > unit_start:
            trimmed = _trim_span(text, unit_start, last_acceptable)
            if trimmed is not None:
                result.append(TextSpan(*trimmed, f"{locator}, sentence group {part}"))
                part += 1
            unit_start = last_acceptable
        last_acceptable = sentence_end
    if unit_start < end:
        trimmed = _trim_span(text, unit_start, end)
        if trimmed is not None:
            result.append(TextSpan(*trimmed, f"{locator}, sentence group {part}"))
    return result


def split_english_prose(raw_text: str) -> SplitDocument:
    """Split on blank lines, then sentence boundaries for paragraphs over 2,000 chars."""
    boundaries = list(_PARAGRAPH_BREAK.finditer(raw_text))
    spans: list[TextSpan] = []
    cursor = 0
    paragraph = 1
    for boundary in [*boundaries, None]:
        end = len(raw_text) if boundary is None else boundary.start()
        trimmed = _trim_span(raw_text, cursor, end)
        if trimmed is not None:
            spans.extend(
                _split_long_paragraph(
                    raw_text, trimmed[0], trimmed[1], f"paragraph {paragraph}"
                )
            )
            paragraph += 1
        if boundary is not None:
            cursor = boundary.end()
    if not spans and raw_text.strip():
        trimmed = _trim_span(raw_text, 0, len(raw_text))
        if trimmed is not None:
            spans.append(TextSpan(*trimmed, "paragraph 1"))
    return SplitDocument(raw_text=raw_text, spans=tuple(spans))


def _local_name(element: etree._Element) -> str:
    return str(etree.QName(element).localname)


def _tei_text(element: etree._Element) -> str:
    pieces: list[str] = []

    def visit(node: etree._Element) -> None:
        if node.text:
            pieces.append(node.text)
        for child in node:
            if _local_name(child) == "lb":
                pieces.append("\n")
            visit(child)
            if child.tail:
                pieces.append(child.tail)

    visit(element)
    return "".join(pieces).strip()


def _tei_locator(element: etree._Element, ordinal: int) -> str:
    attributes: list[str] = []
    for name in ("n", "type"):
        value = element.get(name)
        if value:
            attributes.append(f"{name}={value}")
    xml_id = element.get("{http://www.w3.org/XML/1998/namespace}id")
    if xml_id:
        attributes.append(f"xml:id={xml_id}")
    line_numbers = [
        value
        for value in (node.get("n") for node in element.iter() if _local_name(node) == "lb")
        if value
    ]
    if line_numbers:
        line_value = line_numbers[0] if len(line_numbers) == 1 else f"{line_numbers[0]}-{line_numbers[-1]}"
        attributes.append(f"lines={line_value}")
    suffix = " " + " ".join(attributes) if attributes else ""
    return f"TEI {_local_name(element)} {ordinal}{suffix}"


def split_cbeta_tei(xml_bytes: bytes) -> SplitDocument:
    """Extract structural TEI blocks and retain CBETA line identifiers in locators."""
    parser = etree.XMLParser(resolve_entities=False, no_network=True, recover=False, huge_tree=False)
    try:
        root = etree.fromstring(xml_bytes, parser=parser)
    except etree.XMLSyntaxError as error:
        raise SourceFormatError(f"invalid CBETA TEI XML: {error}") from error

    candidates = [element for element in root.iter() if _local_name(element) in _TEI_BLOCK_TAGS]
    selected: list[etree._Element] = []
    for element in candidates:
        if any(_local_name(ancestor) in _TEI_BLOCK_TAGS for ancestor in element.iterancestors()):
            continue
        selected.append(element)
    if not selected:
        selected = [
            element
            for element in root.iter()
            if _local_name(element) == "div"
            and not any(_local_name(child) == "div" for child in element)
        ]
    if not selected:
        selected = [root]

    blocks: list[tuple[str, str]] = []
    for ordinal, element in enumerate(selected, start=1):
        text = _tei_text(element)
        if text:
            blocks.append((text, _tei_locator(element, ordinal)))
    if not blocks:
        raise SourceFormatError("CBETA TEI contains no textual block")

    raw_text_parts: list[str] = []
    spans: list[TextSpan] = []
    cursor = 0
    for index, (text, locator) in enumerate(blocks):
        if index:
            raw_text_parts.append("\n\n")
            cursor += 2
        start = cursor
        raw_text_parts.append(text)
        cursor += len(text)
        spans.append(TextSpan(start, cursor, locator))
    return SplitDocument(raw_text="".join(raw_text_parts), spans=tuple(spans))


def make_text_units(doc_id: str, split: SplitDocument) -> list[dict[str, Any]]:
    units: list[dict[str, Any]] = []
    for ordinal, span in enumerate(split.spans):
        unit_id = stable_id("unit", f"{doc_id}:{ordinal}:{span.start}:{span.end}")
        units.append(
            {
                "unit_id": unit_id,
                "doc_id": doc_id,
                "ordinal": ordinal,
                "locator": span.locator,
                "char_start": span.start,
                "char_end": span.end,
                "text": split.raw_text[span.start:span.end],
            }
        )
    return units
