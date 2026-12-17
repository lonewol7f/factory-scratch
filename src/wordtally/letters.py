"""The letters command."""

import argparse
import sys
from collections import Counter
from pathlib import Path
from string import ascii_letters

from wordtally.tally import most_common

LIMIT = 5


def main(argv: list[str] | None = None) -> int:
    """Print the most common letters a to z of a text file, case ignored."""
    parser = argparse.ArgumentParser(prog="letters", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as err:
        print(f"letters: can't read {args.path}: {err.strerror}", file=sys.stderr)
        return 1
    counts = Counter(c.lower() for c in text if c in ascii_letters)
    for letter, count in most_common(counts, LIMIT):
        print(f"{letter} {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
