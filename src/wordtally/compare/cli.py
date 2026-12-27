"""The wordtally-compare command."""

import argparse
import sys
from collections import Counter
from pathlib import Path

from wordtally.compare.comparison import compare
from wordtally.compare.csv_format import as_csv
from wordtally.compare.json_format import as_json
from wordtally.compare.text_format import as_text
from wordtally.reading.ignore_list import read_ignore_list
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


def _minimum_overlap(value: str) -> float:
    """An argparse type for a number from 0 to 1."""
    try:
        number = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid number: {value!r}") from None
    if not 0 <= number <= 1:
        raise argparse.ArgumentTypeError(f"must be from 0 to 1, got {value}")
    return number


def _tally_file(path: Path, min_length: int, ignored: set[str]) -> Counter[str]:
    """The tally of the text at `path`, without its short words and the ignored ones."""
    counts = tally(read_text(path), min_length)
    return Counter({word: count for word, count in counts.items() if word not in ignored})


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
    parser.add_argument(
        "--min-length",
        type=_positive_int,
        metavar="N",
        default=1,
        help="Leave out words shorter than N characters.",
    )
    parser.add_argument(
        "--ignore",
        type=Path,
        metavar="FILE",
        help="Leave out the words listed in FILE, one per line; # starts a comment line.",
    )
    parser.add_argument(
        "--format",
        choices=["text", "json", "csv"],
        default="text",
        help="How to print the comparison (default: text).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        metavar="FILE",
        help="Write the output to FILE and print nothing.",
    )
    parser.add_argument(
        "--fail-under",
        type=_minimum_overlap,
        metavar="X",
        help="Exit with 3 when the overlap is below X, from 0 to 1.",
    )
    args = parser.parse_args(argv)
    try:
        ignored = read_ignore_list(args.ignore) if args.ignore is not None else set()
        old = _tally_file(args.old, args.min_length, ignored)
        new = _tally_file(args.new, args.min_length, ignored)
    except ReadingError as err:
        print(f"{parser.prog}: {err}", file=sys.stderr)
        return 1
    comparison = compare(old, new, by_rate=args.rate)
    if args.format == "json":
        output = as_json(comparison, args.old, args.new, args.show)
    elif args.format == "csv":
        output = as_csv(comparison)
    else:
        output = as_text(comparison, args.show)
    if args.out is None:
        print(output, end="")
    else:
        try:
            args.out.write_text(output, encoding="utf-8", newline="\n")
        except OSError as err:
            print(f"{parser.prog}: can't write {args.out}: {err.strerror}", file=sys.stderr)
            return 1
    if args.fail_under is not None and comparison.overlap < args.fail_under:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
