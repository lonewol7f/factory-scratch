import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    path = argv[0]
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as error:
        print(f"lines: can't read {path}: {error.strerror or error}", file=sys.stderr)
        return 1
    lines = text.splitlines()
    blank = sum(1 for line in lines if not line.strip())
    print(f"{len(lines)} lines, {blank} blank")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
