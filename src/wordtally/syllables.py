"""Counting the syllables in a word."""

import argparse
import re

_VOWELS = re.compile(r"[aeiouy]+")
_CONSONANT_LE = re.compile(r"[^aeiouy]le$")


def count_syllables(word: str) -> int:
    """Count the syllables in a word by its groups of vowels in a row.

    A final `e` doesn't count unless the word ends in a consonant followed by
    `le`. Every word has at least one syllable. There is no dictionary, so words
    such as `create` come out wrong.
    """
    word = word.lower()
    if word.endswith("e") and not _CONSONANT_LE.search(word):
        word = word[:-1]
    return max(1, len(_VOWELS.findall(word)))


def main(argv: list[str] | None = None) -> int:
    """Print each word given, lowercased, with its syllable count."""
    parser = argparse.ArgumentParser(prog="python -m wordtally.syllables", description=main.__doc__)
    parser.add_argument("word", nargs="+", help="A word to count.")
    args = parser.parse_args(argv)
    for word in args.word:
        print(f"{word.lower()} {count_syllables(word)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
