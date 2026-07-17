"""Deterministic interval relations for astronomical-year ranges."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from mythos.errors import MythosError


@dataclass(frozen=True)
class Interval:
    """A closed year interval; ``None`` is an unknown, not an infinite, endpoint."""

    start: int | None
    end: int | None

    def __post_init__(self) -> None:
        if self.start is not None and self.end is not None and self.start > self.end:
            raise MythosError("temporal interval start must be <= end")

    @classmethod
    def from_mapping(cls, value: dict[str, Any]) -> Interval:
        start = value.get("start")
        end = value.get("end")
        if start is not None and not isinstance(start, int):
            raise MythosError("temporal interval start must be an integer or null")
        if end is not None and not isinstance(end, int):
            raise MythosError("temporal interval end must be an integer or null")
        return cls(start=start, end=end)

    @property
    def is_bounded(self) -> bool:
        return self.start is not None and self.end is not None


def before(left: Interval, right: Interval) -> bool:
    """Return whether ``left`` ends strictly before ``right`` starts."""

    return left.end is not None and right.start is not None and left.end < right.start


def after(left: Interval, right: Interval) -> bool:
    """Return whether ``left`` starts strictly after ``right`` ends."""

    return left.start is not None and right.end is not None and left.start > right.end


def meets(left: Interval, right: Interval) -> bool:
    """Return whether either pair of known adjacent endpoints is equal."""

    forward = left.end is not None and right.start is not None and left.end == right.start
    reverse = left.start is not None and right.end is not None and left.start == right.end
    return forward or reverse


def overlaps(left: Interval, right: Interval) -> bool:
    """Return whether bounded intervals share interior years without mere adjacency."""

    if not left.is_bounded or not right.is_bounded:
        return False
    assert left.start is not None and left.end is not None
    assert right.start is not None and right.end is not None
    return left.start < right.end and right.start < left.end


def contains(outer: Interval, inner: Interval) -> bool:
    """Return whether the closed ``outer`` interval includes all of ``inner``."""

    if not outer.is_bounded or not inner.is_bounded:
        return False
    assert outer.start is not None and outer.end is not None
    assert inner.start is not None and inner.end is not None
    return outer.start <= inner.start and outer.end >= inner.end


def contained_by(inner: Interval, outer: Interval) -> bool:
    """Inverse of :func:`contains`."""

    return contains(outer, inner)
