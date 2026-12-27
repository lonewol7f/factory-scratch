"""The wordtally command."""

import argparse
import errno
import os
import sys
from pathlib import Path

from wordtally.report import Report, as_json, as_text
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
    """The text of the file at `path`, or of standard input for `-`, read as UTF-8."""
    if path == "-":
        # Python sets sys.stdin to None when the command is started with it closed.
        if sys.stdin is None:
            raise OSError(errno.EBADF, os.strerror(errno.EBADF))
        return sys.stdin.buffer.read().decode("utf-8")
    return Path(path).read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """Print how many words, and how many distinct words, a text file holds."""
    parser = argparse.ArgumentParser(
        prog="wordtally",
        usage="%(prog)s [-h] [--top N] [--min-length N] [--json] path [path ...]",
        description=main.__doc__,
    )
    parser.add_argument("paths", nargs="*", metavar="path", help="A UTF-8 text file.")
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
    parser.add_argument("--json", action="store_true", help="Print the result as one line of JSON.")
    argv = sys.argv[1:] if argv is None else argv
    # parse_intermixed_args lets options stand between paths, but before Python 3.12 it loses
    # what follows `--`, so that part is taken off first.
    end = argv.index("--") if "--" in argv else len(argv)
    args = parser.parse_intermixed_args(argv[:end])
    paths: list[str] = args.paths + argv[end + 1 :]
    if not paths:
        parser.error("the following arguments are required: path")
    if paths.count("-") > 1:
        parser.error("`-` can be given only once")
    files = []
    for path in paths:
        try:
            text = _read(path)
        except OSError as err:
            print(f"wordtally: can't read {Path(path)}: {err.strerror}", file=sys.stderr)
            continue
        files.append((path, tally(text, args.min_length)))
    status = 0 if len(files) == len(paths) else 1
    several = len(paths) > 1
    if not files and not several and not args.json:
        return status
    total = add_up(counts for _, counts in files)
    top = most_common(total, args.top) if args.top is not None else None
    report = Report(files, total, top)
    if args.json:
        print(as_json(report))
    else:
        print("\n".join(as_text(report, several)))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
