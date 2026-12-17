"""Finding words typed twice in a row."""

import argparse
import sys
from pathlib import Path

from wordtally.tally import words
from wordtally.text import TextError, read_text


def repeats(text: str) -> list[tuple[int, str]]:
    """The (line, word) of each word that repeats the one before it."""
    found: list[tuple[int, str]] = []
    previous = None
    for number, line in enumerate(text.split("\n"), start=1):
        if not line.strip():
            previous = None
        for word in words(line):
            if word == previous:
                found.append((number, word))
            previous = word
    return found


def main(argv: list[str] | None = None) -> int:
    """Show each place where a word is typed twice in a row, as '<line>: <word>'."""
    parser = argparse.ArgumentParser(prog="repeats", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = read_text(args.path)
    except TextError as err:
        print(f"repeats: {err}", file=sys.stderr)
        return 1
    for number, word in repeats(text):
        print(f"{number}: {word}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
