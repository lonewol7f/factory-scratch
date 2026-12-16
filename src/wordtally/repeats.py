"""The repeats command: words typed twice in a row."""

import argparse
import sys
from pathlib import Path

from wordtally.tally import words


def main(argv: list[str] | None = None) -> int:
    """Print each word that comes right after the same word, as '<line>: <word>'."""
    parser = argparse.ArgumentParser(prog="repeats", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError:
        print(f"repeats: can't read {args.path}", file=sys.stderr)
        return 1
    previous = None
    for number, line in enumerate(text.splitlines(), start=1):
        for word in words(line):
            if word == previous:
                print(f"{number}: {word}")
                previous = None
            else:
                previous = word
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
