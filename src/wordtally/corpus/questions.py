"""The questions asked of an index. Each answers with plain values and prints nothing."""

from collections import Counter
from dataclasses import dataclass
from typing import Literal

SortBy = Literal["name", "words", "distinct"]


@dataclass(frozen=True)
class TextSize:
    """How many words, and how many distinct words, one text holds."""

    name: str
    words: int
    distinct: int


@dataclass(frozen=True)
class CorpusSize:
    """The same for the whole corpus; a word in several texts is one distinct word."""

    texts: int
    words: int
    distinct: int


@dataclass(frozen=True)
class Listing:
    texts: list[TextSize]
    total: CorpusSize


def listing(tallies: dict[str, Counter[str]], sort: SortBy = "name") -> Listing:
    """The size of each text and of the corpus.

    Texts come in order of name, or with the largest `sort` first and ties in order of name.
    """
    sizes = [
        TextSize(name, sum(counts.values()), len(counts))
        for name, counts in sorted(tallies.items())
    ]
    # Stable, so texts of one size stay in order of name.
    if sort == "words":
        sizes.sort(key=lambda size: size.words, reverse=True)
    elif sort == "distinct":
        sizes.sort(key=lambda size: size.distinct, reverse=True)
    total = CorpusSize(
        texts=len(sizes),
        words=sum(size.words for size in sizes),
        distinct=len(set().union(*tallies.values())),
    )
    return Listing(sizes, total)
