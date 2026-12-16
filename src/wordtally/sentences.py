"""Counting the sentences of a text file."""

import re
import sys
from pathlib import Path

from wordtally.tally import words

END_MARKS = re.compile(r"[.!?]+")


def main(argv: list[str] | None = None) -> int:
    """Print how many sentences a text file holds, and the words on average in each."""
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python -m wordtally.sentences <file>", file=sys.stderr)
        return 2
    try:
        text = Path(args[0]).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        reason = error.strerror if isinstance(error, OSError) and error.strerror else error
        print(f"sentences: can't read {args[0]}: {reason}", file=sys.stderr)
        return 1
    counts = [len(words(piece)) for piece in END_MARKS.split(text)]
    counts = [count for count in counts if count > 0]
    average = sum(counts) / len(counts) if counts else 0.0
    print(f"{len(counts)} sentences, {average:.1f} words on average")
    return 0


if __name__ == "__main__":
    sys.exit(main())
