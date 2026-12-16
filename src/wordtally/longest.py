"""The longest command: show the longest word of a text file."""

import argparse
import sys
from pathlib import Path

from wordtally.tally import words


def main(argv: list[str] | None = None) -> int:
    """Print the longest word of a text file and its length; the first wins a tie."""
    parser = argparse.ArgumentParser(prog="longest", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as err:
        print(f"longest: can't read {args.path}: {err.strerror}", file=sys.stderr)
        return 1
    found = words(text)
    if found:
        # max returns the first of equal keys, so the earlier word wins a tie.
        word = max(found, key=len)
        print(f"{word} {len(word)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
