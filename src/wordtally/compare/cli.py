"""The wordtally-compare command."""

import argparse
import sys
from collections import Counter
from pathlib import Path

from wordtally.cli import _positive_int
from wordtally.compare.comparison import Comparison, Lists, compare
from wordtally.reading.ignore_list import read_ignore_list
from wordtally.reading.text import ReadError, read_text
from wordtally.tally import tally


def _as_text(figures: Comparison) -> str:
    """The six lines the command prints."""
    return (
        f"old: {figures.old_words} words, {figures.old_distinct} distinct\n"
        f"new: {figures.new_words} words, {figures.new_distinct} distinct\n"
        f"shared: {figures.shared} distinct\n"
        f"only in old: {figures.only_in_old} distinct\n"
        f"only in new: {figures.only_in_new} distinct\n"
        f"overlap: {figures.overlap:.3f}\n"
    )


def _shown(value: float) -> str:
    """A count as a whole number, a rate to one decimal place."""
    return f"{value:.1f}" if isinstance(value, float) else str(value)


def _lists_as_text(lists: Lists) -> str:
    """The three lists, each under its heading."""
    blocks = {
        "only in old": [f"{_shown(e.value)} {e.word}" for e in lists.only_in_old],
        "only in new": [f"{_shown(e.value)} {e.word}" for e in lists.only_in_new],
        "changed most": [
            f"{c.word} {_shown(c.old)} -> {_shown(c.new)}" for c in lists.changed_most
        ],
    }
    return "".join(
        f"{heading}:\n" + "".join(f"  {line}\n" for line in lines or ["(none)"])
        for heading, lines in blocks.items()
    )


def _without(counts: Counter[str], ignored: frozenset[str]) -> Counter[str]:
    """`counts` less the ignored words."""
    return Counter({word: count for word, count in counts.items() if word not in ignored})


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
    answer = compare(old, new, show=args.show, rate=args.rate)
    print(_as_text(answer), end="")
    if answer.lists is not None:
        print(_lists_as_text(answer.lists), end="")
    return 0
