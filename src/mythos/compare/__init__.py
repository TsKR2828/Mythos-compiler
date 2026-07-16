"""L4 public boundary reserved for R4 (§9, §12)."""

from typing import NoReturn


def not_available_in_r1() -> NoReturn:
    raise NotImplementedError("query/compare is R4 scope; see specification §9 and §12")

