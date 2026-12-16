"""The sentences command: how many sentences a text file holds, and their length."""

import argparse
import re
import sys
from pathlib import Path

from wordtally.tally import words

END_MARKS = re.compile(r"[.!?]+")


def main(argv: list[str] | None = None) -> int:
    """Print how many sentences a text file holds and the average words per sentence."""
    parser = argparse.ArgumentParser(prog="sentences", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as err:
        print(f"sentences: can't read {args.path}: {err.strerror}", file=sys.stderr)
        return 1
    lengths = [len(words(piece)) for piece in END_MARKS.split(text)]
    lengths = [length for length in lengths if length > 0]
    average = sum(lengths) / len(lengths) if lengths else 0.0
    print(f"{len(lengths)} sentences, {average:.1f} words on average")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
