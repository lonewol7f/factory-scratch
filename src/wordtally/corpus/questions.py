"""The questions asked of an index. Each answers with plain values and prints nothing."""

from collections import Counter
from dataclasses import dataclass, replace
from itertools import islice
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
