"""ULID-compatible identifiers without an unapproved dependency."""

from __future__ import annotations

import hashlib
import secrets
import time

_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


def _encode_128(value: int) -> str:
    chars: list[str] = []
    for _ in range(26):
        chars.append(_ALPHABET[value & 31])
        value >>= 5
    return "".join(reversed(chars))


def new_id(prefix: str) -> str:
    """Return a prefix plus a valid 26-character ULID string."""
    timestamp_ms = int(time.time() * 1000) & ((1 << 48) - 1)
    randomness = secrets.randbits(80)
    return f"{prefix}_{_encode_128((timestamp_ms << 80) | randomness)}"


def stable_id(prefix: str, seed: str) -> str:
    """Return a reproducible ULID-shaped identifier for imported material."""
    value = int.from_bytes(hashlib.sha256(seed.encode("utf-8")).digest()[:16], "big")
    return f"{prefix}_{_encode_128(value)}"

