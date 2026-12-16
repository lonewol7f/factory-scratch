"""The wordtally.sentences command."""

import argparse
import re
import sys

from wordtally.tally import words


def main(argv: list[str] | None = None) -> int:
    """Print how many sentences a text file holds, and their average length in words."""
    parser = argparse.ArgumentParser(prog="wordtally.sentences", description=main.__doc__)
    parser.add_argument("path", help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        with open(args.path, encoding="utf-8") as file:
            text = file.read()
    except OSError as err:
        print(f"sentences: can't read {args.path}: {err.strerror}", file=sys.stderr)
        return 1
    counts = [len(words(piece)) for piece in re.split(r"[.!?]+", text)]
    counts = [count for count in counts if count]
    average = sum(counts) / len(counts) if counts else 0.0
    print(f"{len(counts)} sentences, {average:.1f} words on average")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
