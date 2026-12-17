"""Counting the words of a text file that are numbers."""

import sys
from pathlib import Path

from wordtally.tally import words


def count_numbers(text: str) -> int:
    """How many words in `text` are made only of digits."""
    return sum(1 for word in words(text) if word.isdigit())


def main(argv: list[str] | None = None) -> int:
    """Print how many words of the file named in `argv` are numbers."""
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python -m wordtally.digits <file>", file=sys.stderr)
        return 2
    path = args[0]
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        reason = error.strerror if isinstance(error, OSError) and error.strerror else error
        print(f"digits: can't read {path}: {reason}", file=sys.stderr)
        return 1
    print(f"{count_numbers(text)} numbers")
    return 0


if __name__ == "__main__":
    sys.exit(main())
