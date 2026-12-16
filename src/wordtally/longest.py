"""The longest-word command."""

import argparse
import sys
from pathlib import Path

from wordtally.tally import words


def main(argv: list[str] | None = None) -> int:
    """Print the longest word in a text file and its length."""
    parser = argparse.ArgumentParser(prog="longest", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as err:
        print(f"longest: can't read {args.path}: {err.strerror}", file=sys.stderr)
        return 1
    longest = max(words(text), key=len, default=None)
    if longest is not None:
        print(f"{longest} {len(longest)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
