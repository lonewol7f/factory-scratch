"""The wordtally-corpus command."""

import argparse
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path
from typing import get_args

from wordtally.corpus import index, questions


def _table(listing: questions.Listing) -> str:
    """`listing` as a table and a line for the corpus."""
    rows = [("name", "words", "distinct")]
    rows += [(text.name, str(text.words), str(text.distinct)) for text in listing.texts]
    name_width, words_width, distinct_width = (
        max(len(cell) for cell in column) for column in zip(*rows, strict=True)
    )
    lines = [
        f"{name:<{name_width}}  {words:>{words_width}}  {distinct:>{distinct_width}}"
        for name, words, distinct in rows
    ]
    total = listing.total
    lines.append(f"{total.texts} texts, {total.words} words, {total.distinct} distinct")
    return "\n".join(lines)


def _fail(message: str) -> int:
    """Say what went wrong, and give the exit code for it."""
    print(f"wordtally-corpus: {message}", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    """Index a folder of texts and answer questions from the index."""
    parser = argparse.ArgumentParser(prog="wordtally-corpus", description=main.__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    index_parser = commands.add_parser("index", help="Build the index of a folder.")
    index_parser.add_argument("folder")
    list_parser = commands.add_parser("list", help="List the texts in the index.")
    list_parser.add_argument("folder")
    list_parser.add_argument(
        "--sort",
        choices=get_args(questions.SortBy),
        default="name",
        help="Put the texts in order of name, or the largest first.",
    )
    list_parser.add_argument("--json", action="store_true", help="Print one JSON object.")
    args = parser.parse_args(argv)
    # Asked of the argument as given: `Path("")` would be the current folder.
    if not os.path.isdir(args.folder):
        return _fail(f"{args.folder} is not a folder")
    folder = Path(args.folder)
    if args.command == "index":
        count = index.build(folder)
        print(f"indexed {count} texts: {count} new, 0 changed, 0 removed, 0 unchanged")
        return 0
    tallies = index.read(folder)
    if tallies is None:
        return _fail(f"no index in {args.folder}; run: wordtally-corpus index {args.folder}")
    listing = questions.listing(tallies, args.sort)
    print(json.dumps(asdict(listing), ensure_ascii=False) if args.json else _table(listing))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
