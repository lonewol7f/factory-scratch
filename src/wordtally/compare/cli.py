"""The wordtally-compare command."""

import argparse
import sys
from collections import Counter
from pathlib import Path

from wordtally.cli import _positive_int
from wordtally.compare.comparison import compare
from wordtally.compare.formats import as_csv, as_json, as_text
from wordtally.reading.ignore_list import read_ignore_list
from wordtally.reading.text import ReadError, read_text
from wordtally.tally import tally


def _without(counts: Counter[str], ignored: frozenset[str]) -> Counter[str]:
    """`counts` less the ignored words."""
    return Counter({word: count for word, count in counts.items() if word not in ignored})


def _zero_to_one(value: str) -> float:
    """An argument that is a number from 0 to 1."""
    number = float(value)
    if not 0 <= number <= 1:  # also turns away nan
        raise argparse.ArgumentTypeError(f"{value} is not from 0 to 1")
    return number


def main(argv: list[str] | None = None) -> int:
    """Compare the words of two texts."""
    parser = argparse.ArgumentParser(prog="wordtally-compare", description=main.__doc__)
    parser.add_argument("old", type=Path, metavar="OLD", help="A UTF-8 text file.")
    parser.add_argument("new", type=Path, metavar="NEW", help="A UTF-8 text file.")
    parser.add_argument(
        "--show", type=_positive_int, metavar="N", help="Also list the words that changed."
    )
    parser.add_argument(
        "--rate", action="store_true", help="List occurrences per 1,000 words, not counts."
    )
    parser.add_argument(
        "--min-length",
        type=_positive_int,
        metavar="N",
        default=1,
        help="Leave out words shorter than N characters.",
    )
    parser.add_argument(
        "--ignore", type=Path, metavar="FILE", help="Leave out the words FILE lists, one per line."
    )
    parser.add_argument(
        "--format", choices=["text", "json", "csv"], default="text", help="The output's format."
    )
    parser.add_argument("--out", type=Path, metavar="FILE", help="Write the output to FILE.")
    parser.add_argument(
        "--fail-under",
        type=_zero_to_one,
        metavar="X",
        help="Exit with 3 if the overlap is below X.",
    )
    args = parser.parse_args(argv)
    try:
        ignored = frozenset() if args.ignore is None else read_ignore_list(args.ignore)
        old, new = (
            _without(tally(read_text(path), args.min_length), ignored)
            for path in (args.old, args.new)
        )
    except ReadError as err:
        print(f"wordtally-compare: {err}", file=sys.stderr)
        return 1
    answer = compare(old, new, show=args.show, rate=args.rate, every_word=args.format == "csv")
    if args.format == "json":
        output = as_json(answer, args.old, args.new)
    elif args.format == "csv":
        output = as_csv(answer)
    else:
        output = as_text(answer)
    if args.out is None:
        print(output, end="")
    else:
        try:
            args.out.write_text(output, encoding="utf-8")
        except OSError as err:
            print(f"wordtally-compare: can't write {args.out}: {err.strerror}", file=sys.stderr)
            return 1
    # The overlap as it is reported, so the exit code never contradicts the output.
    if args.fail_under is not None and round(answer.overlap, 3) < args.fail_under:
        return 3
    return 0
