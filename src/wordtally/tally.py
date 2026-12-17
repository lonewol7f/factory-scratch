"""Splitting text into words and counting them."""

import re
from collections import Counter

WORD = re.compile(r"[a-z0-9']+")


def words(text: str) -> list[str]:
    """The words in `text`, lowercased, in order. Punctuation separates words."""
    return WORD.findall(text.lower())


def stopword_set(text: str) -> frozenset[str]:
    """The words in a stopword list: one a line, lowercased, `#` lines and blanks ignored."""
    lines = (line.strip().lower() for line in text.splitlines())
    return frozenset(line for line in lines if line and not line.startswith("#"))


def tally(text: str, min_length: int = 1, stopwords: frozenset[str] = frozenset()) -> Counter[str]:
    """How many times each word appears in `text`, leaving out short words and stopwords."""
    return Counter(
        word for word in words(text) if len(word) >= min_length and word not in stopwords
    )


def most_common(counts: Counter[str], n: int) -> list[tuple[str, int]]:
    """The `n` most common words, most common first, ties in alphabetical order."""
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:n]
