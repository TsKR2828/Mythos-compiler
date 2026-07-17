"""Controlled Propp vocabulary and deterministic soft-order validation (§7.2)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Final, Sequence

from mythos.errors import MorphologyError


# A/a are two representations of the same eighth function (villainy/lack), so the
# vocabulary has 32 accepted codes but exactly 31 ordered function slots.
_ORDERED_SLOTS: Final[tuple[tuple[str, ...], ...]] = (
    ("β",),
    ("γ",),
    ("δ",),
    ("ε",),
    ("ζ",),
    ("η",),
    ("θ",),
    ("A", "a"),
    ("B",),
    ("C",),
    ("UP",),
    ("D",),
    ("E",),
    ("F",),
    ("G",),
    ("H",),
    ("J",),
    ("I",),
    ("K",),
    ("DOWN",),
    ("Pr",),
    ("Rs",),
    ("O",),
    ("L",),
    ("M",),
    ("N",),
    ("Q",),
    ("Ex",),
    ("T",),
    ("U",),
    ("W",),
)

PROPP_FUNCTION_COUNT: Final = len(_ORDERED_SLOTS)
PROPP_CODES: Final[frozenset[str]] = frozenset(
    code for slot in _ORDERED_SLOTS for code in slot
)
_ORDER: Final[dict[str, int]] = {
    code: rank for rank, slot in enumerate(_ORDERED_SLOTS) for code in slot
}
_TO_INTERNAL: Final = {"↑": "UP", "↓": "DOWN"}
_TO_DISPLAY: Final = {"UP": "↑", "DOWN": "↓"}


@dataclass(frozen=True)
class OrderViolation:
    """One adjacent inversion in an otherwise accepted Propp sequence."""

    previous_index: int
    previous_code: str
    current_index: int
    current_code: str

    def as_dict(self, *, display: bool = False) -> dict[str, Any]:
        previous = display_propp_code(self.previous_code) if display else self.previous_code
        current = display_propp_code(self.current_code) if display else self.current_code
        return {
            "previous_index": self.previous_index,
            "previous_code": previous,
            "current_index": self.current_index,
            "current_code": current,
        }


@dataclass(frozen=True)
class ProppValidation:
    """Accepted sequence plus non-blocking order facts."""

    sequence: tuple[str, ...]
    order_violations: tuple[OrderViolation, ...]

    @property
    def display_sequence(self) -> tuple[str, ...]:
        return tuple(display_propp_code(code) for code in self.sequence)

    def as_dict(self, *, display: bool = False) -> dict[str, Any]:
        sequence = self.display_sequence if display else self.sequence
        return {
            "valid": True,
            "sequence": list(sequence),
            "order_violations": [
                violation.as_dict(display=display) for violation in self.order_violations
            ],
        }


def normalize_propp_code(value: str) -> str:
    """Normalize the two arrow glyphs to the required internal UP/DOWN codes."""
    code = _TO_INTERNAL.get(value.strip(), value.strip())
    if code not in PROPP_CODES:
        allowed = ", ".join(sorted(PROPP_CODES))
        raise MorphologyError(f"illegal Propp code {value!r}; allowed codes: {allowed}")
    return code


def display_propp_code(code: str) -> str:
    """Render internal arrow codes using the symbols fixed by the CLI contract."""
    normalized = normalize_propp_code(code)
    return _TO_DISPLAY.get(normalized, normalized)


def validate_propp_sequence(values: Sequence[str]) -> ProppValidation:
    """Reject illegal codes and report adjacent order inversions as warnings."""
    sequence = tuple(normalize_propp_code(value) for value in values)
    violations: list[OrderViolation] = []
    for index in range(1, len(sequence)):
        previous = sequence[index - 1]
        current = sequence[index]
        if _ORDER[current] < _ORDER[previous]:
            violations.append(
                OrderViolation(
                    previous_index=index - 1,
                    previous_code=previous,
                    current_index=index,
                    current_code=current,
                )
            )
    return ProppValidation(sequence=sequence, order_violations=tuple(violations))
