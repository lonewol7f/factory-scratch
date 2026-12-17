"""The wordtally.compare command."""

import argparse
import sys
from pathlib import Path

from wordtally.tally import words
from wordtally.text import TextError, read_text


def main(argv: list[str] | None = None) -> int:
    """Print the words that only one of two text files has."""
    parser = argparse.ArgumentParser(prog="python -m wordtally.compare", description=main.__doc__)
    parser.add_argument("a", help="The first UTF-8 text file.")
    parser.add_argument("b", help="The second UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        words_a = set(words(read_text(Path(args.a))))
        words_b = set(words(read_text(Path(args.b))))
    except TextError as err:
        print(f"compare: {err}", file=sys.stderr)
        return 1
    print(f"only in {args.a}:")
    for word in sorted(words_a - words_b):
        print(word)
    print(f"only in {args.b}:")
    for word in sorted(words_b - words_a):
        print(word)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
