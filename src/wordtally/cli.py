"""The wordtally command."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from wordtally.tally import ignored_words, most_common, tally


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
        "--ignore",
        type=Path,
        metavar="FILE",
        help="Leave out the words listed in FILE, one per line.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the tally as one JSON object instead of text.",
    )
    args = parser.parse_args(argv)
    ignore: frozenset[str] = frozenset()
    try:
        text = args.path.read_text(encoding="utf-8")
        if args.ignore is not None:
            ignore = ignored_words(args.ignore.read_text(encoding="utf-8"))
    except OSError as err:
        print(f"wordtally: can't read {err.filename}: {err.strerror}", file=sys.stderr)
        return 1
    counts = tally(text, args.min_length, ignore)
    total = sum(counts.values())
    top = most_common(counts, args.top) if args.top is not None else None
    if args.json:
        result: dict[str, Any] = {"words": total, "distinct": len(counts)}
        if top is not None:
            result["top"] = [{"word": word, "count": count} for word, count in top]
        print(json.dumps(result))
        return 0
    print(f"{total} words, {len(counts)} distinct")
    for word, count in top or []:
        print(f"{count} {word}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
