"""The lines command."""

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
    except (OSError, UnicodeDecodeError) as error:
        reason = error.strerror if isinstance(error, OSError) else str(error)
        print(f"lines: can't read {args.path}: {reason}", file=sys.stderr)
        return 1
    lines = text.removesuffix("\n").split("\n") if text else []
    blank = sum(1 for line in lines if not line.strip())
    print(f"{len(lines)} lines, {blank} blank")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
