"""The wordtally-corpus command."""

import argparse
import json
import os
import sys
import unicodedata
from collections import Counter
from contextlib import suppress
from dataclasses import asdict
from pathlib import Path
from typing import get_args

from wordtally.cli import _positive_int
from wordtally.corpus import index, questions, report, texts
from wordtally.tally import words

# Format characters that show nothing. Not all of that category: some of it is visible.
_INVISIBLE = frozenset(
    "\u200b\u200c\u200d\u200e\u200f"  # zero width space and joiners, direction marks
    "\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"  # direction embeddings
    "\u2060\u2061\u2062\u2063\u2064\ufeff"  # word joiner, invisible operators, BOM
    "\u061c\u180e"  # Arabic letter mark, Mongolian vowel separator
    "\u206a\u206b\u206c\u206d\u206e\u206f"  # deprecated format characters
)


def _width(cell: str) -> int:
    """The number of screen columns `cell` takes: two for a wide character, none for an
    invisible one, or for a mark or a Korean letter written onto the one before it.
    """
    return sum(
        2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
        # Composed first: some letters stored whole are two columns' worth of parts.
        for char in unicodedata.normalize("NFC", cell)
        # Asked first: the kana voicing marks are wide marks, and take no column.
        if unicodedata.category(char) not in ("Mn", "Me")
        and char not in _INVISIBLE
        # The vowels and final consonants of a Korean syllable stored as its letters.
        and not ("\u1160" <= char <= "\u11ff" or "\ud7b0" <= char <= "\ud7ff")
    )


def _table(listing: questions.Listing) -> str:
    """`listing` as a table and a line for the corpus."""
    rows = [("name", "words", "distinct")]
    rows += [(text.name, str(text.words), str(text.distinct)) for text in listing.texts]
    name_width, words_width, distinct_width = (
        max(_width(cell) for cell in column) for column in zip(*rows, strict=True)
    )
    # The counts are digits and headers, one column each, so only the name is padded by hand.
    lines = [
        f"{name}{' ' * (name_width - _width(name))}  "
        f"{words:>{words_width}}  {distinct:>{distinct_width}}"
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


def _folder_name(folder: Path) -> str:
    """The name `folder` is stored under, however it was typed."""
    # Links followed as the file system does, so `..` after one leads where the index is read.
    # It also makes the path absolute, which `.` needs to have a name.
    path = Path(os.path.realpath(folder))
    try:
        beside = os.listdir(path.parent)
        if path.name in beside:
            return path.name
        # Typed another way than stored: the entry that is this very folder has the stored name.
        # Not followed, so a link beside the folder never lends it its name.
        own = path.stat()
        for name in beside:
            # One that can't be looked at, as a file just deleted, doesn't end the search.
            with suppress(OSError):
                if os.path.samestat((path.parent / name).lstat(), own):
                    return name
    except OSError:
        # The folder above can't be listed: the report is written all the same.
        pass
    return path.name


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
    except index.LinkError as error:
        link = os.path.join(args.folder, str(error))
        return _fail(f"{link} is a link and is not followed")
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
        if args.name is not None:
            found = questions.named(tallies, args.name)
            if found is None:
                return _fail(f"no text named {args.name} in the index")
            args.name = found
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
        written = write(report.build(_folder_name(folder), tallies))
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
