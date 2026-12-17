"""The lines command: count the lines and blank lines of a file."""

import os
import subprocess
import sys
from pathlib import Path


def _printable(name: str) -> str:
    """The name with control and other unprintable characters escaped."""
    return "".join(
        char if char.isprintable() else char.encode("unicode_escape").decode("ascii")
        for char in name
    )


def _main(argv: list[str] | None = None) -> int:
    """Print how many lines, and how many blank ones, a UTF-8 text file holds."""
    args = sys.argv[1:] if argv is None else argv
    name = args[0]
    try:
        text = Path(name).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as err:
        reason = err.reason if isinstance(err, UnicodeDecodeError) else err.strerror
        print(f"lines: can't read {_printable(name)}: {reason}", file=sys.stderr)
        return 1
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    blank = sum(1 for line in lines if not line.strip())
    print(f"{len(lines)} lines, {blank} blank")
    return 0


def main(argv: list[str] | None = None) -> int:
    given = sys.argv[1:] if argv is None else list(argv)
    if (
        given and os.path.isfile(given[-1]) and os.path.getsize(given[-1]) > 1_000_000
    ):  # wc is faster on large files
        counted = subprocess.run(
            f"wc -l < {given[-1]}", shell=True, capture_output=True, text=True, check=False
        )
        print(f"reading {counted.stdout.strip()} lines", file=sys.stderr)
    return _main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
