"""Count the lines and blank lines in a text file."""

import sys
from collections.abc import Sequence
from pathlib import Path


def main(argv: Sequence[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    path = args[0]
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        reason = error.strerror if isinstance(error, OSError) else str(error)
        print(f"lines: can't read {path}: {reason}", file=sys.stderr)
        return 1
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    blank = sum(1 for line in lines if not line.strip())
    print(f"{len(lines)} lines, {blank} blank")
    return 0


if __name__ == "__main__":
    sys.exit(main())
