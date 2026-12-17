"""The wordtally command."""

import argparse
import sys
from pathlib import Path

from wordtally.options import positive_int
from wordtally.tally import most_common, tally
from wordtally.text import TextError, read_text


def main(argv: list[str] | None = None) -> int:
    """Print how many words, and how many distinct words, a text file holds."""
    parser = argparse.ArgumentParser(prog="wordtally", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    parser.add_argument(
        "--top",
        type=positive_int,
        metavar="N",
        help="Also list the N most common words, one per line as '<count> <word>'.",
    )
    parser.add_argument(
        "--min-length",
        type=positive_int,
        metavar="N",
        default=1,
        help="Leave out words shorter than N characters.",
    )
    args = parser.parse_args(argv)
    try:
        text = read_text(args.path)
    except TextError as err:
        print(f"wordtally: {err}", file=sys.stderr)
        return 1
    counts = tally(text, args.min_length)
    print(f"{sum(counts.values())} words, {len(counts)} distinct")
    if args.top is not None:
        for word, count in most_common(counts, args.top):
            print(f"{count} {word}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
