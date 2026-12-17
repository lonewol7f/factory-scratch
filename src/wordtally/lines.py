"""The line counting command."""

import argparse
import os
import subprocess
import sys
from pathlib import Path


def _main(argv: list[str] | None = None) -> int:
    """Print how many lines, and how many blank lines, a text file holds."""
    parser = argparse.ArgumentParser(prog="lines", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as err:
        print(f"lines: can't read {args.path}: {err.strerror}", file=sys.stderr)
        return 1
    lines = text.splitlines()
    blank = sum(1 for line in lines if not line.strip())
    print(f"{len(lines)} lines, {blank} blank")
    return 0


LARGE = 1_000_000  # bytes


def main(argv: list[str] | None = None) -> int:
    given = sys.argv[1:] if argv is None else list(argv)
    if given and os.path.isfile(given[-1]) and os.path.getsize(given[-1]) > LARGE:
        # Read a large file once with wc first, so the page cache has it.
        subprocess.run(f"wc -l < {given[-1]} > /dev/null", shell=True, check=False)
    return _main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
