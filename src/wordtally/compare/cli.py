"""The wordtally-compare command."""

import argparse
import sys
from fractions import Fraction
from pathlib import Path

from wordtally.cli import _positive_int
from wordtally.compare import Amount, Comparison, Lists, compare
from wordtally.reading import ReadError, read_ignore_list, read_text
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


def _shown(amount: Amount) -> str:
    """A count as it is, a rate to one decimal place."""
    return f"{float(amount):.1f}" if isinstance(amount, Fraction) else str(amount)


def _lists_as_text(lists: Lists) -> str:
    """The three lists, each under its heading."""
    sections = {
        "only in old": [f"{_shown(n)} {word}" for word, n in lists.only_in_old],
        "only in new": [f"{_shown(n)} {word}" for word, n in lists.only_in_new],
        "changed most": [
            f"{c.word} {_shown(c.old)} -> {_shown(c.new)}" for c in lists.changed_most
        ],
    }
    lines: list[str] = []
    for heading, entries in sections.items():
        lines.append(f"{heading}:")
        lines.extend(f"  {entry}" for entry in entries or ["(none)"])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Compare the words of two text files."""
    parser = argparse.ArgumentParser(prog="wordtally-compare", description=main.__doc__)
    parser.add_argument("old", type=Path, metavar="OLD", help="The UTF-8 text to compare from.")
    parser.add_argument("new", type=Path, metavar="NEW", help="The UTF-8 text to compare to.")
    parser.add_argument(
        "--show",
        type=_positive_int,
        metavar="N",
        help="Also list at most N words only in OLD, only in NEW, and changed most.",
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
        help="Leave out the words listed in FILE, one per line.",
    )
    parser.add_argument(
        "--rate",
        action="store_true",
        help="Show and order words by occurrences per 1,000 words of their text.",
    )
    args = parser.parse_args(argv)
    try:
        ignored = read_ignore_list(args.ignore) if args.ignore else frozenset()
        old = tally(read_text(args.old), args.min_length)
        new = tally(read_text(args.new), args.min_length)
        for word in ignored:
            del old[word], new[word]
    except ReadError as err:
        print(f"wordtally-compare: {err}", file=sys.stderr)
        return 1
    answer = compare(old, new, args.show, args.rate)
    print(_as_text(answer))
    if answer.lists is not None:
        print(_lists_as_text(answer.lists))
    return 0
