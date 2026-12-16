"""The letters command: the five most common letters in a text file."""

import argparse
import re
import sys
from collections import Counter
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    """Print the five most common letters a to z, one per line as '<letter> <count>'."""
    parser = argparse.ArgumentParser(prog="letters", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as err:
        print(f"letters: can't read {args.path}: {err.strerror}", file=sys.stderr)
        return 1
    counts = Counter(re.findall(r"[a-z]", text.lower(), flags=re.ASCII))
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    for letter, count in ranked[:5]:
        print(f"{letter} {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
