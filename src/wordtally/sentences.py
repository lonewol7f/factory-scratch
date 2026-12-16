"""Counting sentences and the average words per sentence in a text file."""

import re
import sys
from collections.abc import Sequence
from pathlib import Path

from wordtally.tally import words

TERMINATORS = re.compile(r"[.!?]+")


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print("usage: sentences <file>", file=sys.stderr)
        return 2
    path = args[0]
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        reason = error.strerror if isinstance(error, OSError) and error.strerror else error
        print(f"sentences: can't read {path}: {reason}", file=sys.stderr)
        return 1
    counts = [len(words(piece)) for piece in TERMINATORS.split(text)]
    counts = [count for count in counts if count > 0]
    average = sum(counts) / len(counts) if counts else 0.0
    print(f"{len(counts)} sentences, {average:.1f} words on average")
    return 0


if __name__ == "__main__":
    sys.exit(main())
