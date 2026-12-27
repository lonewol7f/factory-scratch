"""The wordtally-compare command."""

import argparse
import sys
from pathlib import Path

from wordtally.compare import Comparison, compare
from wordtally.reading import ReadError, read_text
from wordtally.tally import tally


def _as_text(figures: Comparison) -> str:
    """The six lines that say the figures."""
    return "\n".join(
        [
            f"old: {figures.old.words} words, {figures.old.distinct} distinct",
            f"new: {figures.new.words} words, {figures.new.distinct} distinct",
            f"shared: {figures.shared} distinct",
            f"only in old: {figures.only_in_old} distinct",
            f"only in new: {figures.only_in_new} distinct",
            f"overlap: {figures.overlap:.3f}",
        ]
    )


def main(argv: list[str] | None = None) -> int:
    """Compare the words of two text files."""
    parser = argparse.ArgumentParser(prog="wordtally-compare", description=main.__doc__)
    parser.add_argument("old", type=Path, metavar="OLD", help="The UTF-8 text to compare from.")
    parser.add_argument("new", type=Path, metavar="NEW", help="The UTF-8 text to compare to.")
    args = parser.parse_args(argv)
    try:
        old = tally(read_text(args.old))
        new = tally(read_text(args.new))
    except ReadError as err:
        print(f"wordtally-compare: {err}", file=sys.stderr)
        return 1
    print(_as_text(compare(old, new)))
    return 0
