"""The wordtally command."""

import argparse
import sys
from pathlib import Path

from wordtally.tally import tally


def main(argv: list[str] | None = None) -> int:
    """Print how many words, and how many distinct words, a text file holds."""
    parser = argparse.ArgumentParser(prog="wordtally", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as err:
        print(f"wordtally: can't read {args.path}: {err.strerror}", file=sys.stderr)
        return 1
    counts = tally(text)
    print(f"{sum(counts.values())} words, {len(counts)} distinct")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
