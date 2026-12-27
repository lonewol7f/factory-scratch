"""How the words of two texts differ, worked out from their tallies. Prints nothing."""

from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class Side:
    """One text's own figures."""

    words: int
    distinct: int


@dataclass(frozen=True)
class Comparison:
    """The figures for two texts. `shared` and the `only_in_*` counts are of distinct words."""

    old: Side
    new: Side
    shared: int
    only_in_old: int
    only_in_new: int
    overlap: float


def _side(counts: Counter[str]) -> Side:
    return Side(words=sum(counts.values()), distinct=len(counts))


def compare(old: Counter[str], new: Counter[str]) -> Comparison:
    """Compare the tallies of an old and a new text."""
    shared = len(old.keys() & new.keys())
    either = len(old.keys() | new.keys())
    return Comparison(
        old=_side(old),
        new=_side(new),
        shared=shared,
        only_in_old=len(old) - shared,
        only_in_new=len(new) - shared,
        overlap=shared / either if either else 0.0,
    )
