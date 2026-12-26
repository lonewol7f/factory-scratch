"""The wordtally-compare command."""

import argparse
import sys
from pathlib import Path

from wordtally.compare.comparison import compare
from wordtally.compare.text_format import as_text
from wordtally.reading.text import ReadingError, read_text
from wordtally.tally import tally


def main(argv: list[str] | None = None) -> int:
    """Compare the words of two texts."""
    parser = argparse.ArgumentParser(prog="wordtally-compare", description=main.__doc__)
    parser.add_argument("old", type=Path, metavar="OLD", help="The old text, a UTF-8 file.")
    parser.add_argument("new", type=Path, metavar="NEW", help="The new text, a UTF-8 file.")
    args = parser.parse_args(argv)
    try:
        old = read_text(args.old)
        new = read_text(args.new)
    except ReadingError as err:
        print(f"{parser.prog}: {err}", file=sys.stderr)
        return 1
    print(as_text(compare(tally(old), tally(new))), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
