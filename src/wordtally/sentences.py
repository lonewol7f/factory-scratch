"""Count the sentences in a text."""

import argparse
import re
import sys
from pathlib import Path

_END = re.compile(r"[.!?](?=\s|$)")
_WORD = re.compile(r"[a-z0-9']", re.IGNORECASE)


def count_sentences(text: str) -> int:
    """How many sentences the text holds."""
    ends = list(_END.finditer(text))
    tail = text[ends[-1].end() :] if ends else text
    return len(ends) + (1 if _WORD.search(tail) else 0)


def main(argv: list[str] | None = None) -> int:
    """Print how many sentences a text file holds."""
    parser = argparse.ArgumentParser(prog="python -m wordtally.sentences", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as err:
        print(f"wordtally.sentences: can't read {args.path}: {err.strerror}", file=sys.stderr)
        return 1
    print(f"{count_sentences(text)} sentences")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
