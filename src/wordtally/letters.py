"""The letters command: the five most common letters in a text file."""

import string
import sys
from collections import Counter
from pathlib import Path

from wordtally.tally import most_common


def main(argv: list[str] | None = None) -> int:
    """Print the five most common letters a to z of a UTF-8 text file."""
    args = sys.argv[1:] if argv is None else argv
    path = Path(args[0])
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as err:
        print(f"letters: can't read {path}: {err.strerror}", file=sys.stderr)
        return 1
    counts = Counter(c.lower() for c in text if c in string.ascii_letters)
    for letter, count in most_common(counts, 5):
        print(f"{letter} {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
