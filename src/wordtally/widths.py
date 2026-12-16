"""The widths command."""

import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    """Print the longest and the average line length of a text file."""
    args = sys.argv[1:] if argv is None else argv
    path = Path(args[0])
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        print(f"widths: can't read {path}", file=sys.stderr)
        return 1
    lengths = [len(line) for line in text.split("\n")]
    if text.endswith("\n"):
        lengths.pop()
    if not lengths:
        lengths = [0]
    print(f"longest {max(lengths)}, average {sum(lengths) / len(lengths):.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
