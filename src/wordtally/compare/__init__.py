"""How the words of two texts differ, worked out from their tallies. Prints nothing."""

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction

from wordtally.tally import most_common

# A word's count in the words and lists, or with rates its exact occurrences per 1,000 words.
Amount = int | Fraction


@dataclass(frozen=True)
class Side:
    """One text's own figures."""

    words: int
    distinct: int


@dataclass(frozen=True)
class WordAmounts:
    """A word's count or rate in the old text and in the new."""

    word: str
    old: Amount
    new: Amount


@dataclass(frozen=True)
class Lists:
    """The words that differ. `only_in_*` pair each word with its count or rate."""

    only_in_old: list[tuple[str, Amount]]
    only_in_new: list[tuple[str, Amount]]
    changed_most: list[WordAmounts]


@dataclass(frozen=True)
class Comparison:
    """The figures and lists for two texts. `shared` and `only_in_*` count distinct words.

    `words` has every word of either text, in alphabetical order.
    """

    old: Side
    new: Side
    shared: int
    only_in_old: int
    only_in_new: int
    overlap: float
    words: list[WordAmounts]
    lists: Lists | None = None


def _side(counts: Counter[str]) -> Side:
    return Side(words=sum(counts.values()), distinct=len(counts))


def _amounts(counts: Counter[str], rate: bool) -> dict[str, Amount]:
    if not rate:
        return dict(counts)
    words = sum(counts.values())
    return {word: Fraction(count * 1000, words) for word, count in counts.items()}


def _only_in(
    counts: Counter[str], other: Counter[str], n: int, rate: bool
) -> list[tuple[str, Amount]]:
    alone = Counter({word: count for word, count in counts.items() if word not in other})
    amounts = _amounts(counts, rate)
    # Within one text the rates rank the words as the counts do.
    return [(word, amounts[word]) for word, _ in most_common(alone, n)]


def _lists(old: Counter[str], new: Counter[str], n: int, rate: bool) -> Lists:
    old_amounts, new_amounts = _amounts(old, rate), _amounts(new, rate)
    changed = sorted(
        (
            WordAmounts(word, old_amounts[word], new_amounts[word])
            for word in old.keys() & new.keys()
            if old_amounts[word] != new_amounts[word]
        ),
        key=lambda change: (-abs(Fraction(change.new) - change.old), change.word),
    )
    return Lists(
        only_in_old=_only_in(old, new, n, rate),
        only_in_new=_only_in(new, old, n, rate),
        changed_most=changed[:n],
    )


def _words(old: Counter[str], new: Counter[str], rate: bool) -> list[WordAmounts]:
    old_amounts, new_amounts = _amounts(old, rate), _amounts(new, rate)
    # A rate of nothing is still a rate, so that it is shown as one.
    zero: Amount = Fraction(0) if rate else 0
    return [
        WordAmounts(word, old_amounts.get(word, zero), new_amounts.get(word, zero))
        for word in sorted(old.keys() | new.keys())
    ]


def compare(
    old: Counter[str], new: Counter[str], show: int | None = None, rate: bool = False
) -> Comparison:
    """Compare the tallies of an old and a new text, with the lists when `show` is given.

    With `rate`, the words and lists hold each word's exact rate per 1,000 words, not its count.
    """
    shared = len(old.keys() & new.keys())
    either = len(old.keys() | new.keys())
    return Comparison(
        old=_side(old),
        new=_side(new),
        shared=shared,
        only_in_old=len(old) - shared,
        only_in_new=len(new) - shared,
        overlap=shared / either if either else 0.0,
        words=_words(old, new, rate),
        lists=None if show is None else _lists(old, new, show, rate),
    )
