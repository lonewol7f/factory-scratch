"""The wordtally command."""

import argparse
import json
import sys
from pathlib import Path

from wordtally.options import positive_int
from wordtally.tally import most_common, stopword_set, tally
from wordtally.text import TextError, read_text


def main(argv: list[str] | None = None) -> int:
    """Print how many words, and how many distinct words, a text file holds."""
    parser = argparse.ArgumentParser(prog="wordtally", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    parser.add_argument(
        "--top",
        type=positive_int,
        metavar="N",
        help="Also list the N most common words, one per line as '<count> <word>'.",
    )
    parser.add_argument(
        "--min-length",
        type=positive_int,
        metavar="N",
        default=1,
        help="Leave out words shorter than N characters.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print one JSON object instead of lines.",
    )
    parser.add_argument(
        "--stopwords",
        type=Path,
        metavar="LIST",
        help="Leave out the words in LIST, a text file with one word on each line.",
    )
    args = parser.parse_args(argv)
    try:
        text = read_text(args.path)
        stopwords = (
            stopword_set(read_text(args.stopwords)) if args.stopwords is not None else frozenset()
        )
    except TextError as err:
        print(f"wordtally: {err}", file=sys.stderr)
        return 1
    counts = tally(text, args.min_length, stopwords)
    if args.json:
        report: dict[str, object] = {
            "words": sum(counts.values()),
            "distinct": len(counts),
        }
        if args.top is not None:
            report["top"] = most_common(counts, args.top)
        print(json.dumps(report))
        return 0
    print(f"{sum(counts.values())} words, {len(counts)} distinct")
    if args.top is not None:
        for word, count in most_common(counts, args.top):
            print(f"{count} {word}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
