"""The wordtally.pairs command."""

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

from wordtally.options import positive_int
from wordtally.tally import words
from wordtally.text import TextError, read_text


def main(argv: list[str] | None = None) -> int:
    """List the most common pairs of words that follow each other."""
    parser = argparse.ArgumentParser(prog="pairs", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    parser.add_argument("--count", type=positive_int, metavar="N", default=10)
    args = parser.parse_args(argv)
    try:
        text = read_text(args.path)
    except TextError as err:
        print(f"pairs: {err}", file=sys.stderr)
        return 1
    counts: Counter[tuple[str, str]] = Counter()
    for paragraph in re.split(r"\n\s*\n", text):
        found = words(paragraph)
        counts.update(zip(found, found[1:], strict=False))
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    for (first, second), number in ranked[: args.count]:
        print(f"{number} {first} {second}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
