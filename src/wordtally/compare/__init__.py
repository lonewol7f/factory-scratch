"""How the words of two texts differ, worked out from their tallies. Prints nothing."""

from collections import Counter
from dataclasses import dataclass

from wordtally.tally import most_common


@dataclass(frozen=True)
class Side:
    """One text's own figures."""

    words: int
    distinct: int


@dataclass(frozen=True)
class Change:
    """A shared word whose count differs."""

    word: str
    old: int
    new: int


@dataclass(frozen=True)
class Lists:
    """The words that differ. `only_in_*` pair each word with its count."""

    only_in_old: list[tuple[str, int]]
    only_in_new: list[tuple[str, int]]
    changed_most: list[Change]


@dataclass(frozen=True)
class Comparison:
    """The figures and lists for two texts. `shared` and `only_in_*` count distinct words."""

    old: Side
    new: Side
    shared: int
    only_in_old: int
    only_in_new: int
    overlap: float
    lists: Lists | None = None


def _side(counts: Counter[str]) -> Side:
    return Side(words=sum(counts.values()), distinct=len(counts))


def _only_in(counts: Counter[str], other: Counter[str], n: int) -> list[tuple[str, int]]:
    alone = Counter({word: count for word, count in counts.items() if word not in other})
    return most_common(alone, n)


def _lists(old: Counter[str], new: Counter[str], n: int) -> Lists:
    changed = sorted(
        (
            Change(word, old[word], new[word])
            for word in old.keys() & new.keys()
            if old[word] != new[word]
        ),
        key=lambda change: (-abs(change.new - change.old), change.word),
    )
    return Lists(
        only_in_old=_only_in(old, new, n),
        only_in_new=_only_in(new, old, n),
        changed_most=changed[:n],
    )


def compare(old: Counter[str], new: Counter[str], show: int | None = None) -> Comparison:
    """Compare the tallies of an old and a new text, with the lists when `show` is given."""
    shared = len(old.keys() & new.keys())
    either = len(old.keys() | new.keys())
    return Comparison(
        old=_side(old),
        new=_side(new),
        shared=shared,
        only_in_old=len(old) - shared,
        only_in_new=len(new) - shared,
        overlap=shared / either if either else 0.0,
        lists=None if show is None else _lists(old, new, show),
    )
