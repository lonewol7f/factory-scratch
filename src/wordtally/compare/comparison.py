"""What two tallies share, and what each has alone."""

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction

from wordtally.compare.amount import Amount


@dataclass(frozen=True)
class TextSize:
    """How many words, and how many distinct words, one text holds."""

    words: int
    distinct: int


@dataclass(frozen=True)
class WordAmount:
    """A word that only one of the texts has, and its count or rate there."""

    word: str
    amount: Amount


@dataclass(frozen=True)
class WordChange:
    """A word, and its count or rate in each text."""

    word: str
    old: Amount
    new: Amount

    @property
    def change(self) -> Amount:
        return self.new - self.old


@dataclass(frozen=True)
class WordLists:
    """The words that differ, the most telling first, ties in alphabetical order."""

    only_in_old: list[WordAmount]
    only_in_new: list[WordAmount]
    changed_most: list[WordChange]

    def first(self, n: int) -> "WordLists":
        """The same lists, of at most `n` words each."""
        return WordLists(self.only_in_old[:n], self.only_in_new[:n], self.changed_most[:n])


@dataclass(frozen=True)
class Comparison:
    """The figures of two texts and the lists of words that differ.

    `shared` and the two `only_in` figures count distinct words. `every_word` has the words of
    either text in alphabetical order.

    `overlap` is `shared` divided by the distinct words in either text, to three decimal places,
    and 0 when neither has a word.
    """

    old: TextSize
    new: TextSize
    shared: int
    only_in_old: int
    only_in_new: int
    overlap: float
    lists: WordLists
    every_word: list[WordChange]


def compare(old: Counter[str], new: Counter[str], by_rate: bool = False) -> Comparison:
    """Compare the tallies of an old and a new text.

    With `by_rate`, the lists and `every_word` hold each word's rate in place of its count, and
    the lists are ordered by it.
    """
    shared = len(old.keys() & new.keys())
    either = len(old.keys() | new.keys())
    old_amounts, new_amounts = _amounts(old, by_rate), _amounts(new, by_rate)
    absent = Fraction(0) if by_rate else 0
    return Comparison(
        old=_size(old),
        new=_size(new),
        shared=shared,
        only_in_old=len(old) - shared,
        only_in_new=len(new) - shared,
        overlap=round(shared / either, 3) if either else 0.0,
        lists=WordLists(
            only_in_old=_only_in(old_amounts, new_amounts),
            only_in_new=_only_in(new_amounts, old_amounts),
            changed_most=_changed_most(old_amounts, new_amounts),
        ),
        every_word=[
            WordChange(word, old_amounts.get(word, absent), new_amounts.get(word, absent))
            for word in sorted(old.keys() | new.keys())
        ],
    )


def _size(counts: Counter[str]) -> TextSize:
    return TextSize(words=sum(counts.values()), distinct=len(counts))


def _amounts(counts: Counter[str], by_rate: bool) -> Mapping[str, Amount]:
    """How much a text uses each of its words."""
    if not by_rate:
        return counts
    words = sum(counts.values())
    return {word: Fraction(count * 1000, words) for word, count in counts.items()}


def _only_in(amounts: Mapping[str, Amount], other: Mapping[str, Amount]) -> list[WordAmount]:
    """The words of `amounts` that `other` doesn't have, most common first."""
    alone = [WordAmount(word, amount) for word, amount in amounts.items() if word not in other]
    return sorted(alone, key=lambda entry: (-entry.amount, entry.word))


def _changed_most(old: Mapping[str, Amount], new: Mapping[str, Amount]) -> list[WordChange]:
    """The shared words whose amount differs, the largest difference first, up or down."""
    changes = [WordChange(word, old[word], new[word]) for word in old.keys() & new.keys()]
    return sorted(
        (change for change in changes if change.old != change.new),
        key=lambda change: (-abs(Fraction(change.change)), change.word),
    )
