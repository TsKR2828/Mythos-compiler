"""Source-specific R1 import adapters."""

from mythos.corpus.importers.cbeta import prepare_cbeta
from mythos.corpus.importers.gutenberg import prepare_gutenberg
from mythos.corpus.importers.sacred_texts import prepare_sacred_text

__all__ = ["prepare_cbeta", "prepare_gutenberg", "prepare_sacred_text"]

