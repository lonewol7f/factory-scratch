"""Splitting text into words and counting them."""

import re
from collections import Counter
from collections.abc import Set

WORD = re.compile(r"[a-z0-9']+")


def words(text: str) -> list[str]:
    """The words in `text`, lowercased, in order. Punctuation separates words."""
    return WORD.findall(text.lower())


def ignored_words(text: str) -> set[str]:
    """The words an ignore file lists: one per line, lowercased and stripped.

    Blank lines and lines starting with `#` list nothing.
    """
    lines = (line.strip().lower() for line in text.splitlines())
    return {line for line in lines if line and not line.startswith("#")}


def tally(text: str, min_length: int = 1, ignore: Set[str] = frozenset()) -> Counter[str]:
    """How many times each word of at least `min_length` characters appears in `text`.

    Words in `ignore` are left out.
    """
    return Counter(word for word in words(text) if len(word) >= min_length and word not in ignore)


def most_common(counts: Counter[str], n: int) -> list[tuple[str, int]]:
    """The `n` most common words, most common first, ties in alphabetical order."""
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:n]
