"""What two tallies share, and what each has alone."""

from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class TextSize:
    """How many words, and how many distinct words, one text holds."""

    words: int
    distinct: int


@dataclass(frozen=True)
class Comparison:
    """The figures of two texts. `shared` and the two `only_in` figures count distinct words.

    `overlap` is `shared` divided by the distinct words in either text, to three decimal places,
    and 0 when neither has a word.
    """

    old: TextSize
    new: TextSize
    shared: int
    only_in_old: int
    only_in_new: int
    overlap: float


def compare(old: Counter[str], new: Counter[str]) -> Comparison:
    """Compare the tallies of an old and a new text."""
    shared = len(old.keys() & new.keys())
    either = len(old.keys() | new.keys())
    return Comparison(
        old=_size(old),
        new=_size(new),
        shared=shared,
        only_in_old=len(old) - shared,
        only_in_new=len(new) - shared,
        overlap=round(shared / either, 3) if either else 0.0,
    )


def _size(counts: Counter[str]) -> TextSize:
    return TextSize(words=sum(counts.values()), distinct=len(counts))
