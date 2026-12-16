"""The wordtally.letters command."""

import argparse
import sys
from collections import Counter
from pathlib import Path
from string import ascii_lowercase

from wordtally.tally import most_common


def main(argv: list[str] | None = None) -> int:
    """Print the five most common letters a to z in a text file, case ignored."""
    parser = argparse.ArgumentParser(prog="wordtally.letters", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as err:
        print(f"letters: can't read {args.path}: {err.strerror}", file=sys.stderr)
        return 1
    counts = Counter(c for c in text.lower() if c in ascii_lowercase)
    for letter, count in most_common(counts, 5):
        print(f"{letter} {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
