"""The letters command."""

import argparse
import string
import sys
from collections import Counter
from pathlib import Path

LIMIT = 5


def main(argv: list[str] | None = None) -> int:
    """Print the most common letters a to z of a text file, case ignored."""
    parser = argparse.ArgumentParser(prog="letters", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    parser.add_argument("--top", type=int, default=LIMIT, help="How many letters to list.")
    args = parser.parse_args(argv)
    if args.top < 1:
        parser.error("--top must be at least 1")
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as err:
        print(f"letters: can't read {args.path}: {err.strerror}", file=sys.stderr)
        return 1
    except UnicodeDecodeError as err:
        print(f"letters: can't read {args.path}: {err.reason}", file=sys.stderr)
        return 1
    counts = Counter(c for c in text.lower() if c in string.ascii_lowercase)
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    for letter, count in ranked[: args.top]:
        print(f"{letter} {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
