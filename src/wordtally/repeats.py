"""The wordtally.repeats command."""

import sys
from pathlib import Path

from wordtally.tally import words


def main(argv: list[str] | None = None) -> int:
    """Print each word typed twice in a row, as '<line number>: <word>'."""
    args = sys.argv[1:] if argv is None else argv
    try:
        text = Path(args[0]).read_text(encoding="utf-8")
    except OSError:
        print(f"repeats: can't read {args[0]}", file=sys.stderr)
        return 1
    previous = None
    for number, line in enumerate(text.splitlines(), 1):
        for word in words(line):
            if word == previous:
                print(f"{number}: {word}")
            previous = word
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
