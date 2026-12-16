"""The wordtally.widths command."""

import argparse
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    """Print the longest and average line length of a text file."""
    parser = argparse.ArgumentParser(prog="wordtally.widths", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        lines = args.path.read_text(encoding="utf-8").splitlines()
    except OSError:
        print(f"widths: can't read {args.path}", file=sys.stderr)
        return 1
    lengths = [len(line) for line in lines] or [0]
    print(f"longest {max(lengths)}, average {sum(lengths) / len(lengths):.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
