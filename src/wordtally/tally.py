"""Splitting text into words and counting them."""

import unicodedata
from collections import Counter


def _is_mark(char: str) -> bool:
    return unicodedata.category(char).startswith("M")


def _keeps(char: str, previous: str) -> bool:
    """Whether `char` belongs to the word, given the character kept before it."""
    if char.isalpha() or char in "0123456789'":
        return True
    return _is_mark(char) and (previous.isalpha() or _is_mark(previous))


def words(text: str) -> list[str]:
    """The words in `text`, lowercased, in order. Punctuation separates words.

    Letters of any alphabet belong to the word, and an accent counts the same
    whether it is one character or a letter followed by a combining mark. A
    mark with no letter before it separates words.
    """
    kept: list[str] = []
    for char in unicodedata.normalize("NFC", text.lower()):
        kept.append(char if _keeps(char, kept[-1] if kept else " ") else " ")
    return "".join(kept).split()


def tally(text: str, min_length: int = 1) -> Counter[str]:
    """How many times each word of at least `min_length` letters appears in `text`.

    Combining marks do not add to a word's length.
    """
    return Counter(word for word in words(text) if sum(not _is_mark(c) for c in word) >= min_length)


def most_common(counts: Counter[str], n: int) -> list[tuple[str, int]]:
    """The `n` most common words, most common first, ties in alphabetical order."""
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:n]
