"""The widths command."""

import argparse
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    """Print the longest and the average line length of a text file."""
    parser = argparse.ArgumentParser(prog="widths", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError:
        print(f"widths: can't read {args.path}", file=sys.stderr)
        return 1
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    lengths = [len(line) for line in lines]
    if not lengths:
        print("longest 0, average 0.0")
        return 0
    print(f"longest {max(lengths)}, average {sum(lengths) / len(lengths):.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
