"""Shared source-adapter value."""

from __future__ import annotations

from dataclasses import dataclass

from mythos.corpus.splitter import SplitDocument
from mythos.models import SourceMetadata


@dataclass(frozen=True)
class PreparedSource:
    metadata: SourceMetadata
    split: SplitDocument


def decode_utf8(data: bytes, source_name: str) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        from mythos.errors import SourceFormatError

        raise SourceFormatError(f"{source_name} is not valid UTF-8: {error}") from error

