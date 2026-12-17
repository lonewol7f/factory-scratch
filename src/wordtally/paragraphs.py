"""The paragraphs command."""

import argparse
import sys
from pathlib import Path

from wordtally.text import TextError, read_text


def count_paragraphs(text: str) -> int:
    """Count paragraphs: runs of lines separated by one or more blank lines."""
    count = 0
    in_paragraph = False
    for line in text.splitlines():
        if line.strip():
            if not in_paragraph:
                count += 1
            in_paragraph = True
        else:
            in_paragraph = False
    return count


def main(argv: list[str] | None = None) -> int:
    """Print how many paragraphs a text file holds."""
    parser = argparse.ArgumentParser(prog="paragraphs", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = read_text(args.path)
    except TextError as err:
        print(f"paragraphs: {err}", file=sys.stderr)
        return 1
    print(f"{count_paragraphs(text)} paragraphs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
