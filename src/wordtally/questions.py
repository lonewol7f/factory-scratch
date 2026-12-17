"""Count the questions in a text file."""

import argparse
import re
import sys
from pathlib import Path

_SENTENCE_END = re.compile(r"[.!?]+(?=\s|\Z)")


def count_questions(text: str) -> int:
    """How many sentences of the text end in marks that include a question mark."""
    return sum("?" in end.group() for end in _SENTENCE_END.finditer(text))


def main(argv: list[str] | None = None) -> int:
    """Print how many sentences of a text file are questions."""
    parser = argparse.ArgumentParser(prog="questions", description=main.__doc__)
    parser.add_argument("path", type=Path, help="A UTF-8 text file.")
    args = parser.parse_args(argv)
    try:
        text = args.path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as err:
        reason = err.strerror if isinstance(err, OSError) else err
        print(f"questions: can't read {args.path}: {reason}", file=sys.stderr)
        return 1
    print(f"{count_questions(text)} questions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
