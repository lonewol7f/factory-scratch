"""Splitting text into words and counting them."""

import re
from collections import Counter
from collections.abc import Iterable

WORD = re.compile(r"[a-z0-9']+")


def words(text: str) -> list[str]:
    """The words in `text`, lowercased, in order. Punctuation separates words."""
    return WORD.findall(text.lower())


def tally(text: str, min_length: int = 1) -> Counter[str]:
    """How many times each word of at least `min_length` characters appears in `text`."""
    return Counter(word for word in words(text) if len(word) >= min_length)


def add_up(tallies: Iterable[Counter[str]]) -> Counter[str]:
    """One tally of all the words in `tallies`."""
    total: Counter[str] = Counter()
    for counts in tallies:
        total.update(counts)
    return total


def most_common(counts: Counter[str], n: int) -> list[tuple[str, int]]:
    """The `n` most common words, most common first, ties in alphabetical order."""
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:n]
