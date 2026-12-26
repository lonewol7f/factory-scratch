"""The figures that say how the words of two texts differ."""

from collections import Counter
from dataclasses import dataclass

from wordtally.tally import most_common


@dataclass(frozen=True)
class Entry:
    """A word of one text, and how often it comes up there."""

    word: str
    value: float


@dataclass(frozen=True)
class Change:
    """A word, and how often it comes up in the old text and in the new one."""

    word: str
    old: float
    new: float


@dataclass(frozen=True)
class Lists:
    """The words that changed."""

    only_in_old: tuple[Entry, ...]
    only_in_new: tuple[Entry, ...]
    changed_most: tuple[Change, ...]


@dataclass(frozen=True)
class Comparison:
    """How an old text's words and a new one's compare.

    `old_words` and `new_words` count every occurrence; the rest count distinct words.
    `overlap` is the distinct words the texts share over the distinct words in either.
    `lists` is there when a number of words to show was asked for, and `rates`, every word's
    occurrences per 1,000 words of each text, when rates were. `counts`, every word's count in
    each text, is there when every word was asked for.
    """

    old_words: int
    old_distinct: int
    new_words: int
    new_distinct: int
    shared: int
    only_in_old: int
    only_in_new: int
    overlap: float
    lists: Lists | None = None
    rates: tuple[Change, ...] | None = None
    counts: tuple[Change, ...] | None = None


def _value(count: int, words: int, rate: bool) -> float:
    """A count as it is, or as occurrences per 1,000 of the text's `words`."""
    if not rate:
        return count
    return count * 1000 / words if words else 0.0


def _every_word(old: Counter[str], new: Counter[str], rate: bool) -> tuple[Change, ...]:
    """Every word of either text with its count or rate in each, in alphabetical order."""
    old_words, new_words = sum(old.values()), sum(new.values())
    return tuple(
        Change(w, _value(old[w], old_words, rate), _value(new[w], new_words, rate))
        for w in sorted(old.keys() | new.keys())
    )


def _only(counts: Counter[str], other: Counter[str], show: int, rate: bool) -> tuple[Entry, ...]:
    """The words of `counts` that `other` lacks, most common first."""
    alone = Counter({word: count for word, count in counts.items() if word not in other})
    total = sum(counts.values())
    return tuple(
        Entry(word, _value(count, total, rate)) for word, count in most_common(alone, show)
    )


def _lists(old: Counter[str], new: Counter[str], show: int, rate: bool) -> Lists:
    old_words, new_words = sum(old.values()), sum(new.values())
    # For rates, each count is scaled by the other text's size. That puts both over one
    # denominator, so differences compare exactly, where subtracted floats can miss a tie.
    old_scale, new_scale = (new_words, old_words) if rate else (1, 1)
    difference = {w: abs(new[w] * new_scale - old[w] * old_scale) for w in old.keys() & new.keys()}
    changed = sorted((w for w in difference if difference[w]), key=lambda w: (-difference[w], w))
    return Lists(
        only_in_old=_only(old, new, show, rate),
        only_in_new=_only(new, old, show, rate),
        changed_most=tuple(
            Change(w, _value(old[w], old_words, rate), _value(new[w], new_words, rate))
            for w in changed[:show]
        ),
    )


def compare(
    old: Counter[str],
    new: Counter[str],
    show: int | None = None,
    rate: bool = False,
    every_word: bool = False,
) -> Comparison:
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
        lists=None if show is None else _lists(old, new, show, rate),
        rates=_every_word(old, new, True) if rate else None,
        counts=_every_word(old, new, False) if every_word else None,
    )
