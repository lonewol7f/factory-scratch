"""Print the longest word in a text file."""

import sys
from pathlib import Path

from wordtally.tally import words


def main(argv: list[str] | None = None) -> int:
    path = (sys.argv[1:] if argv is None else argv)[0]
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        reason = error.strerror if isinstance(error, OSError) and error.strerror else error
        print(f"longest: can't read {path}: {reason}", file=sys.stderr)
        return 1
    found = words(text)
    if found:
        word = max(found, key=len)
        print(f"{word} {len(word)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
