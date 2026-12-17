"""The lengths command."""

import argparse
import sys
from collections import Counter
from pathlib import Path

from wordtally.tally import words
from wordtally.text import TextError, read_text

BAR_WIDTH = 40


def count_lengths(text: str) -> Counter[int]:
    """How many words of each length `text` holds."""
    return Counter(len(word) for word in words(text))


def bar(count: int, most: int) -> str:
    """A bar of `#` scaled so `most` gets BAR_WIDTH, with at least one."""
    return "#" * max(1, count * BAR_WIDTH // most)


def main(argv: list[str] | None = None) -> int:
    """Draw a bar for each word length in a text file."""
    parser = argparse.ArgumentParser(prog="lengths", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = read_text(args.path)
    except TextError as err:
        print(f"lengths: {err}", file=sys.stderr)
        return 1
    counts = count_lengths(text)
    most = max(counts.values(), default=1)
    for length in sorted(counts):
        print(f"{length} {counts[length]} {bar(counts[length], most)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
