"""L2 public boundary reserved for R2 (§7, §12)."""

from typing import NoReturn


def not_available_in_r1() -> NoReturn:
    raise NotImplementedError("morphology is R2 scope; see specification §7 and §12")

