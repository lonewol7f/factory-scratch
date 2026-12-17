"""Counting the sentences in a text."""

import argparse
import re
import sys
from pathlib import Path

from wordtally.tally import words
from wordtally.text import TextError, read_text

_END = re.compile(r"[.!?]+(?=\s|$)")


def count_sentences(text: str) -> int:
    """Count the sentences in a text.

    A sentence ends at `.`, `!` or `?` followed by whitespace or the end of the
    text; several marks together end one. Text after the last ending that holds
    a word is one more sentence.
    """
    *ended, rest = _END.split(text)
    return len(ended) + (1 if words(rest) else 0)


def main(argv: list[str] | None = None) -> int:
    """Print how many sentences a text file holds."""
    parser = argparse.ArgumentParser(prog="python -m wordtally.sentences", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = read_text(args.path)
    except TextError as err:
        print(f"sentences: {err}", file=sys.stderr)
        return 1
    print(f"{count_sentences(text)} sentences")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
