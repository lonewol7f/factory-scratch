"""The wordtally.longest command."""

import argparse
import sys
from pathlib import Path

from wordtally.options import positive_int
from wordtally.tally import words
from wordtally.text import TextError, read_text


def main(argv: list[str] | None = None) -> int:
    """List the longest distinct words of a text file, longest first."""
    parser = argparse.ArgumentParser(prog="longest", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    parser.add_argument("--count", type=positive_int, metavar="N", default=5)
    args = parser.parse_args(argv)
    try:
        text = read_text(args.path)
    except TextError as err:
        print(f"longest: {err}", file=sys.stderr)
        return 1
    ranked = sorted((-len(word.replace("'", "")), word) for word in set(words(text)))
    for negative, word in ranked[: args.count]:
        print(f"{-negative} {word}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
