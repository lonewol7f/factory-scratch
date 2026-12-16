"""List the most common letters in a text file."""

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

from wordtally.tally import most_common


def main(argv: list[str] | None = None) -> int:
    """Print the five most common letters a to z, one per line as '<letter> <count>'."""
    parser = argparse.ArgumentParser(prog="python -m wordtally.letters", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as err:
        print(f"letters: can't read {args.path}: {err.strerror}", file=sys.stderr)
        return 1
    counts = Counter(letter.lower() for letter in re.findall(r"[A-Za-z]", text))
    for letter, count in most_common(counts, 5):
        print(f"{letter} {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
