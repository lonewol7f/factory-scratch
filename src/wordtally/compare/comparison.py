"""The figures that say how the words of two texts differ."""

from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class Comparison:
    """How an old text's words and a new one's compare.

    `old_words` and `new_words` count every occurrence; the rest count distinct words.
    `overlap` is the distinct words the texts share over the distinct words in either.
    """

    old_words: int
    old_distinct: int
    new_words: int
    new_distinct: int
    shared: int
    only_in_old: int
    only_in_new: int
    overlap: float


def compare(old: Counter[str], new: Counter[str]) -> Comparison:
    """Compare the tally of an old text with the tally of a new one."""
    shared = len(old.keys() & new.keys())
    either = len(old.keys() | new.keys())
    return Comparison(
        old_words=sum(old.values()),
        old_distinct=len(old),
        new_words=sum(new.values()),
        new_distinct=len(new),
        shared=shared,
        only_in_old=len(old) - shared,
        only_in_new=len(new) - shared,
        overlap=shared / either if either else 0.0,
    )
