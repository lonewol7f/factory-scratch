"""The questions asked of an index. Each answers with plain values and prints nothing."""

from collections import Counter
from dataclasses import dataclass, replace
from itertools import islice
from math import log
from typing import Literal

from wordtally.tally import words as words_of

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


@dataclass(frozen=True)
class Line:
    """One line of a text: its number, counted from 1, and it without surrounding white space."""

    number: int
    text: str


@dataclass(frozen=True)
class Found:
    """One text a search found, with the count of each word in the order they were asked."""

    name: str
    counts: dict[str, int]
    # None when no lines were asked for.
    lines: list[Line] | None = None


@dataclass(frozen=True)
class Keyword:
    """A word of a text and its weight there, unrounded."""

    word: str
    weight: float


@dataclass(frozen=True)
class TextKeywords:
    """The keywords of one text, the highest weight first."""

    name: str
    keywords: list[Keyword]


def keywords(
    tallies: dict[str, Counter[str]], name: str | None = None, top: int = 5
) -> list[TextKeywords]:
    """The `top` keywords of each text, in order of name, or of the one called `name`.

    A word weighs more the more of its text it is, and the fewer texts of the corpus have it.
    """
    having = Counter(word for counts in tallies.values() for word in counts)
    found = []
    for text_name in sorted(tallies) if name is None else [name]:
        counts = tallies[text_name]
        total = sum(counts.values())
        weighed = [
            Keyword(word, count / total * (log((1 + len(tallies)) / (1 + having[word])) + 1))
            for word, count in counts.items()
        ]
        weighed.sort(key=lambda keyword: (-keyword.weight, keyword.word))
        found.append(TextKeywords(text_name, weighed[:top]))
    return found


@dataclass(frozen=True)
class Overlap:
    """Another text, and the share of the distinct words of either that both have, unrounded."""

    name: str
    overlap: float


def alike(tallies: dict[str, Counter[str]], name: str, top: int = 5) -> list[Overlap]:
    """The `top` texts most alike to `name`, the most alike first, ties in order of name."""
    own = tallies[name].keys()
    others = [
        # Two texts without a word have no word in either to divide by.
        Overlap(other, len(own & counts.keys()) / max(1, len(own | counts.keys())))
        for other, counts in tallies.items()
        if other != name
    ]
    others.sort(key=lambda found: (-found.overlap, found.name))
    return others[:top]


def _lines_with(lines: list[str], words: list[str], most: int) -> list[Line]:
    """The first `most` of `lines` that have one of `words`."""
    having = (
        Line(number, line.strip())
        for number, line in enumerate(lines, start=1)
        if not set(words).isdisjoint(words_of(line))
    )
    return list(islice(having, most))


def search(
    tallies: dict[str, Counter[str]],
    words: list[str],
    any_word: bool = False,
    lines: dict[str, list[str]] | None = None,
    context: int = 0,
) -> list[Found]:
    """The texts that have every one of `words`, or with `any_word` at least one of them.

    The one with the most occurrences of them all together comes first, ties in order of name.
    Given the `lines` of each text, each comes with its first `context` ones that have a word.
    """
    enough = any if any_word else all
    matches = [
        Found(name, {word: counts[word] for word in words})
        for name, counts in sorted(tallies.items())
        if enough(counts[word] for word in words)
    ]
    # Stable, so texts with as many stay in order of name.
    matches.sort(key=lambda found: sum(found.counts.values()), reverse=True)
    if lines is None:
        return matches
    return [
        replace(found, lines=_lines_with(lines[found.name], words, context)) for found in matches
    ]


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
