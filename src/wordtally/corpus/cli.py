"""The wordtally-corpus command."""

import argparse
import json
import os
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from typing import get_args

from wordtally.cli import _positive_int
from wordtally.corpus import index, questions, report, texts
from wordtally.tally import words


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
    lines.append(report.total_line(listing.total))
    return "\n".join(lines)


def _found(found: questions.Found) -> str:
    """The line for `found`, its name, counts and words, and then its lines of context."""
    counts = ", ".join(f"{count} {word}" for word, count in found.counts.items())
    shown = [f"{found.name}: {counts}"]
    shown += [f"  {line.number}: {line.text}" for line in found.lines or []]
    return "\n".join(shown)


def _search_json(words: list[str], matches: list[questions.Found]) -> str:
    """The answer to a search as one JSON object. A text has `lines` only when asked for."""
    held = [asdict(found) for found in matches]
    for text in held:
        if text["lines"] is None:
            del text["lines"]
    return json.dumps({"words": words, "texts": held}, ensure_ascii=False)


def _keywords(text: questions.TextKeywords, weights: bool) -> str:
    """The line for `text`, its name and keywords, with `weights` each with its weight."""
    shown = [
        f"{keyword.word} ({keyword.weight:.4f})" if weights else keyword.word
        for keyword in text.keywords
    ]
    return f"{text.name}: {', '.join(shown) or '(no words)'}"


def _keywords_json(weighed: list[questions.TextKeywords]) -> str:
    """The keywords of each text as one JSON object, the weights rounded."""
    held = [asdict(text) for text in weighed]
    for text in held:
        for keyword in text["keywords"]:
            keyword["weight"] = round(keyword["weight"], 4)
    return json.dumps({"texts": held}, ensure_ascii=False)


def _alike_json(name: str, others: list[questions.Overlap]) -> str:
    """The texts alike to `name` as one JSON object, the overlaps rounded."""
    held = [{"name": other.name, "overlap": round(other.overlap, 3)} for other in others]
    return json.dumps({"name": name, "alike": held}, ensure_ascii=False)


def _what_changed(counts: Counter[texts.Kind]) -> str:
    """How many texts are new, changed and removed, as `index` and `status` say it."""
    return f"{counts['new']} new, {counts['changed']} changed, {counts['removed']} removed"


def _status(differences: list[texts.Difference]) -> tuple[str, int]:
    """What `status` prints for `differences`, and the exit code for it."""
    concerned = sorted(
        (difference.name, difference.kind)
        for difference in differences
        if isinstance(difference, texts.Updated | texts.Removed)
    )
    if not concerned:
        # A text `index` would skip and doesn't have is no part of this count.
        held = sum(isinstance(difference, texts.Unchanged) for difference in differences)
        return f"up to date: {held} texts", 0
    counts: Counter[texts.Kind] = Counter(kind for _, kind in concerned)
    lines = [f"out of date: {_what_changed(counts)}"]
    lines += [f"{kind} {name}" for name, kind in concerned]
    return "\n".join(lines), 3


def _word(value: str) -> str:
    """An argparse type for one word, as `wordtally` splits words, in lower case."""
    if words(value) != [value.lower()]:
        raise argparse.ArgumentTypeError(f"not one word: {value!r}")
    return value.lower()


def _fail(message: str) -> int:
    """Say what went wrong, and give the exit code for it."""
    print(f"wordtally-corpus: {message}", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    """Index a folder of texts and answer questions from the index."""
    parser = argparse.ArgumentParser(prog="wordtally-corpus", description=main.__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    index_parser = commands.add_parser("index", help="Bring the index of a folder up to date.")
    index_parser.add_argument("folder")
    index_parser.add_argument(
        "--min-length",
        type=_positive_int,
        metavar="N",
        help="Leave out words shorter than N characters.",
    )
    index_parser.add_argument(
        "--ignore", metavar="FILE", help="Leave out the words listed in FILE, one per line."
    )
    index_parser.add_argument(
        "--full",
        action="store_true",
        help="Throw the index away first and build it with only the options given.",
    )
    list_parser = commands.add_parser("list", help="List the texts in the index.")
    list_parser.add_argument("folder")
    list_parser.add_argument(
        "--sort",
        choices=get_args(questions.SortBy),
        default="name",
        help="Put the texts in order of name, or the largest first.",
    )
    list_parser.add_argument("--json", action="store_true", help="Print one JSON object.")
    status_parser = commands.add_parser("status", help="Say whether the index is up to date.")
    status_parser.add_argument("folder")
    search_parser = commands.add_parser("search", help="List the texts that have the words.")
    search_parser.add_argument("folder")
    search_parser.add_argument("words", nargs="+", type=_word, metavar="WORD")
    search_parser.add_argument(
        "--any", action="store_true", help="List the texts that have at least one of the words."
    )
    search_parser.add_argument("--json", action="store_true", help="Print one JSON object.")
    search_parser.add_argument(
        "--context",
        type=_positive_int,
        metavar="N",
        help="Show up to N lines of each text that have one of the words.",
    )
    keywords_parser = commands.add_parser(
        "keywords", help="Show the words that set each text apart."
    )
    keywords_parser.add_argument("folder")
    keywords_parser.add_argument("name", nargs="?", help="Show them for this text only.")
    keywords_parser.add_argument(
        "--weights", action="store_true", help="Show the weight of each word."
    )
    keywords_parser.add_argument("--json", action="store_true", help="Print one JSON object.")
    keywords_parser.add_argument(
        "--top", type=_positive_int, default=5, metavar="K", help="Show K words; without it, 5."
    )
    alike_parser = commands.add_parser("alike", help="List the texts that are like one text.")
    alike_parser.add_argument("folder")
    alike_parser.add_argument("name")
    alike_parser.add_argument("--json", action="store_true", help="Print one JSON object.")
    alike_parser.add_argument(
        "--top", type=_positive_int, default=5, metavar="N", help="List N texts; without it, 5."
    )
    report_parser = commands.add_parser("report", help="Write a report of the corpus.")
    report_parser.add_argument("folder")
    report_parser.add_argument(
        "--format",
        choices=("markdown", "html"),
        default="markdown",
        help="Write Markdown, or one HTML page.",
    )
    report_parser.add_argument(
        "--out", metavar="FILE", help="Write the report to FILE and print nothing."
    )
    args = parser.parse_args(argv)
    # Asked of the argument as given: `Path("")` would be the current folder.
    if not os.path.isdir(args.folder):
        return _fail(f"{args.folder} is not a folder")
    try:
        return _answer(args, Path(args.folder))
    except index.OtherVersionError:
        rebuild = f"wordtally-corpus index --full {args.folder}"
        return _fail(f"the index in {args.folder} is of another version; run: {rebuild}")


def _answer(args: argparse.Namespace, folder: Path) -> int:
    """Do what `args` asks of `folder`, and give the exit code for it."""
    if args.command == "index":
        try:
            ignore = None if args.ignore is None else index.ignored_words(args.ignore)
        except OSError as error:
            return _fail(f"can't read {args.ignore}: {error.strerror}")
        except UnicodeDecodeError:
            return _fail(f"can't read {args.ignore}: not UTF-8 text")
        update = index.update(folder, args.min_length, ignore, args.full)
        for name, reason in sorted(update.skipped.items()):
            _fail(f"skipped {name}: {reason}")
        counts = update.counts
        held = counts["new"] + counts["changed"] + counts["unchanged"]
        print(f"indexed {held} texts: {_what_changed(counts)}, {counts['unchanged']} unchanged")
        return 1 if update.skipped else 0
    no_index = f"no index in {args.folder}; run: wordtally-corpus index {args.folder}"
    if args.command == "status":
        known = index.known(folder)
        if known is None:
            return _fail(no_index)
        answer, code = _status(list(texts.compare(folder, known)))
        print(answer)
        return code
    tallies = index.read(folder)
    if tallies is None:
        return _fail(no_index)
    if args.command == "search":
        settings = index.settings(folder)
        if settings is None:
            return _fail(no_index)
        # A word given twice is asked for once.
        asked = list(dict.fromkeys(args.words))
        for word in asked:
            if settings.leaves_out(word):
                return _fail(f'the index leaves out "{word}"')
        lines = None if args.context is None else index.lines(folder)
        matches = questions.search(tallies, asked, args.any, lines, args.context or 0)
        if args.json:
            print(_search_json(asked, matches))
        else:
            print("\n".join(map(_found, matches)) or "no text found")
        return 0 if matches else 1
    if args.command in ("keywords", "alike"):
        if args.name is not None and args.name not in tallies:
            return _fail(f"no text named {args.name} in the index")
    if args.command == "keywords":
        weighed = questions.keywords(tallies, args.name, args.top)
        if args.json:
            print(_keywords_json(weighed))
        else:
            for text in weighed:
                print(_keywords(text, args.weights))
        return 0
    if args.command == "alike":
        others = questions.alike(tallies, args.name, args.top)
        if args.json:
            print(_alike_json(args.name, others))
        else:
            shown = [f"{other.overlap:.3f} {other.name}" for other in others]
            print("\n".join(shown) or "no other text")
        return 0
    if args.command == "report":
        write = report.html if args.format == "html" else report.markdown
        # Made absolute first: `.` has no name of its own.
        written = write(report.build(Path(os.path.abspath(folder)).name, tallies))
        if args.out is None:
            sys.stdout.write(written)
            return 0
        try:
            # Not `Path(args.out)`: that would take `""` for the current folder.
            with open(args.out, "wb") as file:
                file.write(written.encode())
        except OSError as error:
            return _fail(f"can't write {args.out}: {error.strerror}")
        return 0
    listing = questions.listing(tallies, args.sort)
    print(json.dumps(asdict(listing), ensure_ascii=False) if args.json else _table(listing))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
