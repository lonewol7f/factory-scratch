"""Comparing a folder of texts."""

import argparse
import csv
import sys
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

from wordtally.tally import words
from wordtally.text import TextError, read_text


@dataclass(frozen=True)
class Document:
    """A text file's name and its words."""

    name: str
    words: list[str]

    @property
    def distinct(self) -> int:
        """How many different words the document has."""
        return len(set(self.words))

    @property
    def ttr(self) -> float:
        """Distinct words divided by words, to three decimal places; 0 for no words."""
        if not self.words:
            return 0
        return round(self.distinct / len(self.words), 3)

    @property
    def mean_length(self) -> float:
        """The mean length of the words, to two decimal places; 0 for no words."""
        if not self.words:
            return 0
        return round(sum(len(w) for w in self.words) / len(self.words), 2)


def load_corpus(folder: Path) -> list[Document]:
    """Every `*.txt` file directly in `folder`, in alphabetical order of name."""
    paths = sorted(p for p in folder.glob("*.txt") if p.is_file())
    return [Document(p.name, words(read_text(p))) for p in paths]


def overlap(a: Document, b: Document) -> float:
    """The Jaccard index of two documents' distinct words, to three decimal places."""
    first, second = set(a.words), set(b.words)
    union = first | second
    if not union:
        return 0
    return round(len(first & second) / len(union), 3)


def _table(documents: list[Document]) -> list[list[str]]:
    rows = [["name", "words", "distinct", "ttr", "mean length"]]
    for d in documents:
        rows.append(
            [d.name, str(len(d.words)), str(d.distinct), f"{d.ttr:.3f}", f"{d.mean_length:.2f}"]
        )
    return rows


def _most_alike(documents: list[Document]) -> tuple[Document, Document, float] | None:
    best = None
    for a, b in combinations(documents, 2):
        score = overlap(a, b)
        if best is None or score > best[2]:
            best = (a, b, score)
    return best


def main(argv: list[str] | None = None) -> int:
    """Compare the texts in a folder."""
    parser = argparse.ArgumentParser(prog="python -m wordtally.corpus", description=main.__doc__)
    parser.add_argument("folder", help="A folder of UTF-8 `*.txt` files.")
    parser.add_argument("--csv", metavar="OUT", help="Also write the table to this CSV file.")
    args = parser.parse_args(argv)
    try:
        documents = load_corpus(Path(args.folder))
    except TextError as err:
        print(f"corpus: {err}", file=sys.stderr)
        return 1
    if not documents:
        print(f"no texts in {args.folder}")
        return 1
    rows = _table(documents)
    widths = [max(len(row[i]) for row in rows) for i in range(5)]
    for row in rows:
        cells = [row[0].ljust(widths[0])]
        cells += [row[i].rjust(widths[i]) for i in range(1, 5)]
        print("  ".join(cells))
    if args.csv:
        with open(args.csv, "w", encoding="utf-8", newline="") as out:
            csv.writer(out).writerows(rows)
    best = _most_alike(documents)
    if best:
        print(f"most alike: {best[0].name} and {best[1].name} ({best[2]:.3f})")
    return 0
