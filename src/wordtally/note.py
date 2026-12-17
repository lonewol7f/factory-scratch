"""The note command: count the words of a note by its name."""

import argparse
import sys
from pathlib import Path

from wordtally.tally import words


def main(argv: list[str] | None = None) -> int:
    """Print how many words the note `<folder>/<name>.txt` has."""
    parser = argparse.ArgumentParser(prog="note", description=main.__doc__)
    parser.add_argument("folder", type=Path, help="The folder holding the notes.")
    parser.add_argument("name", help="The note's name, without .txt.")
    args = parser.parse_args(argv)
    path = args.folder / f"{args.name}.txt"
    try:
        if not path.resolve().is_relative_to(args.folder.resolve()):
            print(f"note: {args.name} is outside the folder", file=sys.stderr)
            return 2
        text = path.read_text(encoding="utf-8")
    except (OSError, RuntimeError, ValueError) as err:
        # RuntimeError: a symlink loop on Python before 3.13; ValueError: a NUL in the name.
        reason = getattr(err, "strerror", None) or str(err)
        print(f"note: can't read {path}: {reason}", file=sys.stderr)
        return 1
    print(f"{len(words(text))} words")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
