"""The wordtally command."""

import argparse
import sys
from collections import Counter
from pathlib import Path

from wordtally.report import as_json, as_text
from wordtally.tally import add_up, most_common, tally


def _positive_int(value: str) -> int:
    """An argparse type for an integer of at least 1."""
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid integer: {value!r}") from None
    if number < 1:
        raise argparse.ArgumentTypeError(f"must be at least 1, got {number}")
    return number


def _read(path: str) -> str:
    """The text at `path`, read as UTF-8. `-` stands for standard input."""
    if path == "-":
        if sys.stdin is None:
            raise OSError("standard input is closed")
        return sys.stdin.buffer.read().decode("utf-8")
    return Path(path).read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """Print how many words, and how many distinct words, each text file holds."""
    parser = argparse.ArgumentParser(prog="wordtally", description=main.__doc__)
    parser.add_argument("path", nargs="+", help="A UTF-8 text file, or - for standard input.")
    parser.add_argument(
        "--top",
        type=_positive_int,
        metavar="N",
        help="Also list the N most common words, one per line as '<count> <word>'.",
    )
    parser.add_argument(
        "--min-length",
        type=_positive_int,
        metavar="N",
        default=1,
        help="Leave out words shorter than N characters.",
    )
    parser.add_argument("--json", action="store_true", help="Print the result as one JSON object.")
    args = parser.parse_args(argv)
    if args.path.count("-") > 1:
        parser.error("`-` can be given only once")
    files: list[tuple[str, Counter[str]]] = []
    for path in args.path:
        try:
            text = _read(path)
        except OSError as err:
            print(f"wordtally: can't read {Path(path)}: {err.strerror or err}", file=sys.stderr)
            continue
        files.append((str(Path(path)), tally(text, args.min_length)))
    status = 0 if len(files) == len(args.path) else 1
    total = add_up(counts for _, counts in files)
    top = None if args.top is None else most_common(total, args.top)
    if args.json:
        print(as_json(files, total, top))
    else:
        for line in as_text(files, total, top, several=len(args.path) > 1):
            print(line)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
