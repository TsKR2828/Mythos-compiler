"""L3 public boundary reserved for R3 (§8, §12)."""

from typing import NoReturn


def not_available_in_r1() -> NoReturn:
    raise NotImplementedError("spacetime is R3 scope; see specification §8 and §12")

