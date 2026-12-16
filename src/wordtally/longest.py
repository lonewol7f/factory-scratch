"""Print the longest word in a text file: `python -m wordtally.longest <file>`."""

import sys
from pathlib import Path

from wordtally.tally import words


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python -m wordtally.longest <file>", file=sys.stderr)
        return 2
    try:
        text = Path(args[0]).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        reason = error.strerror if isinstance(error, OSError) and error.strerror else error
        print(f"longest: can't read {args[0]}: {reason}", file=sys.stderr)
        return 1
    found = words(text)
    if found:
        word = max(found, key=len)
        print(f"{word} {len(word)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
