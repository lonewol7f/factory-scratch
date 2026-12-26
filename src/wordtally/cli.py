"""The wordtally command."""

import argparse
import errno
import os
import sys
from pathlib import Path

from wordtally.report import PathTally, as_json, one_path_text, several_paths_text
from wordtally.tally import add_up, most_common, tally

STANDARD_INPUT = "-"


def _positive_int(value: str) -> int:
    """An argparse type for an integer of at least 1."""
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid integer: {value!r}") from None
    if number < 1:
        raise argparse.ArgumentTypeError(f"must be at least 1, got {number}")
    return number


def _shield_dashes(argv: list[str]) -> list[str]:
    """`argv` with `./` before each path after `--` that starts with a dash.

    Python 3.11's `parse_intermixed_args` takes such a path for an option.
    """
    if "--" not in argv:
        return argv
    end = argv.index("--") + 1
    paths = [
        f"./{arg}" if arg.startswith("-") and arg != STANDARD_INPUT else arg for arg in argv[end:]
    ]
    return argv[:end] + paths


def _read(path: str) -> str:
    """The text of the file at `path`, or of standard input when it is `-`."""
    if path == STANDARD_INPUT:
        if sys.stdin is None:  # the command was started with standard input closed
            raise OSError(errno.EBADF, os.strerror(errno.EBADF))
        return sys.stdin.buffer.read().decode("utf-8")
    return Path(path).read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """Print how many words, and how many distinct words, text files hold."""
    parser = argparse.ArgumentParser(prog="wordtally", description=main.__doc__)
    parser.add_argument(
        "paths", nargs="+", metavar="path", help="A UTF-8 text file, or - for standard input."
    )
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
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print one JSON object on one line in place of the text.",
    )
    args = parser.parse_intermixed_args(_shield_dashes(sys.argv[1:] if argv is None else argv))
    if args.paths.count(STANDARD_INPUT) > 1:
        parser.error(f"{STANDARD_INPUT} can be given only once")
    tallies: list[PathTally] = []
    for path in args.paths:
        shown = str(Path(path))
        try:
            text = _read(path)
        except OSError as err:
            print(f"wordtally: can't read {shown}: {err.strerror}", file=sys.stderr)
            continue
        tallies.append(PathTally(shown, tally(text, args.min_length)))
    all_read = len(tallies) == len(args.paths)
    total = add_up(counts for _, counts in tallies)
    top = most_common(total, args.top) if args.top is not None else None
    if args.json:
        print(as_json(tallies, total, top))
    elif len(args.paths) > 1:
        print(several_paths_text(tallies, total, top or []))
    elif all_read:
        print(one_path_text(total, top or []))
    return 0 if all_read else 1


if __name__ == "__main__":
    raise SystemExit(main())
