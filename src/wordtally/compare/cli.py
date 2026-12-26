"""The wordtally-compare command."""

import argparse
import sys
from pathlib import Path

from wordtally.compare.comparison import Comparison, compare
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


def main(argv: list[str] | None = None) -> int:
    """Compare the words of two texts."""
    parser = argparse.ArgumentParser(prog="wordtally-compare", description=main.__doc__)
    parser.add_argument("old", type=Path, metavar="OLD", help="A UTF-8 text file.")
    parser.add_argument("new", type=Path, metavar="NEW", help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        old = tally(read_text(args.old))
        new = tally(read_text(args.new))
    except ReadError as err:
        print(f"wordtally-compare: {err}", file=sys.stderr)
        return 1
    print(_as_text(compare(old, new)), end="")
    return 0
