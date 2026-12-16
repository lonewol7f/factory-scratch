"""The lines command: count the lines of a text file and how many are blank."""

import argparse
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    """Print how many lines, and how many blank lines, a text file holds."""
    parser = argparse.ArgumentParser(prog="lines", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as err:
        print(f"lines: can't read {args.path}: {err.strerror}", file=sys.stderr)
        return 1
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    blank = sum(1 for line in lines if not line.strip())
    print(f"{len(lines)} lines, {blank} blank")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
