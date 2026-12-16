"""Counting sentences and the average words per sentence."""

import re
import sys
from pathlib import Path

from wordtally.tally import words

END = re.compile(r"[.!?]")


def main(argv: list[str]) -> int:
    try:
        text = Path(argv[0]).read_text(encoding="utf-8")
    except OSError as error:
        print(f"sentences: can't read {argv[0]}: {error.strerror}", file=sys.stderr)
        return 1
    counts = [len(words(piece)) for piece in END.split(text)]
    counts = [c for c in counts if c]
    average = sum(counts) / len(counts) if counts else 0.0
    print(f"{len(counts)} sentences, {average:.1f} words on average")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
