"""Splitting text into words and counting them."""

import re
from collections import Counter

WORD = re.compile(r"[a-z0-9']+")


def words(text: str) -> list[str]:
    """The words in `text`, lowercased, in order. Punctuation separates words."""
    return WORD.findall(text.lower())


def tally(text: str) -> Counter[str]:
    """How many times each word appears in `text`."""
    return Counter(words(text))


def most_common(counts: Counter[str], n: int) -> list[tuple[str, int]]:
    """The `n` most common words, most common first, ties in alphabetical order."""
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:n]
