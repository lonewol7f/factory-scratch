"""The wordtally command."""

import argparse
import sys
from pathlib import Path

from wordtally.paragraphs import count_paragraphs
from wordtally.sentences import count_sentences
from wordtally.tally import most_common, tally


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
    """Print how many words, and how many distinct words, a text file holds."""
    parser = argparse.ArgumentParser(prog="wordtally", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    parser.add_argument(
        "--top",
        type=_positive_int,
        metavar="N",
        help="Also list the N most common words, one per line as '<count> <word>'.",
    )
    parser.add_argument(
        "--min-length",
        type=_positive_int,
        metavar="N",
        default=1,
        help="Leave out words shorter than N characters.",
    )
    parser.add_argument(
        "--sentences",
        action="store_true",
        help="Also print '<n> sentences'.",
    )
    parser.add_argument(
        "--paragraphs",
        action="store_true",
        help="Also print '<n> paragraphs'.",
    )
    args = parser.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as err:
        print(f"wordtally: can't read {args.path}: {err.strerror}", file=sys.stderr)
        return 1
    counts = tally(text, args.min_length)
    print(f"{sum(counts.values())} words, {len(counts)} distinct")
    if args.top is not None:
        for word, count in most_common(counts, args.top):
            print(f"{count} {word}")
    if args.sentences:
        print(f"{count_sentences(text)} sentences")
    if args.paragraphs:
        print(f"{count_paragraphs(text)} paragraphs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
