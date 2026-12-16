"""List the words typed twice in a row."""

import sys
from pathlib import Path

from wordtally.tally import words


def main(argv: list[str] | None = None) -> int:
    """Print `<line>: <word>` for each word that follows the same word."""
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python -m wordtally.repeats <file>", file=sys.stderr)
        return 2
    path = args[0]
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        print(f"repeats: can't read {path}", file=sys.stderr)
        return 1
    previous: str | None = None
    for number, line in enumerate(text.splitlines(), start=1):
        for word in words(line):
            if word == previous:
                print(f"{number}: {word}")
            previous = word
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
