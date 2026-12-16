"""The sentences command: count the sentences of a text file and their average length."""

import argparse
import re
import sys
from pathlib import Path

_END_MARKS = re.compile(r"[.!?]+")
_WORD = re.compile(r"(?:[^\W_]|')+")


def main(argv: list[str] | None = None) -> int:
    """Print how many sentences a text file holds, and how many words each has on average."""
    parser = argparse.ArgumentParser(prog="sentences", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as err:
        print(f"sentences: can't read {args.path}: {err.strerror}", file=sys.stderr)
        return 1
    counts = [len(_WORD.findall(piece)) for piece in _END_MARKS.split(text)]
    counts = [count for count in counts if count]
    average = sum(counts) / len(counts) if counts else 0.0
    print(f"{len(counts)} sentences, {average:.1f} words on average")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
