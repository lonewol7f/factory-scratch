"""The wordtally-compare command."""

import argparse
import sys
from pathlib import Path

from wordtally.compare.comparison import compare
from wordtally.compare.text_format import as_text
from wordtally.reading.text import ReadingError, read_text
from wordtally.tally import tally


def _positive_int(value: str) -> int:
    """An argparse type for an integer of at least 1."""
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid integer: {value!r}") from None
    if number < 1:
        raise argparse.ArgumentTypeError(f"must be at least 1, got {number}")
    return number


def main(argv: list[str] | None = None) -> int:
    """Compare the words of two texts."""
    parser = argparse.ArgumentParser(prog="wordtally-compare", description=main.__doc__)
    parser.add_argument("old", type=Path, metavar="OLD", help="The old text, a UTF-8 file.")
    parser.add_argument("new", type=Path, metavar="NEW", help="The new text, a UTF-8 file.")
    parser.add_argument(
        "--show",
        type=_positive_int,
        metavar="N",
        help="Also list the N most common words only one text has, and the N that changed most.",
    )
    parser.add_argument(
        "--rate",
        action="store_true",
        help="Compare by occurrences per 1,000 words of a text in place of counts.",
    )
    args = parser.parse_args(argv)
    try:
        old = read_text(args.old)
        new = read_text(args.new)
    except ReadingError as err:
        print(f"{parser.prog}: {err}", file=sys.stderr)
        return 1
    comparison = compare(tally(old), tally(new), by_rate=args.rate)
    print(as_text(comparison, args.show), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
