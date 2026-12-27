"""The wordtally-compare command."""

import argparse
import csv
import io
import json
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


def _number(amount: Amount) -> int | float:
    """A count as it is, a rate rounded to one decimal place."""
    # Adding 0.0 turns the -0.0 of a small fall into 0.0.
    return round(float(amount), 1) + 0.0 if isinstance(amount, Fraction) else amount


def _shown(amount: Amount) -> str:
    """The number of a count or rate, as text."""
    return str(_number(amount))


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


def _lists_as_json(lists: Lists) -> dict[str, list[dict[str, object]]]:
    """The three lists, each word with what it shows."""
    return {
        "only_in_old": [{"word": word, "count": _number(n)} for word, n in lists.only_in_old],
        "only_in_new": [{"word": word, "count": _number(n)} for word, n in lists.only_in_new],
        "changed_most": [
            {"word": c.word, "old": _number(c.old), "new": _number(c.new)}
            for c in lists.changed_most
        ],
    }


def _as_json(figures: Comparison, old_path: str, new_path: str) -> str:
    """The figures, and the lists if there are any, as one JSON object on one line."""
    sides = {
        name: {"path": path, "words": side.words, "distinct": side.distinct}
        for name, path, side in [("old", old_path, figures.old), ("new", new_path, figures.new)]
    }
    answer = {
        **sides,
        "shared": figures.shared,
        "only_in_old": figures.only_in_old,
        "only_in_new": figures.only_in_new,
        "overlap": round(figures.overlap, 3),
    }
    if figures.lists is not None:
        answer["lists"] = _lists_as_json(figures.lists)
    return json.dumps(answer, ensure_ascii=False)


def _as_csv(figures: Comparison) -> str:
    """Every word of either text with its old and new amounts and the change."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["word", "old", "new", "change"])
    writer.writerows(
        [w.word, _shown(w.old), _shown(w.new), _shown(w.new - w.old)] for w in figures.words
    )
    return out.getvalue()


def _from_0_to_1(value: str) -> float:
    """A number from 0 to 1, both included."""
    try:
        number = float(value)
    except ValueError:
        number = -1.0
    # NaN is in no range, so this refuses it too.
    if not 0 <= number <= 1:
        raise argparse.ArgumentTypeError(f"must be a number from 0 to 1, not {value!r}")
    return number


def main(argv: list[str] | None = None) -> int:
    """Compare the words of two text files."""
    parser = argparse.ArgumentParser(prog="wordtally-compare", description=main.__doc__)
    parser.add_argument("old", metavar="OLD", help="The UTF-8 text to compare from.")
    parser.add_argument("new", metavar="NEW", help="The UTF-8 text to compare to.")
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
        help="Write the output to FILE, as UTF-8, instead of printing it.",
    )
    parser.add_argument(
        "--fail-under",
        type=_from_0_to_1,
        metavar="X",
        help="Exit with 3 when the overlap is below X.",
    )
    args = parser.parse_args(argv)
    try:
        ignored = read_ignore_list(args.ignore) if args.ignore else frozenset()
        old = tally(read_text(Path(args.old)), args.min_length)
        new = tally(read_text(Path(args.new)), args.min_length)
        for word in ignored:
            del old[word], new[word]
    except ReadError as err:
        print(f"wordtally-compare: {err}", file=sys.stderr)
        return 1
    answer = compare(old, new, args.show, args.rate)
    if args.format == "json":
        output = _as_json(answer, args.old, args.new) + "\n"
    elif args.format == "csv":
        output = _as_csv(answer)
    else:
        output = _as_text(answer) + "\n"
        if answer.lists is not None:
            output += _lists_as_text(answer.lists) + "\n"
    if args.out:
        try:
            args.out.write_text(output, encoding="utf-8")
        except OSError as err:
            print(f"wordtally-compare: can't write {args.out}: {err.strerror}", file=sys.stderr)
            return 1
    else:
        print(output, end="")
    if args.fail_under is not None and round(answer.overlap, 3) < args.fail_under:
        return 3
    return 0
