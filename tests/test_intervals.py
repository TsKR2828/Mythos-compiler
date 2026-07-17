from __future__ import annotations

import pytest

from mythos.errors import MythosError
from mythos.spacetime.intervals import (
    Interval,
    after,
    before,
    contained_by,
    contains,
    meets,
    overlaps,
)


def test_six_interval_relations() -> None:
    early = Interval(-500, -400)
    late = Interval(-300, -200)
    outer = Interval(-500, -100)
    inner = Interval(-400, -200)
    crossing = Interval(-250, -50)

    assert before(early, late)
    assert after(late, early)
    assert overlaps(inner, crossing)
    assert overlaps(crossing, inner)
    assert contains(outer, inner)
    assert contained_by(inner, outer)
    assert meets(Interval(-500, -300), Interval(-300, -100))


def test_equal_endpoints_are_adjacent_not_strictly_ordered() -> None:
    left = Interval(1, 3)
    right = Interval(3, 5)
    equal = Interval(1, 3)

    assert meets(left, right)
    assert meets(right, left)
    assert not before(left, right)
    assert not after(right, left)
    assert not overlaps(left, right)
    assert contains(left, equal)
    assert contained_by(equal, left)
    assert contains(Interval(1, 5), Interval(1, 5))


def test_unknown_endpoints_do_not_create_asserted_relations() -> None:
    unknown_start = Interval(None, 5)
    unknown_end = Interval(1, None)
    bounded = Interval(2, 4)

    assert not before(unknown_end, bounded)
    assert not after(unknown_start, bounded)
    assert not overlaps(unknown_start, bounded)
    assert not contains(unknown_start, bounded)
    assert not contained_by(bounded, unknown_end)
    assert not meets(Interval(None, None), Interval(None, None))


def test_reversed_or_non_integer_intervals_are_rejected() -> None:
    with pytest.raises(MythosError, match="start must be <= end"):
        Interval(2, 1)
    with pytest.raises(MythosError, match="integer or null"):
        Interval.from_mapping({"start": "1", "end": 2})
