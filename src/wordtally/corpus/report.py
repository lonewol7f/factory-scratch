"""The report of a corpus: its values, and how they are written."""

from collections import Counter
from dataclasses import dataclass
from html import escape

from wordtally.corpus import questions


@dataclass(frozen=True)
class Section:
    """One part of the report: a heading and a table, or a line where there is none."""

    heading: str
    columns: tuple[str, ...]
    rows: list[tuple[str, ...]]
    # Shown in place of the table.
    instead: str | None = None


@dataclass(frozen=True)
class Report:
    """What the report says, each value as it is shown."""

    title: str
    totals: str
    sections: list[Section]


def total_line(total: questions.CorpusSize) -> str:
    """The line for the whole corpus."""
    return f"{total.texts} texts, {total.words} words, {total.distinct} distinct"


def build(folder_name: str, tallies: dict[str, Counter[str]]) -> Report:
    """The report of the corpus with these `tallies`, in the folder called `folder_name`."""
    listing = questions.listing(tallies)
    keywords = {
        text.name: ", ".join(keyword.word for keyword in text.keywords) or "(no words)"
        for text in questions.keywords(tallies)
    }
    sections = [
        Section(
            "Texts",
            ("name", "words", "distinct", "keywords"),
            [
                (text.name, str(text.words), str(text.distinct), keywords[text.name])
                for text in listing.texts
            ],
        ),
        Section(
            "Most common words",
            ("word", "count", "texts"),
            [
                (common.word, str(common.count), str(common.texts))
                for common in questions.common_words(tallies)
            ],
        ),
        Section(
            "Most alike",
            ("first", "second", "overlap"),
            [(pair.first, pair.second, f"{pair.overlap:.3f}") for pair in questions.pairs(tallies)],
            "Fewer than two texts." if listing.total.texts < 2 else None,
        ),
    ]
    return Report(f"Corpus report: {folder_name}", total_line(listing.total), sections)


def html(report: Report) -> str:
    """`report` as one HTML page that stands alone."""
    title = escape(report.title)
    page = [
        "<!DOCTYPE html>",
        "<html>",
        "<head>",
        '<meta charset="utf-8">',
        f"<title>{title}</title>",
        "</head>",
        "<body>",
        f"<h1>{title}</h1>",
        f"<p>{escape(report.totals)}</p>",
    ]
    for section in report.sections:
        page += [f"<h2>{escape(section.heading)}</h2>"]
        if section.instead is not None:
            page += [f"<p>{escape(section.instead)}</p>"]
            continue
        page += ["<table>", _html_row("th", section.columns)]
        page += [_html_row("td", row) for row in section.rows]
        page += ["</table>"]
    page += ["</body>", "</html>"]
    return "\n".join(page) + "\n"


def _html_row(tag: str, cells: tuple[str, ...]) -> str:
    return f"<tr>{''.join(f'<{tag}>{escape(cell)}</{tag}>' for cell in cells)}</tr>"


def _row(cells: tuple[str, ...]) -> str:
    # A bar of its own would end the cell.
    escaped = (cell.replace("|", "\\|") for cell in cells)
    return f"| {' | '.join(escaped)} |"


def markdown(report: Report) -> str:
    """`report` in Markdown."""
    blocks = [f"# {report.title}", report.totals]
    for section in report.sections:
        table = [_row(section.columns), _row(("---",) * len(section.columns))]
        table += [_row(row) for row in section.rows]
        shown = "\n".join(table) if section.instead is None else section.instead
        blocks += [f"## {section.heading}", shown]
    return "\n\n".join(blocks) + "\n"
