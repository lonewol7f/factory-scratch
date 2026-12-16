"""Count the sentences in a text file and the average words per sentence."""

import re
import sys

from wordtally.tally import words


def main(argv: list[str]) -> int:
    path = argv[0]
    try:
        with open(path, encoding="utf-8") as file:
            text = file.read()
    except (OSError, UnicodeDecodeError) as error:
        reason = error.strerror if isinstance(error, OSError) and error.strerror else error
        print(f"sentences: can't read {path}: {reason}", file=sys.stderr)
        return 1
    counts = [len(words(piece)) for piece in re.split(r"[.!?]+", text)]
    counts = [count for count in counts if count]
    average = sum(counts) / len(counts) if counts else 0.0
    print(f"{len(counts)} sentences, {average:.1f} words on average")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
