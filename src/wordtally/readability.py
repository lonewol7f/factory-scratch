"""The Flesch reading ease of a text."""

import argparse
import sys
from pathlib import Path

from wordtally.sentences import count_sentences
from wordtally.syllables import count_syllables
from wordtally.tally import words
from wordtally.text import TextError, read_text


def reading_ease(text: str) -> float | None:
    """The Flesch reading ease of a text to one decimal place, or None with no words."""
    found = words(text)
    if not found:
        return None
    syllables = sum(count_syllables(word) for word in found)
    score = 206.835 - 1.015 * (len(found) / count_sentences(text)) - 84.6 * (syllables / len(found))
    return round(score, 1)


def main(argv: list[str] | None = None) -> int:
    """Print the reading ease of a text file."""
    parser = argparse.ArgumentParser(
        prog="python -m wordtally.readability", description=main.__doc__
    )
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = read_text(args.path)
    except TextError as err:
        print(f"readability: {err}", file=sys.stderr)
        return 1
    score = reading_ease(text)
    print(f"reading ease {'n/a' if score is None else score}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
