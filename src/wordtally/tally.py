"""Splitting text into words and counting them."""

import unicodedata
from collections import Counter


def _is_mark(char: str) -> bool:
    return unicodedata.category(char).startswith("M")


def words(text: str) -> list[str]:
    """The words in `text`, lowercased, in order. Punctuation separates words.

    A word is letters of any alphabet, the digits 0 to 9 and apostrophes; a combining
    mark belongs to it only when it follows a letter, directly or after other marks.
    """
    found: list[str] = []
    word: list[str] = []
    on_letter = False
    for char in unicodedata.normalize("NFC", text.lower()):
        if char.isalpha():
            on_letter = True
        elif _is_mark(char) and on_letter:
            pass
        elif char in "0123456789'":
            on_letter = False
        else:
            if word:
                found.append("".join(word))
            word, on_letter = [], False
            continue
        word.append(char)
    if word:
        found.append("".join(word))
    return found


def _length(word: str) -> int:
    """The letters in `word`: combining marks do not count."""
    return sum(not _is_mark(char) for char in word)


def tally(text: str, min_length: int = 1) -> Counter[str]:
    """How many times each word of at least `min_length` characters appears in `text`."""
    return Counter(word for word in words(text) if _length(word) >= min_length)


def most_common(counts: Counter[str], n: int) -> list[tuple[str, int]]:
    """The `n` most common words, most common first, ties in alphabetical order."""
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:n]
