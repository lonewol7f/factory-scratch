"""The letters command: list the five most common letters of a text file."""

import argparse
import string
import sys
from collections import Counter
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    """Print the five most common letters a to z of a text file, with their counts."""
    parser = argparse.ArgumentParser(prog="letters", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as err:
        print(f"letters: can't read {args.path}: {err.strerror}", file=sys.stderr)
        return 1
    counts = Counter(ch.lower() for ch in text if ch in string.ascii_letters)
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    for letter, count in ranked[:5]:
        print(f"{letter} {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
