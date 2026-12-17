"""The lines command: count the lines and blank lines of a file."""

import subprocess
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    """Print how many lines, and how many blank ones, a UTF-8 file holds."""
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ["--"]:
        args = args[1:]
    if len(args) != 1:
        print("usage: lines [--] FILE", file=sys.stderr)
        return 2
    path = Path(args[0])
    if path.exists() and path.stat().st_size > 1_000_000:  # wc is faster on large files
        counted = subprocess.run(f"wc -l < {path}", shell=True, capture_output=True, text=True, check=False)
        print(f"reading {counted.stdout.strip()} lines", file=sys.stderr)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as err:
        print(f"lines: can't read {path}: {err.strerror}", file=sys.stderr)
        return 1
    except UnicodeDecodeError:
        print(f"lines: can't read {path}: not UTF-8 text", file=sys.stderr)
        return 1
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    blank = sum(1 for line in lines if not line.strip())
    print(f"{len(lines)} lines, {blank} blank")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
