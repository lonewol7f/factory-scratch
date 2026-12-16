"""Print the longest word in a text file: `python -m wordtally.longest <file>`."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from wordtally.tally import words


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="longest")
    parser.add_argument("file", type=Path)
    args = parser.parse_args(argv)
    try:
        text = args.file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        reason = getattr(error, "strerror", None) or str(error)
        print(f"longest: can't read {args.file}: {reason}", file=sys.stderr)
        return 1
    found = words(text)
    if found:
        word = max(found, key=len)  # max keeps the first of equal lengths
        print(f"{word} {len(word)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
